"""
Community Scraper - Scrape tweets from Twitter/X Communities
"""

import asyncio
from datetime import datetime
from playwright.async_api import async_playwright
from .browser import setup_authenticated_page
from .extractors import extract_tweet_data


async def scrape_community(
    community_url: str,
    max_scrolls: int = 10,
    username: str = None,
    password: str = None,
    use_saved_session: bool = True
) -> list[dict]:
    """
    Scrape recent tweets from a Twitter/X Community.

    Args:
        community_url: Full URL to the community (e.g., https://x.com/i/communities/123456)
        max_scrolls: Maximum number of scroll iterations to load more tweets

    Returns:
        List of tweet dictionaries containing tweet data
    """
    tweets = []
    seen_tweet_ids = set()

    async with async_playwright() as p:
        browser, context, page = await setup_authenticated_page(p, username, password, use_saved_session)

        # Navigate to community page
        print(f"[COMMUNITY] Navigating to: {community_url}")

        try:
            await page.goto(community_url, wait_until="domcontentloaded", timeout=30000)
        except Exception as e:
            print(f"[COMMUNITY] Navigation timeout (continuing): {e}")

        await asyncio.sleep(2)

        # Check if community exists
        page_content = await page.content()
        if "This community doesn't exist" in page_content or "Something went wrong" in page_content:
            print(f"[COMMUNITY] Error: Community not found or not accessible")
            await browser.close()
            return []

        print(f"[COMMUNITY] Scraping tweets...")

        # Scroll and collect tweets
        for scroll_count in range(max_scrolls):
            tweet_elements = await page.query_selector_all('article[data-testid="tweet"]')

            for tweet_el in tweet_elements:
                try:
                    tweet_data = await extract_tweet_data(tweet_el)

                    if tweet_data and tweet_data.get("id") not in seen_tweet_ids:
                        seen_tweet_ids.add(tweet_data["id"])
                        tweets.append(tweet_data)

                except Exception:
                    continue

            # Scroll down to load more tweets
            await page.evaluate("window.scrollBy(0, window.innerHeight)")
            await asyncio.sleep(1)

            print(f"  Scroll {scroll_count + 1}/{max_scrolls} - Total tweets: {len(tweets)}")

        await browser.close()

    print(f"[COMMUNITY] Complete. Found {len(tweets)} tweets.")
    return tweets
