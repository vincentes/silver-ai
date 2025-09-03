"""
Main FastAPI application for Budget Automation System
"""
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from typing import Dict, Any
import logging
import asyncio
from datetime import datetime

from app.config import Config
from app.models import EmailData, ProcessingResult, BudgetResponse
from app.email_processor import EmailProcessor
from app.pdf_extractor import PDFExtractor
from app.nlp_analyzer import NLPAnalyzer
from app.cost_calculator import CostCalculator
from app.response_generator import ResponseGenerator

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Budget Automation System",
    description="AI-powered automation for CAD window design budget generation",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize system components
email_processor = EmailProcessor()
pdf_extractor = PDFExtractor()
nlp_analyzer = NLPAnalyzer()
cost_calculator = CostCalculator()
response_generator = ResponseGenerator()

@app.on_event("startup")
async def startup_event():
    """Initialize system components on startup"""
    logger.info("Starting Budget Automation System...")
    await nlp_analyzer.initialize()
    logger.info("System started successfully")

@app.get("/")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "message": "Budget Automation System is running",
        "timestamp": datetime.now().isoformat()
    }

@app.post("/process-email", response_model=ProcessingResult)
async def process_email(email_data: EmailData, background_tasks: BackgroundTasks):
    """
    Process an incoming email with CAD specifications and generate budget estimate
    """
    try:
        start_time = datetime.now()
        logger.info(f"Processing email from {email_data.sender}")
        
        # Extract data from email and attachments
        extracted_data = await nlp_analyzer.extract_cad_data(
            email_text=email_data.body,
            attachments=email_data.attachments
        )
        
        # Generate cost estimates
        budget_response = cost_calculator.calculate_budget(extracted_data)
        
        # Create processing result
        processing_time = (datetime.now() - start_time).total_seconds()
        result = ProcessingResult(
            email_id=f"email_{int(start_time.timestamp())}",
            extracted_data=extracted_data,
            budget_response=budget_response,
            processing_time_seconds=processing_time,
            success=True
        )
        
        # Schedule automatic response in background
        background_tasks.add_task(
            send_automatic_response,
            email_data.sender,
            email_data.subject,
            budget_response
        )
        
        logger.info(f"Email processed successfully in {processing_time:.2f}s")
        return result
        
    except Exception as e:
        logger.error(f"Error processing email: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Processing error: {str(e)}")

@app.post("/webhook/email")
async def email_webhook(payload: Dict[str, Any]):
    """
    Webhook endpoint for receiving emails from Zapier or email services
    """
    try:
        logger.info("Received email webhook")
        
        # Parse webhook payload into EmailData
        email_data = EmailData(
            sender=payload.get("sender", ""),
            subject=payload.get("subject", ""),
            body=payload.get("body", ""),
            attachments=payload.get("attachments", []),
            received_date=datetime.now()
        )
        
        # Process email asynchronously
        result = await process_email(email_data, BackgroundTasks())
        
        return {"status": "success", "message": "Email processed", "email_id": result.email_id}
        
    except Exception as e:
        logger.error(f"Webhook processing error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Webhook error: {str(e)}")

@app.get("/cost-rules")
async def get_cost_rules():
    """Get current cost calculation rules"""
    return Config.get_cost_rules()

@app.post("/update-cost-rules")
async def update_cost_rules(rules: Dict[str, Any]):
    """Update cost calculation rules (for client configuration)"""
    try:
        cost_calculator.update_rules(rules)
        return {"status": "success", "message": "Cost rules updated"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid rules: {str(e)}")

async def send_automatic_response(sender_email: str, original_subject: str, budget: BudgetResponse):
    """Send automatic response with budget estimate"""
    try:
        response_email = await response_generator.generate_response(
            sender_email=sender_email,
            original_subject=original_subject,
            budget=budget
        )
        logger.info(f"Automatic response sent to {sender_email}")
    except Exception as e:
        logger.error(f"Failed to send automatic response: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=Config.HOST,
        port=Config.PORT,
        reload=Config.DEBUG
    )