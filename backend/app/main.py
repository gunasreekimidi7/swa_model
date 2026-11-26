from contextlib import asynccontextmanager
from datetime import datetime, timezone
from uuid import UUID, uuid4
import json
from fastapi import FastAPI, HTTPException, Depends, Response, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from psycopg.types.json import Jsonb
from .config import get_settings
from .database import connection, close_pool
from .schemas import QuizSubmit, FeedbackIn, EventIn
from .scoring import calculate, validate_answers, DATA, QUESTIONS, QUIZ_VERSION, MODEL_VERSION, DIMENSIONS
from .security import login as create_session, require_admin, COOKIE, SESSION_SECONDS

settings = get_settings()
@asynccontextmanager
async def lifespan(_app):
    yield
    close_pool()

app = FastAPI(title="SWA API", version="1.0.0", docs_url="/api/docs", redoc_url=None, lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.origins, allow_credentials=True,
                   allow_methods=["GET", "POST"], allow_headers=["Content-Type", "Authorization"])

@app.middleware("http")
async def safe_headers_and_rate_limit(request: Request, call_next):
    # In-process abuse guard. Reverse proxy limits should also be enabled in production.
    import time
    now = time.time()
    client = request.client.host if request.client else "unknown"
    key = (client, request.url.path)
    content_length = request.headers.get("content-length")
    if request.method == "POST" and content_length and content_length.isdigit() and int(content_length) > 32_000:
        return Response('{"detail":"Request payload is too large."}', status_code=413, media_type="application/json")
    bucket = app.state.rate.setdefault(key, [])
    bucket[:] = [t for t in bucket if now - t < 60]
    limit = 20 if request.url.path in ("/api/events", "/api/feedback") else 8
    if request.method == "POST" and request.url.path.startswith("/api/"):
        if len(bucket) >= limit:
            return Response('{"detail":"Too many requests. Please try again shortly."}', status_code=429, media_type="application/json")
        bucket.append(now)
    if len(app.state.rate) > 10000:
        app.state.rate.clear()
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Permissions-Policy"] = "geolocation=(), camera=(), microphone=()"
    response.headers["Content-Security-Policy"] = "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; connect-src 'self'"
    return response

app.state.rate = {}

@app.get("/api/health")
def health():
    try:
        with connection() as conn:
            conn.execute("SELECT 1")
        return {"status": "ok", "database": "connected"}
    except Exception:
        return Response('{"status":"degraded","database":"unavailable"}', status_code=503, media_type="application/json")

@app.get("/api/quiz/config")
def quiz_config():
    return {"quiz_version": settings.quiz_version, "model_version": settings.model_version,
            "consent_policy_version": settings.consent_policy_version,
            "questions": [{"id": i, "round": q["round"], "prompt": q["prompt"], "options": q["options"]} for i, q in enumerate(QUESTIONS)],
            "dimensions": DIMENSIONS}

@app.post("/api/quiz/submit")
def submit_quiz(payload: QuizSubmit):
    if payload.quiz_version != settings.quiz_version or payload.quiz_version != QUIZ_VERSION:
        raise HTTPException(422, "Unsupported quiz version.")
    if payload.model_version != settings.model_version or payload.model_version != MODEL_VERSION:
        raise HTTPException(422, "Unsupported model version.")
    if payload.consent_policy_version != settings.consent_policy_version:
        raise HTTPException(422, "Consent policy version is out of date. Please reload the quiz.")
    try:
        answers = validate_answers(payload.answers)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    result = calculate(answers)
    if len(payload.model_dump_json()) > 20_000:
        raise HTTPException(413, "Submission is too large.")
    sid = uuid4()
    now = datetime.now(timezone.utc)
    primary, secondary = result["ranked"][:2]
    try:
        with connection() as conn:
            conn.execute("""INSERT INTO quiz_submissions
              (submission_id,quiz_version,model_version,research_consent,consent_policy_version,consent_timestamp,
               primary_archetype,secondary_archetype,dimension_scores,session_ref,submitted_at)
              VALUES (%s,%s,%s,true,%s,%s,%s,%s,%s,%s,%s)""",
              (sid,payload.quiz_version,payload.model_version,payload.consent_policy_version,payload.consent_at,
               primary["id"],secondary["id"],Jsonb(result["scores"]),payload.session_id,now))
            for qi, selected in answers.items():
                conn.execute("INSERT INTO quiz_answers (submission_id,question_id,selected_options) VALUES (%s,%s,%s)",
                             (sid,qi,Jsonb(selected)))
    except Exception as exc:
        raise HTTPException(503, "We could not save your research response. Your result is still available in this browser; please try again later.") from exc
    return {"submission_id": str(sid), "scores": result["scores"], "ranked": result["ranked"]}

