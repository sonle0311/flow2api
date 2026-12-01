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
    {"id": "acc_1", "label": "me@example.test", "status": "active", "enabled": True, "last_error": None, "session_expires": 1900000000,
     "quota": {"plan": "Free plan", "used_percent": 12.0, "resets": "Dec 8", "extra_left": "1B tokens left"}, "blocked": {"video": 9999999999}},
    {"id": "acc_2", "label": "old@example.test", "status": "invalid", "enabled": True, "last_error": "session expired", "session_expires": None, "quota": None},
]


@pytest.fixture
def muse_page(browser_page):
    page, base = browser_page
    seen = {"put": [], "login_post": [], "login_delete": 0, "tests": 0, "accounts": []}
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
    def accounts(route):
        request = route.request
        if request.method == "POST":
            seen["accounts"].append(("POST", json.loads(request.post_data)))
            if state.get("import_error"):
                reply(route, {"success": False, "message": state["import_error"]}, 400)
            else:
                reply(route, {"success": True, "created": state.get("import_created", True), "missing_cookies": [], "account": {"id": "acc_9", "label": "added"}})
        else:
            listed = [] if state.get("no_accounts") else [dict(account) for account in ACCOUNTS]
            if state.get("second_active") and listed:
                listed[1] = dict(listed[1], status="active", last_error=None, blocked={})
            if state.get("lazy") and not state.get("quota_read") and listed:
                listed[0]["quota"] = None
            reply(route, {"success": True, "accounts": listed})

    def account_one(route):
        request = route.request
        path = request.url.split("/api/providers/muse/accounts/")[1]
        body = json.loads(request.post_data) if request.post_data else None
        seen["accounts"].append((request.method, path, body))
        if path.split("?")[0].endswith("/quota") and state.get("quota_error"):
            reply(route, {"success": False, "message": state["quota_error"][1], "code": state["quota_error"][0]}, 504)
        elif path.split("?")[0].endswith("/quota"):
            state["quota_read"] = True
            reply(route, {"success": True, "quota": None if state.get("no_quota") else {"plan": "Free plan", "used_percent": 12.0, "resets": "Dec 8", "extra_left": None}})
        elif path.endswith("/renew") and state.get("renew_fails"):
            reply(route, {"success": True, "ok": False, "error": "muse.ai redirected to login"})
        else:
            reply(route, {"success": True, "ok": True, "account": {"id": "acc_1"}, "deleted": "acc_1"})

    page.route(re.compile(r"/api/providers/muse/accounts$"), accounts)
    page.route(re.compile(r"/api/providers/muse/accounts/acc_[A-Za-z0-9]+(/(reset|renew|quota))?(\?.*)?$"), account_one)
    page.route(re.compile(r"/api/providers/muse/login$"), login)
    def key_from_file(route):
        seen["key_from_file"] = seen.get("key_from_file", 0) + 1
        if state.get("key_file_error"):
            reply(route, {"success": False, "message": state["key_file_error"], "code": "key_file_not_found"}, 404)
            return
        state["settings"].update(has_api_key=True, has_admin_key=False)
        reply(route, {**state["settings"], "key_file": "/me/muse2api/data/api_key", "admin_key_cleared": state.get("admin_cleared", False),
                      "probe": {"reachable": True, "api_key_ok": True, "admin_key_ok": True, "driver": "browser", "accounts": {"total": 2, "available": 1}}})

    page.route(re.compile(r"/api/providers/muse/key-from-file$"), key_from_file)
    open_page(page, base + "/manage")
    playwright_api.expect(page.locator("#providerTabFlow")).to_have_attribute("aria-selected", "true")
    page.locator("#providerTabMuse").click()
    playwright_api.expect(page.locator("#museAccountsSection")).to_be_visible()
    playwright_api.expect(page.locator("#museAccountsBody tr")).to_have_count(2)
    return page, seen, state


def show_settings(page):
    page.locator("#tabSettings").click()
    playwright_api.expect(page.locator("#museSettings")).to_be_visible()
    playwright_api.expect(page.locator("#museTestResult li")).not_to_have_count(0)


