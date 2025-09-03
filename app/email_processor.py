"""
Email processing module for connecting to Gmail and Outlook APIs
"""
import logging
from typing import List, Dict, Any, Optional
import base64
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication

# Gmail API imports
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

# Outlook/Exchange imports
from exchangelib import Credentials as ExchangeCredentials, Account, DELEGATE

from app.config import Config
from app.models import EmailData

logger = logging.getLogger(__name__)

class EmailProcessor:
    """Handles email operations for Gmail and Outlook"""
    
    def __init__(self):
        self.gmail_service = None
        self.outlook_account = None
        self._initialize_services()
    
    def _initialize_services(self):
        """Initialize email service connections"""
        try:
            if Config.GMAIL_CLIENT_ID and Config.GMAIL_CLIENT_SECRET:
                self._setup_gmail()
            
            if Config.OUTLOOK_CLIENT_ID and Config.OUTLOOK_CLIENT_SECRET:
                self._setup_outlook()
                
        except Exception as e:
            logger.warning(f"Could not initialize all email services: {e}")
    
    def _setup_gmail(self):
        """Setup Gmail API connection"""
        try:
            # Note: In production, you would need proper OAuth2 flow
            # For now, using simplified credential setup
            creds = Credentials(
                token=None,
                refresh_token=Config.GMAIL_REFRESH_TOKEN,
                token_uri="https://oauth2.googleapis.com/token",
                client_id=Config.GMAIL_CLIENT_ID,
                client_secret=Config.GMAIL_CLIENT_SECRET
            )
            
            if creds and creds.valid:
                self.gmail_service = build('gmail', 'v1', credentials=creds)
                logger.info("Gmail service initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to setup Gmail: {e}")
    
    def _setup_outlook(self):
        """Setup Outlook/Exchange connection"""
        try:
            credentials = ExchangeCredentials(
                username=Config.OUTLOOK_CLIENT_ID,
                password=Config.OUTLOOK_CLIENT_SECRET
            )
            self.outlook_account = Account(
                primary_smtp_address='user@domain.com',  # Would be configured
                credentials=credentials,
                autodiscover=True,
                access_type=DELEGATE
            )
            logger.info("Outlook service initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to setup Outlook: {e}")
    
    async def fetch_emails(self, query: str = None, max_results: int = 10) -> List[EmailData]:
        """
        Fetch emails from configured email services
        """
        emails = []
        
        # Fetch from Gmail
        if self.gmail_service:
            try:
                gmail_emails = await self._fetch_gmail_emails(query, max_results)
                emails.extend(gmail_emails)
            except Exception as e:
                logger.error(f"Failed to fetch Gmail emails: {e}")
        
        # Fetch from Outlook
        if self.outlook_account:
            try:
                outlook_emails = await self._fetch_outlook_emails(query, max_results)
                emails.extend(outlook_emails)
            except Exception as e:
                logger.error(f"Failed to fetch Outlook emails: {e}")
        
        return emails
    
    async def _fetch_gmail_emails(self, query: str = None, max_results: int = 10) -> List[EmailData]:
        """Fetch emails from Gmail"""
        try:
            # Build query for CAD-related emails
            if not query:
                query = 'has:attachment (CAD OR presupuesto OR abertura OR ventana OR puerta)'
            
            results = self.gmail_service.users().messages().list(
                userId='me',
                q=query,
                maxResults=max_results
            ).execute()
            
            messages = results.get('messages', [])
            email_list = []
            
            for message in messages:
                msg = self.gmail_service.users().messages().get(
                    userId='me',
                    id=message['id']
                ).execute()
                
                email_data = self._parse_gmail_message(msg)
                if email_data:
                    email_list.append(email_data)
            
            return email_list
            
        except Exception as e:
            logger.error(f"Gmail fetch error: {e}")
            return []
    
    def _parse_gmail_message(self, message: Dict) -> Optional[EmailData]:
        """Parse Gmail message into EmailData"""
        try:
            payload = message.get('payload', {})
            headers = payload.get('headers', [])
            
            # Extract headers
            sender = ""
            subject = ""
            for header in headers:
                if header['name'] == 'From':
                    sender = header['value']
                elif header['name'] == 'Subject':
                    subject = header['value']
            
            # Extract body
            body = self._extract_gmail_body(payload)
            
            # Extract attachments
            attachments = []
            if 'parts' in payload:
                for part in payload['parts']:
                    if part.get('filename'):
                        attachment_data = self._download_gmail_attachment(
                            message['id'], 
                            part['body']['attachmentId']
                        )
                        if attachment_data:
                            attachments.append(attachment_data)
            
            return EmailData(
                sender=sender,
                subject=subject,
                body=body,
                attachments=attachments,
                received_date=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"Failed to parse Gmail message: {e}")
            return None
    
    def _extract_gmail_body(self, payload: Dict) -> str:
        """Extract text body from Gmail message"""
        try:
            if 'parts' in payload:
                for part in payload['parts']:
                    if part['mimeType'] == 'text/plain':
                        data = part['body']['data']
                        return base64.urlsafe_b64decode(data).decode('utf-8')
            else:
                if payload['mimeType'] == 'text/plain':
                    data = payload['body']['data']
                    return base64.urlsafe_b64decode(data).decode('utf-8')
            return ""
        except Exception as e:
            logger.error(f"Failed to extract Gmail body: {e}")
            return ""
    
    def _download_gmail_attachment(self, message_id: str, attachment_id: str) -> Optional[str]:
        """Download Gmail attachment and save to temporary file"""
        try:
            attachment = self.gmail_service.users().messages().attachments().get(
                userId='me',
                messageId=message_id,
                id=attachment_id
            ).execute()
            
            file_data = base64.urlsafe_b64decode(attachment['data'])
            
            # Save to temporary file
            temp_filename = f"/tmp/attachment_{message_id}_{attachment_id}.pdf"
            with open(temp_filename, 'wb') as f:
                f.write(file_data)
            
            return temp_filename
            
        except Exception as e:
            logger.error(f"Failed to download Gmail attachment: {e}")
            return None
    
    async def _fetch_outlook_emails(self, query: str = None, max_results: int = 10) -> List[EmailData]:
        """Fetch emails from Outlook/Exchange"""
        # Placeholder implementation - would need proper Exchange setup
        logger.info("Outlook email fetching not yet implemented")
        return []
    
    async def send_response_email(
        self, 
        to_email: str, 
        subject: str, 
        body: str, 
        attachments: List[str] = None
    ) -> bool:
        """Send response email with budget estimate"""
        try:
            if self.gmail_service:
                return await self._send_gmail_response(to_email, subject, body, attachments)
            elif self.outlook_account:
                return await self._send_outlook_response(to_email, subject, body, attachments)
            else:
                logger.error("No email service available for sending response")
                return False
                
        except Exception as e:
            logger.error(f"Failed to send response email: {e}")
            return False
    
    async def _send_gmail_response(
        self, 
        to_email: str, 
        subject: str, 
        body: str, 
        attachments: List[str] = None
    ) -> bool:
        """Send response via Gmail"""
        try:
            message = MIMEMultipart()
            message['to'] = to_email
            message['subject'] = f"Re: {subject}"
            
            # Add text body
            message.attach(MIMEText(body, 'html'))
            
            # Add attachments if any
            if attachments:
                for attachment_path in attachments:
                    if os.path.exists(attachment_path):
                        with open(attachment_path, 'rb') as f:
                            attach = MIMEApplication(f.read())
                            attach.add_header(
                                'Content-Disposition',
                                'attachment',
                                filename=os.path.basename(attachment_path)
                            )
                            message.attach(attach)
            
            # Encode message
            raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')
            
            # Send via Gmail API
            send_message = self.gmail_service.users().messages().send(
                userId='me',
                body={'raw': raw_message}
            ).execute()
            
            logger.info(f"Gmail response sent successfully: {send_message['id']}")
            return True
            
        except Exception as e:
            logger.error(f"Gmail send error: {e}")
            return False
    
    async def _send_outlook_response(
        self, 
        to_email: str, 
        subject: str, 
        body: str, 
        attachments: List[str] = None
    ) -> bool:
        """Send response via Outlook/Exchange"""
        # Placeholder implementation
        logger.info("Outlook email sending not yet implemented")
        return False