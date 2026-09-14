-- Apply after 0003_course_source.sql on PostgreSQL / Supabase.
CREATE TABLE IF NOT EXISTS course_documents (
  id VARCHAR(36) PRIMARY KEY,
  course_id VARCHAR(36) NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
  document_id VARCHAR(36) NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  CONSTRAINT uq_course_document UNIQUE (course_id, document_id)
);
CREATE INDEX IF NOT EXISTS ix_course_documents_course_id ON course_documents(course_id);
CREATE INDEX IF NOT EXISTS ix_course_documents_document_id ON course_documents(document_id);

CREATE TABLE IF NOT EXISTS lesson_document_articles (
  id VARCHAR(36) PRIMARY KEY,
  lesson_id VARCHAR(36) NOT NULL UNIQUE REFERENCES lessons(id) ON DELETE CASCADE,
  document_id VARCHAR(36) NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
  content TEXT NOT NULL,
  sources JSON NOT NULL DEFAULT '[]'::json,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_lesson_document_articles_document_id ON lesson_document_articles(document_id);

CREATE TABLE IF NOT EXISTS quiz_attempts (
  id VARCHAR(36) PRIMARY KEY,
  quiz_id VARCHAR(36) NOT NULL REFERENCES quizzes(id) ON DELETE CASCADE,
  user_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  score INTEGER NOT NULL DEFAULT 0,
  total INTEGER NOT NULL DEFAULT 0,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_quiz_attempts_quiz_id ON quiz_attempts(quiz_id);
CREATE INDEX IF NOT EXISTS ix_quiz_attempts_user_id ON quiz_attempts(user_id);
CREATE INDEX IF NOT EXISTS ix_quiz_attempts_created_at ON quiz_attempts(created_at);

CREATE TABLE IF NOT EXISTS quiz_answers (
  id VARCHAR(36) PRIMARY KEY,
  attempt_id VARCHAR(36) NOT NULL REFERENCES quiz_attempts(id) ON DELETE CASCADE,
  question_id VARCHAR(36) NOT NULL REFERENCES quiz_questions(id) ON DELETE CASCADE,
  selected_answer INTEGER,
  is_correct BOOLEAN NOT NULL DEFAULT FALSE,
  CONSTRAINT uq_attempt_question UNIQUE (attempt_id, question_id)
);
CREATE INDEX IF NOT EXISTS ix_quiz_answers_attempt_id ON quiz_answers(attempt_id);
CREATE INDEX IF NOT EXISTS ix_quiz_answers_question_id ON quiz_answers(question_id);