def test_the_tab_shows_the_saved_settings_without_any_secret(muse_page):
    page, _, _ = muse_page
    show_settings(page)
    assert page.locator("#museEnabled").is_checked()
    assert page.locator("#museBaseUrl").input_value() == "http://127.0.0.1:18610"
    assert page.locator("#museApiKey").input_value() == ""
    assert "Saved" in page.locator("#museApiKey").get_attribute("placeholder")
    assert page.locator("#museClearApi").is_visible() and not page.locator("#museClearAdmin").is_visible()
    assert page.locator("#museVideoTimeout").input_value() == "900"
    assert "muse-video" in page.locator("#museModels").inner_text()


def test_the_connection_check_lists_each_result(muse_page):
    page, _, _ = muse_page
    show_settings(page)
    playwright_api.expect(page.locator("#museTestResult li")).to_have_count(5)
    text = page.locator("#museTestResult").inner_text()
    for expected in ("The gateway is reachable", "accepts the API key", "accepts the admin key", "Driver: browser", "Accounts available: 1 of 2"):
        assert expected in text, expected


def test_a_mock_driver_is_flagged_as_fake_data(muse_page):
    page, _, state = muse_page
    show_settings(page)
    state["probe"]["driver"] = "mock"
    page.locator("#museTest").click()
    playwright_api.expect(page.locator("#museTestResult")).to_contain_text("only returns fake data")


def test_an_unreachable_gateway_says_so_and_stops_there(muse_page):
    page, _, state = muse_page
    show_settings(page)
    state["probe"] = {"reachable": False, "api_key_ok": False, "admin_key_ok": False, "error": "refused"}
    page.locator("#museTest").click()
    playwright_api.expect(page.locator("#museTestResult")).to_contain_text("cannot be reached")
    assert page.locator("#museTestResult li").count() == 1


def test_saving_sends_only_what_changed_and_never_an_empty_secret(muse_page):
    page, seen, _ = muse_page
    show_settings(page)
    page.locator("#museBaseUrl").fill("http://10.0.0.5:18610")
    page.locator("#museSettings summary").first.click()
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
    show_settings(page)
    page.locator("#museClearApi").click()
    assert len(seen["put"]) == 0
    page.locator("#museSave").click()
    playwright_api.expect(page.locator("#museStatus")).to_have_text("Saved.")
    assert seen["put"][-1]["api_key"] == ""
    playwright_api.expect(page.locator("#museClearApi")).to_be_hidden()


def test_turning_the_provider_off_says_so_beside_the_accounts_but_keeps_them_manageable(muse_page):
    page, seen, _ = muse_page
    playwright_api.expect(page.locator("#museOffNotice")).to_be_hidden()
    show_settings(page)
    page.locator("#museEnabled").uncheck()
    page.locator("#museSave").click()
    playwright_api.expect(page.locator("#museStatus")).to_have_text("Saved.")
    assert seen["put"][-1]["enabled"] is False
    page.locator("#tabTokens").click()
    playwright_api.expect(page.locator("#museOffNotice")).to_be_visible()
    playwright_api.expect(page.locator("#museAccountsBody tr")).to_have_count(2)  # a key is saved, so accounts can be prepared before turning it on
    page.locator("#museOffNotice a").click()
    playwright_api.expect(page.locator("#museSettings")).to_be_visible()


def test_without_a_saved_key_the_accounts_and_the_check_are_empty(muse_page):
    page, seen, _ = muse_page
    show_settings(page)
    page.locator("#museClearApi").click()
    page.locator("#museSave").click()
    playwright_api.expect(page.locator("#museStatus")).to_have_text("Saved.")
    assert page.locator("#museTestResult li").count() == 0
    playwright_api.expect(page.locator("#museAccountsBody")).to_contain_text("no accounts yet")


def test_a_rejected_key_explains_where_the_real_key_is(muse_page):
    page, _, state = muse_page
    show_settings(page)
    state["probe"] = {"reachable": True, "api_key_ok": False, "admin_key_ok": False, "driver": "browser", "accounts": {"total": 1, "available": 0, "invalid": 1}}
    page.locator("#museTest").click()
    playwright_api.expect(page.locator("#museTestResult")).to_contain_text("The gateway does not accept the API key")
    text = page.locator("#museTestResult").inner_text()
    assert "data/api_key" in text and "not a password you choose" in text
    assert "admin key is wrong" not in text   # the admin key fails because the API key does; one hint is enough


