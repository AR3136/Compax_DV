import os
import uuid
import csv
import io
from datetime import datetime
from typing import List, Optional, Any, Dict
from fastapi import FastAPI, Depends, HTTPException, Header, status, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from . import models, database
from pydantic import BaseModel, Field

# Create Tables (Fallback if Alembic isn't used)
models.Base.metadata.create_all(bind=database.engine)

app = FastAPI(title="CloudReportManager API")

# CORS
origins = os.getenv("ALLOWED_ORIGINS", "*").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Config
API_KEY = os.getenv("API_KEY", "super-secret-key")
DASHBOARD_USERNAME = os.getenv("DASHBOARD_USERNAME", "admin")
DASHBOARD_PASSWORD = os.getenv("DASHBOARD_PASSWORD", "12345678")

# Pydantic Schemas
class DataPointInput(BaseModel):
    ts: datetime
    source: str
    temperature: Optional[float] = None
    pressure: Optional[float] = None
    energy: Optional[float] = None
    material: Optional[float] = None
    cycle_time: Optional[float] = None
    payload: Optional[Dict[str, Any]] = None

class IngestResponse(BaseModel):
    inserted_count: int
    rejected_rows: List[Dict[str, Any]]

class LoginRequest(BaseModel):
    username: str
    password: str

# Dependency for API Key
async def verify_api_key(x_api_key: str = Header(...)):
    if x_api_key != API_KEY:
        raise HTTPException(status_code=403, detail="Invalid API Key")
    return x_api_key

@app.get("/api/health")
def health_check():
    try:
        # Check DB connection
        database.engine.connect()
        return {"status": "Healthy", "database": "Connected"}
    except Exception as e:
        return {"status": "Degraded", "database": str(e)}

# 1. Batch Ingestion Endpoint
@app.post("/api/ingest", response_model=IngestResponse)
def ingest_batch(
    data: List[DataPointInput], 
    db: Session = Depends(database.get_db), 
    authenticated: str = Depends(verify_api_key)
):
    inserted = 0
    rejected = []
    
    for item in data:
        try:
            db_item = models.Measurement(**item.dict())
            db.add(db_item)
            inserted += 1
        except Exception as e:
            rejected.append({"row": item.dict(), "reason": str(e)})
    
    if inserted > 0:
        db.commit()
        
    return {"inserted_count": inserted, "rejected_rows": rejected}

# 2. Paginated Query Endpoint
@app.get("/api/query")
def query_data(
    source: Optional[str] = None,
    start: Optional[datetime] = None,
    end: Optional[datetime] = None,
    limit: int = Query(100, le=1000),
    offset: int = Query(0, ge=0),
    db: Session = Depends(database.get_db)
):
    query = db.query(models.Measurement)
    if source:
        query = query.filter(models.Measurement.source == source)
    if start:
        query = query.filter(models.Measurement.ts >= start)
    if end:
        query = query.filter(models.Measurement.ts <= end)
    
    total = query.count()
    items = query.order_by(models.Measurement.ts.asc()).offset(offset).limit(limit).all()
    
    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "items": items
    }

# 3. Streaming Export Endpoint
@app.get("/api/export")
def export_data(
    source: Optional[str] = None,
    start: Optional[datetime] = None,
    end: Optional[datetime] = None,
    format: str = Query("csv", regex="^(csv|txt)$"),
    db: Session = Depends(database.get_db)
):
    query = db.query(models.Measurement)
    if source:
        query = query.filter(models.Measurement.source == source)
    if start:
        query = query.filter(models.Measurement.ts >= start)
    if end:
        query = query.filter(models.Measurement.ts <= end)
    
    data = query.order_by(models.Measurement.ts.asc()).all()

    if format == "csv":
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["ID", "Timestamp", "Source", "Temp", "Press", "Energy", "Material", "CycleTime"])
        for r in data:
            writer.writerow([r.id, r.ts, r.source, r.temperature, r.pressure, r.energy, r.material, r.cycle_time])
        
        output.seek(0)
        return StreamingResponse(
            iter([output.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=export_{datetime.now().strftime('%Y%m%d')}.csv"}
        )
    else:
        # TXT Format: Human readable lines
        def generate_txt():
            yield f"Compax Industrial Report - Generated at {datetime.now()}\n"
            yield "="*80 + "\n"
            for r in data:
                yield f"[{r.ts}] Source: {r.source} | Temp: {r.temperature} | Press: {r.pressure} | Energy: {r.energy} | Status: {r.payload.get('status', 'N/A') if r.payload else 'N/A'}\n"
        
        return StreamingResponse(
            generate_txt(),
            media_type="text/plain",
            headers={"Content-Disposition": f"attachment; filename=export_{datetime.now().strftime('%Y%m%d')}.txt"}
        )

# Dashboard Auth
@app.post("/api/login")
def login(req: LoginRequest):
    if req.username == DASHBOARD_USERNAME and req.password == DASHBOARD_PASSWORD:
        return {"access": "granted", "role": "admin"}
    raise HTTPException(status_code=401, detail="Invalid credentials")
