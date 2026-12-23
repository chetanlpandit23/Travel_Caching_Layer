import time
from sqlalchemy import create_engine, Column, Integer, String, Float
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = "sqlite:///./travel_agency.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class GroupTour(Base):
    __tablename__ = "group_tours"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True)
    destination = Column(String)
    price = Column(Float)
    available_seats = Column(Integer)

class Booking(Base):
    __tablename__ = "bookings"
    id = Column(Integer, primary_key=True, index=True)
    tour_id = Column(Integer, index=True)
    customer_name = Column(String)
    seats_booked = Column(Integer)
    idempotency_key = Column(String, unique=True, index=True)

def init_db():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    if db.query(GroupTour).count() == 0:
        tours = [
            GroupTour(title="Patagonia Alpine Trek", destination="Chile & Argentina", price=3200.0, available_seats=12),
            GroupTour(title="Kyoto Cultural Immersion", destination="Japan", price=2850.0, available_seats=15),
            GroupTour(title="Amalfi Coast Culinary Tour", destination="Italy", price=2400.0, available_seats=10),
        ]
        db.add_all(tours)
        db.commit()
    db.close()

def simulate_heavy_db_query():
    time.sleep(0.12)
