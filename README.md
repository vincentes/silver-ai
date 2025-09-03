# Budget Automation System

**Automated budget generation for CAD window/door specifications**

This system automates the process of generating budget estimates from email requests containing CAD specifications, reducing manual work from 4-7 hours daily to minutes, and increasing compliance rates from 40% to 60-70%.

## 🎯 Key Features

- **Email Analysis**: Automatically processes incoming emails and extracts project requirements
- **PDF Processing**: Parses CAD specification documents and extracts dimensions, materials, and hardware details  
- **Cost Calculation**: Applies predefined rules to generate accurate cost estimates
- **Automated Responses**: Sends professional estimates with detailed breakdowns
- **Multiple Formats**: Generates HTML, PDF, Excel, and JSON reports
- **Web Interface**: Provides both automated processing and manual upload capabilities

## 🚀 Quick Start

### 1. Demo (Test with Sample Data)

```bash
# Install dependencies
pip install -r requirements.txt
python -m spacy download es_core_news_sm

# Run demo with sample data from proposal
python main.py demo
```

### 2. Development Setup

```bash
# Copy environment configuration
cp .env.example .env
# Edit .env with your email credentials

# Start development server
python main.py server
```

Visit http://localhost:8000 for the web interface

### 3. Production Deployment (Hetzner)

```bash
# Run automated deployment script
sudo ./deploy.sh
```

## 📊 Business Impact

| Benefit | Impact | Metric |
|---------|--------|---------|
| **Time Savings** | Reduces 60-70% manual work | 25-35 hours/week saved |
| **Efficiency** | Processes 2-3x more requests | Increases compliance to 60-70% |
| **ROI** | Quick investment recovery | 1-2 months payback period |

## 🏗️ System Components

- `main.py` - FastAPI web application and CLI interface
- `email_analyzer.py` - Email processing with NLP analysis
- `pdf_extractor.py` - CAD specification extraction from PDFs
- `cost_calculator.py` - Rule-based cost calculation engine
- `response_generator.py` - Automated response generation
- `models.py` - Data models and validation
- `test_system.py` - Comprehensive testing suite

## 📋 Configuration

### Email Setup (Required)

Edit `.env` file with your email credentials:

```env
EMAIL_USERNAME=your-email@gmail.com
EMAIL_PASSWORD=your-app-password
SMTP_USERNAME=your-email@gmail.com  
SMTP_PASSWORD=your-app-password
```

### Cost Rules (Client-Specific)

```env
ALUMINUM_COST_PER_M2=50.0
GLASS_COST_PER_M2=30.0
HARDWARE_BASE_COST=400.0
LABOR_COST_MULTIPLIER=1.2
```

## 🧪 Testing

```bash
# Run comprehensive tests
python test_system.py

# Test with proposal sample data
python main.py sample
```

## 🔧 Deployment

### Hetzner Server (CPX11 - $7/month)

```bash
# Automated deployment
sudo ./deploy.sh

# Manual start
systemctl start budget-automation

# Check status
curl http://your-ip:8000/health
```

## 📈 Sample Results

Processing the proposal's sample data:

**Project**: Polo Tecnológico Pando  
**Total Openings**: 5  
**Example Calculation** (AL05):
- Dimensions: 100×215cm × 2 units = 4.3 m²
- Estimated cost: ~$1,400 total (~$700/unit)

## 🛠️ Management

```bash
# System control
systemctl start/stop/restart budget-automation

# View logs
docker-compose logs -f

# Update cost rules
nano /opt/budget-automation/.env
systemctl restart budget-automation
```

## 📞 Support

- **Training**: 30-minute session included (Week 6)
- **Warranty**: 30 days for bug fixes
- **Documentation**: Comprehensive guides and API docs

---

**System Version**: 1.0.0 | **Technology**: Python + FastAPI + Docker | **Deployment**: ~$7/month on Hetzner