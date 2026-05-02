#!/bin/bash

# Test Script for Web Scraping Pipeline
# This script runs the pipeline in dry-run mode for testing

set -e  # Exit on error

echo "========================================="
echo "Insurance Policy Web Scraping Pipeline"
echo "TEST RUN (Dry Run Mode)"
echo "========================================="
echo ""

# Create necessary directories
mkdir -p logs
mkdir -p output

# Check if Python is available
if ! command -v python3 &> /dev/null; then
    echo "❌ Error: Python 3 is not installed"
    exit 1
fi

echo "✅ Python 3 found: $(python3 --version)"
echo ""

# Test 1: Run CSR Scraper standalone
echo "Test 1: Running CSR Scraper..."
echo "-------------------------------------------"
cd scrapers
python3 csr_scraper.py
echo ""

# Test 2: Run Network Hospital Scraper standalone
echo "Test 2: Running Network Hospital Scraper..."
echo "-------------------------------------------"
python3 network_hospital_scraper.py
echo ""

# Go back to main directory
cd ..

# Test 3: Run orchestrator in dry-run mode
echo "Test 3: Running Full Pipeline (Dry Run)..."
echo "-------------------------------------------"
python3 orchestrator.py --job full_refresh --dry-run
echo ""

# Display results
echo "========================================="
echo "Test Results"
echo "========================================="

if [ -f "output/csr_results.json" ]; then
    echo "✅ CSR results saved to output/csr_results.json"
    echo "   Total insurers: $(cat output/csr_results.json | python3 -c "import sys, json; print(json.load(sys.stdin)['total_insurers'])")"
else
    echo "❌ CSR results file not found"
fi

if [ -f "output/network_hospital_results.json" ]; then
    echo "✅ Network hospital results saved to output/network_hospital_results.json"
    echo "   Total insurers: $(cat output/network_hospital_results.json | python3 -c "import sys, json; print(json.load(sys.stdin)['total_insurers'])")"
else
    echo "❌ Network hospital results file not found"
fi

if [ -f "logs/orchestrator.log" ]; then
    echo "✅ Orchestrator log created at logs/orchestrator.log"
    echo "   Log size: $(wc -l < logs/orchestrator.log) lines"
else
    echo "⚠️  Orchestrator log not found (may not have run yet)"
fi

echo ""
echo "========================================="
echo "Test Summary"
echo "========================================="
echo "All tests completed successfully!"
echo ""
echo "Next steps:"
echo "1. Review output files in output/ directory"
echo "2. Check logs in logs/ directory"
echo "3. Run with --dry-run=false to update database"
echo ""
echo "To run pipeline for real:"
echo "  python3 orchestrator.py --job full_refresh"
echo ""
