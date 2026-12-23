import uuid
from fastapi.testclient import TestClient
from app.main import app
from app.database import init_db
from app.cache import cache

client = TestClient(app)

def setup_function():
    cache.flushall()
    init_db()

def test_no_stale_data_after_booking():
    res1 = client.get("/tours/1")
    assert res1.status_code == 200
    assert res1.json()["source"] == "database"
    initial_seats = res1.json()["data"]["available_seats"]

    res2 = client.get("/tours/1")
    assert res2.json()["source"] == "cache"
    assert res2.json()["data"]["available_seats"] == initial_seats

    booking_res = client.post(
        "/bookings",
        json={"tour_id": 1, "customer_name": "Aarav Patel", "seats_booked": 2},
        headers={"Idempotency-Key": str(uuid.uuid4())},
    )
    assert booking_res.status_code == 201

    res3 = client.get("/tours/1")
    assert res3.json()["source"] == "database"
    assert res3.json()["data"]["available_seats"] == initial_seats - 2

def test_poor_connectivity_retry_safety():
    idemp_key = str(uuid.uuid4())
    payload = {"tour_id": 2, "customer_name": "Meera Shah", "seats_booked": 3}

    before_seats = client.get("/tours/2").json()["data"]["available_seats"]

    r1 = client.post("/bookings", json=payload, headers={"Idempotency-Key": idemp_key})
    r2 = client.post("/bookings", json=payload, headers={"Idempotency-Key": idemp_key})
    r3 = client.post("/bookings", json=payload, headers={"Idempotency-Key": idemp_key})

    assert r1.status_code == 201
    assert r2.status_code == 201
    assert r3.status_code == 201
    assert r1.json()["booking_id"] == r2.json()["booking_id"] == r3.json()["booking_id"]

    after_seats = client.get("/tours/2").json()["data"]["available_seats"]
    assert after_seats == before_seats - 3
