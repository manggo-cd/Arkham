"""
Configuration management for Arkham.
"""

import os
from dataclasses import dataclass
from typing import Optional


@dataclass
class Config:
    """Application configuration."""

    # AI API Configuration
    ai_api_url: str = ""
    ai_api_key: str = ""
    ai_model: str = "gpt-4o-mini"

    # Risk Assessment
    risk_threshold: float = 0.6

    # Scraping defaults
    default_max_scrolls: int = 5
    profile_max_scrolls: int = 20

    # Twitter Auth (optional)
    twitter_username: Optional[str] = None
    twitter_password: Optional[str] = None

    @classmethod
    def from_env(cls) -> "Config":
        """Load configuration from environment variables."""
        return cls(
            ai_api_url=os.environ.get("AI_API_URL", "https://api.openai.com/v1/chat/completions"),
            ai_api_key=os.environ.get("AI_API_KEY", ""),
            ai_model=os.environ.get("AI_MODEL", "gpt-4o-mini"),
            risk_threshold=float(os.environ.get("RISK_THRESHOLD", "0.6")),
            default_max_scrolls=int(os.environ.get("DEFAULT_MAX_SCROLLS", "5")),
            profile_max_scrolls=int(os.environ.get("PROFILE_MAX_SCROLLS", "20")),
            twitter_username=os.environ.get("TWITTER_USERNAME"),
            twitter_password=os.environ.get("TWITTER_PASSWORD"),
        )

    def is_ai_configured(self) -> bool:
        """Check if AI API is properly configured."""
        return bool(self.ai_api_key and self.ai_api_url)
