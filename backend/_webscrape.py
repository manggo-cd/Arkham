"""
Twitter/X Profile Scraper using Playwright
Scrapes a user's tweets, replies, and other content given their handle.
Supports authentication for full access to profiles.
"""

import asyncio
import os
from pathlib import Path
from playwright.async_api import async_playwright
import json
from datetime import datetime

# Path to store browser session cookies
SESSION_FILE = Path(__file__).parent / ".twitter_session.json"


async def create_optimized_browser(playwright):
    """
    Create an optimized headless browser instance for fast scraping.
    """
    browser = await playwright.chromium.launch(
        headless=True,
        args=[
            '--disable-gpu',
            '--disable-dev-shm-usage',
            '--disable-setuid-sandbox',
            '--no-sandbox',
            '--disable-extensions',
        ]
    )

    context = await browser.new_context(
        viewport={"width": 1280, "height": 800},
        user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        # Block images and media for faster loading
        bypass_csp=True,
    )

    # Block unnecessary resources for speed
    await context.route("**/*.{png,jpg,jpeg,gif,svg,ico,woff,woff2}", lambda route: route.abort())
    await context.route("**/analytics**", lambda route: route.abort())

    return browser, context


async def login_to_twitter(page, username: str, password: str) -> bool:
    """
    Log in to Twitter/X with provided credentials.
    """
    print("Logging in to Twitter/X...")

    try:
        await page.goto("https://x.com/i/flow/login", wait_until="domcontentloaded", timeout=30000)
        await asyncio.sleep(2)

        # Enter username/email
        username_input = await page.wait_for_selector('input[autocomplete="username"]', timeout=10000)
        await username_input.fill(username)

        next_button = await page.query_selector('text="Next"')
        if next_button:
            await next_button.click()
        await asyncio.sleep(1.5)

        # Check for phone/username verification
        phone_input = await page.query_selector('input[data-testid="ocfEnterTextTextInput"]')
        if phone_input:
            phone_or_user = os.environ.get("TWITTER_PHONE", "")
            if not phone_or_user:
                phone_or_user = input("  Enter your phone number or username for verification: ").strip()
            await phone_input.fill(phone_or_user)
            verify_next = await page.query_selector('text="Next"')
            if verify_next:
                await verify_next.click()
            await asyncio.sleep(1.5)

        # Enter password
        password_input = await page.wait_for_selector('input[name="password"]', timeout=10000)
        await password_input.fill(password)

        login_button = await page.query_selector('text="Log in"')
        if login_button:
            await login_button.click()

        await asyncio.sleep(3)

        home_indicator = await page.query_selector('[data-testid="primaryColumn"]')
        if home_indicator:
            print("  Login successful!")
            return True

        print("  Login may have succeeded, continuing...")
        return True

    except Exception as e:
        print(f"  Login failed with error: {e}")
        return False


async def save_session(context) -> None:
    """Save browser session cookies to file for future use."""
    cookies = await context.cookies()
    with open(SESSION_FILE, "w") as f:
        json.dump(cookies, f)
    print(f"Session saved to {SESSION_FILE}")


async def load_session(context) -> bool:
    """Load browser session cookies from file."""
    if SESSION_FILE.exists():
        try:
            with open(SESSION_FILE, "r") as f:
                cookies = json.load(f)
            await context.add_cookies(cookies)
            print("Loaded saved session")
            return True
        except Exception as e:
            print(f"Failed to load session: {e}")
    return False


async def check_logged_in(page) -> bool:
    """Check if user is currently logged in."""
    try:
        await page.goto("https://x.com/home", wait_until="domcontentloaded", timeout=15000)
        await asyncio.sleep(1.5)

        if "login" in page.url.lower():
            return False

        timeline = await page.query_selector('[data-testid="primaryColumn"]')
        return timeline is not None
    except Exception:
        return False


# =============================================================================
# STEP 1: Community Scraper - Get recent tweets from a community
# =============================================================================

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
        browser, context = await create_optimized_browser(p)
        page = await context.new_page()

        # Try to use saved session first
        session_loaded = False
        if use_saved_session:
            session_loaded = await load_session(context)
            if session_loaded:
                is_logged_in = await check_logged_in(page)
                if not is_logged_in:
                    print("Saved session expired, need to login again")
                    session_loaded = False

        # Login if we have credentials and no valid session
        if not session_loaded and username and password:
            login_success = await login_to_twitter(page, username, password)
            if login_success:
                await save_session(context)

        # Navigate to community page
        print(f"[COMMUNITY] Navigating to: {community_url}")

        try:
            await page.goto(community_url, wait_until="domcontentloaded", timeout=30000)
        except Exception as e:
            print(f"Navigation timeout (continuing): {e}")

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


