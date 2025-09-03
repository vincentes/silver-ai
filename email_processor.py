import asyncio
import logging
import time
from typing import List, Dict
from datetime import datetime
import os

from models import EmailRequest, ProjectInfo, ProjectEstimate, ProcessingResult
from email_analyzer import EmailAnalyzer
from pdf_extractor import PDFExtractor  
from cost_calculator import CostCalculator
from config import settings

logger = logging.getLogger(__name__)


class EmailProcessor:
    """Main email processing orchestrator"""
    
    def __init__(self):
        self.email_analyzer = EmailAnalyzer()
        self.pdf_extractor = PDFExtractor()
        self.cost_calculator = CostCalculator()
        self.processing_stats = {
            'emails_processed': 0,
            'successful_estimates': 0,
            'failed_estimates': 0,
            'total_processing_time': 0.0
        }
    
    async def process_email_requests(self) -> List[ProcessingResult]:
        """Main processing loop - fetch and process email requests"""
        logger.info("Starting email request processing...")
        
        try:
            # Fetch unread emails
            email_requests = self.email_analyzer.fetch_unread_emails()
            
            if not email_requests:
                logger.info("No new email requests found")
                return []
            
            results = []
            
            # Process each email request
            for email_request in email_requests:
                result = await self.process_single_request(email_request)
                results.append(result)
                
                # Send response if successful
                if result.success and result.project_estimate:
                    await self.send_automated_response(result)
            
            # Update processing statistics
            self._update_processing_stats(results)
            
            return results
            
        except Exception as e:
            logger.error(f"Error in email processing loop: {e}")
            return []
    
    async def process_single_request(self, email_request: EmailRequest) -> ProcessingResult:
        """Process a single email request"""
        start_time = time.time()
        
        logger.info(f"Processing request from {email_request.sender_email}")
        
        try:
            # Step 1: Analyze email content
            project_info = self.email_analyzer.analyze_email_content(email_request)
            
            # Step 2: Process PDF attachments if any
            if email_request.attachments:
                for attachment_path in email_request.attachments:
                    if attachment_path.lower().endswith('.pdf'):
                        pdf_project_info = self.pdf_extractor.extract_from_pdf(attachment_path)
                        
                        # Merge PDF data with email data
                        project_info = self._merge_project_info(project_info, pdf_project_info)
            
            # Step 3: Calculate cost estimates
            if not project_info.openings:
                logger.warning(f"No openings found in request from {email_request.sender_email}")
                return ProcessingResult(
                    email_request=email_request,
                    success=False,
                    error_message="No openings or specifications found in email/attachments",
                    processing_time_seconds=time.time() - start_time
                )
            
            project_estimate = self.cost_calculator.calculate_project_estimate(project_info)
            
            # Apply any bulk discounts
            discount = self.cost_calculator.apply_bulk_discount(project_estimate)
            
            processing_time = time.time() - start_time
            
            logger.info(f"Successfully processed request from {email_request.sender_email} in {processing_time:.2f}s")
            
            return ProcessingResult(
                email_request=email_request,
                project_estimate=project_estimate,
                success=True,
                processing_time_seconds=processing_time
            )
            
        except Exception as e:
            logger.error(f"Error processing request from {email_request.sender_email}: {e}")
            
            return ProcessingResult(
                email_request=email_request,
                success=False,
                error_message=str(e),
                processing_time_seconds=time.time() - start_time
            )
    
    def _merge_project_info(self, email_info: ProjectInfo, pdf_info: ProjectInfo) -> ProjectInfo:
        """Merge project information from email and PDF"""
        # PDF data takes precedence as it's more structured
        merged = ProjectInfo(
            name=pdf_info.name or email_info.name,
            director=pdf_info.director or email_info.director,
            architect=pdf_info.architect or email_info.architect,
            date=pdf_info.date or email_info.date,
            revision=pdf_info.revision or email_info.revision,
            client_email=email_info.client_email
        )
        
        # Combine openings from both sources
        merged.openings = pdf_info.openings + email_info.openings
        
        # Remove duplicates based on code
        seen_codes = set()
        unique_openings = []
        
        for opening in merged.openings:
            if opening.code not in seen_codes:
                unique_openings.append(opening)
                seen_codes.add(opening.code)
        
        merged.openings = unique_openings
        
        logger.info(f"Merged project info: {len(merged.openings)} unique openings")
        
        return merged
    
    async def send_automated_response(self, result: ProcessingResult) -> bool:
        """Send automated response with estimate"""
        try:
            project_estimate = result.project_estimate
            email_request = result.email_request
            
            # Generate response email
            subject = f"Presupuesto Automático - {project_estimate.project_info.name}"
            
            # Generate HTML body
            html_body = self.email_analyzer.generate_response_template(project_estimate)
            
            # Send response
            success = self.email_analyzer.send_response_email(
                to_email=email_request.sender_email,
                subject=subject,
                body=html_body
            )
            
            if success:
                logger.info(f"Automated response sent to {email_request.sender_email}")
            else:
                logger.error(f"Failed to send response to {email_request.sender_email}")
            
            return success
            
        except Exception as e:
            logger.error(f"Error sending automated response: {e}")
            return False
    
    def _update_processing_stats(self, results: List[ProcessingResult]):
        """Update processing statistics"""
        self.processing_stats['emails_processed'] += len(results)
        
        for result in results:
            if result.success:
                self.processing_stats['successful_estimates'] += 1
            else:
                self.processing_stats['failed_estimates'] += 1
            
            if result.processing_time_seconds:
                self.processing_stats['total_processing_time'] += result.processing_time_seconds
    
    def get_processing_stats(self) -> Dict:
        """Get current processing statistics"""
        stats = self.processing_stats.copy()
        
        if stats['emails_processed'] > 0:
            stats['average_processing_time'] = stats['total_processing_time'] / stats['emails_processed']
            stats['success_rate'] = stats['successful_estimates'] / stats['emails_processed']
        else:
            stats['average_processing_time'] = 0.0
            stats['success_rate'] = 0.0
        
        return stats
    
    async def run_continuous_processing(self, interval_minutes: int = 5):
        """Run continuous email processing loop"""
        logger.info(f"Starting continuous processing with {interval_minutes} minute intervals")
        
        while True:
            try:
                results = await self.process_email_requests()
                
                if results:
                    logger.info(f"Processed {len(results)} email requests")
                    
                    # Log statistics
                    stats = self.get_processing_stats()
                    logger.info(f"Processing stats: {stats}")
                
                # Wait before next iteration
                await asyncio.sleep(interval_minutes * 60)
                
            except KeyboardInterrupt:
                logger.info("Processing stopped by user")
                break
            except Exception as e:
                logger.error(f"Error in continuous processing: {e}")
                # Wait a bit before retrying
                await asyncio.sleep(30)


