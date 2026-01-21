/** @odoo-module **/

// Brand the tab title without infinite loops.
(function () {
    const BRAND = "QatarCare"; // <- change me
    const SEP = " — ";

    let internalUpdate = false;     // re-entrancy guard
    let lastApplied = "";           // avoid redundant writes
    let observer;                   // so we can disconnect/reconnect

    function computeBrandedTitle(raw) {
        let t = (raw || "").trim();

        // strip common Odoo patterns
        t = t.replace(/\s*-\s*Odoo\s*$/i, "");
        t = t.replace(/^Odoo\s*-\s*/i, "");
        t = t.replace(/\bOdoo\b/i, "");
        t = t.replace(/\s{2,}/g, " ").trim();

        // If already branded, normalize (prevents compounding)
        if (t.startsWith(BRAND + SEP)) t = t.slice((BRAND + SEP).length);

        return t ? BRAND + SEP + t : BRAND;
    }

    function rewriteTitle() {
        if (internalUpdate) return;

        const desired = computeBrandedTitle(document.title);
        if (desired === lastApplied || desired === document.title) return;

        // Prevent the observer callback from firing on our own change
        internalUpdate = true;
        if (observer) observer.disconnect();
        document.title = lastApplied = desired;

        // Re-enable after the DOM change settles
        setTimeout(() => {
            if (observer) {
                const titleEl = document.head.querySelector("title");
                observer.observe(titleEl, { childList: true, characterData: true, subtree: true });
            }
            internalUpdate = false;
        }, 0);
    }

    function init() {
        let titleEl = document.head.querySelector("title");
        if (!titleEl) {
            titleEl = document.createElement("title");
            document.head.appendChild(titleEl);
        }

        // Initial apply
        rewriteTitle();

        // Observe Odoo’s future updates
        observer = new MutationObserver(rewriteTitle);
        observer.observe(titleEl, { childList: true, characterData: true, subtree: true });

        // Also catch route changes that may bypass <title> mutations
        window.addEventListener("hashchange", rewriteTitle);
        window.addEventListener("popstate", rewriteTitle);
        document.addEventListener("visibilitychange", rewriteTitle);
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", init);
    } else {
        init();
    }
})();
