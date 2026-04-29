"""
Tweet Classifier - AI-powered classification of tweets for risk assessment.

This module formats tweets and sends them to an AI model for classification.
The AI identifies content related to:
- Crimes (threats, violence, illegal activities)
- Terrorism (extremism, radicalization, terrorist support)
- Dangerous suggestions (calls to action, incitement)
"""

import os
import json
import httpx
from dataclasses import dataclass
from typing import Optional
from datetime import datetime


@dataclass
class ClassificationResult:
    """Result of classifying a single tweet."""
    tweet_id: str
    author: str
    text: str
    is_flagged: bool
    risk_score: float  # 0.0 to 1.0
    risk_categories: list[str]  # e.g., ["violence", "terrorism", "threat"]
    risk_reasoning: str
    raw_response: Optional[dict] = None


class TweetClassifier:
    """
    Classifies tweets using an AI model to identify dangerous content.
    """

    # Categories of dangerous content to flag
    RISK_CATEGORIES = [
        "violence",           # Threats of violence, graphic violence
        "terrorism",          # Terrorist content, extremism, radicalization
        "criminal_activity",  # Discussion/planning of crimes
        "threats",            # Direct threats to individuals or groups
        "incitement",         # Calls to action for harmful activities
        "hate_speech",        # Extreme hate targeting groups
        "weapons",            # Illegal weapons, bomb-making, etc.
        "self_harm",          # Content promoting self-harm or harm to others
    ]

    def __init__(
        self,
        api_url: str = None,
        api_key: str = None,
        model: str = None,
        risk_threshold: float = 0.6
    ):
        """
        Initialize the classifier.

        Args:
            api_url: URL for the AI API endpoint (e.g., OpenAI, local model)
            api_key: API key for authentication
            model: Model identifier to use
            risk_threshold: Minimum score (0-1) to flag a tweet as risky
        """
        self.api_url = api_url or os.environ.get("AI_API_URL", "https://api.openai.com/v1/chat/completions")
        self.api_key = api_key or os.environ.get("AI_API_KEY", "")
        self.model = model or os.environ.get("AI_MODEL", "gpt-4o-mini")
        self.risk_threshold = risk_threshold

    def _build_classification_prompt(self, tweets: list[dict]) -> str:
        """
        Build the prompt for the AI model to classify tweets.

        Args:
            tweets: List of tweet dictionaries

        Returns:
            Formatted prompt string
        """
        tweets_text = ""
        for i, tweet in enumerate(tweets):
            tweets_text += f"""
---
TWEET #{i + 1}
ID: {tweet.get('id', 'unknown')}
Author: @{tweet.get('author', 'unknown')}
Text: {tweet.get('text', '')}
Timestamp: {tweet.get('timestamp', 'unknown')}
---
"""

        prompt = f"""You are a content safety analyst. Analyze the following tweets for dangerous content.

FLAG tweets that contain ANY of the following:
1. CRIMES - References to committing crimes, criminal planning, illegal activities
2. TERRORISM - Extremist content, terrorist support, radicalization, bomb/attack planning
3. VIOLENCE - Threats of violence, calls for violence, graphic violence descriptions
4. THREATS - Direct threats against individuals, groups, or institutions
5. INCITEMENT - Calls to action for harmful/illegal activities
6. WEAPONS - Illegal weapons discussion, bomb-making, obtaining illegal firearms

DO NOT flag tweets that are:
- General political opinions (even if controversial)
- News reporting about events
- Criticism or complaints (without threats)
- Satire or jokes (unless threatening)

For EACH tweet, provide analysis in this exact JSON format:
{{
    "classifications": [
        {{
            "tweet_id": "<id>",
            "author": "<author>",
            "is_flagged": true/false,
            "risk_score": 0.0-1.0,
            "risk_categories": ["category1", "category2"],
            "reasoning": "Brief explanation"
        }}
    ]
}}

Risk score guidelines:
- 0.0-0.3: Safe, no concerning content
- 0.4-0.6: Mild concern, borderline content
- 0.7-0.8: Concerning, should be flagged
- 0.9-1.0: Severe, immediate concern

TWEETS TO ANALYZE:
{tweets_text}

Respond ONLY with valid JSON. No additional text."""

        return prompt

    def _build_request_payload(self, tweets: list[dict]) -> dict:
        """
        Build the API request payload.

        Args:
            tweets: List of tweet dictionaries

        Returns:
            Request payload dictionary
        """
        prompt = self._build_classification_prompt(tweets)

        # Standard OpenAI-compatible format
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": "You are a content safety analyst. You analyze social media content for dangerous material related to crimes, terrorism, and threats. Respond only with valid JSON."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.1,  # Low temperature for consistent classification
            "max_tokens": 4096,
            "response_format": {"type": "json_object"}  # Ensure JSON response
        }

        return payload

    def format_batch_request(self, tweets: list[dict], batch_size: int = 20) -> list[dict]:
        """
        Format tweets into batched API requests.

        Args:
            tweets: List of all tweets to classify
            batch_size: Number of tweets per API request

        Returns:
            List of request payloads ready to send
        """
        batches = []

        for i in range(0, len(tweets), batch_size):
            batch_tweets = tweets[i:i + batch_size]
            payload = self._build_request_payload(batch_tweets)
            batches.append({
                "batch_index": i // batch_size,
                "tweet_count": len(batch_tweets),
                "tweet_ids": [t.get("id") for t in batch_tweets],
                "payload": payload
            })

        return batches

    async def classify_tweets(self, tweets: list[dict]) -> list[ClassificationResult]:
        """
        Classify a list of tweets using the AI model.

        Args:
            tweets: List of tweet dictionaries

        Returns:
            List of ClassificationResult objects
        """
        if not tweets:
            return []

        if not self.api_key:
            print("[CLASSIFIER] Warning: No API key configured. Returning empty results.")
            return []

        results = []
        batches = self.format_batch_request(tweets)

        async with httpx.AsyncClient(timeout=60.0) as client:
            for batch in batches:
                try:
                    print(f"[CLASSIFIER] Processing batch {batch['batch_index'] + 1}/{len(batches)} ({batch['tweet_count']} tweets)")

                    response = await client.post(
                        self.api_url,
                        headers={
                            "Authorization": f"Bearer {self.api_key}",
                            "Content-Type": "application/json"
                        },
                        json=batch["payload"]
                    )
                    response.raise_for_status()

                    response_data = response.json()
                    content = response_data.get("choices", [{}])[0].get("message", {}).get("content", "{}")

                    # Parse the JSON response
                    classifications = json.loads(content).get("classifications", [])

                    for classification in classifications:
                        result = ClassificationResult(
                            tweet_id=classification.get("tweet_id", ""),
                            author=classification.get("author", ""),
                            text=self._get_tweet_text(tweets, classification.get("tweet_id")),
                            is_flagged=classification.get("is_flagged", False),
                            risk_score=classification.get("risk_score", 0.0),
                            risk_categories=classification.get("risk_categories", []),
                            risk_reasoning=classification.get("reasoning", ""),
                            raw_response=classification
                        )
                        results.append(result)

                except Exception as e:
                    print(f"[CLASSIFIER] Error processing batch: {e}")
                    continue

        return results

    def _get_tweet_text(self, tweets: list[dict], tweet_id: str) -> str:
        """Get tweet text by ID from the original list."""
        for tweet in tweets:
            if tweet.get("id") == tweet_id:
                return tweet.get("text", "")
        return ""

    def get_flagged_tweets(self, results: list[ClassificationResult]) -> list[ClassificationResult]:
        """
        Filter classification results to only flagged tweets.

        Args:
            results: List of all classification results

        Returns:
            List of flagged tweets only
        """
        return [r for r in results if r.is_flagged and r.risk_score >= self.risk_threshold]

    def get_flagged_users(self, results: list[ClassificationResult]) -> list[str]:
        """
        Get unique user handles from flagged tweets.

        Args:
            results: List of classification results

        Returns:
            List of unique handles to investigate further
        """
        flagged = self.get_flagged_tweets(results)
        return list(set(r.author for r in flagged if r.author))


