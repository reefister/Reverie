"""Integration test: use a disposable pgvector database, fake AI, synthetic export."""
import json
import os
import runpy
import tempfile
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
import psycopg2

def run():
    connect = lambda: psycopg2.connect(host="127.0.0.1", port=os.environ["REVERIE_TEST_PORT"],
                                       dbname="reverie_test", user="postgres",
                                       password="synthetic-test-only")
    from database.migrate import SCHEMA
    with connect() as conn, conn.cursor() as cur:
        cur.execute(SCHEMA)
        cur.execute("SELECT count(*) FROM journal_entries")
        assert cur.fetchone()[0] == 0
    groq = Mock()
    groq.chat.completions.create.return_value.choices = [
        SimpleNamespace(message=SimpleNamespace(content='["learning", "walking"]'))]
    cohere = Mock()
    cohere.embed.return_value.embeddings.float = [[0.1] * 1024]
    modules = ["entries_ingest", "sentiment_ingest", "concepts_ingest", "embeddings_ingest"]
    original = Path.cwd()
    sys.path.insert(0, str(original))
    with tempfile.TemporaryDirectory() as directory:
        try:
            os.chdir(directory)
            Path("Reverie.json").write_text(json.dumps({"entries":[
                {"uuid":"synthetic-1","text":"I enjoyed learning.","creationDate":"2026-01-01T00:00:00Z"}
            ]}))
            with patch("app.db.get_connection", connect), patch("dotenv.load_dotenv"), \
                    patch("groq.Groq", return_value=groq), patch("cohere.ClientV2", return_value=cohere):
                for _ in range(2):
                    for module in modules:
                        runpy.run_module("ingestion." + module, run_name="__main__")
        finally:
            os.chdir(original)
    with connect() as conn, conn.cursor() as cur:
        cur.execute("""SELECT count(*), count(sentiment), count(concepts), count(embeddings)
                       FROM entry_features""")
        assert cur.fetchone() == (1,1,1,1)
        cur.execute("SELECT count(*) FROM journal_entries")
        assert cur.fetchone() == (1,)
    assert groq.chat.completions.create.call_count == 1
    assert cohere.embed.call_count == 1
    print("PASS: two full ingestion runs, one entry, one feature, one request per mocked provider")

if __name__ == "__main__":
    run()
