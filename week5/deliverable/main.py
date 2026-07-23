"""Week 5 REST API backend with JWT-protected stub endpoints."""

from datetime import datetime
from math import atan2, cos, radians, sin, sqrt
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException, status
from pydantic import BaseModel

from auth import create_access_token, get_current_user, hash_password, require_role, verify_password

app = FastAPI(
    title="Mini Ride-Hailing API",
    version="1.0.0",
    description="REST API foundation for the ride-hailing system.",
)

USERS = {
    "rider1": {"id": "rider_001", "username": "rider1", "role": "rider", "password_hash": hash_password("test123")},
    "driver1": {"id": "driver_001", "username": "driver1", "role": "driver", "password_hash": hash_password("test123")},
}
TRIPS: dict[str, dict] = {}
IDEMPOTENCY_INDEX: dict[str, str] = {}
DRIVER_LOCATIONS: dict[str, dict] = {
    "driver_001": {"driver_id": "driver_001", "latitude": 17.3855, "longitude": 78.4871},
    "driver_002": {"driver_id": "driver_002", "latitude": 17.3890, "longitude": 78.4910},
    "driver_003": {"driver_id": "driver_003", "latitude": 17.3765, "longitude": 78.4802},
    "driver_004": {"driver_id": "driver_004", "latitude": 17.4010, "longitude": 78.4760},
    "driver_005": {"driver_id": "driver_005", "latitude": 17.3705, "longitude": 78.4990},
}


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class RideRequest(BaseModel):
    pickup_lat: float
    pickup_lng: float
    dropoff_lat: float
    dropoff_lng: float
    idempotency_key: str | None = None


class RideResponse(BaseModel):
    id: str
    status: str
    driver_eta_minutes: float | None = None


class DriverLocationUpdate(BaseModel):
    latitude: float
    longitude: float


class NearbyDriver(BaseModel):
    driver_id: str
    latitude: float
    longitude: float
    distance_km: float


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius_km = 6371
    phi1, phi2 = radians(lat1), radians(lat2)
    dphi = radians(lat2 - lat1)
    dlambda = radians(lon2 - lon1)
    a = sin(dphi / 2) ** 2 + cos(phi1) * cos(phi2) * sin(dlambda / 2) ** 2
    return radius_km * 2 * atan2(sqrt(a), sqrt(1 - a))


@app.post("/v1/auth/login", response_model=LoginResponse)
def login(credentials: LoginRequest):
    user = USERS.get(credentials.username)
    if not user or not verify_password(credentials.password, user["password_hash"]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    return LoginResponse(access_token=create_access_token(user["id"], user["role"]))


@app.post("/v1/rides/request", response_model=RideResponse, status_code=status.HTTP_201_CREATED)
def request_ride(ride: RideRequest, current_user: dict = Depends(require_role("rider"))):
    if ride.idempotency_key and ride.idempotency_key in IDEMPOTENCY_INDEX:
        trip = TRIPS[IDEMPOTENCY_INDEX[ride.idempotency_key]]
        return RideResponse(id=trip["id"], status=trip["status"], driver_eta_minutes=trip.get("driver_eta_minutes"))

    trip_id = str(uuid4())
    TRIPS[trip_id] = {
        "id": trip_id,
        "rider_id": current_user["sub"],
        "pickup_lat": ride.pickup_lat,
        "pickup_lng": ride.pickup_lng,
        "dropoff_lat": ride.dropoff_lat,
        "dropoff_lng": ride.dropoff_lng,
        "status": "MATCHING",
        "driver_eta_minutes": None,
        "created_at": datetime.utcnow().isoformat(),
    }
    if ride.idempotency_key:
        IDEMPOTENCY_INDEX[ride.idempotency_key] = trip_id
    return RideResponse(id=trip_id, status="MATCHING")


@app.get("/v1/rides/{ride_id}", response_model=RideResponse)
def get_ride(ride_id: str, current_user: dict = Depends(get_current_user)):
    trip = TRIPS.get(ride_id)
    if not trip:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ride not found")
    return RideResponse(id=trip["id"], status=trip["status"], driver_eta_minutes=trip.get("driver_eta_minutes"))


@app.post("/v1/drivers/location", status_code=status.HTTP_204_NO_CONTENT)
def update_driver_location(location: DriverLocationUpdate, current_user: dict = Depends(require_role("driver"))):
    DRIVER_LOCATIONS[current_user["sub"]] = {
        "driver_id": current_user["sub"],
        "latitude": location.latitude,
        "longitude": location.longitude,
        "updated_at": datetime.utcnow().isoformat(),
    }
    return None


@app.get("/v1/drivers/nearby", response_model=list[NearbyDriver])
def get_nearby_drivers(lat: float, lng: float, current_user: dict = Depends(require_role("rider"))):
    ranked = []
    for driver in DRIVER_LOCATIONS.values():
        distance = haversine_km(lat, lng, driver["latitude"], driver["longitude"])
        ranked.append(NearbyDriver(**driver, distance_km=round(distance, 3)))
    return sorted(ranked, key=lambda driver: driver.distance_km)[:5]


@app.get("/health")
def health_check():
    return {"status": "ok", "timestamp": datetime.utcnow().isoformat()}
