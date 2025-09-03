#!/bin/bash
# Quick setup script for Budget Automation System

echo "🚀 BUDGET AUTOMATION SYSTEM - QUICK SETUP"
echo "========================================="

# Check if Python 3 is available
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 not found. Please install Python 3.9 or higher."
    exit 1
fi

echo "✅ Python 3 found: $(python3 --version)"

# Create virtual environment
echo "📦 Setting up virtual environment..."
python3 -m venv venv
source venv/bin/activate

# Install dependencies
echo "📥 Installing Python dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Download spaCy model
echo "🧠 Downloading spaCy language model..."
python -m spacy download es_core_news_sm || echo "⚠️ Spanish model not available, will use English fallback"

# Copy environment template
if [ ! -f .env ]; then
    cp .env.example .env
    echo "📝 Created .env file - PLEASE EDIT WITH YOUR API CREDENTIALS"
else
    echo "✅ .env file already exists"
fi

# Run test
echo "🧪 Running system test..."
python simple_test.py

echo ""
echo "✅ SETUP COMPLETE!"
echo ""
echo "📋 NEXT STEPS:"
echo "1. Edit .env file with your API credentials"
echo "2. Run: source venv/bin/activate && python -m app.main"
echo "3. Access system at: http://localhost:8000"
echo "4. Configure Zapier using: zapier_setup_guide.md"
echo "5. Deploy to production: ./deploy.sh your-server-ip"
echo ""
echo "📚 Documentation:"
echo "- README.md - Complete system documentation"
echo "- IMPLEMENTATION_SUMMARY.md - Implementation details"
echo "- zapier_setup_guide.md - Automation setup"
echo ""
echo "🎉 Ready to automate your budget generation!"