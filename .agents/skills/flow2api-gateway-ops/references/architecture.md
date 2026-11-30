# Architecture map

Read when you must change behaviour and need to know where it lives.

## Request path

```
client -> src/api/routes.py (/v1/chat/completions, /v1beta/..., /v1/models)
       -> client_keys (rate limit, concurrency, model allow-list)   credit_ledger (monthly budget)
       -> admission_queue (bounded FIFO wait for a free account slot; 429 when full)
       -> load_balancer + token_manager (pick account, refresh AT from ST)
       -> generation_handler (MODEL_CONFIG, option validation, upload, polling, result)
       -> flow_client / flow_current / flow_frontend (batchexecute RPCs to flow.google.com)
              reCAPTCHA token: managed_captcha (account's own Chrome profile, default),
              or browser_captcha*, twocaptcha / yescaptcha etc. (config/setting.toml [captcha])
```

`POST /v1/jobs` (src/api/jobs.py, src/services/jobs.py) runs the same generation asynchronously with `Idempotency-Key` replay (202 / 200 replay / 409 conflict).

## Modules

| Concern | File |
|---|---|
| Model table, option checks, generation/extend/edit flow | `src/services/generation_handler.py` (`MODEL_CONFIG` near line 47) |
| Flow RPC calls, source operation/length lookups | `src/services/flow_client.py`, `flow_current.py`, `flow_frontend.py` |
| Live model table decode/compare (`HTrJv`) | `src/services/flow_catalog.py`, `scripts/flow_catalog.py`, `catalog_monitor.py` |
| Accounts, credits, tier, projects | `src/services/token_manager.py`, `src/core/` (db, config, models) |
| Managed Chrome profile login/sync | `src/services/managed_browser.py`, `manual_login_browser.py`, `src/api/browser_sessions.py` |
| Captcha minted in the profile | `src/services/managed_captcha.py` (`SignedOutError`, stats, diagnostics) |
| Cookie-only login validation | `src/services/protocol_login.py`, `flow_cookies.py` |
| Which account owns a video | `src/services/video_sources.py` (table `video_sources`) |
| Input images already uploaded to Flow | `src/services/upload_cache.py` (table `upload_cache`; `FLOW2API_UPLOAD_CACHE_HOURS`, default 24, 0 = off). Each project in an account's pool of 4 needs its own upload, so a new image misses up to 4 times per account. Request logs show `performance.upload_cache` (hits, misses, `stale_evicted`); a media id Flow rejects (`code=[5]`) is dropped and uploaded again once |
| Request log view (filters, summary, retention) | `src/core/database.py` (`query_request_logs`, `request_log_summary_rows`), `src/services/log_insights.py` (summary, time breakdown), `src/services/log_retention.py` (table `log_retention`, hourly purge), `static/logs.js`. `request_logs` carries `model`, `prompt_excerpt`, `client_key_id`, `job_id` (set from `src/core/request_context.py`); timestamps are UTC |
| Muse provider (muse-* models via a muse2api gateway) | `src/providers/` (`base.py` contract, `registry.py`, `settings.py` table `provider_settings`, `muse.py`, `request_log.py`), `src/api/provider_chat.py` (called from `routes.py` and `jobs.py` only for a model a provider owns), `src/api/provider_admin.py` (`/api/providers/muse*`, public `/media/muse/{name}`), `static/muse.js`. UI: connection settings are a card in the Settings panel of `static/manage.html`, the muse.ai accounts are a section at the bottom of the Tokens panel (no tab of its own), and `provider.studio_contracts()` adds muse-image/muse-video to `model_parameters` of `/api/integration/reference`, which is what the console Studio lists (Studio sends the ratio and length as `generationConfig`; the provider turns them into `size`/`duration`). Off by default; with it off or for any non-`muse-` model the Flow path is untouched. The gateway is a separate process (`~/Projects/muse2api`, `http://127.0.0.1:18610`) |
| Alerts (webhook, edge-triggered) | `src/services/alerts.py` |
| Account rest after repeated errors | `src/services/token_manager.py` (`record_error` sets `ban_reason=consecutive_errors`; `auto_recover_error_bans` re-enables after `FLOW2API_ERROR_BAN_REST_MINUTES`, default 30, 0 = off; the 5-minute task in `src/main.py` runs it and the 429 recovery). What does not count as an account error: `_should_count_token_error` in `generation_handler.py` (risk control, libcurl resets and timeouts, captcha vendor errors). Risk control also puts the account in a memory-only cooldown (`load_balancer.mark_risk_cooldown`, 5 min, tripling, max 1 h) |
| Credits per client/model | `src/services/credit_ledger.py` (table `credit_usage`) |
| Admin API, console | `src/api/admin.py`, `static/manage.html`, `static/*.js`, `static/locales/*` |

## Data (SQLite `data/flow.db`)

`tokens` (accounts; secrets inside), `managed_browser_sessions` (status `ready|needs_login|opening|awaiting_login|syncing`, `error_code`), `request_logs` (progress < 100 and no status = in flight), `jobs` (times are epoch seconds), `video_sources`, `upload_cache` (media id of an input image per account, project and SHA-256), `credit_usage`, `client_keys`, `catalog_snapshot`, `alert_settings`, `admin_config`. Browser profiles live in `data/managed_browser_profiles/token-<token id>/`.

## Project conventions

- User-facing strings go through `static/i18n.js` and `static/locales/`; add a key to every locale file.
- `docs/flow-omni-edit-extend-protocol.md` is the single protocol reference; when you learn a new RPC fact, add it there with the capture date.
