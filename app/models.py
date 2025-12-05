import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    String,
    Integer,
    DateTime,
    Boolean,
    ForeignKey,
    CheckConstraint,
    Index,
    func,
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


def gen_uuid() -> str:
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"

    user_id = Column(String, primary_key=True, default=gen_uuid)
    username = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    first_name = Column(String)
    last_name = Column(String)
    address_street = Column(String)
    address_number = Column(String)
    address_city = Column(String)
    address_country = Column(String)
    address_postal_code = Column(String)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Item(Base):
    __tablename__ = "items"

    item_id = Column(String, primary_key=True, default=gen_uuid)
    seller_id = Column(String, ForeignKey("users.user_id"), nullable=False)
    title = Column(String, nullable=False)
    description = Column(String)
    keywords = Column(String)
    quantity = Column(Integer, default=1)
    condition = Column(String)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    seller = relationship("User")


class Auction(Base):
    __tablename__ = "auctions"

    auction_id = Column(String, primary_key=True, default=gen_uuid)
    item_id = Column(String, ForeignKey("items.item_id"), nullable=False)
    auction_type = Column(String, nullable=False)  # 'FORWARD' or 'DUTCH'
    start_price = Column(Integer, nullable=False)
    reserve_price = Column(Integer)
    current_price = Column(Integer)
    start_time = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    end_time = Column(DateTime(timezone=True))  # forward expiry / dutch L
    dutch_step = Column(Integer)  # price decrement
    dutch_step_interval_seconds = Column(Integer)
    status = Column(String, nullable=False, default="RUNNING")  # RUNNING, ENDED, CANCELLED
    winner_user_id = Column(String, ForeignKey("users.user_id"))
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        CheckConstraint("auction_type in ('FORWARD','DUTCH')"),
    )

    item = relationship("Item")
    winner = relationship("User", foreign_keys=[winner_user_id])


class Bid(Base):
    __tablename__ = "bids"

    bid_id = Column(String, primary_key=True, default=gen_uuid)
    auction_id = Column(String, ForeignKey("auctions.auction_id"), nullable=False)
    bidder_id = Column(String, ForeignKey("users.user_id"), nullable=False)
    amount = Column(Integer, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    withdrawn = Column(Boolean, default=False)

    auction = relationship("Auction")
    bidder = relationship("User")


# Indexes
Index("idx_auctions_status_endtime", Auction.status, Auction.end_time)
Index("idx_bids_auction_created_at", Bid.auction_id, Bid.created_at.desc())
