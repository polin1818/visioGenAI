from sqlalchemy import Column, Integer, String, Boolean, Float, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.models.base import Base

class MarketplaceItem(Base):
    __tablename__ = "marketplace_items"
    __table_args__ = {'extend_existing': True}  # ← important pour éviter l'erreur

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    creation_id = Column(Integer, ForeignKey("creations.id"))
    title = Column(String, nullable=True)
    description = Column(String, nullable=True)
    type = Column(String, nullable=False)
    url = Column(String, nullable=False)
    is_public = Column(Boolean, default=False)
    price = Column(Float, default=0.0)
    sold_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    owner = relationship("User", back_populates="marketplace_items")
    creation = relationship("Creation", back_populates="marketplace_item")
