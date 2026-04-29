import React, { useState } from 'react';

function App() {
  const [mode, setMode] = useState('community'); // 'community' or 'profile'
  const [handle, setHandle] = useState('');
  const [communityUrl, setCommunityUrl] = useState('');
  const [maxScrolls, setMaxScrolls] = useState(5);
  const [tweets, setTweets] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [searchedTarget, setSearchedTarget] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (mode === 'profile' && !handle.trim()) return;
    if (mode === 'community' && !communityUrl.trim()) return;

    setLoading(true);
    setError('');
    setTweets([]);

    try {
      let response;

      if (mode === 'community') {
        response = await fetch('http://localhost:5000/api/community', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            community_url: communityUrl.trim(),
            max_scrolls: maxScrolls,
          }),
        });
      } else {
        response = await fetch('http://localhost:5000/api/scrape', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            handle: handle.trim(),
            max_scrolls: maxScrolls,
          }),
        });
      }

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || 'Failed to scrape tweets');
      }

      if (data.success) {
        setTweets(data.tweets);
        setSearchedTarget(mode === 'community' ? data.community_url : `@${data.handle}`);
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
        <h1>Arkham</h1>
        <p style={{ color: '#8899a6' }}>Twitter/X Community & Profile Scanner</p>
      </header>

      {/* Mode Toggle */}
      <div className="mode-toggle">
        <button
          className={`mode-btn ${mode === 'community' ? 'active' : ''}`}
          onClick={() => setMode('community')}
        >
          Community
        </button>
        <button
          className={`mode-btn ${mode === 'profile' ? 'active' : ''}`}
          onClick={() => setMode('profile')}
        >
          Profile
        </button>
      </div>

      <form className="search-form" onSubmit={handleSubmit}>
        {mode === 'community' ? (
          <input
            type="text"
            value={communityUrl}
            onChange={(e) => setCommunityUrl(e.target.value)}
            placeholder="Paste community URL (e.g. https://x.com/i/communities/123456)"
            disabled={loading}
          />
        ) : (
          <input
            type="text"
            value={handle}
            onChange={(e) => setHandle(e.target.value)}
            placeholder="Enter Twitter handle (e.g. elonmusk)"
            disabled={loading}
          />
        )}
        <button
          type="submit"
          disabled={loading || (mode === 'community' ? !communityUrl.trim() : !handle.trim())}
        >
          {loading ? 'Scanning...' : 'Scan'}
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
          <p>Scanning {mode === 'community' ? 'community' : `@${handle}`}...</p>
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
            <h2>{mode === 'community' ? 'Community Tweets' : searchedTarget}</h2>
            <span className="tweet-count">{tweets.length} tweets found</span>
          </div>

          <div className="tweets-list">
            {tweets.map((tweet, index) => (
              <div key={tweet.id || index} className="tweet-card">
                <div className="tweet-header">
                  <div className="tweet-author-info">
                    {tweet.author_name && (
                      <span className="tweet-author-name">{tweet.author_name}</span>
                    )}
                    <a
                      href={tweet.profile_url || `https://x.com/${tweet.author}`}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="tweet-author"
                    >
                      @{tweet.author}
                    </a>
                  </div>
                  {tweet.type && (
                    <span className={`tweet-type ${tweet.type}`}>{tweet.type}</span>
                  )}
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
                  <div className="tweet-links">
                    {tweet.tweet_url && (
                      <a
                        href={tweet.tweet_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="tweet-link"
                      >
                        View Tweet
                      </a>
                    )}
                    <span className="tweet-time">{formatDate(tweet.timestamp)}</span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {!loading && tweets.length === 0 && !error && searchedTarget && (
        <div className="loading">
          <p>No tweets found for {searchedTarget}</p>
        </div>
      )}
    </div>
  );
}

export default App;
