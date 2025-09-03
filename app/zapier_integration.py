"""
Zapier integration for automated email processing workflows
"""
import logging
import requests
from typing import Dict, Any, Optional
import json
from datetime import datetime

from app.config import Config
from app.models import EmailData, BudgetResponse

logger = logging.getLogger(__name__)

class ZapierIntegration:
    """Handles Zapier webhook integrations for email automation"""
    
    def __init__(self):
        self.webhook_url = Config.ZAPIER_WEBHOOK_URL
        self.api_key = Config.ZAPIER_API_KEY
    
    async def send_webhook(self, event_type: str, data: Dict[str, Any]) -> bool:
        """
        Send webhook to Zapier with processed data
        """
        try:
            if not self.webhook_url:
                logger.warning("Zapier webhook URL not configured")
                return False
            
            webhook_payload = {
                'event_type': event_type,
                'timestamp': datetime.now().isoformat(),
                'data': data
            }
            
            headers = {
                'Content-Type': 'application/json'
            }
            
            if self.api_key:
                headers['Authorization'] = f'Bearer {self.api_key}'
            
            response = requests.post(
                self.webhook_url,
                json=webhook_payload,
                headers=headers,
                timeout=30
            )
            
            if response.status_code == 200:
                logger.info(f"Zapier webhook sent successfully: {event_type}")
                return True
            else:
                logger.error(f"Zapier webhook failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Failed to send Zapier webhook: {e}")
            return False
    
    async def notify_budget_generated(self, email_data: EmailData, budget: BudgetResponse) -> bool:
        """
        Notify Zapier when a budget has been generated
        """
        try:
            webhook_data = {
                'email': {
                    'sender': email_data.sender,
                    'subject': email_data.subject,
                    'received_date': email_data.received_date.isoformat()
                },
                'budget': {
                    'project_name': budget.project_info.name,
                    'total_cost': budget.total_project_cost,
                    'openings_count': len(budget.estimates),
                    'confidence_score': budget.confidence_score
                },
                'estimates': [
                    {
                        'code': est.opening_code,
                        'cost': est.total_cost_all_units
                    }
                    for est in budget.estimates
                ]
            }
            
            return await self.send_webhook('budget_generated', webhook_data)
            
        except Exception as e:
            logger.error(f"Failed to notify budget generation: {e}")
            return False
    
    async def notify_processing_error(self, email_data: EmailData, error: str) -> bool:
        """
        Notify Zapier when email processing fails
        """
        try:
            webhook_data = {
                'email': {
                    'sender': email_data.sender,
                    'subject': email_data.subject,
                    'received_date': email_data.received_date.isoformat()
                },
                'error': error,
                'timestamp': datetime.now().isoformat()
            }
            
            return await self.send_webhook('processing_error', webhook_data)
            
        except Exception as e:
            logger.error(f"Failed to notify processing error: {e}")
            return False
    
    def create_zapier_setup_instructions(self) -> Dict[str, Any]:
        """
        Generate setup instructions for Zapier integration
        """
        return {
            "title": "Zapier Setup Instructions",
            "steps": [
                {
                    "step": 1,
                    "title": "Create Email Trigger",
                    "description": "Set up Gmail or Outlook trigger for new emails with attachments",
                    "filter_conditions": [
                        "Has attachments = True",
                        "Subject contains: presupuesto, CAD, abertura, ventana, or puerta",
                        "Attachment type: PDF"
                    ]
                },
                {
                    "step": 2, 
                    "title": "Configure Webhook Action",
                    "description": "Send webhook to Budget Automation System",
                    "webhook_url": "https://your-server.com/webhook/email",
                    "method": "POST",
                    "payload": {
                        "sender": "{{email_sender}}",
                        "subject": "{{email_subject}}",
                        "body": "{{email_body}}",
                        "attachments": ["{{attachment_urls}}"]
                    }
                },
                {
                    "step": 3,
                    "title": "Setup Response Action",
                    "description": "Configure automatic email response",
                    "trigger": "Budget generation webhook",
                    "action": "Send Gmail/Outlook email with generated budget"
                }
            ],
            "webhook_endpoints": {
                "incoming_email": "/webhook/email",
                "budget_generated": "/webhook/budget-generated",
                "processing_error": "/webhook/error"
            }
        }