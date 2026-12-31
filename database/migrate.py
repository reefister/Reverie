"""Create the baseline schema and enforce one feature row per journal entry."""
from contextlib import closing
from app.db import get_connection

SCHEMA = """
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS journal_entries (
    id serial PRIMARY KEY,
    dayone_id text UNIQUE,
    date timestamptz NOT NULL,
    raw_text text NOT NULL,
    raw_json jsonb NOT NULL,
    created_at timestamptz DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS entry_features (
    id serial PRIMARY KEY,
    entry_id integer NOT NULL REFERENCES journal_entries(id) ON DELETE CASCADE,
    topics jsonb, concepts jsonb, intent text, sentiment double precision,
    embeddings vector(1024)
);
CREATE UNIQUE INDEX IF NOT EXISTS entry_features_entry_id_unique ON entry_features(entry_id);
"""

def main():
    with closing(get_connection()) as conn, conn:
        with conn.cursor() as cursor:
            cursor.execute(SCHEMA)
    print("Schema migration complete")

if __name__ == "__main__":
    main()
