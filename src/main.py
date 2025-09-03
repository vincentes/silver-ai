"""
Budget Automation System for CAD Window Designs
Main application entry point
"""

import asyncio
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from loguru import logger
import os
from dotenv import load_dotenv

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config.settings import Settings
from core.email_processor import EmailProcessor
from core.pdf_analyzer import PDFAnalyzer
from core.nlp_extractor import NLPExtractor
from core.cost_calculator import CostCalculator
from core.response_generator import ResponseGenerator
from database.database import Database

# Load environment variables
load_dotenv()

# Global instances
settings = Settings()
db = Database()
email_processor = EmailProcessor(settings)
pdf_analyzer = PDFAnalyzer()
nlp_extractor = NLPExtractor()
cost_calculator = CostCalculator(settings)
response_generator = ResponseGenerator(settings)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    logger.info("Starting Budget Automation System...")
    
    # Initialize database
    await db.init_db()
    
    # Initialize NLP models
    await nlp_extractor.initialize()
    
    # Start email monitoring
    asyncio.create_task(start_email_monitoring())
    
    logger.info("System initialized successfully")
    yield
    
    # Cleanup
    logger.info("Shutting down...")

async def start_email_monitoring():
    """Start continuous email monitoring"""
    try:
        while True:
            await email_processor.process_new_emails()
            await asyncio.sleep(60)  # Check every minute
    except Exception as e:
        logger.error(f"Email monitoring error: {e}")

# Create FastAPI app
app = FastAPI(
    title="Budget Automation System",
    description="Automated budget generation for CAD window designs",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    """Health check endpoint"""
    return {"status": "healthy", "message": "Budget Automation System is running"}

@app.post("/process-email")
async def process_email_manual(email_data: dict):
    """Manually process a single email"""
    try:
        result = await email_processor.process_single_email(email_data)
        return {"status": "success", "result": result}
    except Exception as e:
        logger.error(f"Manual email processing error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/stats")
async def get_stats():
    """Get processing statistics"""
    stats = await db.get_processing_stats()
    return stats

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True if os.getenv("ENVIRONMENT") == "development" else False
    )