class ManualProcessor:
    """Manual processing interface for testing and direct input"""
    
    def __init__(self):
        self.pdf_extractor = PDFExtractor()
        self.cost_calculator = CostCalculator()
        self.email_analyzer = EmailAnalyzer()
    
    def process_pdf_file(self, pdf_path: str) -> ProjectEstimate:
        """Process a single PDF file and return estimate"""
        logger.info(f"Manually processing PDF: {pdf_path}")
        
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")
        
        # Extract project info from PDF
        project_info = self.pdf_extractor.extract_from_pdf(pdf_path)
        
        # Calculate estimate
        project_estimate = self.cost_calculator.calculate_project_estimate(project_info)
        
        return project_estimate
    
    def process_sample_data(self) -> ProjectEstimate:
        """Process the sample data from the proposal"""
        logger.info("Processing sample data from proposal")
        
        # Get sample project data
        project_info = self.pdf_extractor.extract_sample_data()
        
        # Calculate estimate
        project_estimate = self.cost_calculator.calculate_project_estimate(project_info)
        
        return project_estimate
    
    def generate_sample_response(self) -> str:
        """Generate a sample response email for demonstration"""
        # Process sample data
        project_estimate = self.process_sample_data()
        
        # Generate HTML response
        html_response = self.email_analyzer.generate_response_template(project_estimate)
        
        return html_response
    
    def save_estimate_to_file(self, project_estimate: ProjectEstimate, output_path: str):
        """Save estimate to HTML file for review"""
        html_content = self.email_analyzer.generate_response_template(project_estimate)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        logger.info(f"Estimate saved to: {output_path}")


# Testing and demonstration functions
async def run_demo():
    """Run a demonstration of the system"""
    print("=== Budget Automation System Demo ===\n")
    
    # Test manual processing with sample data
    manual_processor = ManualProcessor()
    
    print("1. Processing sample data from proposal...")
    project_estimate = manual_processor.process_sample_data()
    
    print(f"   Project: {project_estimate.project_info.name}")
    print(f"   Total openings: {len(project_estimate.opening_estimates)}")
    print(f"   Total cost: ${project_estimate.total_project_cost:.2f}\n")
    
    # Generate sample response
    print("2. Generating sample response email...")
    html_response = manual_processor.generate_sample_response()
    
    # Save to file for review
    output_file = os.path.join(settings.PROCESSED_DIR, "sample_estimate.html")
    manual_processor.save_estimate_to_file(project_estimate, output_file)
    print(f"   Sample response saved to: {output_file}\n")
    
    # Show cost breakdown
    print("3. Detailed cost breakdown:")
    for estimate in project_estimate.opening_estimates:
        opening = estimate.opening
        print(f"   {opening.code}: {opening.description}")
        print(f"     - Dimensions: {opening.width_cm} x {opening.height_cm} cm ({opening.get_area_m2():.2f} m²)")
        print(f"     - Total cost: ${estimate.total_cost:.2f}")
        print(f"     - Unit cost: ${estimate.unit_cost:.2f}")
        if estimate.notes:
            print(f"     - Notes: {estimate.notes}")
        print()
    
    print("=== Demo Complete ===")


if __name__ == "__main__":
    # Run demo
    asyncio.run(run_demo())