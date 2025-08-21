# main.py
from fastapi import FastAPI, Depends, HTTPException, Path
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional, Dict
import os, requests

from sqlalchemy import create_engine, Column, Integer, String, Float, Text
from sqlalchemy.orm import sessionmaker, declarative_base, Session

# ---------- CONFIG ----------
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./app.db")
OPENWEATHER_KEY = os.getenv("OPENWEATHER_KEY", "")  # optional

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()

# ---------- LOCATION REGISTRY ----------
LOCATIONS: Dict[str, List[str]] = {
    "Machakos": [
        "Matuu","Ekarakara","Kithimani","Kabaa","Katheka","Machakos",
        "Kangundo","Kyangala","Kasaini","Nzaikoni","Athi River",
        "Joska","Konza","Kenplains"
    ],
    "Kakamega": [
        "Musanda","Ikolomani","Butere","Masati","Mureko","Kakamega Town",
        "Muhanda","Nanga","Sigalagala","Kiming'ini"
    ],
    "Kirinyaga": [
        "Sagana","Wanguru","Kutus","Wamumu","Githagoya","Ndima","Kerugoya"
    ],
    "Turkana": [
        "Lodwar","Kosipirr","Lokichar","Loperot","Muriling","Kainuk",
        "Anglogitat","Nganukonharengak","Kalobeyei","Oropoi","Lomelo"
    ],
    "Kilifi": [
        "Malindi","Kilifi","Watamu","Mambrui","Mtwapa"
    ]
}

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
    location: Optional[str] = Field(None, example="Nairobi,KE")  # free text (still supported)
    county: Optional[str] = Field(None, example="Machakos")
    subcounty: Optional[str] = Field(None, example="Athi River")
    purpose: Optional[str] = Field(None, example="food")

class CountyOut(BaseModel):
    county: str
    subcounties: List[str]

# ---------- APP ----------
app = FastAPI(title="Plant Recommender - Hackathon MVP")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # relax for hackathon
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

# ---------- UTIL: weather ----------
def get_weather_for_location(location: str):
    """Return {'temp':C, 'rain_mm': maybe} or None if no key / failed."""
    if not OPENWEATHER_KEY:
        return None
    url = "http://api.openweathermap.org/data/2.5/weather"
    params = {"q": location, "appid": OPENWEATHER_KEY, "units": "metric"}
    try:
        r = requests.get(url, params=params, timeout=6)
        if r.status_code != 200:
            return None
        d = r.json()
        temp = d.get("main", {}).get("temp")
        # Rain is often missing in current weather; we'll use it if present
        rain = None
        if "rain" in d and isinstance(d["rain"], dict):
            rain = d["rain"].get("1h") or d["rain"].get("3h")
        return {"temp": temp, "rain_mm": rain}
    except requests.RequestException:
        return None

# ---------- UTIL: locations ----------
def validate_location(county: Optional[str], subcounty: Optional[str]):
    if county is None and subcounty is None:
        return
    if county is None and subcounty is not None:
        raise HTTPException(400, "If you provide subcounty, you must also provide county.")
    if county not in LOCATIONS:
        raise HTTPException(400, f"Unknown county '{county}'. Available: {list(LOCATIONS.keys())}")
    if subcounty is not None and subcounty not in LOCATIONS[county]:
        raise HTTPException(400, f"Unknown subcounty '{subcounty}' for county '{county}'. "
                                 f"Available: {LOCATIONS[county]}")

def build_weather_query(req: RecommendRequest) -> Optional[str]:
    # priority: county/subcounty → free text 'location'
    if req.county:
        if req.subcounty:
            return f"{req.subcounty}, {req.county}, KE"
        return f"{req.county}, KE"
    if req.location:
        return req.location
    return None

# ---------- RECOMMENDER ----------
def recommend_crops(db: Session, soil: Optional[str], rainfall: Optional[int], temp: Optional[float]):
    q = db.query(Crop)
    if soil:
        q = q.filter(Crop.soil_type.ilike(f"%{soil}%"))
    candidates = q.all()
    results = []
    for c in candidates:
        ok = True
        if rainfall is not None and c.min_rainfall_mm is not None and c.max_rainfall_mm is not None:
            ok = ok and (c.min_rainfall_mm <= rainfall <= c.max_rainfall_mm)
        if temp is not None and c.min_temp_c is not None and c.max_temp_c is not None:
            ok = ok and (c.min_temp_c <= temp <= c.max_temp_c)
        if ok:
            results.append(c)
    return results

# ---------- ROUTES: recommend ----------
@app.post("/recommend", response_model=List[CropOut])
def recommend(req: RecommendRequest, db: Session = Depends(get_db)):
    # Validate location if provided
    validate_location(req.county, req.subcounty)

    # If any key weather inputs are missing, try to fill using location
    weather_q = build_weather_query(req)
    if weather_q and (req.temperature_c is None or req.rainfall_mm is None):
        weather = get_weather_for_location(weather_q)
        if weather:
            if req.temperature_c is None and weather.get("temp") is not None:
                req.temperature_c = weather["temp"]
            if req.rainfall_mm is None and weather.get("rain_mm") is not None:
                try:
                    req.rainfall_mm = int(weather["rain_mm"])
                except (TypeError, ValueError):
                    pass

    # Require at least one signal to make a useful recommendation
    if req.soil_type is None and req.rainfall_mm is None and req.temperature_c is None:
        raise HTTPException(status_code=400, detail=(
            "Provide at least one of: soil_type, rainfall_mm, temperature_c, "
            "or a valid county/subcounty/location to infer weather."
        ))

    results = recommend_crops(db, req.soil_type, req.rainfall_mm, req.temperature_c)
    return results

# ---------- ROUTES: crops ----------
@app.get("/crops", response_model=List[CropOut])
def list_crops(db: Session = Depends(get_db)):
    return db.query(Crop).all()

@app.get("/crops/{crop_id}", response_model=CropOut)
def get_crop(crop_id: int, db: Session = Depends(get_db)):
    c = db.query(Crop).get(crop_id)  # ok for hackathon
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

# ---------- ROUTES: locations ----------
@app.get("/locations", response_model=List[CountyOut])
def get_locations():
    return [{"county": k, "subcounties": v} for k, v in LOCATIONS.items()]

@app.get("/locations/counties", response_model=List[str])
def get_counties():
    return list(LOCATIONS.keys())

@app.get("/locations/{county}/subcounties", response_model=List[str])
def get_subcounties(
    county: str = Path(..., description="County name, e.g. 'Machakos'")
):
    if county not in LOCATIONS:
        raise HTTPException(404, f"Unknown county '{county}'. Available: {list(LOCATIONS.keys())}")
    return LOCATIONS[county]

# root
@app.get("/")
def root():
    return {"ok": True, "docs": "/docs"}
