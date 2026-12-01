"""FastAPI application initialization"""

import asyncio
import os
import sys
import warnings

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse, Response, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from pathlib import Path

from .core.config import config
from .core.auth import set_client_key_service
from .core.database import Database
from .core.i18n import I18nMiddleware
from .core.monitoring import CONTENT_TYPE_LATEST, render_main_metrics
from .services.flow_client import FlowClient
from .services.proxy_manager import ProxyManager
from .services.token_manager import TokenManager
from .services.managed_browser import ManagedBrowserService
from .services.managed_captcha import ManagedCaptchaService
from .core.model_resolver import get_known_model_names
from .services.client_keys import ClientKeyService
from .services.load_balancer import LoadBalancer
from .services.jobs import JobManager
from .services.alerts import AlertService
from .services.catalog_monitor import CatalogMonitor
from .services.log_retention import LogRetention
from .services.credit_ledger import CreditLedger
from .services.concurrency_manager import ConcurrencyManager
from .services.generation_handler import GenerationHandler, MODEL_CONFIG
from .api import routes, admin, browser_sessions, browser_desktop, jobs as jobs_api
from .api import provider_admin, provider_chat
from .providers.muse import MuseProvider
from .providers.request_log import RequestRecorder
from .providers.settings import ProviderSettingsStore


_LOCAL_NO_PROXY_HOSTS = ("127.0.0.1", "localhost", "::1")


def _configure_stdio_utf8() -> None:
    for stream_name in ("stdout", "stderr"):
        stream = getattr(sys, stream_name, None)
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def _configure_local_no_proxy() -> None:
    for env_name in ("NO_PROXY", "no_proxy"):
        raw_value = str(os.environ.get(env_name, "") or "")
        entries = [
            item.strip()
            for item in raw_value.replace(";", ",").split(",")
            if item.strip()
        ]
        normalized = {item.lower() for item in entries}
        changed = False
        for host in _LOCAL_NO_PROXY_HOSTS:
            if host.lower() not in normalized:
                entries.append(host)
                normalized.add(host.lower())
                changed = True
        if changed or not raw_value:
            os.environ[env_name] = ",".join(entries)


def _configure_asyncio_policy() -> None:
    if os.name != "nt":
        return
    policy_cls = getattr(asyncio, "WindowsProactorEventLoopPolicy", None)
    if policy_cls is None:
        return
    try:
        if not isinstance(asyncio.get_event_loop_policy(), policy_cls):
            asyncio.set_event_loop_policy(policy_cls())
    except Exception:
        pass


def _suppress_known_runtime_warnings() -> None:
    warnings.filterwarnings(
        "ignore",
        message=r".*Proactor event loop does not implement add_reader family of methods required.*",
        category=RuntimeWarning,
    )


def _configure_process_runtime() -> None:
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    _configure_stdio_utf8()
    _configure_local_no_proxy()
    _configure_asyncio_policy()
    _suppress_known_runtime_warnings()


_configure_process_runtime()


