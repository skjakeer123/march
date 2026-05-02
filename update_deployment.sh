#!/bin/bash
# Update deployment script for Insurance App on Cloud VM

set -e  # Exit on any error

echo "🚀 Starting deployment update..."

# Navigate to app directory
cd ~/insurance-app

# Pull latest changes
echo "📥 Pulling latest changes from git..."
git pull origin feat/intent-based-chat

# Update backend dependencies (in case requirements.txt changed)
echo "📦 Updating Python dependencies..."
source venv/bin/activate
pip install -r requirements.txt --quiet

# Build frontend
echo "🏗️  Building frontend..."
cd ui
npm run build

# Return to root directory
cd ~/insurance-app

# Restart services
echo "🔄 Restarting services..."
sudo systemctl restart insurance-backend
sudo systemctl restart nginx

# Wait a moment for services to start
sleep 3

# Check service status
echo "✅ Checking service status..."
echo ""
echo "Backend status:"
sudo systemctl status insurance-backend --no-pager | head -10
echo ""
echo "Nginx status:"
sudo systemctl status nginx --no-pager | head -10
echo ""

# Test health endpoint
echo "🏥 Testing health endpoint..."
curl -s http://localhost/health || echo "⚠️  Health check failed"
echo ""

echo "✨ Deployment update complete!"
echo ""
echo "🌐 Your app should now be running with the latest changes"
echo "   including:"
echo "   - Chat history context (4 Q&A pairs)"
echo "   - No re-explanation of terms in follow-ups"
echo "   - No pleasantries in follow-up responses"
echo "   - Auto-open Policy Features on key feature questions"

















