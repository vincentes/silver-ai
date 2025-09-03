"""
NLP Analysis module for extracting CAD specifications using AI
"""
import logging
import json
from typing import List, Dict, Any, Optional
import openai
import spacy
from spacy import displacy

from app.config import Config
from app.models import ExtractedData, ProjectInfo, Opening, Dimensions, Hardware, OpeningType
from app.pdf_extractor import PDFExtractor

logger = logging.getLogger(__name__)

class NLPAnalyzer:
    """AI-powered NLP analyzer for CAD specification extraction"""
    
    def __init__(self):
        self.nlp = None
        self.pdf_extractor = PDFExtractor()
        self.openai_client = None
    
    async def initialize(self):
        """Initialize NLP models and AI services"""
        try:
            # Initialize spaCy model (Spanish language support)
            try:
                self.nlp = spacy.load("es_core_news_sm")
                logger.info("Spanish spaCy model loaded successfully")
            except OSError:
                logger.warning("Spanish spaCy model not found, using English model")
                self.nlp = spacy.load("en_core_web_sm")
            
            # Initialize OpenAI client
            if Config.OPENAI_API_KEY:
                openai.api_key = Config.OPENAI_API_KEY
                self.openai_client = openai
                logger.info("OpenAI client initialized")
            
        except Exception as e:
            logger.error(f"Failed to initialize NLP components: {e}")
            raise
    
    async def extract_cad_data(self, email_text: str, attachments: List[str] = None) -> ExtractedData:
        """
        Extract structured CAD data from email text and attachments
        """
        try:
            logger.info("Starting CAD data extraction")
            
            # Process attachments (PDFs)
            pdf_data = {}
            if attachments:
                pdf_data = await self.pdf_extractor.extract_from_multiple_pdfs(attachments)
            
            # Combine email text with PDF text
            combined_text = email_text
            if pdf_data.get('raw_text'):
                combined_text += "\n\n" + pdf_data['raw_text']
            
            # Use AI to extract structured data
            if self.openai_client and Config.OPENAI_API_KEY:
                structured_data = await self._extract_with_openai(combined_text, pdf_data)
            else:
                # Fallback to spaCy-based extraction
                structured_data = await self._extract_with_spacy(combined_text, pdf_data)
            
            # Validate and clean extracted data
            validated_data = await self._validate_and_clean(structured_data)
            
            return ExtractedData(**validated_data)
            
        except Exception as e:
            logger.error(f"CAD data extraction failed: {e}")
            # Return empty structure with error info
            return ExtractedData(
                project_info=ProjectInfo(name="Error extracting project info"),
                openings=[],
                confidence_score=0.0
            )
    
    async def _extract_with_openai(self, text: str, pdf_data: Dict) -> Dict[str, Any]:
        """Extract CAD data using OpenAI API"""
        try:
            # Create a detailed prompt for CAD data extraction
            prompt = self._create_extraction_prompt(text)
            
            response = await self.openai_client.ChatCompletion.acreate(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": "You are an expert in CAD specifications and construction budgets. Extract structured data from Spanish construction documents with high accuracy."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,  # Low temperature for consistent extraction
                max_tokens=2000
            )
            
            # Parse the JSON response
            extracted_data = json.loads(response.choices[0].message.content)
            
            # Add confidence score based on OpenAI extraction
            extracted_data['confidence_score'] = 0.9  # High confidence for AI extraction
            
            return extracted_data
            
        except Exception as e:
            logger.error(f"OpenAI extraction failed: {e}")
            # Fallback to spaCy extraction
            return await self._extract_with_spacy(text, pdf_data)
    
    def _create_extraction_prompt(self, text: str) -> str:
        """Create a detailed prompt for OpenAI CAD data extraction"""
        return f"""
Extract structured data from this Spanish CAD specification document. Return a JSON object with the following structure:

{{
    "project_info": {{
        "name": "project name",
        "director": "project director name",
        "architect": "architect name", 
        "date": "project date",
        "revision": "document revision"
    }},
    "openings": [
        {{
            "code": "opening code (e.g. AL05)",
            "type": "puerta_batiente|puerta_antipanico|cerramiento|ventana",
            "location": "location description",
            "dimensions": {{
                "width_cm": numerical_width_in_cm,
                "height_cm": numerical_height_in_cm
            }},
            "quantity": total_number_of_units,
            "material": "material specification",
            "glass_type": "glass type if applicable",
            "hardware": [
                {{
                    "type": "hardware type",
                    "quantity": number,
                    "description": "full description"
                }}
            ],
            "observations": "additional notes"
        }}
    ]
}}

Document text:
{text}

Important notes:
- Extract dimensions always in centimeters (cm)
- For quantity, sum IZ (left) + DER (right) quantities
- Identify hardware types like: brazo hidráulico, barra antipánico, bisagras, cerradura
- Return only valid JSON, no additional text
"""
    
    async def _extract_with_spacy(self, text: str, pdf_data: Dict) -> Dict[str, Any]:
        """Extract CAD data using spaCy NLP"""
        try:
            doc = self.nlp(text)
            
            # Extract entities and patterns
            project_info = self._extract_project_with_spacy(doc)
            openings = self._extract_openings_with_spacy(doc)
            
            # Use PDF data to supplement spaCy extraction
            if pdf_data.get('structured_data'):
                pdf_structured = pdf_data['structured_data']
                if not project_info.get('name') and pdf_structured.get('project_info'):
                    project_info.update(pdf_structured['project_info'])
                
                if not openings and pdf_structured.get('openings'):
                    openings = pdf_structured['openings']
            
            return {
                'project_info': project_info,
                'openings': openings,
                'confidence_score': 0.7  # Medium confidence for spaCy extraction
            }
            
        except Exception as e:
            logger.error(f"spaCy extraction failed: {e}")
            # Return minimal structure
            return {
                'project_info': {'name': 'Unknown Project'},
                'openings': [],
                'confidence_score': 0.1
            }
    
    def _extract_project_with_spacy(self, doc) -> Dict[str, Any]:
        """Extract project info using spaCy NER"""
        project_info = {}
        
        # Look for organization names, people, dates
        for ent in doc.ents:
            if ent.label_ == "ORG" and not project_info.get('name'):
                project_info['name'] = ent.text
            elif ent.label_ == "PERSON":
                if 'director' in ent.sent.text.lower() and not project_info.get('director'):
                    project_info['director'] = ent.text
                elif 'arquitecto' in ent.sent.text.lower() and not project_info.get('architect'):
                    project_info['architect'] = ent.text
            elif ent.label_ == "DATE" and not project_info.get('date'):
                project_info['date'] = ent.text
        
        return project_info
    
    def _extract_openings_with_spacy(self, doc) -> List[Dict[str, Any]]:
        """Extract opening data using spaCy patterns"""
        openings = []
        
        # Use pattern matching for structured extraction
        # This would be more complex in a full implementation
        sentences = [sent.text for sent in doc.sents]
        
        for sentence in sentences:
            if re.search(r'AL\d{2}', sentence):
                opening_data = self.pdf_extractor._parse_opening_section(sentence)
                if opening_data:
                    openings.append(opening_data)
        
        return openings
    
    async def _validate_and_clean(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate and clean extracted data"""
        try:
            # Ensure we have the required structure
            validated = {
                'project_info': data.get('project_info', {}),
                'openings': data.get('openings', []),
                'confidence_score': data.get('confidence_score', 0.0)
            }
            
            # Validate project info
            project_info = validated['project_info']
            if not project_info.get('name'):
                project_info['name'] = "Unknown Project"
            
            # Validate and clean openings
            cleaned_openings = []
            for opening in validated['openings']:
                if self._validate_opening(opening):
                    cleaned_openings.append(self._clean_opening(opening))
            
            validated['openings'] = cleaned_openings
            
            return validated
            
        except Exception as e:
            logger.error(f"Data validation failed: {e}")
            return {
                'project_info': {'name': 'Validation Error'},
                'openings': [],
                'confidence_score': 0.0
            }
    
    def _validate_opening(self, opening: Dict[str, Any]) -> bool:
        """Validate individual opening data"""
        required_fields = ['code', 'dimensions']
        for field in required_fields:
            if not opening.get(field):
                return False
        
        # Validate dimensions
        dims = opening.get('dimensions', {})
        if not (dims.get('width_cm') and dims.get('height_cm')):
            return False
        
        return True
    
    def _clean_opening(self, opening: Dict[str, Any]) -> Dict[str, Any]:
        """Clean and standardize opening data"""
        cleaned = {
            'code': opening.get('code', '').upper(),
            'type': opening.get('type', 'puerta_batiente'),
            'location': opening.get('location', ''),
            'dimensions': opening.get('dimensions', {}),
            'quantity': max(1, opening.get('quantity', 1)),
            'material': opening.get('material', '').strip(),
            'glass_type': opening.get('glass_type', ''),
            'hardware': opening.get('hardware', []),
            'observations': opening.get('observations', '')
        }
        
        return cleaned