def test_a_wrong_admin_key_is_called_out_only_when_the_api_key_works(muse_page):
    page, _, state = muse_page
    show_settings(page)
    state["probe"]["admin_key_ok"] = False
    page.locator("#museTest").click()
    playwright_api.expect(page.locator("#museTestResult")).to_contain_text("The admin key is wrong")


def test_the_local_key_button_saves_the_key_and_reports_where_it_came_from(muse_page):
    page, seen, state = muse_page
    state["settings"]["has_api_key"] = False
    show_settings(page)
    page.locator("#museKeyFromFile").click()
    playwright_api.expect(page.locator("#museStatus")).to_have_text("Key read from /me/muse2api/data/api_key and saved.")
    assert seen["key_from_file"] == 1
    assert page.locator("#museApiKey").input_value() == ""   # the key itself never reaches the page
    assert "Saved" in page.locator("#museApiKey").get_attribute("placeholder")
    playwright_api.expect(page.locator("#museTestResult")).to_contain_text("accepts the API key")
    playwright_api.expect(page.locator("#museAccountsBody tr")).to_have_count(2)


def test_the_local_key_button_says_when_it_cleared_a_refused_admin_key(muse_page):
    page, _, state = muse_page
    state["admin_cleared"] = True
    show_settings(page)
    page.locator("#museKeyFromFile").click()
    playwright_api.expect(page.locator("#museStatus")).to_contain_text("was refused by the gateway, so it was cleared")


def test_the_local_key_button_shows_why_it_could_not_help(muse_page):
    page, _, state = muse_page
    state["key_file_error"] = "No muse2api key file was found"
    show_settings(page)
    page.locator("#museKeyFromFile").click()
    playwright_api.expect(page.locator("#museStatus")).to_have_text("Could not use the local key: No muse2api key file was found")
    playwright_api.expect(page.locator("#museKeyFromFile")).to_be_enabled()


def test_no_ready_account_points_to_the_accounts_section(muse_page):
    page, _, state = muse_page
    show_settings(page)
    state["probe"]["accounts"] = {"total": 1, "available": 0, "invalid": 1}
    page.locator("#museTest").click()
    playwright_api.expect(page.locator("#museTestResult")).to_contain_text("sessions of the accounts have expired")
    state["probe"]["accounts"] = {"total": 0, "available": 0, "invalid": 0}
    page.locator("#museTest").click()
    playwright_api.expect(page.locator("#museTestResult")).to_contain_text("has no muse.ai account yet")


def test_muse_has_no_tab_of_its_own_and_lives_in_accounts_and_settings(muse_page):
    page, _, _ = muse_page
    assert page.locator("#tabMuse").count() == 0 and page.locator("#panelMuse").count() == 0
    assert page.locator("#panelTokens #museAccountsSection").count() == 1
    assert page.locator("#panelSettings #museSettings").count() == 1
    assert page.locator("[data-instrument-destination='muse']").count() == 0


def test_accounts_show_status_expiry_quota_and_the_last_error(muse_page):
    page, _, _ = muse_page
    rows = page.locator("#museAccountsBody tr")
    first, second = rows.nth(0).inner_text(), rows.nth(1).inner_text()
    assert "me@example.test" in first and "active" in first
    assert "Free plan" in first and "12% of this week used" in first and "renews Dec 8" in first and "1B tokens left" in first
    assert "invalid" in second and "session expired" in second
    assert "bg-red-50" in rows.nth(1).locator("span").first.get_attribute("class")


def test_a_paused_kind_is_only_shown_while_another_account_is_not_paused(muse_page):
    page, _, state = muse_page
    rows = page.locator("#museAccountsBody tr")
    assert "paused" not in rows.nth(0).inner_text() + rows.nth(1).inner_text(), "the only usable account is paused, so the gateway tries it anyway"
    state["second_active"] = True
    page.locator("#museRefresh").click()
    playwright_api.expect(rows.nth(0)).to_contain_text("video paused until")
    assert "paused" not in rows.nth(1).inner_text()


