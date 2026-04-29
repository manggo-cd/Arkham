"""
Browser utilities for Playwright-based scraping.
Handles browser creation, session management, and authentication.
"""

import asyncio
import json
from pathlib import Path
from playwright.async_api import async_playwright
import os

# Path to store browser session cookies
SESSION_FILE = Path(__file__).parent.parent / ".twitter_session.json"


async def create_optimized_browser(playwright):
    """
    Create an optimized headless browser instance for fast scraping.

    Returns:
        Tuple of (browser, context)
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
        bypass_csp=True,
    )

    # Block unnecessary resources for speed
    await context.route("**/*.{png,jpg,jpeg,gif,svg,ico,woff,woff2}", lambda route: route.abort())
    await context.route("**/analytics**", lambda route: route.abort())

    return browser, context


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
    print("[AUTH] Logging in to Twitter/X...")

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
            print("[AUTH] Login successful!")
            return True

        print("[AUTH] Login may have succeeded, continuing...")
        return True

    except Exception as e:
        print(f"[AUTH] Login failed with error: {e}")
        return False


async def save_session(context) -> None:
    """Save browser session cookies to file for future use."""
    cookies = await context.cookies()
    with open(SESSION_FILE, "w") as f:
        json.dump(cookies, f)
    print(f"[AUTH] Session saved")


async def load_session(context) -> bool:
    """Load browser session cookies from file."""
    if SESSION_FILE.exists():
        try:
            with open(SESSION_FILE, "r") as f:
                cookies = json.load(f)
            await context.add_cookies(cookies)
            print("[AUTH] Loaded saved session")
            return True
        except Exception as e:
            print(f"[AUTH] Failed to load session: {e}")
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


async def setup_authenticated_page(playwright, username: str = None, password: str = None, use_saved_session: bool = True):
    """
    Create a browser and page with authentication handled.

    Returns:
        Tuple of (browser, context, page)
    """
    browser, context = await create_optimized_browser(playwright)
    page = await context.new_page()

    # Try to use saved session first
    session_loaded = False
    if use_saved_session:
        session_loaded = await load_session(context)
        if session_loaded:
            is_logged_in = await check_logged_in(page)
            if not is_logged_in:
                print("[AUTH] Saved session expired")
                session_loaded = False

    # Login if we have credentials and no valid session
    if not session_loaded and username and password:
        login_success = await login_to_twitter(page, username, password)
        if login_success:
            await save_session(context)

    return browser, context, page
