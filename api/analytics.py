from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import json
import numpy as np
from statistics import mean
import uvicorn

app = FastAPI()

# Enable CORS for POST from any origin
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["POST"],
    allow_headers=["*"],
)

# Load telemetry data (in Vercel, this file must be in root)
with open("q-vercel-latency.json", "r") as f:
    DATA = json.load(f)

class Request(BaseModel):
    regions: list[str]
    threshold_ms: int

@app.post("/analytics")
async def get_metrics(req: Request):
    results = {}
    for region in req.regions:
        region_data = [d for d in DATA if d.get("region") == region]
        if not region_data:
            results[region] = {"error": "No data"}
            continue
        
        latencies = [d["latency_ms"] for d in region_data]
        uptimes = [d["uptime"] for d in region_data]
        
        # Metrics
        avg_latency = mean(latencies)
        p95_latency = np.percentile(latencies, 95)
        avg_uptime = mean(uptimes)
        breaches = sum(1 for lat in latencies if lat > req.threshold_ms)
        
        results[region] = {
            "avg_latency": round(avg_latency, 2),
            "p95_latency": round(p95_latency, 2),
            "avg_uptime": round(avg_uptime, 2),
            "breaches": breaches
        }
    return results

# Vercel needs this for serverless (FastAPI ASGI)
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=3000)
