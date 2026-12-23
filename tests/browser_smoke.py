"""Optional live browser workflow. Run from the project root with python -m tests.browser_smoke."""

import logging
import os
import re
import secrets
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

from docx import Document
from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server

from app import create_app
from models import db


def exercise(page, base, folder):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on(
        "response",
        lambda res: errors.append(f"{res.status} {res.url}") if res.status >= 400 else None,
    )
    page.set_default_timeout(15000)

    def click(selector):
        page.locator(selector).first.click()

    def fill(name, value):
        page.locator(f'[name="{name}"]').first.fill(value)

    def saved():
        expect(page.locator("#status")).to_have_text("Saved", timeout=10000)

    def responsive():
        for width in [390, 1400]:
            page.set_viewport_size({"width": width, "height": 900})
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), (
                page.url
            )

    page.goto(base)
    click(".switch a")
    fill("name", "Test User")
    fill("email", "test@example.org")
    fill("password", secrets.token_urlsafe(18))
    click(".signin button.primary")
    expect(page.locator("h1")).to_have_text("Dashboard")
    responsive()
    click(".hero .secondary")
    responsive()
    fill("0.personal.0.name", "Maya Chen Smith")
    saved()
    click("#undo")
    saved()
    expect(page.locator(".piece.name")).to_have_text("Maya Chen")
    click("#redo")
    saved()
    expect(page.locator(".required-star").first).to_be_visible()
    fill("0.personal.0.title", "")
    saved()
    expect(page.locator("a[data-export]").first).not_to_have_attribute("href", re.compile(".+"))
    click("#missing button")
    fill("0.personal.0.title", "Data Analyst")
    saved()
    click('button[aria-label="Add profile link"]')
    fill("0.personal.0.links.1.url", "github.com/example")
    click('button[aria-label="Add profile link"]')
    page.select_option('[aria-label="Platform 3"]', "Custom")
    fill("0.personal.0.links.2.label", "Research")
    fill("0.personal.0.links.2.url", "example.org/research")
    saved()
    page.reload()
    expect(page.locator(".paper .profile a")).to_have_count(3)
    responsive()
    page.select_option("#template", "Technical")
    saved()
    click('button[data-dialog="add-section"]')
    click('button[aria-label="Add Languages"]')
    fill("6.languages.0.title", "English")
    click('button[aria-label="Move Languages up"]')
    saved()
    expect(page.locator("#paper")).to_contain_text("English")
    with page.expect_download() as f:
        click("a[download]")
    f.value.save_as(folder / "sample.pdf")
    click('a[href*="/checks/ats?"]')
    click("#check button.primary")
    page.wait_for_url("**/results/*")
    initial = page.locator(".ring strong").inner_text()
    responsive()
    click(".role summary")
    click('nav a[href$="/jobs"]')
    expect(page.locator("main")).to_contain_text("For Future Development")
    expect(
        page.locator("main a, main button:enabled, main input:enabled, main textarea:enabled")
    ).to_have_count(0)
    responsive()
    page.goto(base + "/letters")
    fill("company", "Example Inc")
    fill("role", "Data Analyst")
    click(".card .primary")
    fill("body", "Dear Hiring Manager,\n\nThank you for considering my application.\n\nMaya")
    responsive()
    with page.expect_download() as f:
        click("button[value=docx]")
    f.value.save_as(folder / "letter.docx")
    assert "Thank you" in Document(folder / "letter.docx").paragraphs[-2].text
    page.goto(base + "/resumes")
    click("button[data-dialog]")
    fill("name", "Analyst portfolio")
    click("dialog button.primary")
    click('a[href$="/edit"]')
    click('a:has-text("Versions")')
    fill("label", "Original")
    click('button:has-text("Save snapshot")')
    expect(page.locator(".listrow b")).to_contain_text("Original")
    page.goto(base + "/settings")
    responsive()
    page.goto(base + "/checks/ats")
    page.set_input_files("#upload", folder / "sample.pdf")
    click("#check button.primary")
    page.wait_for_url("**/results/*")
    expect(page.locator(".ring strong")).to_have_text(initial)
    page.goto(base)
    responsive()
    expect(page.locator("main")).to_contain_text("Analyst portfolio")
    assert not errors, errors
    print("Chromium workflow passed. Matching export and upload score:", initial)


def main():
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    with TemporaryDirectory() as tmp, sync_playwright() as playwright:
        folder = Path(tmp)
        app = create_app(
            {
                "SECRET_KEY": secrets.token_bytes(32),
                "SQLALCHEMY_DATABASE_URI": "sqlite:///" + (folder / "test.db").as_posix(),
            }
        )
        server = make_server("127.0.0.1", 0, app, threaded=True)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            browser = playwright.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH") or None)
            try:
                exercise(browser.new_page(), f"http://127.0.0.1:{server.server_port}", folder)
            finally:
                browser.close()
        finally:
            server.shutdown()
            server.server_close()
            thread.join()
            with app.app_context():
                db.engine.dispose()


if __name__ == "__main__":
    main()
