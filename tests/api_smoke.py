"""Synthetic API checks. Executed as a standalone script with no dotenv or DB access."""
import os
from unittest.mock import patch
from fastapi.testclient import TestClient

with patch.dict(os.environ, {'API_KEY':'synthetic'}, clear=True), patch('dotenv.load_dotenv'), patch('cohere.ClientV2'), patch('groq.Groq'), patch('psycopg2.connect', side_effect=AssertionError('DB access')):
    from app.main import app
    client = TestClient(app)
    assert client.get('/api/ping').status_code == 200
    for path in ['session','entries','search','semantic_search','insights','analytics/sentiment','analytics/concept/frequency','analytics/concept/cooccurence']:
        for headers in [{}, {'X-API-Key':'wrong'}]:
            response = client.get('/api/'+path,headers=headers)
            assert response.status_code == 401, path
            assert response.headers['cache-control'] == 'no-store'
    assert client.get('/api/session',headers={'X-API-Key':'synthetic'}).json() == {'authenticated':True}
    assert client.get('/docs').status_code == 404
    print('PASS: ping, all protected endpoints, cache control, session validation and docs')