def _warn_about_exposure() -> None:
    from .api.admin import DEFAULT_API_KEYS
    from .core.auth import AuthManager

    if AuthManager.default_password_active:
        print("[security] The admin password is still the default; the console asks for a new one at the next sign-in.", flush=True)
    if str(config.api_key or "") in DEFAULT_API_KEYS:
        print("[security] The master API key is still the default; change it in the console.", flush=True)
    if str(config.server_host or "").strip() in {"", "0.0.0.0", "::"}:
        print(
            f"[security] Listening on every network interface (port {config.server_port}). "
            "Set server.host to 127.0.0.1 if only this machine needs access.",
            flush=True,
        )


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    # Startup
    print("=" * 60)
    print("Flow2API Starting...")
    print("=" * 60)

    # Get config from setting.toml
    config_dict = config.get_raw_config()

    # Check if database exists (determine if first startup)
    is_first_startup = not db.db_exists()

    # Initialize database tables structure
    await db.init_db()

    # Handle database initialization based on startup type
    if is_first_startup:
        print(
            "First startup detected. Initializing database and configuration from setting.toml..."
        )
        await db.init_config_from_toml(config_dict, is_first_startup=True)
        print("Database and configuration initialized successfully.")
    else:
        print("Existing database detected. Checking for missing tables and columns...")
        await db.check_and_migrate_db(config_dict)
        print("Database migration check completed.")

    # 启动时统一把数据库配置同步到内存，避免 personal/brower 相关运行时配置遗漏。
    await db.reload_config_to_memory()
    _warn_about_exposure()
    await managed_browser.initialize()
    await client_keys.initialize()
    client_keys.start()
    await job_manager.start()
    await alert_service.start()
    catalog_monitor.start()
    log_retention.start()
    await provider_store.load()
    generation_handler.file_cache.set_timeout(config.cache_timeout)
    cache_cleanup_enabled = await generation_handler.file_cache.refresh_cleanup_task()
    captcha_config = await db.get_captcha_config()

    # 尽量在浏览器服务启动前就拿到 token 快照，后续并发管理和预热共用。
    tokens = await token_manager.get_all_tokens()

    # Initialize browser captcha service if needed
    browser_service = None
    if captcha_config.captcha_method == "personal":
        from .services.browser_captcha_personal import (
            BrowserCaptchaService,
            PERSONAL_POOL_MAX_TOTAL_RESIDENT_TABS,
            resolve_effective_browser_count,
            resolve_effective_personal_max_resident_tabs,
        )

        browser_service = await BrowserCaptchaService.get_instance(db)
        print("Browser captcha service initialized (nodriver mode)")

        warmup_limit = max(
            1,
            min(
            PERSONAL_POOL_MAX_TOTAL_RESIDENT_TABS,
            resolve_effective_browser_count(config.browser_count)
                * resolve_effective_personal_max_resident_tabs(
                    config.personal_max_resident_tabs
                ),
            ),
        )
        warmup_project_ids = await token_manager.get_personal_warmup_project_ids(
            tokens=tokens,
            limit=warmup_limit,
        )

        warmed_slots = []
        warmup_error = None
        try:
            warmed_slots = await browser_service.warmup_resident_tabs(
                warmup_project_ids,
                limit=warmup_limit,
            )
        except Exception as e:
            warmup_error = e
            print(f"Browser captcha resident warmup failed: {type(e).__name__}: {e}")
        if warmed_slots:
            print(
                f"Browser captcha shared resident tabs warmed "
                f"({len(warmed_slots)} slot(s), limit={warmup_limit})"
            )
        elif warmup_error is not None:
            print("Browser captcha resident warmup skipped for this startup")
        elif tokens:
            print("Browser captcha resident warmup skipped: no tab warmed successfully")
        else:
            # 没有任何可用 token 时，打开登录窗口供用户手动操作
            await browser_service.open_login_window()
            print("No active token found, opened login window for manual setup")
    elif captcha_config.captcha_method == "browser":
        from .services.browser_captcha import BrowserCaptchaService

        browser_service = await BrowserCaptchaService.get_instance(db)
        await browser_service.warmup_browser_slots()
        print("Browser captcha service initialized (headed mode)")

    # Initialize concurrency manager
    await concurrency_manager.initialize(tokens)

    if config.captcha_method == "remote_browser":
        try:
            warmed_projects = await flow_client.prefill_remote_browser_for_tokens(
                tokens, action="IMAGE_GENERATION"
            )
            print(
                f"Remote browser pool prefill started for {warmed_projects} project(s)"
            )
        except Exception as e:
            print(f"Remote browser pool prefill failed: {e}")

    # Start 429 auto-unban task
    import asyncio

    async def auto_unban_task():
        """Every 5 minutes: bring back accounts whose rest is over (429 bans after 12 h, error bans after 30 min)."""
        while True:
            try:
                await asyncio.sleep(300)
                await token_manager.auto_unban_429_tokens()
                await token_manager.auto_recover_error_bans()
            except Exception as e:
                print(f"Auto-unban task error: {e}")

    auto_unban_task_handle = asyncio.create_task(auto_unban_task())
    token_manager.start_protocol_refresher()

    print("Database initialized")
    print(f"Total tokens: {len(tokens)}")
    print(
        f"Cache: {'Enabled' if config.cache_enabled else 'Disabled'} (timeout: {config.cache_timeout}s)"
    )
    if cache_cleanup_enabled:
        print("File cache cleanup task started")
    else:
        print("File cache cleanup task disabled (timeout <= 0)")
    print("429 auto-unban task started (runs every hour)")
    print("Protocol token refresher started (runs every minute)")
    print(f"Server running on http://{config.server_host}:{config.server_port}")
    print("=" * 60)

    yield

    # Shutdown
    print("Flow2API Shutting down...")
    # Stop file cache cleanup task
    await generation_handler.file_cache.stop_cleanup_task()
    # Stop auto-unban task
    auto_unban_task_handle.cancel()
    try:
        await auto_unban_task_handle
    except asyncio.CancelledError:
        pass
    await token_manager.stop_protocol_refresher()
    await managed_captcha.close()
    await job_manager.close()
    await catalog_monitor.close()
    await log_retention.close()
    await provider_chat.registry.close()
    await alert_service.close()
    await client_keys.close()
    await managed_browser.shutdown()
    # Close browser if initialized
    if browser_service:
        await browser_service.close()
        print("Browser captcha service closed")
    print("File cache cleanup task stopped")
    print("429 auto-unban task stopped")
    print("Protocol token refresher stopped")


