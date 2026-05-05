import React, { useState } from 'react';

function App() {
  const [step, setStep] = useState('input');
  const [communityUrl, setCommunityUrl] = useState('');
  const [maxScrolls, setMaxScrolls] = useState(5);
  const [error, setError] = useState('');

  const [communityTweets, setCommunityTweets] = useState([]);
  const [flaggedTweets, setFlaggedTweets] = useState([]);
  const [flaggedUsers, setFlaggedUsers] = useState([]);
  const [userProfiles, setUserProfiles] = useState({});
  const [riskAssessments, setRiskAssessments] = useState([]);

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
        body: JSON.stringify({ community_url: communityUrl.trim(), max_scrolls: maxScrolls }),
      });
      const scanData = await scanResponse.json();
      if (!scanData.success) throw new Error(scanData.error);
      setCommunityTweets(scanData.tweets);

      setStep('classifying');
      const classifyResponse = await fetch('http://localhost:5000/api/classify', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ tweets: scanData.tweets, risk_threshold: 0.6 }),
      });
      const classifyData = await classifyResponse.json();
      if (!classifyData.success) throw new Error(classifyData.error);

      setFlaggedTweets(classifyData.flagged_tweets || []);
      setFlaggedUsers(classifyData.flagged_users || []);
      setRiskAssessments(classifyData.user_risk_assessments || []);

      if (classifyData.flagged_users && classifyData.flagged_users.length > 0) {
        setStep('profiling');
        const profilesResponse = await fetch('http://localhost:5000/api/profiles/batch', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ handles: classifyData.flagged_users, max_scrolls: 10 }),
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
        month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit',
      });
    } catch {
      return timestamp;
    }
  };

  const getRiskLevel = (score) => {
    if (score >= 0.8) return { label: 'CRITICAL', cls: 'critical' };
    if (score >= 0.6) return { label: 'HIGH', cls: 'high' };
    if (score >= 0.4) return { label: 'MEDIUM', cls: 'medium' };
    return { label: 'LOW', cls: 'low' };
  };

  const maxRisk = riskAssessments.length > 0
    ? Math.max(...riskAssessments.map(a => a.risk_score))
    : null;

  const isProcessing = ['scanning', 'classifying', 'profiling'].includes(step);

  const pipelineSteps = [
    { id: 'scanning',   label: 'Community Scan',      desc: 'Collecting community posts' },
    { id: 'classifying', label: 'Threat Classification', desc: 'AI content analysis' },
    { id: 'profiling',  label: 'Subject Profiling',   desc: 'Deep account scrape' },
  ];

  const getStepState = (sid) => {
    const order = ['scanning', 'classifying', 'profiling'];
    const current = order.indexOf(step);
    const target = order.indexOf(sid);
    if (target < current) return 'done';
    if (target === current) return 'active';
    return 'pending';
  };

  /* ── Overview ── */
  const renderOverview = () => (
    <div className="overview">
      <div className="section-header">
        <span className="section-title">Mission Summary</span>
        <div className="section-divider" />
      </div>

      <div className="metrics-row">
        {[
          { value: communityTweets.length, label: 'Posts Scanned', sub: 'total collected' },
          { value: flaggedTweets.length, label: 'Flagged Content', sub: 'above threshold' },
          { value: flaggedUsers.length, label: 'Subjects ID\'d', sub: 'for profiling' },
          {
            value: maxRisk !== null ? Math.round(maxRisk * 100) + '%' : '—',
            label: 'Max Risk Score',
            sub: maxRisk !== null ? getRiskLevel(maxRisk).label : 'no data',
          },
        ].map((m, i) => (
          <div className="metric" key={i}>
            <span className="metric-value">{m.value}</span>
            <span className="metric-label">{m.label}</span>
            <span className="metric-sublabel">{m.sub}</span>
          </div>
        ))}
      </div>

      <div className="overview-grid">
        {/* Subjects panel */}
        <div className="panel">
          <div className="panel-header">
            <span className="panel-title">Identified Subjects</span>
            <span className="panel-count">{riskAssessments.length}</span>
          </div>
          <div className="panel-body">
            {riskAssessments.length === 0 ? (
              <div className="empty-state">No subjects identified</div>
            ) : (
              riskAssessments
                .slice()
                .sort((a, b) => b.risk_score - a.risk_score)
                .map((a, idx) => {
                  const risk = getRiskLevel(a.risk_score);
                  return (
                    <div
                      key={a.handle}
                      className="subject-row"
                      onClick={() => setActiveTab(a.handle)}
                    >
                      <span className="subject-index">{String(idx + 1).padStart(2, '0')}</span>
                      <div className="subject-info">
                        <span className="subject-handle">@{a.handle}</span>
                        <span className="subject-flags">{a.flagged_tweet_count} flags · {a.risk_categories?.slice(0, 2).join(', ')}</span>
                      </div>
                      <div className="subject-risk">
                        <div className="risk-bar-wrap">
                          <div
                            className={`risk-bar-fill ${risk.cls}`}
                            style={{ width: `${a.risk_score * 100}%` }}
                          />
                        </div>
                        <span className={`risk-label ${risk.cls}`}>{risk.label}</span>
                      </div>
                    </div>
                  );
                })
            )}
          </div>
        </div>

        {/* Flagged content panel */}
        <div className="panel">
          <div className="panel-header">
            <span className="panel-title">Flagged Content</span>
            <span className="panel-count">{flaggedTweets.length}</span>
          </div>
          <div className="panel-body">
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
                      <span className={`risk-tag ${risk.cls}`}>
                        {Math.round(tweet.risk_score * 100)}% · {risk.label}
                      </span>
                    </div>
                    <p className="content-text">{tweet.text}</p>
                    <div className="categories">
                      {tweet.risk_categories?.map(cat => (
                        <span key={cat} className="category-tag">{cat}</span>
                      ))}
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

  /* ── Profile view ── */
  const renderUserProfile = (handle) => {
    const profile = userProfiles[handle];
    const assessment = riskAssessments.find(a => a.handle === handle);

    if (!profile || profile.error) {
      return (
        <div className="empty-state" style={{ padding: '60px 20px' }}>
          {profile?.error || `Profile data unavailable for @${handle}`}
        </div>
      );
    }

    const risk = assessment ? getRiskLevel(assessment.risk_score) : null;
    const tweets = profileTab === 'tweets' ? profile.tweets : profile.replies;

    return (
      <div className="profile-view">
        <div className="dossier-card">
          <div className="dossier-header">
            <div className="dossier-identity">
              <div className="dossier-label">Subject Dossier</div>
              <div className="dossier-name">
                {profile.profile_info?.display_name || handle}
              </div>
              <div className="dossier-handle">@{handle}</div>
            </div>
            {risk && (
              <div className={`dossier-risk ${risk.cls}`}>
                <span className="dossier-score">
                  {Math.round(assessment.risk_score * 100)}%
                </span>
                <span className="dossier-risk-label">{risk.label} Risk</span>
              </div>
            )}
          </div>

          <div className="dossier-body">
            {profile.profile_info?.bio && (
              <p className="dossier-bio">{profile.profile_info.bio}</p>
            )}

            <div className="dossier-fields">
              {profile.profile_info?.location && (
                <div className="dossier-field">
                  <span className="field-label">Location</span>
                  <span className="field-value">{profile.profile_info.location}</span>
                </div>
              )}
              <div className="dossier-field">
                <span className="field-label">Followers</span>
                <span className="field-value">{profile.profile_info?.followers_count || '—'}</span>
              </div>
              <div className="dossier-field">
                <span className="field-label">Following</span>
                <span className="field-value">{profile.profile_info?.following_count || '—'}</span>
              </div>
              {profile.profile_info?.join_date && (
                <div className="dossier-field">
                  <span className="field-label">Account Created</span>
                  <span className="field-value">{profile.profile_info.join_date}</span>
                </div>
              )}
              {assessment && (
                <div className="dossier-field">
                  <span className="field-label">Flags Detected</span>
                  <span className="field-value">{assessment.flagged_tweet_count}</span>
                </div>
              )}
            </div>

            {assessment?.risk_categories?.length > 0 && (
              <div className="dossier-categories">
                {assessment.risk_categories.map(cat => (
                  <span key={cat} className="category-tag">{cat}</span>
                ))}
              </div>
            )}
          </div>
        </div>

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

        <div className="tweet-list">
          {tweets && tweets.length > 0 ? (
            tweets.map((tweet, index) => {
              const isFlagged = flaggedTweets.some(ft => ft.tweet_id === tweet.id);
              return (
                <div key={tweet.id || index} className={`tweet-item ${isFlagged ? 'flagged' : ''}`}>
                  {isFlagged && <div className="flagged-marker">FLAGGED</div>}
                  <p className="tweet-text">{tweet.text}</p>
                  <div className="tweet-meta">
                    <span className="tweet-time">{formatDate(tweet.timestamp)}</span>
                    {tweet.tweet_url && (
                      <a href={tweet.tweet_url} target="_blank" rel="noopener noreferrer" className="tweet-link">
                        ↗ Source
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
      {/* ── Header ── */}
      <header className="header">
        <div className="header-left">
          <div className="logo">
            <div className="logo-mark">
              <span /><span /><span /><span />
            </div>
            <span className="logo-text">ARKHAM</span>
          </div>
          <div className="header-meta">
            <span>THREAT ASSESSMENT PLATFORM</span>
            <span className="header-meta-sep">·</span>
            <span>v1.0</span>
          </div>
        </div>
        <div className="header-right">
          <div className="status-dot" />
          {step === 'results' && (
            <button
              className="header-btn"
              onClick={() => { setStep('input'); setActiveTab('overview'); }}
            >
              New Session
            </button>
          )}
        </div>
      </header>

      {/* ── Error ── */}
      {error && (
        <div className="error-banner">
          <span className="error-icon">⚠</span>
          <span className="error-text">{error}</span>
          <button className="error-dismiss" onClick={() => { setError(''); setStep('input'); }}>
            Dismiss
          </button>
        </div>
      )}

      {/* ── Input ── */}
      {step === 'input' && (
        <div className="input-section">
          <div className="input-hero">
            <div className="hero-eyebrow">Arkham</div>
            <h1>Threat Assessment<br />Platform</h1>
            <p>Analyze X communities for potential security risks using AI classification</p>
          </div>

          <div className="input-form">
            <div className="form-title">// New Analysis Session</div>

            <div className="input-group">
              <label>Target Community URL</label>
              <input
                type="text"
                value={communityUrl}
                onChange={(e) => setCommunityUrl(e.target.value)}
                placeholder="https://x.com/i/communities/..."
                onKeyDown={(e) => e.key === 'Enter' && communityUrl.trim() && runFullPipeline()}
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
                Initiate Scan
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ── Processing ── */}
      {isProcessing && (
        <div className="processing-section">
          <div className="processing-card">
            <div className="processing-header">
              <span className="processing-label">Pipeline Status</span>
              <div className="processing-indicator">
                <span /><span /><span /><span />
              </div>
            </div>

            <div className="processing-status">
              {step === 'scanning' && 'Scanning community...'}
              {step === 'classifying' && 'Running threat classification...'}
              {step === 'profiling' && `Profiling ${flaggedUsers.length} subject${flaggedUsers.length !== 1 ? 's' : ''}...`}
            </div>

            <div className="pipeline-steps">
              {pipelineSteps.map(ps => {
                const state = getStepState(ps.id);
                return (
                  <div key={ps.id} className={`pipeline-step ${state}`}>
                    <div className="step-icon">
                      {state === 'done' ? '✓' : state === 'active' ? '◆' : '○'}
                    </div>
                    <div style={{ flex: 1 }}>
                      <div className="step-name">{ps.label}</div>
                    </div>
                    <span className="step-status">
                      {state === 'done' ? 'DONE' : state === 'active' ? 'RUNNING' : 'QUEUED'}
                    </span>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      )}

      {/* ── Results ── */}
      {step === 'results' && flaggedUsers.length > 0 && (
        <div className="results-section">
          <nav className="results-nav">
            <div className="nav-section-label">Navigation</div>
            <div className="nav-list">
              <button
                className={`nav-item ${activeTab === 'overview' ? 'active' : ''}`}
                onClick={() => setActiveTab('overview')}
              >
                <span className="nav-handle">Overview</span>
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
                    {risk && (
                      <span className={`nav-risk-badge ${risk.cls}`}>{risk.label}</span>
                    )}
                  </button>
                );
              })}
            </div>
          </nav>

          <main className="results-content">
            {activeTab === 'overview' ? renderOverview() : renderUserProfile(activeTab)}
          </main>
        </div>
      )}

      {/* ── No threats ── */}
      {step === 'results' && flaggedUsers.length === 0 && (
        <div className="clear-state">
          <div className="clear-icon">✓</div>
          <h3>No Threats Detected</h3>
          <p>{communityTweets.length} posts analyzed — no concerning content identified above threshold.</p>
        </div>
      )}
    </div>
  );
}

export default App;
