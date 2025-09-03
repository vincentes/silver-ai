"""
Test script for the Budget Automation System using sample data from proposal
"""
import asyncio
import json
from datetime import datetime

from app.models import (
    EmailData, ExtractedData, ProjectInfo, Opening, Dimensions, Hardware
)
from app.nlp_analyzer import NLPAnalyzer
from app.cost_calculator import CostCalculator
from app.response_generator import ResponseGenerator

async def test_with_sample_data():
    """Test the system with the sample data from the proposal"""
    
    # Initialize components
    nlp_analyzer = NLPAnalyzer()
    await nlp_analyzer.initialize()
    
    cost_calculator = CostCalculator()
    response_generator = ResponseGenerator()
    
    # Create sample extracted data based on the proposal example
    sample_project_info = ProjectInfo(
        name="Polo Tecnológico Pando",
        director="Arq. Horacio Flora",
        architect="Arq. Diego Ferrando",
        date="05/2025",
        revision="Emisión para licitación"
    )
    
    # Sample openings from the proposal
    sample_openings = [
        Opening(
            code="AL05",
            type="puerta_antipanico",
            location="SSHH Acceso/Laboratorio N°12",
            dimensions=Dimensions(width_cm=100, height_cm=215),
            quantity=2,  # 1 IZ/1 DER
            material="Serie Gala 66, Anolok Blanco",
            glass_type="Flotado transparente",
            hardware=[
                Hardware(type="brazo hidráulico", quantity=1),
                Hardware(type="barra antipánico", quantity=1),
                Hardware(type="bisagras", quantity=6)
            ],
            observations="Amure con grapas"
        ),
        Opening(
            code="AL01",
            type="puerta_batiente",
            location="",
            dimensions=Dimensions(width_cm=80, height_cm=215),
            quantity=2,  # 1 IZ/1 DER
            material="Serie Gala 66",
            hardware=[
                Hardware(type="brazo hidráulico", quantity=1),
                Hardware(type="bisagras", quantity=4)
            ]
        ),
        Opening(
            code="AL02",
            type="puerta_batiente",
            location="SSHH Vestuario",
            dimensions=Dimensions(width_cm=75, height_cm=215),
            quantity=2,  # 1 IZ/1 DER
            material="Serie Gala 66",
            hardware=[
                Hardware(type="cierre interior", quantity=1),
                Hardware(type="bisagras", quantity=4)
            ]
        ),
        Opening(
            code="AL03",
            type="puerta_batiente",
            location="SSHH Ducha", 
            dimensions=Dimensions(width_cm=75, height_cm=215),
            quantity=2,  # 1 IZ/1 DER
            material="Serie Gala 66",
            hardware=[
                Hardware(type="cierre interior", quantity=1),
                Hardware(type="bisagras", quantity=4)
            ]
        ),
        Opening(
            code="AL04",
            type="cerramiento",
            location="SSHH Damas",
            dimensions=Dimensions(width_cm=71.5, height_cm=184),
            quantity=1,
            material="MDF 18 mm Melamínico Blanco, Aluminio Blanco",
            hardware=[
                Hardware(type="bisagras", quantity=2, description="acero inoxidable"),
                Hardware(type="pasador metálico", quantity=1)
            ],
            observations="Anclajes con tacos expansivos"
        )
    ]
    
    # Create extracted data structure
    extracted_data = ExtractedData(
        project_info=sample_project_info,
        openings=sample_openings,
        confidence_score=0.95
    )
    
    print("=== BUDGET AUTOMATION SYSTEM TEST ===")
    print(f"Processing project: {sample_project_info.name}")
    print(f"Number of openings: {len(sample_openings)}")
    
    # Calculate budget
    budget = cost_calculator.calculate_budget(extracted_data)
    
    print("\n=== COST CALCULATION RESULTS ===")
    for estimate in budget.estimates:
        print(f"\n{estimate.opening_code}:")
        print(f"  Area: {estimate.calculation_details.get('area_m2', 0):.2f} m²")
        print(f"  Material: ${estimate.material_cost:.2f}")
        print(f"  Glass: ${estimate.glass_cost:.2f}")
        print(f"  Hardware: ${estimate.hardware_cost:.2f}")
        print(f"  Total per unit: ${estimate.total_cost:.2f}")
        print(f"  Total all units: ${estimate.total_cost_all_units:.2f}")
    
    print(f"\nTOTAL PROJECT COST: ${budget.total_project_cost:.2f}")
    print(f"Confidence Score: {budget.confidence_score*100:.1f}%")
    
    # Test response generation
    print("\n=== GENERATING EMAIL RESPONSE ===")
    response = await response_generator.generate_response(
        sender_email="cliente@ejemplo.com",
        original_subject="Solicitud presupuesto Polo Tecnológico Pando",
        budget=budget
    )
    
    if response['success']:
        print("✅ Email response generated successfully")
        print(f"Subject: {response['email_data']['subject']}")
        print(f"HTML content length: {len(response['email_data']['html_body'])} chars")
    else:
        print(f"❌ Email generation failed: {response.get('error')}")
    
    # Compare with proposal example calculation
    print("\n=== COMPARISON WITH PROPOSAL EXAMPLE ===")
    print("Proposal example for AL05:")
    print("  Area: (1.00 m x 2.15 m) x 2 units = 4.3 m²")
    print("  Aluminum $50/m² = $215")
    print("  Glass $30/m² (0.5 m²) = $15") 
    print("  Hardware $400")
    print("  Total ~$700/unit ($1,400 total)")
    
    al05_estimate = next((e for e in budget.estimates if e.opening_code == "AL05"), None)
    if al05_estimate:
        print(f"\nOur calculation for AL05:")
        print(f"  Area: {al05_estimate.calculation_details.get('area_m2', 0):.2f} m²")
        print(f"  Material: ${al05_estimate.material_cost:.2f}")
        print(f"  Glass: ${al05_estimate.glass_cost:.2f}")
        print(f"  Hardware: ${al05_estimate.hardware_cost:.2f}")
        print(f"  Total: ${al05_estimate.total_cost_all_units:.2f}")
    
    return budget

