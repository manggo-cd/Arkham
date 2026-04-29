"""
Flask API for Arkham - Twitter/X Threat Assessment Tool

Pipeline:
1. Scrape community tweets
2. AI classification (TODO) -> returns flagged tweets
3. Deep scrape flagged users' complete history
"""

from flask import Flask, jsonify, request
from flask_cors import CORS
import asyncio
from _webscrape import (
    scrape_community,
    classify_tweets_for_risk,
    get_flagged_users,
    scrape_flagged_user_history,
    scrape_multiple_flagged_users
)

app = Flask(__name__)
CORS(app)


@app.route('/api/health', methods=['GET'])
def health():
    """Health check endpoint."""
    return jsonify({'status': 'ok'})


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
    max_scrolls = data.get('max_scrolls', 5)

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
# STEP 2: AI Classification (TODO - placeholder endpoint)
# =============================================================================

# @app.route('/api/classify', methods=['POST'])
# def classify_tweets():
#     """
#     Run AI classification on scraped tweets to identify risky content.
#
#     Expected JSON body:
#     {
#         "tweets": [...]  (list of tweet objects from community scrape)
#     }
#
#     Returns:
#         List of flagged tweets with risk scores and the users to investigate
#     """
#     data = request.get_json()
#
#     if not data or 'tweets' not in data:
#         return jsonify({'error': 'Missing required field: tweets'}), 400
#
#     tweets = data['tweets']
#
#     # Run AI classification
#     flagged_tweets = classify_tweets_for_risk(tweets)
#     flagged_users = get_flagged_users(flagged_tweets)
#
#     return jsonify({
#         'success': True,
#         'total_tweets_analyzed': len(tweets),
#         'flagged_tweet_count': len(flagged_tweets),
#         'flagged_tweets': flagged_tweets,
#         'flagged_users': flagged_users
#     })


# =============================================================================
# STEP 3: Deep User Scraping (for flagged users)
# =============================================================================

# @app.route('/api/flagged-user', methods=['POST'])
# def scrape_flagged_user():
#     """
#     Scrape complete Twitter history for a single flagged user.
#
#     Expected JSON body:
#     {
#         "handle": "username",
#         "max_scrolls": 20  (optional)
#     }
#     """
#     data = request.get_json()
#
#     if not data or 'handle' not in data:
#         return jsonify({'error': 'Missing required field: handle'}), 400
#
#     handle = data['handle'].strip().lstrip('@')
#     max_scrolls = data.get('max_scrolls', 20)
#
#     if not handle:
#         return jsonify({'error': 'Handle cannot be empty'}), 400
#
#     try:
#         profile_data = asyncio.run(scrape_flagged_user_history(handle, max_scrolls))
#
#         if "error" in profile_data:
#             return jsonify({
#                 'success': False,
#                 'error': profile_data["error"]
#             }), 404
#
#         return jsonify({
#             'success': True,
#             'handle': handle,
#             'profile': profile_data
#         })
#
#     except Exception as e:
#         return jsonify({
#             'success': False,
#             'error': str(e)
#         }), 500


# @app.route('/api/flagged-users/batch', methods=['POST'])
# def scrape_flagged_users_batch():
#     """
#     Scrape complete Twitter history for multiple flagged users.
#
#     Expected JSON body:
#     {
#         "handles": ["user1", "user2", ...],
#         "max_scrolls": 15  (optional)
#     }
#     """
#     data = request.get_json()
#
#     if not data or 'handles' not in data:
#         return jsonify({'error': 'Missing required field: handles'}), 400
#
#     handles = [h.strip().lstrip('@') for h in data['handles'] if h.strip()]
#     max_scrolls = data.get('max_scrolls', 15)
#
#     if not handles:
#         return jsonify({'error': 'No valid handles provided'}), 400
#
#     try:
#         profiles = asyncio.run(scrape_multiple_flagged_users(handles, max_scrolls))
#
#         return jsonify({
#             'success': True,
#             'users_processed': len(profiles),
#             'profiles': profiles
#         })
#
#     except Exception as e:
#         return jsonify({
#             'success': False,
#             'error': str(e)
#         }), 500


# =============================================================================
# FULL PIPELINE (to be enabled after AI classification is ready)
# =============================================================================

# @app.route('/api/analyze-community', methods=['POST'])
# def analyze_community_full_pipeline():
#     """
#     Full pipeline: Scan community -> AI classify -> Deep scrape flagged users
#
#     Expected JSON body:
#     {
#         "community_url": "https://x.com/i/communities/123456",
#         "max_scrolls": 5,
#         "risk_threshold": 0.7
#     }
#     """
#     data = request.get_json()
#
#     if not data or 'community_url' not in data:
#         return jsonify({'error': 'Missing required field: community_url'}), 400
#
#     community_url = data['community_url'].strip()
#     max_scrolls = data.get('max_scrolls', 5)
#     risk_threshold = data.get('risk_threshold', 0.7)
#
#     try:
#         # Step 1: Scrape community
#         print("[PIPELINE] Step 1: Scraping community...")
#         community_tweets = asyncio.run(scrape_community(community_url, max_scrolls))
#
#         # Step 2: AI Classification
#         print("[PIPELINE] Step 2: Classifying tweets...")
#         flagged_tweets = classify_tweets_for_risk(community_tweets)
#         flagged_users = get_flagged_users(flagged_tweets)
#
#         # Step 3: Deep scrape flagged users
#         print(f"[PIPELINE] Step 3: Deep scraping {len(flagged_users)} flagged users...")
#         user_profiles = asyncio.run(scrape_multiple_flagged_users(flagged_users))
#
#         return jsonify({
#             'success': True,
#             'community_url': community_url,
#             'community_tweets_count': len(community_tweets),
#             'flagged_tweets_count': len(flagged_tweets),
#             'flagged_users': flagged_users,
#             'user_profiles': user_profiles
#         })
#
#     except Exception as e:
#         return jsonify({
#             'success': False,
#             'error': str(e)
#         }), 500


if __name__ == '__main__':
    app.run(debug=True, port=5000)
