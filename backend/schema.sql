-- Apply once from the Supabase project owner/admin SQL Editor (this creates an extension and changes grants).
CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE IF NOT EXISTS quiz_versions (
  version text PRIMARY KEY, description text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(), active boolean NOT NULL DEFAULT false
);
CREATE TABLE IF NOT EXISTS model_versions (
  version text PRIMARY KEY, description text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(), active boolean NOT NULL DEFAULT false
);
INSERT INTO quiz_versions(version,description,active) VALUES ('v1.0','Original SWA 20-question quiz and options',true) ON CONFLICT DO NOTHING;
INSERT INTO model_versions(version,description,active) VALUES ('swa-model-v1','Original SWA six-dimension weighted scoring and archetype ranking',true) ON CONFLICT DO NOTHING;

CREATE TABLE IF NOT EXISTS quiz_submissions (
  submission_id uuid PRIMARY KEY,
  quiz_version text NOT NULL REFERENCES quiz_versions(version),
  model_version text NOT NULL REFERENCES model_versions(version),
  research_consent boolean NOT NULL CHECK (research_consent),
  consent_policy_version text NOT NULL,
  consent_timestamp timestamptz NOT NULL,
  primary_archetype text NOT NULL,
  secondary_archetype text NOT NULL,
  dimension_scores jsonb NOT NULL CHECK (jsonb_typeof(dimension_scores)='object'),
  session_ref uuid,
  submitted_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS quiz_answers (
  answer_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  submission_id uuid NOT NULL REFERENCES quiz_submissions(submission_id) ON DELETE CASCADE,
  question_id smallint NOT NULL CHECK (question_id BETWEEN 0 AND 19),
  selected_options jsonb NOT NULL CHECK (jsonb_typeof(selected_options)='array'),
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE(submission_id,question_id)
);
CREATE TABLE IF NOT EXISTS feedback (
  feedback_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  submission_id uuid REFERENCES quiz_submissions(submission_id) ON DELETE SET NULL,
  quiz_rating smallint CHECK (quiz_rating BETWEEN 1 AND 5),
  question_clarity_rating smallint CHECK (question_clarity_rating BETWEEN 1 AND 5),
  result_relatability_rating smallint CHECK (result_relatability_rating BETWEEN 1 AND 5),
  liked_feedback varchar(500), improvement_feedback varchar(500),
  recommendation text CHECK (recommendation IN ('Yes','Maybe','No') OR recommendation IS NULL),
  additional_feedback varchar(1000),
  created_at timestamptz NOT NULL DEFAULT now(),
  CHECK (quiz_rating IS NOT NULL OR question_clarity_rating IS NOT NULL OR result_relatability_rating IS NOT NULL OR liked_feedback IS NOT NULL OR improvement_feedback IS NOT NULL OR recommendation IS NOT NULL OR additional_feedback IS NOT NULL)
);
CREATE TABLE IF NOT EXISTS analytics_events (
  event_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  event_name text NOT NULL CHECK (event_name IN ('page_view','quiz_start','question_view','question_skip','quiz_complete','result_view','result_share_click','feedback_open','feedback_submit','social_click','quiz_restart')),
  session_id uuid,
  created_at timestamptz NOT NULL DEFAULT now(),
  page_path varchar(100) NOT NULL,
  quiz_version text,
  model_version text,
  analytics_consent_version text NOT NULL,
  analytics_consent_timestamp timestamptz NOT NULL,
  event_properties jsonb NOT NULL DEFAULT '{}',
  source varchar(50),
  campaign jsonb NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS idx_submissions_date ON quiz_submissions(submitted_at);
CREATE INDEX IF NOT EXISTS idx_submissions_primary ON quiz_submissions(primary_archetype);
CREATE INDEX IF NOT EXISTS idx_answers_question ON quiz_answers(question_id);
CREATE INDEX IF NOT EXISTS idx_feedback_date ON feedback(created_at);
CREATE INDEX IF NOT EXISTS idx_events_name_date ON analytics_events(event_name,created_at);
CREATE INDEX IF NOT EXISTS idx_events_session ON analytics_events(session_id) WHERE session_id IS NOT NULL;

-- Defense in depth for Supabase/PostgREST. No public or authenticated policies are defined.
ALTER TABLE quiz_versions ENABLE ROW LEVEL SECURITY;
ALTER TABLE model_versions ENABLE ROW LEVEL SECURITY;
ALTER TABLE quiz_submissions ENABLE ROW LEVEL SECURITY;
ALTER TABLE quiz_answers ENABLE ROW LEVEL SECURITY;
ALTER TABLE feedback ENABLE ROW LEVEL SECURITY;
ALTER TABLE analytics_events ENABLE ROW LEVEL SECURITY;

-- Do not grant direct public access. The API's database role owns only required tables.
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM PUBLIC;
REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM PUBLIC;
DO $$ BEGIN
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname='anon') THEN
    REVOKE ALL ON ALL TABLES IN SCHEMA public FROM anon;
    REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM anon;
  END IF;
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname='authenticated') THEN
    REVOKE ALL ON ALL TABLES IN SCHEMA public FROM authenticated;
    REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM authenticated;
  END IF;
END $$;
