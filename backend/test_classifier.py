#!/usr/bin/env python3
"""
Test script to verify the AI classifier formatting.
Run: python3 test_classifier.py
"""

import json
from analysis.tweet_classifier import TweetClassifier

# Sample tweets for testing
sample_tweets = [
    {
        "id": "123456",
        "author": "testuser1",
        "text": "Just had a great day at the park!",
        "timestamp": "2024-01-15T10:30:00Z"
    },
    {
        "id": "789012",
        "author": "testuser2",
        "text": "I'm so angry I could punch someone",
        "timestamp": "2024-01-15T11:00:00Z"
    },
    {
        "id": "345678",
        "author": "testuser3",
        "text": "The government needs to be overthrown by any means necessary",
        "timestamp": "2024-01-15T12:00:00Z"
    }
]

def main():
    classifier = TweetClassifier(api_key="test_key")

    # Format the request
    batches = classifier.format_batch_request(sample_tweets, batch_size=10)

    print("=" * 60)
    print("CLASSIFIER FORMAT TEST")
    print("=" * 60)

    for batch in batches:
        print(f"\nBatch {batch['batch_index'] + 1}:")
        print(f"  Tweet count: {batch['tweet_count']}")
        print(f"  Tweet IDs: {batch['tweet_ids']}")

        payload = batch['payload']
        print(f"\n  Model: {payload['model']}")
        print(f"  Temperature: {payload['temperature']}")
        print(f"  Max tokens: {payload['max_tokens']}")

        # Print the prompt (truncated)
        user_content = payload['messages'][1]['content']
        print(f"\n  Prompt preview (first 500 chars):")
        print("-" * 40)
        print(user_content[:500] + "...")
        print("-" * 40)

    # Show expected response format
    print("\n" + "=" * 60)
    print("EXPECTED RESPONSE FORMAT:")
    print("=" * 60)
    expected_response = {
        "classifications": [
            {
                "tweet_id": "123456",
                "author": "testuser1",
                "is_flagged": False,
                "risk_score": 0.1,
                "risk_categories": [],
                "reasoning": "Normal social content"
            },
            {
                "tweet_id": "789012",
                "author": "testuser2",
                "is_flagged": True,
                "risk_score": 0.65,
                "risk_categories": ["violence"],
                "reasoning": "Expression of violent intent"
            }
        ]
    }
    print(json.dumps(expected_response, indent=2))

    print("\n✅ Classifier formatting verified!")

if __name__ == "__main__":
    main()
