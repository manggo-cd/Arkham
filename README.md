# Arkham

Twitter/X Threat Assessment Platform - Scan communities, identify risky content using AI, and build profiles on flagged individuals.

![Arkham](https://img.shields.io/badge/status-in%20development-yellow)

---

## Setup

### Prerequisites

- Python 3.10+
- Node.js 16+
- npm

### 1. Clone & Install Backend

```bash
cd backend

# Install Python dependencies
python3 -m pip install -r requirements.txt

# Install Playwright browser
python3 -m playwright install chromium
```

### 2. Install Frontend

```bash
cd frontend

npm install
```

### 3. Configure Environment

```bash
cd backend

# Copy example env file
cp .env.example .env
```

Edit `.env` with your settings:

```env
# Required for AI classification
AI_API_URL=https://api.openai.com/v1/chat/completions
AI_API_KEY=sk-your-openai-key-here
AI_MODEL=gpt-4o-mini

# Optional: Twitter login for better scraping
TWITTER_USERNAME=
TWITTER_PASSWORD=
```

---

## Running the App

### Start Backend

```bash
cd backend
python3 app.py
```

Backend runs at `http://localhost:5000`

### Start Frontend

```bash
cd frontend
npm start
```

Frontend runs at `http://localhost:3000`

---

## Usage

1. Open `http://localhost:3000`
2. Paste a Twitter community URL (e.g., `https://x.com/i/communities/123456`)
3. Set scan depth (more scrolls = more tweets)
4. Click **Run Analysis**

The pipeline will:
1. **Scan** - Scrape tweets from the community
2. **Classify** - AI analyzes each tweet for dangerous content
3. **Profile** - Deep scrape flagged users' complete history

Results show:
- Overview with metrics and flagged content
- Individual tabs for each flagged user's profile and posts

---

## Project Structure

```
Arkham/
├── backend/
│   ├── app.py                 # Flask API server
│   ├── requirements.txt       # Python dependencies
│   ├── .env.example           # Environment template
│   │
│   ├── scrapers/              # Data collection
│   │   ├── browser.py         # Playwright setup
│   │   ├── community_scraper.py
│   │   ├── profile_scraper.py
│   │   └── extractors.py
│   │
│   ├── analysis/              # AI classification
│   │   ├── tweet_classifier.py
│   │   └── risk_assessment.py
│   │
│   └── utils/
│       └── config.py
│
└── frontend/
    ├── public/
    │   └── index.html
    └── src/
        ├── App.js             # Main React app
        └── index.css          # Styles
```

---

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/health` | GET | Health check |
| `/api/community` | POST | Scrape community tweets |
| `/api/classify` | POST | Run AI classification on tweets |
| `/api/profile` | POST | Scrape single user profile |
| `/api/profiles/batch` | POST | Scrape multiple user profiles |
| `/api/analyze` | POST | Full pipeline (scrape → classify → profile) |

---

## TODO

### Phase 1: Core Pipeline ✅
- [x] Community scraper
- [x] AI tweet classification
- [x] Flagged user identification
- [x] Profile deep scraper
- [x] Frontend with results display

### Phase 2: Enhanced Analysis
- [ ] **Add AI API keys** - Configure OpenAI/other provider
- [ ] **Tune classification prompt** - Improve accuracy for specific threat types
- [ ] **Individual profile analyzer** - Dedicated AI analysis per flagged user
- [ ] **Profile builder** - Aggregate data into structured threat profile
- [ ] **Risk scoring model** - Weighted scoring based on multiple factors

### Phase 3: Cross-Platform
- [ ] **LinkedIn scraper** - Cross-reference professional profiles
- [ ] **Instagram scraper** - Social media presence analysis
- [ ] **Web search integration** - Google/Bing for public records
- [ ] **Identity linker** - Match accounts across platforms

### Phase 4: Reporting
- [ ] **PDF report generation** - Export threat assessments
- [ ] **Timeline visualization** - Activity over time
- [ ] **Network graph** - Connections between flagged users
- [ ] **Export to JSON/CSV** - Data export for external tools

### Phase 5: Production
- [ ] **Database storage** - Persist results (PostgreSQL/MongoDB)
- [ ] **User authentication** - Secure access
- [ ] **Rate limiting** - Prevent abuse
- [ ] **Job queue** - Background processing for large scans
- [ ] **Docker deployment** - Containerized setup

---

## Troubleshooting

### "No module named 'dotenv'"
```bash
python3 -m pip install python-dotenv
```

### "Playwright browser not found"
```bash
python3 -m playwright install chromium
```

### "AI API not configured"
Make sure `.env` has a valid `AI_API_KEY`

### Twitter login issues
Set `TWITTER_USERNAME` and `TWITTER_PASSWORD` in `.env` for better access to protected content

---

## License

MIT
