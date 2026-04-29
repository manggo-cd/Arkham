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


async def login_to_twitter(page, username: str, password: str) -> bool:
    """
    Log in to Twitter/X with provided credentials.

    Args:
        page: Playwright page object
        username: Twitter username or email
        password: Twitter password

    Returns:
        True if login successful, False otherwise
    """
    print("Logging in to Twitter/X...")

    try:
        # Navigate to login page
        await page.goto("https://x.com/i/flow/login", wait_until="networkidle", timeout=30000)
        await asyncio.sleep(2)

        # Enter username/email
        print("  Entering username...")
        username_input = await page.wait_for_selector('input[autocomplete="username"]', timeout=10000)
        await username_input.fill(username)
        await asyncio.sleep(0.5)

        # Click next button
        next_button = await page.query_selector('text="Next"')
        if next_button:
            await next_button.click()
        await asyncio.sleep(2)

        # Check if Twitter asks for phone/username verification (unusual activity check)
        phone_input = await page.query_selector('input[data-testid="ocfEnterTextTextInput"]')
        if phone_input:
            print("  Twitter is asking for additional verification (phone or username)...")
            # If TWITTER_PHONE is set, use it; otherwise prompt
            phone_or_user = os.environ.get("TWITTER_PHONE", "")
            if not phone_or_user:
                phone_or_user = input("  Enter your phone number or username for verification: ").strip()
            await phone_input.fill(phone_or_user)
            verify_next = await page.query_selector('text="Next"')
            if verify_next:
                await verify_next.click()
            await asyncio.sleep(2)

        # Enter password
        print("  Entering password...")
        password_input = await page.wait_for_selector('input[name="password"]', timeout=10000)
        await password_input.fill(password)
        await asyncio.sleep(0.5)

        # Click login button
        login_button = await page.query_selector('text="Log in"')
        if login_button:
            await login_button.click()

        # Wait for navigation to complete
        await asyncio.sleep(5)

        # Check if login was successful by looking for home timeline elements
        home_indicator = await page.query_selector('[data-testid="primaryColumn"]')
        if home_indicator:
            print("  Login successful!")
            return True
        else:
            # Check for error messages
            error = await page.query_selector('text="Wrong password"')
            if error:
                print("  Error: Wrong password")
                return False

            error = await page.query_selector('text="Sorry, we could not find your account"')
            if error:
                print("  Error: Account not found")
                return False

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
        # Navigate to home to check login status
        await page.goto("https://x.com/home", wait_until="domcontentloaded", timeout=15000)
        await asyncio.sleep(2)

        # If we're redirected to login page, we're not logged in
        if "login" in page.url.lower():
            return False

        # Check for home timeline elements
        timeline = await page.query_selector('[data-testid="primaryColumn"]')
        return timeline is not None
    except Exception:
        return False


async def scrape_twitter_profile(
    handle: str,
    max_scrolls: int = 10,
    username: str = None,
    password: str = None,
    use_saved_session: bool = True
) -> list[dict]:
    """
    Scrape tweets from a Twitter/X user's profile.

    Args:
        handle: Twitter handle (without @)
        max_scrolls: Maximum number of scroll iterations to load more tweets
        username: Twitter username/email for login
        password: Twitter password for login
        use_saved_session: Whether to try loading a saved session first

    Returns:
        List of tweet dictionaries containing tweet data
    """
    tweets = []
    seen_tweet_ids = set()

    async with async_playwright() as p:
        # Launch browser (set headless=False to see the browser)
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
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
            else:
                print("Warning: Login failed, continuing without authentication")

        # Navigate to user's profile
        url = f"https://x.com/{handle}"
        print(f"Navigating to {url}...")

        try:
            await page.goto(url, wait_until="networkidle", timeout=30000)
        except Exception as e:
            print(f"Initial navigation timeout (expected): {e}")

        # Wait for tweets to load
        print("Waiting for tweets to load...")
        await asyncio.sleep(3)

        # Check if profile exists
        if await page.query_selector('text="This account doesn\'t exist"'):
            print(f"Error: Account @{handle} does not exist")
            await browser.close()
            return []

        # Check if account is suspended
        if await page.query_selector('text="Account suspended"'):
            print(f"Error: Account @{handle} is suspended")
            await browser.close()
            return []

        # Check if account is private and we can't see it
        if await page.query_selector('text="These Tweets are protected"'):
            print(f"Error: Account @{handle} is private")
            await browser.close()
            return []

        # Scroll and collect tweets
        print(f"Scraping tweets from @{handle}...")

        for scroll_count in range(max_scrolls):
            # Find all tweet articles on the page
            tweet_elements = await page.query_selector_all('article[data-testid="tweet"]')

            for tweet_el in tweet_elements:
                try:
                    tweet_data = await extract_tweet_data(tweet_el, handle)

                    if tweet_data and tweet_data.get("id") not in seen_tweet_ids:
                        seen_tweet_ids.add(tweet_data["id"])
                        tweets.append(tweet_data)
                        print(f"  Found tweet #{len(tweets)}: {tweet_data['text'][:50]}...")

                except Exception as e:
                    continue

            # Scroll down to load more tweets
            await page.evaluate("window.scrollBy(0, window.innerHeight)")
            await asyncio.sleep(1.5)

            print(f"  Scroll {scroll_count + 1}/{max_scrolls} - Total tweets: {len(tweets)}")

        await browser.close()

    return tweets


