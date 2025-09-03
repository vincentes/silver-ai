import imaplib
import email
import os
import re
from typing import List, Dict, Optional, Tuple
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
import smtplib
import spacy
from datetime import datetime
import logging
from pathlib import Path

from models import EmailRequest, ProjectInfo, Opening, OpeningType, MaterialSeries, HardwareItem
from config import settings

# Set up logging
logging.basicConfig(level=getattr(logging, settings.LOG_LEVEL))
logger = logging.getLogger(__name__)


class EmailAnalyzer:
    """Handles email processing and NLP analysis for budget requests"""
    
    def __init__(self):
        self.nlp = None
        self._load_nlp_model()
        
        # Create directories if they don't exist
        Path(settings.UPLOAD_DIR).mkdir(exist_ok=True)
        Path(settings.PROCESSED_DIR).mkdir(exist_ok=True)
        
    def _load_nlp_model(self):
        """Load SpaCy NLP model for Spanish text processing"""
        try:
            # Try to load Spanish model
            self.nlp = spacy.load("es_core_news_sm")
        except OSError:
            logger.warning("Spanish SpaCy model not found. Install with: python -m spacy download es_core_news_sm")
            try:
                # Fallback to English model
                self.nlp = spacy.load("en_core_web_sm")
            except OSError:
                logger.error("No SpaCy model found. Install with: python -m spacy download en_core_web_sm")
                self.nlp = None
    
    def connect_to_email(self) -> imaplib.IMAP4_SSL:
        """Connect to email server"""
        try:
            mail = imaplib.IMAP4_SSL(settings.EMAIL_HOST, settings.EMAIL_PORT)
            mail.login(settings.EMAIL_USERNAME, settings.EMAIL_PASSWORD)
            mail.select('inbox')
            logger.info("Successfully connected to email server")
            return mail
        except Exception as e:
            logger.error(f"Failed to connect to email: {e}")
            raise
    
    def fetch_unread_emails(self) -> List[EmailRequest]:
        """Fetch unread emails from inbox"""
        emails = []
        
        try:
            mail = self.connect_to_email()
            
            # Search for unread emails
            status, messages = mail.search(None, 'UNSEEN')
            
            if status != 'OK':
                logger.error("Failed to search for emails")
                return emails
            
            # Get email IDs
            email_ids = messages[0].split()
            
            for email_id in email_ids:
                try:
                    # Fetch email
                    status, msg_data = mail.fetch(email_id, '(RFC822)')
                    
                    if status != 'OK':
                        continue
                    
                    # Parse email
                    msg = email.message_from_bytes(msg_data[0][1])
                    email_req = self._parse_email(msg)
                    
                    if email_req:
                        emails.append(email_req)
                        
                except Exception as e:
                    logger.error(f"Error processing email {email_id}: {e}")
                    continue
            
            mail.close()
            mail.logout()
            
        except Exception as e:
            logger.error(f"Error fetching emails: {e}")
            
        logger.info(f"Fetched {len(emails)} unread emails")
        return emails
    
    def _parse_email(self, msg: email.message.EmailMessage) -> Optional[EmailRequest]:
        """Parse email message into EmailRequest object"""
        try:
            sender = msg.get('From', '')
            subject = msg.get('Subject', '')
            
            # Extract email body
            body = ""
            attachments = []
            
            if msg.is_multipart():
                for part in msg.walk():
                    content_type = part.get_content_type()
                    content_disposition = str(part.get("Content-Disposition"))
                    
                    # Extract text body
                    if content_type == "text/plain" and "attachment" not in content_disposition:
                        body = part.get_payload(decode=True).decode('utf-8', errors='ignore')
                    
                    # Extract attachments
                    elif "attachment" in content_disposition:
                        filename = part.get_filename()
                        if filename:
                            # Save attachment
                            attachment_path = self._save_attachment(part, filename)
                            if attachment_path:
                                attachments.append(attachment_path)
            else:
                body = msg.get_payload(decode=True).decode('utf-8', errors='ignore')
            
            return EmailRequest(
                sender_email=self._extract_email_address(sender),
                subject=subject,
                body=body,
                attachments=attachments
            )
            
        except Exception as e:
            logger.error(f"Error parsing email: {e}")
            return None
    
    def _extract_email_address(self, from_field: str) -> str:
        """Extract clean email address from From field"""
        # Use regex to extract email from "Name <email@domain.com>" format
        email_match = re.search(r'<(.+?)>', from_field)
        if email_match:
            return email_match.group(1)
        
        # If no angle brackets, assume it's already clean
        return from_field.strip()
    
    def _save_attachment(self, part: email.message.EmailMessage, filename: str) -> Optional[str]:
        """Save email attachment to disk"""
        try:
            # Create unique filename with timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            safe_filename = f"{timestamp}_{filename}"
            attachment_path = os.path.join(settings.UPLOAD_DIR, safe_filename)
            
            # Save file
            with open(attachment_path, 'wb') as f:
                f.write(part.get_payload(decode=True))
            
            logger.info(f"Saved attachment: {attachment_path}")
            return attachment_path
            
        except Exception as e:
            logger.error(f"Error saving attachment {filename}: {e}")
            return None
    
    def analyze_email_content(self, email_request: EmailRequest) -> ProjectInfo:
        """Analyze email content using NLP to extract project information"""
        logger.info(f"Analyzing email from {email_request.sender_email}")
        
        # Initialize project info
        project_info = ProjectInfo(
            name=self._extract_project_name(email_request),
            client_email=email_request.sender_email
        )
        
        # Combine email subject and body for analysis
        full_text = f"{email_request.subject} {email_request.body}"
        
        # Extract key information using NLP and regex patterns
        project_info.director = self._extract_director(full_text)
        project_info.architect = self._extract_architect(full_text)
        project_info.date = self._extract_date(full_text)
        
        # Analyze text for opening requirements (if mentioned in email)
        opening_mentions = self._extract_opening_mentions(full_text)
        project_info.openings.extend(opening_mentions)
        
        return project_info
    
    def _extract_project_name(self, email_request: EmailRequest) -> str:
        """Extract project name from email subject or body"""
        subject = email_request.subject.lower()
        
        # Common patterns for project names in Spanish
        project_patterns = [
            r'proyecto\s+([^,\n]+)',
            r'obra\s+([^,\n]+)',
            r'presupuesto\s+para\s+([^,\n]+)',
            r'cotización\s+([^,\n]+)'
        ]
        
        for pattern in project_patterns:
            match = re.search(pattern, subject, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        
        # If no specific pattern found, use subject as project name
        return email_request.subject[:100]  # Limit length
    
    def _extract_director(self, text: str) -> Optional[str]:
        """Extract director information"""
        patterns = [
            r'director[:\s]+([^,\n]+)',
            r'arq\.\s*([^,\n]+(?:flora|director))',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        return None
    
    def _extract_architect(self, text: str) -> Optional[str]:
        """Extract architect information"""
        patterns = [
            r'arquitecto[:\s]+([^,\n]+)',
            r'arq\.\s*([^,\n]+(?!flora|director))',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        return None
    
    def _extract_date(self, text: str) -> Optional[str]:
        """Extract project date"""
        # Look for dates in various formats
        date_patterns = [
            r'fecha[:\s]+([0-9]{1,2}[\/\-][0-9]{1,2}[\/\-][0-9]{2,4})',
            r'([0-9]{1,2}[\/\-][0-9]{4})',
            r'([0-9]{2,4}[\/\-][0-9]{1,2}[\/\-][0-9]{1,2})'
        ]
        
        for pattern in date_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        return None
    
    def _extract_opening_mentions(self, text: str) -> List[Opening]:
        """Extract opening requirements mentioned in email text"""
        openings = []
        
        # Look for dimension patterns like "100cm x 215cm" or "100 x 215"
        dimension_patterns = [
            r'(\d+)\s*(?:cm)?\s*x\s*(\d+)\s*(?:cm)?',
            r'ancho[:\s]+(\d+)\s*cm.*alto[:\s]+(\d+)\s*cm',
            r'medidas?[:\s]+(\d+)\s*x\s*(\d+)'
        ]
        
        for i, pattern in enumerate(dimension_patterns):
            matches = re.findall(pattern, text, re.IGNORECASE)
            for j, match in enumerate(matches):
                width, height = float(match[0]), float(match[1])
                
                # Create generic opening from email mention
                opening = Opening(
                    code=f"EMAIL_{i}_{j}",
                    description=f"Opening mentioned in email - {width}x{height}cm",
                    opening_type=OpeningType.DOOR,  # Default assumption
                    width_cm=width,
                    height_cm=height,
                    quantity_left=1,  # Default quantity
                )
                openings.append(opening)
        
        return openings
    
    def send_response_email(self, to_email: str, subject: str, body: str, attachments: List[str] = None) -> bool:
        """Send automated response email with estimates"""
        try:
            # Create message
            msg = MIMEMultipart()
            msg['From'] = settings.SMTP_USERNAME
            msg['To'] = to_email
            msg['Subject'] = subject
            
            # Add body
            msg.attach(MIMEText(body, 'html'))
            
            # Add attachments
            if attachments:
                for file_path in attachments:
                    if os.path.exists(file_path):
                        with open(file_path, 'rb') as attachment:
                            part = MIMEBase('application', 'octet-stream')
                            part.set_payload(attachment.read())
                            encoders.encode_base64(part)
                            part.add_header(
                                'Content-Disposition',
                                f'attachment; filename= {os.path.basename(file_path)}'
                            )
                            msg.attach(part)
            
            # Send email
            server = smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT)
            server.starttls()
            server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
            server.send_message(msg)
            server.quit()
            
            logger.info(f"Response email sent to {to_email}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send email to {to_email}: {e}")
            return False
    
    def extract_project_keywords(self, text: str) -> Dict[str, List[str]]:
        """Extract relevant keywords for project analysis using NLP"""
        if not self.nlp:
            return {}
        
        doc = self.nlp(text)
        
        keywords = {
            'materials': [],
            'measurements': [],
            'locations': [],
            'hardware': [],
            'opening_types': []
        }
        
        # Material keywords
        material_terms = ['aluminio', 'gala', 'mdf', 'melamínico', 'anolok', 'vidrio', 'flotado']
        
        # Hardware keywords  
        hardware_terms = ['bisagras', 'brazo hidráulico', 'cerradura', 'antipánico', 'pasador']
        
        # Opening type keywords
        opening_terms = ['puerta', 'ventana', 'cerramiento', 'abertura']
        
        # Location keywords
        location_terms = ['laboratorio', 'vestuario', 'ducha', 'acceso', 'sshh']
        
        for token in doc:
            text_lower = token.text.lower()
            
            if any(term in text_lower for term in material_terms):
                keywords['materials'].append(token.text)
            elif any(term in text_lower for term in hardware_terms):
                keywords['hardware'].append(token.text)
            elif any(term in text_lower for term in opening_terms):
                keywords['opening_types'].append(token.text)
            elif any(term in text_lower for term in location_terms):
                keywords['locations'].append(token.text)
            elif re.match(r'\d+(?:\.\d+)?\s*(?:cm|m)', text_lower):
                keywords['measurements'].append(token.text)
        
        return keywords
    
    def generate_response_template(self, project_estimate) -> str:
        """Generate HTML response email template"""
        html_template = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <title>Presupuesto Automático</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .header {{ background-color: #f0f8ff; padding: 20px; border-radius: 5px; }}
                .estimate-table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
                .estimate-table th, .estimate-table td {{ 
                    border: 1px solid #ddd; padding: 12px; text-align: left; 
                }}
                .estimate-table th {{ background-color: #f2f2f2; }}
                .total-row {{ background-color: #e6f3ff; font-weight: bold; }}
                .footer {{ margin-top: 30px; font-size: 12px; color: #666; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h2>Presupuesto Automático - {project_estimate.project_info.name}</h2>
                <p><strong>Proyecto:</strong> {project_estimate.project_info.name}</p>
                <p><strong>Fecha de cotización:</strong> {project_estimate.created_at.strftime('%d/%m/%Y %H:%M')}</p>
                {f"<p><strong>Director:</strong> {project_estimate.project_info.director}</p>" if project_estimate.project_info.director else ""}
                {f"<p><strong>Arquitecto:</strong> {project_estimate.project_info.architect}</p>" if project_estimate.project_info.architect else ""}
            </div>
            
            <h3>Detalle de Aberturas</h3>
            <table class="estimate-table">
                <thead>
                    <tr>
                        <th>Código</th>
                        <th>Descripción</th>
                        <th>Dimensiones (cm)</th>
                        <th>Cantidad</th>
                        <th>Área (m²)</th>
                        <th>Costo Unitario (USD)</th>
                        <th>Costo Total (USD)</th>
                    </tr>
                </thead>
                <tbody>
        """
        
        for estimate in project_estimate.opening_estimates:
            opening = estimate.opening
            html_template += f"""
                    <tr>
                        <td>{opening.code}</td>
                        <td>{opening.description}</td>
                        <td>{opening.width_cm} x {opening.height_cm}</td>
                        <td>{opening.get_total_quantity()}</td>
                        <td>{opening.get_area_m2():.2f}</td>
                        <td>${estimate.unit_cost:.2f}</td>
                        <td>${estimate.total_cost:.2f}</td>
                    </tr>
            """
        
        html_template += f"""
                    <tr class="total-row">
                        <td colspan="6"><strong>TOTAL PROYECTO</strong></td>
                        <td><strong>${project_estimate.total_project_cost:.2f}</strong></td>
                    </tr>
                </tbody>
            </table>
            
            <h3>Desglose de Costos</h3>
            <table class="estimate-table">
                <thead>
                    <tr>
                        <th>Concepto</th>
                        <th>Costo (USD)</th>
                    </tr>
                </thead>
                <tbody>
        """
        
        total_aluminum = sum(est.cost_breakdown.aluminum_cost for est in project_estimate.opening_estimates)
        total_glass = sum(est.cost_breakdown.glass_cost for est in project_estimate.opening_estimates)
        total_hardware = sum(est.cost_breakdown.hardware_cost for est in project_estimate.opening_estimates)
        total_labor = sum(est.cost_breakdown.labor_cost for est in project_estimate.opening_estimates)
        
        html_template += f"""
                    <tr><td>Aluminio</td><td>${total_aluminum:.2f}</td></tr>
                    <tr><td>Vidrio</td><td>${total_glass:.2f}</td></tr>
                    <tr><td>Herrajes</td><td>${total_hardware:.2f}</td></tr>
                    <tr><td>Mano de obra</td><td>${total_labor:.2f}</td></tr>
                    <tr class="total-row">
                        <td><strong>TOTAL</strong></td>
                        <td><strong>${project_estimate.total_project_cost:.2f}</strong></td>
                    </tr>
                </tbody>
            </table>
            
            <div class="footer">
                <p><em>Este es un presupuesto automático preliminar. Las estimaciones están basadas en reglas predefinidas y pueden requerir ajustes según especificaciones exactas del proyecto.</em></p>
                <p><em>Para cotizaciones finales o modificaciones, por favor contacte a nuestro equipo.</em></p>
                <p>Generado automáticamente el {datetime.now().strftime('%d/%m/%Y a las %H:%M')}</p>
            </div>
        </body>
        </html>
        """
        
        return html_template


# Utility functions for testing and manual processing
def analyze_sample_email(email_text: str) -> ProjectInfo:
    """Analyze sample email text for testing purposes"""
    analyzer = EmailAnalyzer()
    
    # Create a mock email request
    email_request = EmailRequest(
        sender_email="test@example.com",
        subject="Presupuesto ventanas proyecto",
        body=email_text
    )
    
    return analyzer.analyze_email_content(email_request)


if __name__ == "__main__":
    # Example usage
    analyzer = EmailAnalyzer()
    print("Email analyzer initialized")
    
    # Test with sample data from the proposal
    sample_text = """
    Proyecto: Polo Tecnológico Pando
    Director: Arq. Horacio Flora  
    Arquitecto: Arq. Diego Ferrando
    Fecha: 05/2025
    
    Necesitamos presupuesto para las siguientes aberturas:
    - Puerta de 100cm x 215cm para laboratorio
    - Ventana de 80cm x 215cm 
    - Cerramiento MDF 75cm x 184cm
    """
    
    project_info = analyze_sample_email(sample_text)
    print(f"Extracted project: {project_info.name}")
    print(f"Director: {project_info.director}")
    print(f"Architect: {project_info.architect}")
    print(f"Openings found: {len(project_info.openings)}")