# Initialize components
db = Database()
proxy_manager = ProxyManager(db)
flow_client = FlowClient(proxy_manager, db)
token_manager = TokenManager(db, flow_client)
managed_browser = ManagedBrowserService(db, token_manager)
token_manager.managed_browser = managed_browser
managed_captcha = ManagedCaptchaService(managed_browser)
flow_client.managed_captcha = managed_captcha
client_keys = ClientKeyService(db)
job_manager = JobManager(db)
set_client_key_service(client_keys)
client_keys.known_models = lambda: get_known_model_names(MODEL_CONFIG) | provider_chat.registry.known_models()
concurrency_manager = ConcurrencyManager()
load_balancer = LoadBalancer(token_manager, concurrency_manager)
generation_handler = GenerationHandler(
    flow_client,
    token_manager,
    load_balancer,
    db,
    concurrency_manager,
    proxy_manager,  # 添加 proxy_manager 参数
)
credit_ledger = CreditLedger(db, token_manager, client_keys)
generation_handler.credit_ledger = credit_ledger
alert_service = AlertService(db, token_manager.get_all_tokens)
log_retention = LogRetention(db)
managed_captcha.alerts = alert_service
token_manager.alerts = alert_service


async def _fetch_flow_model_table() -> list:
    """Flow's model table (RPC HTrJv): read-only, answered to any signed-in account.

    An account whose Google session has lapsed answers 401, so try each active account in turn.
    """
    tokens = [token for token in await token_manager.get_active_tokens() if token.google_cookies]
    if not tokens:
        raise RuntimeError("no active account with a Google session")
    failure: Exception = RuntimeError("no account could read the model table")
    for token in tokens:
        try:
            return await flow_client._current_rpc(
                rpc_id="HTrJv", argument=[], google_cookies=token.google_cookies,
                token_id=token.id, project_id=token.current_project_id,
            )
        except Exception as exc:  # noqa: BLE001 - try the next account
            failure = exc
    raise failure


catalog_monitor = CatalogMonitor(
    db, _fetch_flow_model_table, lambda: MODEL_CONFIG, alert_service,
    interval_hours=float(os.environ.get("FLOW2API_CATALOG_CHECK_HOURS", "24") or 24),
)

# Set dependencies
routes.set_generation_handler(generation_handler)
admin.set_dependencies(token_manager, proxy_manager, db, concurrency_manager)
admin.set_client_key_service(client_keys)
admin.set_monitoring_services(
    credit_ledger=credit_ledger, alert_service=alert_service,
    catalog_monitor=catalog_monitor, managed_captcha=managed_captcha,
    log_retention=log_retention,
)
jobs_api.set_job_manager(job_manager)