async def extract_tweet_data(tweet_el, target_handle: str) -> dict | None:
    """
    Extract data from a tweet element.

    Args:
        tweet_el: Playwright element handle for the tweet
        target_handle: The handle we're scraping

    Returns:
        Dictionary with tweet data or None if extraction fails
    """
    try:
        # Get tweet text
        text_el = await tweet_el.query_selector('div[data-testid="tweetText"]')
        text = await text_el.inner_text() if text_el else ""

        # Get tweet time/link (contains tweet ID)
        time_el = await tweet_el.query_selector('time')
        timestamp = ""
        tweet_id = ""

        if time_el:
            timestamp = await time_el.get_attribute("datetime") or ""
            parent_link = await time_el.evaluate('el => el.closest("a")?.href')
            if parent_link:
                # Extract tweet ID from URL like https://x.com/user/status/123456789
                parts = parent_link.split("/")
                if "status" in parts:
                    tweet_id = parts[parts.index("status") + 1]

        if not tweet_id:
            # Generate a pseudo-ID from text hash if no real ID found
            tweet_id = str(hash(text))[:12]

        # Get author handle
        author_el = await tweet_el.query_selector('div[data-testid="User-Name"] a[href^="/"]')
        author_handle = ""
        if author_el:
            href = await author_el.get_attribute("href")
            author_handle = href.strip("/") if href else ""

        # Determine tweet type
        tweet_type = "tweet"
        if author_handle.lower() != target_handle.lower():
            tweet_type = "retweet"

        # Check if it's a reply
        reply_indicator = await tweet_el.query_selector('text="Replying to"')
        if reply_indicator:
            tweet_type = "reply"

        # Get engagement metrics
        metrics = {}

        # Replies count
        reply_btn = await tweet_el.query_selector('button[data-testid="reply"]')
        if reply_btn:
            reply_count = await reply_btn.inner_text()
            metrics["replies"] = reply_count.strip() or "0"

        # Retweets count
        retweet_btn = await tweet_el.query_selector('button[data-testid="retweet"]')
        if retweet_btn:
            retweet_count = await retweet_btn.inner_text()
            metrics["retweets"] = retweet_count.strip() or "0"

        # Likes count
        like_btn = await tweet_el.query_selector('button[data-testid="like"]')
        if like_btn:
            like_count = await like_btn.inner_text()
            metrics["likes"] = like_count.strip() or "0"

        # Views count
        views_el = await tweet_el.query_selector('a[href$="/analytics"]')
        if views_el:
            views_count = await views_el.inner_text()
            metrics["views"] = views_count.strip() or "0"

        return {
            "id": tweet_id,
            "text": text,
            "author": author_handle,
            "timestamp": timestamp,
            "type": tweet_type,
            "metrics": metrics,
            "scraped_at": datetime.now().isoformat()
        }

    except Exception as e:
        return None


def print_tweets(tweets: list[dict]) -> None:
    """
    Pretty print the scraped tweets to console.
    """
    print("\n" + "=" * 80)
    print(f"SCRAPED TWEETS ({len(tweets)} total)")
    print("=" * 80 + "\n")

    for i, tweet in enumerate(tweets, 1):
        print(f"[{i}] @{tweet['author']} - {tweet['type'].upper()}")
        print(f"    Time: {tweet['timestamp']}")
        print(f"    Text: {tweet['text']}")
        print(f"    Metrics: {tweet['metrics']}")
        print(f"    Tweet ID: {tweet['id']}")
        print("-" * 80)

    print(f"\nTotal tweets scraped: {len(tweets)}")


