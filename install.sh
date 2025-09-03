#!/bin/bash

# Budget Automation System - Installation Script
# Sets up the Python environment and dependencies

echo "🏗️  Setting up Budget Automation System..."

# Check Python version
python_version=$(python3 --version 2>&1)
echo "Python version: $python_version"

# Create virtual environment
echo "📦 Creating virtual environment..."
python3 -m venv venv

# Activate virtual environment
echo "🔄 Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "📈 Upgrading pip..."
pip install --upgrade pip

# Install requirements
echo "📋 Installing Python dependencies..."
pip install -r requirements.txt

# Install spaCy Spanish model
echo "🔤 Installing spaCy Spanish language model..."
python -m spacy download es_core_news_sm

# Create necessary directories
echo "📁 Creating directories..."
mkdir -p logs temp config uploads

# Copy environment template
echo "⚙️  Setting up environment configuration..."
if [ ! -f .env ]; then
    cp .env.example .env
    echo "✏️  Please edit .env file with your configuration"
fi

# Create Gmail credentials template if not exists
if [ ! -f config/gmail_credentials.json ]; then
    cat > config/gmail_credentials.json << 'EOF'
{
    "installed": {
        "client_id": "your-client-id.googleusercontent.com",
        "project_id": "your-project-id",
        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
        "token_uri": "https://oauth2.googleapis.com/token",
        "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
        "client_secret": "your-client-secret",
        "redirect_uris": ["http://localhost"]
    }
}
EOF
    echo "📧 Please update config/gmail_credentials.json with your Gmail API credentials"
fi

echo "✅ Installation completed!"
echo ""
echo "📝 Next steps:"
echo "1. Edit .env file with your configuration"
echo "2. Update config/gmail_credentials.json with your Gmail API credentials"  
echo "3. Update config/cost_rules.yaml with your pricing rules"
echo "4. Run: source venv/bin/activate"
echo "5. Run: python src/main.py"
echo ""
echo "🚀 Your budget automation system will be available at http://localhost:8000"