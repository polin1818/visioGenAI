from sqlalchemy import Column, Integer, String, Boolean, DateTime
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.models.base import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=True)
    role = Column(String, default="free")
    is_active = Column(Boolean, default=True)
    daily_usage = Column(Integer, default=0)
    credits = Column(Integer, default=0)
    last_usage_reset = Column(DateTime, default=func.now())
    google_id = Column(String, nullable=True, unique=True)
    created_at = Column(DateTime, default=func.now())

    # Relations
    creations = relationship("Creation", back_populates="user", cascade="all, delete-orphan")
    marketplace_items = relationship("MarketplaceItem", back_populates="owner")
