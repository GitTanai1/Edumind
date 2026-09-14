-- Distinguish a normal roadmap course, a roadmap-curated YouTube course, and an imported YouTube source.
ALTER TABLE courses ADD COLUMN IF NOT EXISTS source_type VARCHAR(40) NOT NULL DEFAULT 'ROADMAP';
CREATE INDEX IF NOT EXISTS ix_courses_source_type ON courses (source_type);
