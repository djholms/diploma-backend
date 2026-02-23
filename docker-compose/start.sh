#!/bin/bash

# Spasinnya Food System - Quick Start Script
# This script helps you quickly set up and run the application using Docker

set -e

echo "=================================="
echo "Spasinnya Food System - Quick Start"
echo "=================================="
echo ""

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Error: Docker is not installed."
    echo "Please install Docker from https://docs.docker.com/get-docker/"
    exit 1
fi

# Check if Docker Compose is available
if ! docker compose version &> /dev/null; then
    echo "❌ Error: Docker Compose is not available."
    echo "Please install Docker Compose from https://docs.docker.com/compose/install/"
    exit 1
fi

echo "✅ Docker is installed"
echo "✅ Docker Compose is available"
echo ""

# Check if .env file exists, if not create from example
if [ ! -f .env ]; then
    echo "📝 Creating .env file from .env.example..."
    cp .env.example .env
    echo "✅ .env file created. You can edit it to customize settings."
    echo ""
fi

# Ask user what they want to do
echo "What would you like to do?"
echo "1) Build and start the application"
echo "2) Build and start with test data (database seeding)"
echo "3) Start the application (already built)"
echo "4) Stop the application"
echo "5) Stop and remove all data (including database)"
echo "6) View logs"
echo "7) Exit"
echo ""
read -p "Enter your choice (1-7): " choice

case $choice in
    1)
        echo ""
        echo "🔨 Building and starting the application..."
        echo "This may take a few minutes on first run..."
        docker compose up --build -d
        echo ""
        echo "✅ Application is starting!"
        echo ""
        echo "Waiting for services to be healthy..."
        sleep 5
        echo ""
        echo "🎉 Application is ready!"
        echo ""
        echo "📱 Access the application:"
        echo "   Frontend:  http://localhost:8080"
        echo "   Backend:   http://localhost:8000"
        echo "   API Docs:  http://localhost:8000/docs"
        echo ""
        echo "🔐 Default credentials:"
        echo "   Username: admin"
        echo "   Password: admin123"
        echo ""
        echo "📊 View logs: docker compose logs -f"
        echo "🛑 Stop: docker compose down"
        ;;
    2)
        echo ""
        echo "🔨 Building and starting with test data..."
        echo "This will populate the database with sample menu items, users, and orders."
        echo "This may take a few minutes on first run..."
        echo ""
        # Enable seeding in .env temporarily
        if grep -q "^SEED_DATABASE=" .env; then
            sed -i 's/^SEED_DATABASE=.*/SEED_DATABASE=true/' .env
        else
            echo "SEED_DATABASE=true" >> .env
        fi
        docker compose up --build -d
        echo ""
        echo "✅ Application is starting with test data!"
        echo ""
        echo "Waiting for services to be healthy and data seeding..."
        sleep 10
        echo ""
        echo "🎉 Application is ready with test data!"
        echo ""
        echo "📱 Access the application:"
        echo "   Frontend:  http://localhost:8080"
        echo "   Backend:   http://localhost:8000"
        echo "   API Docs:  http://localhost:8000/docs"
        echo ""
        echo "🔐 Test credentials (see backend/DATABASE_SEEDING.md for full list):"
        echo "   Admin:    admin / admin123"
        echo "   Manager:  manager1 / manager123"
        echo "   Cashier:  cashier1 / cashier123"
        echo "   Cook:     cook1 / cook123"
        echo ""
        echo "📊 View logs: docker compose logs -f"
        echo "🛑 Stop: docker compose down"
        ;;
    3)
        echo ""
        echo "▶️  Starting the application..."
        docker compose up -d
        echo ""
        echo "✅ Application started!"
        echo ""
        echo "📱 Access: http://localhost:8080"
        ;;
    4)
        echo ""
        echo "⏹️  Stopping the application..."
        docker compose down
        echo ""
        echo "✅ Application stopped!"
        ;;
    5)
        echo ""
        read -p "⚠️  This will delete all data including the database. Continue? (yes/no): " confirm
        if [ "$confirm" = "yes" ]; then
            echo ""
            echo "🗑️  Stopping and removing all data..."
            docker compose down -v
            echo ""
            echo "✅ Application stopped and all data removed!"
        else
            echo "❌ Cancelled"
        fi
        ;;
    6)
        echo ""
        echo "📋 Showing logs (press Ctrl+C to exit)..."
        echo ""
        docker compose logs -f
        ;;
    7)
        echo ""
        echo "👋 Goodbye!"
        exit 0
        ;;
    *)
        echo ""
        echo "❌ Invalid choice"
        exit 1
        ;;
esac

echo ""
