from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from collections import deque
from time import monotonic
from app.routes.entries import entries_router
from app.routes.search import search_router
from app.routes.semantic_search import semantic_router
from app.routes.analytics import analytics_sentiment_router, analytics_concept_frequency_router, analytics_concept_coocurrence_router
from app.routes.insights import insights_router
from fastapi.middleware.cors import CORSMiddleware
from fastapi import Depends
from app.auth import require_api_key


app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    return JSONResponse(status_code=422, content={"detail": "Invalid request parameters"})


# The application has one owner key. Bound total work per process.
requests = deque()
expensive_requests = deque()


@app.middleware("http")
async def private_responses(request, call_next):
    now = monotonic()
    expensive = request.url.path in ("/api/semantic_search", "/api/insights")
    windows = [(requests, 120)] + ([(expensive_requests, 12)] if expensive else [])
    if request.url.path != "/api/ping":
        for timestamps, maximum in windows:
            while timestamps and timestamps[0] <= now - 60:
                timestamps.popleft()
            if len(timestamps) >= maximum:
                return JSONResponse(status_code=429, content={"detail": "Too many requests"},
                                    headers={"Retry-After": "60", "Cache-Control": "no-store"})
        for timestamps, _ in windows:
            timestamps.append(now)
    try:
        response = await call_next(request)
    except Exception:
        response = JSONResponse(status_code=500, content={"detail": "Request failed"})
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/api/session", dependencies=[Depends(require_api_key)])
def check_session():
    return {"authenticated": True}


app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(entries_router,dependencies=[Depends(require_api_key)],prefix="/api")
app.include_router(search_router,dependencies=[Depends(require_api_key)],prefix="/api")
app.include_router(analytics_sentiment_router,dependencies=[Depends(require_api_key)],prefix="/api")
app.include_router(analytics_concept_frequency_router,dependencies=[Depends(require_api_key)],prefix="/api")
app.include_router(analytics_concept_coocurrence_router,dependencies=[Depends(require_api_key)],prefix="/api")
app.include_router(semantic_router,dependencies=[Depends(require_api_key)],prefix="/api")
app.include_router(insights_router,dependencies=[Depends(require_api_key)],prefix="/api")

@app.get("/api/ping")
def test_check():
    return {"status":"ok"}
