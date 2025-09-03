import PyPDF2
import pdfplumber
import re
import logging
from typing import List, Dict, Optional, Tuple
from pathlib import Path
import pandas as pd

from models import ProjectInfo, Opening, OpeningType, MaterialSeries, GlassType, HardwareItem

logger = logging.getLogger(__name__)


class PDFExtractor:
    """Extracts structured data from CAD specification PDFs"""
    
    def __init__(self):
        self.opening_patterns = self._compile_regex_patterns()
    
    def _compile_regex_patterns(self) -> Dict[str, re.Pattern]:
        """Compile regex patterns for extracting CAD data"""
        patterns = {
            # Opening code pattern (AL01, AL05, etc.)
            'opening_code': re.compile(r'AL(\d+)', re.IGNORECASE),
            
            # Dimensions pattern (Ancho X cm, Alto Y cm)
            'dimensions': re.compile(
                r'(?:ancho|width)[:\s]+(\d+(?:\.\d+)?)\s*cm.*?(?:alto|height)[:\s]+(\d+(?:\.\d+)?)\s*cm',
                re.IGNORECASE | re.DOTALL
            ),
            
            # Alternative dimension pattern (X x Y format)
            'dimensions_alt': re.compile(r'(\d+(?:\.\d+)?)\s*(?:cm)?\s*x\s*(\d+(?:\.\d+)?)\s*cm', re.IGNORECASE),
            
            # Quantity pattern (1 IZ/1 DER, etc.)
            'quantity': re.compile(
                r'cantidad[:\s]+(\d+)\s*(?:iz|izq|left)?(?:/|\s*[yY]\s*)(\d+)\s*(?:der|right)?',
                re.IGNORECASE
            ),
            
            # Material series pattern
            'material_series': re.compile(r'serie\s+gala\s+(\d+)', re.IGNORECASE),
            
            # Glass type pattern  
            'glass_type': re.compile(r'vidrio[:\s]+([^;,\n]+)', re.IGNORECASE),
            
            # Hardware pattern
            'hardware': re.compile(r'herrajes[:\s]+([^;]+?)(?:;|observaciones)', re.IGNORECASE | re.DOTALL),
            
            # Location/room pattern
            'location': re.compile(r'\(([^)]+)\)', re.IGNORECASE),
            
            # Opening type patterns
            'puerta': re.compile(r'puerta(?:\s+batiente)?(?:\s+antipánico)?', re.IGNORECASE),
            'cerramiento': re.compile(r'cerramiento(?:\s+mdf)?', re.IGNORECASE),
            'ventana': re.compile(r'ventana', re.IGNORECASE),
            
            # Project info patterns
            'project_name': re.compile(r'proyecto[:\s]+([^\n]+)', re.IGNORECASE),
            'director': re.compile(r'director[:\s]+([^\n;]+)', re.IGNORECASE),
            'architect': re.compile(r'arquitecto[:\s]+([^\n;]+)', re.IGNORECASE),
            'date': re.compile(r'fecha[:\s]+([^\n;]+)', re.IGNORECASE),
            'revision': re.compile(r'revisión[:\s]+([^\n;]+)', re.IGNORECASE),
        }
        
        return patterns
    
    def extract_from_pdf(self, pdf_path: str) -> ProjectInfo:
        """Extract project information from PDF file"""
        logger.info(f"Extracting data from PDF: {pdf_path}")
        
        try:
            # Try pdfplumber first (better for tables and complex layouts)
            text_content = self._extract_with_pdfplumber(pdf_path)
            
            if not text_content:
                # Fallback to PyPDF2
                text_content = self._extract_with_pypdf2(pdf_path)
            
            if not text_content:
                logger.error(f"Could not extract text from PDF: {pdf_path}")
                return ProjectInfo(name=f"PDF: {Path(pdf_path).name}")
            
            # Parse extracted text
            project_info = self._parse_project_info(text_content)
            project_info.openings = self._parse_openings(text_content)
            
            logger.info(f"Successfully extracted {len(project_info.openings)} openings from PDF")
            return project_info
            
        except Exception as e:
            logger.error(f"Error extracting from PDF {pdf_path}: {e}")
            return ProjectInfo(name=f"Error processing: {Path(pdf_path).name}")
    
    def _extract_with_pdfplumber(self, pdf_path: str) -> str:
        """Extract text using pdfplumber (better for tables)"""
        try:
            text_content = ""
            
            with pdfplumber.open(pdf_path) as pdf:
                for page in pdf.pages:
                    # Extract text
                    page_text = page.extract_text()
                    if page_text:
                        text_content += page_text + "\n"
                    
                    # Extract tables
                    tables = page.extract_tables()
                    for table in tables:
                        # Convert table to text format
                        for row in table:
                            if row:
                                text_content += " | ".join(str(cell) if cell else "" for cell in row) + "\n"
            
            return text_content
            
        except Exception as e:
            logger.error(f"Error with pdfplumber extraction: {e}")
            return ""
    
    def _extract_with_pypdf2(self, pdf_path: str) -> str:
        """Extract text using PyPDF2 (fallback)"""
        try:
            text_content = ""
            
            with open(pdf_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                
                for page in pdf_reader.pages:
                    text_content += page.extract_text() + "\n"
            
            return text_content
            
        except Exception as e:
            logger.error(f"Error with PyPDF2 extraction: {e}")
            return ""
    
    def _parse_project_info(self, text: str) -> ProjectInfo:
        """Extract project metadata from text"""
        project_info = ProjectInfo(name="Unknown Project")
        
        # Extract project name
        if match := self.opening_patterns['project_name'].search(text):
            project_info.name = match.group(1).strip()
        
        # Extract director
        if match := self.opening_patterns['director'].search(text):
            project_info.director = match.group(1).strip()
        
        # Extract architect
        if match := self.opening_patterns['architect'].search(text):
            project_info.architect = match.group(1).strip()
        
        # Extract date
        if match := self.opening_patterns['date'].search(text):
            project_info.date = match.group(1).strip()
        
        # Extract revision
        if match := self.opening_patterns['revision'].search(text):
            project_info.revision = match.group(1).strip()
        
        return project_info
    
    def _parse_openings(self, text: str) -> List[Opening]:
        """Parse opening specifications from text"""
        openings = []
        
        # Split text into sections that might contain opening info
        # Look for lines that start with AL codes
        opening_sections = re.split(r'\n(?=AL\d+)', text, flags=re.MULTILINE)
        
        for i, section in enumerate(opening_sections):
            if not section.strip():
                continue
                
            opening = self._parse_single_opening(section, i)
            if opening:
                openings.append(opening)
        
        # If no AL codes found, try to parse from structured table format
        if not openings:
            openings = self._parse_table_format(text)
        
        return openings
    
    def _parse_single_opening(self, section_text: str, index: int) -> Optional[Opening]:
        """Parse a single opening from a text section"""
        try:
            # Extract opening code
            code_match = self.opening_patterns['opening_code'].search(section_text)
            code = code_match.group(0) if code_match else f"OPENING_{index}"
            
            # Determine opening type
            opening_type = self._determine_opening_type(section_text)
            
            # Extract dimensions
            width_cm, height_cm = self._extract_dimensions(section_text)
            if width_cm is None or height_cm is None:
                logger.warning(f"Could not extract dimensions for {code}")
                return None
            
            # Extract quantities
            qty_left, qty_right = self._extract_quantities(section_text)
            
            # Extract location/room
            location = self._extract_location(section_text)
            
            # Extract material information
            material_series, material_color = self._extract_material_info(section_text)
            
            # Extract glass type
            glass_type = self._extract_glass_type(section_text)
            
            # Extract hardware
            hardware_items = self._extract_hardware(section_text)
            
            # Extract observations
            observations = self._extract_observations(section_text)
            
            # Create opening object
            opening = Opening(
                code=code,
                description=self._generate_description(opening_type, width_cm, height_cm, location),
                opening_type=opening_type,
                width_cm=width_cm,
                height_cm=height_cm,
                quantity_left=qty_left,
                quantity_right=qty_right,
                material_series=material_series,
                material_color=material_color,
                glass_type=glass_type,
                hardware_items=hardware_items,
                location=location,
                observations=observations
            )
            
            return opening
            
        except Exception as e:
            logger.error(f"Error parsing opening from section: {e}")
            return None
    
    def _determine_opening_type(self, text: str) -> OpeningType:
        """Determine the type of opening from text"""
        text_lower = text.lower()
        
        if 'antipánico' in text_lower or 'antipánico' in text_lower:
            return OpeningType.PANIC_DOOR
        elif 'puerta' in text_lower:
            return OpeningType.DOOR
        elif 'ventana' in text_lower:
            return OpeningType.WINDOW
        elif 'cerramiento' in text_lower:
            return OpeningType.CLOSURE
        
        # Default to door
        return OpeningType.DOOR
    
    def _extract_dimensions(self, text: str) -> Tuple[Optional[float], Optional[float]]:
        """Extract width and height dimensions"""
        # Try primary dimension pattern
        match = self.opening_patterns['dimensions'].search(text)
        if match:
            return float(match.group(1)), float(match.group(2))
        
        # Try alternative pattern
        match = self.opening_patterns['dimensions_alt'].search(text)
        if match:
            return float(match.group(1)), float(match.group(2))
        
        return None, None
    
    def _extract_quantities(self, text: str) -> Tuple[int, int]:
        """Extract left and right quantities"""
        match = self.opening_patterns['quantity'].search(text)
        if match:
            return int(match.group(1)), int(match.group(2))
        
        # Default to 1 of each if not specified
        return 1, 1
    
    def _extract_location(self, text: str) -> Optional[str]:
        """Extract location/room information"""
        match = self.opening_patterns['location'].search(text)
        if match:
            return match.group(1).strip()
        return None
    
    def _extract_material_info(self, text: str) -> Tuple[Optional[MaterialSeries], Optional[str]]:
        """Extract material series and color"""
        material_series = None
        material_color = None
        
        # Check for Serie Gala
        if 'serie gala' in text.lower():
            material_series = MaterialSeries.GALA_66
        elif 'mdf' in text.lower():
            material_series = MaterialSeries.MDF_18MM
        
        # Extract color information
        color_patterns = [
            r'anolok\s+(\w+)',
            r'melamínico\s+(\w+)',
            r'color[:\s]+(\w+)'
        ]
        
        for pattern in color_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                material_color = match.group(1)
                break
        
        return material_series, material_color
    
    def _extract_glass_type(self, text: str) -> Optional[GlassType]:
        """Extract glass type"""
        glass_match = self.opening_patterns['glass_type'].search(text)
        if glass_match:
            glass_text = glass_match.group(1).lower()
            if 'flotado' in glass_text:
                return GlassType.FLOAT_TRANSPARENT
            elif 'templado' in glass_text:
                return GlassType.TEMPERED
            elif 'laminado' in glass_text:
                return GlassType.LAMINATED
        
        return None
    
    def _extract_hardware(self, text: str) -> List[HardwareItem]:
        """Extract hardware items from text"""
        hardware_items = []
        
        hardware_match = self.opening_patterns['hardware'].search(text)
        if not hardware_match:
            return hardware_items
        
        hardware_text = hardware_match.group(1)
        
        # Common hardware patterns
        hardware_patterns = {
            'brazo hidráulico': r'brazo\s+hidráulico',
            'barra antipánico': r'barra\s+antipánico',
            'bisagras': r'(\d+)\s+bisagras',
            'cerradura': r'cerradura',
            'cierre interior': r'cierre\s+interior',
            'pasador metálico': r'pasador\s+metálico',
            'bisagras acero inoxidable': r'bisagras\s+acero\s+inoxidable'
        }
        
        for item_name, pattern in hardware_patterns.items():
            match = re.search(pattern, hardware_text, re.IGNORECASE)
            if match:
                # Extract quantity if specified (for bisagras)
                quantity = 1
                if 'bisagras' in item_name and match.groups():
                    try:
                        quantity = int(match.group(1))
                    except (ValueError, IndexError):
                        quantity = 1
                
                hardware_items.append(HardwareItem(
                    name=item_name,
                    quantity=quantity
                ))
        
        return hardware_items
    
    def _extract_observations(self, text: str) -> Optional[str]:
        """Extract observations/notes"""
        patterns = [
            r'observaciones[:\s]+([^\n]+)',
            r'notas[:\s]+([^\n]+)',
            r'nota[:\s]+([^\n]+)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        
        return None
    
    def _generate_description(self, opening_type: OpeningType, width: float, height: float, location: Optional[str]) -> str:
        """Generate a descriptive name for the opening"""
        type_names = {
            OpeningType.DOOR: "Puerta",
            OpeningType.PANIC_DOOR: "Puerta antipánico", 
            OpeningType.WINDOW: "Ventana",
            OpeningType.CLOSURE: "Cerramiento"
        }
        
        base_desc = f"{type_names.get(opening_type, 'Abertura')} {width:.0f}x{height:.0f}cm"
        
        if location:
            base_desc += f" - {location}"
        
        return base_desc
    
    def _parse_table_format(self, text: str) -> List[Opening]:
        """Parse openings from table format (fallback method)"""
        openings = []
        
        # Look for table-like structure with | separators
        lines = text.split('\n')
        
        for line in lines:
            if '|' in line and any(pattern in line.lower() for pattern in ['al0', 'puerta', 'ventana']):
                # This looks like a table row
                cells = [cell.strip() for cell in line.split('|')]
                
                if len(cells) >= 4:  # Minimum expected columns
                    opening = self._parse_table_row(cells)
                    if opening:
                        openings.append(opening)
        
        return openings
    
    def _parse_table_row(self, cells: List[str]) -> Optional[Opening]:
        """Parse a single table row into an Opening"""
        try:
            # This is a simplified parser for table format
            # Would need to be adapted based on actual table structure
            
            code = cells[0] if cells[0] and 'AL' in cells[0].upper() else f"ROW_{len(cells)}"
            description = cells[1] if len(cells) > 1 else "Table opening"
            
            # Look for dimensions in any cell
            width_cm, height_cm = None, None
            for cell in cells:
                if cell:
                    dims = self._extract_dimensions(cell)
                    if dims[0] and dims[1]:
                        width_cm, height_cm = dims
                        break
            
            if not width_cm or not height_cm:
                return None
            
            opening = Opening(
                code=code,
                description=description,
                opening_type=OpeningType.DOOR,  # Default
                width_cm=width_cm,
                height_cm=height_cm,
                quantity_left=1,
                quantity_right=0
            )
            
            return opening
            
        except Exception as e:
            logger.error(f"Error parsing table row: {e}")
            return None
    
    def extract_sample_data(self) -> ProjectInfo:
        """Extract the sample data mentioned in the proposal for testing"""
        # This recreates the sample data from the proposal
        project_info = ProjectInfo(
            name="Polo Tecnológico Pando",
            director="Arq. Horacio Flora",
            architect="Arq. Diego Ferrando", 
            date="05/2025",
            revision="Emisión para licitación"
        )
        
        # Sample openings from proposal
        sample_openings = [
            Opening(
                code="AL05",
                description="Puerta batiente antipánico (SSHH Acceso/Laboratorio N°12)",
                opening_type=OpeningType.PANIC_DOOR,
                width_cm=100,
                height_cm=215,
                quantity_left=1,
                quantity_right=1,
                material_series=MaterialSeries.GALA_66,
                material_color="Anolok Blanco",
                glass_type=GlassType.FLOAT_TRANSPARENT,
                hardware_items=[
                    HardwareItem(name="Brazo hidráulico", quantity=1),
                    HardwareItem(name="Barra antipánico", quantity=1),
                    HardwareItem(name="Bisagras", quantity=6)
                ],
                location="SSHH Acceso/Laboratorio N°12",
                observations="Amure con grapas"
            ),
            Opening(
                code="AL01",
                description="Puerta batiente con cerradura",
                opening_type=OpeningType.DOOR,
                width_cm=80,
                height_cm=215,
                quantity_left=1,
                quantity_right=1,
                material_series=MaterialSeries.GALA_66,
                hardware_items=[
                    HardwareItem(name="Brazo hidráulico", quantity=1),
                    HardwareItem(name="Bisagras", quantity=4)
                ]
            ),
            Opening(
                code="AL02",
                description="Puerta batiente (SSHH Vestuario)",
                opening_type=OpeningType.DOOR,
                width_cm=75,
                height_cm=215,
                quantity_left=1,
                quantity_right=1,
                hardware_items=[
                    HardwareItem(name="Cierre interior", quantity=1),
                    HardwareItem(name="Bisagras", quantity=4)
                ],
                location="SSHH Vestuario"
            ),
            Opening(
                code="AL03", 
                description="Puerta batiente (SSHH Ducha)",
                opening_type=OpeningType.DOOR,
                width_cm=75,
                height_cm=215,
                quantity_left=1,
                quantity_right=1,
                hardware_items=[
                    HardwareItem(name="Cierre interior", quantity=1),
                    HardwareItem(name="Bisagras", quantity=4)
                ],
                location="SSHH Ducha"
            ),
            Opening(
                code="AL04",
                description="Cerramiento MDF (SSHH Damas)", 
                opening_type=OpeningType.CLOSURE,
                width_cm=71.5,
                height_cm=184,
                quantity_left=1,
                quantity_right=0,
                material_series=MaterialSeries.MDF_18MM,
                material_color="Melamínico Blanco",
                hardware_items=[
                    HardwareItem(name="Bisagras acero inoxidable", quantity=1),
                    HardwareItem(name="Pasador metálico", quantity=1)
                ],
                location="SSHH Damas",
                tube_dimensions="tubo 50x50 mm",
                observations="Anclajes con tacos expansivos"
            )
        ]
        
        project_info.openings = sample_openings
        return project_info


def test_pdf_extractor():
    """Test function for the PDF extractor"""
    extractor = PDFExtractor()
    
    # Test with sample data
    sample_data = extractor.extract_sample_data()
    print(f"Sample project: {sample_data.name}")
    print(f"Total openings: {len(sample_data.openings)}")
    
    for opening in sample_data.openings:
        print(f"- {opening.code}: {opening.description}")
        print(f"  Dimensions: {opening.width_cm} x {opening.height_cm} cm")
        print(f"  Area: {opening.get_area_m2():.2f} m²")
        print(f"  Hardware items: {len(opening.hardware_items)}")
        print()


if __name__ == "__main__":
    test_pdf_extractor()