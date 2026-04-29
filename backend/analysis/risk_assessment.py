"""
Risk Assessment - Calculate overall risk scores for users based on their content.
"""

from enum import Enum
from dataclasses import dataclass
from typing import Optional
from datetime import datetime


class RiskLevel(Enum):
    """Risk level classifications."""
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    SEVERE = "severe"


@dataclass
class UserRiskProfile:
    """Complete risk profile for a user."""
    handle: str
    risk_level: RiskLevel
    risk_score: float  # 0.0 to 1.0
    flagged_tweet_count: int
    total_tweets_analyzed: int
    risk_categories: list[str]
    top_concerns: list[str]
    profile_info: Optional[dict] = None
    assessed_at: str = ""


def calculate_risk_score(
    flagged_tweets: list[dict],
    total_tweets: int,
    profile_data: dict = None
) -> UserRiskProfile:
    """
    Calculate overall risk score for a user based on their flagged content.

    Args:
        flagged_tweets: List of flagged tweet data for this user
        total_tweets: Total number of tweets analyzed
        profile_data: Optional profile information

    Returns:
        UserRiskProfile with calculated risk assessment
    """
    handle = flagged_tweets[0].get("author", "unknown") if flagged_tweets else "unknown"

    if not flagged_tweets:
        return UserRiskProfile(
            handle=handle,
            risk_level=RiskLevel.LOW,
            risk_score=0.0,
            flagged_tweet_count=0,
            total_tweets_analyzed=total_tweets,
            risk_categories=[],
            top_concerns=[],
            profile_info=profile_data,
            assessed_at=datetime.now().isoformat()
        )

    # Calculate base score from individual tweet scores
    avg_risk_score = sum(t.get("risk_score", 0) for t in flagged_tweets) / len(flagged_tweets)

    # Factor in frequency (more flagged tweets = higher concern)
    flagged_ratio = len(flagged_tweets) / max(total_tweets, 1)
    frequency_multiplier = 1 + (flagged_ratio * 0.5)  # Up to 1.5x multiplier

    # Factor in severity (max score matters)
    max_score = max(t.get("risk_score", 0) for t in flagged_tweets)
    severity_bonus = max_score * 0.2  # Up to 0.2 bonus for severe content

    # Combined score
    combined_score = min((avg_risk_score * frequency_multiplier) + severity_bonus, 1.0)

    # Collect all risk categories
    all_categories = []
    for tweet in flagged_tweets:
        all_categories.extend(tweet.get("risk_categories", []))
    unique_categories = list(set(all_categories))

    # Get top concerns (highest scoring tweets' reasoning)
    sorted_tweets = sorted(flagged_tweets, key=lambda t: t.get("risk_score", 0), reverse=True)
    top_concerns = [t.get("reasoning", "") for t in sorted_tweets[:3] if t.get("reasoning")]

    # Determine risk level
    if combined_score >= 0.8:
        risk_level = RiskLevel.SEVERE
    elif combined_score >= 0.6:
        risk_level = RiskLevel.HIGH
    elif combined_score >= 0.4:
        risk_level = RiskLevel.MODERATE
    else:
        risk_level = RiskLevel.LOW

    return UserRiskProfile(
        handle=handle,
        risk_level=risk_level,
        risk_score=round(combined_score, 3),
        flagged_tweet_count=len(flagged_tweets),
        total_tweets_analyzed=total_tweets,
        risk_categories=unique_categories,
        top_concerns=top_concerns,
        profile_info=profile_data,
        assessed_at=datetime.now().isoformat()
    )


def assess_users_from_classification(classification_results: dict) -> list[dict]:
    """
    Generate risk assessments for all flagged users from classification results.

    Args:
        classification_results: Output from classify_community_tweets()

    Returns:
        List of user risk assessments
    """
    flagged_tweets = classification_results.get("flagged_tweets", [])

    # Group flagged tweets by author
    tweets_by_user = {}
    for tweet in flagged_tweets:
        author = tweet.get("author", "unknown")
        if author not in tweets_by_user:
            tweets_by_user[author] = []
        tweets_by_user[author].append(tweet)

    # Calculate risk profile for each user
    assessments = []
    for handle, user_tweets in tweets_by_user.items():
        profile = calculate_risk_score(
            flagged_tweets=user_tweets,
            total_tweets=len(user_tweets)  # Will be updated with full profile data later
        )
        assessments.append({
            "handle": profile.handle,
            "risk_level": profile.risk_level.value,
            "risk_score": profile.risk_score,
            "flagged_tweet_count": profile.flagged_tweet_count,
            "risk_categories": profile.risk_categories,
            "top_concerns": profile.top_concerns,
            "assessed_at": profile.assessed_at
        })

    # Sort by risk score (highest first)
    assessments.sort(key=lambda x: x["risk_score"], reverse=True)

    return assessments
