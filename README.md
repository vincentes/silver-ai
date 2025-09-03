# 🏗️ Budget Automation System for CAD Window Designs

An intelligent system that automates the budget generation process for CAD window and door designs, reducing manual work from 4-7 hours daily to minutes while increasing compliance rates from 40% to 70%.

## 🎯 Project Overview

This system automatically:
- Monitors email inboxes for budget requests
- Extracts specifications from PDF attachments using NLP
- Calculates costs based on configurable rules
- Generates professional budget estimates
- Sends automated responses to clients

**Value Proposition:**
- **Time Savings:** 60-70% reduction in manual work (25-35 hours/week saved)
- **Efficiency Gain:** Process 2-3x more requests
- **Error Reduction:** <5% error rate vs. human variability
- **Scalability:** Handle high volumes without extra staff
- **ROI:** Recover investment in 1-2 months

## 🚀 Quick Start

### Prerequisites
- Python 3.8 or higher
- Gmail or Outlook account with API access
- Basic familiarity with email API setup

### Installation

1. **Clone and setup:**
```bash
git clone <repository-url>
cd budget-automation
chmod +x install.sh
./install.sh
```

2. **Configure environment:**
```bash
# Edit configuration files
nano .env
nano config/gmail_credentials.json
nano config/cost_rules.yaml
```

3. **Run the system:**
```bash
source venv/bin/activate
python src/main.py
```

The system will be available at `http://localhost:8000`

## 📁 Project Structure

```
budget-automation/
├── src/
│   ├── main.py                 # Application entry point
│   ├── config/
│   │   └── settings.py         # Configuration management
│   ├── core/
│   │   ├── email_processor.py  # Email handling and monitoring
│   │   ├── pdf_analyzer.py     # PDF text/visual extraction
│   │   ├── nlp_extractor.py    # NLP data extraction
│   │   ├── cost_calculator.py  # Cost calculation engine
│   │   └── response_generator.py # Email response generation
│   ├── database/
│   │   ├── models.py           # Database models
│   │   └── database.py         # Database operations
│   └── utils/
│       └── helpers.py          # Utility functions
├── config/
│   ├── cost_rules.yaml         # Pricing rules configuration
│   └── gmail_credentials.json  # Gmail API credentials
├── requirements.txt            # Python dependencies
├── .env.example               # Environment template
└── install.sh                 # Installation script
```

## ⚙️ Configuration

### Email Setup

