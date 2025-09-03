"""
Data models for the Budget Automation System
"""
from typing import List, Dict, Optional, Any
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum

class OpeningType(str, Enum):
    """Types of openings (aberturas)"""
    PUERTA_BATIENTE = "puerta_batiente"
    PUERTA_ANTIPNICO = "puerta_antipanico" 
    CERRAMIENTO = "cerramiento"
    VENTANA = "ventana"

class MaterialType(str, Enum):
    """Material types"""
    SERIE_GALA_66 = "Serie Gala 66"
    MDF = "MDF"
    ALUMINIO = "Aluminio"
    VIDRIO = "Vidrio"

class Dimensions(BaseModel):
    """Dimensions model for openings"""
    width_cm: float = Field(description="Width in centimeters")
    height_cm: float = Field(description="Height in centimeters")
    depth_cm: Optional[float] = Field(None, description="Depth in centimeters")
    
    @property
    def area_m2(self) -> float:
        """Calculate area in square meters"""
        return (self.width_cm / 100) * (self.height_cm / 100)

class Hardware(BaseModel):
    """Hardware specifications"""
    type: str = Field(description="Type of hardware (e.g., 'brazo hidráulico')")
    quantity: int = Field(default=1, description="Quantity of this hardware")
    description: Optional[str] = Field(None, description="Additional hardware description")

class Opening(BaseModel):
    """Individual opening (abertura) specification"""
    code: str = Field(description="Opening code (e.g., 'AL05')")
    type: OpeningType = Field(description="Type of opening")
    location: Optional[str] = Field(None, description="Location description")
    dimensions: Dimensions = Field(description="Opening dimensions")
    quantity: int = Field(default=1, description="Number of units")
    material: str = Field(description="Primary material")
    glass_type: Optional[str] = Field(None, description="Glass type if applicable")
    hardware: List[Hardware] = Field(default_factory=list, description="Hardware list")
    observations: Optional[str] = Field(None, description="Additional observations")

class ProjectInfo(BaseModel):
    """Project information extracted from documents"""
    name: str = Field(description="Project name")
    director: Optional[str] = Field(None, description="Project director")
    architect: Optional[str] = Field(None, description="Project architect")
    date: Optional[str] = Field(None, description="Project date")
    revision: Optional[str] = Field(None, description="Document revision")

class ExtractedData(BaseModel):
    """Complete extracted data from email and attachments"""
    project_info: ProjectInfo = Field(description="Project information")
    openings: List[Opening] = Field(description="List of openings")
    raw_text: Optional[str] = Field(None, description="Raw extracted text")
    confidence_score: float = Field(default=0.0, description="Extraction confidence (0-1)")

class CostEstimate(BaseModel):
    """Cost estimate for an individual opening"""
    opening_code: str = Field(description="Opening code")
    material_cost: float = Field(description="Material cost in USD")
    glass_cost: float = Field(description="Glass cost in USD")
    hardware_cost: float = Field(description="Hardware cost in USD")
    total_cost: float = Field(description="Total cost per unit in USD")
    total_cost_all_units: float = Field(description="Total cost for all units")
    calculation_details: Dict[str, Any] = Field(default_factory=dict, description="Calculation breakdown")

class BudgetResponse(BaseModel):
    """Complete budget response"""
    project_info: ProjectInfo = Field(description="Project information")
    estimates: List[CostEstimate] = Field(description="Cost estimates for all openings")
    total_project_cost: float = Field(description="Total project cost in USD")
    generation_timestamp: datetime = Field(default_factory=datetime.now)
    confidence_score: float = Field(description="Overall confidence in estimates")

class EmailData(BaseModel):
    """Email data structure"""
    sender: str = Field(description="Sender email address")
    subject: str = Field(description="Email subject")
    body: str = Field(description="Email body text")
    attachments: List[str] = Field(default_factory=list, description="Attachment file paths")
    received_date: datetime = Field(description="When email was received")

class ProcessingResult(BaseModel):
    """Result of email processing"""
    email_id: str = Field(description="Unique email identifier")
    extracted_data: ExtractedData = Field(description="Extracted CAD data")
    budget_response: BudgetResponse = Field(description="Generated budget")
    processing_time_seconds: float = Field(description="Processing time")
    success: bool = Field(description="Whether processing was successful")
    error_message: Optional[str] = Field(None, description="Error message if failed")