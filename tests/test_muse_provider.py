"""The Muse provider: models named muse-* are answered by a muse2api gateway; everything else is Flow's.

The gateway is played by an in-process fake, so no network is involved.
"""

import asyncio
import math
import uuid
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import httpx
from fastapi import FastAPI

from src.api import admin, jobs as jobs_api, provider_admin, provider_chat, routes
from src.core import auth
from src.core.config import config
from src.core.database import Database
from src.core.model_resolver import get_known_model_names
from src.providers.muse import MuseProvider, media_request_parts, model_kind
from src.providers.request_log import RequestRecorder
from src.providers.settings import ProviderSettingsStore
from src.services.client_keys import ClientKeyService
from src.services.jobs import JobManager

MASTER = "master-test-key"
GATEWAY = "http://muse.test"
FLOW_MODEL = "gemini-3.1-flash-image-landscape"


class FakeGateway:
    """What the muse2api gateway answers. ``plan`` overrides a path with (status, json body, headers)."""

    def __init__(self):
        self.requests = []
        self.plan = {}
        self.video_polls = 0
        self.stream_lines = [
            'data: {"choices":[{"index":0,"delta":{"role":"assistant","content":"Hel"}}]}',
            'data: {"choices":[{"index":0,"delta":{"content":"lo"},"finish_reason":"stop"}]}',
            "data: [DONE]",
        ]

    def __call__(self, request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content) if request.content else None
        self.requests.append(SimpleNamespace(method=request.method, path=request.url.path, body=body, headers=request.headers))
        key = f"{request.method} {request.url.path}"
        if key in self.plan:
            status, payload, headers = self.plan[key]
            return httpx.Response(status, json=payload, headers=headers)
        path = request.url.path
        if path == "/readyz":
            return httpx.Response(200, json={"ready": True, "driver": {"driver": "mock", "ok": True}, "accounts": {"total": 1, "available": 1}})
        if path.startswith("/v1/media/"):  # the gateway's media links are public
            if path.endswith("missing.png"):
                return httpx.Response(404, json={"error": {"message": "nope"}})
            return httpx.Response(200, content=b"\x89PNG-bytes", headers={"content-type": "image/png"})
        if request.headers.get("authorization") != "Bearer gateway-key":
            return httpx.Response(401, json={"error": {"message": "bad key", "type": "authentication_error", "code": "invalid_api_key"}})
        if path == "/v1/models":
            return httpx.Response(200, json={"data": [{"id": "muse-chat", "description": "Chat"}, {"id": "muse-image"}, {"id": "muse-video"}, {"id": "gpt-4o"}]})
        if path == "/v1/chat/completions":
            if body.get("stream"):
                return httpx.Response(200, content=("\n\n".join(self.stream_lines) + "\n\n").encode(), headers={"content-type": "text/event-stream"})
            return httpx.Response(200, json={"id": "chatcmpl-1", "object": "chat.completion", "model": body["model"],
                                             "choices": [{"index": 0, "message": {"role": "assistant", "content": "Hello"}, "finish_reason": "stop"}]})
        if path == "/v1/images/generations":
            return httpx.Response(200, json={"created": 1, "data": [{"url": "http://127.0.0.1:18610/v1/media/img_aaa.png"}]})
        if path == "/v1/videos":
            return httpx.Response(200, json={"id": "task_1", "status": "queued", "progress": 0})
        if path == "/v1/videos/task_1":
            self.video_polls += 1
            if self.video_polls < 3:
                return httpx.Response(200, json={"id": "task_1", "status": "running", "progress": 30 * self.video_polls})
            return httpx.Response(200, json={"id": "task_1", "status": "succeeded", "progress": 100,
                                             "result": {"url": "http://127.0.0.1:18610/v1/media/vid_bbb.mp4"}})
        if path == "/admin/status":
            return httpx.Response(200, json={"driver": {"driver": "mock"}})
        if path == "/admin/accounts":
            return httpx.Response(200, json={"data": [{
                "id": "acc_1", "label": "me@example.test", "status": "active", "enabled": True, "cookies": {"hatch_sess": "abcd...wxyz"},
                "cookie_expires": {"a": 2000, "b": 1000}, "proxy": "socks5://u:***@h:1",
                "meta": {"quota": {"plan": "Free plan", "weekly_used_pct": 5.0, "resets_at": "Dec 8", "extra_left": "1B tokens left", "found": True, "checked_at": 7.0},
                         "kind_blocked_until": {"video": 9999999999.0, "image": 1.0}, "vm_id": "secret-vm"},
                "cooldown_until": 0.0, "last_error": None, "last_used_at": 1.0, "success_count": 2, "fail_count": 0}]})
        if path == "/admin/login":
            return httpx.Response(200, json={"status": "waiting", "message": "open", "account_id": None, "created": None, "label": body.get("label") if body else ""})
        if path == "/admin/accounts/import":
            cookies = body.get("cookies")
            text = cookies if isinstance(cookies, str) else json.dumps(cookies)
            missing = [name for name in ("hatch_sess", "hatch_native_auth_device") if name not in text]
            if missing:
                return httpx.Response(400, json={"error": {"message": "missing session cookies: " + ", ".join(missing), "code": "invalid_request"}})
            created = "known-device" not in text
            return httpx.Response(200, json={"created": created, "missing_cookies": [], "account": {
                "id": "acc_new" if created else "acc_1", "label": body.get("label") or "muse", "status": "active", "enabled": True,
                "cookies": {"hatch_sess": "abcd...wxyz"}, "cookie_expires": {}, "proxy": "", "meta": {}}})
        if path.startswith("/admin/accounts/acc_"):
            if request.method == "PATCH":
                return httpx.Response(200, json={"account": {"id": "acc_1", "label": body.get("label", "me@example.test"), "status": "active",
                                                              "enabled": body.get("enabled", True), "proxy": body.get("proxy", ""), "cookies": {"hatch_sess": "x"}, "meta": {}}})
            if request.method == "DELETE":
                return httpx.Response(200, json={"deleted": path.rsplit("/", 1)[-1]})
            if path.endswith("/reset"):
                return httpx.Response(200, json={"account": {"id": "acc_1", "label": "me@example.test", "status": "active", "enabled": True, "cookies": {"hatch_sess": "x"}, "meta": {}}})
            if path.endswith("/renew"):
                return httpx.Response(200, json={"ok": False, "error": "muse.ai redirected to login", "meta": {"secret": "no"}})
            if path.endswith("/quota"):
                reading = {"plan": "Pro", "weekly_used_pct": 40.0, "resets_at": "Dec 9", "found": True} if "refresh=1" in str(request.url) else {"found": False, "source": "browser"}
                return httpx.Response(200, json={"account_id": "acc_1", "quota": reading})
        return httpx.Response(404, json={"error": {"message": f"unexpected {path}"}})


