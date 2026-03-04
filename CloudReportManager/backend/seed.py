import random
import uuid
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from database import SessionLocal, engine
import models

def seed_data():
    db: Session = SessionLocal()
    # Check if we already have data
    if db.query(models.Measurement).count() > 0:
        print("Data already exists. Skipping seed.")
        return

    print("Seeding 1000 sample rows...")
    sources = ["PLC1", "PLC2"]
    base_time = datetime.utcnow() - timedelta(days=7)
    
    measurements = []
    for i in range(1000):
        ts = base_time + timedelta(minutes=i * 10) # Spread over ~7 days
        source = random.choice(sources)
        
        m = models.Measurement(
            id=uuid.uuid4(),
            ts=ts,
            source=source,
            temperature=random.uniform(50.0, 80.0),
            pressure=random.uniform(2.0, 6.0),
            energy=random.uniform(1.0, 5.0),
            material=random.uniform(0.1, 2.0),
            cycle_time=random.uniform(10.0, 30.0),
            payload={"status": random.choice(["Running", "Idle", "Maintenance"])}
        )
        measurements.append(m)
        
        if len(measurements) >= 100:
            db.bulk_save_objects(measurements)
            db.commit()
            measurements = []
            print(f"Inserted {i+1} rows...")

    if measurements:
        db.bulk_save_objects(measurements)
        db.commit()
        
    print("Seed complete.")
    db.close()

if __name__ == "__main__":
    seed_data()
