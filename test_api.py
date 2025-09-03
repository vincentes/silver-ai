"""
Test API client for the Budget Automation System
Demonstrates how to interact with the system programmatically
"""

import asyncio
import json
import httpx
from typing import Dict, Any


async def test_system_health():
    """Test if the system is running"""
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get("http://localhost:8000/")
            print(f"✅ System status: {response.json()}")
            return True
        except Exception as e:
            print(f"❌ System not available: {e}")
            return False


async def test_manual_processing():
    """Test manual email processing with sample data"""
    
    # Sample email data based on the proposal
    sample_email = {
        "id": "test_email_001",
        "subject": "Solicitud de presupuesto - Polo Tecnológico Pando",
        "sender": "arq.ferrando@udelar.edu.uy",
        "date": "2024-01-15T10:00:00Z",
        "body": "Solicito presupuesto para aberturas según especificaciones adjuntas.",
        "attachments": [
            {
                "filename": "especificaciones_polo_tecnologico.pdf",
                "size": 524288,
                "mime_type": "application/pdf",
                "temp_path": "temp/sample_specs.pdf"
            }
        ],
        "pdf_attachments": [
            {
                "filename": "especificaciones_polo_tecnologico.pdf",
                "size": 524288,
                "mime_type": "application/pdf",
                "temp_path": "temp/sample_specs.pdf"
            }
        ]
    }
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        try:
            response = await client.post(
                "http://localhost:8000/process-email",
                json=sample_email
            )
            
            if response.status_code == 200:
                result = response.json()
                print("✅ Email processed successfully!")
                print(f"   Total cost: ${result.get('total_cost', 0):,.2f}")
                print(f"   Items processed: {result.get('items_processed', 0)}")
                return result
            else:
                print(f"❌ Processing failed: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            print(f"❌ API request failed: {e}")
            return None


async def test_get_stats():
    """Test getting system statistics"""
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get("http://localhost:8000/stats")
            if response.status_code == 200:
                stats = response.json()
                print("📊 System Statistics:")
                print(f"   Total emails processed: {stats.get('total_emails_processed', 0)}")
                print(f"   Total value processed: ${stats.get('total_value_processed', 0):,.2f}")
                print(f"   Success rate: {stats.get('success_rate', 0)}%")
                print(f"   Emails today: {stats.get('emails_today', 0)}")
                print(f"   Value today: ${stats.get('value_today', 0):,.2f}")
                return stats
            else:
                print(f"❌ Failed to get stats: {response.status_code}")
                return None
        except Exception as e:
            print(f"❌ Stats request failed: {e}")
            return None


async def create_sample_pdf():
    """Create a sample PDF with the proposal specifications"""
    sample_content = """
POLO TECNOLÓGICO PANDO
Facultad de Química - UDELAR

Director: Arq. Horacio Flora
Arquitecto: Arq. Diego Ferrando
Fecha: 05/2025
Revisión: Emisión para licitación

PLANILLA DE ABERTURAS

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
    
    # For a real implementation, you'd use reportlab or similar
    # to create an actual PDF. For testing, we can use the text content.
    print("📄 Sample PDF content created for testing")
    print("   In a real scenario, this would be an actual PDF file")
    
    return sample_content


async def main():
    """Main test function"""
    print("🧪 Budget Automation System - API Test Client")
    print("=" * 50)
    
    # Test 1: Health check
    print("\n1️⃣  Testing system health...")
    health_ok = await test_system_health()
    
    if not health_ok:
        print("❌ System is not running. Please start it first:")
        print("   ./run.sh")
        return
    
    # Test 2: Create sample content
    print("\n2️⃣  Creating sample content...")
    sample_content = await create_sample_pdf()
    
    # Test 3: Manual processing (would need actual PDF file)
    print("\n3️⃣  Testing manual processing...")
    print("   (Skipping - requires actual PDF file and Gmail setup)")
    
    # Test 4: Get statistics
    print("\n4️⃣  Testing statistics endpoint...")
    await test_get_stats()
    
    print("\n✅ API tests completed!")
    print("\n📋 To test full functionality:")
    print("   1. Set up Gmail API credentials")
    print("   2. Configure .env file")
    print("   3. Send an email with PDF attachment to monitored address")
    print("   4. Check logs/ directory for processing results")


if __name__ == "__main__":
    asyncio.run(main())