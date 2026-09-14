-- EduMind V2: account-level learning settings and auditable learner activity.
-- Apply after 0001_pgvector.sql.

CREATE TABLE IF NOT EXISTS user_preferences (
    user_id VARCHAR(36) PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    daily_goal_minutes INTEGER NOT NULL DEFAULT 30,
    reminders_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    preferred_difficulty VARCHAR(40) NOT NULL DEFAULT 'beginner',
    preferred_resource_type VARCHAR(40) NOT NULL DEFAULT 'balanced',
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS learning_activities (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    activity_type VARCHAR(50) NOT NULL,
    title VARCHAR(512) NOT NULL,
    context_type VARCHAR(40),
    context_id VARCHAR(36),
    metadata_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_learning_activities_user_id ON learning_activities (user_id);
CREATE INDEX IF NOT EXISTS ix_learning_activities_context_id ON learning_activities (context_id);
CREATE INDEX IF NOT EXISTS ix_learning_activities_created_at ON learning_activities (created_at DESC);