@app.post("/api/feedback", status_code=201)
def submit_feedback(payload: FeedbackIn):
    linked = None
    if payload.research_consent and payload.submission_id:
        try:
            linked = UUID(payload.submission_id)
        except ValueError as exc:
            raise HTTPException(422, "Invalid submission reference.") from exc
    elif payload.submission_id:
        raise HTTPException(422, "Feedback can only be linked when research participation was accepted.")
    if not any(payload.model_dump(exclude={"submission_id", "research_consent"}).values()):
        raise HTTPException(422, "Share at least one rating or feedback response.")
    try:
        with connection() as conn:
            if linked:
                found = conn.execute("SELECT 1 FROM quiz_submissions WHERE submission_id=%s AND research_consent=true", (linked,)).fetchone()
                if not found:
                    raise HTTPException(422, "The linked quiz response is unavailable.")
            conn.execute("""INSERT INTO feedback (submission_id,quiz_rating,question_clarity_rating,
              result_relatability_rating,liked_feedback,improvement_feedback,recommendation,additional_feedback)
              VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
              (linked,payload.quiz_rating,payload.question_clarity_rating,payload.result_relatability_rating,
               payload.liked_feedback,payload.improvement_feedback,payload.recommendation,payload.additional_feedback))
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(503, "Feedback could not be saved right now. Please try again.") from exc
    return {"status": "received"}

@app.post("/api/events", status_code=202)
def record_event(payload: EventIn, request: Request):
    if payload.analytics_consent_version != settings.consent_policy_version:
        raise HTTPException(422, "Analytics consent policy is out of date. Please reload the page.")
    if payload.quiz_version and payload.quiz_version != settings.quiz_version:
        raise HTTPException(422, "Unsupported quiz version.")
    if payload.model_version and payload.model_version != settings.model_version:
        raise HTTPException(422, "Unsupported model version.")
    props = payload.properties
    safe_campaign_keys = {"utm_source", "utm_medium", "utm_campaign", "utm_content"}
    campaign = {k: v[:100] for k, v in payload.campaign.items() if k in safe_campaign_keys and isinstance(v, str)}
    if len(campaign) > 4:
        raise HTTPException(422, "Invalid campaign metadata.")
    try:
        with connection() as conn:
            conn.execute("""INSERT INTO analytics_events
              (event_name,session_id,page_path,quiz_version,model_version,analytics_consent_version,analytics_consent_timestamp,event_properties,source,campaign)
              VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
              (payload.event_name,payload.session_id,payload.page_path,payload.quiz_version,payload.model_version,
               payload.analytics_consent_version,payload.analytics_consent_at,Jsonb(props),payload.source,Jsonb(campaign)))
    except Exception as exc:
        raise HTTPException(503, "Analytics is temporarily unavailable.") from exc
    return {"status": "accepted"}

basic = HTTPBasic()
@app.post("/api/admin/login")
def admin_login(response: Response, credentials: HTTPBasicCredentials = Depends(basic)):
    token = create_session(credentials.username, credentials.password)
    response.set_cookie(COOKIE,token,max_age=SESSION_SECONDS,httponly=True,secure=settings.session_secure,
                        samesite="strict",path="/api/admin")
    return {"status":"ok"}

