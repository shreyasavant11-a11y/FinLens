from fastapi import FastAPI

from routers import risk

app = FastAPI(title="RiskLens ML Service")

app.include_router(risk.router)
# Member 3: add `from routers import strategy` and
# `app.include_router(strategy.router)` here.


@app.get("/health")
def health():
    return {"status": "ok"}