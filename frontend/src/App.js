import React, { useState } from 'react';

function App() {
  const [handle, setHandle] = useState('');
  const [maxScrolls, setMaxScrolls] = useState(5);
  const [tweets, setTweets] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [searchedHandle, setSearchedHandle] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!handle.trim()) return;

    setLoading(true);
    setError('');
    setTweets([]);

    try {
      const response = await fetch('http://localhost:5000/api/scrape', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          handle: handle.trim(),
          max_scrolls: maxScrolls,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || 'Failed to scrape tweets');
      }

      if (data.success) {
        setTweets(data.tweets);
        setSearchedHandle(data.handle);
      } else {
        throw new Error(data.error || 'Scraping failed');
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const formatDate = (timestamp) => {
    if (!timestamp) return 'Unknown';
    try {
      return new Date(timestamp).toLocaleString();
    } catch {
      return timestamp;
    }
  };

  return (
    <div className="app">
      <header className="header">
        <h1>Twitter/X Scraper</h1>
        <p style={{ color: '#8899a6' }}>Enter a handle to scrape their tweets and replies</p>
      </header>

      <form className="search-form" onSubmit={handleSubmit}>
        <input
          type="text"
          value={handle}
          onChange={(e) => setHandle(e.target.value)}
          placeholder="Enter Twitter handle (e.g. elonmusk)"
          disabled={loading}
        />
        <button type="submit" disabled={loading || !handle.trim()}>
          {loading ? 'Scraping...' : 'Scrape'}
        </button>
      </form>

      <div className="scrolls-input">
        <label>Max scrolls:</label>
        <input
          type="number"
          min="1"
          max="50"
          value={maxScrolls}
          onChange={(e) => setMaxScrolls(parseInt(e.target.value) || 5)}
          disabled={loading}
        />
        <span>(more scrolls = more tweets, but slower)</span>
      </div>

      {loading && (
        <div className="loading">
          <div className="spinner"></div>
          <p>Scraping tweets from @{handle}...</p>
          <p style={{ fontSize: '14px', marginTop: '10px' }}>This may take a minute</p>
        </div>
      )}

      {error && (
        <div className="error">
          <strong>Error:</strong> {error}
        </div>
      )}

      {tweets.length > 0 && (
        <div className="results">
          <div className="results-header">
            <h2>@{searchedHandle}</h2>
            <span className="tweet-count">{tweets.length} tweets found</span>
          </div>

          <div className="tweets-list">
            {tweets.map((tweet, index) => (
              <div key={tweet.id || index} className="tweet-card">
                <div className="tweet-header">
                  <span className="tweet-author">@{tweet.author}</span>
                  <span className={`tweet-type ${tweet.type}`}>{tweet.type}</span>
                </div>

                <div className="tweet-text">{tweet.text}</div>

                <div className="tweet-meta">
                  <div className="tweet-metrics">
                    {tweet.metrics?.replies && (
                      <span className="metric">
                        <span>replies:</span> {tweet.metrics.replies}
                      </span>
                    )}
                    {tweet.metrics?.retweets && (
                      <span className="metric">
                        <span>rt:</span> {tweet.metrics.retweets}
                      </span>
                    )}
                    {tweet.metrics?.likes && (
                      <span className="metric">
                        <span>likes:</span> {tweet.metrics.likes}
                      </span>
                    )}
                    {tweet.metrics?.views && (
                      <span className="metric">
                        <span>views:</span> {tweet.metrics.views}
                      </span>
                    )}
                  </div>
                  <span className="tweet-time">{formatDate(tweet.timestamp)}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {!loading && tweets.length === 0 && !error && searchedHandle && (
        <div className="loading">
          <p>No tweets found for @{searchedHandle}</p>
        </div>
      )}
    </div>
  );
}

export default App;
