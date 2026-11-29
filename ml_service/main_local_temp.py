
from fastapi import FastAPI

app = FastAPI(title="FinLens ML Service")

@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "FinLens ML Service"
    }
