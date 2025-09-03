"""
Database models for the budget automation system
"""

from datetime import datetime
from typing import Optional, Dict, Any
from sqlalchemy import Column, Integer, String, Float, DateTime, Text, JSON, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from pydantic import BaseModel


Base = declarative_base()


class EmailRecord(Base):
    """Email processing record"""
    __tablename__ = "email_records"
    
    id = Column(Integer, primary_key=True, index=True)
    message_id = Column(String, unique=True, index=True)
    sender = Column(String)
    subject = Column(String)
    received_at = Column(DateTime, default=datetime.utcnow)
    processed_at = Column(DateTime)
    status = Column(String, default='pending')  # pending, processing, completed, error
    total_cost = Column(Float, default=0.0)
    items_count = Column(Integer, default=0)
    error_message = Column(Text)
    raw_email_data = Column(JSON)


class ProcessingResult(Base):
    """Individual opening/item processing result"""
    __tablename__ = "processing_results"
    
    id = Column(Integer, primary_key=True, index=True)
    email_record_id = Column(Integer, index=True)
    opening_id = Column(String)
    opening_type = Column(String)
    dimensions = Column(JSON)  # width, height, area
    materials = Column(JSON)   # list of materials
    hardware = Column(JSON)    # list of hardware
    cost_breakdown = Column(JSON)  # detailed cost calculation
    total_cost = Column(Float)
    created_at = Column(DateTime, default=datetime.utcnow)


class CostRule(Base):
    """Cost calculation rules"""
    __tablename__ = "cost_rules"
    
    id = Column(Integer, primary_key=True, index=True)
    category = Column(String)  # material, hardware, labor
    item_name = Column(String)
    item_type = Column(String)
    price_per_unit = Column(Float)
    unit_type = Column(String)  # m2, unit, etc.
    active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class ProjectInfo(Base):
    """Project information extracted from documents"""
    __tablename__ = "project_info"
    
    id = Column(Integer, primary_key=True, index=True)
    email_record_id = Column(Integer, index=True)
    project_name = Column(String)
    director = Column(String)
    architect = Column(String)
    project_date = Column(String)
    location = Column(String)
    additional_info = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)


# Pydantic models for API
class EmailRecordSchema(BaseModel):
    """Email record schema for API"""
    message_id: str
    sender: str
    subject: str
    status: str
    total_cost: float = 0.0
    items_count: int = 0
    received_at: datetime
    processed_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class ProcessingResultSchema(BaseModel):
    """Processing result schema for API"""
    opening_id: str
    opening_type: str
    dimensions: Dict[str, Any]
    materials: list
    hardware: list
    total_cost: float
    cost_breakdown: Dict[str, Any]
    
    class Config:
        from_attributes = True


class ProcessingStatsSchema(BaseModel):
    """Processing statistics schema"""
    total_emails_processed: int
    total_value_processed: float
    average_processing_time: float
    success_rate: float
    emails_today: int
    value_today: float