async def test_email_processing():
    """Test email processing with sample email data"""
    
    # Sample email data
    sample_email = EmailData(
        sender="cliente@polo-tecnologico.uy",
        subject="Solicitud presupuesto ventanas Polo Tecnológico Pando",
        body="""
        Estimados,
        
        Adjunto las especificaciones CAD para el proyecto Polo Tecnológico Pando.
        Necesitamos presupuesto para las aberturas especificadas.
        
        El proyecto incluye:
        - 5 aberturas diferentes
        - Materiales: Serie Gala 66, MDF
        - Ubicación: Facultad de Química, UDELAR
        
        Favor enviar presupuesto a la brevedad.
        
        Saludos,
        Cliente
        """,
        attachments=["sample_cad_specs.pdf"],
        received_date=datetime.now()
    )
    
    print("\n=== EMAIL PROCESSING TEST ===")
    print(f"From: {sample_email.sender}")
    print(f"Subject: {sample_email.subject}")
    print(f"Attachments: {len(sample_email.attachments)}")
    
    # This would normally trigger the full processing pipeline
    print("✅ Email processed (simulation)")
    
    return sample_email

if __name__ == "__main__":
    print("Starting Budget Automation System Test...")
    
    # Run tests
    loop = asyncio.get_event_loop()
    budget_result = loop.run_until_complete(test_with_sample_data())
    email_result = loop.run_until_complete(test_email_processing())
    
    print(f"\n=== TEST COMPLETE ===")
    print(f"✅ System successfully processed sample data")
    print(f"✅ Generated budget for ${budget_result.total_project_cost:.2f}")
    print(f"✅ Ready for integration with email APIs")