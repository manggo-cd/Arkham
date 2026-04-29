"""
Data extractors for Twitter/X page elements.
Handles extracting tweet data, profile info, etc. from Playwright elements.
"""

from datetime import datetime


async def extract_tweet_data(tweet_el) -> dict | None:
    """
    Extract data from a tweet element.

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
    """
    Extract profile information from a user's Twitter page.

    Args:
        page: Playwright page object
        handle: Twitter handle

    Returns:
        Dictionary with profile information
    """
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
        print(f"[EXTRACTOR] Error extracting profile info: {e}")

    return profile_info