@app.post("/api/admin/logout", dependencies=[Depends(require_admin)])
def admin_logout(response: Response):
    response.delete_cookie(COOKIE,path="/api/admin")
    return {"status":"ok"}

@app.get("/api/admin/overview", dependencies=[Depends(require_admin)])
def admin_overview():
    try:
        with connection() as conn:
            row = conn.execute("""SELECT
              (SELECT count(*) FROM quiz_submissions WHERE research_consent) completions,
              (SELECT count(distinct session_id) FROM analytics_events WHERE session_id IS NOT NULL) sessions,
              (SELECT count(*) FROM analytics_events WHERE event_name='quiz_start') starts,
              (SELECT count(*) FROM feedback) feedback,
              (SELECT count(*) FROM analytics_events WHERE event_name='result_view') result_views,
              (SELECT count(*) FROM analytics_events WHERE event_name='result_share_click') shares,
              (SELECT count(*) FROM analytics_events WHERE event_name='social_click') social_clicks""").fetchone()
            sources = conn.execute("SELECT coalesce(source,'Direct') source,count(DISTINCT session_id) count FROM analytics_events WHERE event_name='page_view' GROUP BY source ORDER BY count DESC").fetchall()
            campaigns = conn.execute("SELECT campaign->>'utm_campaign' campaign,count(DISTINCT session_id) count FROM analytics_events WHERE event_name='page_view' AND campaign ? 'utm_campaign' GROUP BY campaign->>'utm_campaign' ORDER BY count DESC LIMIT 50").fetchall()
            archetypes = conn.execute("SELECT primary_archetype,count(*) count FROM quiz_submissions WHERE research_consent GROUP BY primary_archetype ORDER BY count DESC").fetchall()
            secondary_archetypes = conn.execute("SELECT secondary_archetype,count(*) count FROM quiz_submissions WHERE research_consent GROUP BY secondary_archetype ORDER BY count DESC").fetchall()
            funnel = conn.execute("SELECT event_name,count(*) count FROM analytics_events WHERE event_name IN ('page_view','quiz_start','quiz_complete','result_view','feedback_open','feedback_submit') GROUP BY event_name").fetchall()
            ratings = conn.execute("SELECT avg(quiz_rating) quiz_rating,avg(question_clarity_rating) clarity,avg(result_relatability_rating) relatability,count(*) feedback_count FROM feedback").fetchone()
            versions = conn.execute("SELECT quiz_version,count(*) count FROM quiz_submissions WHERE research_consent GROUP BY quiz_version ORDER BY quiz_version").fetchall()
        data = dict(row)
        data["sources"] = [dict(x) for x in sources]
        data["campaigns"] = [dict(x) for x in campaigns]
        data["archetypes"] = [dict(x) for x in archetypes]
        data["secondary_archetypes"] = [dict(x) for x in secondary_archetypes]
        data["funnel"] = {x["event_name"]: x["count"] for x in funnel}
        data["completion_rate"] = round(data["funnel"].get("quiz_complete",0) / data["funnel"].get("quiz_start",0) * 100,1) if data["funnel"].get("quiz_start") else 0
        data["feedback_rate"] = round(data["funnel"].get("feedback_submit",0) / data["funnel"].get("quiz_complete",0) * 100,1) if data["funnel"].get("quiz_complete") else 0
        data["ratings"] = dict(ratings)
        data["versions"] = [dict(x) for x in versions]
        return data
    except Exception as exc:
        raise HTTPException(503,"Dashboard data is unavailable.") from exc

