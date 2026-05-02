# Quick Start Guide - Intent-Based Chat System

## 🚀 Start the Application (2 Steps)

### Step 1: Start Backend

**Easiest way** (recommended):
```bash
cd "/Users/jayanthiboddu/Documents/Sartup Applications/Insurance Application"
./start_backend.sh
```

The script will automatically:
- ✅ Activate the virtual environment
- ✅ Check and install dependencies
- ✅ Warn if GOOGLE_API_KEY is missing
- ✅ Start the backend server

### Step 2: Start Frontend

```bash
cd "/Users/jayanthiboddu/Documents/Sartup Applications/Insurance Application/ui"
npm start
```

### Step 3: Open & Test

Open http://localhost:3000 in your browser and try:

1. **General Question** (no policy selected):
   ```
   "What is copayment?"
   ```
   
2. **Database Query**:
   ```
   "Which policies have claim settlement ratio above 95%?"
   ```
   
3. **Policy Question** (select a policy first):
   ```
   "What are the exclusions?"
   ```
   
4. **Comparison** (select 2 policies):
   ```
   "Compare maternity coverage"
   ```

---

## ⚙️ Prerequisites

### First Time Setup

1. **Set API Key**:
   ```bash
   export GOOGLE_API_KEY="your-gemini-api-key-here"
   ```
   
   Add to `~/.zshrc` or `~/.bash_profile` for persistence:
   ```bash
   echo 'export GOOGLE_API_KEY="your-key-here"' >> ~/.zshrc
   source ~/.zshrc
   ```

2. **Install Node Dependencies** (if not done):
   ```bash
   cd ui
   npm install
   ```

---

## 🔍 Verify Everything Works

### Check Backend Health

```bash
curl http://localhost:8000/health
```

Expected response:
```json
{
  "status": "healthy",
  "services": {
    "database": "healthy",
    "gemini": "healthy"
  }
}
```

### Check API Documentation

Open: http://localhost:8000/docs

You should see the Swagger UI with all endpoints including the new `/api/chat` endpoint.

---

## 🛑 Stop the Application

**Backend**: Press `Ctrl+C` in the terminal where backend is running

**Frontend**: Press `Ctrl+C` in the terminal where frontend is running

---

## 🐛 Troubleshooting

### Issue: "GOOGLE_API_KEY must be set"

**Solution**:
```bash
export GOOGLE_API_KEY="your-api-key-here"
# Then restart the backend
./start_backend.sh
```

### Issue: "Module not found: google.genai"

**Solution**:
```bash
source venv/bin/activate
pip install google-genai
```

### Issue: "Port 8000 already in use"

**Solution**:
```bash
# Find and kill the process
lsof -ti:8000 | xargs kill -9
# Then restart
./start_backend.sh
```

### Issue: "Port 3000 already in use"

**Solution**:
```bash
# Kill the process
lsof -ti:3000 | xargs kill -9
# Then restart
cd ui && npm start
```

### Issue: Frontend can't connect to backend

**Check**:
1. Backend is running on http://localhost:8000
2. Check browser console for CORS errors
3. Verify API_BASE_URL in `ui/src/App.js`

---

## 📚 Full Documentation

- **Implementation Details**: See `INTENT_SYSTEM_IMPLEMENTATION.md`
- **Testing Guide**: See `TESTING_GUIDE.md`
- **Configuration & Deployment**: See `NEXT_STEPS.md`

---

## 🎯 Quick Test Commands

### Test All Intents via cURL

**1. General Question**:
```bash
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What is copayment?",
    "policy_ids": [],
    "chat_history": []
  }'
```

**2. Database Query**:
```bash
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "question": "Which policies have CSR above 95?",
    "policy_ids": [],
    "chat_history": []
  }'
```

**3. Policy Question** (replace with actual policy ID):
```bash
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What are the exclusions?",
    "policy_ids": ["policy_HDFC_Optima_Secure_1"],
    "chat_history": []
  }'
```

---

## ✅ Success Indicators

You'll know everything is working when:

- ✅ Backend starts without errors
- ✅ Frontend loads at http://localhost:3000
- ✅ General questions work without selecting a policy
- ✅ Database queries return formatted lists
- ✅ Policy questions show detailed analysis
- ✅ Two-policy comparisons show individual + synthesis

**Console logs show**:
```
🎯 Intent classified as: GENERAL
📊 Classification confidence: 0.88
```

---

## 🎉 You're All Set!

The intent-based chat system is now running. Start testing with the examples above!

**Need help?** Check the full documentation in:
- `INTENT_SYSTEM_IMPLEMENTATION.md`
- `TESTING_GUIDE.md`
- `NEXT_STEPS.md`

