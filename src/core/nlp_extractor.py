"""
NLP extraction module for processing CAD specifications
Extracts structured data from unstructured text using spaCy and custom patterns
"""

import re
import json
from typing import Dict, List, Optional, Any, Tuple
import spacy
from spacy.matcher import Matcher
from loguru import logger


class NLPExtractor:
    """Extracts structured data from CAD specification text"""
    
    def __init__(self):
        self.nlp = None
        self.matcher = None
        self.entity_patterns = self._load_entity_patterns()
        
    async def initialize(self):
        """Initialize spaCy model and patterns"""
        try:
            # Load Spanish model (fallback to English if not available)
            try:
                self.nlp = spacy.load("es_core_news_sm")
                logger.info("Loaded Spanish spaCy model")
            except OSError:
                try:
                    self.nlp = spacy.load("en_core_web_sm")
                    logger.warning("Spanish model not found, using English model")
                except OSError:
                    logger.error("No spaCy model found. Please install: python -m spacy download es_core_news_sm")
                    raise
            
            # Initialize matcher with patterns
            self.matcher = Matcher(self.nlp.vocab)
            self._setup_patterns()
            
            logger.info("NLP extractor initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize NLP extractor: {e}")
            raise
    
    async def extract_specifications(self, pdf_content: Dict) -> Dict:
        """Extract structured specifications from PDF content"""
        try:
            text = pdf_content.get('text_content', '')
            tables = pdf_content.get('tables', [])
            
            if not text and not tables:
                logger.warning("No text content found in PDF")
                return {}
            
            # Process the text with spaCy
            doc = self.nlp(text)
            
            # Extract different types of information
            specifications = {
                'project_info': self._extract_project_info(doc, text),
                'openings': self._extract_openings(doc, text, tables),
                'materials': self._extract_materials_detailed(doc, text),
                'hardware': self._extract_hardware_detailed(doc, text),
                'measurements': self._extract_measurements(doc, text)
            }
            
            # Post-process and validate
            specifications = self._post_process_specifications(specifications)
            
            logger.info(f"Extracted {len(specifications.get('openings', []))} openings")
            return specifications
            
        except Exception as e:
            logger.error(f"Error extracting specifications: {e}")
            return {}
    
    def _extract_project_info(self, doc, text: str) -> Dict:
        """Extract project information"""
        project_info = {}
        
        # Project name patterns
        project_patterns = [
            r'Proyecto[:\s]*([^\n\r]+)',
            r'Obra[:\s]*([^\n\r]+)',
            r'Cliente[:\s]*([^\n\r]+)'
        ]
        
        for pattern in project_patterns:
            match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
            if match:
                project_info['name'] = match.group(1).strip()
                break
        
        # Director
        director_pattern = r'Director[:\s]*([^\n\r]+)'
        director_match = re.search(director_pattern, text, re.IGNORECASE)
        if director_match:
            project_info['director'] = director_match.group(1).strip()
        
        # Architect
        architect_pattern = r'Arquitecto[:\s]*([^\n\r]+)'
        architect_match = re.search(architect_pattern, text, re.IGNORECASE)
        if architect_match:
            project_info['architect'] = architect_match.group(1).strip()
        
        # Date
        date_pattern = r'Fecha[:\s]*(\d{2}/\d{4}|\d{2}/\d{2}/\d{4})'
        date_match = re.search(date_pattern, text, re.IGNORECASE)
        if date_match:
            project_info['date'] = date_match.group(1).strip()
        
        return project_info
    
    def _extract_openings(self, doc, text: str, tables: List) -> List[Dict]:
        """Extract individual opening specifications"""
        openings = []
        
        # Look for numbered openings (AL01, AL02, etc.)
        opening_pattern = r'(AL\d+)(?:\s*\([^)]+\))?\s*:\s*([^\n]+)'
        
        opening_matches = re.finditer(opening_pattern, text, re.IGNORECASE | re.MULTILINE)
        
        for match in opening_matches:
            opening_id = match.group(1)
            description_line = match.group(2)
            
            # Extract detailed information for this opening
            opening_data = {
                'id': opening_id,
                'description': description_line,
                'type': self._classify_opening_type(description_line),
                'dimensions': self._extract_opening_dimensions(text, opening_id),
                'materials': self._extract_opening_materials(text, opening_id),
                'hardware': self._extract_opening_hardware(text, opening_id),
                'quantity': self._extract_opening_quantity(text, opening_id),
                'observations': self._extract_opening_observations(text, opening_id)
            }
            
            openings.append(opening_data)
        
        # If no AL patterns found, try to extract from tables
        if not openings and tables:
            openings = self._extract_openings_from_tables(tables)
        
        return openings
    
    def _classify_opening_type(self, description: str) -> str:
        """Classify the type of opening"""
        description_lower = description.lower()
        
        if 'puerta' in description_lower:
            if 'antipánico' in description_lower or 'antipanico' in description_lower:
                return 'puerta_antipanico'
            elif 'batiente' in description_lower:
                return 'puerta_batiente'
            else:
                return 'puerta'
        elif 'cerramiento' in description_lower:
            return 'cerramiento'
        elif 'ventana' in description_lower:
            return 'ventana'
        else:
            return 'desconocido'
    
    def _extract_opening_dimensions(self, text: str, opening_id: str) -> Dict:
        """Extract dimensions for a specific opening"""
        dimensions = {}
        
        # Look for dimensions near the opening ID
        opening_section = self._get_opening_section(text, opening_id)
        
        # Width patterns
        width_patterns = [
            r'Ancho[:\s]*(\d+(?:\.\d+)?)\s*cm',
            r'A[:\s]*(\d+(?:\.\d+)?)\s*cm'
        ]
        
        for pattern in width_patterns:
            match = re.search(pattern, opening_section, re.IGNORECASE)
            if match:
                dimensions['width'] = float(match.group(1))
                dimensions['width_unit'] = 'cm'
                break
        
        # Height patterns
        height_patterns = [
            r'Alto[:\s]*(\d+(?:\.\d+)?)\s*cm',
            r'H[:\s]*(\d+(?:\.\d+)?)\s*cm'
        ]
        
        for pattern in height_patterns:
            match = re.search(pattern, opening_section, re.IGNORECASE)
            if match:
                dimensions['height'] = float(match.group(1))
                dimensions['height_unit'] = 'cm'
                break
        
        # Calculate area if both dimensions available
        if 'width' in dimensions and 'height' in dimensions:
            # Convert to meters for area calculation
            width_m = dimensions['width'] / 100
            height_m = dimensions['height'] / 100
            dimensions['area_m2'] = round(width_m * height_m, 2)
        
        return dimensions
    
    def _extract_opening_materials(self, text: str, opening_id: str) -> List[str]:
        """Extract materials for a specific opening"""
        materials = []
        opening_section = self._get_opening_section(text, opening_id)
        
        material_patterns = [
            r'Material[:\s]*([^\n\r;]+)',
            r'Serie\s+Gala\s+\d+[^;\n]*',
            r'MDF\s+\d+\s*mm[^;\n]*',
            r'Aluminio[^;\n]*',
            r'Vidrio[^;\n]*'
        ]
        
        for pattern in material_patterns:
            matches = re.finditer(pattern, opening_section, re.IGNORECASE)
            for match in matches:
                materials.append(match.group(1 if match.lastindex else 0).strip())
        
        return materials
    
    def _extract_opening_hardware(self, text: str, opening_id: str) -> List[str]:
        """Extract hardware for a specific opening"""
        hardware = []
        opening_section = self._get_opening_section(text, opening_id)
        
        hardware_patterns = [
            r'Herrajes[:\s]*([^\n\r]+)',
            r'brazo\s+hidráulico',
            r'barra\s+antipánico',
            r'\d+\s+bisagras?',
            r'cierre\s+interior',
            r'pasador\s+metálico'
        ]
        
        for pattern in hardware_patterns:
            matches = re.finditer(pattern, opening_section, re.IGNORECASE)
            for match in matches:
                hardware.append(match.group(1 if match.lastindex else 0).strip())
        
        return hardware
    
    def _extract_opening_quantity(self, text: str, opening_id: str) -> Dict:
        """Extract quantity information for a specific opening"""
        opening_section = self._get_opening_section(text, opening_id)
        
        # Pattern for quantities with IZ/DER
        quantity_pattern = r'Cantidad[:\s]*(\d+)\s+(IZ|DER)(?:/(\d+)\s+(IZ|DER))?'
        
        match = re.search(quantity_pattern, opening_section, re.IGNORECASE)
        if match:
            result = {
                'total_units': int(match.group(1)),
                'primary_side': match.group(2),
            }
            
            if match.group(3):  # Secondary quantity
                result['total_units'] += int(match.group(3))
                result['secondary_side'] = match.group(4)
                result['left_units'] = int(match.group(1)) if match.group(2) == 'IZ' else int(match.group(3))
                result['right_units'] = int(match.group(1)) if match.group(2) == 'DER' else int(match.group(3))
            else:
                if match.group(2) == 'IZ':
                    result['left_units'] = int(match.group(1))
                    result['right_units'] = 0
                else:
                    result['left_units'] = 0
                    result['right_units'] = int(match.group(1))
            
            return result
        
        return {'total_units': 1, 'left_units': 1, 'right_units': 0}  # Default
    
    def _extract_opening_observations(self, text: str, opening_id: str) -> str:
        """Extract observations for a specific opening"""
        opening_section = self._get_opening_section(text, opening_id)
        
        obs_pattern = r'Observaciones[:\s]*([^\n\r]+)'
        match = re.search(obs_pattern, opening_section, re.IGNORECASE)
        
        return match.group(1).strip() if match else ""
    
    def _get_opening_section(self, text: str, opening_id: str) -> str:
        """Get the text section for a specific opening"""
        # Find the section between this opening and the next
        pattern = f'{opening_id}.*?(?=AL\\d+|$)'
        match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
        
        return match.group(0) if match else ""
    
    def _extract_materials_detailed(self, doc, text: str) -> List[Dict]:
        """Extract detailed material information"""
        materials = []
        
        # Use the patterns from PDF analyzer and enhance them
        material_mentions = re.finditer(
            r'(Serie\s+Gala\s+\d+|MDF\s+\d+\s*mm|Aluminio[\s\w]*|Vidrio[\s\w]*)', 
            text, re.IGNORECASE
        )
        
        for match in material_mentions:
            material_text = match.group(0)
            material_data = {
                'name': material_text,
                'type': self._classify_material_type(material_text),
                'properties': self._extract_material_properties(material_text)
            }
            materials.append(material_data)
        
        return materials
    
    def _classify_material_type(self, material: str) -> str:
        """Classify material type"""
        material_lower = material.lower()
        
        if 'gala' in material_lower or 'aluminio' in material_lower:
            return 'aluminum'
        elif 'mdf' in material_lower:
            return 'wood'
        elif 'vidrio' in material_lower:
            return 'glass'
        else:
            return 'other'
    
    def _extract_material_properties(self, material: str) -> Dict:
        """Extract material properties like thickness, color, etc."""
        properties = {}
        
        # Thickness
        thickness_match = re.search(r'(\d+)\s*mm', material, re.IGNORECASE)
        if thickness_match:
            properties['thickness'] = int(thickness_match.group(1))
            properties['thickness_unit'] = 'mm'
        
        # Color
        color_patterns = ['blanco', 'negro', 'gris', 'transparente']
        for color in color_patterns:
            if color in material.lower():
                properties['color'] = color
                break
        
        return properties
    
    def _extract_hardware_detailed(self, doc, text: str) -> List[Dict]:
        """Extract detailed hardware information"""
        hardware_list = []
        
        hardware_patterns = {
            'brazo_hidraulico': r'brazo\s+hidráulico',
            'barra_antipanico': r'barra\s+antipánico',
            'bisagras': r'(\d+)\s+bisagras?',
            'cierre_interior': r'cierre\s+interior',
            'pasador_metalico': r'pasador\s+metálico'
        }
        
        for hw_type, pattern in hardware_patterns.items():
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                hardware_data = {
                    'type': hw_type,
                    'description': match.group(0),
                    'quantity': 1
                }
                
                # Extract quantity for bisagras
                if hw_type == 'bisagras' and match.lastindex >= 1:
                    hardware_data['quantity'] = int(match.group(1))
                
                hardware_list.append(hardware_data)
        
        return hardware_list
    
    def _extract_measurements(self, doc, text: str) -> List[Dict]:
        """Extract all measurements from text"""
        measurements = []
        
        # Comprehensive dimension patterns
        dimension_patterns = [
            r'(\d+(?:\.\d+)?)\s*cm\s*x\s*(\d+(?:\.\d+)?)\s*cm',
            r'Ancho[:\s]*(\d+(?:\.\d+)?)\s*cm',
            r'Alto[:\s]*(\d+(?:\.\d+)?)\s*cm',
            r'(\d+(?:\.\d+)?)\s*x\s*(\d+(?:\.\d+)?)(?:\s*cm)?'
        ]
        
        for pattern in dimension_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                if len(match.groups()) == 2:
                    measurements.append({
                        'width': float(match.group(1)),
                        'height': float(match.group(2)),
                        'unit': 'cm',
                        'context': match.group(0)
                    })
                else:
                    measurements.append({
                        'value': float(match.group(1)),
                        'unit': 'cm',
                        'type': 'width' if 'ancho' in match.group(0).lower() else 'height',
                        'context': match.group(0)
                    })
        
        return measurements
    
    def _extract_openings_from_tables(self, tables: List) -> List[Dict]:
        """Extract opening data from table structures"""
        openings = []
        
        for table in tables:
            if not table.get('data'):
                continue
                
            headers = table.get('headers', [])
            rows = table.get('rows', [])
            
            # Look for table headers that suggest this is an openings table
            header_text = ' '.join(str(h).lower() for h in headers if h)
            
            if any(keyword in header_text for keyword in ['abertura', 'puerta', 'ventana', 'codigo']):
                for row_idx, row in enumerate(rows):
                    opening_data = self._parse_opening_from_table_row(headers, row, row_idx)
                    if opening_data:
                        openings.append(opening_data)
        
        return openings
    
    def _parse_opening_from_table_row(self, headers: List, row: List, row_idx: int) -> Optional[Dict]:
        """Parse opening data from a table row"""
        try:
            if not row or len(row) < 2:
                return None
            
            # Basic opening data
            opening_data = {
                'id': f'TABLE_{row_idx}',
                'row_index': row_idx,
                'raw_data': row
            }
            
            # Try to identify columns based on content
            for col_idx, cell in enumerate(row):
                if not cell:
                    continue
                    
                cell_str = str(cell).strip()
                
                # Opening ID
                if re.match(r'AL\d+', cell_str, re.IGNORECASE):
                    opening_data['id'] = cell_str
                
                # Dimensions
                if re.search(r'\d+\s*x\s*\d+|\d+\s*cm', cell_str):
                    dims = self._parse_dimension_cell(cell_str)
                    if dims:
                        opening_data['dimensions'] = dims
                
                # Materials
                if any(mat in cell_str.lower() for mat in ['gala', 'mdf', 'aluminio']):
                    opening_data['materials'] = [cell_str]
                
                # Type classification
                if any(type_word in cell_str.lower() for type_word in ['puerta', 'ventana', 'cerramiento']):
                    opening_data['type'] = self._classify_opening_type(cell_str)
            
            return opening_data if opening_data.get('id') != f'TABLE_{row_idx}' else None
            
        except Exception as e:
            logger.warning(f"Error parsing table row: {e}")
            return None
    
    def _parse_dimension_cell(self, cell: str) -> Optional[Dict]:
        """Parse dimensions from a table cell"""
        # Try different dimension patterns
        patterns = [
            r'(\d+(?:\.\d+)?)\s*x\s*(\d+(?:\.\d+)?)',
            r'A:\s*(\d+(?:\.\d+)?)[^0-9]*H:\s*(\d+(?:\.\d+)?)',
            r'(\d+(?:\.\d+)?)\s*cm\s*x\s*(\d+(?:\.\d+)?)\s*cm'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, cell, re.IGNORECASE)
            if match:
                width = float(match.group(1))
                height = float(match.group(2))
                
                return {
                    'width': width,
                    'height': height,
                    'unit': 'cm',
                    'area_m2': round((width * height) / 10000, 2)
                }
        
        return None
    
    def _post_process_specifications(self, specifications: Dict) -> Dict:
        """Post-process and validate extracted specifications"""
        # Ensure all openings have required fields
        for opening in specifications.get('openings', []):
            # Set defaults for missing fields
            if 'dimensions' not in opening:
                opening['dimensions'] = {}
            if 'materials' not in opening:
                opening['materials'] = []
            if 'hardware' not in opening:
                opening['hardware'] = []
            if 'quantity' not in opening:
                opening['quantity'] = {'total_units': 1, 'left_units': 1, 'right_units': 0}
        
        return specifications
    
    def _setup_patterns(self):
        """Setup spaCy matcher patterns"""
        # Opening ID patterns
        opening_pattern = [{"TEXT": {"REGEX": r"AL\d+"}}]
        self.matcher.add("OPENING_ID", [opening_pattern])
        
        # Dimension patterns
        dimension_pattern = [
            {"LIKE_NUM": True}, 
            {"LOWER": {"IN": ["cm", "mm", "m"]}},
            {"LOWER": "x"},
            {"LIKE_NUM": True}, 
            {"LOWER": {"IN": ["cm", "mm", "m"]}}
        ]
        self.matcher.add("DIMENSIONS", [dimension_pattern])
    
    def _load_entity_patterns(self) -> Dict:
        """Load entity recognition patterns"""
        return {
            'materials': [
                'Serie Gala', 'MDF', 'Aluminio', 'Vidrio', 'Melamínico'
            ],
            'hardware': [
                'brazo hidráulico', 'barra antipánico', 'bisagras', 
                'cierre interior', 'pasador metálico'
            ],
            'opening_types': [
                'puerta batiente', 'puerta antipánico', 'cerramiento', 'ventana'
            ]
        }