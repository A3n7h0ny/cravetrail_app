import json
from pathlib import Path
from uuid import uuid4
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

app = FastAPI(title="CraveTrail API")

DATA_PATH = Path(__file__).resolve().parent / "data" / "spots.json"


class SpotCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=80)
    category: str = Field(..., min_length=2, max_length=40)
    neighborhood: str = Field(..., min_length=2, max_length=60)
    price_range: str = Field(default="R50 - R80", max_length=40)
    rating: float = Field(default=4.5, ge=1.0, le=5.0)
    vibe: str = Field(default="Local Gem", max_length=40)
    notes: str = Field(default="Worth checking out.", max_length=400)


def load_spots() -> list[dict]:
    with DATA_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_spots(spots: list[dict]) -> None:
    with DATA_PATH.open("w", encoding="utf-8") as f:
        json.dump(spots, f, indent=2)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/spots")
def get_spots(
    category: str | None = Query(default=None),
    saved: bool = Query(default=False),
    q: str | None = Query(default=None),
):
    spots = load_spots()
    if category and category.lower() not in ("all", "saved"):
        spots = [s for s in spots if s["category"].lower() == category.lower()]
    if saved:
        spots = [s for s in spots if s.get("saved")]
    if q and q.strip():
        needle = q.strip().lower()
        spots = [
            s
            for s in spots
            if needle in s["name"].lower()
            or needle in s["neighborhood"].lower()
            or needle in s["vibe"].lower()
            or needle in s["notes"].lower()
        ]
    return spots


@app.post("/spots", status_code=201)
def create_spot(payload: SpotCreate):
    spots = load_spots()
    new_spot = {
        "id": f"spot-{uuid4().hex[:8]}",
        "name": payload.name.strip(),
        "category": payload.category.strip(),
        "neighborhood": payload.neighborhood.strip(),
        "price_range": payload.price_range.strip() or "R50 - R80",
        "rating": round(payload.rating, 1),
        "vibe": payload.vibe.strip() or "Local Gem",
        "notes": payload.notes.strip() or "Worth checking out.",
        "saved": False,
        "visited": False,
    }
    spots.append(new_spot)
    save_spots(spots)
    return new_spot


@app.post("/spots/{spot_id}/save")
def save_spot(spot_id: str):
    spots = load_spots()
    for spot in spots:
        if spot["id"] == spot_id:
            spot["saved"] = True
            save_spots(spots)
            return spot
    raise HTTPException(status_code=404, detail="Spot not found")


@app.delete("/spots/{spot_id}/save")
def unsave_spot(spot_id: str):
    spots = load_spots()
    for spot in spots:
        if spot["id"] == spot_id:
            spot["saved"] = False
            save_spots(spots)
            return spot
    raise HTTPException(status_code=404, detail="Spot not found")


@app.post("/spots/{spot_id}/visited")
def toggle_visited(spot_id: str):
    spots = load_spots()
    for spot in spots:
        if spot["id"] == spot_id:
            spot["visited"] = not bool(spot.get("visited"))
            save_spots(spots)
            return spot
    raise HTTPException(status_code=404, detail="Spot not found")