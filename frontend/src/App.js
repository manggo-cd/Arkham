import React, { useState } from 'react';

function App() {
  // Pipeline state
  const [step, setStep] = useState('input');
  const [communityUrl, setCommunityUrl] = useState('');
  const [maxScrolls, setMaxScrolls] = useState(5);
  const [error, setError] = useState('');

  // Results state
  const [communityTweets, setCommunityTweets] = useState([]);
  const [flaggedTweets, setFlaggedTweets] = useState([]);
  const [flaggedUsers, setFlaggedUsers] = useState([]);
  const [userProfiles, setUserProfiles] = useState({});
  const [riskAssessments, setRiskAssessments] = useState([]);

  // UI state
  const [activeTab, setActiveTab] = useState('overview');
  const [profileTab, setProfileTab] = useState('tweets');

  const runFullPipeline = async () => {
    if (!communityUrl.trim()) return;

    setError('');
    setCommunityTweets([]);
    setFlaggedTweets([]);
    setFlaggedUsers([]);
    setUserProfiles({});
    setRiskAssessments([]);
    setActiveTab('overview');

    try {
      setStep('scanning');
      const scanResponse = await fetch('http://localhost:5000/api/community', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          community_url: communityUrl.trim(),
          max_scrolls: maxScrolls,
        }),
      });
      const scanData = await scanResponse.json();
      if (!scanData.success) throw new Error(scanData.error);
      setCommunityTweets(scanData.tweets);

      setStep('classifying');
      const classifyResponse = await fetch('http://localhost:5000/api/classify', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          tweets: scanData.tweets,
          risk_threshold: 0.6,
        }),
      });
      const classifyData = await classifyResponse.json();
      if (!classifyData.success) throw new Error(classifyData.error);

      setFlaggedTweets(classifyData.flagged_tweets || []);
      setFlaggedUsers(classifyData.flagged_users || []);
      setRiskAssessments(classifyData.user_risk_assessments || []);

      if (classifyData.flagged_users && classifyData.flagged_users.length > 0) {
        setStep('scraping');
        const profilesResponse = await fetch('http://localhost:5000/api/profiles/batch', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            handles: classifyData.flagged_users,
            max_scrolls: 10,
          }),
        });
        const profilesData = await profilesResponse.json();
        if (profilesData.success) {
          setUserProfiles(profilesData.profiles || {});
        }
      }

      setStep('results');
    } catch (err) {
      setError(err.message);
      setStep('input');
    }
  };

  const formatDate = (timestamp) => {
    if (!timestamp) return '—';
    try {
      return new Date(timestamp).toLocaleDateString('en-US', {
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
      });
    } catch {
      return timestamp;
    }
  };

  const getRiskLevel = (score) => {
    if (score >= 0.8) return { label: 'CRITICAL', class: 'critical' };
    if (score >= 0.6) return { label: 'HIGH', class: 'high' };
    if (score >= 0.4) return { label: 'MEDIUM', class: 'medium' };
    return { label: 'LOW', class: 'low' };
  };

  const renderOverview = () => (
    <div className="overview">
      {/* Metrics Row */}
      <div className="metrics-row">
        <div className="metric">
          <span className="metric-value">{communityTweets.length}</span>
          <span className="metric-label">SCANNED</span>
        </div>
        <div className="metric">
          <span className="metric-value">{flaggedTweets.length}</span>
          <span className="metric-label">FLAGGED</span>
        </div>
        <div className="metric">
          <span className="metric-value">{flaggedUsers.length}</span>
          <span className="metric-label">SUBJECTS</span>
        </div>
        <div className="metric">
          <span className="metric-value">
            {riskAssessments.length > 0
              ? Math.round(Math.max(...riskAssessments.map(a => a.risk_score)) * 100) + '%'
              : '—'}
          </span>
          <span className="metric-label">MAX RISK</span>
        </div>
      </div>

      {/* Two Column Layout */}
      <div className="overview-grid">
        {/* Subjects Panel */}
        <div className="panel">
          <div className="panel-header">
            <h3>IDENTIFIED SUBJECTS</h3>
            <span className="panel-count">{riskAssessments.length}</span>
          </div>
          <div className="panel-content">
            {riskAssessments.length === 0 ? (
              <div className="empty-state">No subjects identified</div>
            ) : (
              riskAssessments.map((assessment) => {
                const risk = getRiskLevel(assessment.risk_score);
                return (
                  <div
                    key={assessment.handle}
                    className="subject-row"
                    onClick={() => setActiveTab(assessment.handle)}
                  >
                    <div className="subject-info">
                      <span className="subject-handle">@{assessment.handle}</span>
                      <span className="subject-flags">{assessment.flagged_tweet_count} flags</span>
                    </div>
                    <div className={`risk-indicator ${risk.class}`}>
                      <span className="risk-bar" style={{ width: `${assessment.risk_score * 100}%` }}></span>
                      <span className="risk-label">{risk.label}</span>
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </div>

        {/* Flagged Content Panel */}
        <div className="panel">
          <div className="panel-header">
            <h3>FLAGGED CONTENT</h3>
            <span className="panel-count">{flaggedTweets.length}</span>
          </div>
          <div className="panel-content">
            {flaggedTweets.length === 0 ? (
              <div className="empty-state">No content flagged</div>
            ) : (
              flaggedTweets.map((tweet, index) => {
                const risk = getRiskLevel(tweet.risk_score);
                return (
                  <div key={tweet.tweet_id || index} className="content-row">
                    <div className="content-header">
                      <span
                        className="content-author"
                        onClick={() => setActiveTab(tweet.author)}
                      >
                        @{tweet.author}
                      </span>
                      <span className={`risk-tag ${risk.class}`}>{Math.round(tweet.risk_score * 100)}%</span>
                    </div>
                    <p className="content-text">{tweet.text}</p>
                    <div className="content-meta">
                      <div className="categories">
                        {tweet.risk_categories.map(cat => (
                          <span key={cat} className="category">{cat}</span>
                        ))}
                      </div>
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </div>
      </div>
    </div>
  );

  const renderUserProfile = (handle) => {
    const profile = userProfiles[handle];
    const assessment = riskAssessments.find(a => a.handle === handle);

    if (!profile || profile.error) {
      return (
        <div className="empty-state">
          {profile?.error || `Profile data unavailable for @${handle}`}
        </div>
      );
    }

    const risk = assessment ? getRiskLevel(assessment.risk_score) : null;
    const tweets = profileTab === 'tweets' ? profile.tweets : profile.replies;

    return (
      <div className="profile-view">
        {/* Profile Header */}
        <div className="profile-card">
          <div className="profile-top">
            <div className="profile-identity">
              <h2>{profile.profile_info?.display_name || handle}</h2>
              <span className="profile-handle">@{handle}</span>
            </div>
            {risk && (
              <div className={`profile-risk ${risk.class}`}>
                <span className="risk-score">{Math.round(assessment.risk_score * 100)}%</span>
                <span className="risk-level">{risk.label} RISK</span>
              </div>
            )}
          </div>

          {profile.profile_info?.bio && (
            <p className="profile-bio">{profile.profile_info.bio}</p>
          )}

          <div className="profile-data">
            {profile.profile_info?.location && (
              <div className="data-item">
                <span className="data-label">Location</span>
                <span className="data-value">{profile.profile_info.location}</span>
              </div>
            )}
            <div className="data-item">
              <span className="data-label">Followers</span>
              <span className="data-value">{profile.profile_info?.followers_count || '—'}</span>
            </div>
            <div className="data-item">
              <span className="data-label">Following</span>
              <span className="data-value">{profile.profile_info?.following_count || '—'}</span>
            </div>
            {profile.profile_info?.join_date && (
              <div className="data-item">
                <span className="data-label">Joined</span>
                <span className="data-value">{profile.profile_info.join_date}</span>
              </div>
            )}
          </div>

          {assessment?.risk_categories?.length > 0 && (
            <div className="profile-categories">
              {assessment.risk_categories.map(cat => (
                <span key={cat} className="category">{cat}</span>
              ))}
            </div>
          )}
        </div>

        {/* Content Tabs */}
        <div className="content-tabs">
          <button
            className={`content-tab ${profileTab === 'tweets' ? 'active' : ''}`}
            onClick={() => setProfileTab('tweets')}
          >
            Posts <span className="tab-count">{profile.tweets?.length || 0}</span>
          </button>
          <button
            className={`content-tab ${profileTab === 'replies' ? 'active' : ''}`}
            onClick={() => setProfileTab('replies')}
          >
            Replies <span className="tab-count">{profile.replies?.length || 0}</span>
          </button>
        </div>

        {/* Content List */}
        <div className="content-list">
          {tweets && tweets.length > 0 ? (
            tweets.map((tweet, index) => {
              const isFlagged = flaggedTweets.some(ft => ft.tweet_id === tweet.id);
              return (
                <div key={tweet.id || index} className={`content-item ${isFlagged ? 'flagged' : ''}`}>
                  {isFlagged && <div className="flag-indicator"></div>}
                  <p className="item-text">{tweet.text}</p>
                  <div className="item-meta">
                    <span className="item-time">{formatDate(tweet.timestamp)}</span>
                    {tweet.tweet_url && (
                      <a href={tweet.tweet_url} target="_blank" rel="noopener noreferrer" className="item-link">
                        Source
                      </a>
                    )}
                  </div>
                </div>
              );
            })
          ) : (
            <div className="empty-state">No {profileTab} available</div>
          )}
        </div>
      </div>
    );
  };

  return (
    <div className="app">
      {/* Header */}
      <header className="header">
        <div className="logo">
          <span className="logo-icon">◆</span>
          <span className="logo-text">ARKHAM</span>
        </div>
        {step === 'results' && (
          <button className="header-btn" onClick={() => { setStep('input'); setActiveTab('overview'); }}>
            New Analysis
          </button>
        )}
      </header>

      {/* Input State */}
      {step === 'input' && (
        <div className="input-section">
          <div className="input-hero">
            <h1>Threat Assessment Platform</h1>
            <p>Analyze Twitter communities for potential security risks</p>
          </div>

          <div className="input-form">
            <div className="input-group">
              <label>Community URL</label>
              <input
                type="text"
                value={communityUrl}
                onChange={(e) => setCommunityUrl(e.target.value)}
                placeholder="https://x.com/i/communities/..."
              />
            </div>

            <div className="input-row">
              <div className="input-group small">
                <label>Scan Depth</label>
                <input
                  type="number"
                  min="1"
                  max="50"
                  value={maxScrolls}
                  onChange={(e) => setMaxScrolls(parseInt(e.target.value) || 5)}
                />
              </div>
              <button
                className="analyze-btn"
                onClick={runFullPipeline}
                disabled={!communityUrl.trim()}
              >
                Run Analysis
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Processing State */}
      {['scanning', 'classifying', 'scraping'].includes(step) && (
        <div className="processing-section">
          <div className="processing-card">
            <div className="processing-spinner"></div>
            <div className="processing-status">
              {step === 'scanning' && 'Scanning community...'}
              {step === 'classifying' && 'Running threat classification...'}
              {step === 'scraping' && `Profiling ${flaggedUsers.length} subject${flaggedUsers.length !== 1 ? 's' : ''}...`}
            </div>
            <div className="processing-steps">
              <div className={`step ${step === 'scanning' ? 'active' : ''} ${['classifying', 'scraping'].includes(step) ? 'done' : ''}`}>
                <span className="step-dot"></span>
                <span>Scan</span>
              </div>
              <div className={`step ${step === 'classifying' ? 'active' : ''} ${step === 'scraping' ? 'done' : ''}`}>
                <span className="step-dot"></span>
                <span>Classify</span>
              </div>
              <div className={`step ${step === 'scraping' ? 'active' : ''}`}>
                <span className="step-dot"></span>
                <span>Profile</span>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Error State */}
      {error && (
        <div className="error-banner">
          <span>{error}</span>
          <button onClick={() => { setError(''); setStep('input'); }}>Dismiss</button>
        </div>
      )}

      {/* Results State */}
      {step === 'results' && (
        <div className="results-section">
          {/* Navigation */}
          <nav className="results-nav">
            <button
              className={`nav-item ${activeTab === 'overview' ? 'active' : ''}`}
              onClick={() => setActiveTab('overview')}
            >
              Overview
            </button>
            {flaggedUsers.map(handle => {
              const assessment = riskAssessments.find(a => a.handle === handle);
              const risk = assessment ? getRiskLevel(assessment.risk_score) : null;
              return (
                <button
                  key={handle}
                  className={`nav-item ${activeTab === handle ? 'active' : ''}`}
                  onClick={() => { setActiveTab(handle); setProfileTab('tweets'); }}
                >
                  <span className="nav-handle">@{handle}</span>
                  {risk && <span className={`nav-risk ${risk.class}`}></span>}
                </button>
              );
            })}
          </nav>

          {/* Content */}
          <main className="results-content">
            {activeTab === 'overview' ? renderOverview() : renderUserProfile(activeTab)}
          </main>
        </div>
      )}

      {/* No Results */}
      {step === 'results' && flaggedUsers.length === 0 && (
        <div className="no-threats">
          <div className="no-threats-icon">✓</div>
          <h3>No Threats Detected</h3>
          <p>{communityTweets.length} posts analyzed. No concerning content identified.</p>
        </div>
      )}
    </div>
  );
}

export default App;