async def main():
    """
    Main entry point for the scraper.
    """
    print("=" * 60)
    print("Twitter/X Profile Scraper")
    print("=" * 60)

    # Get credentials from environment variables or prompt
    username = os.environ.get("TWITTER_USERNAME", "")
    password = os.environ.get("TWITTER_PASSWORD", "")

    if not username or not password:
        print("\nNo credentials found in environment variables.")
        print("You can set TWITTER_USERNAME and TWITTER_PASSWORD,")
        print("or enter them now (leave blank to skip login):\n")

        if not username:
            username = input("Twitter username/email: ").strip()
        if username and not password:
            password = input("Twitter password: ").strip()

    # Get Twitter handle to scrape
    handle = input("\nEnter Twitter/X handle to scrape (without @): ").strip()

    if not handle:
        print("Error: Please provide a valid handle")
        return

    # Remove @ if user included it
    handle = handle.lstrip("@")

    # Get number of scrolls
    try:
        max_scrolls = int(input("Enter max scrolls (default 10): ").strip() or "10")
    except ValueError:
        max_scrolls = 10

    print(f"\nStarting scrape for @{handle}...")

    # Scrape tweets
    tweets = await scrape_twitter_profile(
        handle=handle,
        max_scrolls=max_scrolls,
        username=username if username else None,
        password=password if password else None
    )

    # Store in array (already done) and print
    print_tweets(tweets)

    # Optionally save to JSON file
    save_option = input("\nSave to JSON file? (y/n): ").strip().lower()
    if save_option == "y":
        filename = f"{handle}_tweets_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(tweets, f, indent=2, ensure_ascii=False)
        print(f"Saved to {filename}")

    return tweets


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
        username: Twitter username/email for login
        password: Twitter password for login
        use_saved_session: Whether to try loading a saved session first

    Returns:
        List of tweet dictionaries containing tweet data
    """
    tweets = []
    seen_tweet_ids = set()

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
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
            else:
                print("Warning: Login failed, continuing without authentication")

        # Navigate to community page
        print(f"Navigating to community: {community_url}...")

        try:
            await page.goto(community_url, wait_until="networkidle", timeout=30000)
        except Exception as e:
            print(f"Initial navigation timeout (expected): {e}")

        # Wait for content to load
        print("Waiting for community tweets to load...")
        await asyncio.sleep(3)

        # Check if community exists / is accessible
        page_content = await page.content()
        if "This community doesn't exist" in page_content or "Something went wrong" in page_content:
            print(f"Error: Community not found or not accessible")
            await browser.close()
            return []

        # Try to get community name
        community_name = "Unknown Community"
        try:
            name_el = await page.query_selector('h1, [data-testid="primaryColumn"] span')
            if name_el:
                community_name = await name_el.inner_text()
        except Exception:
            pass

        print(f"Scraping tweets from community: {community_name}...")

        # Scroll and collect tweets
        for scroll_count in range(max_scrolls):
            # Find all tweet articles on the page
            tweet_elements = await page.query_selector_all('article[data-testid="tweet"]')

            for tweet_el in tweet_elements:
                try:
                    tweet_data = await extract_community_tweet_data(tweet_el)

                    if tweet_data and tweet_data.get("id") not in seen_tweet_ids:
                        seen_tweet_ids.add(tweet_data["id"])
                        tweets.append(tweet_data)
                        print(f"  Found tweet #{len(tweets)} by @{tweet_data['author']}: {tweet_data['text'][:50]}...")

                except Exception as e:
                    continue

            # Scroll down to load more tweets
            await page.evaluate("window.scrollBy(0, window.innerHeight)")
            await asyncio.sleep(1.5)

            print(f"  Scroll {scroll_count + 1}/{max_scrolls} - Total tweets: {len(tweets)}")

        await browser.close()

    return tweets


async def extract_community_tweet_data(tweet_el) -> dict | None:
    """
    Extract data from a community tweet element.

    Args:
        tweet_el: Playwright element handle for the tweet

    Returns:
        Dictionary with tweet data or None if extraction fails
    """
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

        # Try to get author info from User-Name div
        user_name_div = await tweet_el.query_selector('div[data-testid="User-Name"]')
        if user_name_div:
            # Get handle from link
            author_link = await user_name_div.query_selector('a[href^="/"]')
            if author_link:
                href = await author_link.get_attribute("href")
                author_handle = href.strip("/").split("/")[0] if href else ""
                profile_url = f"https://x.com/{author_handle}"

            # Get display name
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

        views_el = await tweet_el.query_selector('a[href$="/analytics"]')
        if views_el:
            views_count = await views_el.inner_text()
            metrics["views"] = views_count.strip() or "0"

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

    except Exception as e:
        return None


if __name__ == "__main__":
    asyncio.run(main())
