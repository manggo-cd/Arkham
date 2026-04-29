"""
Flask API for Twitter/X Profile Scraper
"""

from flask import Flask, jsonify, request
from flask_cors import CORS
import asyncio
from _webscrape import scrape_twitter_profile

app = Flask(__name__)
CORS(app)  # Enable CORS for React frontend


@app.route('/api/scrape', methods=['POST'])
def scrape():
    """
    Scrape tweets from a Twitter handle.

    Expected JSON body:
    {
        "handle": "username",
        "max_scrolls": 5  (optional, default 5)
    }
    """
    data = request.get_json()

    if not data or 'handle' not in data:
        return jsonify({'error': 'Missing required field: handle'}), 400

    handle = data['handle'].strip().lstrip('@')
    max_scrolls = data.get('max_scrolls', 5)

    if not handle:
        return jsonify({'error': 'Handle cannot be empty'}), 400

    try:
        # Run the async scraper
        tweets = asyncio.run(scrape_twitter_profile(handle, max_scrolls))

        return jsonify({
            'success': True,
            'handle': handle,
            'tweet_count': len(tweets),
            'tweets': tweets
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/health', methods=['GET'])
def health():
    """Health check endpoint."""
    return jsonify({'status': 'ok'})


if __name__ == '__main__':
    app.run(debug=True, port=5000)
