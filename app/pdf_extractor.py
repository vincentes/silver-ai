"""
PDF extraction module for parsing CAD specifications from PDF attachments
"""
import logging
import re
from typing import List, Dict, Any, Optional, Tuple
import PyPDF2
import pdfplumber
import fitz  # PyMuPDF for better text extraction
from PIL import Image
import cv2
import numpy as np

from app.models import ProjectInfo, Opening, Dimensions, Hardware, OpeningType

logger = logging.getLogger(__name__)

class PDFExtractor:
    """Extracts structured data from CAD PDF documents"""
    
    def __init__(self):
        # Regex patterns for extracting CAD data
        self.patterns = {
            # Project information patterns
            'project_name': r'(?:Proyecto|Project|Obra)[\s:]+(.*?)(?:\n|;|Arq\.|Director)',
            'director': r'Director[\s:]+(?:Arq\.?\s+)?(.*?)(?:\n|;|Arquitecto)',
            'architect': r'Arquitecto[\s:]+(?:Arq\.?\s+)?(.*?)(?:\n|;|Fecha)',
            'date': r'Fecha[\s:]+(\d{2}/\d{4}|\d{2}/\d{2}/\d{4})',
            'revision': r'Revisión[\s:]+([^;\n]+)',
            
            # Opening patterns
            'opening_code': r'\b(AL\d{2})\b',
            'dimensions': r'Ancho\s+(\d+(?:\.\d+)?)\s*cm.*?Alto\s+(\d+(?:\.\d+)?)\s*cm',
            'quantity': r'Cantidad[\s:]+(\d+)(?:\s+IZ)?(?:\/(\d+)\s+DER)?',
            'material_series': r'(?:Material|Serie)[\s:]+([^;\n,]+)',
            'glass_type': r'Vidrio[\s:]+([^;\n,]+)',
            'hardware': r'Herrajes[\s:]+([^;\n]+)',
            'observations': r'Observaciones[\s:]+([^;\n]+)'
        }
    
    async def extract_from_pdf(self, pdf_path: str) -> Dict[str, Any]:
        """
        Extract structured data from CAD PDF
        """
        try:
            logger.info(f"Extracting data from PDF: {pdf_path}")
            
            # Try multiple extraction methods for best results
            text_data = {}
            
            # Method 1: PyMuPDF (best for complex PDFs)
            text_data.update(await self._extract_with_pymupdf(pdf_path))
            
            # Method 2: pdfplumber (good for tables and structured data)
            text_data.update(await self._extract_with_pdfplumber(pdf_path))
            
            # Method 3: PyPDF2 (fallback)
            if not text_data.get('raw_text'):
                text_data.update(await self._extract_with_pypdf2(pdf_path))
            
            # Parse structured data from extracted text
            structured_data = await self._parse_cad_data(text_data.get('raw_text', ''))
            
            return {
                'structured_data': structured_data,
                'raw_text': text_data.get('raw_text', ''),
                'tables': text_data.get('tables', []),
                'images': text_data.get('images', [])
            }
            
        except Exception as e:
            logger.error(f"PDF extraction failed: {e}")
            return {'error': str(e)}
    
    async def _extract_with_pymupdf(self, pdf_path: str) -> Dict[str, Any]:
        """Extract text and images using PyMuPDF"""
        try:
            doc = fitz.open(pdf_path)
            text_content = ""
            images = []
            
            for page_num in range(len(doc)):
                page = doc[page_num]
                
                # Extract text
                text_content += page.get_text()
                
                # Extract images
                image_list = page.get_images(full=True)
                for img_index, img in enumerate(image_list):
                    xref = img[0]
                    pix = fitz.Pixmap(doc, xref)
                    if pix.n - pix.alpha < 4:  # GRAY or RGB
                        img_data = pix.tobytes("png")
                        images.append({
                            'page': page_num,
                            'index': img_index,
                            'data': img_data
                        })
                    pix = None
            
            doc.close()
            
            return {
                'raw_text': text_content,
                'images': images
            }
            
        except Exception as e:
            logger.error(f"PyMuPDF extraction failed: {e}")
            return {}
    
    async def _extract_with_pdfplumber(self, pdf_path: str) -> Dict[str, Any]:
        """Extract text and tables using pdfplumber"""
        try:
            with pdfplumber.open(pdf_path) as pdf:
                text_content = ""
                tables = []
                
                for page in pdf.pages:
                    # Extract text
                    page_text = page.extract_text()
                    if page_text:
                        text_content += page_text + "\n"
                    
                    # Extract tables
                    page_tables = page.extract_tables()
                    if page_tables:
                        tables.extend(page_tables)
                
                return {
                    'raw_text': text_content,
                    'tables': tables
                }
                
        except Exception as e:
            logger.error(f"pdfplumber extraction failed: {e}")
            return {}
    
    async def _extract_with_pypdf2(self, pdf_path: str) -> Dict[str, Any]:
        """Extract text using PyPDF2 (fallback method)"""
        try:
            with open(pdf_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                text_content = ""
                
                for page in pdf_reader.pages:
                    text_content += page.extract_text() + "\n"
                
                return {'raw_text': text_content}
                
        except Exception as e:
            logger.error(f"PyPDF2 extraction failed: {e}")
            return {}
    
    async def _parse_cad_data(self, text: str) -> Dict[str, Any]:
        """
        Parse structured CAD data from extracted text
        """
        try:
            # Extract project information
            project_info = self._extract_project_info(text)
            
            # Extract openings data
            openings = self._extract_openings(text)
            
            return {
                'project_info': project_info,
                'openings': openings
            }
            
        except Exception as e:
            logger.error(f"CAD data parsing failed: {e}")
            return {}
    
    def _extract_project_info(self, text: str) -> Dict[str, Any]:
        """Extract project information from text"""
        project_data = {}
        
        for key, pattern in self.patterns.items():
            if key in ['project_name', 'director', 'architect', 'date', 'revision']:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    project_data[key] = match.group(1).strip()
        
        return project_data
    
    def _extract_openings(self, text: str) -> List[Dict[str, Any]]:
        """Extract opening specifications from text"""
        openings = []
        
        # Split text into sections for each opening
        opening_sections = re.split(r'\n\s*\d+\.\s*', text)
        
        for section in opening_sections:
            if not section.strip():
                continue
                
            opening_data = self._parse_opening_section(section)
            if opening_data:
                openings.append(opening_data)
        
        return openings
    
    def _parse_opening_section(self, section: str) -> Optional[Dict[str, Any]]:
        """Parse individual opening section"""
        try:
            opening_data = {}
            
            # Extract opening code
            code_match = re.search(self.patterns['opening_code'], section)
            if code_match:
                opening_data['code'] = code_match.group(1)
            else:
                return None  # Skip if no valid code found
            
            # Extract dimensions
            dim_match = re.search(self.patterns['dimensions'], section, re.IGNORECASE)
            if dim_match:
                opening_data['dimensions'] = {
                    'width_cm': float(dim_match.group(1)),
                    'height_cm': float(dim_match.group(2))
                }
            
            # Extract quantity
            qty_match = re.search(self.patterns['quantity'], section, re.IGNORECASE)
            if qty_match:
                left_qty = int(qty_match.group(1)) if qty_match.group(1) else 0
                right_qty = int(qty_match.group(2)) if qty_match.group(2) else 0
                opening_data['quantity'] = left_qty + right_qty
            else:
                opening_data['quantity'] = 1
            
            # Extract material
            material_match = re.search(self.patterns['material_series'], section, re.IGNORECASE)
            if material_match:
                opening_data['material'] = material_match.group(1).strip()
            
            # Extract glass type
            glass_match = re.search(self.patterns['glass_type'], section, re.IGNORECASE)
            if glass_match:
                opening_data['glass_type'] = glass_match.group(1).strip()
            
            # Extract hardware
            hardware_match = re.search(self.patterns['hardware'], section, re.IGNORECASE)
            if hardware_match:
                hardware_text = hardware_match.group(1)
                opening_data['hardware'] = self._parse_hardware(hardware_text)
            
            # Extract observations
            obs_match = re.search(self.patterns['observations'], section, re.IGNORECASE)
            if obs_match:
                opening_data['observations'] = obs_match.group(1).strip()
            
            # Determine opening type based on description
            opening_data['type'] = self._determine_opening_type(section)
            
            # Extract location if mentioned
            location_match = re.search(r'\(([^)]+)\)', section)
            if location_match:
                opening_data['location'] = location_match.group(1)
            
            return opening_data
            
        except Exception as e:
            logger.error(f"Failed to parse opening section: {e}")
            return None
    
    def _parse_hardware(self, hardware_text: str) -> List[Dict[str, Any]]:
        """Parse hardware specifications from text"""
        hardware_list = []
        
        # Split by common separators
        hardware_items = re.split(r'[,;]', hardware_text.lower())
        
        hardware_types = {
            'brazo hidráulico': r'brazo\s+hidr[aá]ulico',
            'barra antipánico': r'barra\s+antip[aá]nico',
            'bisagras': r'(\d+\s+)?bisagras?',
            'cerradura': r'cerradura',
            'cierre interior': r'cierre\s+interior',
            'pasador metálico': r'pasador\s+met[aá]lico'
        }
        
        for item in hardware_items:
            item = item.strip()
            if not item:
                continue
                
            for hw_type, pattern in hardware_types.items():
                if re.search(pattern, item, re.IGNORECASE):
                    # Extract quantity if present
                    qty_match = re.search(r'(\d+)', item)
                    quantity = int(qty_match.group(1)) if qty_match else 1
                    
                    hardware_list.append({
                        'type': hw_type,
                        'quantity': quantity,
                        'description': item
                    })
                    break
        
        return hardware_list
    
    def _determine_opening_type(self, section: str) -> str:
        """Determine opening type based on description"""
        section_lower = section.lower()
        
        if 'antipánico' in section_lower or 'antipanico' in section_lower:
            return OpeningType.PUERTA_ANTIPNICO.value
        elif 'puerta' in section_lower:
            return OpeningType.PUERTA_BATIENTE.value
        elif 'cerramiento' in section_lower:
            return OpeningType.CERRAMIENTO.value
        elif 'ventana' in section_lower:
            return OpeningType.VENTANA.value
        else:
            return OpeningType.PUERTA_BATIENTE.value  # Default
    
    async def extract_from_multiple_pdfs(self, pdf_paths: List[str]) -> Dict[str, Any]:
        """Extract data from multiple PDF files"""
        combined_data = {
            'project_info': {},
            'openings': [],
            'raw_text': '',
            'confidence_score': 0.0
        }
        
        for pdf_path in pdf_paths:
            try:
                pdf_data = await self.extract_from_pdf(pdf_path)
                
                if 'structured_data' in pdf_data:
                    # Merge project info (first one wins)
                    if not combined_data['project_info'] and pdf_data['structured_data'].get('project_info'):
                        combined_data['project_info'] = pdf_data['structured_data']['project_info']
                    
                    # Add all openings
                    if pdf_data['structured_data'].get('openings'):
                        combined_data['openings'].extend(pdf_data['structured_data']['openings'])
                
                # Combine raw text
                if pdf_data.get('raw_text'):
                    combined_data['raw_text'] += pdf_data['raw_text'] + "\n\n"
                
            except Exception as e:
                logger.error(f"Failed to process PDF {pdf_path}: {e}")
        
        # Calculate confidence score based on completeness
        combined_data['confidence_score'] = self._calculate_confidence(combined_data)
        
        return combined_data
    
    def _calculate_confidence(self, data: Dict[str, Any]) -> float:
        """Calculate confidence score for extracted data"""
        score = 0.0
        total_checks = 0
        
        # Check project info completeness
        project_info = data.get('project_info', {})
        project_fields = ['project_name', 'director', 'architect']
        for field in project_fields:
            total_checks += 1
            if project_info.get(field):
                score += 1
        
        # Check openings completeness
        openings = data.get('openings', [])
        if openings:
            for opening in openings:
                total_checks += 4  # code, dimensions, material, hardware
                if opening.get('code'):
                    score += 1
                if opening.get('dimensions') and 'width_cm' in opening['dimensions']:
                    score += 1
                if opening.get('material'):
                    score += 1
                if opening.get('hardware'):
                    score += 1
        
        return score / total_checks if total_checks > 0 else 0.0
    
    def validate_extracted_data(self, data: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """Validate extracted data and return validation errors"""
        errors = []
        
        # Check if we have any openings
        if not data.get('openings'):
            errors.append("No openings found in PDF")
        
        # Validate each opening
        for i, opening in enumerate(data.get('openings', [])):
            if not opening.get('code'):
                errors.append(f"Opening {i+1}: Missing code")
            
            if not opening.get('dimensions'):
                errors.append(f"Opening {i+1}: Missing dimensions")
            elif not (opening['dimensions'].get('width_cm') and opening['dimensions'].get('height_cm')):
                errors.append(f"Opening {i+1}: Incomplete dimensions")
            
            if not opening.get('material'):
                errors.append(f"Opening {i+1}: Missing material specification")
        
        return len(errors) == 0, errors