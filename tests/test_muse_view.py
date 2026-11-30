"""The console's Muse tab, against a stubbed API."""
import json
import re

import pytest

from test_i18n_browser import browser_page, ui_server, open_page, playwright_api

SETTINGS = {
    "success": True, "enabled": True, "base_url": "http://127.0.0.1:18610", "default_base_url": "http://127.0.0.1:18610",
    "has_api_key": True, "has_admin_key": False, "chat_timeout": 300, "image_timeout": 300, "video_timeout": 900,
    "models": ["muse-chat", "muse-image", "muse-video"],
}
ACCOUNTS = [
    {"id": "acc_1", "label": "me@example.test", "status": "active", "enabled": True, "last_error": None, "session_expires": 1900000000, "quota": {"percent": 12}},
    {"id": "acc_2", "label": "old@example.test", "status": "invalid", "enabled": True, "last_error": "session expired", "session_expires": None, "quota": None},
]


@pytest.fixture
def muse_page(browser_page):
    page, base = browser_page
    seen = {"put": [], "login_post": [], "login_delete": 0, "tests": 0}
    state = {"settings": dict(SETTINGS), "login": {"status": "idle", "message": "", "label": "", "created": None}, "probe": {
        "reachable": True, "api_key_ok": True, "admin_key_ok": True, "driver": "browser", "accounts": {"total": 2, "available": 1}}}

    def reply(route, body, status=200):
        route.fulfill(status=status, content_type="application/json", body=json.dumps(body))

    def settings(route):
        request = route.request
        if request.method == "PUT":
            changes = json.loads(request.post_data)
            seen["put"].append(changes)
            for key in ("enabled", "base_url", "chat_timeout", "image_timeout", "video_timeout"):
                if key in changes:
                    state["settings"][key] = changes[key]
            if "api_key" in changes:
                state["settings"]["has_api_key"] = bool(changes["api_key"])
            if "admin_key" in changes:
                state["settings"]["has_admin_key"] = bool(changes["admin_key"])
        reply(route, state["settings"])

    def test(route):
        seen["tests"] += 1
        reply(route, {"success": True, **state["probe"]})

    def login(route):
        method = route.request.method
        if method == "POST":
            seen["login_post"].append(json.loads(route.request.post_data))
            state["login"] = {"status": "waiting", "message": "log in", "label": seen["login_post"][-1]["label"], "created": None}
        elif method == "DELETE":
            seen["login_delete"] += 1
            state["login"] = {"status": "idle", "message": "cancelled", "label": "", "created": None}
        reply(route, {"success": True, **state["login"]})

    page.route(re.compile(r"/api/providers/muse$"), settings)
    page.route(re.compile(r"/api/providers/muse/test$"), test)
    page.route(re.compile(r"/api/providers/muse/accounts$"), lambda route: reply(route, {"success": True, "accounts": ACCOUNTS}))
    page.route(re.compile(r"/api/providers/muse/login$"), login)
    open_page(page, base + "/manage#muse")
    playwright_api.expect(page.locator("#panelMuse")).to_be_visible()
    playwright_api.expect(page.locator("#museAccountsBody tr")).to_have_count(2)
    return page, seen, state


def test_the_tab_shows_the_saved_settings_without_any_secret(muse_page):
    page, _, _ = muse_page
    assert page.locator("#museEnabled").is_checked()
    assert page.locator("#museBaseUrl").input_value() == "http://127.0.0.1:18610"
    assert page.locator("#museApiKey").input_value() == ""
    assert "Saved" in page.locator("#museApiKey").get_attribute("placeholder")
    assert page.locator("#museClearApi").is_visible() and not page.locator("#museClearAdmin").is_visible()
    assert page.locator("#museVideoTimeout").input_value() == "900"
    assert "muse-video" in page.locator("#museModels").inner_text()


def test_the_connection_check_lists_each_result(muse_page):
    page, _, _ = muse_page
    playwright_api.expect(page.locator("#museTestResult li")).to_have_count(5)
    text = page.locator("#museTestResult").inner_text()
    for expected in ("The gateway is reachable", "accepts the API key", "accepts the admin key", "Driver: browser", "Accounts available: 1 of 2"):
        assert expected in text, expected


def test_a_mock_driver_is_flagged_as_fake_data(muse_page):
    page, _, state = muse_page
    state["probe"]["driver"] = "mock"
    page.locator("#museTest").click()
    playwright_api.expect(page.locator("#museTestResult")).to_contain_text("only returns fake data")


