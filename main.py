import asyncio
import logging
import os
import shutil
from datetime import datetime
from typing import List, Dict, Optional
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

from models import ProjectEstimate, ProcessingResult, EmailRequest, ProjectInfo
from email_processor import EmailProcessor, ManualProcessor
from response_generator import ResponseGenerator
from config import settings

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(settings.LOG_FILE),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Budget Automation System",
    description="Automated budget generation for CAD window/door specifications",
    version=settings.VERSION
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize processors
email_processor = EmailProcessor()
manual_processor = ManualProcessor()
response_generator = ResponseGenerator()

# Global state for background processing
processing_active = False
processing_task = None

# Create necessary directories
Path(settings.UPLOAD_DIR).mkdir(exist_ok=True)
Path(settings.PROCESSED_DIR).mkdir(exist_ok=True)

# Serve static files
app.mount("/static", StaticFiles(directory=settings.PROCESSED_DIR), name="static")


class ProcessingStatus(BaseModel):
    """Status of the processing system"""
    active: bool
    stats: Dict
    last_run: Optional[datetime] = None


class ManualUploadRequest(BaseModel):
    """Request for manual file processing"""
    client_email: str
    project_name: Optional[str] = None
    notes: Optional[str] = None


@app.on_event("startup")
async def startup_event():
    """Initialize the application"""
    logger.info(f"Starting {settings.APP_NAME} v{settings.VERSION}")
    logger.info(f"Debug mode: {settings.DEBUG}")
    
    # Ensure directories exist
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    os.makedirs(settings.PROCESSED_DIR, exist_ok=True)
    
    logger.info("Application startup complete")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on application shutdown"""
    global processing_task
    
    if processing_task and not processing_task.done():
        processing_task.cancel()
        try:
            await processing_task
        except asyncio.CancelledError:
            logger.info("Background processing task cancelled")
    
    logger.info("Application shutdown complete")


@app.get("/")
async def root():
    """Root endpoint with system information"""
    return HTMLResponse(content="""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Budget Automation System</title>
        <style>
            body { font-family: Arial, sans-serif; max-width: 800px; margin: 50px auto; padding: 20px; }
            .header { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 30px; border-radius: 10px; text-align: center; }
            .section { margin: 30px 0; padding: 20px; background: #f8f9fa; border-radius: 8px; }
            .endpoint { background: white; padding: 15px; margin: 10px 0; border-radius: 5px; border-left: 4px solid #667eea; }
            .status { display: inline-block; padding: 5px 15px; border-radius: 20px; font-weight: bold; }
            .status.active { background: #28a745; color: white; }
            .status.inactive { background: #dc3545; color: white; }
        </style>
    </head>
    <body>
        <div class="header">
            <h1>Budget Automation System</h1>
            <p>Automated budget generation for CAD window/door specifications</p>
            <p>Version """ + settings.VERSION + """ | """ + ("Debug Mode" if settings.DEBUG else "Production Mode") + """</p>
        </div>
        
        <div class="section">
            <h2>System Status</h2>
            <p>Processing Status: <span class="status """ + ("active" if processing_active else "inactive") + """">""" + ("Active" if processing_active else "Inactive") + """</span></p>
            <p>The system automatically processes incoming emails and generates budget estimates.</p>
        </div>
        
        <div class="section">
            <h2>Available Endpoints</h2>
            
            <div class="endpoint">
                <strong>POST /upload</strong> - Manual file upload and processing
                <br>Upload PDF files for immediate processing
            </div>
            
            <div class="endpoint">
                <strong>GET /process</strong> - Manual email processing trigger
                <br>Manually trigger email processing cycle
            </div>
            
            <div class="endpoint">
                <strong>GET /status</strong> - System status and statistics
                <br>View processing statistics and system health
            </div>
            
            <div class="endpoint">
                <strong>GET /sample</strong> - Process sample data
                <br>Test the system with the sample data from the proposal
            </div>
            
            <div class="endpoint">
                <strong>POST /start</strong> - Start automatic processing
                <br>Begin continuous email monitoring and processing
            </div>
            
            <div class="endpoint">
                <strong>POST /stop</strong> - Stop automatic processing
                <br>Stop continuous email monitoring
            </div>
        </div>
        
        <div class="section">
            <h2>How It Works</h2>
            <ol>
                <li><strong>Email Analysis:</strong> Scans incoming emails for project specifications</li>
                <li><strong>PDF Processing:</strong> Extracts data from CAD specification attachments</li>
                <li><strong>Cost Calculation:</strong> Applies predefined rules to generate estimates</li>
                <li><strong>Response Generation:</strong> Creates formatted responses with detailed breakdowns</li>
                <li><strong>Automated Delivery:</strong> Sends response emails with estimates and reports</li>
            </ol>
        </div>
    </body>
    </html>
    """)


@app.post("/upload")
async def upload_file(file: UploadFile = File(...), client_email: str = "manual@system.local"):
    """Manual file upload and processing"""
    if not file.filename.lower().endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")
    
    try:
        # Save uploaded file
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{timestamp}_{file.filename}"
        file_path = Path(settings.UPLOAD_DIR) / filename
        
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        logger.info(f"File uploaded: {file_path}")
        
        # Process the file
        project_estimate = manual_processor.process_pdf_file(str(file_path))
        project_estimate.project_info.client_email = client_email
        
        # Generate response files
        mock_result = ProcessingResult(
            email_request=EmailRequest(
                sender_email=client_email,
                subject=f"Manual upload: {file.filename}",
                body="Manual file upload processing"
            ),
            project_estimate=project_estimate,
            success=True,
            processing_time_seconds=1.0
        )
        
        response_files = response_generator.generate_estimate_response(mock_result)
        
        return {
            "success": True,
            "message": f"File processed successfully",
            "project_name": project_estimate.project_info.name,
            "total_cost": project_estimate.total_project_cost,
            "openings_count": len(project_estimate.opening_estimates),
            "response_files": response_files
        }
        
    except Exception as e:
        logger.error(f"Error processing upload: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/process")
async def trigger_manual_processing():
    """Manually trigger email processing"""
    try:
        logger.info("Manual email processing triggered")
        results = await email_processor.process_email_requests()
        
        return {
            "success": True,
            "emails_processed": len(results),
            "successful": sum(1 for r in results if r.success),
            "failed": sum(1 for r in results if not r.success),
            "results": [
                {
                    "sender": r.email_request.sender_email,
                    "success": r.success,
                    "total_cost": r.project_estimate.total_project_cost if r.project_estimate else None,
                    "error": r.error_message
                }
                for r in results
            ]
        }
        
    except Exception as e:
        logger.error(f"Error in manual processing: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/status")
async def get_system_status():
    """Get current system status and statistics"""
    stats = email_processor.get_processing_stats()
    
    return ProcessingStatus(
        active=processing_active,
        stats=stats,
        last_run=datetime.now() if processing_active else None
    )


@app.get("/sample")
async def process_sample_data():
    """Process sample data from the proposal for testing"""
    try:
        logger.info("Processing sample data from proposal")
        
        # Process sample data
        project_estimate = manual_processor.process_sample_data()
        
        # Generate response
        mock_result = ProcessingResult(
            email_request=EmailRequest(
                sender_email="sample@client.com",
                subject="Sample data processing",
                body="Processing sample data from proposal"
            ),
            project_estimate=project_estimate,
            success=True,
            processing_time_seconds=0.5
        )
        
        response_files = response_generator.generate_estimate_response(mock_result)
        
        return {
            "success": True,
            "project_name": project_estimate.project_info.name,
            "total_cost": project_estimate.total_project_cost,
            "openings": [
                {
                    "code": est.opening.code,
                    "description": est.opening.description,
                    "dimensions": f"{est.opening.width_cm} × {est.opening.height_cm} cm",
                    "area_m2": est.opening.get_area_m2(),
                    "unit_cost": est.unit_cost,
                    "total_cost": est.total_cost
                }
                for est in project_estimate.opening_estimates
            ],
            "cost_breakdown": {
                "aluminum": sum(est.cost_breakdown.aluminum_cost for est in project_estimate.opening_estimates),
                "glass": sum(est.cost_breakdown.glass_cost for est in project_estimate.opening_estimates),
                "hardware": sum(est.cost_breakdown.hardware_cost for est in project_estimate.opening_estimates),
                "labor": sum(est.cost_breakdown.labor_cost for est in project_estimate.opening_estimates),
                "total": project_estimate.total_project_cost
            },
            "response_files": response_files
        }
        
    except Exception as e:
        logger.error(f"Error processing sample data: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/download/{filename}")
async def download_file(filename: str):
    """Download generated response files"""
    file_path = Path(settings.PROCESSED_DIR) / filename
    
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    
    return FileResponse(
        path=file_path,
        filename=filename,
        media_type='application/octet-stream'
    )


@app.post("/start")
async def start_processing():
    """Start continuous email processing"""
    global processing_active, processing_task
    
    if processing_active:
        return {"message": "Processing already active"}
    
    try:
        processing_active = True
        processing_task = asyncio.create_task(email_processor.run_continuous_processing())
        
        logger.info("Background email processing started")
        
        return {
            "success": True,
            "message": "Continuous email processing started",
            "interval_minutes": 5
        }
        
    except Exception as e:
        processing_active = False
        logger.error(f"Error starting processing: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/stop")
async def stop_processing():
    """Stop continuous email processing"""
    global processing_active, processing_task
    
    if not processing_active:
        return {"message": "Processing not active"}
    
    try:
        processing_active = False
        
        if processing_task and not processing_task.done():
            processing_task.cancel()
            try:
                await processing_task
            except asyncio.CancelledError:
                pass
        
        logger.info("Background email processing stopped")
        
        return {
            "success": True,
            "message": "Continuous email processing stopped"
        }
        
    except Exception as e:
        logger.error(f"Error stopping processing: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "version": settings.VERSION,
        "timestamp": datetime.now().isoformat(),
        "processing_active": processing_active
    }


@app.get("/logs")
async def get_recent_logs():
    """Get recent system logs"""
    try:
        if os.path.exists(settings.LOG_FILE):
            with open(settings.LOG_FILE, 'r') as f:
                lines = f.readlines()
                # Return last 50 lines
                recent_lines = lines[-50:] if len(lines) > 50 else lines
                
            return {
                "success": True,
                "log_lines": recent_lines,
                "total_lines": len(lines)
            }
        else:
            return {
                "success": False,
                "message": "Log file not found"
            }
            
    except Exception as e:
        logger.error(f"Error reading logs: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def background_processing_wrapper():
    """Wrapper for background processing with error handling"""
    global processing_active
    
    try:
        await email_processor.run_continuous_processing()
    except asyncio.CancelledError:
        logger.info("Background processing cancelled")
    except Exception as e:
        logger.error(f"Background processing error: {e}")
    finally:
        processing_active = False


# CLI interface functions
class BudgetSystemCLI:
    """Command-line interface for the budget system"""
    
    def __init__(self):
        self.manual_processor = ManualProcessor()
        self.response_generator = ResponseGenerator()
    
    async def run_demo(self):
        """Run system demonstration"""
        print("=== Budget Automation System Demo ===\n")
        
        print("🔍 1. Processing sample data from proposal...")
        project_estimate = self.manual_processor.process_sample_data()
        
        print(f"   ✅ Project: {project_estimate.project_info.name}")
        print(f"   📊 Total openings: {len(project_estimate.opening_estimates)}")
        print(f"   💰 Total cost: ${project_estimate.total_project_cost:.2f}\n")
        
        print("📧 2. Generating response files...")
        mock_result = ProcessingResult(
            email_request=EmailRequest(
                sender_email="demo@client.com",
                subject="Demo processing",
                body="Demo data processing"
            ),
            project_estimate=project_estimate,
            success=True,
            processing_time_seconds=1.0
        )
        
        response_files = self.response_generator.generate_estimate_response(mock_result)
        
        print("   ✅ Generated response files:")
        for file_type, file_path in response_files.items():
            if os.path.exists(file_path):
                print(f"      📄 {file_type}: {file_path}")
        
        print("\n📋 3. Detailed cost breakdown:")
        for estimate in project_estimate.opening_estimates:
            opening = estimate.opening
            print(f"   🚪 {opening.code}: {opening.description}")
            print(f"      📏 Dimensions: {opening.width_cm} × {opening.height_cm} cm ({opening.get_area_m2():.2f} m²)")
            print(f"      💵 Total cost: ${estimate.total_cost:.2f} (${estimate.unit_cost:.2f}/unit)")
            if estimate.notes:
                print(f"      📝 Notes: {estimate.notes}")
            print()
        
        print("✅ Demo complete! Check the generated files in the processed/ directory.")
        print(f"\n🚀 To start the web server, run: uvicorn main:app --host 0.0.0.0 --port 8000")
        
        return project_estimate
    
    async def process_file(self, file_path: str):
        """Process a single PDF file"""
        if not os.path.exists(file_path):
            print(f"❌ Error: File not found: {file_path}")
            return None
        
        if not file_path.lower().endswith('.pdf'):
            print(f"❌ Error: Only PDF files are supported")
            return None
        
        print(f"🔍 Processing file: {file_path}")
        
        try:
            project_estimate = self.manual_processor.process_pdf_file(file_path)
            print(f"✅ Successfully processed: {project_estimate.project_info.name}")
            print(f"💰 Total cost: ${project_estimate.total_project_cost:.2f}")
            
            return project_estimate
            
        except Exception as e:
            print(f"❌ Error processing file: {e}")
            return None
    
    async def start_server(self, host: str = "0.0.0.0", port: int = 8000):
        """Start the FastAPI server"""
        print(f"🚀 Starting Budget Automation System on {host}:{port}")
        print(f"📱 Web interface: http://{host}:{port}")
        print(f"📚 API docs: http://{host}:{port}/docs")
        print(f"🔧 Alternative docs: http://{host}:{port}/redoc")
        
        config = uvicorn.Config(app, host=host, port=port, log_level=settings.LOG_LEVEL.lower())
        server = uvicorn.Server(config)
        await server.serve()


async def main():
    """Main entry point for CLI usage"""
    import sys
    
    cli = BudgetSystemCLI()
    
    if len(sys.argv) == 1:
        # No arguments - run demo
        await cli.run_demo()
    elif len(sys.argv) == 2:
        command = sys.argv[1]
        
        if command == "demo":
            await cli.run_demo()
        elif command == "server":
            await cli.start_server()
        elif command.endswith('.pdf'):
            await cli.process_file(command)
        else:
            print(f"❌ Unknown command: {command}")
            print("Usage:")
            print("  python main.py              # Run demo")
            print("  python main.py demo          # Run demo")
            print("  python main.py server        # Start web server")
            print("  python main.py file.pdf      # Process PDF file")
    else:
        print("❌ Too many arguments")


if __name__ == "__main__":
    asyncio.run(main())