def test_the_add_account_form_folds_away_when_there_are_accounts_and_explains_what_to_paste_when_opened(muse_page):
    page, _, _ = muse_page
    assert not page.locator("#museAddBox").evaluate("el => el.open"), "the list is the content; the form is one click away"
    playwright_api.expect(page.locator("#museAddBox summary")).to_be_visible()
    page.locator("#museAddBox summary").click()
    text = page.locator("#museAddBox").inner_text()
    assert "hatch_sess" in text and "hatch_native_auth_device" in text and "Sign in with Chrome" in text


def test_with_no_accounts_the_add_form_starts_open(muse_page):
    page, _, state = muse_page
    state["no_accounts"] = True
    page.reload()
    playwright_api.expect(page.locator("#museAccountsBody")).to_contain_text("no accounts yet")
    assert page.locator("#museAddBox").evaluate("el => el.open")


def test_pasted_cookies_are_sent_as_text_or_parsed_json_with_the_label_and_proxy(muse_page):
    page, seen, _ = muse_page
    page.locator("#museAddBox summary").click()
    page.locator("#museAddCookies").fill("hatch_sess=aaa; hatch_native_auth_device=bbb")
    page.locator("#museAddLabel").fill("work")
    page.locator("#museAddProxy").fill("socks5://127.0.0.1:1080")
    page.locator("#museAddSubmit").click()
    playwright_api.expect(page.locator("#museAddStatus")).to_have_text("Added the account added.")
    assert seen["accounts"][-1] == ("POST", {"label": "work", "cookies": "hatch_sess=aaa; hatch_native_auth_device=bbb", "proxy": "socks5://127.0.0.1:1080"})
    assert page.locator("#museAddCookies").input_value() == ""
    page.locator("#museAddCookies").fill('[{"name": "hatch_sess", "value": "aaa"}]')
    page.locator("#museAddSubmit").click()
    playwright_api.expect(page.locator("#museAddStatus")).to_have_text("Added the account added.")
    assert seen["accounts"][-1][1]["cookies"] == [{"name": "hatch_sess", "value": "aaa"}]


def test_an_existing_account_is_reported_as_updated_and_a_server_refusal_is_shown(muse_page):
    page, seen, state = muse_page
    page.locator("#museAddBox summary").click()
    state["import_created"] = False
    page.locator("#museAddCookies").fill("hatch_sess=aaa; hatch_native_auth_device=bbb")
    page.locator("#museAddSubmit").click()
    playwright_api.expect(page.locator("#museAddStatus")).to_have_text("Updated the account added.")
    state["import_error"] = "missing session cookies: hatch_native_auth_device"
    page.locator("#museAddCookies").fill("hatch_sess=aaa")
    page.locator("#museAddSubmit").click()
    playwright_api.expect(page.locator("#museAddStatus")).to_have_text("Could not add the account: missing session cookies: hatch_native_auth_device")
    assert page.locator("#museAddCookies").input_value() == "hatch_sess=aaa"  # what was typed is kept for a retry


def test_an_empty_cookie_box_is_refused_without_calling_the_server(muse_page):
    page, seen, _ = muse_page
    page.locator("#museAddBox summary").click()
    page.locator("#museAddSubmit").click()
    playwright_api.expect(page.locator("#museAddStatus")).to_have_text("Paste the cookies first.")
    assert seen["accounts"] == []


def test_each_account_row_has_the_actions_that_make_sense_for_it(muse_page):
    page, _, _ = muse_page
    rows = page.locator("#museAccountsBody tr")
    healthy = [b.get_attribute("data-muse-action") for b in rows.nth(0).locator("button").all()]
    invalid = [b.get_attribute("data-muse-action") for b in rows.nth(1).locator("button").all()]
    assert healthy == ["disable", "renew", "quota", "delete"]
    assert invalid == ["disable", "reset", "renew", "quota", "delete"]
    assert "sign in again" in rows.nth(1).inner_text()
    assert "sign in again" not in rows.nth(0).inner_text()


