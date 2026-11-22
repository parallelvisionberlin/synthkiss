-- SYNTHKISS ONLY. Create a separate D1 database and bind as SYNTHKISS_DB.
CREATE TABLE IF NOT EXISTS face_swap_jobs (
 id TEXT PRIMARY KEY,
 subject TEXT NOT NULL,
 face_sha256 TEXT NOT NULL,
 token_sha256 TEXT NOT NULL,
 provider_request TEXT NOT NULL,
 quote_json TEXT NOT NULL,
 photo_expires_at TEXT NOT NULL,
 key_fingerprint TEXT NOT NULL,
 max_micros INTEGER NOT NULL,
 expires_at TEXT NOT NULL,
 created_at TEXT NOT NULL,
 budget_day TEXT,
 state TEXT NOT NULL DEFAULT 'quoted',
 task_id TEXT,
 settled_cost TEXT,
 result_key TEXT,
 error_message TEXT
);
CREATE INDEX IF NOT EXISTS idx_face_swap_jobs_subject_created ON face_swap_jobs(subject, created_at);
CREATE TABLE IF NOT EXISTS face_swap_budget (
 day TEXT PRIMARY KEY,
 reserved_micros INTEGER NOT NULL DEFAULT 0
);
