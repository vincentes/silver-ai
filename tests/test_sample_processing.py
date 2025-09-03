"""
Test the budget automation system with sample data from the proposal
"""

import asyncio
import pytest
from src.core.nlp_extractor import NLPExtractor
from src.core.cost_calculator import CostCalculator
from src.core.response_generator import ResponseGenerator
from src.config.settings import Settings


# Sample text extracted from the proposal PDF
SAMPLE_PDF_TEXT = """
Polo Tecnológico Pando - Facultad de Química, UDELAR
Director: Arq. Horacio Flora
Arquitecto: Arq. Diego Ferrando  
Fecha: 05/2025
Revisión: Emisión para licitación

AL05 (SSHH Acceso/Laboratorio N°12): Puerta batiente antipánico
Cantidad: 1 IZ/1 DER
Dimensiones: Ancho 100 cm, Alto 215 cm (luz libre 90 cm)
Material: Serie Gala 66, Anolok Blanco
Vidrio: Flotado transparente
Herrajes: Brazo hidráulico, barra antipánico, 6 bisagras
Observaciones: Amure con grapas

AL01: Puerta batiente con cerradura
Cantidad: 1 IZ/1 DER  
Dimensiones: Ancho 80 cm, Alto 215 cm
Material: Serie Gala 66
Herrajes: Brazo hidráulico, 4 bisagras

AL02 (SSHH Vestuario): Puerta batiente
Cantidad: 1 IZ/1 DER
Dimensiones: Ancho 75 cm, Alto 215 cm  
Herrajes: Cierre interior, 4 bisagras

AL03 (SSHH Ducha): Puerta batiente
Cantidad: 1 IZ/1 DER
Dimensiones: Ancho 75 cm, Alto 215 cm
Herrajes: Cierre interior, 4 bisagras

AL04 (SSHH Damas): Cerramiento MDF
Cantidad: 1 IZ
Dimensiones: Ancho 71.5 cm, Alto 184 cm (tubo 50x50 mm)
Material: MDF 18 mm Melamínico Blanco, Aluminio Blanco
Herrajes: Bisagras acero inoxidable, pasador metálico
Observaciones: Anclajes con tacos expansivos
"""


async def test_full_processing():
    """Test the complete processing pipeline with sample data"""
    print("🧪 Testing Budget Automation System...")
    
    # Initialize components
    settings = Settings()
    nlp_extractor = NLPExtractor()
    cost_calculator = CostCalculator(settings)
    response_generator = ResponseGenerator(settings)
    
    # Initialize NLP
    await nlp_extractor.initialize()
    print("✅ NLP extractor initialized")
    
    # Mock PDF content
    pdf_content = {
        'text_content': SAMPLE_PDF_TEXT,
        'tables': [],
        'ocr_content': '',
        'page_count': 2
    }
    
    # Extract specifications
    specifications = await nlp_extractor.extract_specifications(pdf_content)
    print(f"✅ Extracted {len(specifications.get('openings', []))} openings")
    
    # Calculate costs for each opening
    budget_results = []
    total_cost = 0
    
    for opening in specifications.get('openings', []):
        cost_result = await cost_calculator.calculate_item_cost(opening)
        budget_results.append(cost_result)
        total_cost += cost_result.get('total_cost', 0)
        
        print(f"💰 {opening.get('id', 'Unknown')}: ${cost_result.get('total_cost', 0):,.2f}")
    
    print(f"✅ Total estimated cost: ${total_cost:,.2f}")
    
    # Generate sample response
    response_data = {
        'original_email': {
            'id': 'test_email_001', 
            'subject': 'Solicitud de presupuesto - Polo Tecnológico',
            'sender': 'cliente@example.com'
        },
        'budget_results': budget_results,
        'total_cost': total_cost,
        'extracted_data': [{'structured_data': specifications}]
    }
    
    response_html = await response_generator.generate_response(response_data)
    
    # Save sample response
    with open('sample_response.html', 'w', encoding='utf-8') as f:
        f.write(response_html)
    
    print("✅ Generated sample response (saved as sample_response.html)")
    
    # Verify against proposal example
    # AL05 example: (1.00 m x 2.15 m) x 2 units = 4.3 m²
    # Expected cost ~$1,400 total per proposal
    al05_result = next((r for r in budget_results if r.get('opening_id') == 'AL05'), None)
    
    if al05_result:
        expected_area = 4.3  # From proposal
        actual_area = al05_result.get('area_m2', 0) * al05_result.get('quantity', 1)
        
        print(f"\n📊 AL05 Validation:")
        print(f"   Expected area: {expected_area} m²")
        print(f"   Calculated area: {actual_area} m²")
        print(f"   Calculated cost: ${al05_result.get('total_cost', 0):,.2f}")
        print(f"   Proposal estimate: ~$1,400")
        
        if abs(actual_area - expected_area) < 0.5:
            print("✅ Area calculation matches proposal")
        else:
            print("⚠️  Area calculation differs from proposal")
    
    return {
        'specifications': specifications,
        'budget_results': budget_results, 
        'total_cost': total_cost,
        'openings_count': len(specifications.get('openings', []))
    }


async def test_individual_components():
    """Test individual system components"""
    print("\n🔧 Testing individual components...")
    
    # Test dimension extraction
    nlp = NLPExtractor()
    await nlp.initialize()
    
    test_text = "Dimensiones: Ancho 100 cm, Alto 215 cm"
    doc = nlp.nlp(test_text)
    dimensions = nlp._extract_measurements(doc, test_text)
    
    print(f"✅ Dimension extraction: {dimensions}")
    
    # Test cost calculation for known values
    settings = Settings()
    calculator = CostCalculator(settings)
    
    sample_opening = {
        'id': 'TEST01',
        'type': 'puerta_batiente',
        'dimensions': {'width': 100, 'height': 215, 'width_unit': 'cm', 'height_unit': 'cm'},
        'materials': ['Serie Gala 66'],
        'hardware': ['brazo hidráulico', '4 bisagras'],
        'quantity': {'total_units': 2, 'left_units': 1, 'right_units': 1}
    }
    
    cost_result = await calculator.calculate_item_cost(sample_opening)
    print(f"✅ Cost calculation: ${cost_result.get('total_cost', 0):,.2f}")
    
    return True


if __name__ == "__main__":
    print("🏗️ Budget Automation System - Test Suite")
    print("=" * 50)
    
    # Run tests
    result = asyncio.run(test_full_processing())
    print(f"\n📈 Test Results:")
    print(f"   Openings processed: {result['openings_count']}")
    print(f"   Total estimated value: ${result['total_cost']:,.2f}")
    
    # Test individual components
    asyncio.run(test_individual_components())
    
    print("\n✅ All tests completed!")
    print("📧 Check sample_response.html for generated email response")
    print("🚀 Run 'python src/main.py' to start the system")