#!/bin/bash
# Quick initialization script for Spasinnya Food System

echo "============================================================"
echo "SPASINNYA FOOD SYSTEM - QUICK INITIALIZATION"
echo "============================================================"
echo ""

# Check if .env exists
if [ ! -f ".env" ]; then
    echo "⚠️  .env file not found!"
    echo "Creating .env from .env.example..."
    
    if [ -f ".env.example" ]; then
        cp .env.example .env
        echo "✓ .env created"
        echo ""
        echo "⚠️  IMPORTANT: Edit .env and change default passwords before production!"
        echo ""
    else
        echo "✗ .env.example not found!"
        echo "Please create .env file manually"
        exit 1
    fi
fi

# Run initialization
echo "Running system initialization..."
echo ""

cd src
python init_system.py

EXIT_CODE=$?

cd ..

echo ""
if [ $EXIT_CODE -eq 0 ]; then
    echo "============================================================"
    echo "✓ INITIALIZATION COMPLETE"
    echo "============================================================"
    echo ""
    echo "You can now start the server:"
    echo "  cd src"
    echo "  python main.py"
    echo ""
    echo "Or with uvicorn:"
    echo "  uvicorn main:app --reload --host 0.0.0.0 --port 8000"
    echo ""
    echo "API will be available at: http://localhost:8000"
    echo "API Documentation: http://localhost:8000/docs"
    echo ""
else
    echo "============================================================"
    echo "✗ INITIALIZATION FAILED"
    echo "============================================================"
    echo ""
    echo "Check the error messages above."
    echo "For help, see: docs/initialization.md"
    echo ""
    exit 1
fi