# =============================================================================
# STEP 2: AI Classification (TODO - placeholder)
# =============================================================================

def classify_tweets_for_risk(tweets: list[dict]) -> list[dict]:
    """
    AI classification layer to identify risky/suspicious tweets.

    TODO: Implement AI analysis using Claude API or similar.

    Args:
        tweets: List of tweet dictionaries from community scrape

    Returns:
        List of tweets flagged as risky, with risk scores and reasons
    """
    # PLACEHOLDER - This will be replaced with actual AI classification
    # For now, returns empty list (no tweets flagged)
    flagged_tweets = []

    # Example of what this will return when implemented:
    # flagged_tweets = [
    #     {
    #         **tweet,
    #         "risk_score": 0.85,
    #         "risk_reasons": ["violent language", "threat indicators"],
    #         "flagged": True
    #     }
    #     for tweet in tweets
    #     if ai_model.classify(tweet.text).risk_score > threshold
    # ]

    return flagged_tweets


def get_flagged_users(flagged_tweets: list[dict]) -> list[str]:
    """
    Extract unique user handles from flagged tweets.

    Args:
        flagged_tweets: List of tweets that were flagged as risky

    Returns:
        List of unique Twitter handles to investigate further
    """
    flagged_handles = list(set(tweet["author"] for tweet in flagged_tweets if tweet.get("author")))
    return flagged_handles


# =============================================================================
# STEP 3: Deep User Scraping - Get complete history of flagged users
# =============================================================================

