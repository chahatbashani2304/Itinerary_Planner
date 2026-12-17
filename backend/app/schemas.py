from pydantic import BaseModel, Field

LEVELS = "^(low|medium|high)$"


class RecommendRequest(BaseModel):
    query: str = Field(min_length=2, max_length=200)
    # Rough Delhi-NCR bounding box: rejects obviously bad coordinates
    lat: float = Field(ge=28.0, le=29.2)
    lon: float = Field(ge=76.5, le=77.8)
    hour: int = Field(ge=0, le=23)
    budget: str | None = Field(default=None, pattern=LEVELS)
    crowd_tolerance: str = Field(default="medium", pattern=LEVELS)
    lam: float = Field(default=0.2, ge=0.0, le=1.0)
    top_k: int = Field(default=5, ge=1, le=20)


class ItineraryRequest(RecommendRequest):
    days: int = Field(default=2, ge=1, le=7)


class PlaceResult(BaseModel):
    id: str
    name: str
    category: str
    score: float
    semantic: float
    context: float
    distance_km: float
    features: dict[str, float]


class RecommendResponse(BaseModel):
    is_raining: bool
    latency_ms: float
    results: list[PlaceResult]


class Stop(BaseModel):
    id: str
    name: str


class ItineraryDay(BaseModel):
    day: int
    km: float
    naive_km: float
    stops: list[Stop]


class ItineraryResponse(BaseModel):
    id: str
    is_raining: bool
    days: list[ItineraryDay]

class PoolRequestIn(BaseModel):
    user_type: str = Field(pattern="^(single|couple|family)$")
    budget: str = Field(pattern=LEVELS)
    smoker: bool
    lat: float = Field(ge=28.0, le=29.2)
    lon: float = Field(ge=76.5, le=77.8)
    destination: str  # place id
    depart_hour: float = Field(ge=0, le=24)


class PoolRequestOut(BaseModel):
    id: str
    status: str
    partner_id: str | None = None