# Providers other than Flow: off until switched on in the console, and they never touch the Flow path.
provider_store = ProviderSettingsStore(db)
provider_chat.registry.register(MuseProvider(provider_store))
provider_chat.set_recorder(RequestRecorder(db, "muse"))
provider_admin.set_store(provider_store)

# Create FastAPI app
app = FastAPI(
    title="Flow2API",
    description="OpenAI-compatible API for Google VideoFX (Veo)",
    version="1.0.0",
    lifespan=lifespan,
)
app.state.managed_browser = managed_browser

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(I18nMiddleware)

# Include routers
app.include_router(routes.router)
app.include_router(admin.router)
app.include_router(browser_sessions.router)
app.include_router(browser_desktop.router)
app.include_router(jobs_api.router)
app.include_router(provider_admin.router)

# Static files - serve tmp directory for cached files
tmp_dir = Path(__file__).parent.parent / "tmp"
tmp_dir.mkdir(exist_ok=True)
app.mount("/tmp", StaticFiles(directory=str(tmp_dir)), name="tmp")

# HTML routes for frontend
static_path = Path(__file__).parent.parent / "static"
app.mount(
    "/static/locales",
    StaticFiles(directory=str(static_path / "locales")),
    name="locales",
)
_STATIC_PAGE_NO_CACHE_HEADERS = {
    "Cache-Control": "no-store, no-cache, must-revalidate",
    "Pragma": "no-cache",
    "Expires": "0",
}


def _static_page_response(file_path: Path) -> FileResponse:
    return FileResponse(str(file_path), headers=_STATIC_PAGE_NO_CACHE_HEADERS)


@app.get("/static/i18n.js", include_in_schema=False)
async def i18n_script():
    return FileResponse(
        str(static_path / "i18n.js"),
        media_type="application/javascript",
        headers=_STATIC_PAGE_NO_CACHE_HEADERS,
    )


@app.get("/static/integration.js", include_in_schema=False)
async def integration_script():
    return FileResponse(
        str(static_path / "integration.js"),
        media_type="application/javascript",
        headers=_STATIC_PAGE_NO_CACHE_HEADERS,
    )


@app.get("/static/integration-recipes.js", include_in_schema=False)
async def integration_recipes_script():
    return FileResponse(
        str(static_path / "integration-recipes.js"),
        media_type="application/javascript",
        headers=_STATIC_PAGE_NO_CACHE_HEADERS,
    )


@app.get("/static/managed-browser.js", include_in_schema=False)
async def managed_browser_script():
    return FileResponse(
        str(static_path / "managed-browser.js"),
        media_type="application/javascript",
        headers=_STATIC_PAGE_NO_CACHE_HEADERS,
    )


@app.get("/static/browser-desktop.js", include_in_schema=False)
async def browser_desktop_script():
    return FileResponse(
        str(static_path / "browser-desktop.js"),
        media_type="application/javascript",
        headers=_STATIC_PAGE_NO_CACHE_HEADERS,
    )


_INSTRUMENT_ASSETS = {
    "instrument.css": "text/css",
    "instrument-utilities.css": "text/css",
    "client-keys.css": "text/css",
    "client-keys.js": "application/javascript",
    "operations.js": "application/javascript",
    "skills.js": "application/javascript",
    "logs.js": "application/javascript",
    "muse.js": "application/javascript",
    "provider-tabs.js": "application/javascript",
    "instrument-shell.js": "application/javascript",
    "instrument-access.css": "text/css",
    "instrument-studio.css": "text/css",
}


@app.get("/static/{asset_name}", include_in_schema=False)
async def instrument_asset(asset_name: str):
    """Serve only the shipped UI assets; never expose arbitrary static pages."""
    media_type = _INSTRUMENT_ASSETS.get(asset_name)
    asset_path = static_path / asset_name
    if media_type is None or not asset_path.is_file():
        raise HTTPException(status_code=404, detail="Not found")
    return FileResponse(
        str(asset_path), media_type=media_type,
        headers=_STATIC_PAGE_NO_CACHE_HEADERS,
    )


