"""Exercise the same three static files that ship in the demo archive."""
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def main():
    url = (Path(__file__).resolve().parents[1] / "index.html").as_uri()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome")
        page = browser.new_page()
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.goto(url)
        page.wait_for_function("document.querySelector('#clock').textContent !== '00:00'")
        page.locator("#playPauseBtn").click()
        expect(page.locator("#runState")).to_have_text("Paused")
        for scenario in ("fog", "cutin", "pedestrian", "clear"):
            button = page.locator(f'[data-scenario="{scenario}"]')
            button.click()
            expect(page.locator(".scenario-tabs .active")).to_have_attribute("data-scenario", scenario)
            expect(page.locator("#autoLiveBtn")).to_have_text("Manual")
        for view in ("sensor", "explain", "real"):
            page.locator(f'[data-view="{view}"]').click()
            expect(page.locator(".view-tabs .active")).to_have_attribute("data-view", view)
        page.locator("#autoLiveBtn").click()
        expect(page.locator("#autoLiveBtn")).to_have_attribute("aria-pressed", "true")
        page.locator("#resetBtn").click()
        expect(page.locator("#runState")).to_have_text("Running")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    main()
