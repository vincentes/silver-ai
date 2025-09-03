"""
Configuration settings for the Budget Automation System
"""

import os
from typing import Dict, List, Optional
from pydantic import BaseSettings, Field
import yaml


class EmailSettings(BaseSettings):
    """Email configuration"""
    gmail_credentials_file: str = Field(default="config/gmail_credentials.json")
    outlook_client_id: Optional[str] = None
    outlook_client_secret: Optional[str] = None
    monitored_email: str = Field(default="budgets@company.com")
    smtp_server: str = Field(default="smtp.gmail.com")
    smtp_port: int = Field(default=587)
    smtp_username: str = ""
    smtp_password: str = ""


class CostSettings(BaseSettings):
    """Cost calculation settings"""
    aluminum_price_per_m2: float = Field(default=50.0)  # USD per m²
    glass_price_per_m2: float = Field(default=30.0)     # USD per m²
    mdf_price_per_m2: float = Field(default=25.0)       # USD per m²
    hardware_base_cost: float = Field(default=100.0)    # Base hardware cost
    labor_cost_multiplier: float = Field(default=1.5)   # Labor cost multiplier
    profit_margin: float = Field(default=0.20)          # 20% profit margin


class Settings(BaseSettings):
    """Main application settings"""
    
    # Environment
    environment: str = Field(default="development")
    debug: bool = Field(default=True)
    
    # Database
    database_url: str = Field(default="sqlite:///./budget_automation.db")
    
    # Email settings
    email: EmailSettings = EmailSettings()
    
    # Cost calculation settings  
    costs: CostSettings = CostSettings()
    
    # NLP settings
    spacy_model: str = Field(default="es_core_news_sm")  # Spanish model
    confidence_threshold: float = Field(default=0.7)
    
    # File processing
    max_pdf_size_mb: int = Field(default=10)
    temp_directory: str = Field(default="temp/")
    
    # API settings
    max_requests_per_minute: int = Field(default=60)
    
    class Config:
        env_file = ".env"
        env_nested_delimiter = "__"
        case_sensitive = False

    def load_cost_rules(self) -> Dict:
        """Load cost calculation rules from YAML file"""
        rules_file = "config/cost_rules.yaml"
        if os.path.exists(rules_file):
            with open(rules_file, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        return self._default_cost_rules()
    
    def _default_cost_rules(self) -> Dict:
        """Default cost calculation rules"""
        return {
            "materials": {
                "Serie Gala 66": {"price_per_m2": 50.0, "type": "aluminum"},
                "MDF 18mm": {"price_per_m2": 25.0, "type": "wood"},
                "Aluminum": {"price_per_m2": 45.0, "type": "aluminum"},
                "Glass": {"price_per_m2": 30.0, "type": "glass"}
            },
            "hardware": {
                "brazo_hidraulico": 80.0,
                "barra_antipanico": 150.0,
                "bisagras": 15.0,  # per unit
                "cierre_interior": 40.0,
                "pasador_metalico": 25.0
            },
            "labor_factors": {
                "door": 1.5,
                "window": 1.2,
                "closure": 1.3
            }
        }