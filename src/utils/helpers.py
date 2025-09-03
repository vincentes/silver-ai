"""
Utility functions for the budget automation system
"""

import os
import re
import json
from typing import Dict, List, Optional, Any
from datetime import datetime
import hashlib
from loguru import logger


def clean_text(text: str) -> str:
    """Clean and normalize text content"""
    if not text:
        return ""
    
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text)
    
    # Remove special characters but keep Spanish characters
    text = re.sub(r'[^\w\s\-\.\,\:\;\(\)ñáéíóúÑÁÉÍÓÚ]', '', text)
    
    return text.strip()


def parse_currency(text: str) -> Optional[float]:
    """Parse currency values from text"""
    # Look for patterns like $1,234.56 or $1234.56 or 1234.56
    pattern = r'\$?\s*(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)'
    match = re.search(pattern, text.replace(',', ''))
    
    if match:
        return float(match.group(1).replace(',', ''))
    
    return None


def normalize_dimension_units(value: float, unit: str) -> Dict:
    """Normalize dimensions to consistent units"""
    unit_lower = unit.lower()
    
    if unit_lower in ['cm', 'centimetros']:
        return {'value': value, 'unit': 'cm', 'meters': value / 100}
    elif unit_lower in ['mm', 'milimetros']:
        return {'value': value, 'unit': 'mm', 'meters': value / 1000}
    elif unit_lower in ['m', 'metros']:
        return {'value': value, 'unit': 'm', 'meters': value}
    else:
        # Assume cm as default for CAD measurements
        return {'value': value, 'unit': 'cm', 'meters': value / 100}


def calculate_area(width: float, height: float, width_unit: str = 'cm', 
                  height_unit: str = 'cm') -> float:
    """Calculate area in square meters"""
    width_normalized = normalize_dimension_units(width, width_unit)
    height_normalized = normalize_dimension_units(height, height_unit)
    
    area_m2 = width_normalized['meters'] * height_normalized['meters']
    return round(area_m2, 3)


def extract_opening_code(text: str) -> Optional[str]:
    """Extract opening code like AL01, AL02, etc."""
    pattern = r'\b(AL\d+)\b'
    match = re.search(pattern, text, re.IGNORECASE)
    
    if match:
        return match.group(1).upper()
    
    return None


def classify_opening_urgency(text: str) -> str:
    """Classify urgency based on email content"""
    text_lower = text.lower()
    
    urgent_keywords = ['urgente', 'inmediato', 'prioridad', 'rapido']
    normal_keywords = ['normal', 'estandar', 'habitual']
    
    if any(keyword in text_lower for keyword in urgent_keywords):
        return 'urgent'
    elif any(keyword in text_lower for keyword in normal_keywords):
        return 'normal'
    else:
        return 'standard'


def generate_quote_id() -> str:
    """Generate unique quote ID"""
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    random_suffix = hashlib.md5(os.urandom(16)).hexdigest()[:6]
    
    return f"QUOTE_{timestamp}_{random_suffix.upper()}"


def format_currency(amount: float, currency: str = 'USD') -> str:
    """Format currency for display"""
    if currency == 'USD':
        return f"${amount:,.2f}"
    elif currency == 'UYU':
        return f"${amount:,.2f} UYU"
    else:
        return f"{amount:,.2f} {currency}"


def validate_email_address(email: str) -> bool:
    """Validate email address format"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None


def safe_float_conversion(value: Any, default: float = 0.0) -> float:
    """Safely convert value to float"""
    try:
        if isinstance(value, (int, float)):
            return float(value)
        elif isinstance(value, str):
            # Remove non-numeric characters except decimal point
            clean_value = re.sub(r'[^\d\.]', '', value)
            return float(clean_value) if clean_value else default
        else:
            return default
    except (ValueError, TypeError):
        return default


def extract_phone_numbers(text: str) -> List[str]:
    """Extract phone numbers from text"""
    # Pattern for various phone formats
    patterns = [
        r'\+?\d{1,3}[-.\s]?\(?\d{1,4}\)?[-.\s]?\d{1,4}[-.\s]?\d{1,4}[-.\s]?\d{1,9}',
        r'\(\d{3}\)\s*\d{3}[-.\s]?\d{4}',
        r'\d{3}[-.\s]?\d{3}[-.\s]?\d{4}'
    ]
    
    phone_numbers = []
    for pattern in patterns:
        matches = re.finditer(pattern, text)
        for match in matches:
            phone_numbers.append(match.group(0).strip())
    
    return list(set(phone_numbers))  # Remove duplicates


def create_backup_filename(original_filename: str) -> str:
    """Create backup filename with timestamp"""
    name, ext = os.path.splitext(original_filename)
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    return f"{name}_backup_{timestamp}{ext}"


def estimate_processing_time(file_size_mb: float, complexity_factor: float = 1.0) -> int:
    """Estimate processing time in seconds"""
    base_time = 10  # Base 10 seconds
    size_factor = file_size_mb * 2  # 2 seconds per MB
    
    total_time = (base_time + size_factor) * complexity_factor
    return int(min(max(total_time, 5), 120))  # Between 5 and 120 seconds