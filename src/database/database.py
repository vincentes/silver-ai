"""
Database connection and operations
"""

import asyncio
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from sqlalchemy import create_engine, and_
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from loguru import logger

from database.models import Base, EmailRecord, ProcessingResult, CostRule, ProjectInfo
from config.settings import Settings


class Database:
    """Database operations manager"""
    
    def __init__(self):
        self.settings = Settings()
        self.engine = None
        self.SessionLocal = None
        
    async def init_db(self):
        """Initialize database connection and tables"""
        try:
            # Create engine
            self.engine = create_engine(
                self.settings.database_url,
                poolclass=StaticPool,
                connect_args={"check_same_thread": False} if "sqlite" in self.settings.database_url else {}
            )
            
            # Create session factory
            self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
            
            # Create tables
            Base.metadata.create_all(bind=self.engine)
            
            # Initialize default cost rules
            await self._initialize_cost_rules()
            
            logger.info("Database initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize database: {e}")
            raise
    
    def get_db(self):
        """Get database session"""
        db = self.SessionLocal()
        try:
            return db
        finally:
            pass  # Don't close here, let caller handle it
    
    async def save_email_record(self, email_data: Dict) -> int:
        """Save email processing record"""
        try:
            db = self.get_db()
            
            record = EmailRecord(
                message_id=email_data['id'],
                sender=email_data['sender'],
                subject=email_data['subject'],
                received_at=datetime.now(),
                status='pending',
                raw_email_data=email_data
            )
            
            db.add(record)
            db.commit()
            db.refresh(record)
            
            record_id = record.id
            db.close()
            
            return record_id
            
        except Exception as e:
            logger.error(f"Error saving email record: {e}")
            if 'db' in locals():
                db.close()
            return None
    
    async def update_email_status(self, message_id: str, status: str, 
                                total_cost: float = 0, items_count: int = 0,
                                error_message: str = None):
        """Update email processing status"""
        try:
            db = self.get_db()
            
            record = db.query(EmailRecord).filter(
                EmailRecord.message_id == message_id
            ).first()
            
            if record:
                record.status = status
                record.processed_at = datetime.now()
                record.total_cost = total_cost
                record.items_count = items_count
                
                if error_message:
                    record.error_message = error_message
                
                db.commit()
            
            db.close()
            
        except Exception as e:
            logger.error(f"Error updating email status: {e}")
            if 'db' in locals():
                db.close()
    
    async def save_processing_results(self, email_record_id: int, 
                                    results: List[Dict]) -> List[int]:
        """Save processing results for openings"""
        try:
            db = self.get_db()
            result_ids = []
            
            for result in results:
                processing_result = ProcessingResult(
                    email_record_id=email_record_id,
                    opening_id=result.get('opening_id'),
                    opening_type=result.get('type', 'unknown'),
                    dimensions=result.get('dimensions', {}),
                    materials=result.get('materials', []),
                    hardware=result.get('hardware', []),
                    cost_breakdown=result,
                    total_cost=result.get('total_cost', 0)
                )
                
                db.add(processing_result)
                db.commit()
                db.refresh(processing_result)
                
                result_ids.append(processing_result.id)
            
            db.close()
            return result_ids
            
        except Exception as e:
            logger.error(f"Error saving processing results: {e}")
            if 'db' in locals():
                db.close()
            return []
    
    async def get_processing_stats(self) -> Dict:
        """Get processing statistics"""
        try:
            db = self.get_db()
            
            # Total statistics
            total_emails = db.query(EmailRecord).count()
            completed_emails = db.query(EmailRecord).filter(
                EmailRecord.status == 'completed'
            ).count()
            
            total_value = db.query(EmailRecord).filter(
                EmailRecord.status == 'completed'
            ).with_entities(EmailRecord.total_cost).all()
            
            total_value_sum = sum(row[0] or 0 for row in total_value)
            
            # Today's statistics
            today = datetime.now().date()
            today_emails = db.query(EmailRecord).filter(
                EmailRecord.received_at >= datetime.combine(today, datetime.min.time())
            ).count()
            
            today_value = db.query(EmailRecord).filter(
                and_(
                    EmailRecord.received_at >= datetime.combine(today, datetime.min.time()),
                    EmailRecord.status == 'completed'
                )
            ).with_entities(EmailRecord.total_cost).all()
            
            today_value_sum = sum(row[0] or 0 for row in today_value)
            
            # Success rate
            success_rate = (completed_emails / total_emails * 100) if total_emails > 0 else 0
            
            # Average cost per email
            avg_cost = total_value_sum / completed_emails if completed_emails > 0 else 0
            
            stats = {
                'total_emails_processed': total_emails,
                'completed_emails': completed_emails,
                'total_value_processed': total_value_sum,
                'success_rate': round(success_rate, 2),
                'emails_today': today_emails,
                'value_today': today_value_sum,
                'average_cost_per_email': round(avg_cost, 2)
            }
            
            db.close()
            return stats
            
        except Exception as e:
            logger.error(f"Error getting processing stats: {e}")
            if 'db' in locals():
                db.close()
            return {}
    
    async def get_recent_emails(self, limit: int = 50) -> List[Dict]:
        """Get recent email processing records"""
        try:
            db = self.get_db()
            
            records = db.query(EmailRecord).order_by(
                EmailRecord.received_at.desc()
            ).limit(limit).all()
            
            result = []
            for record in records:
                result.append({
                    'id': record.id,
                    'message_id': record.message_id,
                    'sender': record.sender,
                    'subject': record.subject,
                    'status': record.status,
                    'total_cost': record.total_cost,
                    'items_count': record.items_count,
                    'received_at': record.received_at,
                    'processed_at': record.processed_at
                })
            
            db.close()
            return result
            
        except Exception as e:
            logger.error(f"Error getting recent emails: {e}")
            if 'db' in locals():
                db.close()
            return []
    
    async def _initialize_cost_rules(self):
        """Initialize default cost rules in database"""
        try:
            db = self.get_db()
            
            # Check if rules already exist
            existing_rules = db.query(CostRule).count()
            
            if existing_rules == 0:
                # Add default material rules
                default_materials = [
                    ('Serie Gala 66', 'aluminum', 50.0, 'm2'),
                    ('MDF 18mm', 'wood', 25.0, 'm2'),
                    ('Aluminio', 'aluminum', 45.0, 'm2'),
                    ('Vidrio', 'glass', 30.0, 'm2')
                ]
                
                for name, mat_type, price, unit in default_materials:
                    rule = CostRule(
                        category='material',
                        item_name=name,
                        item_type=mat_type,
                        price_per_unit=price,
                        unit_type=unit
                    )
                    db.add(rule)
                
                # Add default hardware rules
                default_hardware = [
                    ('brazo_hidraulico', 'hydraulic_arm', 80.0, 'unit'),
                    ('barra_antipanico', 'panic_bar', 150.0, 'unit'),
                    ('bisagras', 'hinges', 15.0, 'unit'),
                    ('cierre_interior', 'interior_lock', 40.0, 'unit'),
                    ('pasador_metalico', 'metal_bolt', 25.0, 'unit')
                ]
                
                for name, hw_type, price, unit in default_hardware:
                    rule = CostRule(
                        category='hardware',
                        item_name=name,
                        item_type=hw_type,
                        price_per_unit=price,
                        unit_type=unit
                    )
                    db.add(rule)
                
                db.commit()
                logger.info("Initialized default cost rules")
            
            db.close()
            
        except Exception as e:
            logger.error(f"Error initializing cost rules: {e}")
            if 'db' in locals():
                db.close()
    
    async def get_cost_rules(self) -> Dict:
        """Get active cost rules from database"""
        try:
            db = self.get_db()
            
            rules = db.query(CostRule).filter(CostRule.active == True).all()
            
            organized_rules = {
                'materials': {},
                'hardware': {},
                'labor_factors': {
                    'door': 1.5,
                    'window': 1.2,
                    'closure': 1.3
                }
            }
            
            for rule in rules:
                if rule.category == 'material':
                    organized_rules['materials'][rule.item_name] = {
                        'price_per_m2': rule.price_per_unit,
                        'type': rule.item_type
                    }
                elif rule.category == 'hardware':
                    organized_rules['hardware'][rule.item_name] = rule.price_per_unit
            
            db.close()
            return organized_rules
            
        except Exception as e:
            logger.error(f"Error getting cost rules: {e}")
            if 'db' in locals():
                db.close()
            return {}