# Zapier Setup Guide - Budget Automation System

## Configuración de Automatización con Zapier

Esta guía explica cómo configurar Zapier para automatizar completamente el flujo de correos a presupuestos.

## Zap 1: Email Trigger → Budget Processing

### Trigger: Gmail/Outlook - New Email
1. **Seleccionar Trigger**: "Gmail" o "Outlook" 
2. **Evento**: "New Email"
3. **Filtros**:
   - Has attachments: `Yes`
   - Subject contains: `presupuesto OR CAD OR abertura OR ventana OR puerta`
   - Attachment format: `PDF`

### Action: Webhooks - POST Request
1. **URL**: `https://your-domain.com/webhook/email`
2. **Method**: `POST`
3. **Headers**: 
   ```json
   {
     "Content-Type": "application/json"
   }
   ```
4. **Payload**:
   ```json
   {
     "sender": "{{1__from__email}}",
     "subject": "{{1__subject}}",
     "body": "{{1__body__plain}}",
     "attachments": ["{{1__attachment_url_1}}", "{{1__attachment_url_2}}"],
     "received_date": "{{1__date}}"
   }
   ```

## Zap 2: Budget Generated → Send Response

### Trigger: Webhooks - Catch Hook
1. **URL**: Se genera automáticamente por Zapier
2. **Configurar en sistema**: Agregar URL en `ZAPIER_WEBHOOK_URL`
3. **Estructura esperada**:
   ```json
   {
     "event_type": "budget_generated",
     "data": {
       "email": {
         "sender": "cliente@ejemplo.com",
         "subject": "Solicitud presupuesto"
       },
       "budget": {
         "project_name": "Proyecto",
         "total_cost": 1500.00,
         "confidence_score": 0.95
       }
     }
   }
   ```

### Action: Gmail/Outlook - Send Email
1. **To**: `{{trigger__data__email__sender}}`
2. **Subject**: `Re: {{trigger__data__email__subject}} - Presupuesto Automático`
3. **Body Type**: `HTML`
4. **Body**: 
   ```html
   <h2>Presupuesto Automático</h2>
   <p>Estimado cliente,</p>
   
   <p>Hemos procesado automáticamente su solicitud de presupuesto para el proyecto: 
   <strong>{{trigger__data__budget__project_name}}</strong></p>
   
   <h3>Resumen:</h3>
   <ul>
     <li><strong>Costo Total:</strong> ${{trigger__data__budget__total_cost}} USD</li>
     <li><strong>Confianza:</strong> {{trigger__data__budget__confidence_score}}%</li>
     <li><strong>Procesado:</strong> {{zap_meta_human_now}}</li>
   </ul>
   
   <p>Esta es una estimación preliminar automática. Para un presupuesto final, 
   nuestro equipo técnico realizará una revisión detallada.</p>
   
   <p>Saludos cordiales,<br>
   Sistema de Presupuestos Automático</p>
   ```

## Zap 3: Processing Error → Notification

### Trigger: Webhooks - Catch Hook (Error)
1. **URL**: URL separada para errores
2. **Estructura**:
   ```json
   {
     "event_type": "processing_error",
     "data": {
       "email": {...},
       "error": "Error description"
     }
   }
   ```

### Action: Email - Send Notification
1. **To**: Equipo técnico interno
2. **Subject**: `Error en procesamiento automático`
3. **Body**: Detalles del error para revisión manual

## Configuración Avanzada

### Filtros Adicionales
Para mejorar la precisión del trigger, agregar filtros:

```javascript
// JavaScript en Zapier para filtro personalizado
const subject = inputData.subject.toLowerCase();
const hasCADKeywords = /presupuesto|cad|abertura|ventana|puerta|cotiza/i.test(subject);
const hasAttachments = inputData.attachments && inputData.attachments.length > 0;
const isPDF = inputData.attachments.some(att => att.includes('.pdf'));

return hasCADKeywords && hasAttachments && isPDF;
```

### Paths (Rutas) Condicionales
Configurar diferentes acciones según el tipo de email:

1. **Emails con PDFs CAD** → Procesamiento automático completo
2. **Emails sin attachments** → Solicitud de documentos
3. **Emails con errores** → Notificación a equipo técnico

## Testing

### 1. Test Webhook Manually
```bash
curl -X POST "https://hooks.zapier.com/hooks/catch/YOUR_HOOK_ID/" \
  -H "Content-Type: application/json" \
  -d '{
    "event_type": "budget_generated",
    "data": {
      "email": {"sender": "test@test.com", "subject": "Test"},
      "budget": {"project_name": "Test Project", "total_cost": 1000}
    }
  }'
```

### 2. Send Test Email
Enviar un email de prueba con:
- Subject: "Solicitud presupuesto test"
- Attachment: PDF con especificaciones CAD
- Verificar que se procesa automáticamente

## Monitoreo

### Métricas Importantes
- **Emails procesados/día**
- **Tiempo promedio de procesamiento**
- **Tasa de éxito de extracción**
- **Satisfacción del cliente con estimaciones**

### Logs y Debugging
- **Zapier History**: Ver historial de Zaps ejecutados
- **Server Logs**: `docker-compose logs -f`
- **Error Tracking**: Webhook de errores configurado

## Costos

### Zapier Pricing
- **Plan Starter** ($19.99/mes): Hasta 750 tareas/mes
- **Plan Professional** ($49/mes): Hasta 2,000 tareas/mes
- **Cada email procesado** = ~3 tareas Zapier

### Estimación Mensual
- 100 emails/mes × 3 tareas = 300 tareas
- **Plan Starter suficiente** para volumen inicial
- **ROI positivo** desde el primer mes según propuesta

## Soporte

Para problemas técnicos:
1. Revisar Zapier History para errores
2. Verificar logs del servidor
3. Contactar equipo de desarrollo

---

**Nota**: Esta configuración implementa el alcance v1.0 según la propuesta. Futuras iteraciones pueden incluir dashboard administrativo y funcionalidades avanzadas.