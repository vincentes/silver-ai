"""
Configuration module for the Budget Automation System
"""
import os
from typing import Dict, Any
from dotenv import load_dotenv

load_dotenv()

class Config:
    """Configuration class for the budget automation system"""
    
    # Server settings
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8000"))
    DEBUG: bool = os.getenv("DEBUG", "True").lower() == "true"
    
    # Email API settings
    GMAIL_CLIENT_ID: str = os.getenv("GMAIL_CLIENT_ID", "")
    GMAIL_CLIENT_SECRET: str = os.getenv("GMAIL_CLIENT_SECRET", "")
    GMAIL_REFRESH_TOKEN: str = os.getenv("GMAIL_REFRESH_TOKEN", "")
    
    OUTLOOK_CLIENT_ID: str = os.getenv("OUTLOOK_CLIENT_ID", "")
    OUTLOOK_CLIENT_SECRET: str = os.getenv("OUTLOOK_CLIENT_SECRET", "")
    OUTLOOK_TENANT_ID: str = os.getenv("OUTLOOK_TENANT_ID", "")
    
    # AI/NLP settings
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    XAI_API_KEY: str = os.getenv("XAI_API_KEY", "")
    
    # Zapier settings
    ZAPIER_WEBHOOK_URL: str = os.getenv("ZAPIER_WEBHOOK_URL", "")
    ZAPIER_API_KEY: str = os.getenv("ZAPIER_API_KEY", "")
    
    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./budget_automation.db")
    
    # Cost calculation rules (configurable per client)
    DEFAULT_ALUMINUM_COST_PER_M2: float = float(os.getenv("DEFAULT_ALUMINUM_COST_PER_M2", "50"))
    DEFAULT_GLASS_COST_PER_M2: float = float(os.getenv("DEFAULT_GLASS_COST_PER_M2", "30"))
    DEFAULT_HARDWARE_BASE_COST: float = float(os.getenv("DEFAULT_HARDWARE_BASE_COST", "400"))
    
    @classmethod
    def get_cost_rules(cls) -> Dict[str, Any]:
        """Get default cost calculation rules"""
        return {
            "aluminum_cost_per_m2": cls.DEFAULT_ALUMINUM_COST_PER_M2,
            "glass_cost_per_m2": cls.DEFAULT_GLASS_COST_PER_M2, 
            "hardware_base_cost": cls.DEFAULT_HARDWARE_BASE_COST,
            "materials": {
                "Serie Gala 66": {"base_cost": 50, "multiplier": 1.0},
                "MDF": {"base_cost": 30, "multiplier": 0.8},
                "Anolok Blanco": {"base_cost": 55, "multiplier": 1.1}
            },
            "hardware_types": {
                "brazo hidráulico": 150,
                "barra antipánico": 200,
                "bisagras": 25,
                "cerradura": 80,
                "cierre interior": 60,
                "pasador metálico": 40
            }
        }