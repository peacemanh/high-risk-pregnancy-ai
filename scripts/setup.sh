#!/bin/bash
set -e

echo "Setting up High-Risk Pregnancy AI Agent..."

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Upgrade pip
pip install --upgrade pip

# Install requirements
pip install -r requirements.txt

# Install Ollama if not present
if ! command -v ollama &> /dev/null; then
    echo "Installing Ollama..."
    curl -fsSL https://ollama.com/install.sh | sh
fi

# Pull TinyLlama model
echo "Pulling TinyLlama model..."
ollama pull tinyllama:latest

# Create directories
mkdir -p data/guidelines logs

echo "Setup completed successfully!"
echo ""
echo "Next steps:"
echo "1. Add your guideline PDFs to: data/guidelines/"
echo "2. Run: python scripts/ingest_guidelines.py"
echo "3. Run: ./scripts/run.sh"