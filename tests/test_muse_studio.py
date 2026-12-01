"""Muse models in the console Studio, against stubbed APIs."""
import json
from pathlib import Path
from types import SimpleNamespace

from test_i18n_browser import browser_page, ui_server, playwright_api

from src.core.integration_reference import build_integration_reference
from src.main import app
from src.providers.muse import MuseProvider

ROOT = Path(__file__).resolve().parents[1]
IMAGE_REPLY = 'data: {"choices":[{"delta":{"content":"![Generated Image](/media/muse/img_1.png)"}}]}\n\ndata: [DONE]\n\n'
VIDEO_REPLY = 'data: {"choices":[{"delta":{"content":"<video src=\'/media/muse/vid_1.mp4\' controls></video>"}}]}\n\ndata: [DONE]\n\n'


def open_studio(page, base, provider_on):
    reference = build_integration_reference(app)
    if provider_on:
        store = SimpleNamespace(get=lambda name: {"enabled": True, "config": {}})
        reference["model_parameters"] = [*reference["model_parameters"], *MuseProvider(store).studio_contracts()]
    reference["capacity"] = {"image": {"recommended_max_parallel_requests": 2}, "video": {"recommended_max_parallel_requests": 2}}
    html = (ROOT / "static" / "console" / "index.html").read_text(encoding="utf-8")
    page.route("**/console", lambda route: route.fulfill(content_type="text/html", body=html))
    page.route("**/api/integration/reference", lambda route: route.fulfill(json=reference))
    page.route("**/api/admin/config", lambda route: route.fulfill(json={"api_key": "synthetic-studio-key"}))
    page.route("**/health", lambda route: route.fulfill(json={"status": "ok"}))
    page.route("**/media/**", lambda route: route.fulfill(status=200, content_type="image/png", body=b""))
    page.goto(base + "/console")
    playwright_api.expect(page.locator("#studioModel")).to_be_visible()


def answer(page, reply):
    sent = []

    def complete(route):
        sent.append(route.request.post_data_json)
        route.fulfill(content_type="text/event-stream", body=reply)

    page.route("**/v1/chat/completions", complete)
    return sent


def options(page):
    return page.locator("#studioModel option").all_text_contents()


def pick(page, group, text):
    page.locator(f'.segmented[aria-label="{group}"] button', has_text=text).first.click()


def test_with_the_provider_on_studio_offers_muse_image_and_video(browser_page):
    page, base = browser_page
    open_studio(page, base, provider_on=True)
    assert "Muse Image" in options(page)
    pick(page, "Output", "Video")
    assert "Muse Video" in options(page)


def test_with_the_provider_off_studio_offers_nothing_from_muse(browser_page):
    page, base = browser_page
    open_studio(page, base, provider_on=False)
    pick(page, "Output", "Video")
    assert not [name for name in options(page) if name.startswith("Muse")]
    pick(page, "Output", "Image")
    assert not [name for name in options(page) if name.startswith("Muse")]


def test_a_muse_image_request_carries_the_chosen_ratio_and_shows_the_result(browser_page):
    page, base = browser_page
    sent = answer(page, IMAGE_REPLY)
    open_studio(page, base, provider_on=True)
    page.locator("#studioModel").select_option("muse-image")
    ratios = page.locator('.segmented[aria-label="Aspect ratio"] button').all_text_contents()
    assert ratios == ["1:1", "16:9", "9:16", "4:3", "3:4"]
    pick(page, "Aspect ratio", "9:16")
    page.locator("#studioPrompt").fill("a fox in the snow")
    page.locator(".studio-generate").click()
    playwright_api.expect(page.locator(".studio-tile img")).to_have_count(1)
    body = sent[0]
    assert body["model"] == "muse-image" and body["stream"] is True
    assert body["generationConfig"] == {"imageConfig": {"aspectRatio": "9:16"}}
    assert body["messages"][0]["content"] == "a fox in the snow"


def test_a_muse_video_request_carries_the_length_and_the_ratio(browser_page):
    page, base = browser_page
    sent = answer(page, VIDEO_REPLY)
    open_studio(page, base, provider_on=True)
    pick(page, "Output", "Video")
    page.locator("#studioModel").select_option("muse-video")
    pick(page, "Duration", "8")
    page.locator("#studioPrompt").fill("waves on a beach")
    page.locator(".studio-generate").click()
    playwright_api.expect(page.locator(".studio-tile video")).to_have_count(1)
    assert sent[0]["model"] == "muse-video"
    assert sent[0]["generationConfig"] == {"videoConfig": {"durationSeconds": 8, "aspectRatio": "16:9"}}


def test_muse_takes_reference_images_up_to_its_limit(browser_page):
    page, base = browser_page
    open_studio(page, base, provider_on=True)
    page.locator("#studioModel").select_option("muse-image")
    assert "4" in page.locator(".studio-drop").inner_text()
    pick(page, "Output", "Video")
    page.locator("#studioModel").select_option("muse-video")
    assert "1" in page.locator(".studio-drop").inner_text()


def test_the_studio_tells_what_a_muse_reference_image_does_and_what_muse_decides(browser_page):
    page, base = browser_page
    open_studio(page, base, provider_on=True)
    page.locator("#studioModel").select_option("muse-image")
    text = page.locator(".studio-controls").inner_text()
    assert "resolution itself" in text and "watermarks included" in text and "first frame" not in text
    pick(page, "Output", "Video")
    page.locator("#studioModel").select_option("muse-video")
    text = page.locator(".studio-controls").inner_text()
    assert "first frame of the clip" in text and "not a character sheet" in text and "resolution itself" in text
    pick(page, "Output", "Image")
    page.locator("#studioModel").select_option(index=0)   # a Flow model carries no Muse notes
    assert "resolution itself" not in page.locator(".studio-controls").inner_text()