def test_the_usage_button_asks_for_a_fresh_reading_and_says_when_there_is_none(muse_page):
    page, seen, state = muse_page
    button = page.locator('#museAccountsBody tr').nth(0).locator('button[data-muse-action="quota"]')
    button.click()
    playwright_api.expect(page.locator("#museAccountsStatus")).to_have_text("Usage updated.")
    assert seen["accounts"][-1][:2] == ("POST", "acc_1/quota?refresh=true")
    state["no_quota"] = True
    button.click()
    playwright_api.expect(page.locator("#museAccountsStatus")).to_have_text("muse.ai showed no usage figures for this account.")


def test_an_active_account_without_a_reading_is_asked_once_when_the_list_loads(muse_page):
    page, seen, state = muse_page
    state["lazy"] = True
    page.locator("#museRefresh").click()
    for _ in range(40):   # the row already shows the old reading until the list is loaded again
        if any("quota" in call[1] for call in seen["accounts"]):
            break
        page.wait_for_timeout(100)
    playwright_api.expect(page.locator("#museAccountsBody tr").nth(0)).to_contain_text("Free plan")
    asked = [call for call in seen["accounts"] if "quota" in call[1]]
    assert [call[1] for call in asked] == ["acc_1/quota"], "once, without refresh, and never for the invalid account"
    page.locator("#museRefresh").click()
    page.wait_for_timeout(300)
    assert len([call for call in seen["accounts"] if "quota" in call[1]]) == 1, "not asked again"


def test_the_models_the_gateway_really_serves_replace_the_built_in_list(muse_page):
    page, _, state = muse_page
    show_settings(page)
    state["probe"]["models"] = ["muse-chat", "muse-image", "muse-video", "muse-extra-1"]
    page.locator("#museTest").click()
    playwright_api.expect(page.locator("#museModels")).to_contain_text("muse-extra-1")


def test_actions_call_the_matching_route(muse_page):
    page, seen, _ = muse_page
    row = page.locator("#museAccountsBody tr").nth(1)
    row.locator('button[data-muse-action="disable"]').click()
    playwright_api.expect(page.locator("#museAccountsStatus")).to_have_text("Done.")
    assert seen["accounts"][-1] == ("PATCH", "acc_2", {"enabled": False})
    row.locator('button[data-muse-action="reset"]').click()
    playwright_api.expect(page.locator("#museAccountsStatus")).to_have_text("Done.")
    assert seen["accounts"][-1][:2] == ("POST", "acc_2/reset")
    row.locator('button[data-muse-action="renew"]').click()
    playwright_api.expect(page.locator("#museAccountsStatus")).to_have_text("Session renewed.")


def test_a_failed_renewal_says_why(muse_page):
    page, _, state = muse_page
    state["renew_fails"] = True
    page.locator('#museAccountsBody tr').nth(1).locator('button[data-muse-action="renew"]').click()
    playwright_api.expect(page.locator("#museAccountsStatus")).to_have_text("Renewal failed: muse.ai redirected to login")


def test_deleting_an_account_asks_first_and_does_nothing_when_declined(muse_page):
    page, seen, _ = muse_page
    messages = []
    page.once("dialog", lambda dialog: (messages.append(dialog.message), dialog.dismiss()))
    page.locator('#museAccountsBody tr').nth(0).locator('button[data-muse-action="delete"]').click()
    page.wait_for_timeout(300)
    assert "me@example.test" in messages[0]
    assert not any(call[0] == "DELETE" for call in seen["accounts"])
    page.once("dialog", lambda dialog: dialog.accept())
    page.locator('#museAccountsBody tr').nth(0).locator('button[data-muse-action="delete"]').click()
    playwright_api.expect(page.locator("#museAccountsStatus")).to_have_text("Done.")
    assert seen["accounts"][-1][:2] == ("DELETE", "acc_1")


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
    for visible in (page.locator("#museAccountsSection").inner_text(), None):
        if visible is None:
            page.locator("#tabSettings").click()
            playwright_api.expect(page.locator("#museSettings")).to_be_visible()
            playwright_api.expect(page.locator("#museTestResult li")).not_to_have_count(0)
            visible = page.locator("#museSettings").inner_text()
        assert not re.search(r"\bmuse\.(?!ai\b)[a-zA-Z]", visible)
        assert not re.search(r"\{\w+\}", visible)
        assert "Answer muse-*" not in visible and "Sign in with Chrome" not in visible and "Connection check" not in visible


