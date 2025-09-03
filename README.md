# Budget Automation System v1.0

## Descripción

Sistema de automatización para la generación de presupuestos de diseños de ventanas CAD usando inteligencia artificial. Reduce 4-7 horas diarias de trabajo manual y aumenta la tasa de cumplimiento del 40% al 70%.

## Características Principales

- 🤖 **Análisis automático de correos**: Extrae datos clave de correos y archivos PDF adjuntos
- 💰 **Cálculo de costos**: Algoritmos basados en reglas predefinidas para estimaciones precisas  
- 📧 **Respuesta automática**: Envía correos con estimaciones marcadas para revisión
- 🔗 **Integración APIs**: Compatible con Gmail, Outlook y Zapier
- 📊 **Análisis de documentos**: Procesamiento avanzado de PDFs con especificaciones CAD

## Tecnologías Utilizadas

- **Backend**: Python 3.9+, FastAPI, SQLAlchemy
- **NLP/AI**: spaCy, OpenAI API, Langchain
- **Procesamiento PDF**: PyPDF2, pdfplumber, PyMuPDF
- **APIs Email**: Google Gmail API, Microsoft Outlook API
- **Automatización**: Zapier, webhooks
- **Base de datos**: SQLite (desarrollo), PostgreSQL (producción)

## Estructura del Proyecto

```
/workspace/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI application
│   ├── config.py              # Configuration settings
│   ├── models.py              # Pydantic data models
│   ├── email_processor.py     # Email API handling
│   ├── pdf_extractor.py       # PDF parsing and extraction
│   ├── nlp_analyzer.py        # NLP and AI analysis
│   ├── cost_calculator.py     # Cost estimation engine
│   ├── response_generator.py  # Email response generation
│   └── zapier_integration.py  # Zapier automation
├── requirements.txt           # Python dependencies
├── .env.example              # Environment variables template
├── test_system.py            # System testing script
└── README.md                 # This file
```

## Instalación

1. **Clonar repositorio** (ya hecho)

2. **Instalar dependencias**:
```bash
pip install -r requirements.txt
```

3. **Descargar modelo de spaCy español**:
```bash
python -m spacy download es_core_news_sm
```

4. **Configurar variables de entorno**:
```bash
cp .env.example .env
# Editar .env con sus credenciales
```

5. **Ejecutar sistema**:
```bash
python -m app.main
```

## Configuración

### Variables de Entorno Requeridas

```env
# Gmail API
GMAIL_CLIENT_ID=your_gmail_client_id
GMAIL_CLIENT_SECRET=your_gmail_client_secret
GMAIL_REFRESH_TOKEN=your_gmail_refresh_token

# OpenAI/xAI
OPENAI_API_KEY=your_openai_api_key
XAI_API_KEY=your_xai_api_key

# Zapier
ZAPIER_WEBHOOK_URL=your_zapier_webhook_url

# Reglas de costos (configurables por cliente)
DEFAULT_ALUMINUM_COST_PER_M2=50
DEFAULT_GLASS_COST_PER_M2=30
DEFAULT_HARDWARE_BASE_COST=400
```

## Uso

### 1. Procesamiento Manual de Correos

```bash
curl -X POST "http://localhost:8000/process-email" \
  -H "Content-Type: application/json" \
  -d '{
    "sender": "cliente@ejemplo.com",
    "subject": "Solicitud presupuesto",
    "body": "Adjunto especificaciones CAD",
    "attachments": ["ruta/al/archivo.pdf"]
  }'
```

### 2. Webhook Automático (Zapier)

El sistema recibe automáticamente correos vía webhook en:
```
POST /webhook/email
```

### 3. Configuración de Reglas de Costo

```bash
curl -X POST "http://localhost:8000/update-cost-rules" \
  -H "Content-Type: application/json" \
  -d '{
    "aluminum_cost_per_m2": 55,
    "glass_cost_per_m2": 35,
    "hardware_base_cost": 450
  }'
```

## Ejemplo de Datos Extraídos

El sistema extrae automáticamente:

```json
{
  "project_info": {
    "name": "Polo Tecnológico Pando",
    "director": "Arq. Horacio Flora",
    "architect": "Arq. Diego Ferrando",
    "date": "05/2025"
  },
  "openings": [
    {
      "code": "AL05",
      "type": "puerta_antipanico",
      "dimensions": {"width_cm": 100, "height_cm": 215},
      "quantity": 2,
      "material": "Serie Gala 66",
      "glass_type": "Flotado transparente",
      "hardware": [
        {"type": "brazo hidráulico", "quantity": 1},
        {"type": "barra antipánico", "quantity": 1},
        {"type": "bisagras", "quantity": 6}
      ]
    }
  ]
}
```

## Ejemplo de Presupuesto Generado

```json
{
  "project_info": {...},
  "estimates": [
    {
      "opening_code": "AL05",
      "material_cost": 215.0,
      "glass_cost": 32.25,
      "hardware_cost": 375.0,
      "total_cost": 622.25,
      "total_cost_all_units": 1244.50
    }
  ],
  "total_project_cost": 1244.50,
  "confidence_score": 0.95
}
```

## Testing

Ejecutar el script de prueba:

```bash
python test_system.py
```

Este script utiliza los datos de ejemplo del PDF del Polo Tecnológico Pando para demostrar el funcionamiento completo del sistema.

## Implementación por Semanas (según propuesta)

### ✅ Semana 1: Descubrimiento y Análisis
- [x] Análisis de documentos de muestra
- [x] Definición de estructura de datos
- [x] Configuración inicial del proyecto

### 🔄 Semana 2-3: Módulo de Análisis de Correos  
- [x] Procesamiento de correos (Gmail/Outlook APIs)
- [x] Extracción de texto de PDFs
- [x] Análisis NLP con spaCy y OpenAI
- [ ] Integración completa con APIs

### 📋 Semana 4: Lógica de Cálculo de Costos
- [x] Motor de cálculo de costos
- [x] Reglas configurables por cliente
- [x] Validación de datos extraídos
- [ ] Calibración con datos reales del cliente

### 🔄 Semana 5: Configuración de Respuesta Automática
- [x] Generación de respuestas HTML/texto
- [x] Plantillas de correo personalizables
- [ ] Integración completa con Zapier
- [ ] Pruebas de flujo completo

### 📋 Semana 6: Pruebas y Despliegue
- [ ] Pruebas con 50 correos reales
- [ ] Despliegue en servidor Hetzner
- [ ] Capacitación del equipo (30 min)
- [ ] Documentación final

## Próximos Pasos

1. **Configurar credenciales API** en archivo `.env`
2. **Instalar dependencias** con `pip install -r requirements.txt`
3. **Probar con datos de muestra** usando `test_system.py`
4. **Configurar Zapier workflows** siguiendo las instrucciones en `/zapier_integration.py`
5. **Desplegar en servidor** Hetzner con configuración de producción

## Soporte y Mantenimiento

- **Garantía**: 30 días para correcciones de errores
- **Actualizaciones**: Reglas de costos configurables por cliente
- **Monitoreo**: Logs detallados y métricas de confianza
- **Escalabilidad**: Diseñado para manejar alto volumen de correos

## Contacto

Para soporte técnico o consultas sobre la implementación, contactar al equipo de desarrollo.