class MuseCase(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db = Database(str(Path(self.temp.name) / "flow.db"))
        await self.db.init_db()
        self.store = ProviderSettingsStore(self.db)
        await self.store.load()
        self.gateway = FakeGateway()
        self.provider = MuseProvider(self.store, transport=httpx.MockTransport(self.gateway))
        self.provider.poll_seconds = 0.001
        previous = provider_chat.registry.get("muse")
        provider_chat.registry.register(self.provider)
        previous_recorder = provider_chat.recorder
        provider_chat.set_recorder(RequestRecorder(self.db, "muse"))
        provider_admin.set_store(self.store)
        self.addCleanup(lambda: previous is not None and provider_chat.registry.register(previous))
        self.addCleanup(provider_chat.set_recorder, previous_recorder)

        self.service = ClientKeyService(self.db)
        self.service.known_models = lambda: get_known_model_names(routes.MODEL_CONFIG) | provider_chat.registry.known_models()
        await self.service.initialize()
        previous_key, previous_auth = config.api_key, auth.get_client_key_service()
        previous_handler, previous_manager = routes.generation_handler, jobs_api._manager
        config.api_key = MASTER
        auth.set_client_key_service(self.service)
        admin.set_client_key_service(self.service)
        self.addCleanup(setattr, config, "api_key", previous_key)
        self.addCleanup(auth.set_client_key_service, previous_auth)
        self.addCleanup(routes.set_generation_handler, previous_handler)
        self.addCleanup(jobs_api.set_job_manager, previous_manager)

        self.flow_calls = []

        async def generate(model, **kwargs):
            self.flow_calls.append(model)
            yield json.dumps({"choices": [{"message": {"role": "assistant", "content": "flow answer"}}]})

        routes.set_generation_handler(SimpleNamespace(handle_generation=generate, admission_preflight=AsyncMock(return_value=None)))
        self.manager = JobManager(self.db)
        await self.manager.start()
        self.addAsyncCleanup(self.manager.close)
        jobs_api.set_job_manager(self.manager)

        app = FastAPI()
        for router in (routes.router, admin.router, jobs_api.router, provider_admin.router):
            app.include_router(router)
        self.session = "muse-test-session"
        admin.active_admin_tokens.add(self.session)
        self.addCleanup(admin.active_admin_tokens.discard, self.session)
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
        self.addAsyncCleanup(self.client.aclose)
        self.addAsyncCleanup(self.provider.close)

    async def enable(self, **overrides):
        config = {
            "base_url": GATEWAY, "api_key": "gateway-key", "admin_key": "",
            "chat_timeout": 300, "image_timeout": 300, "video_timeout": 900, **overrides,
        }
        await self.store.save("muse", enabled=True, config=config)

    def chat(self, model="muse-chat", content="hi", stream=False, key=MASTER, **extra):
        return self.client.post(
            "/v1/chat/completions",
            json={"model": model, "messages": [{"role": "user", "content": content}], "stream": stream, **extra},
            headers={"Authorization": f"Bearer {key}"},
        )

    def admin_headers(self):
        return {"Authorization": f"Bearer {self.session}"}

    async def log_rows(self):
        return (await self.db.query_request_logs())[0]


class FlowIsUntouchedTests(MuseCase):
    async def test_no_flow_model_looks_like_a_provider_model(self):
        self.assertEqual([], [name for name in routes.MODEL_CONFIG if name.startswith(("muse-", "meta.muse-"))])

    async def test_with_the_provider_off_a_muse_model_is_handled_by_the_flow_path_and_the_gateway_is_never_called(self):
        await self.chat("muse-chat")
        self.assertEqual(["muse-chat"], self.flow_calls)
        self.assertEqual([], self.gateway.requests)
        self.assertEqual([], await self.log_rows())

    async def test_with_the_provider_on_a_flow_model_still_goes_to_flow(self):
        await self.enable()
        response = await self.chat(FLOW_MODEL)
        self.assertEqual(200, response.status_code)
        self.assertEqual("flow answer", response.json()["choices"][0]["message"]["content"])
        self.assertEqual([FLOW_MODEL], self.flow_calls)
        self.assertEqual([], self.gateway.requests)

    async def test_models_list_has_muse_only_when_enabled(self):
        before = {m["id"] for m in (await self.client.get("/v1/models", headers={"Authorization": f"Bearer {MASTER}"})).json()["data"]}
        self.assertFalse(any(name.startswith("muse-") for name in before))
        await self.enable()
        listed = (await self.client.get("/v1/models", headers={"Authorization": f"Bearer {MASTER}"})).json()["data"]
        by_id = {m["id"]: m for m in listed}
        self.assertEqual({"muse-chat", "muse-image", "muse-video"}, {name for name in by_id if name.startswith("muse-")})
        self.assertEqual("muse", by_id["muse-chat"]["owned_by"])
        self.assertNotIn("gpt-4o", by_id)  # the gateway's aliases for OpenAI names are not exposed
        self.assertTrue(set(before) <= set(by_id))


class ChatTests(MuseCase):
    async def test_chat_is_forwarded_as_it_is_with_the_gateway_key(self):
        await self.enable()
        tools = [{"type": "function", "function": {"name": "f", "parameters": {}}}]
        response = await self.chat("muse-spark-1.3", "hello", user="u1", tools=tools, temperature=0.2)
        self.assertEqual(200, response.status_code)
        self.assertEqual("Hello", response.json()["choices"][0]["message"]["content"])
        sent = next(r for r in self.gateway.requests if r.path == "/v1/chat/completions")
        self.assertEqual("Bearer gateway-key", sent.headers["authorization"])
        self.assertEqual(("muse-spark-1.3", "u1", tools, 0.2), (sent.body["model"], sent.body["user"], sent.body["tools"], sent.body["temperature"]))
        self.assertNotIn("stream", sent.body)

    async def test_chat_stream_is_passed_through_and_ends_once(self):
        await self.enable()
        response = await self.chat("muse-chat", stream=True)
        self.assertEqual(200, response.status_code)
        self.assertEqual("text/event-stream", response.headers["content-type"].split(";")[0])
        lines = [line for line in response.text.split("\n") if line]
        self.assertEqual(self.gateway.stream_lines, lines)
        sent = next(r for r in self.gateway.requests if r.path == "/v1/chat/completions")
        self.assertIs(True, sent.body["stream"])

    async def test_a_stream_that_ends_without_done_still_ends_cleanly(self):
        await self.enable()
        self.gateway.stream_lines = self.gateway.stream_lines[:2]
        text = (await self.chat("muse-chat", stream=True)).text
        self.assertTrue(text.rstrip().endswith("data: [DONE]"))
        self.assertEqual(1, text.count("[DONE]"))

    async def test_gateway_errors_reach_the_client_with_their_status(self):
        await self.enable()
        self.gateway.plan["POST /v1/chat/completions"] = (
            429, {"error": {"message": "quota out", "type": "upstream_error", "code": "upstream_quota_exhausted"}}, {"retry-after": "30"},
        )
        response = await self.chat("muse-chat")
        self.assertEqual(429, response.status_code)
        self.assertEqual("30", response.headers["retry-after"])
        self.assertEqual(("quota out", "upstream_quota_exhausted"), (response.json()["error"]["message"], response.json()["error"]["code"]))
        streamed = await self.chat("muse-chat", stream=True)
        self.assertEqual(429, streamed.status_code)

    async def test_a_rejected_gateway_key_is_a_server_side_fault_not_the_clients(self):
        await self.enable(api_key="wrong")
        response = await self.chat("muse-chat")
        self.assertEqual(502, response.status_code)
        self.assertEqual("provider_auth_failed", response.json()["error"]["code"])
        self.assertNotIn("wrong", response.text)

    async def test_an_unreachable_gateway_is_a_502(self):
        await self.enable()

        def refuse(request):
            raise httpx.ConnectError("refused")

        self.provider._transport = httpx.MockTransport(refuse)
        await self.provider.close()
        for stream in (False, True):
            response = await self.chat("muse-chat", stream=stream)
            self.assertEqual((502, "provider_unreachable"), (response.status_code, response.json()["error"]["code"]))


class MediaTests(MuseCase):
    async def test_an_image_request_becomes_a_gateway_image_call_and_a_markdown_link_on_this_server(self):
        await self.enable()
        body = {"model": "muse-image", "size": "16:9", "n": 2, "messages": [{"role": "user", "content": [
            {"type": "text", "text": "a red fox"},
            {"type": "image_url", "image_url": {"url": "data:image/png;base64,AAAA"}},
            {"type": "image_url", "image_url": {"url": "https://example.test/x.png"}},
        ]}]}
        response = await self.client.post("/v1/chat/completions", json=body, headers={"Authorization": f"Bearer {MASTER}"})
        self.assertEqual(200, response.status_code, response.text)
        content = response.json()["choices"][0]["message"]["content"]
        self.assertEqual("![Generated Image](http://test/media/muse/img_aaa.png)", content)
        sent = next(r for r in self.gateway.requests if r.path == "/v1/images/generations")
        self.assertEqual(
            {"model": "muse-image", "prompt": "a red fox", "response_format": "url", "size": "16:9", "n": 2,
             "image": ["data:image/png;base64,AAAA", "https://example.test/x.png"]},
            sent.body,
        )

    async def test_a_video_request_polls_the_task_and_answers_with_a_video_block(self):
        await self.enable()
        response = await self.chat("muse-video", "waves", duration=5)
        self.assertEqual(200, response.status_code, response.text)
        content = response.json()["choices"][0]["message"]["content"]
        self.assertEqual("```html\n<video src='http://test/media/muse/vid_bbb.mp4' controls></video>\n```", content)
        created = next(r for r in self.gateway.requests if r.method == "POST" and r.path == "/v1/videos")
        self.assertEqual({"model": "muse-video", "prompt": "waves", "duration": 5}, created.body)
        self.assertEqual(3, self.gateway.video_polls)

    async def test_the_studio_form_fields_reach_the_gateway_as_size_and_duration(self):
        await self.enable()
        studio = {"imageConfig": {"aspectRatio": "9:16"}, "videoConfig": {"aspectRatio": "1:1", "durationSeconds": 8}}
        await self.chat("muse-image", "a fox", generationConfig=studio)
        await self.chat("muse-video", "waves", generationConfig=studio)
        image = next(r for r in self.gateway.requests if r.path == "/v1/images/generations")
        video = next(r for r in self.gateway.requests if r.method == "POST" and r.path == "/v1/videos")
        self.assertEqual("9:16", image.body["size"])
        self.assertEqual(("1:1", 8), (video.body["size"], video.body["duration"]))

    async def test_an_explicit_size_wins_over_the_studio_fields(self):
        await self.enable()
        await self.chat("muse-image", "a fox", size="4:3", generationConfig={"imageConfig": {"aspectRatio": "9:16"}})
        image = next(r for r in self.gateway.requests if r.path == "/v1/images/generations")
        self.assertEqual("4:3", image.body["size"])

    async def test_a_media_stream_reports_progress_then_the_link(self):
        await self.enable()
        response = await self.chat("muse-video", "waves", stream=True)
        self.assertEqual(200, response.status_code)
        events = [json.loads(line[6:]) for line in response.text.split("\n") if line.startswith("data: ") and "[DONE]" not in line]
        progress = [e["choices"][0]["delta"]["reasoning_content"] for e in events if "reasoning_content" in e["choices"][0]["delta"]]
        self.assertEqual(["30%\n", "60%\n", "100%\n"], progress)
        self.assertIn("/media/muse/vid_bbb.mp4", events[-1]["choices"][0]["delta"]["content"])
        self.assertEqual("stop", events[-1]["choices"][0]["finish_reason"])
        self.assertTrue(response.text.rstrip().endswith("data: [DONE]"))

    async def test_a_failed_video_task_is_a_502_with_the_gateways_reason(self):
        await self.enable()
        self.gateway.plan["GET /v1/videos/task_1"] = (200, {"id": "task_1", "status": "failed", "error": {"message": "refused by muse"}}, {})
        response = await self.chat("muse-video", "waves")
        self.assertEqual((502, "refused by muse"), (response.status_code, response.json()["error"]["message"]))

    async def test_a_media_failure_after_a_stream_started_is_an_error_event(self):
        await self.enable()
        self.gateway.plan["GET /v1/videos/task_1"] = (200, {"id": "task_1", "status": "failed", "error": "boom"}, {})
        response = await self.chat("muse-video", "waves", stream=True)
        self.assertEqual(200, response.status_code)
        errors = [json.loads(line[6:]) for line in response.text.split("\n") if line.startswith('data: {"error"')]
        self.assertEqual("boom", errors[0]["error"]["message"])
        self.assertTrue(response.text.rstrip().endswith("data: [DONE]"))

    async def test_an_empty_prompt_is_a_400_before_anything_is_sent(self):
        await self.enable()
        for stream in (False, True):
            response = await self.chat("muse-image", "   ", stream=stream)
            self.assertEqual((400, "empty_prompt"), (response.status_code, response.json()["error"]["code"]))
        self.assertEqual([], [r for r in self.gateway.requests if r.path.startswith("/v1/images")])

    async def test_the_media_route_streams_the_gateways_file_and_hides_everything_else(self):
        await self.enable()
        response = await self.client.get("/media/muse/img_aaa.png")
        self.assertEqual((200, b"\x89PNG-bytes", "image/png"), (response.status_code, response.content, response.headers["content-type"]))
        self.assertEqual(404, (await self.client.get("/media/muse/missing.png")).status_code)
        self.assertEqual(0, len([r for r in self.gateway.requests if r.path == "/v1/media/%2e%2e"]))
        before = len(self.gateway.requests)
        for bad in ("..%2Fadmin%2Faccounts", "a b", "x" * 200, "%2E%2E", "%2E", ".hidden"):
            self.assertEqual(404, (await self.client.get(f"/media/muse/{bad}")).status_code, bad)
        self.assertEqual(before, len(self.gateway.requests))
        await self.store.save("muse", enabled=False)
        self.assertEqual(404, (await self.client.get("/media/muse/img_aaa.png")).status_code)


class StudioContractTests(MuseCase):
    async def test_nothing_is_offered_to_the_studio_while_the_provider_is_off(self):
        self.assertEqual([], self.provider.studio_contracts())

    async def test_the_studio_gets_an_image_and_a_video_contract_of_the_same_shape_as_flows(self):
        await self.enable()
        contracts = {c["id"]: c for c in self.provider.studio_contracts()}
        self.assertEqual({"muse-image", "muse-video"}, set(contracts))
        for contract in contracts.values():
            self.assertTrue(contract["listed"])
            names = list(contract["parameters"])
            for variant in contract["variants"]:
                self.assertEqual(contract["id"], variant["id"])
                for name in names:
                    self.assertIn(variant[name], contract["parameters"][name]["values"])
            combos = {tuple(v[name] for name in names) for v in contract["variants"]}
            self.assertEqual(len(combos), len(contract["variants"]), "every combination exactly once")
            self.assertEqual(len(combos), math.prod(len(contract["parameters"][n]["values"]) for n in names))
            for name, value in contract["defaults"].items():
                self.assertIn(value, contract["parameters"][name]["values"])
        self.assertEqual("generationConfig.imageConfig", contracts["muse-image"]["config_path"])
        self.assertEqual(4, contracts["muse-image"]["variants"][0]["max_images"])
        self.assertEqual(1, contracts["muse-video"]["variants"][0]["max_images"])


class AccessAndLogTests(MuseCase):
    async def make_key(self, allowed):
        response = await self.client.post(
            "/api/client-keys",
            json={"name": "acme", "rate_limit_per_minute": 0, "max_concurrent": 0, "allowed_models": allowed},
            headers=self.admin_headers(),
        )
        self.assertEqual(200, response.status_code, response.text)
        return response.json()["api_key"], response.json()["client_key"]["id"]

    async def test_a_client_keys_allow_list_decides_which_muse_models_it_may_use(self):
        await self.enable()
        key, _ = await self.make_key(["muse-chat"])
        self.assertEqual(200, (await self.chat("muse-chat", key=key)).status_code)
        denied = await self.chat("muse-image", key=key)
        self.assertEqual((403, "model_not_allowed"), (denied.status_code, denied.json()["error"]["code"]))
        listed = {m["id"] for m in (await self.client.get("/v1/models", headers={"Authorization": f"Bearer {key}"})).json()["data"]}
        self.assertEqual({"muse-chat"}, listed)

    async def test_a_kind_pattern_allows_a_whole_kind_of_muse_models(self):
        await self.enable()
        key, _ = await self.make_key(["type:image"])
        self.assertEqual(200, (await self.chat("muse-image", key=key)).status_code)
        self.assertEqual(403, (await self.chat("muse-video", key=key)).status_code)
        self.assertEqual(403, (await self.chat("muse-chat", key=key)).status_code)

    async def test_a_key_can_be_limited_to_muse_models_before_the_provider_is_even_on(self):
        key, _ = await self.make_key(["muse-*"])
        self.assertTrue(key)

    async def test_requests_are_logged_with_model_prompt_key_and_outcome(self):
        await self.enable()
        key, key_id = await self.make_key([])
        await self.chat("muse-chat", "tell me a joke", key=key)
        await self.chat("muse-image", "a red fox")
        self.gateway.plan["POST /v1/videos"] = (500, {"error": {"message": "down", "code": "upstream_error"}}, {})
        await self.chat("muse-video", "waves")
        rows = {row["operation"]: row for row in await self.log_rows()}
        self.assertEqual({"muse_chat", "muse_image", "muse_video"}, set(rows))
        chat = rows["muse_chat"]
        self.assertEqual((200, "muse-chat", "tell me a joke", key_id), (chat["status_code"], chat["model"], chat["prompt_excerpt"], chat["client_key_id"]))
        self.assertEqual((200, None), (rows["muse_image"]["status_code"], rows["muse_image"]["client_key_id"]))
        self.assertEqual(500, rows["muse_video"]["status_code"])
        detail = await self.db.get_log_detail(rows["muse_video"]["id"])
        self.assertEqual("down", json.loads(detail["response_body"])["error"]["message"])
        self.assertEqual("muse", json.loads(detail["response_body"])["provider"])

    async def test_a_streamed_request_is_logged_running_then_finished(self):
        await self.enable()
        await self.chat("muse-chat", "stream me", stream=True)
        row = (await self.log_rows())[0]
        self.assertEqual((200, "completed", "Hello"), (row["status_code"], row["status_text"], json.loads((await self.db.get_log_detail(row["id"]))["response_body"])["content"]))


class JobTests(MuseCase):
    async def submit(self, model, prompt="a red fox", key=MASTER):
        return await self.client.post(
            "/v1/jobs", json={"model": model, "messages": [{"role": "user", "content": prompt}]},
            headers={"Authorization": f"Bearer {key}", "Idempotency-Key": f"k-{model}-{uuid.uuid4().hex}"},
        )

    async def wait(self, job_id, key=MASTER):
        for _ in range(300):
            body = (await self.client.get(f"/v1/jobs/{job_id}", headers={"Authorization": f"Bearer {key}"})).json()
            if body["status"] in {"succeeded", "failed"}:
                return body
            await asyncio.sleep(0.01)
        self.fail(f"job did not finish: {body}")

    async def test_a_muse_video_runs_as_a_job_and_logs_under_the_job_id(self):
        await self.enable()
        response = await self.submit("muse-video", "waves")
        self.assertEqual(202, response.status_code, response.text)
        job = await self.wait(response.json()["id"])
        self.assertEqual("succeeded", job["status"], job)
        self.assertIn("/media/muse/vid_bbb.mp4", json.dumps(job["result"]))
        row = (await self.log_rows())[0]
        self.assertEqual((response.json()["id"], "muse_video"), (row["job_id"], row["operation"]))
        self.assertEqual([], self.flow_calls)

    async def test_a_failing_muse_job_ends_failed_with_the_error(self):
        await self.enable()
        self.gateway.plan["POST /v1/images/generations"] = (500, {"error": {"message": "no image"}}, {})
        job = await self.wait((await self.submit("muse-image")).json()["id"])
        self.assertEqual("failed", job["status"])
        self.assertIn("no image", json.dumps(job))

    async def test_a_flow_job_is_unchanged_with_the_provider_on(self):
        await self.enable()
        job = await self.wait((await self.submit(FLOW_MODEL)).json()["id"])
        self.assertEqual("succeeded", job["status"])
        self.assertEqual([FLOW_MODEL], self.flow_calls)

    async def test_a_muse_job_is_refused_for_a_key_that_may_not_use_the_model(self):
        await self.enable()
        made = await self.client.post("/api/client-keys", json={"name": "k", "allowed_models": ["muse-chat"]}, headers=self.admin_headers())
        response = await self.submit("muse-video", key=made.json()["api_key"])
        self.assertEqual(403, response.status_code)


class AdminTests(MuseCase):
    async def test_settings_are_saved_without_ever_returning_a_secret(self):
        before = (await self.client.get("/api/providers/muse", headers=self.admin_headers())).json()
        self.assertEqual((False, "http://127.0.0.1:18610", False), (before["enabled"], before["base_url"], before["has_api_key"]))
        saved = await self.client.put(
            "/api/providers/muse", headers=self.admin_headers(),
            json={"enabled": True, "base_url": "http://muse.test/", "api_key": "s3cret-key", "admin_key": "adm1n-key", "video_timeout": 120},
        )
        body = saved.json()
        self.assertEqual((True, "http://muse.test", True, True, 120), (body["enabled"], body["base_url"], body["has_api_key"], body["has_admin_key"], body["video_timeout"]))
        self.assertNotIn("s3cret", saved.text + (await self.client.get("/api/providers/muse", headers=self.admin_headers())).text)
        await self.client.put("/api/providers/muse", headers=self.admin_headers(), json={"base_url": "http://other.test"})
        kept = self.provider.settings()
        self.assertEqual(("s3cret-key", "adm1n-key", "http://other.test"), (kept["api_key"], kept["admin_key"], kept["base_url"]))
        await self.client.put("/api/providers/muse", headers=self.admin_headers(), json={"api_key": ""})
        self.assertEqual("", self.provider.settings()["api_key"])

    async def test_settings_survive_a_restart(self):
        await self.client.put("/api/providers/muse", headers=self.admin_headers(), json={"enabled": True, "base_url": "http://muse.test", "api_key": "k"})
        reloaded = ProviderSettingsStore(self.db)
        await reloaded.load()
        self.assertEqual((True, "k"), (reloaded.get("muse")["enabled"], reloaded.get("muse")["config"]["api_key"]))

    async def test_bad_settings_are_refused_and_change_nothing(self):
        for payload in ({"base_url": "ftp://x"}, {"base_url": "http://user:pw@x"}, {"base_url": "http://x?k=1"}, {"video_timeout": 5},
                        {"video_timeout": True}, {"api_key": "has space"}, {"unknown": 1}):
            response = await self.client.put("/api/providers/muse", headers=self.admin_headers(), json=payload)
            self.assertIn(response.status_code, (400, 422), payload)
        self.assertEqual(("http://127.0.0.1:18610", False), (self.provider.settings()["base_url"], self.provider.enabled()))

    async def test_the_admin_routes_need_an_admin_session(self):
        for method, path in (("GET", "/api/providers/muse"), ("PUT", "/api/providers/muse"), ("POST", "/api/providers/muse/test"),
                             ("GET", "/api/providers/muse/accounts"), ("POST", "/api/providers/muse/login")):
            response = await self.client.request(method, path, json={})
            self.assertIn(response.status_code, (401, 403), path)

    async def test_the_test_button_reports_each_check_separately(self):
        await self.enable()
        result = (await self.client.post("/api/providers/muse/test", headers=self.admin_headers())).json()
        self.assertEqual((True, True, True, "mock"), (result["reachable"], result["api_key_ok"], result["admin_key_ok"], result["driver"]))
        self.assertEqual(["muse-chat", "muse-image", "muse-video"], result["models"])
        await self.enable(api_key="wrong")
        wrong = (await self.client.post("/api/providers/muse/test", headers=self.admin_headers())).json()
        self.assertEqual((True, False, False), (wrong["reachable"], wrong["api_key_ok"], wrong["admin_key_ok"]))
        await self.enable(base_url="http://nowhere.test")
        self.provider._transport = httpx.MockTransport(lambda request: (_ for _ in ()).throw(httpx.ConnectError("x")))
        await self.provider.close()
        down = (await self.client.post("/api/providers/muse/test", headers=self.admin_headers())).json()
        self.assertEqual((False, False), (down["reachable"], down["api_key_ok"]))

    async def test_accounts_are_listed_without_cookies(self):
        await self.enable()
        response = await self.client.get("/api/providers/muse/accounts", headers=self.admin_headers())
        account = response.json()["accounts"][0]
        self.assertEqual(("me@example.test", "active", 1000, True), (account["label"], account["status"], account["session_expires"], account["proxy"]))
        self.assertEqual({"plan": "Free plan", "used_percent": 5.0, "resets": "Dec 8", "extra_left": "1B tokens left", "checked_at": 7.0}, account["quota"])
        self.assertEqual({"video": 9999999999.0}, account["blocked"], "a block that has ended is not shown")
        self.assertNotIn("secret-vm", response.text)
        self.assertNotIn("hatch_sess", response.text)
        self.assertNotIn("socks5", response.text)

    async def test_quota_is_read_from_the_gateway_and_a_refresh_asks_it_to_read_the_page_again(self):
        await self.enable()
        cached = await self.client.post("/api/providers/muse/accounts/acc_1/quota", headers=self.admin_headers())
        self.assertEqual((200, None), (cached.status_code, cached.json()["quota"]), "no reading yet is null, not an error")
        fresh = await self.client.post("/api/providers/muse/accounts/acc_1/quota?refresh=true", headers=self.admin_headers())
        self.assertEqual({"plan": "Pro", "used_percent": 40.0, "resets": "Dec 9", "extra_left": None, "checked_at": None}, fresh.json()["quota"])
        paths = [str(r.path) for r in self.gateway.requests if r.path.endswith("/quota")]
        self.assertEqual(2, len(paths))

    async def test_a_quota_request_for_something_that_is_not_an_account_id_never_reaches_the_gateway(self):
        await self.enable()
        before = len(self.gateway.requests)
        response = await self.client.post("/api/providers/muse/accounts/..%2Fstatus/quota", headers=self.admin_headers())
        self.assertIn(response.status_code, (404, 422))
        self.assertEqual(before, len(self.gateway.requests))

    async def test_the_admin_key_is_used_for_the_gateways_admin_routes_and_falls_back_to_the_api_key(self):
        await self.enable(admin_key="gateway-key")
        await self.client.post("/api/providers/muse/login", headers=self.admin_headers(), json={"label": "me", "timeout": 60})
        login = next(r for r in self.gateway.requests if r.path == "/admin/login" and r.method == "POST")
        self.assertEqual(({"label": "me", "timeout": 60}, "Bearer gateway-key"), (login.body, login.headers["authorization"]))
        status = (await self.client.get("/api/providers/muse/login", headers=self.admin_headers())).json()
        self.assertEqual("waiting", status["status"])
        cancelled = await self.client.delete("/api/providers/muse/login", headers=self.admin_headers())
        self.assertEqual(200, cancelled.status_code)

    async def test_a_down_gateway_makes_the_account_list_a_502_not_a_crash(self):
        await self.enable()
        self.provider._transport = httpx.MockTransport(lambda request: (_ for _ in ()).throw(httpx.ConnectError("x")))
        await self.provider.close()
        response = await self.client.get("/api/providers/muse/accounts", headers=self.admin_headers())
        self.assertEqual((502, False), (response.status_code, response.json()["success"]))

    async def test_an_account_is_added_from_pasted_cookies_in_any_of_the_three_formats(self):
        await self.enable()
        formats = (
            "hatch_sess=aaa; hatch_native_auth_device=bbb",
            {"hatch_sess": "aaa", "hatch_native_auth_device": "bbb"},
            [{"name": "hatch_sess", "value": "aaa"}, {"name": "hatch_native_auth_device", "value": "bbb"}],
        )
        for cookies in formats:
            response = await self.client.post("/api/providers/muse/accounts", headers=self.admin_headers(), json={"label": "me", "cookies": cookies})
            self.assertEqual(200, response.status_code, response.text)
            body = response.json()
            self.assertEqual((True, "acc_new", "me", []), (body["created"], body["account"]["id"], body["account"]["label"], body["missing_cookies"]))
            self.assertNotIn("aaa", response.text)
            self.assertNotIn("cookies", body["account"])
        sent = [r for r in self.gateway.requests if r.path == "/admin/accounts/import"]
        self.assertEqual(formats[0], sent[0].body["cookies"])
        self.assertEqual("Bearer gateway-key", sent[0].headers["authorization"])

    async def test_cookies_that_belong_to_a_known_account_refresh_it(self):
        await self.enable()
        response = await self.client.post("/api/providers/muse/accounts", headers=self.admin_headers(),
                                          json={"cookies": "hatch_sess=a; hatch_native_auth_device=known-device"})
        self.assertEqual((False, "acc_1"), (response.json()["created"], response.json()["account"]["id"]))

    async def test_missing_cookies_are_refused_with_the_gateways_reason_and_bad_input_is_rejected_here(self):
        await self.enable()
        refused = await self.client.post("/api/providers/muse/accounts", headers=self.admin_headers(), json={"cookies": "hatch_sess=a"})
        self.assertEqual((400, False), (refused.status_code, refused.json()["success"]))
        self.assertIn("hatch_native_auth_device", refused.json()["message"])
        before = len(self.gateway.requests)
        for payload in ({"cookies": ""}, {"cookies": 5}, {"cookies": []}, {"cookies": "x" * 70000}, {"cookies": "a=1", "extra": 1}, {"label": "x" * 101, "cookies": "a=1"}):
            response = await self.client.post("/api/providers/muse/accounts", headers=self.admin_headers(), json=payload)
            self.assertEqual(422, response.status_code, str(payload)[:60])
        self.assertEqual(before, len(self.gateway.requests))

    async def test_an_account_can_be_disabled_renamed_reset_renewed_and_deleted(self):
        await self.enable()
        headers = self.admin_headers()
        updated = await self.client.patch("/api/providers/muse/accounts/acc_1", headers=headers, json={"enabled": False, "label": "spare", "proxy": "socks5://u:pw@h:1"})
        self.assertEqual((200, False, "spare", True), (updated.status_code, updated.json()["account"]["enabled"], updated.json()["account"]["label"], updated.json()["account"]["proxy"]))
        self.assertNotIn("pw", updated.text)
        sent = next(r for r in self.gateway.requests if r.method == "PATCH")
        self.assertEqual({"enabled": False, "label": "spare", "proxy": "socks5://u:pw@h:1"}, sent.body)
        self.assertEqual(400, (await self.client.patch("/api/providers/muse/accounts/acc_1", headers=headers, json={})).status_code)
        reset = await self.client.post("/api/providers/muse/accounts/acc_1/reset", headers=headers)
        self.assertEqual("active", reset.json()["account"]["status"])
        renewed = await self.client.post("/api/providers/muse/accounts/acc_1/renew", headers=headers)
        self.assertEqual((False, "muse.ai redirected to login"), (renewed.json()["ok"], renewed.json()["error"]))
        self.assertNotIn("secret", renewed.text)
        deleted = await self.client.delete("/api/providers/muse/accounts/acc_1", headers=headers)
        self.assertEqual((200, "acc_1"), (deleted.status_code, deleted.json()["deleted"]))

    async def test_an_account_id_that_is_not_an_account_id_never_reaches_the_gateway(self):
        await self.enable()
        before = len(self.gateway.requests)
        for bad in ("..%2Flogin", "acc_1%2F..%2Fkeys", "x", "acc_", "acc_" + "a" * 60):
            for method in ("DELETE", "PATCH"):
                response = await self.client.request(method, f"/api/providers/muse/accounts/{bad}", headers=self.admin_headers(), json={"enabled": True})
                self.assertIn(response.status_code, (404, 405, 422), (method, bad))
        self.assertEqual(before, len(self.gateway.requests))

    async def test_account_routes_need_an_admin_session(self):
        for method, path in (("POST", "/api/providers/muse/accounts"), ("PATCH", "/api/providers/muse/accounts/acc_1"),
                             ("DELETE", "/api/providers/muse/accounts/acc_1"), ("POST", "/api/providers/muse/accounts/acc_1/reset"),
                             ("POST", "/api/providers/muse/accounts/acc_1/renew")):
            self.assertIn((await self.client.request(method, path, json={})).status_code, (401, 403, 422), path)


class LocalKeyTests(MuseCase):
    LOCAL = "http://127.0.0.1:18610"

    def key_folder(self, content):
        folder = Path(self.temp.name) / "muse2api"
        (folder / "data").mkdir(parents=True)
        if content is not None:
            (folder / "data" / "api_key").write_text(content, encoding="utf-8")
        patcher = patch("src.providers.muse.local_gateway_folders", lambda: [folder])
        patcher.start()
        self.addCleanup(patcher.stop)
        return folder

    async def save(self, **overrides):
        config = {"base_url": self.LOCAL, "api_key": "typed-by-hand", "admin_key": "", "chat_timeout": 300, "image_timeout": 300, "video_timeout": 900, **overrides}
        await self.store.save("muse", config=config)

    def post(self):
        return self.client.post("/api/providers/muse/key-from-file", headers=self.admin_headers())

    async def test_the_key_in_the_gateways_folder_is_saved_and_never_returned(self):
        folder = self.key_folder("gateway-key\n")
        await self.save()
        response = await self.post()
        self.assertEqual(200, response.status_code, response.text)
        body = response.json()
        self.assertEqual((True, False, str(folder / "data" / "api_key")), (body["has_api_key"], body["admin_key_cleared"], body["key_file"]))
        self.assertTrue(body["probe"]["api_key_ok"] and body["probe"]["admin_key_ok"])
        self.assertNotIn("gateway-key", response.text)
        self.assertEqual("gateway-key", self.provider.settings()["api_key"])
        reloaded = ProviderSettingsStore(self.db)
        await reloaded.load()
        self.assertEqual("gateway-key", reloaded.get("muse")["config"]["api_key"], "it survives a restart")

    async def test_an_admin_key_the_gateway_refuses_is_cleared_but_a_working_one_is_kept(self):
        self.key_folder("gateway-key")
        await self.save(admin_key="typed-wrong")
        body = (await self.post()).json()
        self.assertTrue(body["admin_key_cleared"])
        self.assertEqual(("gateway-key", ""), (self.provider.settings()["api_key"], self.provider.settings()["admin_key"]))
        self.assertTrue(body["probe"]["admin_key_ok"])
        await self.save(admin_key="gateway-key")
        self.assertFalse((await self.post()).json()["admin_key_cleared"])
        self.assertEqual("gateway-key", self.provider.settings()["admin_key"])

    async def test_a_key_the_gateway_refuses_changes_nothing(self):
        self.key_folder("some-other-key")
        await self.save(api_key="gateway-key", admin_key="gateway-key")
        response = await self.post()
        self.assertEqual((409, "key_file_rejected"), (response.status_code, response.json()["code"]))
        self.assertNotIn("some-other-key", response.text)
        self.assertEqual(("gateway-key", "gateway-key"), (self.provider.settings()["api_key"], self.provider.settings()["admin_key"]))

    async def test_a_gateway_that_is_down_changes_nothing_and_says_so(self):
        self.key_folder("gateway-key")
        await self.save()
        self.provider._transport = httpx.MockTransport(lambda request: (_ for _ in ()).throw(httpx.ConnectError("x")))
        await self.provider.close()
        response = await self.post()
        self.assertEqual((502, "provider_unreachable"), (response.status_code, response.json()["code"]))
        self.assertEqual("typed-by-hand", self.provider.settings()["api_key"])

    async def test_a_gateway_on_another_machine_never_has_a_file_read(self):
        self.key_folder("gateway-key")
        await self.save(base_url=GATEWAY)
        response = await self.post()
        self.assertEqual((400, "gateway_not_local"), (response.status_code, response.json()["code"]))
        self.assertEqual("typed-by-hand", self.provider.settings()["api_key"])
        self.assertEqual([], self.gateway.requests)

    async def test_a_missing_or_unusable_file_is_a_404_that_says_where_it_looked(self):
        folder = self.key_folder(None)
        await self.save()
        missing = await self.post()
        self.assertEqual((404, "key_file_not_found"), (missing.status_code, missing.json()["code"]))
        self.assertIn(str(folder), missing.json()["message"])
        (folder / "data" / "api_key").write_text("two words\nand a line", encoding="utf-8")
        self.assertEqual(404, (await self.post()).status_code)
        self.assertEqual("typed-by-hand", self.provider.settings()["api_key"])

    async def test_the_route_needs_an_admin_session(self):
        self.assertIn((await self.client.post("/api/providers/muse/key-from-file")).status_code, (401, 403))


class HelperTests(unittest.TestCase):
    def test_kinds_follow_the_model_name(self):
        self.assertEqual(("chat", "image", "video", "chat"), tuple(model_kind(m) for m in ("muse-chat", "muse-image", "muse-video", "meta.muse-spark-1.3")))

    def test_the_prompt_and_images_come_from_the_last_user_turn_that_has_any(self):
        body = {"messages": [
            {"role": "user", "content": [{"type": "text", "text": "first"}, {"type": "image_url", "image_url": {"url": "u1"}}]},
            {"role": "assistant", "content": "ok"},
            {"role": "user", "content": "second"},
        ]}
        self.assertEqual(("second", []), media_request_parts(body))
        self.assertEqual(("", []), media_request_parts({"messages": [{"role": "system", "content": "x"}]}))
        self.assertEqual(("", []), media_request_parts({}))


if __name__ == "__main__":
    unittest.main()
