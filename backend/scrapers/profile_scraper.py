"""
Profile Scraper - Deep scrape individual Twitter/X user profiles
"""

import asyncio
from datetime import datetime
from playwright.async_api import async_playwright
from .browser import setup_authenticated_page
from .extractors import extract_tweet_data, extract_profile_info


async def scrape_user_profile(
    handle: str,
    max_scrolls: int = 20,
    username: str = None,
    password: str = None,
    use_saved_session: bool = True
) -> dict:
    """
    Scrape complete Twitter history for a user.
    This includes their tweets, replies, and profile info.

    Args:
        handle: Twitter handle (without @)
        max_scrolls: Maximum scroll iterations

    Returns:
        Dictionary containing profile info and categorized tweets
    """
    profile_data = {
        "handle": handle,
        "profile_info": {},
        "tweets": [],
        "replies": [],
        "scraped_at": datetime.now().isoformat()
    }

    seen_tweet_ids = set()

    async with async_playwright() as p:
        browser, context, page = await setup_authenticated_page(p, username, password, use_saved_session)

        # Navigate to user's profile
        url = f"https://x.com/{handle}"
        print(f"[PROFILE] Scraping @{handle}...")

        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=30000)
        except Exception:
            pass

        await asyncio.sleep(2)

        # Check if profile exists
        if await page.query_selector('text="This account doesn\'t exist"'):
            await browser.close()
            return {"error": f"Account @{handle} does not exist"}

        if await page.query_selector('text="Account suspended"'):
            await browser.close()
            return {"error": f"Account @{handle} is suspended"}

        if await page.query_selector('text="These Tweets are protected"'):
            await browser.close()
            return {"error": f"Account @{handle} is private"}

        # Extract profile information
        profile_data["profile_info"] = await extract_profile_info(page, handle)

        # Scrape main tweets tab
        print(f"[PROFILE] Scraping tweets...")
        tweets, seen_tweet_ids = await _scrape_tab_tweets(page, handle, max_scrolls, seen_tweet_ids)
        profile_data["tweets"] = tweets

        # Scrape replies tab
        print(f"[PROFILE] Scraping replies...")
        try:
            await page.goto(f"https://x.com/{handle}/with_replies", wait_until="domcontentloaded", timeout=30000)
        except Exception:
            pass
        await asyncio.sleep(1.5)

        replies, seen_tweet_ids = await _scrape_tab_tweets(page, handle, max_scrolls, seen_tweet_ids)
        profile_data["replies"] = replies

        await browser.close()

    # Calculate summary stats
    profile_data["summary"] = {
        "total_tweets_scraped": len(profile_data["tweets"]),
        "total_replies_scraped": len(profile_data["replies"]),
        "total_content": len(profile_data["tweets"]) + len(profile_data["replies"])
    }

    print(f"[PROFILE] Complete. Scraped {profile_data['summary']['total_content']} items from @{handle}")

    return profile_data


async def scrape_multiple_users(handles: list[str], max_scrolls: int = 15) -> dict:
    """
    Scrape complete history for multiple users.

    Args:
        handles: List of Twitter handles to investigate
        max_scrolls: Max scrolls per user

    Returns:
        Dictionary mapping handles to their profile data
    """
    results = {}

    for handle in handles:
        print(f"\n[BATCH] Processing {len(results) + 1}/{len(handles)}: @{handle}")
        profile_data = await scrape_user_profile(handle, max_scrolls)
        results[handle] = profile_data

        # Small delay between users to avoid rate limiting
        await asyncio.sleep(1)

    return results


async def _scrape_tab_tweets(page, handle: str, max_scrolls: int, seen_ids: set) -> tuple[list, set]:
    """Scrape tweets from the current tab (tweets or replies)."""
    tweets = []

    for scroll_count in range(max_scrolls):
        tweet_elements = await page.query_selector_all('article[data-testid="tweet"]')

        for tweet_el in tweet_elements:
            try:
                tweet_data = await extract_tweet_data(tweet_el)

                if tweet_data and tweet_data.get("id") not in seen_ids:
                    seen_ids.add(tweet_data["id"])
                    tweet_data["is_own_tweet"] = tweet_data.get("author", "").lower() == handle.lower()
                    tweets.append(tweet_data)

            except Exception:
                continue

        await page.evaluate("window.scrollBy(0, window.innerHeight)")
        await asyncio.sleep(1)

        print(f"    Scroll {scroll_count + 1}/{max_scrolls} - Found {len(tweets)} items")

    return tweets, seen_ids
