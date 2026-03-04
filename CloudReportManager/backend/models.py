from sqlalchemy import Column, String, Float, DateTime, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from datetime import datetime
import uuid
from .database import Base

class Measurement(Base):
    __tablename__ = "measurements"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ts = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False, index=True)
    source = Column(String, nullable=False, index=True)
    temperature = Column(Float, nullable=True)
    pressure = Column(Float, nullable=True)
    energy = Column(Float, nullable=True)
    material = Column(Float, nullable=True)
    cycle_time = Column(Float, nullable=True)
    payload = Column(JSONB, nullable=True)

    # Compound index for source and ts
    __table_args__ = (
        Index('ix_measurements_source_ts', 'source', 'ts'),
    )
