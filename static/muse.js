/* Muse: connect this server to a muse2api gateway (Settings), check it, sign in to muse.ai with Chrome and
 * manage the gateway's accounts (Tokens). manage.html calls MuseView.open(apiRequest) when either panel is
 * shown; nothing touches the server before that. */
(() => {
    'use strict';
    const LOGIN_POLL_MS = 2000;
    const ACTIVE_LOGIN = new Set(['starting', 'waiting']);
    const byId = (id) => document.getElementById(id);
    const STYLE = `
.muse-stack>*+*{margin-top:1.5rem}
.muse-list{list-style:none;margin:0;padding:0}.muse-list>*+*{margin-top:.4rem}
.muse-timeouts{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:.75rem}
.muse-field{display:flex;flex-direction:column;gap:.25rem;font-size:.75rem}
.muse-head{display:flex;flex-wrap:wrap;align-items:flex-end;justify-content:space-between;gap:1rem}
.muse-login{display:flex;flex-wrap:wrap;align-items:flex-end;gap:.75rem}
.muse-label{width:14rem;max-width:100%}
.muse-accounts{padding-top:.25rem}
.muse-add{border:1px solid var(--c-line);border-radius:.5rem;padding:.75rem 1rem}
.muse-add-body>*+*{margin-top:.75rem}.muse-add-body{padding-top:.75rem}
.muse-actions{display:flex;flex-wrap:wrap;gap:.25rem}
.muse-actions button{height:1.75rem;border:1px solid var(--c-line-strong);border-radius:.375rem;padding:0 .5rem;font-size:.75rem;background:transparent;color:inherit;cursor:pointer}
.muse-actions button:hover{background:rgb(127 127 127 / .2)}
.muse-actions button[data-danger]:hover{background:rgb(220 38 38 / .15);color:#f87171}
.muse-hint{display:block;font-size:.7rem;color:#fbbf24}
.muse-accounts p[role=status]:empty,#museSettings p[role=status]:empty{display:none}
@media (max-width:720px){
.muse-table thead{display:none}
.muse-table,.muse-table tbody,.muse-table tr{display:block;width:100%}
.muse-table tr{padding:.5rem .25rem;border-bottom:1px solid var(--c-line)}
.muse-table tr:last-child{border-bottom:0}
.muse-table td{display:flex;align-items:flex-start;justify-content:space-between;gap:1rem;padding:.3rem .75rem!important;text-align:right}
.muse-table td[data-label]::before{content:attr(data-label);flex:none;font-size:.65rem;letter-spacing:.06em;text-transform:uppercase;opacity:.6;text-align:left;padding-top:.15rem}
.muse-table td[colspan]{display:block;text-align:center}
.muse-table .muse-actions{justify-content:flex-end}
}
@media (max-width:640px){.muse-timeouts{grid-template-columns:1fr}}`;
    const style = document.createElement('style');
    style.textContent = STYLE;
    document.head.appendChild(style);
    // Catalog keys that take values carry their parameter names, e.g. "muse.accountsFound {available} {total}".
    const t = (key, params) => I18n.t(key, params);
    const esc = (value) => String(value ?? '').replace(/[&<>"']/g, (ch) => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[ch]));
    const state = {request: null, settings: null, loginTimer: null, clear: {api_key: false, admin_key: false}};

    async function call(path, options) {
        const response = await state.request(path, options);
        if (!response) throw new Error('unauthorized');
        let body = null;
        try { body = await response.json(); } catch (_) { body = null; }
        return {ok: response.ok, status: response.status, body: body || {}};
    }

    const fail = (result) => (result.body && (result.body.message || result.body.detail)) || ('HTTP ' + result.status);
    const say = (id, text, tone) => {
        const node = byId(id);
        if (!node) return;
        node.textContent = text || '';
        node.className = 'min-h-6 text-sm ' + (tone === 'error' ? 'text-destructive' : 'text-muted-foreground');
    };

    function fill(settings) {
        state.settings = settings;
        byId('museEnabled').checked = !!settings.enabled;
        byId('museBaseUrl').value = settings.base_url || '';
        byId('museChatTimeout').value = settings.chat_timeout;
        byId('museImageTimeout').value = settings.image_timeout;
        byId('museVideoTimeout').value = settings.video_timeout;
        for (const [id, has] of [['museApiKey', settings.has_api_key], ['museAdminKey', settings.has_admin_key]]) {
            const input = byId(id);
            input.value = '';
            input.placeholder = has ? t('muse.keySaved') : t('muse.keyEmpty');
        }
        state.clear = {api_key: false, admin_key: false};
        for (const name of ['api_key', 'admin_key']) {
            byId('museClear' + (name === 'api_key' ? 'Api' : 'Admin')).hidden = !settings['has_' + name];
        }
        byId('museModels').textContent = (settings.models || []).join(', ');
        byId('museOffNotice').hidden = !!settings.enabled;
    }

    async function load() {
        try {
            const result = await call('/api/providers/muse');
            if (!result.ok) throw new Error(fail(result));
            fill(result.body);
            if (result.body.has_api_key) { runTest(); loadAccounts(); }
            watchLogin(true);
        } catch (error) {
            say('museStatus', t('muse.loadFailed {error}', {error: error.message}), 'error');
        }
    }

    function collect() {
        const changes = {
            enabled: byId('museEnabled').checked,
            base_url: byId('museBaseUrl').value.trim(),
            chat_timeout: Number(byId('museChatTimeout').value),
            image_timeout: Number(byId('museImageTimeout').value),
            video_timeout: Number(byId('museVideoTimeout').value),
        };
        for (const [name, id] of [['api_key', 'museApiKey'], ['admin_key', 'museAdminKey']]) {
            const value = byId(id).value.trim();
            if (value) changes[name] = value;
            else if (state.clear[name]) changes[name] = '';
        }
        return changes;
    }

    async function save() {
        say('museStatus', t('muse.saving'));
        try {
            const result = await call('/api/providers/muse', {method: 'PUT', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(collect())});
            if (!result.ok) { say('museStatus', t('muse.saveFailed {error}', {error: fail(result)}), 'error'); return; }
            fill(result.body);
            say('museStatus', t('muse.saved'));
            if (result.body.has_api_key) { runTest(); loadAccounts(); } else { state.probe = null; byId('museTestResult').innerHTML = ''; renderAccounts([]); }
        } catch (error) {
            say('museStatus', t('muse.saveFailed {error}', {error: error.message}), 'error');
        }
    }

    // ---- connection check ----

    function line(ok, text, warn) {
        const mark = ok ? '✓' : (warn ? '!' : '✗');
        const tone = ok ? 'text-green-600' : (warn ? 'text-amber-600' : 'text-destructive');
        return `<li class="flex gap-2"><span class="${tone}" aria-hidden="true">${mark}</span><span>${esc(text)}</span></li>`;
    }

    const hint = (text) => `<li class="pl-6 text-xs leading-5 text-muted-foreground">${esc(text)}</li>`;

    function renderProbe(r) {
        const rows = [line(!!r.reachable, r.reachable ? t('muse.reachable') : t('muse.unreachable {error}', {error: r.error || ''}))];
        if (r.reachable) {
            rows.push(line(!!r.api_key_ok, r.api_key_ok ? t('muse.apiKeyOk') : t('muse.apiKeyBad')));
            if (!r.api_key_ok) rows.push(hint(t('muse.apiKeyBadHint')));
            rows.push(line(!!r.admin_key_ok, r.admin_key_ok ? t('muse.adminKeyOk') : t('muse.adminKeyBad')));
            if (r.api_key_ok && !r.admin_key_ok) rows.push(hint(t('muse.adminKeyBadHint')));
            if (r.driver) {
                const mock = r.driver === 'mock';
                rows.push(line(!mock, mock ? t('muse.driverMock') : t('muse.driver {name}', {name: r.driver}), mock));
            }
            if (r.accounts && typeof r.accounts === 'object') {
                const ready = r.accounts.available || 0;
                rows.push(line(ready > 0, t('muse.accountsFound {available} {total}', {available: ready, total: r.accounts.total || 0})));
                if (!ready) rows.push(hint(t((r.accounts.total || 0) === 0 ? 'muse.accountsNoneHint' : 'muse.accountsExpiredHint')));
            }
        }
        // The gateway's own list (muse-chat, muse-image, muse-video and any other muse model it serves) replaces the built-in one.
        if (Array.isArray(r.models) && r.models.length) byId('museModels').textContent = r.models.join(', ');
        byId('museTestResult').innerHTML = rows.join('');
    }

    async function runTest() {
        const box = byId('museTestResult');
        box.innerHTML = `<li class="text-muted-foreground">${esc(t('muse.testing'))}</li>`;
        try {
            const result = await call('/api/providers/muse/test', {method: 'POST'});
            state.probe = result.body;
            renderProbe(state.probe);
        } catch (error) {
            state.probe = null;
            box.innerHTML = line(false, t('muse.testFailed {error}', {error: error.message}));
        }
    }

    // ---- accounts ----

    const when = (seconds) => seconds ? new Date(seconds * 1000).toLocaleString(I18n.locale) : '-';

    const quotaErrors = {};   // account id -> why its usage could not be read, until a reading works
    const quotaCell = (a) => {
        const q = a.quota;
        if (!q) return quotaErrors[a.id] ? `<div class="text-muted-foreground">${esc(t('muse.quotaUnread {error}', {error: quotaErrors[a.id]}))}</div>` : '-';
        const lines = [q.plan ? `<strong>${esc(q.plan)}</strong>` : ''];
        if (typeof q.used_percent === 'number') lines.push(esc(t('muse.quotaUsed {percent}', {percent: Math.round(q.used_percent * 10) / 10})));
        if (q.resets) lines.push(esc(t('muse.quotaResets {date}', {date: q.resets})));
        if (q.extra_left) lines.push(esc(q.extra_left));
        return `<div>${lines.filter(Boolean).join('<br>')}</div>`;
    };

    function renderAccounts(accounts) {
        state.accounts = accounts;
        if (window.ProviderTabs) ProviderTabs.setCount('muse', accounts.length ? accounts.filter((a) => a.enabled !== false && a.status === 'active').length + '/' + accounts.length : '');
        const body = byId('museAccountsBody');
        if (!accounts.length) {
            body.innerHTML = `<tr><td colspan="6" class="py-6 px-3 text-center text-sm text-muted-foreground">${esc(t('muse.noAccounts'))}</td></tr>`;
            return;
        }
        // The gateway skips a paused account only while another one is not paused; when every usable account is
        // paused for a kind it tries them all, so there is nothing to warn about.
        const usable = accounts.filter((a) => a.enabled !== false && a.status !== 'invalid');
        const allPaused = (kind) => usable.length > 0 && usable.every((a) => a.blocked && a.blocked[kind]);
        body.innerHTML = accounts.map((a) => {
            const status = a.enabled === false ? t('muse.disabled') : (a.status || '-');
            const bad = a.status && a.status !== 'active';
            const actions = [
                a.enabled === false ? ['enable', t('muse.actionEnable')] : ['disable', t('muse.actionDisable')],
                ...(bad ? [['reset', t('muse.actionReset')]] : []),
                ['renew', t('muse.actionRenew')],
                ['quota', t('muse.actionQuota')],
                ['delete', t('muse.actionDelete'), true],
            ].map(([action, label, danger]) => `<button type="button" data-muse-action="${action}" data-id="${esc(a.id)}" data-label="${esc(a.label || a.id)}"${danger ? ' data-danger' : ''}>${esc(label)}</button>`).join('');
            const hints = [
                ...(a.status === 'invalid' ? [t('muse.needsLogin')] : []),
                ...Object.entries(a.blocked || {}).filter(([kind]) => !allPaused(kind)).map(([kind, until]) => t('muse.blocked {kind} {time}', {kind, time: new Date(until * 1000).toLocaleTimeString(I18n.locale)})),
            ].map((text) => `<span class="muse-hint">${esc(text)}</span>`).join('');
            const cell = (key, attrs = 'py-2.5 px-3') => `<td class="${attrs}" data-label="${esc(t(key))}"`;
            return `<tr>${cell('muse.colAccount')}>${esc(a.label || a.id)}${a.proxy ? ' <span class="text-xs text-muted-foreground">(proxy)</span>' : ''}</td>
                ${cell('muse.colStatus')}><span class="inline-flex items-center rounded px-2 py-0.5 text-xs ${bad || a.enabled === false ? 'bg-red-50 text-red-700' : 'bg-green-50 text-green-700'}">${esc(status)}</span>${hints}</td>
                ${cell('muse.colSession', 'py-2.5 px-3 text-xs text-muted-foreground')}>${esc(when(a.session_expires))}</td>
                ${cell('muse.colQuota', 'py-2.5 px-3 text-xs')}>${quotaCell(a)}</td>
                ${cell('muse.colError', 'py-2.5 px-3 text-xs text-muted-foreground')} title="${esc(a.last_error || '')}">${esc(String(a.last_error || '-').slice(0, 80))}</td>
                ${cell('muse.colActions')}><div class="muse-actions">${actions}</div></td></tr>`;
        }).join('');
    }

    // Accounts the gateway has no usage reading for yet are asked once each, one after the other, so opening the
    // page does not make the gateway open several muse.ai pages at the same time.
    const quotaAsked = new Set();
    const quotaRetried = new Set();
    const QUOTA_RETRY_MS = 20000;
    async function fillMissingQuota(accounts) {
        let changed = false;
        const busy = [];
        for (const a of accounts) {
            if (a.quota || a.status !== 'active' || a.enabled === false || quotaAsked.has(a.id)) continue;
            quotaAsked.add(a.id);
            try {
                const result = await call('/api/providers/muse/accounts/' + encodeURIComponent(a.id) + '/quota', {method: 'POST'});
                if (result.ok && result.body.quota) { delete quotaErrors[a.id]; changed = true; }
                else if (!result.ok) {
                    quotaErrors[a.id] = String(fail(result)).slice(0, 120);
                    if (result.body.code === 'account_busy' && !quotaRetried.has(a.id)) busy.push(a.id);
                    changed = true;
                }
            } catch (error) { quotaErrors[a.id] = String(error.message).slice(0, 120); changed = true; }
        }
        if (changed) loadAccounts(true);
        // A tab that was serving a request (or warming up) is asked once more a little later.
        for (const id of busy) {
            quotaRetried.add(id);
            setTimeout(() => { quotaAsked.delete(id); loadAccounts(true); }, QUOTA_RETRY_MS);
        }
    }

    async function loadAccounts(keepMessage) {
        try {
            const result = await call('/api/providers/muse/accounts');
            if (!result.ok) { say('museAccountsStatus', t('muse.accountsFailed {error}', {error: fail(result)}), 'error'); renderAccounts([]); return; }
            if (!keepMessage) say('museAccountsStatus', '');
            renderAccounts(result.body.accounts || []);
            // Adding is what an empty list needs; with accounts the list is the content and the form folds away.
            if (!state.addBoxDecided) { state.addBoxDecided = true; byId('museAddBox').open = !(result.body.accounts || []).length; }
            fillMissingQuota(result.body.accounts || []);
        } catch (error) {
            say('museAccountsStatus', t('muse.accountsFailed {error}', {error: error.message}), 'error');
        }
    }

    async function accountAction(action, id, label) {
        if (action === 'delete' && !confirm(t('muse.confirmDelete {label}', {label}))) return;
        const base = '/api/providers/muse/accounts/' + encodeURIComponent(id);
        const request = {
            enable: [base, {method: 'PATCH', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({enabled: true})}],
            disable: [base, {method: 'PATCH', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({enabled: false})}],
            reset: [base + '/reset', {method: 'POST'}],
            renew: [base + '/renew', {method: 'POST'}],
            quota: [base + '/quota?refresh=true', {method: 'POST'}],
            delete: [base, {method: 'DELETE'}],
        }[action];
        if (!request) return;
        say('museAccountsStatus', t('muse.working'));
        try {
            const result = await call(request[0], request[1]);
            if (!result.ok) {
                if (action === 'quota') { quotaErrors[id] = String(fail(result)).slice(0, 120); renderAccounts(state.accounts || []); }
                say('museAccountsStatus', t('muse.actionFailed {error}', {error: fail(result)}), 'error');
                return;
            }
            if (action === 'renew' && result.body.ok === false) {
                say('museAccountsStatus', t('muse.renewFailed {error}', {error: result.body.error || ''}), 'error');
            } else if (action === 'quota') {
                say('museAccountsStatus', t(result.body.quota ? 'muse.quotaDone' : 'muse.quotaNone'));
            } else {
                say('museAccountsStatus', action === 'renew' ? t('muse.renewOk') : t('muse.actionDone'));
            }
            loadAccounts(true);
        } catch (error) {
            say('museAccountsStatus', t('muse.actionFailed {error}', {error: error.message}), 'error');
        }
    }

    // The cookies box takes a Cookie header, a JSON object, or a JSON cookie export.
    function parseCookies(text) {
        const value = text.trim();
        if (/^[\[{]/.test(value)) {
            try { return JSON.parse(value); } catch (_) { /* fall through: let the server say what is wrong */ }
        }
        return value;
    }

    async function addAccount() {
        const box = byId('museAddCookies');
        if (!box.value.trim()) { say('museAddStatus', t('muse.addEmpty'), 'error'); return; }
        say('museAddStatus', t('muse.working'));
        try {
            const result = await call('/api/providers/muse/accounts', {
                method: 'POST', headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({label: byId('museAddLabel').value.trim(), cookies: parseCookies(box.value), proxy: byId('museAddProxy').value.trim()}),
            });
            if (!result.ok) {
                const detail = Array.isArray(result.body.detail) ? t('muse.addInvalid') : fail(result);
                say('museAddStatus', t('muse.addFailed {error}', {error: detail}), 'error');
                return;
            }
            const label = (result.body.account && result.body.account.label) || '';
            say('museAddStatus', result.body.created ? t('muse.addCreated {label}', {label}) : t('muse.addUpdated {label}', {label}));
            box.value = '';
            byId('museAddLabel').value = '';
            loadAccounts();
        } catch (error) {
            say('museAddStatus', t('muse.addFailed {error}', {error: error.message}), 'error');
        }
    }

    // ---- sign in with Chrome ----

    function showLogin(login) {
        state.login = login;
        const status = login.status || 'idle';
        const messages = {
            starting: t('muse.loginStarting'),
            waiting: t('muse.loginWaiting'),
            done: login.created === false ? t('muse.loginUpdated {label}', {label: login.label || ''}) : t('muse.loginCreated {label}', {label: login.label || ''}),
            error: t('muse.loginError {error}', {error: login.message || ''}),
            idle: login.message === 'cancelled' ? t('muse.loginCancelled') : '',
        };
        say('museLoginStatus', messages[status] || '', status === 'error' ? 'error' : undefined);
        byId('museLoginCancel').hidden = !ACTIVE_LOGIN.has(status);
        byId('museLogin').disabled = ACTIVE_LOGIN.has(status);
    }

    async function watchLogin(once) {
        clearTimeout(state.loginTimer);
        try {
            const result = await call('/api/providers/muse/login');
            if (!result.ok) { if (!once) say('museLoginStatus', t('muse.loginError {error}', {error: fail(result)}), 'error'); return; }
            showLogin(result.body);
            if (ACTIVE_LOGIN.has(result.body.status)) {
                state.loginTimer = setTimeout(() => watchLogin(false), LOGIN_POLL_MS);
            } else if (result.body.status === 'done' && !once) {
                loadAccounts();
            }
        } catch (_) { /* the gateway may be down; the check above says so */ }
    }

    async function startLogin() {
        say('museLoginStatus', t('muse.loginStarting'));
        const label = byId('museLoginLabel').value.trim();
        try {
            const result = await call('/api/providers/muse/login', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({label, timeout: 600})});
            if (!result.ok) { say('museLoginStatus', t('muse.loginError {error}', {error: fail(result)}), 'error'); return; }
            showLogin(result.body);
            watchLogin(false);
        } catch (error) {
            say('museLoginStatus', t('muse.loginError {error}', {error: error.message}), 'error');
        }
    }

    async function cancelLogin() {
        try {
            const result = await call('/api/providers/muse/login', {method: 'DELETE'});
            if (result.ok) showLogin(result.body);
        } catch (_) { /* nothing to cancel */ }
        clearTimeout(state.loginTimer);
    }

    // ---- the key of the muse2api that runs on this machine ----

    async function useLocalKey() {
        const button = byId('museKeyFromFile');
        button.disabled = true;
        say('museStatus', t('muse.keyFromFileBusy'));
        try {
            const result = await call('/api/providers/muse/key-from-file', {method: 'POST'});
            if (!result.ok) { say('museStatus', t('muse.keyFromFileFailed {error}', {error: fail(result)}), 'error'); return; }
            fill(result.body);
            state.probe = result.body.probe;
            renderProbe(state.probe);
            say('museStatus', t(result.body.admin_key_cleared ? 'muse.keyFromFileClearedAdmin {path}' : 'muse.keyFromFileDone {path}', {path: result.body.key_file}));
            loadAccounts();
        } catch (error) {
            say('museStatus', t('muse.keyFromFileFailed {error}', {error: error.message}), 'error');
        } finally {
            button.disabled = false;
        }
    }

    // ---- wiring ----

    let wired = false;
    function wire() {
        if (wired) return;
        wired = true;
        byId('museSave').addEventListener('click', save);
        byId('museKeyFromFile').addEventListener('click', useLocalKey);
        byId('museAddSubmit').addEventListener('click', addAccount);
        byId('museAccountsBody').addEventListener('click', (event) => {
            const button = event.target.closest('button[data-muse-action]');
            if (button) accountAction(button.dataset.museAction, button.dataset.id, button.dataset.label);
        });
        byId('museTest').addEventListener('click', runTest);
        byId('museRefresh').addEventListener('click', loadAccounts);
        byId('museLogin').addEventListener('click', startLogin);
        byId('museLoginCancel').addEventListener('click', cancelLogin);
        for (const [id, name, input] of [['museClearApi', 'api_key', 'museApiKey'], ['museClearAdmin', 'admin_key', 'museAdminKey']]) {
            byId(id).addEventListener('click', () => {
                state.clear[name] = true;
                byId(input).value = '';
                byId(input).placeholder = t('muse.keyWillClear');
                say('museStatus', t('muse.keyWillClearHint'));
            });
        }
        window.addEventListener('languagechange', () => {
            if (!state.settings) return;
            for (const [id, has] of [['museApiKey', state.settings.has_api_key], ['museAdminKey', state.settings.has_admin_key]]) {
                byId(id).placeholder = has ? t('muse.keySaved') : t('muse.keyEmpty');
            }
            if (state.probe) renderProbe(state.probe);
            if (state.accounts) renderAccounts(state.accounts);
            if (state.login) showLogin(state.login);
        });
    }

    function open(request) {
        state.request = request;
        wire();
        if (state.loading) return;   // the page opens this on start-up and again when a panel is shown
        state.loading = load().finally(() => { state.loading = null; });
    }

    function leave() {
        clearTimeout(state.loginTimer);
    }

    window.MuseView = {open, leave};
})();
