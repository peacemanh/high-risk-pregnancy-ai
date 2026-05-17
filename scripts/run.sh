#!/bin/bash

# Activate virtual environment
source venv/bin/activate

# Set environment variables
export PYTHONPATH="${PYTHONPATH}:${PWD}"

# Run the FastAPI server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload