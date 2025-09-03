"""
Response generator for automated email responses
Generates professional budget estimates with detailed breakdowns
"""

import os
from typing import Dict, List, Optional
from datetime import datetime, timedelta
from loguru import logger
from config.settings import Settings


class ResponseGenerator:
    """Generates automated email responses with budget estimates"""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        
    async def generate_response(self, response_data: Dict) -> str:
        """Generate complete email response with budget breakdown"""
        try:
            original_email = response_data['original_email']
            budget_results = response_data['budget_results']
            total_cost = response_data['total_cost']
            extracted_data = response_data['extracted_data']
            
            # Calculate project totals
            project_summary = self._calculate_project_summary(budget_results)
            
            # Generate HTML email content
            html_content = self._generate_html_email(
                original_email=original_email,
                budget_results=budget_results,
                project_summary=project_summary,
                extracted_data=extracted_data
            )
            
            return html_content
            
        except Exception as e:
            logger.error(f"Error generating response: {e}")
            return self._generate_error_response(str(e))
    
    def _calculate_project_summary(self, budget_results: List[Dict]) -> Dict:
        """Calculate project summary statistics"""
        summary = {
            'total_items': len(budget_results),
            'total_cost': 0,
            'total_area_m2': 0,
            'avg_cost_per_m2': 0,
            'material_total': 0,
            'hardware_total': 0,
            'labor_total': 0
        }
        
        for result in budget_results:
            summary['total_cost'] += result.get('total_cost', 0)
            summary['total_area_m2'] += result.get('area_m2', 0)
            
            # Material costs
            material_costs = result.get('material_costs', {})
            summary['material_total'] += material_costs.get('total', 0)
            
            # Hardware costs
            hardware_costs = result.get('hardware_costs', {})
            summary['hardware_total'] += hardware_costs.get('total', 0)
            
            # Labor costs
            summary['labor_total'] += result.get('labor_costs', 0)
        
        # Calculate average cost per m²
        if summary['total_area_m2'] > 0:
            summary['avg_cost_per_m2'] = round(
                summary['total_cost'] / summary['total_area_m2'], 2
            )
        
        return summary
    
    def _generate_html_email(self, original_email: Dict, budget_results: List[Dict],
                           project_summary: Dict, extracted_data: List[Dict]) -> str:
        """Generate professional HTML email response"""
        
        # Extract project info if available
        project_info = {}
        if extracted_data:
            project_info = extracted_data[0].get('structured_data', {}).get('project_info', {})
        
        html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>Presupuesto Automatizado</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 0; padding: 20px; background-color: #f5f5f5; }}
        .container {{ max-width: 800px; margin: 0 auto; background-color: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
        .header {{ text-align: center; border-bottom: 2px solid #2c5aa0; padding-bottom: 20px; margin-bottom: 30px; }}
        .header h1 {{ color: #2c5aa0; margin: 0; font-size: 24px; }}
        .header p {{ color: #666; margin: 5px 0; }}
        .section {{ margin-bottom: 25px; }}
        .section h2 {{ color: #2c5aa0; border-bottom: 1px solid #ddd; padding-bottom: 5px; font-size: 18px; }}
        .summary-box {{ background-color: #e8f4fd; padding: 15px; border-radius: 5px; border-left: 4px solid #2c5aa0; }}
        .cost-item {{ background-color: #f9f9f9; margin: 10px 0; padding: 15px; border-radius: 5px; border: 1px solid #ddd; }}
        .cost-item h3 {{ margin: 0 0 10px 0; color: #333; font-size: 16px; }}
        .cost-breakdown {{ display: grid; grid-template-columns: 1fr 1fr; gap: 15px; margin: 10px 0; }}
        .cost-detail {{ padding: 8px; background-color: white; border-radius: 3px; }}
        .total-cost {{ font-weight: bold; color: #2c5aa0; font-size: 18px; text-align: right; margin-top: 10px; }}
        .footer {{ text-align: center; margin-top: 30px; padding-top: 20px; border-top: 1px solid #ddd; color: #666; font-size: 12px; }}
        .warning {{ background-color: #fff3cd; color: #856404; padding: 10px; border-radius: 5px; margin: 10px 0; }}
        table {{ width: 100%; border-collapse: collapse; margin: 10px 0; }}
        th, td {{ padding: 8px; text-align: left; border-bottom: 1px solid #ddd; }}
        th {{ background-color: #f8f9fa; font-weight: bold; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🏗️ Presupuesto Automatizado</h1>
            <p>Estimación de Costos para Aberturas CAD</p>
            <p><strong>Fecha:</strong> {datetime.now().strftime('%d/%m/%Y %H:%M')}</p>
        </div>

        <div class="section">
            <h2>📧 Información del Pedido</h2>
            <p><strong>Asunto:</strong> {original_email.get('subject', 'N/A')}</p>
            <p><strong>Remitente:</strong> {original_email.get('sender', 'N/A')}</p>
            {self._format_project_info(project_info)}
        </div>

        <div class="section">
            <h2>📊 Resumen del Proyecto</h2>
            <div class="summary-box">
                <table>
                    <tr>
                        <td><strong>Total de Aberturas:</strong></td>
                        <td>{project_summary['total_items']}</td>
                    </tr>
                    <tr>
                        <td><strong>Área Total:</strong></td>
                        <td>{project_summary['total_area_m2']:.2f} m²</td>
                    </tr>
                    <tr>
                        <td><strong>Costo de Materiales:</strong></td>
                        <td>${project_summary['material_total']:,.2f}</td>
                    </tr>
                    <tr>
                        <td><strong>Costo de Herrajes:</strong></td>
                        <td>${project_summary['hardware_total']:,.2f}</td>
                    </tr>
                    <tr>
                        <td><strong>Costo de Mano de Obra:</strong></td>
                        <td>${project_summary['labor_total']:,.2f}</td>
                    </tr>
                    <tr style="border-top: 2px solid #2c5aa0;">
                        <td><strong>TOTAL ESTIMADO:</strong></td>
                        <td class="total-cost">${project_summary['total_cost']:,.2f}</td>
                    </tr>
                    <tr>
                        <td><strong>Costo por m²:</strong></td>
                        <td>${project_summary['avg_cost_per_m2']:.2f}/m²</td>
                    </tr>
                </table>
            </div>
        </div>

        <div class="section">
            <h2>🔍 Detalle por Abertura</h2>
            {self._format_detailed_costs(budget_results)}
        </div>

        <div class="section">
            <div class="warning">
                <strong>⚠️ Importante:</strong> Esta es una estimación automática basada en las especificaciones 
                extraídas del documento PDF. Los costos finales pueden variar según condiciones específicas 
                del proyecto, disponibilidad de materiales y requerimientos adicionales no especificados.
            </div>
        </div>

        <div class="section">
            <h2>📝 Próximos Pasos</h2>
            <p>Para proceder con este presupuesto:</p>
            <ul>
                <li>Revisar las especificaciones extraídas automáticamente</li>
                <li>Confirmar las dimensiones y materiales</li>
                <li>Solicitar presupuesto formal si la estimación es satisfactoria</li>
                <li>Programar visita técnica si es necesario</li>
            </ul>
        </div>

        <div class="footer">
            <p>Presupuesto generado automáticamente por el Sistema de Automatización de Presupuestos</p>
            <p>Este sistema procesa aproximadamente {self._get_processing_stats()}</p>
            <p>Para consultas, responder a este correo o contactar al equipo técnico</p>
        </div>
    </div>
</body>
</html>
        """
        
        return html
    
    def _format_project_info(self, project_info: Dict) -> str:
        """Format project information section"""
        if not project_info:
            return ""
        
        info_html = ""
        if project_info.get('name'):
            info_html += f"<p><strong>Proyecto:</strong> {project_info['name']}</p>"
        if project_info.get('director'):
            info_html += f"<p><strong>Director:</strong> {project_info['director']}</p>"
        if project_info.get('architect'):
            info_html += f"<p><strong>Arquitecto:</strong> {project_info['architect']}</p>"
        if project_info.get('date'):
            info_html += f"<p><strong>Fecha Proyecto:</strong> {project_info['date']}</p>"
        
        return info_html
    
    def _format_detailed_costs(self, budget_results: List[Dict]) -> str:
        """Format detailed cost breakdown for each opening"""
        details_html = ""
        
        for i, result in enumerate(budget_results, 1):
            opening_id = result.get('opening_id', f'Item {i}')
            
            details_html += f"""
            <div class="cost-item">
                <h3>🚪 {opening_id}</h3>
                
                <div class="cost-breakdown">
                    <div class="cost-detail">
                        <strong>📏 Dimensiones:</strong><br>
                        Área: {result.get('area_m2', 0):.2f} m²<br>
                        Cantidad: {result.get('quantity', 1)} unidades
                    </div>
                    
                    <div class="cost-detail">
                        <strong>💰 Costos:</strong><br>
                        Materiales: ${result.get('material_costs', {}).get('total', 0):,.2f}<br>
                        Herrajes: ${result.get('hardware_costs', {}).get('total', 0):,.2f}<br>
                        Mano de obra: ${result.get('labor_costs', 0):,.2f}
                    </div>
                </div>
                
                <div class="total-cost">
                    Total: ${result.get('total_cost', 0):,.2f}
                </div>
                
                {self._format_material_details(result.get('material_costs', {}))}
                {self._format_hardware_details(result.get('hardware_costs', {}))}
            </div>
            """
        
        return details_html
    
    def _format_material_details(self, material_costs: Dict) -> str:
        """Format material cost details"""
        if not material_costs.get('items'):
            return ""
        
        details = "<div style='margin-top: 10px;'><strong>Materiales:</strong><ul>"
        
        for item in material_costs['items']:
            details += f"""
            <li>{item.get('material', 'N/A')} - 
                {item.get('area_m2', 0):.2f} m² × 
                ${item.get('price_per_m2', 0):.2f}/m² = 
                ${item.get('cost', 0):,.2f}</li>
            """
        
        details += "</ul></div>"
        return details
    
    def _format_hardware_details(self, hardware_costs: Dict) -> str:
        """Format hardware cost details"""
        if not hardware_costs.get('items'):
            return ""
        
        details = "<div style='margin-top: 10px;'><strong>Herrajes:</strong><ul>"
        
        for item in hardware_costs['items']:
            details += f"""
            <li>{item.get('hardware', 'N/A')} - 
                {item.get('quantity', 1)} unidades × 
                ${item.get('unit_cost', 0):.2f} = 
                ${item.get('cost', 0):,.2f}</li>
            """
        
        details += "</ul></div>"
        return details
    
    def _get_processing_stats(self) -> str:
        """Get processing statistics for footer"""
        return "solicitudes automáticamente las 24 horas, reduciendo tiempos de respuesta de días a minutos"
    
    def _generate_error_response(self, error_message: str) -> str:
        """Generate error response email"""
        html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>Error en Procesamiento</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 0; padding: 20px; background-color: #f5f5f5; }}
        .container {{ max-width: 600px; margin: 0 auto; background-color: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
        .error-box {{ background-color: #f8d7da; color: #721c24; padding: 15px; border-radius: 5px; border: 1px solid #f5c6cb; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>❌ Error en el Procesamiento</h1>
        
        <div class="error-box">
            <p><strong>No pudimos procesar automáticamente su solicitud de presupuesto.</strong></p>
            <p><strong>Error:</strong> {error_message}</p>
        </div>
        
        <h2>🔄 Próximos Pasos</h2>
        <p>Su solicitud será:</p>
        <ul>
            <li>Revisada manualmente por nuestro equipo técnico</li>
            <li>Procesada en un plazo máximo de 24 horas</li>
            <li>Respondida con un presupuesto detallado</li>
        </ul>
        
        <p>Gracias por su paciencia.</p>
        
        <div style="text-align: center; margin-top: 30px; color: #666; font-size: 12px;">
            Sistema Automatizado de Presupuestos - {datetime.now().strftime('%d/%m/%Y %H:%M')}
        </div>
    </div>
</body>
</html>
        """
        
        return html
    
    async def generate_summary_report(self, processing_results: List[Dict]) -> str:
        """Generate summary report for multiple processed emails"""
        total_processed = len(processing_results)
        total_cost = sum(r.get('total_cost', 0) for r in processing_results)
        
        html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>Reporte de Procesamiento</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 0; padding: 20px; }}
        .container {{ max-width: 800px; margin: 0 auto; }}
        .summary {{ background-color: #e8f4fd; padding: 20px; border-radius: 10px; margin: 20px 0; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>📊 Reporte de Procesamiento Diario</h1>
        
        <div class="summary">
            <h2>Resumen del Día</h2>
            <p><strong>Emails Procesados:</strong> {total_processed}</p>
            <p><strong>Valor Total Estimado:</strong> ${total_cost:,.2f}</p>
            <p><strong>Promedio por Solicitud:</strong> ${total_cost/total_processed if total_processed > 0 else 0:,.2f}</p>
        </div>
        
        <h2>Detalles por Procesamiento</h2>
        """
        
        for i, result in enumerate(processing_results, 1):
            html += f"""
            <div style="border: 1px solid #ddd; padding: 15px; margin: 10px 0; border-radius: 5px;">
                <h3>Procesamiento #{i}</h3>
                <p><strong>Email ID:</strong> {result.get('message_id', 'N/A')}</p>
                <p><strong>Costo Total:</strong> ${result.get('total_cost', 0):,.2f}</p>
                <p><strong>Items Procesados:</strong> {result.get('items_processed', 0)}</p>
                <p><strong>Estado:</strong> {result.get('status', 'unknown')}</p>
            </div>
            """
        
        html += """
        </div>
    </div>
</body>
</html>
        """
        
        return html