1. **Gmail API Setup:**
   - Go to [Google Cloud Console](https://console.cloud.google.com/)
   - Create a new project or select existing
   - Enable Gmail API
   - Create credentials (OAuth 2.0 Client ID)
   - Download credentials and save as `config/gmail_credentials.json`

2. **Update `.env` file:**
```bash
MONITORED_EMAIL=budgets@yourcompany.com
SMTP_USERNAME=your-email@yourcompany.com
SMTP_PASSWORD=your-app-password
```

### Cost Rules Configuration

Edit `config/cost_rules.yaml` to set your pricing:

```yaml
materials:
  "Serie Gala 66":
    price_per_m2: 50.0
    type: aluminum
  "MDF 18mm":
    price_per_m2: 25.0
    type: wood

hardware:
  brazo_hidraulico: 80.0
  barra_antipanico: 150.0
  bisagras: 15.0

labor_factors:
  puerta: 1.5
  ventana: 1.2
  cerramiento: 1.3
```

## 🧠 How It Works

### 1. Email Monitoring
- Continuously monitors configured email inbox
- Detects unread emails with PDF attachments
- Filters relevant budget request emails

### 2. PDF Analysis  
- Extracts text content using multiple PDF libraries
- Identifies tables and structured data
- Applies OCR for image-based content when needed

### 3. NLP Data Extraction
- Uses spaCy for Spanish language processing
- Extracts structured data:
  - Opening specifications (AL01, AL02, etc.)
  - Dimensions (width, height, area)
  - Materials (Serie Gala 66, MDF, etc.)
  - Hardware (brazo hidráulico, bisagras, etc.)
  - Quantities (IZ/DER patterns)

### 4. Cost Calculation
- Applies configurable pricing rules
- Calculates material costs based on area
- Adds hardware costs per specifications
- Includes labor costs with complexity factors
- Applies profit margins and taxes

### 5. Response Generation
- Creates professional HTML email responses
- Includes detailed cost breakdowns
- Provides project summaries
- Maintains professional formatting

## 📊 API Endpoints

- `GET /` - Health check
- `POST /process-email` - Manually process an email
- `GET /stats` - Get processing statistics
- `GET /recent-emails` - Get recent processing history

## 🔧 Advanced Configuration

### Custom Material Rules
Add new materials to `cost_rules.yaml`:

```yaml
materials:
  "Your Custom Material":
    price_per_m2: 60.0
    type: aluminum
    description: "Custom material description"
```

### Hardware Pricing
Configure hardware costs:

```yaml
hardware:
  custom_hardware: 45.0
  special_lock: 120.0
```

### Labor Complexity
Adjust labor factors by opening type:

```yaml
labor_factors:
  puerta_antipanico: 1.8  # More complex installation
  ventana_grande: 1.4     # Large windows
```

## 📈 Monitoring and Logging

- **Logs:** Check `logs/` directory for detailed processing logs
- **Database:** SQLite database stores all processing history
- **Stats API:** Real-time statistics via `/stats` endpoint
- **Error Handling:** Automatic fallbacks and error reporting

## 🔒 Security Considerations

- **API Keys:** Store securely in `.env` file
- **Email Access:** Use OAuth2 for Gmail, app passwords for SMTP
- **File Cleanup:** Temporary files are automatically cleaned
- **Data Privacy:** Processing history stored locally

## 🧪 Testing

Run with sample data:

```bash
# Test PDF processing
python -m pytest tests/test_pdf_analyzer.py

# Test cost calculations  
python -m pytest tests/test_cost_calculator.py

# Test end-to-end processing
python -m pytest tests/test_integration.py
```

## 🚀 Production Deployment

### Hetzner Server Setup (as per proposal)

1. **Server Specifications:**
   - Hetzner Cloud Server (~$7/month)
   - Ubuntu 20.04 LTS
   - 2 vCPU, 4GB RAM minimum

2. **Deployment:**
```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Python and dependencies
sudo apt install python3 python3-pip python3-venv -y

# Clone and setup project
git clone <repository-url>
cd budget-automation
./install.sh

# Configure as systemd service
sudo cp deployment/budget-automation.service /etc/systemd/system/
sudo systemctl enable budget-automation
sudo systemctl start budget-automation
```

3. **Nginx Configuration:**
```nginx
server {
    listen 80;
    server_name yourdomain.com;
    
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

## 📞 Support and Maintenance

### Contract Terms (as per proposal)
- **Timeline:** 6 weeks implementation
- **Rate:** $35 USD/hour
- **Payment:** Monthly billing
- **IP Rights:** Developer retains code rights, client gets usage license
- **Warranty:** 30 days for bug fixes
- **Support:** Email support included

### Maintenance Tasks
- Monitor processing accuracy
- Update cost rules as needed
- Review and optimize NLP extraction
- Backup database regularly
- Update dependencies

## 🎯 Expected Results

Based on the proposal analysis:

| Metric | Before | After | Improvement |
|--------|--------|-------|-------------|
| Processing Time | 4-7 hours/day | 30 minutes/day | 60-70% reduction |
| Compliance Rate | 30-40% | 60-70% | ~75% increase |
| Error Rate | Variable | <5% | Significant improvement |
| Monthly Revenue | Limited | +$43,200-$144,000 | From additional requests |

## 🛠️ Troubleshooting

### Common Issues

1. **Gmail Authentication Failed**
   - Check `gmail_credentials.json` format
   - Ensure Gmail API is enabled
   - Verify OAuth consent screen setup

2. **PDF Extraction Empty**
   - Check PDF file isn't password protected
   - Verify file isn't corrupted
   - Try different PDF processing method

3. **Cost Calculation Errors**
   - Verify `cost_rules.yaml` syntax
   - Check material/hardware name matching
   - Review dimension extraction accuracy

4. **Spanish NLP Model Missing**
```bash
python -m spacy download es_core_news_sm
```

## 📧 Contact

For technical support or customization requests, contact the development team.

## 📄 License

Proprietary software. Client receives non-exclusive license for internal use as per contract terms.