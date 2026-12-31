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
    headers = {'X-API-Key':'synthetic'}
    for path in ('search','semantic_search','insights','analytics/sentiment','analytics/concept/cooccurence'):
        assert client.post('/api/'+path,json={}).status_code == 401
        r=client.post('/api/'+path,json={},headers=headers)
        assert r.status_code == 422 and r.json() == {'detail':'Invalid request parameters'}
    for path in ('entries?limit=101','entries?offset=-1','entries?start_date=bad','insights?q=synthetic&k=11','search?word='):
        assert client.get('/api/'+path,headers=headers).status_code == 422
    from app.main import expensive_requests
    expensive_requests.clear()
    for _ in range(12):
        assert client.post('/api/insights',headers=headers,json={'q':'synthetic','k':11}).status_code == 422
    assert client.post('/api/insights',headers=headers,json={'q':'synthetic','k':11}).status_code == 429
    print('PASS: POST validation, bounded parameters, sanitized validation and rate limit')
    print('PASS: ping, all protected endpoints, cache control, session validation and docs')
