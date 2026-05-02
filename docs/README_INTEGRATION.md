# PolicyAdvise - Integrated Insurance Policy Analysis Platform

This application integrates real extracted insurance policy data with a modern React frontend, powered by a FastAPI backend.

## 🏗️ Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   React Frontend│    │   FastAPI Backend│    │  SQLite Database│
│   (Port 3000)   │◄──►│   (Port 8000)    │◄──►│  (policies.db)  │
│                 │    │                  │    │                 │
│ - Policy Cards  │    │ - REST API       │    │ - Extracted     │
│ - Comparison UI │    │ - Data Transform │    │   Policy Data   │
│ - Search/Filter │    │ - Business Logic │    │ - Metadata      │
└─────────────────┘    └──────────────────┘    └─────────────────┘
```

## 🚀 Quick Start

### Prerequisites
- Python 3.8+ with virtual environment activated
- Node.js 14+ and npm
- All extracted policy data in `results/health_file_api/`

### 1. Load Data into Database
```bash
# Load extracted policies into SQLite database
python load_data.py
```

### 2. Start the Application
```bash
# Start both backend and frontend servers
python start_app.py
```

This will:
- Start FastAPI backend on http://localhost:8000
- Start React frontend on http://localhost:3000
- Open your browser automatically

### 3. Manual Start (Alternative)

**Backend:**
```bash
# Terminal 1
source .venv/bin/activate
uvicorn backend.api:app --reload --port 8000
```

**Frontend:**
```bash
# Terminal 2
cd ui
npm install  # First time only
npm start
```

## 📊 Features

### Real Data Integration
- ✅ **5 Real Policies**: Loaded from Gemini 2.5 Pro extractions
- ✅ **Structured Data**: All policies conform to health insurance schema
- ✅ **Live API**: RESTful endpoints serving real policy data
- ✅ **Dynamic UI**: React components populated with actual policy information

### Backend API Endpoints
- `GET /api/policies` - List all policies with filtering
- `GET /api/policies/{id}` - Get specific policy details
- `GET /api/statistics` - Database statistics
- `GET /api/providers` - List insurance providers
- `GET /api/categories` - List policy categories

### Frontend Features
- 📋 **Policy Listing**: Cards showing real extracted data
- 🔍 **Search & Filter**: By provider, category, features
- ⚖️ **Policy Comparison**: Side-by-side comparison (up to 5 policies)
- 📊 **Statistics Dashboard**: Real-time database insights
- 📱 **Responsive Design**: Works on mobile and desktop

## 🗄️ Database Schema

The SQLite database stores extracted policy data with these key fields:

```sql
policies (
  id TEXT PRIMARY KEY,
  provider_name TEXT,
  plan_name TEXT,
  policy_category TEXT,
  claim_settlement_ratio REAL,
  sum_insured_options TEXT (JSON),
  payment_modes TEXT (JSON),
  room_rent_limit_type TEXT,
  pre_hospitalization_days INTEGER,
  maternity_covered BOOLEAN,
  raw_json TEXT (Complete extracted data),
  -- ... and 20+ more fields
)
```

## 📈 Current Data

**Loaded Policies:**
1. **Yuva Bharat Health Policy** - The New India Assurance Co. Ltd.
2. **My Health Care Plan** - Bajaj Allianz General Insurance Co. Ltd.
3. **Reliance Health Gain** - Reliance General Insurance Company Limited
4. **HEALTH PROTECTOR** - IFFCO-TOKIO GENERAL INSURANCE CO. LTD
5. **TATA AIG MediCare Select** - TATA AIG General Insurance Company Limited

**Statistics:**
- 5 Policies across 5 providers
- 4 Family Floater, 1 Individual policy
- Real extracted features: room rent limits, waiting periods, coverage details

## 🔧 Development

### Adding New Policies
1. Run extraction on new PDF files:
   ```bash
   python -m ingestion_agent.run_health_file_api
   ```
2. Load new data:
   ```bash
   python load_data.py
   ```
3. Restart backend to refresh data

### API Development
- FastAPI auto-documentation: http://localhost:8000/docs
- Interactive API testing: http://localhost:8000/redoc

### Frontend Development
- Hot reload enabled for React development
- Tailwind CSS for styling
- API service layer in `ui/src/services/api.js`

## 🎯 Next Steps

1. **Enhanced Filtering**: Add more sophisticated search capabilities
2. **Policy Recommendations**: AI-powered policy matching
3. **Chat Integration**: Connect with the existing chat interface
4. **Data Visualization**: Charts and graphs for policy comparison
5. **User Authentication**: Save comparisons and preferences
6. **More Extractions**: Process remaining policy documents

## 🐛 Troubleshooting

**Backend not starting:**
- Check if port 8000 is available
- Ensure virtual environment is activated
- Verify all dependencies installed: `pip install -r requirements.txt`

**Frontend not loading:**
- Check if Node.js is installed: `node --version`
- Install dependencies: `cd ui && npm install`
- Check if port 3000 is available

**No policies showing:**
- Verify database has data: `python -c "from backend.database import PolicyDatabase; print(PolicyDatabase().get_policy_statistics())"`
- Check backend API: `curl http://localhost:8000/api/policies`
- Ensure CORS is properly configured

**Data not updating:**
- Restart backend server after loading new data
- Clear browser cache for frontend changes

## 📞 Support

For issues with:
- **Extraction**: Check `ingestion_agent/` modules
- **Backend**: Check `backend/` API and database
- **Frontend**: Check `ui/src/` React components
- **Integration**: Check network connectivity between frontend/backend