@app.get("/api/admin/quiz-analytics", dependencies=[Depends(require_admin)])
def quiz_analytics():
    try:
        with connection() as conn:
            dimensions = conn.execute("SELECT dimension_scores FROM quiz_submissions WHERE research_consent").fetchall()
            responses = conn.execute("""SELECT a.question_id,(opt.value #>> '{}')::int option_index,count(*) count
              FROM quiz_answers a JOIN quiz_submissions s USING(submission_id)
              CROSS JOIN LATERAL jsonb_array_elements(a.selected_options) opt(value)
              WHERE s.research_consent GROUP BY a.question_id,option_index ORDER BY a.question_id,option_index""").fetchall()
            skipped = conn.execute("SELECT question_id,count(*) count FROM quiz_answers a JOIN quiz_submissions s USING(submission_id) WHERE s.research_consent AND jsonb_array_length(selected_options)=0 GROUP BY question_id ORDER BY question_id").fetchall()
            feedback = conn.execute("SELECT avg(quiz_rating) quiz_rating,avg(question_clarity_rating) clarity,avg(result_relatability_rating) relatability,count(*) total FROM feedback").fetchone()
            recommendations = conn.execute("SELECT recommendation,count(*) count FROM feedback WHERE recommendation IS NOT NULL GROUP BY recommendation").fetchall()
        return {"dimension_scores":[x["dimension_scores"] for x in dimensions],"question_responses":[dict(x) for x in responses],"skipped_questions":[dict(x) for x in skipped],"feedback":dict(feedback),"recommendations":[dict(x) for x in recommendations]}
    except Exception as exc:
        raise HTTPException(503,"Dashboard data is unavailable.") from exc

@app.get("/api/admin/export/{dataset}", dependencies=[Depends(require_admin)])
def export_csv(dataset: str):
    queries = {
      "submissions": "SELECT submission_id,quiz_version,model_version,consent_policy_version,primary_archetype,secondary_archetype,dimension_scores,submitted_at FROM quiz_submissions WHERE research_consent AND submitted_at > now() - (%s * interval '1 day')",
      "answers": "SELECT a.answer_id,a.submission_id,a.question_id,a.selected_options,a.created_at FROM quiz_answers a JOIN quiz_submissions s USING(submission_id) WHERE s.research_consent AND s.submitted_at > now() - (%s * interval '1 day')",
      "feedback": "SELECT feedback_id,submission_id,quiz_rating,question_clarity_rating,result_relatability_rating,liked_feedback,improvement_feedback,recommendation,additional_feedback,created_at FROM feedback WHERE (submission_id IS NULL OR submission_id IN (SELECT submission_id FROM quiz_submissions WHERE research_consent)) AND created_at > now() - (%s * interval '1 day')",
      "events": "SELECT event_id,event_name,session_id,page_path,quiz_version,model_version,analytics_consent_version,analytics_consent_timestamp,event_properties,source,campaign,created_at FROM analytics_events WHERE created_at > now() - (%s * interval '1 day')",
      "aggregates": "SELECT event_name AS metric,count(*) AS value FROM analytics_events WHERE created_at > now() - (%s * interval '1 day') GROUP BY event_name UNION ALL SELECT 'source:' || coalesce(source,'Direct') AS metric,count(*) AS value FROM analytics_events WHERE event_name='page_view' AND created_at > now() - (%s * interval '1 day') GROUP BY source",
    }
    if dataset not in queries:
        raise HTTPException(404,"Unknown export dataset.")
    try:
        with connection() as conn:
            days = settings.analytics_retention_days if dataset in ("events", "aggregates") else settings.research_retention_days
            params = (days, days) if dataset == "aggregates" else (days,)
            rows = conn.execute(queries[dataset],params).fetchall()
        import csv, io
        buf=io.StringIO(); writer=csv.writer(buf)
        writer.writerow(list(rows[0].keys()) if rows else ["no_data"])
        def csv_value(value):
            if isinstance(value,(dict,list)):
                value=json.dumps(value,ensure_ascii=False)
            if value is None:
                return ""
            text=str(value)
            # Keep free text and campaign strings from becoming spreadsheet formulas.
            return "'"+text if text.startswith(("=","+","-","@","\t","\r")) else text
        for row in rows: writer.writerow([csv_value(v) for v in row.values()])
        return StreamingResponse(iter([buf.getvalue()]),media_type="text/csv",headers={"Content-Disposition":f"attachment; filename=swa-{dataset}.csv"})
    except Exception as exc:
        raise HTTPException(503,"Export is temporarily unavailable.") from exc
