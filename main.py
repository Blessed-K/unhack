# main.py
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional
import os, requests

from sqlalchemy import create_engine, Column, Integer, String, Float, Text
from sqlalchemy.orm import sessionmaker, declarative_base, Session

# ---------- CONFIG ----------
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./app.db")
OPENWEATHER_KEY = os.getenv("OPENWEATHER_KEY", "")  # optional

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()

# ---------- MODELS ----------
class Crop(Base):
    __tablename__ = "crops"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    soil_type = Column(String, nullable=False)            # e.g. 'loamy'
    min_rainfall_mm = Column(Integer, nullable=True)
    max_rainfall_mm = Column(Integer, nullable=True)
    min_temp_c = Column(Float, nullable=True)
    max_temp_c = Column(Float, nullable=True)
    planting_season = Column(String, nullable=True)
    category = Column(String, nullable=True)
    notes = Column(Text, nullable=True)

Base.metadata.create_all(bind=engine)

# ---------- SCHEMAS ----------
class CropOut(BaseModel):
    id: int
    name: str
    soil_type: str
    min_rainfall_mm: Optional[int]
    max_rainfall_mm: Optional[int]
    min_temp_c: Optional[float]
    max_temp_c: Optional[float]
    planting_season: Optional[str]
    category: Optional[str]
    notes: Optional[str]
    class Config:
        orm_mode = True

class RecommendRequest(BaseModel):
    soil_type: Optional[str] = Field(None, example="loamy")
    rainfall_mm: Optional[int] = Field(None, example=600)
    temperature_c: Optional[float] = Field(None, example=24.5)
    location: Optional[str] = Field(None, example="Nairobi,KE")  # optional: fallback to weather API
    purpose: Optional[str] = Field(None, example="food")

# ---------- APP ----------
app = FastAPI(title="Plant Recommender - Hackathon MVP")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ---------- UTIL: weather (simple) ----------
def get_weather_for_location(location: str):
    """Return {'temp':C, 'rain_mm': maybe} or None if no key / failed."""
    if not OPENWEATHER_KEY:
        return None
    url = "http://api.openweathermap.org/data/2.5/weather"
    params = {"q": location, "appid": OPENWEATHER_KEY, "units": "metric"}
    r = requests.get(url, params=params, timeout=5)
    if r.status_code != 200:
        return None
    d = r.json()
    temp = d.get("main", {}).get("temp")
    # rain (last hour) if available
    rain = None
    if "rain" in d and isinstance(d["rain"], dict):
        # openweather uses "1h" or "3h"
        rain = d["rain"].get("1h") or d["rain"].get("3h")
    return {"temp": temp, "rain_mm": rain}

# ---------- CRUD / Recommender ----------
def recommend_crops(db: Session, soil: Optional[str], rainfall: Optional[int], temp: Optional[float]):
    # Very simple rule-based filter: match soil_type exactly and check rainfall/temp ranges when present.
    q = db.query(Crop)
    if soil:
        q = q.filter(Crop.soil_type.ilike(f"%{soil}%"))
    candidates = q.all()
    results = []
    for c in candidates:
        ok = True
        # rainfall checks
        if rainfall is not None and c.min_rainfall_mm is not None and c.max_rainfall_mm is not None:
            ok = ok and (c.min_rainfall_mm <= rainfall <= c.max_rainfall_mm)
        # temp checks
        if temp is not None and c.min_temp_c is not None and c.max_temp_c is not None:
            ok = ok and (c.min_temp_c <= temp <= c.max_temp_c)
        if ok:
            results.append(c)
    return results

@app.post("/recommend", response_model=List[CropOut])
def recommend(req: RecommendRequest, db: Session = Depends(get_db)):
    # if user provided location but not weather, try to fetch weather
    if (req.temperature_c is None or req.rainfall_mm is None) and req.location:
        weather = get_weather_for_location(req.location)
        if weather:
            if req.temperature_c is None and weather.get("temp") is not None:
                req.temperature_c = weather["temp"]
            if req.rainfall_mm is None and weather.get("rain_mm") is not None:
                req.rainfall_mm = int(weather["rain_mm"])
    # require at least some inputs to make a recommendation
    if req.soil_type is None and req.rainfall_mm is None and req.temperature_c is None:
        raise HTTPException(status_code=400, detail="Provide at least soil_type, rainfall_mm, temperature_c or location.")
    results = recommend_crops(db, req.soil_type, req.rainfall_mm, req.temperature_c)
    return results

@app.get("/crops", response_model=List[CropOut])
def list_crops(db: Session = Depends(get_db)):
    return db.query(Crop).all()

@app.get("/crops/{crop_id}", response_model=CropOut)
def get_crop(crop_id: int, db: Session = Depends(get_db)):
    c = db.query(Crop).get(crop_id)
    if not c:
        raise HTTPException(404, "crop not found")
    return c

# seed route to create sample crops quickly
@app.post("/seed")
def seed(db: Session = Depends(get_db)):
    sample = [
        {"name":"Maize","soil_type":"loamy","min_rainfall_mm":500,"max_rainfall_mm":900,"min_temp_c":15,"max_temp_c":32,"planting_season":"long rains","category":"food"},
        {"name":"Beans","soil_type":"loamy","min_rainfall_mm":400,"max_rainfall_mm":800,"min_temp_c":18,"max_temp_c":30,"planting_season":"long rains","category":"food"},
        {"name":"Sorghum","soil_type":"sandy","min_rainfall_mm":250,"max_rainfall_mm":600,"min_temp_c":20,"max_temp_c":35,"planting_season":"short/long rains","category":"food"}
    ]
    for s in sample:
        exists = db.query(Crop).filter(Crop.name==s["name"]).first()
        if not exists:
            db.add(Crop(**s))
    db.commit()
    return {"seeded": True}

# root
@app.get("/")
def root():
    return {"ok": True, "docs": "/docs"}
