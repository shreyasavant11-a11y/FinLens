"""
strategy_app.py  (Member 3) - STANDALONE FastAPI app for the Strategy & Crisis Lab.

Run:   cd ml_service && uvicorn strategy_app:app --reload --port 8001
Docs:  http://localhost:8001/docs

This does NOT touch Member 2's main.py. At integration time Member 2 only needs:
    from routers import strategy
    app.include_router(strategy.router)
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routers import strategy

app = FastAPI(title="RiskLens - Strategy & Crisis Lab")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
app.include_router(strategy.router)


@app.get("/health")
def health():
    return {"status": "ok"}