def test_an_unreachable_gateway_says_so_and_stops_there(muse_page):
    page, _, state = muse_page
    state["probe"] = {"reachable": False, "api_key_ok": False, "admin_key_ok": False, "error": "refused"}
    page.locator("#museTest").click()
    playwright_api.expect(page.locator("#museTestResult")).to_contain_text("cannot be reached")
    assert page.locator("#museTestResult li").count() == 1


def test_saving_sends_only_what_changed_and_never_an_empty_secret(muse_page):
    page, seen, _ = muse_page
    page.locator("#museBaseUrl").fill("http://10.0.0.5:18610")
    page.locator("#panelMuse summary").first.click()
    page.locator("#museVideoTimeout").fill("1200")
    page.locator("#museSave").click()
    playwright_api.expect(page.locator("#museStatus")).to_have_text("Saved.")
    sent = seen["put"][-1]
    assert sent["base_url"] == "http://10.0.0.5:18610" and sent["video_timeout"] == 1200
    assert "api_key" not in sent and "admin_key" not in sent
    page.locator("#museAdminKey").fill("adm1n")
    page.locator("#museSave").click()
    playwright_api.expect(page.locator("#museClearAdmin")).to_be_visible()
    assert seen["put"][-1]["admin_key"] == "adm1n"
    assert page.locator("#museAdminKey").input_value() == ""


def test_a_saved_key_is_only_removed_when_asked_and_saved(muse_page):
    page, seen, _ = muse_page
    page.locator("#museClearApi").click()
    assert len(seen["put"]) == 0
    page.locator("#museSave").click()
    playwright_api.expect(page.locator("#museStatus")).to_have_text("Saved.")
    assert seen["put"][-1]["api_key"] == ""
    playwright_api.expect(page.locator("#museClearApi")).to_be_hidden()


def test_turning_the_provider_off_clears_the_accounts_and_the_check(muse_page):
    page, seen, _ = muse_page
    page.locator("#museEnabled").uncheck()
    page.locator("#museSave").click()
    playwright_api.expect(page.locator("#museAccountsBody")).to_contain_text("no accounts yet")
    assert seen["put"][-1]["enabled"] is False
    assert page.locator("#museTestResult li").count() == 0


def test_accounts_show_status_expiry_quota_and_the_last_error(muse_page):
    page, _, _ = muse_page
    rows = page.locator("#museAccountsBody tr")
    first, second = rows.nth(0).inner_text(), rows.nth(1).inner_text()
    assert "me@example.test" in first and "active" in first and "12%" in first
    assert "invalid" in second and "session expired" in second
    assert "bg-red-50" in rows.nth(1).locator("span").first.get_attribute("class")


def test_sign_in_with_chrome_starts_the_login_and_follows_it_until_done(muse_page):
    page, seen, state = muse_page
    page.locator("#museLoginLabel").fill("work")
    page.locator("#museLogin").click()
    playwright_api.expect(page.locator("#museLoginStatus")).to_contain_text("Log in to muse.ai in the Chrome window")
    assert seen["login_post"] == [{"label": "work", "timeout": 600}]
    assert page.locator("#museLogin").is_disabled()
    playwright_api.expect(page.locator("#museLoginCancel")).to_be_visible()
    state["login"] = {"status": "done", "message": "imported", "label": "work", "created": True}
    playwright_api.expect(page.locator("#museLoginStatus")).to_have_text("Added the account work.", timeout=6000)
    playwright_api.expect(page.locator("#museLogin")).to_be_enabled()


def test_a_login_can_be_cancelled_and_a_failure_is_reported(muse_page):
    page, seen, state = muse_page
    page.locator("#museLogin").click()
    playwright_api.expect(page.locator("#museLoginCancel")).to_be_visible()
    page.locator("#museLoginCancel").click()
    playwright_api.expect(page.locator("#museLoginStatus")).to_have_text("Sign-in cancelled.")
    assert seen["login_delete"] == 1
    page.locator("#museLogin").click()
    state["login"] = {"status": "error", "message": "Chrome closed", "label": "", "created": None}
    playwright_api.expect(page.locator("#museLoginStatus")).to_have_text("Sign-in failed: Chrome closed", timeout=6000)


@pytest.mark.parametrize("language", ["vi", "zh-CN"])
def test_every_label_is_translated(muse_page, language):
    page, _, _ = muse_page
    page.locator("[data-language-select]").select_option(language)
    page.locator("#museLogin").click()
    playwright_api.expect(page.locator("#museLoginStatus")).not_to_be_empty()
    visible = page.locator("#panelMuse").inner_text()
    assert not re.search(r"\bmuse\.(?!ai\b)[a-zA-Z]", visible)
    assert not re.search(r"\{\w+\}", visible)
    assert "Answer muse-*" not in visible and "Sign in with Chrome" not in visible
