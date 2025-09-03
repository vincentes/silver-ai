#!/bin/bash

# Budget Automation System - Run Script
# Starts the system with proper environment activation

echo "🏗️  Starting Budget Automation System..."

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "❌ Virtual environment not found. Please run ./install.sh first"
    exit 1
fi

# Activate virtual environment
echo "🔄 Activating virtual environment..."
source venv/bin/activate

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo "⚠️  .env file not found. Copying from template..."
    cp .env.example .env
    echo "✏️  Please edit .env file with your configuration before running again"
    exit 1
fi

# Check if Gmail credentials exist
if [ ! -f "config/gmail_credentials.json" ]; then
    echo "❌ Gmail credentials not found. Please set up config/gmail_credentials.json"
    echo "   See README.md for instructions"
    exit 1
fi

# Create necessary directories
mkdir -p logs temp

# Check dependencies
echo "🔍 Checking dependencies..."
python -c "import spacy; print('✅ spaCy available')" 2>/dev/null || {
    echo "❌ spaCy not installed. Running pip install..."
    pip install -r requirements.txt
}

# Check for Spanish language model
python -c "import spacy; spacy.load('es_core_news_sm'); print('✅ Spanish model available')" 2>/dev/null || {
    echo "📥 Installing Spanish language model..."
    python -m spacy download es_core_news_sm
}

# Run the application
echo "🚀 Starting application..."
echo "📧 Email monitoring will begin automatically"
echo "🌐 Web interface available at http://localhost:8000"
echo "📊 Statistics available at http://localhost:8000/stats"
echo ""
echo "Press Ctrl+C to stop"
echo ""

python src/main.py