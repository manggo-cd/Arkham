# Arkham Backend

Twitter/X threat assessment tool - scans communities, classifies dangerous content using AI, and builds risk profiles.

## Project Structure

```
backend/
├── app.py                  # Flask API endpoints
├── requirements.txt        # Python dependencies
├── .env.example           # Environment variables template
│
├── scrapers/              # Twitter/X data collection
│   ├── __init__.py
│   ├── browser.py         # Playwright browser setup & auth
│   ├── community_scraper.py  # Scrape tweets from communities
│   ├── profile_scraper.py    # Deep scrape user profiles
│   └── extractors.py      # Data extraction from page elements
│
├── analysis/              # AI-powered content analysis
│   ├── __init__.py
│   ├── tweet_classifier.py   # AI classification of tweets
│   └── risk_assessment.py    # Risk score calculation
│
└── utils/                 # Common utilities
    ├── __init__.py
    └── config.py          # Configuration management
```

## API Endpoints

### Step 1: Community Scraping
```
POST /api/community
{
    "community_url": "https://x.com/i/communities/123456",
    "max_scrolls": 5
}
```

### Step 2: AI Classification
```
POST /api/classify
{
    "tweets": [...],
    "risk_threshold": 0.6
}
```

### Step 3: Profile Deep Scraping
```
POST /api/profile
{
    "handle": "username",
    "max_scrolls": 20
}

POST /api/profiles/batch
{
    "handles": ["user1", "user2"],
    "max_scrolls": 15
}
```

### Full Pipeline
```
POST /api/analyze
{
    "community_url": "https://x.com/i/communities/123456",
    "max_scrolls": 5,
    "risk_threshold": 0.6,
    "deep_scrape_flagged": true
}
```

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
playwright install chromium
```

2. Copy `.env.example` to `.env` and configure:
```bash
cp .env.example .env
```

3. Run the server:
```bash
python app.py
```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `AI_API_URL` | AI API endpoint | OpenAI API |
| `AI_API_KEY` | API key for AI service | - |
| `AI_MODEL` | Model to use | gpt-4o-mini |
| `RISK_THRESHOLD` | Min score to flag (0-1) | 0.6 |
| `TWITTER_USERNAME` | Twitter login (optional) | - |
| `TWITTER_PASSWORD` | Twitter password (optional) | - |
