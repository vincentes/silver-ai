"""
Response generator for creating automatic email responses with budget estimates
"""
import logging
from typing import Dict, Any, Optional
from datetime import datetime
import jinja2
from jinja2 import Template

from app.models import BudgetResponse, CostEstimate
from app.config import Config

logger = logging.getLogger(__name__)

class ResponseGenerator:
    """Generates automatic email responses with budget estimates"""
    
    def __init__(self):
        self.email_template = self._create_email_template()
    
    async def generate_response(
        self, 
        sender_email: str, 
        original_subject: str, 
        budget: BudgetResponse
    ) -> Dict[str, Any]:
        """
        Generate automatic email response with budget estimate
        """
        try:
            logger.info(f"Generating response for {sender_email}")
            
            # Generate HTML email content
            html_content = await self._generate_html_content(budget)
            
            # Generate subject line
            subject = f"Presupuesto Automático - {original_subject}"
            
            # Create email data
            email_response = {
                'to': sender_email,
                'subject': subject,
                'html_body': html_content,
                'text_body': self._generate_text_content(budget),
                'timestamp': datetime.now()
            }
            
            # Send via configured email service
            success = await self._send_email(email_response)
            
            return {
                'success': success,
                'email_data': email_response,
                'budget_summary': self._create_budget_summary(budget)
            }
            
        except Exception as e:
            logger.error(f"Response generation failed: {e}")
            return {'success': False, 'error': str(e)}
    
    def _create_email_template(self) -> str:
        """Create Jinja2 email template"""
        return """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Presupuesto Automático</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; }
        .header { background-color: #f0f0f0; padding: 20px; border-radius: 5px; }
        .project-info { margin: 20px 0; }
        .estimate-table { width: 100%; border-collapse: collapse; margin: 20px 0; }
        .estimate-table th, .estimate-table td { 
            border: 1px solid #ddd; padding: 10px; text-align: left; 
        }
        .estimate-table th { background-color: #f5f5f5; }
        .total-row { font-weight: bold; background-color: #e8f4fd; }
        .footer { margin-top: 30px; padding: 20px; background-color: #f9f9f9; }
        .confidence { color: #666; font-size: 12px; }
    </style>
</head>
<body>
    <div class="header">
        <h2>Presupuesto Automático - Sistema de Aberturas</h2>
        <p>Estimación generada automáticamente el {{ generation_date }}</p>
    </div>

    <div class="project-info">
        <h3>Información del Proyecto</h3>
        <p><strong>Proyecto:</strong> {{ project_name }}</p>
        {% if director %}<p><strong>Director:</strong> {{ director }}</p>{% endif %}
        {% if architect %}<p><strong>Arquitecto:</strong> {{ architect }}</p>{% endif %}
        {% if date %}<p><strong>Fecha:</strong> {{ date }}</p>{% endif %}
    </div>

    <h3>Estimación de Costos</h3>
    <table class="estimate-table">
        <thead>
            <tr>
                <th>Código</th>
                <th>Tipo</th>
                <th>Dimensiones</th>
                <th>Cantidad</th>
                <th>Material</th>
                <th>Costo Unitario</th>
                <th>Total</th>
            </tr>
        </thead>
        <tbody>
            {% for estimate in estimates %}
            <tr>
                <td>{{ estimate.opening_code }}</td>
                <td>{{ estimate.opening_type }}</td>
                <td>{{ estimate.dimensions }}</td>
                <td>{{ estimate.quantity }}</td>
                <td>{{ estimate.material }}</td>
                <td>${{ estimate.total_cost | round(2) }}</td>
                <td>${{ estimate.total_cost_all_units | round(2) }}</td>
            </tr>
            {% endfor %}
            <tr class="total-row">
                <td colspan="6"><strong>TOTAL PROYECTO</strong></td>
                <td><strong>${{ total_cost | round(2) }}</strong></td>
            </tr>
        </tbody>
    </table>

    <div class="footer">
        <h4>Desglose de Cálculos</h4>
        {% for estimate in estimates %}
        <div style="margin-bottom: 15px;">
            <strong>{{ estimate.opening_code }}:</strong>
            <ul>
                <li>Área: {{ estimate.calculation_details.area_m2 }} m²</li>
                <li>Material: ${{ estimate.material_cost | round(2) }}</li>
                <li>Vidrio: ${{ estimate.glass_cost | round(2) }}</li>
                <li>Herrajes: ${{ estimate.hardware_cost | round(2) }}</li>
            </ul>
        </div>
        {% endfor %}
        
        <div class="confidence">
            <p><em>Confianza de la estimación: {{ (confidence_score * 100) | round(1) }}%</em></p>
            <p><em>Esta es una estimación preliminar automática. Para un presupuesto final, 
            contacte a nuestro equipo técnico para revisión y ajustes.</em></p>
        </div>
    </div>
</body>
</html>
        """
    
    async def _generate_html_content(self, budget: BudgetResponse) -> str:
        """Generate HTML email content from budget"""
        try:
            template = Template(self.email_template)
            
            # Prepare template data
            template_data = {
                'generation_date': budget.generation_timestamp.strftime('%d/%m/%Y %H:%M'),
                'project_name': budget.project_info.name,
                'director': getattr(budget.project_info, 'director', None),
                'architect': getattr(budget.project_info, 'architect', None),
                'date': getattr(budget.project_info, 'date', None),
                'estimates': [],
                'total_cost': budget.total_project_cost,
                'confidence_score': budget.confidence_score
            }
            
            # Prepare estimates data for template
            for estimate in budget.estimates:
                est_data = {
                    'opening_code': estimate.opening_code,
                    'opening_type': self._format_opening_type(estimate),
                    'dimensions': self._format_dimensions(estimate),
                    'quantity': estimate.calculation_details.get('quantity', 1),
                    'material': self._get_material_from_estimate(estimate),
                    'total_cost': estimate.total_cost,
                    'total_cost_all_units': estimate.total_cost_all_units,
                    'material_cost': estimate.material_cost,
                    'glass_cost': estimate.glass_cost,
                    'hardware_cost': estimate.hardware_cost,
                    'calculation_details': estimate.calculation_details
                }
                template_data['estimates'].append(est_data)
            
            return template.render(**template_data)
            
        except Exception as e:
            logger.error(f"HTML generation failed: {e}")
            return f"<p>Error generating budget: {str(e)}</p>"
    
    def _generate_text_content(self, budget: BudgetResponse) -> str:
        """Generate plain text email content"""
        try:
            content = f"""
PRESUPUESTO AUTOMÁTICO - SISTEMA DE ABERTURAS
=============================================

Proyecto: {budget.project_info.name}
Fecha de generación: {budget.generation_timestamp.strftime('%d/%m/%Y %H:%M')}

ESTIMACIÓN DE COSTOS:
"""
            
            for estimate in budget.estimates:
                content += f"""
{estimate.opening_code}: ${estimate.total_cost_all_units:.2f}
  - Área: {estimate.calculation_details.get('area_m2', 0)} m²
  - Material: ${estimate.material_cost:.2f}
  - Vidrio: ${estimate.glass_cost:.2f}
  - Herrajes: ${estimate.hardware_cost:.2f}
"""
            
            content += f"""
TOTAL PROYECTO: ${budget.total_project_cost:.2f}

Confianza de estimación: {budget.confidence_score*100:.1f}%

NOTA: Esta es una estimación preliminar automática. Para un presupuesto 
final, contacte a nuestro equipo técnico para revisión y ajustes.
"""
            return content
            
        except Exception as e:
            logger.error(f"Text content generation failed: {e}")
            return f"Error generating budget: {str(e)}"
    
    def _format_opening_type(self, estimate: CostEstimate) -> str:
        """Format opening type for display"""
        # Extract type from calculation details if available
        return "Puerta/Ventana"  # Simplified for now
    
    def _format_dimensions(self, estimate: CostEstimate) -> str:
        """Format dimensions for display"""
        details = estimate.calculation_details
        if 'material_breakdown' in details:
            area = details['material_breakdown'].get('area_m2', 0)
            return f"{area:.2f} m²"
        return "N/A"
    
    def _get_material_from_estimate(self, estimate: CostEstimate) -> str:
        """Get material type from estimate"""
        details = estimate.calculation_details
        if 'material_breakdown' in details:
            return details['material_breakdown'].get('type', 'Unknown')
        return "Unknown"
    
    async def _send_email(self, email_data: Dict[str, Any]) -> bool:
        """Send email using configured service"""
        try:
            # This would integrate with the email processor
            # For now, just log the action
            logger.info(f"Would send email to {email_data['to']}")
            logger.info(f"Subject: {email_data['subject']}")
            logger.info(f"Body length: {len(email_data['html_body'])} chars")
            
            # In production, this would call:
            # return await email_processor.send_response_email(...)
            return True
            
        except Exception as e:
            logger.error(f"Email sending failed: {e}")
            return False
    
    def _create_budget_summary(self, budget: BudgetResponse) -> Dict[str, Any]:
        """Create a summary of the budget for logging/tracking"""
        return {
            'project_name': budget.project_info.name,
            'total_openings': len(budget.estimates),
            'total_cost_usd': round(budget.total_project_cost, 2),
            'confidence_score': budget.confidence_score,
            'generation_timestamp': budget.generation_timestamp.isoformat()
        }