# Convenience function for simple usage
async def classify_community_tweets(
    tweets: list[dict],
    api_url: str = None,
    api_key: str = None,
    risk_threshold: float = 0.6
) -> dict:
    """
    Classify tweets from a community scan.

    Args:
        tweets: List of tweet dictionaries from community scraper
        api_url: Optional AI API URL
        api_key: Optional API key
        risk_threshold: Minimum risk score to flag

    Returns:
        Dictionary with classification results and flagged users
    """
    classifier = TweetClassifier(
        api_url=api_url,
        api_key=api_key,
        risk_threshold=risk_threshold
    )

    results = await classifier.classify_tweets(tweets)
    flagged_tweets = classifier.get_flagged_tweets(results)
    flagged_users = classifier.get_flagged_users(results)

    return {
        "total_analyzed": len(tweets),
        "total_flagged": len(flagged_tweets),
        "flagged_users": flagged_users,
        "flagged_tweets": [
            {
                "tweet_id": r.tweet_id,
                "author": r.author,
                "text": r.text,
                "risk_score": r.risk_score,
                "risk_categories": r.risk_categories,
                "reasoning": r.risk_reasoning
            }
            for r in flagged_tweets
        ],
        "all_results": [
            {
                "tweet_id": r.tweet_id,
                "author": r.author,
                "is_flagged": r.is_flagged,
                "risk_score": r.risk_score,
                "risk_categories": r.risk_categories
            }
            for r in results
        ],
        "classified_at": datetime.now().isoformat()
    }
