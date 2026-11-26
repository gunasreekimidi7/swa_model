(() => {
  const cfg = window.SWA_CONFIG;
  const api = (cfg.apiUrl || "").replace(/\/$/, "");
  const storageGet = key => { try { return localStorage.getItem(key); } catch (_) { return null; } };
  const storageSet = (key, value) => { try { localStorage.setItem(key, value); } catch (_) {} };
  const storageRemove = key => { try { localStorage.removeItem(key); } catch (_) {} };
  let researchConsent = false;
  let submissionId = null;
  let consentAt = null;
  let researchSave = null;
  const track = (name, props) => window.SWAAnalytics?.track(name, props);
  const request = async (path, data) => {
    const response = await fetch(`${api}${path}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) });
    if (!response.ok) { const body = await response.json().catch(() => ({})); throw new Error(body.detail || "Please try again later."); }
    return response.json();
  };
  const style = document.createElement("style");
  style.textContent = `.consentbox,.feedbackbox{margin:20px 0;background:#fffdf9;border:1px solid #e7ded2;border-radius:22px;padding:22px}.consentbox label,.feedbackbox label{display:block;margin:12px 0;line-height:1.45}.consentbox input,.feedbackbox input,.feedbackbox select{margin-right:8px}.feedbackgrid{display:grid;grid-template-columns:1fr 1fr;gap:12px}.feedbackbox textarea{width:100%;min-height:72px;border:1px solid #d8d1c5;border-radius:12px;padding:10px;font:inherit}.feedbackbox select{padding:10px;border-radius:10px;border:1px solid #d8d1c5}.aboutlinks{display:flex;gap:14px;justify-content:center;flex-wrap:wrap;margin-top:14px}.consentnote{font-size:13px;color:#646b60;line-height:1.55}.statusmsg{padding:12px;border-radius:12px;background:#edf2e9}.statusmsg[hidden]{display:none}@media(max-width:600px){.feedbackgrid{grid-template-columns:1fr}}@media(prefers-reduced-motion:reduce){*,*::before,*::after{animation-duration:.01ms!important;animation-iteration-count:1!important;scroll-behavior:auto!important;transition-duration:.01ms!important}}`;
  document.head.append(style);

  async function init() {
    const panel = document.getElementById("quizpanel");
    if (!panel) return;
    panel.hidden = true;
    const consent = document.createElement("section");
    consent.className = "consentbox";
    consent.setAttribute("aria-labelledby", "consent-title");
    consent.innerHTML = `<div class="round">BEFORE YOU BEGIN</div><h2 class="question" id="consent-title">Your choices, your call.</h2>
      <p class="consentnote">Your answers stay in this browser while you take the quiz. SWA does not ask for your name, phone number or email. Your result is playful self-reflection, not a clinical or validated assessment.</p>
      <p class="consentnote">If you opt in, SWA stores your answers, result dimensions, archetype, version information and consent record. Analytics are a separate optional choice and use a temporary random browser-tab session identifier, basic page/event data and broad referral or campaign information. Hosting providers may process IP addresses in their infrastructure logs.</p>
      <label><input id="research-consent" type="checkbox"><span id="research-consent-text"></span></label>
      <label><input id="analytics-consent" type="checkbox"><span id="analytics-consent-text"></span></label>
      <p class="consentnote">Feedback is optional. Please avoid names, contact details, or personal or sensitive information. Read the <a href="${cfg.privacyPolicyUrl}">privacy notice</a>.</p>
      <button class="btn primary" id="consent-continue">Continue to the quiz →</button>`;
    panel.before(consent);
    document.getElementById("research-consent-text").textContent = cfg.researchConsentText;
    document.getElementById("analytics-consent-text").textContent = cfg.analyticsConsentText;
    const policy = await fetch(`${api}/api/quiz/config`).then(r => r.ok ? r.json() : null).catch(() => null);
    if (policy) { cfg.quizVersion = policy.quiz_version; cfg.modelVersion = policy.model_version; cfg.consentPolicyVersion = policy.consent_policy_version; }
    const analyticsValid = storageGet("swa_analytics_consent") === "yes" && storageGet("swa_analytics_policy") === cfg.consentPolicyVersion && storageGet("swa_analytics_consent_at");
    if (!analyticsValid) { storageRemove("swa_analytics_consent"); storageRemove("swa_analytics_policy"); storageRemove("swa_analytics_consent_at"); }
    document.getElementById("analytics-consent").checked = Boolean(analyticsValid);
    document.getElementById("consent-continue").addEventListener("click", () => {
      researchConsent = document.getElementById("research-consent").checked;
      consentAt = researchConsent ? new Date().toISOString() : null;
      const analyticsChoice = document.getElementById("analytics-consent").checked;
      if (analyticsChoice) { storageSet("swa_analytics_consent", "yes"); storageSet("swa_analytics_policy",cfg.consentPolicyVersion); storageSet("swa_analytics_consent_at",new Date().toISOString()); }
      else { storageRemove("swa_analytics_consent"); storageRemove("swa_analytics_policy"); storageRemove("swa_analytics_consent_at"); }
      consent.remove(); panel.hidden = false; renderLanding(); track("page_view");
    });
  }

  const originalRender = window.render;
  if (typeof originalRender === "function") {
    window.render = function () {
      originalRender();
      track("question_view", { question_id: window.current });
    };
  }
  const originalShowResult = window.showResult;
  if (typeof originalShowResult === "function") {
    window.showResult = function () {
      const allAnswers = Object.fromEntries(answers.map((set, i) => [String(i), [...set]]));
      originalShowResult();
      track("quiz_complete"); track("result_view");
      const sessionId = window.SWAAnalytics?.enabled() ? window.SWAAnalytics.sessionId() : null;
      if (researchConsent) {
        researchSave = request("/api/quiz/submit", { quiz_version: cfg.quizVersion, model_version: cfg.modelVersion,
          research_consent: true, consent_policy_version: cfg.consentPolicyVersion, consent_at: consentAt, answers: allAnswers,
          session_id: sessionId })
          .then(data => { submissionId = data.submission_id; })
          .catch(error => { const node = document.getElementById("save-status"); if (node) { node.hidden = false; node.textContent = `Your result is ready, but the research response was not saved: ${error.message}`; } });
      }
      const resultNode = document.getElementById("quizpanel");
      const box = document.createElement("section"); box.className = "feedbackbox";
      box.innerHTML = `<div class="round">HELP SWA GROW</div><h2 class="question">How did this feel?</h2>
        <p class="consentnote">Optional feedback is stored so SWA can improve the experience. If you declined research participation, your feedback is not linked to your quiz answers. Please avoid sharing names, contact details or personal or sensitive information.</p>
        <form id="feedback-form"><div class="feedbackgrid">
          <label>Quiz experience rating <select name="quiz_rating"><option value="">Skip</option>${[1,2,3,4,5].map(x=>`<option value="${x}">${x}</option>`).join("")}</select></label>
          <label>Question clarity <select name="question_clarity_rating"><option value="">Skip</option>${[1,2,3,4,5].map(x=>`<option value="${x}">${x}</option>`).join("")}</select></label>
          <label>Result relatability <select name="result_relatability_rating"><option value="">Skip</option>${[1,2,3,4,5].map(x=>`<option value="${x}">${x}</option>`).join("")}</select></label>
          <label>Would you recommend SWA? <select name="recommendation"><option value="">Skip</option><option>Yes</option><option>Maybe</option><option>No</option></select></label>
          </div><label>What did you like most? <textarea name="liked_feedback" maxlength="500"></textarea></label>
          <label>What could be improved? <textarea name="improvement_feedback" maxlength="500"></textarea></label>
          <label>Anything else? <textarea name="additional_feedback" maxlength="1000"></textarea></label>
          <button class="btn primary" type="submit">Send feedback</button> <span id="save-status" class="consentnote" hidden></span>
          <p id="feedback-status" class="statusmsg" role="status" hidden></p></form>`;
      resultNode.append(box);
      document.getElementById("feedback-form").addEventListener("submit", async event => {
        event.preventDefault(); const form = event.currentTarget; const data = Object.fromEntries(new FormData(form));
        for (const key of ["quiz_rating","question_clarity_rating","result_relatability_rating"]) data[key] = data[key] ? Number(data[key]) : null;
        for (const key of ["liked_feedback","improvement_feedback","additional_feedback","recommendation"]) if (!data[key]) data[key] = null;
        data.research_consent = researchConsent;
        if (researchConsent && researchSave) await researchSave;
        if (researchConsent && submissionId) data.submission_id = submissionId;
        try { await request("/api/feedback", data); form.hidden = true; document.getElementById("feedback-status").hidden = false; document.getElementById("feedback-status").textContent = "Thank you. Your feedback has been received."; track("feedback_submit"); }
        catch (error) { const status=document.getElementById("feedback-status"); status.hidden=false; status.textContent=error.message; }
      });
      resultNode.querySelectorAll("button").forEach(button => { if (/share|download|copy/i.test(button.textContent)) button.addEventListener("click",()=>track("result_share_click")); });
    };
  }
  document.addEventListener("click", event => {
    if (event.target.closest("#startquiz")) { track("quiz_start"); setTimeout(()=>track("question_view",{question_id:current}),0); }
    if (event.target.closest("#back,#next") && answers?.[current]?.size === 0) track("question_skip", { question_id: current });
    if (event.target.closest("#feedback-form")) track("feedback_open");
    if (event.target.closest(".aboutlinks a") && !event.target.closest(`[href="${cfg.privacyPolicyUrl}"],[href="admin.html"]`)) track("social_click");
    if (/try again/i.test(event.target.textContent || "")) track("quiz_restart");
  });
  init();
  const footer = document.querySelector(".footer");
  if (footer) {
    const links = document.createElement("nav"); links.className = "aboutlinks"; links.setAttribute("aria-label", "SWA information");
    links.innerHTML = `<a href="${cfg.privacyPolicyUrl}">Privacy</a><a href="admin.html">Team dashboard</a>`;
    Object.entries(cfg.socialLinks || {}).forEach(([label, url]) => { if (url) { const a=document.createElement("a"); a.href=url; a.textContent=label; a.rel="noopener noreferrer"; links.append(a); } });
    if (cfg.contactEmail) { const a=document.createElement("a"); a.href=`mailto:${cfg.contactEmail}`; a.textContent=cfg.contactEmail; links.append(a); }
    footer.append(links, Object.assign(document.createElement("p"), { textContent: "About SWA: a space to explore preferences, strengths and personal patterns. For entertainment and self-reflection only." }));
  }
})();
