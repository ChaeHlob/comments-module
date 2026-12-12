CREATE TABLE IF NOT EXISTS comments (
  id         SERIAL PRIMARY KEY,
  object_id  VARCHAR(64)   NOT NULL,
  author     VARCHAR(50)   NOT NULL,
  text       VARCHAR(1000) NOT NULL,
  created_at TIMESTAMPTZ   NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_comments_object ON comments(object_id);