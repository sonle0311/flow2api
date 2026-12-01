/* Accounts page: one tab per provider (Flow, Muse). The tab bar and the panels are plain markup in manage.html
 * (data-provider-tab / data-provider-panel); this wires selection, keyboard use, the remembered choice and the
 * small counts next to the names. */
(() => {
    'use strict';
    const STORAGE_KEY = 'flow2api.providerTab';
    const STYLE = `
.provider-tabs{display:flex;gap:.25rem;border-bottom:1px solid var(--c-line);margin-bottom:1.25rem;overflow-x:auto}
.provider-tabs [role=tab]{display:inline-flex;align-items:center;gap:.5rem;padding:.65rem 1rem;margin-bottom:-1px;font-size:.875rem;font-weight:500;color:inherit;opacity:.65;background:none;border:0;border-bottom:2px solid transparent;border-radius:0;cursor:pointer;white-space:nowrap}
.provider-tabs [role=tab]:hover{opacity:1;background:rgb(127 127 127 / .12)}
.provider-tabs [role=tab][aria-selected=true]{opacity:1;border-bottom-color:var(--instrument-accent,#34d399)}
.provider-tabs [role=tab]:focus-visible{outline:2px solid var(--instrument-accent,#34d399);outline-offset:-2px}
.provider-count{font-size:.7rem;font-weight:500;padding:.05rem .45rem;border-radius:999px;background:rgb(127 127 127 / .22)}
.provider-count:empty{display:none}
[data-provider-panel][hidden]{display:none}
/* The page header's Export, Import and Add buttons belong to Flow's tokens only. */
html[data-active-provider=muse] .page-actions{display:none}`;
    const style = document.createElement('style');
    style.textContent = STYLE;
    document.head.appendChild(style);

    const tabs = () => Array.from(document.querySelectorAll('[data-provider-tab]'));

    function show(name, options) {
        const wanted = tabs().find((tab) => tab.dataset.providerTab === name);
        if (!wanted) return;
        for (const tab of tabs()) {
            const on = tab === wanted;
            tab.setAttribute('aria-selected', String(on));
            tab.tabIndex = on ? 0 : -1;
        }
        for (const panel of document.querySelectorAll('[data-provider-panel]')) panel.hidden = panel.dataset.providerPanel !== name;
        document.documentElement.dataset.activeProvider = name;
        if (options && options.focus) wanted.focus();
        try { sessionStorage.setItem(STORAGE_KEY, name); } catch (_) { /* the choice is only a convenience */ }
    }

    // The small number next to a provider's name, e.g. "2/3" accounts ready. Empty hides it.
    function setCount(name, text) {
        const node = document.getElementById('providerCount' + name.charAt(0).toUpperCase() + name.slice(1));
        if (node) node.textContent = text || '';
    }

    function watchFlowCount() {
        const active = document.getElementById('statActive');
        const total = document.getElementById('statTotal');
        if (!active || !total) return;
        const update = () => {
            const ok = /^\d+$/.test(active.textContent.trim()) && /^\d+$/.test(total.textContent.trim());
            setCount('flow', ok ? active.textContent.trim() + '/' + total.textContent.trim() : '');
        };
        const observer = new MutationObserver(update);
        for (const node of [active, total]) observer.observe(node, {childList: true, characterData: true, subtree: true});
        update();
    }

    function wire() {
        const bar = document.getElementById('providerTabs');
        if (!bar) return;
        bar.addEventListener('click', (event) => {
            const tab = event.target.closest('[data-provider-tab]');
            if (tab) show(tab.dataset.providerTab);
        });
        bar.addEventListener('keydown', (event) => {
            const list = tabs();
            const at = list.indexOf(document.activeElement);
            if (at < 0) return;
            const next = {ArrowRight: (at + 1) % list.length, ArrowLeft: (at + list.length - 1) % list.length, Home: 0, End: list.length - 1}[event.key];
            if (next === undefined) return;
            event.preventDefault();
            show(list[next].dataset.providerTab, {focus: true});
        });
        const label = () => bar.setAttribute('aria-label', I18n.t('providers.label'));
        label();
        window.addEventListener('languagechange', label);
        let saved = null;
        try { saved = sessionStorage.getItem(STORAGE_KEY); } catch (_) { saved = null; }
        show(saved || 'flow');
        watchFlowCount();
    }

    window.ProviderTabs = {show, setCount};
    wire();
})();
