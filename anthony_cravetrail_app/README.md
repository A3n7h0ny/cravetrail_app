# CraveTrail — Street Food & Coffee Passport

A multi-screen Flet application backed by a FastAPI REST API and JSON persistence (`backend/data/spots.json`).

## Features
- Browse street food, coffee stops, and market picks with category filter chips and search
- Add new spots via a modal dialog (`POST /spots`)
- Bookmark/save spots (`POST` / `DELETE /spots/{id}/save`) and filter by **Saved**
- Inspect spot tasting notes and toggle **Visited** status (`POST /spots/{id}/visited`)

## Folder Structure
- `backend/main.py` — FastAPI server and endpoints
- `backend/data/spots.json` — Persistent JSON spot records
- `frontend/main.py` — Flet user interface

## How to Run
1. Install dependencies: `pip install fastapi uvicorn flet httpx`
2. Start backend: `uvicorn backend.main:app --reload`
3. Run Flet app: `python frontend/main.py`


# CraveTrail — Street Food & Coffee Passport

A Flet application paired with a FastAPI backend and JSON data storage (`backend/data/spots.json`).

## Setup & Run
1. Install dependencies:
   `pip install -r requirements.txt`
2. Start the FastAPI backend:
   `uvicorn backend.main:app --reload`
3. Run the Flet frontend (in a second terminal):
   `python frontend/main.py`