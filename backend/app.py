"""
Arkham - Twitter/X Threat Assessment Tool

Flask API that provides:
1. Community scanning - scrape tweets from Twitter communities
2. AI classification - identify dangerous content (crimes, terrorism, threats)
3. Profile deep-dive - scrape complete history of flagged users
4. Risk assessment - calculate risk scores for flagged individuals

Pipeline:
  Community URL -> Scrape Tweets -> AI Classification -> Flagged Users -> Deep Scrape -> Risk Assessment
"""

from flask import Flask, jsonify, request
from flask_cors import CORS
import asyncio
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

from scrapers import scrape_community, scrape_user_profile, scrape_multiple_users
from analysis import TweetClassifier, classify_community_tweets, calculate_risk_score
from analysis.risk_assessment import assess_users_from_classification
from utils import Config

app = Flask(__name__)
CORS(app)

# Load configuration
config = Config.from_env()


@app.route('/api/health', methods=['GET'])
def health():
    """Health check endpoint."""
    return jsonify({
        'status': 'ok',
        'ai_configured': config.is_ai_configured()
    })


# =============================================================================
# STEP 1: Community Scraping
# =============================================================================

@app.route('/api/community', methods=['POST'])
def scrape_community_endpoint():
    """
    Scrape tweets from a Twitter Community.

    Expected JSON body:
    {
        "community_url": "https://x.com/i/communities/123456",
        "max_scrolls": 5  (optional, default 5)
    }

    Returns:
        List of tweets from the community
    """
    data = request.get_json()

    if not data or 'community_url' not in data:
        return jsonify({'error': 'Missing required field: community_url'}), 400

    community_url = data['community_url'].strip()
    max_scrolls = data.get('max_scrolls', config.default_max_scrolls)

    # Validate URL format
    if not community_url.startswith('https://x.com/i/communities/') and \
       not community_url.startswith('https://twitter.com/i/communities/'):
        return jsonify({
            'error': 'Invalid community URL. Expected format: https://x.com/i/communities/{id}'
        }), 400

    try:
        tweets = asyncio.run(scrape_community(community_url, max_scrolls))

        return jsonify({
            'success': True,
            'community_url': community_url,
            'tweet_count': len(tweets),
            'tweets': tweets
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


# =============================================================================
# STEP 2: AI Classification
# =============================================================================

@app.route('/api/classify', methods=['POST'])
def classify_tweets_endpoint():
    """
    Run AI classification on tweets to identify dangerous content.

    Expected JSON body:
    {
        "tweets": [...],  (list of tweet objects)
        "risk_threshold": 0.6  (optional)
    }

    Returns:
        Classification results with flagged tweets and users
    """
    data = request.get_json()

    if not data or 'tweets' not in data:
        return jsonify({'error': 'Missing required field: tweets'}), 400

    tweets = data['tweets']
    risk_threshold = data.get('risk_threshold', config.risk_threshold)

    if not config.is_ai_configured():
        return jsonify({
            'error': 'AI API not configured. Set AI_API_KEY and AI_API_URL environment variables.'
        }), 500

    try:
        results = asyncio.run(classify_community_tweets(
            tweets=tweets,
            api_url=config.ai_api_url,
            api_key=config.ai_api_key,
            risk_threshold=risk_threshold
        ))

        # Generate user risk assessments
        user_assessments = assess_users_from_classification(results)

        return jsonify({
            'success': True,
            'total_analyzed': results['total_analyzed'],
            'total_flagged': results['total_flagged'],
            'flagged_users': results['flagged_users'],
            'flagged_tweets': results['flagged_tweets'],
            'user_risk_assessments': user_assessments,
            'classified_at': results['classified_at']
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


# =============================================================================
# STEP 3: Profile Deep Scraping (for flagged users)
# =============================================================================

@app.route('/api/profile', methods=['POST'])
def scrape_profile_endpoint():
    """
    Scrape complete Twitter history for a user.

    Expected JSON body:
    {
        "handle": "username",
        "max_scrolls": 20  (optional)
    }
    """
    data = request.get_json()

    if not data or 'handle' not in data:
        return jsonify({'error': 'Missing required field: handle'}), 400

    handle = data['handle'].strip().lstrip('@')
    max_scrolls = data.get('max_scrolls', config.profile_max_scrolls)

    if not handle:
        return jsonify({'error': 'Handle cannot be empty'}), 400

    try:
        profile_data = asyncio.run(scrape_user_profile(handle, max_scrolls))

        if "error" in profile_data:
            return jsonify({
                'success': False,
                'error': profile_data["error"]
            }), 404

        return jsonify({
            'success': True,
            'handle': handle,
            'profile': profile_data
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/profiles/batch', methods=['POST'])
def scrape_profiles_batch_endpoint():
    """
    Scrape complete Twitter history for multiple users.

    Expected JSON body:
    {
        "handles": ["user1", "user2", ...],
        "max_scrolls": 15  (optional)
    }
    """
    data = request.get_json()

    if not data or 'handles' not in data:
        return jsonify({'error': 'Missing required field: handles'}), 400

    handles = [h.strip().lstrip('@') for h in data['handles'] if h.strip()]
    max_scrolls = data.get('max_scrolls', config.profile_max_scrolls)

    if not handles:
        return jsonify({'error': 'No valid handles provided'}), 400

    try:
        profiles = asyncio.run(scrape_multiple_users(handles, max_scrolls))

        return jsonify({
            'success': True,
            'users_processed': len(profiles),
            'profiles': profiles
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


# =============================================================================
# FULL PIPELINE
# =============================================================================

@app.route('/api/analyze', methods=['POST'])
def analyze_community_full_pipeline():
    """
    Full pipeline: Scan community -> AI classify -> Deep scrape flagged users

    Expected JSON body:
    {
        "community_url": "https://x.com/i/communities/123456",
        "max_scrolls": 5,
        "risk_threshold": 0.6,
        "deep_scrape_flagged": true  (optional, whether to scrape flagged users)
    }
    """
    data = request.get_json()

    if not data or 'community_url' not in data:
        return jsonify({'error': 'Missing required field: community_url'}), 400

    community_url = data['community_url'].strip()
    max_scrolls = data.get('max_scrolls', config.default_max_scrolls)
    risk_threshold = data.get('risk_threshold', config.risk_threshold)
    deep_scrape = data.get('deep_scrape_flagged', False)

    if not config.is_ai_configured():
        return jsonify({
            'error': 'AI API not configured. Set AI_API_KEY and AI_API_URL environment variables.'
        }), 500

    try:
        # Step 1: Scrape community
        print("[PIPELINE] Step 1: Scraping community...")
        community_tweets = asyncio.run(scrape_community(community_url, max_scrolls))

        # Step 2: AI Classification
        print("[PIPELINE] Step 2: Classifying tweets...")
        classification_results = asyncio.run(classify_community_tweets(
            tweets=community_tweets,
            api_url=config.ai_api_url,
            api_key=config.ai_api_key,
            risk_threshold=risk_threshold
        ))

        flagged_users = classification_results.get('flagged_users', [])
        user_assessments = assess_users_from_classification(classification_results)

        # Step 3: Deep scrape flagged users (optional)
        user_profiles = {}
        if deep_scrape and flagged_users:
            print(f"[PIPELINE] Step 3: Deep scraping {len(flagged_users)} flagged users...")
            user_profiles = asyncio.run(scrape_multiple_users(flagged_users, config.profile_max_scrolls))

        return jsonify({
            'success': True,
            'community_url': community_url,
            'community_tweets_count': len(community_tweets),
            'flagged_tweets_count': classification_results.get('total_flagged', 0),
            'flagged_users': flagged_users,
            'user_risk_assessments': user_assessments,
            'flagged_tweets': classification_results.get('flagged_tweets', []),
            'user_profiles': user_profiles if deep_scrape else None
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


if __name__ == '__main__':
    app.run(debug=True, port=5000)