def test_the_accounts_page_has_one_tab_per_provider_and_starts_on_flow(browser_page):
    page, base = browser_page
    open_page(page, base + "/manage")
    tabs = page.locator('#providerTabs [role="tab"]')
    assert tabs.all_inner_texts()[0].startswith("Flow") and tabs.all_inner_texts()[1].startswith("Muse")
    assert page.locator("#providerTabs").get_attribute("role") == "tablist"
    playwright_api.expect(page.locator("#providerPanelFlow")).to_be_visible()
    playwright_api.expect(page.locator("#providerPanelMuse")).to_be_hidden()
    playwright_api.expect(page.locator("#tokenTableBody")).to_be_visible()
    playwright_api.expect(page.locator("#museAccountsSection")).to_be_hidden()
    assert page.locator("#panelTokens #providerPanelFlow #tokenTableBody").count() == 1
    assert page.locator("#panelTokens #providerPanelMuse #museAccountsSection").count() == 1


def test_choosing_a_tab_swaps_the_panel_and_the_choice_survives_other_pages(muse_page):
    page, _, _ = muse_page
    playwright_api.expect(page.locator("#providerTabMuse")).to_have_attribute("aria-selected", "true")
    playwright_api.expect(page.locator("#providerPanelFlow")).to_be_hidden()
    page.locator("#tabSettings").click()
    playwright_api.expect(page.locator("#panelTokens")).to_be_hidden()
    page.locator("#tabTokens").click()
    playwright_api.expect(page.locator("#museAccountsSection")).to_be_visible()
    page.locator("#providerTabFlow").click()
    playwright_api.expect(page.locator("#providerPanelFlow")).to_be_visible()
    playwright_api.expect(page.locator("#providerPanelMuse")).to_be_hidden()


def test_the_tabs_work_from_the_keyboard(browser_page):
    page, base = browser_page
    open_page(page, base + "/manage")
    page.locator("#providerTabFlow").focus()
    page.keyboard.press("ArrowRight")
    playwright_api.expect(page.locator("#providerTabMuse")).to_be_focused()
    playwright_api.expect(page.locator("#providerTabMuse")).to_have_attribute("aria-selected", "true")
    assert page.locator("#providerTabFlow").get_attribute("tabindex") == "-1"
    page.keyboard.press("Home")
    playwright_api.expect(page.locator("#providerTabFlow")).to_have_attribute("aria-selected", "true")
    page.keyboard.press("End")
    playwright_api.expect(page.locator("#providerTabMuse")).to_have_attribute("aria-selected", "true")


def test_the_muse_tab_shows_how_many_accounts_are_ready_and_a_hash_opens_it(muse_page):
    page, base = muse_page[0], None
    playwright_api.expect(page.locator("#providerCountMuse")).to_have_text("1/2")
    page.locator("#providerTabFlow").click()
    page.evaluate("location.hash = 'muse'")
    playwright_api.expect(page.locator("#providerTabMuse")).to_have_attribute("aria-selected", "true")
    playwright_api.expect(page.locator("#museAccountsSection")).to_be_visible()


def test_the_tab_bar_is_translated(browser_page):
    page, base = browser_page
    open_page(page, base + "/manage")
    page.locator("[data-language-select]").select_option("vi")
    assert page.locator("#providerTabs").get_attribute("aria-label") == "Nhà cung cấp tài khoản"


def test_when_the_usage_cannot_be_read_the_cell_says_why_and_the_button_can_try_again(muse_page):
    page, seen, state = muse_page
    state["lazy"] = True
    state["quota_error"] = ("upstream_timeout", "muse.ai page did not become ready")
    page.locator("#museRefresh").click()
    cell = page.locator("#museAccountsBody tr").nth(0).locator("td").nth(3)
    playwright_api.expect(cell).to_contain_text("Not read: muse.ai page did not become ready")
    assert len([call for call in seen["accounts"] if "quota" in call[1]]) == 1, "asked once, not in a loop"
    del state["quota_error"]
    page.locator('#museAccountsBody tr').nth(0).locator('button[data-muse-action="quota"]').click()
    playwright_api.expect(cell).to_contain_text("Free plan")
