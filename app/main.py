import json
from typing import Optional
from fastapi import FastAPI, Depends, HTTPException, Header, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.database import SessionLocal, GroupTour, Booking, init_db, simulate_heavy_db_query
from app.cache import cache

app = FastAPI(title="Boutique Travel Agency API")

@app.on_event("startup")
def startup_event():
    init_db()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

class BookingCreate(BaseModel):
    tour_id: int
    customer_name: str
    seats_booked: int

@app.get("/tours")
def list_tours(use_cache: bool = Query(True), db: Session = Depends(get_db)):
    cache_key = "tours:catalog:all"
    if use_cache:
        cached = cache.get(cache_key)
        if cached:
            return {"source": "cache", "data": json.loads(cached)}

    simulate_heavy_db_query()
    tours = db.query(GroupTour).all()
    result = [
        {
            "id": t.id,
            "title": t.title,
            "destination": t.destination,
            "price": t.price,
            "available_seats": t.available_seats,
        }
        for t in tours
    ]
    if use_cache:
        cache.setex(cache_key, 300, json.dumps(result))
    return {"source": "database", "data": result}

@app.get("/tours/{tour_id}")
def get_tour_detail(tour_id: int, use_cache: bool = Query(True), db: Session = Depends(get_db)):
    cache_key = f"tour:detail:{tour_id}"
    if use_cache:
        cached = cache.get(cache_key)
        if cached:
            return {"source": "cache", "data": json.loads(cached)}

    simulate_heavy_db_query()
    tour = db.query(GroupTour).filter(GroupTour.id == tour_id).first()
    if not tour:
        raise HTTPException(status_code=404, detail="Tour not found")

    result = {
        "id": tour.id,
        "title": tour.title,
        "destination": tour.destination,
        "price": tour.price,
        "available_seats": tour.available_seats,
    }
    if use_cache:
        cache.setex(cache_key, 600, json.dumps(result))
    return {"source": "database", "data": result}

@app.post("/bookings", status_code=201)
def create_booking(
    payload: BookingCreate,
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    db: Session = Depends(get_db),
):
    if not idempotency_key:
        raise HTTPException(status_code=400, detail="Idempotency-Key header is required")

    idemp_cache_key = f"idemp:booking:{idempotency_key}"
    cached_response = cache.get(idemp_cache_key)
    if cached_response:
        return json.loads(cached_response)

    lock_key = f"lock:{idemp_cache_key}"
    if not cache.set(lock_key, "1", nx=True, ex=10):
        raise HTTPException(status_code=409, detail="Request already in progress")

    try:
        existing_booking = db.query(Booking).filter(Booking.idempotency_key == idempotency_key).first()
        if existing_booking:
            response_data = {
                "booking_id": existing_booking.id,
                "tour_id": existing_booking.tour_id,
                "customer_name": existing_booking.customer_name,
                "seats_booked": existing_booking.seats_booked,
                "status": "confirmed (replayed)",
            }
            cache.setex(idemp_cache_key, 86400, json.dumps(response_data))
            return response_data

        tour = db.query(GroupTour).filter(GroupTour.id == payload.tour_id).first()
        if not tour:
            raise HTTPException(status_code=404, detail="Tour not found")
        if tour.available_seats < payload.seats_booked:
            raise HTTPException(status_code=400, detail="Not enough seats available")

        tour.available_seats -= payload.seats_booked
        booking = Booking(
            tour_id=payload.tour_id,
            customer_name=payload.customer_name,
            seats_booked=payload.seats_booked,
            idempotency_key=idempotency_key,
        )
        db.add(booking)
        db.commit()
        db.refresh(booking)

        cache.delete(f"tour:detail:{payload.tour_id}")
        cache.delete("tours:catalog:all")

        response_data = {
            "booking_id": booking.id,
            "tour_id": booking.tour_id,
            "customer_name": booking.customer_name,
            "seats_booked": booking.seats_booked,
            "remaining_seats": tour.available_seats,
            "status": "confirmed",
        }
        cache.setex(idemp_cache_key, 86400, json.dumps(response_data))
        return response_data
    finally:
        cache.delete(lock_key)
