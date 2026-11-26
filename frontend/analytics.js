(() => {
  const config = window.SWA_CONFIG || {};
  const base = (config.apiUrl || "").replace(/\/$/, "");
  const key = "swa_analytics_consent";
  let fallbackSession = null;
  function enabled() {
    try { return localStorage.getItem(key) === "yes" && localStorage.getItem("swa_analytics_policy") === config.consentPolicyVersion; }
    catch (_) { return false; }
  }
  function sessionId() {
    let id;
    try { id = sessionStorage.getItem("swa_session"); }
    catch (_) { id = fallbackSession; }
    if (!id) {
      id = globalThis.crypto?.randomUUID?.() || "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, c => {
        const r = Math.random() * 16 | 0; return (c === "x" ? r : (r & 3 | 8)).toString(16);
      });
      fallbackSession = id;
      try { sessionStorage.setItem("swa_session", id); } catch (_) {}
    }
    return id;
  }
  function campaign() {
    const params = new URLSearchParams(location.search), result = {};
    ["utm_source", "utm_medium", "utm_campaign", "utm_content"].forEach(k => {
      const v = params.get(k); if (v) result[k] = v.slice(0, 100);
    });
    return result;
  }
  function source() {
    const v = (new URLSearchParams(location.search).get("utm_source") || "").toLowerCase();
    if (v === "instagram") return "Instagram";
    if (v === "linkedin") return "LinkedIn";
    if (v === "whatsapp") return "WhatsApp";
    if (document.referrer) { try { const h = new URL(document.referrer).hostname; if (/google|bing|duckduckgo/.test(h)) return "Search"; } catch (_) {} }
    return v ? "Other" : "Direct";
  }
  async function track(event_name, properties = {}) {
    try {
      if (!enabled()) return;
      await fetch(`${base}/api/events`, { method: "POST", headers: { "Content-Type": "application/json" },
        keepalive: true, body: JSON.stringify({ event_name, session_id: sessionId(), page_path: location.pathname.slice(0,100),
          quiz_version: config.quizVersion, model_version: config.modelVersion, analytics_consent: true,
          analytics_consent_version: config.consentPolicyVersion, analytics_consent_at: localStorage.getItem("swa_analytics_consent_at"),
          properties, source: source(), campaign: campaign() }) });
    } catch (_) { /* Analytics is best-effort and never blocks the quiz. */ }
  }
  window.SWAAnalytics = { track, enabled, sessionId };
})();