async def scrape_flagged_user_history(
    handle: str,
    max_scrolls: int = 20,
    username: str = None,
    password: str = None,
    use_saved_session: bool = True
) -> dict:
    """
    Scrape complete Twitter history for a flagged/suspicious user.
    This includes their tweets, replies, and profile info.

    Args:
        handle: Twitter handle (without @)
        max_scrolls: Maximum scroll iterations (default higher for thorough scraping)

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
        browser, context = await create_optimized_browser(p)
        page = await context.new_page()

        # Session handling
        session_loaded = False
        if use_saved_session:
            session_loaded = await load_session(context)
            if session_loaded:
                is_logged_in = await check_logged_in(page)
                if not is_logged_in:
                    session_loaded = False

        if not session_loaded and username and password:
            login_success = await login_to_twitter(page, username, password)
            if login_success:
                await save_session(context)

        # Navigate to user's profile
        url = f"https://x.com/{handle}"
        print(f"[FLAGGED USER] Scraping @{handle}...")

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
        print(f"[FLAGGED USER] Scraping tweets...")
        tweets, seen_tweet_ids = await scrape_tab_tweets(page, handle, max_scrolls, seen_tweet_ids)
        profile_data["tweets"] = tweets

        # Scrape replies tab
        print(f"[FLAGGED USER] Scraping replies...")
        try:
            await page.goto(f"https://x.com/{handle}/with_replies", wait_until="domcontentloaded", timeout=30000)
        except Exception:
            pass
        await asyncio.sleep(1.5)

        replies, seen_tweet_ids = await scrape_tab_tweets(page, handle, max_scrolls, seen_tweet_ids)
        profile_data["replies"] = replies

        await browser.close()

    # Calculate summary stats
    profile_data["summary"] = {
        "total_tweets_scraped": len(profile_data["tweets"]),
        "total_replies_scraped": len(profile_data["replies"]),
        "total_content": len(profile_data["tweets"]) + len(profile_data["replies"])
    }

    print(f"[FLAGGED USER] Complete. Scraped {profile_data['summary']['total_content']} items from @{handle}")

    return profile_data


async def scrape_multiple_flagged_users(handles: list[str], max_scrolls: int = 15) -> dict:
    """
    Scrape complete history for multiple flagged users.

    Args:
        handles: List of Twitter handles to investigate
        max_scrolls: Max scrolls per user

    Returns:
        Dictionary mapping handles to their profile data
    """
    results = {}

    for handle in handles:
        print(f"\n[BATCH] Processing {len(results) + 1}/{len(handles)}: @{handle}")
        profile_data = await scrape_flagged_user_history(handle, max_scrolls)
        results[handle] = profile_data

        # Small delay between users to avoid rate limiting
        await asyncio.sleep(1)

    return results


# =============================================================================
# Helper Functions
# =============================================================================

async def extract_tweet_data(tweet_el) -> dict | None:
    """Extract data from a tweet element."""
    try:
        # Get tweet text
        text_el = await tweet_el.query_selector('div[data-testid="tweetText"]')
        text = await text_el.inner_text() if text_el else ""

        # Get tweet time/link (contains tweet ID)
        time_el = await tweet_el.query_selector('time')
        timestamp = ""
        tweet_id = ""
        tweet_url = ""

        if time_el:
            timestamp = await time_el.get_attribute("datetime") or ""
            parent_link = await time_el.evaluate('el => el.closest("a")?.href')
            if parent_link:
                tweet_url = parent_link
                parts = parent_link.split("/")
                if "status" in parts:
                    tweet_id = parts[parts.index("status") + 1]

        if not tweet_id:
            tweet_id = str(hash(text))[:12]

        # Get author handle and display name
        author_handle = ""
        author_name = ""
        profile_url = ""

        user_name_div = await tweet_el.query_selector('div[data-testid="User-Name"]')
        if user_name_div:
            author_link = await user_name_div.query_selector('a[href^="/"]')
            if author_link:
                href = await author_link.get_attribute("href")
                author_handle = href.strip("/").split("/")[0] if href else ""
                profile_url = f"https://x.com/{author_handle}"

            name_spans = await user_name_div.query_selector_all('span')
            for span in name_spans:
                span_text = await span.inner_text()
                if span_text and not span_text.startswith("@") and span_text.strip():
                    author_name = span_text.strip()
                    break

        # Get engagement metrics
        metrics = {}

        reply_btn = await tweet_el.query_selector('button[data-testid="reply"]')
        if reply_btn:
            reply_count = await reply_btn.inner_text()
            metrics["replies"] = reply_count.strip() or "0"

        retweet_btn = await tweet_el.query_selector('button[data-testid="retweet"]')
        if retweet_btn:
            retweet_count = await retweet_btn.inner_text()
            metrics["retweets"] = retweet_count.strip() or "0"

        like_btn = await tweet_el.query_selector('button[data-testid="like"]')
        if like_btn:
            like_count = await like_btn.inner_text()
            metrics["likes"] = like_count.strip() or "0"

        return {
            "id": tweet_id,
            "text": text,
            "author": author_handle,
            "author_name": author_name,
            "profile_url": profile_url,
            "tweet_url": tweet_url,
            "timestamp": timestamp,
            "metrics": metrics,
            "scraped_at": datetime.now().isoformat()
        }

    except Exception:
        return None


async def extract_profile_info(page, handle: str) -> dict:
    """Extract profile information from a user's Twitter page."""
    profile_info = {
        "handle": handle,
        "display_name": "",
        "bio": "",
        "location": "",
        "website": "",
        "join_date": "",
        "following_count": "",
        "followers_count": "",
        "profile_url": f"https://x.com/{handle}"
    }

    try:
        name_el = await page.query_selector('[data-testid="UserName"] span')
        if name_el:
            profile_info["display_name"] = await name_el.inner_text()

        bio_el = await page.query_selector('[data-testid="UserDescription"]')
        if bio_el:
            profile_info["bio"] = await bio_el.inner_text()

        location_el = await page.query_selector('[data-testid="UserLocation"]')
        if location_el:
            profile_info["location"] = await location_el.inner_text()

        website_el = await page.query_selector('[data-testid="UserUrl"] a')
        if website_el:
            profile_info["website"] = await website_el.get_attribute("href") or ""

        join_el = await page.query_selector('[data-testid="UserJoinDate"]')
        if join_el:
            profile_info["join_date"] = await join_el.inner_text()

        following_el = await page.query_selector(f'a[href="/{handle}/following"] span')
        if following_el:
            profile_info["following_count"] = await following_el.inner_text()

        followers_el = await page.query_selector(f'a[href="/{handle}/verified_followers"] span, a[href="/{handle}/followers"] span')
        if followers_el:
            profile_info["followers_count"] = await followers_el.inner_text()

    except Exception as e:
        print(f"Error extracting profile info: {e}")

    return profile_info


async def scrape_tab_tweets(page, handle: str, max_scrolls: int, seen_ids: set) -> tuple[list, set]:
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