_CONSOLE_ASSETS = {
    "console.css": "text/css",
    "studio.css": "text/css",
    "app.js": "application/javascript",
    "api.js": "application/javascript",
    "models.js": "application/javascript",
    "studio.js": "application/javascript",
    "request-preview.js": "application/javascript",
    "locales.json": "application/json",
}


@app.get("/static/console/{asset_name}", include_in_schema=False)
async def console_asset(asset_name: str):
    """Serve only the console's own scripts and styles, never its HTML."""
    media_type = _CONSOLE_ASSETS.get(asset_name)
    asset_path = static_path / "console" / asset_name
    if media_type is None or not asset_path.is_file():
        raise HTTPException(status_code=404, detail="Not found")
    return FileResponse(
        str(asset_path), media_type=media_type,
        headers=_STATIC_PAGE_NO_CACHE_HEADERS,
    )


@app.get("/static/fonts/{font_name}", include_in_schema=False)
async def instrument_font(font_name: str):
    if font_name not in {"be-vietnam-pro-regular.ttf", "be-vietnam-pro-semibold.ttf"}:
        raise HTTPException(status_code=404, detail="Not found")
    return FileResponse(
        str(static_path / "fonts" / font_name), media_type="font/ttf",
        headers={"Cache-Control": "public, max-age=86400"},
    )


@app.get("/api/integration/reference")
async def integration_reference(request: Request, token: str = Depends(admin.verify_admin_token)):
    """Complete endpoint contracts, schemas and model capabilities for integration agents."""
    from .core.integration_reference import build_capacity, build_integration_reference

    reference = build_integration_reference(request.app)
    for provider in provider_chat.registry.all():
        reference["model_parameters"] = [*reference["model_parameters"], *provider.studio_contracts()]
    reference["capacity"] = build_capacity(config, await db.get_all_tokens())
    return JSONResponse(
        content=reference,
        headers={"Cache-Control": "no-store"},
    )


@app.get("/", response_class=HTMLResponse)
async def index():
    """Redirect to login page"""
    login_file = static_path / "login.html"
    if login_file.exists():
        return _static_page_response(login_file)
    return HTMLResponse(
        content="<h1>Flow2API</h1><p>Frontend not found</p>", status_code=404
    )


@app.get("/login", response_class=HTMLResponse)
async def login_page():
    """Login page"""
    login_file = static_path / "login.html"
    if login_file.exists():
        return _static_page_response(login_file)
    return HTMLResponse(content="<h1>Login Page Not Found</h1>", status_code=404)


@app.get("/manage", response_class=HTMLResponse)
async def manage_page(request: Request):
    """Management console page"""
    guard_response = _ensure_admin_page_session(request)
    if guard_response is not None:
        return guard_response
    manage_file = static_path / "manage.html"
    if manage_file.exists():
        return _static_page_response(manage_file)
    return HTMLResponse(content="<h1>Management Page Not Found</h1>", status_code=404)


@app.get("/console", response_class=HTMLResponse)
async def console_page(request: Request):
    """Separate admin console (new frontend); the legacy pages stay available."""
    guard_response = _ensure_admin_page_session(request)
    if guard_response is not None:
        return guard_response
    console_file = static_path / "console" / "index.html"
    if console_file.exists():
        return _static_page_response(console_file)
    return HTMLResponse(content="<h1>Console Not Found</h1>", status_code=404)


@app.get("/test", response_class=HTMLResponse)
async def test_page(request: Request):
    """Model testing page"""
    guard_response = _ensure_admin_page_session(request)
    if guard_response is not None:
        return guard_response
    test_file = static_path / "test.html"
    if test_file.exists():
        return _static_page_response(test_file)
    return HTMLResponse(content="<h1>Test Page Not Found</h1>", status_code=404)


@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint for the main Flow2API service."""
    payload = await render_main_metrics(db, concurrency_manager=concurrency_manager)
    return Response(content=payload, media_type=CONTENT_TYPE_LATEST)


def _ensure_admin_page_session(request: Request):
    token = admin.get_admin_token_from_cookie(request)
    if not admin.is_admin_session_token_valid(token):
        return RedirectResponse(url="/login", status_code=302)
    return None
