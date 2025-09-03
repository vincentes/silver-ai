from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum


class OpeningType(str, Enum):
    """Types of openings/aberturas"""
    DOOR = "puerta"
    WINDOW = "ventana"
    CLOSURE = "cerramiento"
    PANIC_DOOR = "puerta_antipanico"


class MaterialSeries(str, Enum):
    """Material series available"""
    GALA_66 = "serie_gala_66"
    MDF_18MM = "mdf_18mm"
    ALUMINUM = "aluminio"


class GlassType(str, Enum):
    """Types of glass"""
    FLOAT_TRANSPARENT = "flotado_transparente"
    TEMPERED = "templado"
    LAMINATED = "laminado"


class HardwareItem(BaseModel):
    """Individual hardware component"""
    name: str
    quantity: int = 1
    unit_cost: Optional[float] = None
    description: Optional[str] = None


class Opening(BaseModel):
    """Represents an opening (abertura) from CAD specifications"""
    code: str = Field(..., description="Opening code like AL01, AL05, etc.")
    description: str = Field(..., description="Description of the opening")
    opening_type: OpeningType
    
    # Dimensions (in cm as per specification)
    width_cm: float = Field(..., gt=0, description="Width in centimeters")
    height_cm: float = Field(..., gt=0, description="Height in centimeters") 
    
    # Quantities
    quantity_left: int = Field(default=0, ge=0, description="Quantity left (IZ)")
    quantity_right: int = Field(default=0, ge=0, description="Quantity right (DER)")
    
    # Materials
    material_series: Optional[MaterialSeries] = None
    material_color: Optional[str] = None
    glass_type: Optional[GlassType] = None
    
    # Hardware
    hardware_items: List[HardwareItem] = Field(default_factory=list)
    
    # Location/room
    location: Optional[str] = None
    room_code: Optional[str] = None
    
    # Additional specifications
    observations: Optional[str] = None
    tube_dimensions: Optional[str] = None  # For items like "tubo 50x50 mm"
    
    def get_total_quantity(self) -> int:
        """Get total quantity of units"""
        return self.quantity_left + self.quantity_right
    
    def get_area_m2(self) -> float:
        """Calculate area in square meters"""
        return (self.width_cm / 100) * (self.height_cm / 100) * self.get_total_quantity()


class ProjectInfo(BaseModel):
    """Project information extracted from documents"""
    name: str
    director: Optional[str] = None
    architect: Optional[str] = None
    date: Optional[str] = None
    revision: Optional[str] = None
    client_email: Optional[str] = None
    
    # Extracted openings
    openings: List[Opening] = Field(default_factory=list)


class CostBreakdown(BaseModel):
    """Cost breakdown for an opening"""
    aluminum_cost: float = 0.0
    glass_cost: float = 0.0
    hardware_cost: float = 0.0
    labor_cost: float = 0.0
    total_cost: float = 0.0
    
    def calculate_total(self) -> float:
        """Calculate and update total cost"""
        self.total_cost = self.aluminum_cost + self.glass_cost + self.hardware_cost + self.labor_cost
        return self.total_cost


class OpeningEstimate(BaseModel):
    """Cost estimate for a specific opening"""
    opening: Opening
    cost_breakdown: CostBreakdown
    unit_cost: float
    total_cost: float
    notes: Optional[str] = None


class ProjectEstimate(BaseModel):
    """Complete project estimate"""
    project_info: ProjectInfo
    opening_estimates: List[OpeningEstimate] = Field(default_factory=list)
    total_project_cost: float = 0.0
    created_at: datetime = Field(default_factory=datetime.now)
    
    def calculate_total(self) -> float:
        """Calculate total project cost"""
        self.total_project_cost = sum(est.total_cost for est in self.opening_estimates)
        return self.total_project_cost


class EmailRequest(BaseModel):
    """Incoming email request"""
    sender_email: str
    subject: str
    body: str
    attachments: List[str] = Field(default_factory=list)
    received_at: datetime = Field(default_factory=datetime.now)
    processed: bool = False


class ProcessingResult(BaseModel):
    """Result of processing an email request"""
    email_request: EmailRequest
    project_estimate: Optional[ProjectEstimate] = None
    success: bool = False
    error_message: Optional[str] = None
    processing_time_seconds: Optional[float] = None