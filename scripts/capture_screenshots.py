"""Capture screenshots of the running local app using Playwright.

Usage:
  pip install playwright
  playwright install
  python scripts/capture_screenshots.py

Outputs will be written to `assets/screenshots/`.
"""
import os
from playwright.sync_api import sync_playwright


OUT_DIR = os.path.join("assets", "screenshots")
os.makedirs(OUT_DIR, exist_ok=True)


def run():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1200, "height": 900})
        page.goto("http://127.0.0.1:8000")
        page.screenshot(path=os.path.join(OUT_DIR, "home.png"), full_page=True)
        # Open backstage toggle
        try:
            page.click("#toggle-backstage-btn")
            page.wait_for_timeout(500)
            page.screenshot(path=os.path.join(OUT_DIR, "backstage.png"))
        except Exception:
            pass
        browser.close()


if __name__ == "__main__":
    run()
