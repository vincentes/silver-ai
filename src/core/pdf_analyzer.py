"""
PDF analysis module for extracting text and visual data from CAD documents
"""

import os
import re
from typing import Dict, List, Optional, Tuple
from PIL import Image
import pytesseract
import PyPDF2
import pdfplumber
from loguru import logger


class PDFAnalyzer:
    """Analyzes PDF documents to extract text and specifications"""
    
    def __init__(self):
        self.supported_formats = ['.pdf']
        
    async def analyze_pdf(self, file_path: str) -> Optional[Dict]:
        """Main PDF analysis function"""
        try:
            if not os.path.exists(file_path):
                logger.error(f"PDF file not found: {file_path}")
                return None
            
            logger.info(f"Analyzing PDF: {file_path}")
            
            # Extract text using multiple methods
            text_content = await self._extract_text_comprehensive(file_path)
            
            # Extract tables and structured data
            tables = await self._extract_tables(file_path)
            
            # Extract images and apply OCR
            ocr_content = await self._extract_images_and_ocr(file_path)
            
            # Combine all extracted content
            result = {
                'file_path': file_path,
                'text_content': text_content,
                'tables': tables,
                'ocr_content': ocr_content,
                'page_count': await self._get_page_count(file_path)
            }
            
            logger.info(f"Successfully analyzed PDF with {len(text_content)} characters of text")
            return result
            
        except Exception as e:
            logger.error(f"Error analyzing PDF {file_path}: {e}")
            return None
    
    async def _extract_text_comprehensive(self, file_path: str) -> str:
        """Extract text using multiple PDF libraries for better coverage"""
        text_content = ""
        
        # Method 1: PyPDF2
        try:
            with open(file_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                for page in reader.pages:
                    text_content += page.extract_text() + "\n"
        except Exception as e:
            logger.warning(f"PyPDF2 extraction failed: {e}")
        
        # Method 2: pdfplumber (better for complex layouts)
        try:
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text_content += page_text + "\n"
        except Exception as e:
            logger.warning(f"pdfplumber extraction failed: {e}")
        
        return text_content
    
    async def _extract_tables(self, file_path: str) -> List[Dict]:
        """Extract tables from PDF"""
        tables = []
        
        try:
            with pdfplumber.open(file_path) as pdf:
                for page_num, page in enumerate(pdf.pages):
                    page_tables = page.extract_tables()
                    
                    for table_num, table in enumerate(page_tables):
                        if table:
                            tables.append({
                                'page': page_num + 1,
                                'table_id': table_num,
                                'data': table,
                                'headers': table[0] if table else [],
                                'rows': table[1:] if len(table) > 1 else []
                            })
        
        except Exception as e:
            logger.warning(f"Table extraction failed: {e}")
        
        return tables
    
    async def _extract_images_and_ocr(self, file_path: str) -> str:
        """Extract images and apply OCR for additional text"""
        ocr_content = ""
        
        try:
            # This would require additional libraries like pdf2image
            # For now, we'll focus on text extraction
            # TODO: Implement image extraction and OCR
            pass
            
        except Exception as e:
            logger.warning(f"OCR extraction failed: {e}")
        
        return ocr_content
    
    async def _get_page_count(self, file_path: str) -> int:
        """Get number of pages in PDF"""
        try:
            with open(file_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                return len(reader.pages)
        except Exception as e:
            logger.warning(f"Could not get page count: {e}")
            return 0
    
    def extract_specifications_patterns(self, text: str) -> Dict:
        """Extract common specification patterns from text"""
        patterns = {
            # Dimensions - looking for patterns like "100 cm", "2.15 m", "80x215"
            'dimensions': self._extract_dimensions(text),
            
            # Materials - Serie Gala, MDF, Aluminum, etc.
            'materials': self._extract_materials(text),
            
            # Hardware - brazo hidraulico, bisagras, etc.
            'hardware': self._extract_hardware(text),
            
            # Quantities - numbers with IZ/DER patterns
            'quantities': self._extract_quantities(text),
            
            # Opening types - puerta, ventana, cerramiento
            'opening_types': self._extract_opening_types(text),
            
            # Project info
            'project_info': self._extract_project_info(text)
        }
        
        return patterns
    
    def _extract_dimensions(self, text: str) -> List[Dict]:
        """Extract dimension patterns"""
        dimensions = []
        
        # Patterns for dimensions
        patterns = [
            r'Ancho[:\s]*(\d+(?:\.\d+)?)\s*cm',
            r'Alto[:\s]*(\d+(?:\.\d+)?)\s*cm', 
            r'(\d+(?:\.\d+)?)\s*x\s*(\d+(?:\.\d+)?)\s*cm',
            r'(\d+(?:\.\d+)?)\s*cm\s*x\s*(\d+(?:\.\d+)?)\s*cm',
            r'Dimensiones[:\s]*.*?(\d+(?:\.\d+)?)\s*cm.*?(\d+(?:\.\d+)?)\s*cm'
        ]
        
        for pattern in patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                if len(match.groups()) == 1:
                    dimensions.append({
                        'type': 'single_dimension',
                        'value': float(match.group(1)),
                        'unit': 'cm',
                        'context': match.group(0)
                    })
                elif len(match.groups()) == 2:
                    dimensions.append({
                        'type': 'width_height',
                        'width': float(match.group(1)),
                        'height': float(match.group(2)),
                        'unit': 'cm',
                        'context': match.group(0)
                    })
        
        return dimensions
    
    def _extract_materials(self, text: str) -> List[str]:
        """Extract material mentions"""
        materials = []
        
        material_patterns = [
            r'Serie\s+Gala\s+\d+',
            r'MDF\s+\d+\s*mm',
            r'Aluminio\s+\w+',
            r'Vidrio\s+[\w\s]+',
            r'Melamínico\s+\w+'
        ]
        
        for pattern in material_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                materials.append(match.group(0).strip())
        
        return list(set(materials))  # Remove duplicates
    
    def _extract_hardware(self, text: str) -> List[str]:
        """Extract hardware mentions"""
        hardware = []
        
        hardware_patterns = [
            r'brazo\s+hidráulico',
            r'barra\s+antipánico',
            r'\d+\s+bisagras?',
            r'cierre\s+interior',
            r'pasador\s+metálico',
            r'bisagras?\s+acero\s+inoxidable'
        ]
        
        for pattern in hardware_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                hardware.append(match.group(0).strip())
        
        return list(set(hardware))
    
    def _extract_quantities(self, text: str) -> List[Dict]:
        """Extract quantity patterns"""
        quantities = []
        
        # Pattern for IZ/DER quantities
        pattern = r'Cantidad[:\s]*(\d+)\s*(IZ|DER)(?:/(\d+)\s*(IZ|DER))?'
        
        matches = re.finditer(pattern, text, re.IGNORECASE)
        for match in matches:
            qty_data = {
                'primary_qty': int(match.group(1)),
                'primary_side': match.group(2),
                'context': match.group(0)
            }
            
            if match.group(3):  # Secondary quantity
                qty_data['secondary_qty'] = int(match.group(3))
                qty_data['secondary_side'] = match.group(4)
            
            quantities.append(qty_data)
        
        return quantities
    
    def _extract_opening_types(self, text: str) -> List[str]:
        """Extract opening/door types"""
        opening_types = []
        
        type_patterns = [
            r'Puerta\s+batiente(?:\s+[\w\s]+)?',
            r'Cerramiento\s+\w+',
            r'Ventana\s+[\w\s]*'
        ]
        
        for pattern in type_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                opening_types.append(match.group(0).strip())
        
        return list(set(opening_types))
    
    def _extract_project_info(self, text: str) -> Dict:
        """Extract project information"""
        project_info = {}
        
        # Project name
        project_pattern = r'Proyecto[:\s]*([^\n]+)'
        project_match = re.search(project_pattern, text, re.IGNORECASE)
        if project_match:
            project_info['project_name'] = project_match.group(1).strip()
        
        # Director/Architect
        director_pattern = r'Director[:\s]*([^\n]+)'
        director_match = re.search(director_pattern, text, re.IGNORECASE)
        if director_match:
            project_info['director'] = director_match.group(1).strip()
        
        architect_pattern = r'Arquitecto[:\s]*([^\n]+)'
        architect_match = re.search(architect_pattern, text, re.IGNORECASE)
        if architect_match:
            project_info['architect'] = architect_match.group(1).strip()
        
        # Date
        date_pattern = r'Fecha[:\s]*(\d{2}/\d{4}|\d{2}/\d{2}/\d{4})'
        date_match = re.search(date_pattern, text, re.IGNORECASE)
        if date_match:
            project_info['date'] = date_match.group(1).strip()
        
        return project_info