"""
Email processing module for budget automation
Handles Gmail/Outlook integration and email monitoring
"""

import asyncio
import os
import base64
import json
from typing import List, Dict, Optional, Any
from datetime import datetime, timedelta
from email.mime.text import MimeText
from email.mime.multipart import MimeMultipart
from email.mime.base import MimeBase
from email import encoders

import aiofiles
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import smtplib
from loguru import logger

from config.settings import Settings
from core.pdf_analyzer import PDFAnalyzer
from core.nlp_extractor import NLPExtractor
from core.cost_calculator import CostCalculator
from core.response_generator import ResponseGenerator
from database.models import EmailRecord, ProcessingResult


class EmailProcessor:
    """Handles email processing and automation"""
    
    SCOPES = ['https://www.googleapis.com/auth/gmail.readonly',
              'https://www.googleapis.com/auth/gmail.send']
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.gmail_service = None
        self.pdf_analyzer = PDFAnalyzer()
        self.nlp_extractor = NLPExtractor()
        self.cost_calculator = CostCalculator(settings)
        self.response_generator = ResponseGenerator(settings)
        
    async def initialize_gmail(self):
        """Initialize Gmail API service"""
        try:
            creds = None
            token_file = 'config/token.json'
            
            # Load existing credentials
            if os.path.exists(token_file):
                creds = Credentials.from_authorized_user_file(token_file, self.SCOPES)
            
            # Refresh or get new credentials
            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    creds.refresh(Request())
                else:
                    flow = InstalledAppFlow.from_client_secrets_file(
                        self.settings.email.gmail_credentials_file, self.SCOPES)
                    creds = flow.run_local_server(port=0)
                
                # Save credentials
                with open(token_file, 'w') as token:
                    token.write(creds.to_json())
            
            self.gmail_service = build('gmail', 'v1', credentials=creds)
            logger.info("Gmail service initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Gmail service: {e}")
            raise
    
    async def get_unread_emails(self, max_results: int = 10) -> List[Dict]:
        """Get unread emails from monitored inbox"""
        try:
            if not self.gmail_service:
                await self.initialize_gmail()
            
            # Query for unread emails with attachments
            query = f"is:unread has:attachment to:{self.settings.email.monitored_email}"
            
            result = self.gmail_service.users().messages().list(
                userId='me',
                q=query,
                maxResults=max_results
            ).execute()
            
            messages = result.get('messages', [])
            
            emails = []
            for message in messages:
                email_data = await self._get_email_details(message['id'])
                if email_data:
                    emails.append(email_data)
            
            return emails
            
        except Exception as e:
            logger.error(f"Error getting unread emails: {e}")
            return []
    
    async def _get_email_details(self, message_id: str) -> Optional[Dict]:
        """Get detailed email information including attachments"""
        try:
            message = self.gmail_service.users().messages().get(
                userId='me',
                id=message_id,
                format='full'
            ).execute()
            
            headers = message['payload'].get('headers', [])
            
            # Extract email metadata
            email_data = {
                'id': message_id,
                'subject': self._get_header_value(headers, 'Subject'),
                'sender': self._get_header_value(headers, 'From'),
                'date': self._get_header_value(headers, 'Date'),
                'body': await self._extract_body(message['payload']),
                'attachments': []
            }
            
            # Extract attachments
            await self._extract_attachments(message['payload'], email_data)
            
            # Filter for relevant emails (those with PDF attachments)
            pdf_attachments = [att for att in email_data['attachments'] 
                             if att['filename'].lower().endswith('.pdf')]
            
            if pdf_attachments:
                email_data['pdf_attachments'] = pdf_attachments
                return email_data
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting email details for {message_id}: {e}")
            return None
    
    def _get_header_value(self, headers: List[Dict], name: str) -> str:
        """Extract header value by name"""
        for header in headers:
            if header['name'].lower() == name.lower():
                return header['value']
        return ""
    
    async def _extract_body(self, payload: Dict) -> str:
        """Extract email body text"""
        body = ""
        
        if 'parts' in payload:
            for part in payload['parts']:
                if part['mimeType'] == 'text/plain':
                    if 'data' in part['body']:
                        body += base64.urlsafe_b64decode(
                            part['body']['data']).decode('utf-8')
        else:
            if payload['mimeType'] == 'text/plain':
                if 'data' in payload['body']:
                    body = base64.urlsafe_b64decode(
                        payload['body']['data']).decode('utf-8')
        
        return body
    
    async def _extract_attachments(self, payload: Dict, email_data: Dict):
        """Extract email attachments"""
        if 'parts' in payload:
            for part in payload['parts']:
                if part.get('filename'):
                    if 'attachmentId' in part['body']:
                        attachment = self.gmail_service.users().messages().attachments().get(
                            userId='me',
                            messageId=email_data['id'],
                            id=part['body']['attachmentId']
                        ).execute()
                        
                        file_data = base64.urlsafe_b64decode(
                            attachment['data'])
                        
                        # Save attachment temporarily
                        temp_path = f"temp/{part['filename']}"
                        os.makedirs("temp", exist_ok=True)
                        
                        async with aiofiles.open(temp_path, 'wb') as f:
                            await f.write(file_data)
                        
                        email_data['attachments'].append({
                            'filename': part['filename'],
                            'size': part['body'].get('size', 0),
                            'mime_type': part['mimeType'],
                            'temp_path': temp_path
                        })
    
    async def process_new_emails(self):
        """Process all unread emails"""
        try:
            emails = await self.get_unread_emails()
            
            for email in emails:
                await self.process_single_email(email)
                
                # Mark email as read
                await self._mark_as_read(email['id'])
                
        except Exception as e:
            logger.error(f"Error processing emails: {e}")
    
    async def process_single_email(self, email_data: Dict) -> Dict:
        """Process a single email and generate budget response"""
        try:
            logger.info(f"Processing email: {email_data['subject']}")
            
            # Store email record
            email_record = EmailRecord(
                message_id=email_data['id'],
                sender=email_data['sender'],
                subject=email_data['subject'],
                received_at=datetime.now(),
                status='processing'
            )
            
            # Process PDF attachments
            extracted_data = []
            
            for attachment in email_data.get('pdf_attachments', []):
                try:
                    # Analyze PDF
                    pdf_content = await self.pdf_analyzer.analyze_pdf(
                        attachment['temp_path'])
                    
                    if pdf_content:
                        # Extract structured data using NLP
                        structured_data = await self.nlp_extractor.extract_specifications(
                            pdf_content)
                        
                        if structured_data:
                            extracted_data.append({
                                'filename': attachment['filename'],
                                'pdf_content': pdf_content,
                                'structured_data': structured_data
                            })
                            
                except Exception as e:
                    logger.error(f"Error processing attachment {attachment['filename']}: {e}")
            
            if not extracted_data:
                logger.warning(f"No valid data extracted from email {email_data['id']}")
                email_record.status = 'no_data_extracted'
                return {"status": "no_data", "message": "No specifications found"}
            
            # Calculate costs
            budget_results = []
            total_cost = 0
            
            for data in extracted_data:
                for item in data['structured_data'].get('openings', []):
                    cost_result = await self.cost_calculator.calculate_item_cost(item)
                    budget_results.append(cost_result)
                    total_cost += cost_result.get('total_cost', 0)
            
            # Generate response email
            response_data = {
                'original_email': email_data,
                'budget_results': budget_results,
                'total_cost': total_cost,
                'extracted_data': extracted_data
            }
            
            response_email = await self.response_generator.generate_response(response_data)
            
            # Send response
            await self.send_response_email(
                recipient=email_data['sender'],
                subject=f"Re: {email_data['subject']} - Budget Estimate",
                content=response_email
            )
            
            # Update email record
            email_record.status = 'completed'
            email_record.total_cost = total_cost
            email_record.items_count = len(budget_results)
            
            # Clean up temp files
            await self._cleanup_temp_files(email_data)
            
            logger.info(f"Successfully processed email {email_data['id']}, total cost: ${total_cost:.2f}")
            
            return {
                "status": "success",
                "total_cost": total_cost,
                "items_processed": len(budget_results),
                "message_id": email_data['id']
            }
            
        except Exception as e:
            logger.error(f"Error processing email {email_data.get('id', 'unknown')}: {e}")
            return {"status": "error", "message": str(e)}
    
    async def send_response_email(self, recipient: str, subject: str, content: str, 
                                attachments: Optional[List[str]] = None):
        """Send automated response email"""
        try:
            # Create message
            msg = MimeMultipart()
            msg['to'] = recipient
            msg['subject'] = subject
            msg['from'] = self.settings.email.monitored_email
            
            # Add body
            msg.attach(MimeText(content, 'html', 'utf-8'))
            
            # Add attachments if any
            if attachments:
                for file_path in attachments:
                    if os.path.exists(file_path):
                        with open(file_path, "rb") as attachment:
                            part = MimeBase('application', 'octet-stream')
                            part.set_payload(attachment.read())
                            encoders.encode_base64(part)
                            part.add_header(
                                'Content-Disposition',
                                f'attachment; filename= {os.path.basename(file_path)}',
                            )
                            msg.attach(part)
            
            # Send using Gmail API
            raw_message = base64.urlsafe_b64encode(msg.as_bytes()).decode()
            
            send_message = self.gmail_service.users().messages().send(
                userId='me',
                body={'raw': raw_message}
            ).execute()
            
            logger.info(f"Response email sent successfully to {recipient}")
            
        except Exception as e:
            logger.error(f"Error sending response email: {e}")
            raise
    
    async def _mark_as_read(self, message_id: str):
        """Mark email as read"""
        try:
            self.gmail_service.users().messages().modify(
                userId='me',
                id=message_id,
                body={'removeLabelIds': ['UNREAD']}
            ).execute()
        except Exception as e:
            logger.error(f"Error marking email as read: {e}")
    
    async def _cleanup_temp_files(self, email_data: Dict):
        """Clean up temporary files"""
        for attachment in email_data.get('attachments', []):
            temp_path = attachment.get('temp_path')
            if temp_path and os.path.exists(temp_path):
                try:
                    os.remove(temp_path)
                except Exception as e:
                    logger.warning(f"Could not remove temp file {temp_path}: {e}")