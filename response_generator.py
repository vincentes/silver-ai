import logging
import os
from typing import List, Dict, Optional
from pathlib import Path
import json
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib import colors
from reportlab.lib.units import inch
import pandas as pd

from models import ProjectEstimate, OpeningEstimate, ProcessingResult
from config import settings

logger = logging.getLogger(__name__)


class ResponseGenerator:
    """Generates formatted responses with cost overlays and detailed reports"""
    
    def __init__(self):
        self.output_dir = Path(settings.PROCESSED_DIR)
        self.output_dir.mkdir(exist_ok=True)
        
        # Initialize reportlab styles
        self.styles = getSampleStyleSheet()
    
    def generate_estimate_response(self, processing_result: ProcessingResult) -> Dict[str, str]:
        """Generate complete response package for a processing result"""
        if not processing_result.success or not processing_result.project_estimate:
            return self._generate_error_response(processing_result)
        
        project_estimate = processing_result.project_estimate
        email_request = processing_result.email_request
        
        # Generate timestamp for file naming
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        base_filename = f"estimate_{timestamp}_{email_request.sender_email.split('@')[0]}"
        
        response_files = {}
        
        try:
            # 1. Generate HTML response (for email)
            html_file = self.output_dir / f"{base_filename}.html"
            html_content = self._generate_html_response(project_estimate, processing_result)
            
            with open(html_file, 'w', encoding='utf-8') as f:
                f.write(html_content)
            
            response_files['html_response'] = str(html_file)
            
            # 2. Generate PDF report
            pdf_file = self.output_dir / f"{base_filename}_detailed.pdf"
            self._generate_pdf_report(project_estimate, str(pdf_file))
            response_files['pdf_report'] = str(pdf_file)
            
            # 3. Generate Excel breakdown
            excel_file = self.output_dir / f"{base_filename}_breakdown.xlsx" 
            self._generate_excel_breakdown(project_estimate, str(excel_file))
            response_files['excel_breakdown'] = str(excel_file)
            
            # 4. Generate JSON data (for potential API integration)
            json_file = self.output_dir / f"{base_filename}_data.json"
            self._generate_json_export(project_estimate, str(json_file))
            response_files['json_data'] = str(json_file)
            
            logger.info(f"Generated complete response package: {len(response_files)} files")
            
        except Exception as e:
            logger.error(f"Error generating response package: {e}")
            response_files['error'] = str(e)
        
        return response_files
    
    def _generate_html_response(self, project_estimate: ProjectEstimate, processing_result: ProcessingResult) -> str:
        """Generate enhanced HTML response with detailed breakdown"""
        project_info = project_estimate.project_info
        
        html_template = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <title>Presupuesto Automático - {project_info.name}</title>
            <style>
                body {{ 
                    font-family: 'Segoe UI', Arial, sans-serif; 
                    margin: 0; 
                    padding: 20px;
                    background-color: #f8f9fa;
                    line-height: 1.6;
                }}
                .container {{ 
                    max-width: 1200px; 
                    margin: 0 auto; 
                    background: white; 
                    padding: 30px; 
                    border-radius: 10px;
                    box-shadow: 0 4px 6px rgba(0,0,0,0.1);
                }}
                .header {{ 
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                    color: white; 
                    padding: 30px; 
                    border-radius: 8px; 
                    margin-bottom: 30px;
                    text-align: center;
                }}
                .header h1 {{ margin: 0; font-size: 2.2em; font-weight: 300; }}
                .header .subtitle {{ font-size: 1.1em; margin-top: 10px; opacity: 0.9; }}
                
                .project-info {{ 
                    display: grid; 
                    grid-template-columns: 1fr 1fr; 
                    gap: 20px; 
                    margin-bottom: 30px;
                    padding: 20px;
                    background: #f8f9fa;
                    border-radius: 8px;
                }}
                .info-item {{ margin-bottom: 10px; }}
                .info-label {{ font-weight: 600; color: #495057; }}
                
                .summary-cards {{ 
                    display: grid; 
                    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); 
                    gap: 20px; 
                    margin-bottom: 30px; 
                }}
                .card {{ 
                    background: white; 
                    padding: 20px; 
                    border-radius: 8px; 
                    box-shadow: 0 2px 4px rgba(0,0,0,0.1);
                    border-left: 4px solid #667eea;
                }}
                .card-value {{ font-size: 2em; font-weight: bold; color: #667eea; margin: 0; }}
                .card-label {{ color: #6c757d; font-size: 0.9em; margin: 5px 0 0 0; }}
                
                .estimate-table {{ 
                    width: 100%; 
                    border-collapse: collapse; 
                    margin: 20px 0; 
                    background: white;
                    box-shadow: 0 2px 4px rgba(0,0,0,0.1);
                    border-radius: 8px;
                    overflow: hidden;
                }}
                .estimate-table th {{ 
                    background: #343a40; 
                    color: white; 
                    padding: 15px 12px; 
                    text-align: left; 
                    font-weight: 600;
                }}
                .estimate-table td {{ 
                    padding: 12px; 
                    border-bottom: 1px solid #dee2e6; 
                }}
                .estimate-table tbody tr:hover {{ background-color: #f8f9fa; }}
                .total-row {{ 
                    background: linear-gradient(135deg, #28a745, #20c997) !important; 
                    color: white !important; 
                    font-weight: bold; 
                }}
                .total-row:hover {{ background: linear-gradient(135deg, #28a745, #20c997) !important; }}
                
                .breakdown-section {{ margin-top: 40px; }}
                .breakdown-grid {{ 
                    display: grid; 
                    grid-template-columns: 1fr 1fr; 
                    gap: 30px; 
                }}
                
                .cost-pie {{ 
                    text-align: center; 
                    padding: 20px; 
                    background: #f8f9fa; 
                    border-radius: 8px; 
                }}
                
                .footer {{ 
                    margin-top: 40px; 
                    padding: 20px; 
                    background: #e9ecef; 
                    border-radius: 8px; 
                    text-align: center;
                }}
                .disclaimer {{ font-size: 0.9em; color: #6c757d; margin-bottom: 10px; }}
                .timestamp {{ font-size: 0.8em; color: #adb5bd; }}
                
                @media (max-width: 768px) {{
                    .project-info, .breakdown-grid {{ grid-template-columns: 1fr; }}
                    .summary-cards {{ grid-template-columns: 1fr; }}
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>Presupuesto Automático</h1>
                    <div class="subtitle">{project_info.name}</div>
                </div>
                
                <div class="project-info">
                    <div>
                        <div class="info-item">
                            <span class="info-label">Proyecto:</span> {project_info.name}
                        </div>
                        {f'<div class="info-item"><span class="info-label">Director:</span> {project_info.director}</div>' if project_info.director else ''}
                        {f'<div class="info-item"><span class="info-label">Arquitecto:</span> {project_info.architect}</div>' if project_info.architect else ''}
                    </div>
                    <div>
                        <div class="info-item">
                            <span class="info-label">Fecha cotización:</span> {project_estimate.created_at.strftime('%d/%m/%Y %H:%M')}
                        </div>
                        {f'<div class="info-item"><span class="info-label">Fecha proyecto:</span> {project_info.date}</div>' if project_info.date else ''}
                        <div class="info-item">
                            <span class="info-label">Tiempo procesamiento:</span> {processing_result.processing_time_seconds:.2f}s
                        </div>
                    </div>
                </div>
        """
        
        # Summary cards
        total_area = sum(est.opening.get_area_m2() for est in project_estimate.opening_estimates)
        cost_summary = self.cost_calculator.get_cost_breakdown_summary(project_estimate)
        
        html_template += f"""
                <div class="summary-cards">
                    <div class="card">
                        <p class="card-value">{len(project_estimate.opening_estimates)}</p>
                        <p class="card-label">Total Aberturas</p>
                    </div>
                    <div class="card">
                        <p class="card-value">{total_area:.1f} m²</p>
                        <p class="card-label">Área Total</p>
                    </div>
                    <div class="card">
                        <p class="card-value">${project_estimate.total_project_cost:.0f}</p>
                        <p class="card-label">Costo Total</p>
                    </div>
                    <div class="card">
                        <p class="card-value">${project_estimate.total_project_cost/total_area:.0f}/m²</p>
                        <p class="card-label">Costo por m²</p>
                    </div>
                </div>
                
                <h2>Detalle de Aberturas</h2>
                <table class="estimate-table">
                    <thead>
                        <tr>
                            <th>Código</th>
                            <th>Descripción</th>
                            <th>Dimensiones</th>
                            <th>Cant.</th>
                            <th>Área (m²)</th>
                            <th>Costo Unit. (USD)</th>
                            <th>Total (USD)</th>
                        </tr>
                    </thead>
                    <tbody>
        """
        
        for estimate in project_estimate.opening_estimates:
            opening = estimate.opening
            html_template += f"""
                        <tr>
                            <td><strong>{opening.code}</strong></td>
                            <td>{opening.description}</td>
                            <td>{opening.width_cm:.0f} × {opening.height_cm:.0f} cm</td>
                            <td>{opening.get_total_quantity()}</td>
                            <td>{opening.get_area_m2():.2f}</td>
                            <td>${estimate.unit_cost:.2f}</td>
                            <td><strong>${estimate.total_cost:.2f}</strong></td>
                        </tr>
            """
        
        html_template += f"""
                        <tr class="total-row">
                            <td colspan="6"><strong>TOTAL PROYECTO</strong></td>
                            <td><strong>${project_estimate.total_project_cost:.2f}</strong></td>
                        </tr>
                    </tbody>
                </table>
                
                <div class="breakdown-section">
                    <h2>Desglose de Costos</h2>
                    <div class="breakdown-grid">
                        <div>
                            <table class="estimate-table">
                                <thead>
                                    <tr><th>Concepto</th><th>Costo (USD)</th><th>%</th></tr>
                                </thead>
                                <tbody>
                                    <tr>
                                        <td>Aluminio/Materiales</td>
                                        <td>${cost_summary['aluminum_total']:.2f}</td>
                                        <td>{(cost_summary['aluminum_total']/cost_summary['total']*100):.1f}%</td>
                                    </tr>
                                    <tr>
                                        <td>Vidrio</td>
                                        <td>${cost_summary['glass_total']:.2f}</td>
                                        <td>{(cost_summary['glass_total']/cost_summary['total']*100):.1f}%</td>
                                    </tr>
                                    <tr>
                                        <td>Herrajes</td>
                                        <td>${cost_summary['hardware_total']:.2f}</td>
                                        <td>{(cost_summary['hardware_total']/cost_summary['total']*100):.1f}%</td>
                                    </tr>
                                    <tr>
                                        <td>Mano de Obra</td>
                                        <td>${cost_summary['labor_total']:.2f}</td>
                                        <td>{(cost_summary['labor_total']/cost_summary['total']*100):.1f}%</td>
                                    </tr>
                                    <tr class="total-row">
                                        <td><strong>TOTAL</strong></td>
                                        <td><strong>${cost_summary['total']:.2f}</strong></td>
                                        <td><strong>100%</strong></td>
                                    </tr>
                                </tbody>
                            </table>
                        </div>
                        
                        <div class="cost-pie">
                            <h3>Distribución de Costos</h3>
                            <div style="margin: 20px 0;">
                                <div style="margin: 10px 0;">
                                    <span style="background: #667eea; color: white; padding: 5px 10px; border-radius: 3px;">
                                        Materiales: {(cost_summary['aluminum_total']/cost_summary['total']*100):.1f}%
                                    </span>
                                </div>
                                <div style="margin: 10px 0;">
                                    <span style="background: #764ba2; color: white; padding: 5px 10px; border-radius: 3px;">
                                        Vidrio: {(cost_summary['glass_total']/cost_summary['total']*100):.1f}%
                                    </span>
                                </div>
                                <div style="margin: 10px 0;">
                                    <span style="background: #f093fb; color: white; padding: 5px 10px; border-radius: 3px;">
                                        Herrajes: {(cost_summary['hardware_total']/cost_summary['total']*100):.1f}%
                                    </span>
                                </div>
                                <div style="margin: 10px 0;">
                                    <span style="background: #f5576c; color: white; padding: 5px 10px; border-radius: 3px;">
                                        M. Obra: {(cost_summary['labor_total']/cost_summary['total']*100):.1f}%
                                    </span>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
        """
        
        # Add detailed opening specifications
        html_template += """
                <h2>Especificaciones Detalladas</h2>
        """
        
        for estimate in project_estimate.opening_estimates:
            opening = estimate.opening
            html_template += f"""
                <div style="margin: 20px 0; padding: 20px; background: #f8f9fa; border-radius: 8px; border-left: 4px solid #667eea;">
                    <h3 style="margin: 0 0 15px 0; color: #343a40;">{opening.code} - {opening.description}</h3>
                    
                    <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 20px;">
                        <div>
                            <h4>Especificaciones:</h4>
                            <ul style="margin: 0; padding-left: 20px;">
                                <li><strong>Dimensiones:</strong> {opening.width_cm:.0f} × {opening.height_cm:.0f} cm</li>
                                <li><strong>Cantidad:</strong> {opening.get_total_quantity()} unidades</li>
                                <li><strong>Área total:</strong> {opening.get_area_m2():.2f} m²</li>
                                <li><strong>Tipo:</strong> {opening.opening_type.value}</li>
                                {f'<li><strong>Material:</strong> {opening.material_series.value if opening.material_series else "Estándar"}</li>'}
                                {f'<li><strong>Color:</strong> {opening.material_color}</li>' if opening.material_color else ''}
                                {f'<li><strong>Vidrio:</strong> {opening.glass_type.value}</li>' if opening.glass_type else ''}
                                {f'<li><strong>Ubicación:</strong> {opening.location}</li>' if opening.location else ''}
                            </ul>
                        </div>
                        
                        <div>
                            <h4>Desglose de Costo:</h4>
                            <ul style="margin: 0; padding-left: 20px;">
                                <li>Aluminio: <strong>${estimate.cost_breakdown.aluminum_cost:.2f}</strong></li>
                                <li>Vidrio: <strong>${estimate.cost_breakdown.glass_cost:.2f}</strong></li>
                                <li>Herrajes: <strong>${estimate.cost_breakdown.hardware_cost:.2f}</strong></li>
                                <li>Mano de obra: <strong>${estimate.cost_breakdown.labor_cost:.2f}</strong></li>
                                <li style="border-top: 1px solid #dee2e6; margin-top: 10px; padding-top: 10px;">
                                    <strong>Total: ${estimate.total_cost:.2f}</strong>
                                </li>
                            </ul>
                            {f'<div style="margin-top: 15px; font-size: 0.9em; color: #6c757d;">Notas: {estimate.notes}</div>' if estimate.notes else ''}
                        </div>
                    </div>
                </div>
            """
        
        html_template += f"""
                <div class="footer">
                    <div class="disclaimer">
                        <strong>Importante:</strong> Este es un presupuesto automático preliminar basado en reglas predefinidas. 
                        Las estimaciones pueden requerir ajustes según especificaciones exactas del proyecto y condiciones específicas del sitio.
                        Para cotizaciones finales o modificaciones, por favor contacte a nuestro equipo técnico.
                    </div>
                    <div class="timestamp">
                        Presupuesto generado automáticamente el {datetime.now().strftime('%d/%m/%Y a las %H:%M')}
                        <br>Sistema de Automatización de Presupuestos v{settings.VERSION}
                    </div>
                </div>
            </div>
        </body>
        </html>
        """
        
        return html_template
    
    def _generate_pdf_report(self, project_estimate: ProjectEstimate, output_path: str):
        """Generate detailed PDF report"""
        try:
            doc = SimpleDocTemplate(output_path, pagesize=A4)
            story = []
            
            # Title
            title = Paragraph(f"Presupuesto Automático - {project_estimate.project_info.name}", 
                            self.styles['Title'])
            story.append(title)
            story.append(Spacer(1, 12))
            
            # Project info
            project_data = [
                ['Proyecto:', project_estimate.project_info.name],
                ['Fecha cotización:', project_estimate.created_at.strftime('%d/%m/%Y %H:%M')],
            ]
            
            if project_estimate.project_info.director:
                project_data.append(['Director:', project_estimate.project_info.director])
            if project_estimate.project_info.architect:
                project_data.append(['Arquitecto:', project_estimate.project_info.architect])
            
            project_table = Table(project_data)
            project_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
                ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ]))
            
            story.append(project_table)
            story.append(Spacer(1, 20))
            
            # Opening details table
            table_data = [['Código', 'Descripción', 'Dimensiones (cm)', 'Cant.', 'Área (m²)', 'Costo Unit. (USD)', 'Total (USD)']]
            
            for estimate in project_estimate.opening_estimates:
                opening = estimate.opening
                table_data.append([
                    opening.code,
                    opening.description[:40] + '...' if len(opening.description) > 40 else opening.description,
                    f"{opening.width_cm:.0f} × {opening.height_cm:.0f}",
                    str(opening.get_total_quantity()),
                    f"{opening.get_area_m2():.2f}",
                    f"${estimate.unit_cost:.2f}",
                    f"${estimate.total_cost:.2f}"
                ])
            
            # Add total row
            table_data.append(['', '', '', '', '', 'TOTAL:', f"${project_estimate.total_project_cost:.2f}"])
            
            estimate_table = Table(table_data)
            estimate_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -2), colors.beige),
                ('BACKGROUND', (0, -1), (-1, -1), colors.lightgreen),
                ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            
            story.append(estimate_table)
            story.append(PageBreak())
            
            # Detailed specifications for each opening
            story.append(Paragraph("Especificaciones Detalladas", self.styles['Heading1']))
            story.append(Spacer(1, 12))
            
            for estimate in project_estimate.opening_estimates:
                opening = estimate.opening
                
                # Opening header
                story.append(Paragraph(f"{opening.code} - {opening.description}", self.styles['Heading2']))
                
                # Specifications
                spec_data = [
                    ['Dimensiones:', f"{opening.width_cm:.1f} × {opening.height_cm:.1f} cm"],
                    ['Cantidad total:', f"{opening.get_total_quantity()} unidades"],
                    ['Área total:', f"{opening.get_area_m2():.2f} m²"],
                    ['Tipo:', opening.opening_type.value],
                ]
                
                if opening.material_series:
                    spec_data.append(['Material:', opening.material_series.value])
                if opening.material_color:
                    spec_data.append(['Color:', opening.material_color])
                if opening.glass_type:
                    spec_data.append(['Vidrio:', opening.glass_type.value])
                if opening.location:
                    spec_data.append(['Ubicación:', opening.location])
                
                spec_table = Table(spec_data)
                spec_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
                    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                    ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
                    ('FONTSIZE', (0, 0), (-1, -1), 9),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
                ]))
                
                story.append(spec_table)
                story.append(Spacer(1, 10))
                
                # Cost breakdown
                cost_data = [
                    ['Aluminio/Material:', f"${estimate.cost_breakdown.aluminum_cost:.2f}"],
                    ['Vidrio:', f"${estimate.cost_breakdown.glass_cost:.2f}"],
                    ['Herrajes:', f"${estimate.cost_breakdown.hardware_cost:.2f}"],
                    ['Mano de obra:', f"${estimate.cost_breakdown.labor_cost:.2f}"],
                    ['TOTAL:', f"${estimate.total_cost:.2f}"],
                ]
                
                cost_table = Table(cost_data)
                cost_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (0, -1), colors.lightblue),
                    ('BACKGROUND', (0, -1), (-1, -1), colors.lightgreen),
                    ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
                    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                    ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
                    ('FONTSIZE', (0, 0), (-1, -1), 9),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
                ]))
                
                story.append(cost_table)
                story.append(Spacer(1, 20))
            
            # Build PDF
            doc.build(story)
            logger.info(f"PDF report generated: {output_path}")
            
        except Exception as e:
            logger.error(f"Error generating PDF report: {e}")
    
    def _generate_excel_breakdown(self, project_estimate: ProjectEstimate, output_path: str):
        """Generate Excel file with detailed cost breakdown"""
        try:
            with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
                # Project summary sheet
                summary_data = {
                    'Concepto': ['Total Aberturas', 'Área Total (m²)', 'Costo Total (USD)', 'Costo por m² (USD)'],
                    'Valor': [
                        len(project_estimate.opening_estimates),
                        f"{sum(est.opening.get_area_m2() for est in project_estimate.opening_estimates):.2f}",
                        f"${project_estimate.total_project_cost:.2f}",
                        f"${project_estimate.total_project_cost/max(sum(est.opening.get_area_m2() for est in project_estimate.opening_estimates), 1):.2f}"
                    ]
                }
                
                pd.DataFrame(summary_data).to_excel(writer, sheet_name='Resumen', index=False)
                
                # Detailed openings sheet
                opening_rows = []
                for estimate in project_estimate.opening_estimates:
                    opening = estimate.opening
                    opening_rows.append({
                        'Código': opening.code,
                        'Descripción': opening.description,
                        'Tipo': opening.opening_type.value,
                        'Ancho (cm)': opening.width_cm,
                        'Alto (cm)': opening.height_cm,
                        'Cantidad': opening.get_total_quantity(),
                        'Área (m²)': round(opening.get_area_m2(), 2),
                        'Material': opening.material_series.value if opening.material_series else 'Estándar',
                        'Color': opening.material_color or '',
                        'Vidrio': opening.glass_type.value if opening.glass_type else '',
                        'Ubicación': opening.location or '',
                        'Costo Aluminio': estimate.cost_breakdown.aluminum_cost,
                        'Costo Vidrio': estimate.cost_breakdown.glass_cost,
                        'Costo Herrajes': estimate.cost_breakdown.hardware_cost,
                        'Costo M.O.': estimate.cost_breakdown.labor_cost,
                        'Costo Unitario': estimate.unit_cost,
                        'Costo Total': estimate.total_cost,
                        'Notas': estimate.notes or ''
                    })
                
                pd.DataFrame(opening_rows).to_excel(writer, sheet_name='Aberturas', index=False)
                
                # Cost breakdown sheet
                cost_summary = self.cost_calculator.get_cost_breakdown_summary(project_estimate)
                breakdown_data = {
                    'Concepto': ['Aluminio/Material', 'Vidrio', 'Herrajes', 'Mano de Obra'],
                    'Costo (USD)': [
                        cost_summary['aluminum_total'],
                        cost_summary['glass_total'], 
                        cost_summary['hardware_total'],
                        cost_summary['labor_total']
                    ],
                    'Porcentaje': [
                        round(cost_summary['aluminum_total']/cost_summary['total']*100, 1),
                        round(cost_summary['glass_total']/cost_summary['total']*100, 1),
                        round(cost_summary['hardware_total']/cost_summary['total']*100, 1),
                        round(cost_summary['labor_total']/cost_summary['total']*100, 1)
                    ]
                }
                
                pd.DataFrame(breakdown_data).to_excel(writer, sheet_name='Desglose', index=False)
            
            logger.info(f"Excel breakdown generated: {output_path}")
            
        except Exception as e:
            logger.error(f"Error generating Excel file: {e}")
    
    def _generate_json_export(self, project_estimate: ProjectEstimate, output_path: str):
        """Generate JSON export for API integration"""
        try:
            # Convert to dict (Pydantic models support this)
            estimate_dict = project_estimate.dict()
            
            # Add processing metadata
            estimate_dict['export_metadata'] = {
                'generated_at': datetime.now().isoformat(),
                'system_version': settings.VERSION,
                'currency': 'USD'
            }
            
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(estimate_dict, f, indent=2, ensure_ascii=False, default=str)
            
            logger.info(f"JSON export generated: {output_path}")
            
        except Exception as e:
            logger.error(f"Error generating JSON export: {e}")
    
    def _generate_error_response(self, processing_result: ProcessingResult) -> Dict[str, str]:
        """Generate error response for failed processing"""
        error_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <title>Error en Procesamiento de Presupuesto</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .error {{ background-color: #f8d7da; border: 1px solid #f5c6cb; color: #721c24; padding: 20px; border-radius: 5px; }}
            </style>
        </head>
        <body>
            <div class="error">
                <h2>Error en Procesamiento</h2>
                <p>No pudimos procesar su solicitud de presupuesto automáticamente.</p>
                <p><strong>Error:</strong> {processing_result.error_message}</p>
                <p>Por favor, revise que su email contenga especificaciones claras o adjunte documentos PDF con la información del proyecto.</p>
                <p>Para asistencia manual, contacte a nuestro equipo técnico.</p>
            </div>
        </body>
        </html>
        """
        
        return {'error_response': error_html}


def test_response_generator():
    """Test the response generator"""
    from pdf_extractor import PDFExtractor
    from cost_calculator import CostCalculator
    from models import EmailRequest
    
    # Create test data
    extractor = PDFExtractor()
    calculator = CostCalculator()
    generator = ResponseGenerator()
    
    # Get sample project and calculate estimate
    project_info = extractor.extract_sample_data()
    project_estimate = calculator.calculate_project_estimate(project_info)
    
    # Create mock processing result
    processing_result = ProcessingResult(
        email_request=EmailRequest(
            sender_email="test@client.com",
            subject="Presupuesto ventanas proyecto",
            body="Solicitud de presupuesto para proyecto"
        ),
        project_estimate=project_estimate,
        success=True,
        processing_time_seconds=2.5
    )
    
    # Generate response package
    response_files = generator.generate_estimate_response(processing_result)
    
    print("Response generator test completed:")
    for file_type, file_path in response_files.items():
        print(f"  {file_type}: {file_path}")


if __name__ == "__main__":
    test_response_generator()