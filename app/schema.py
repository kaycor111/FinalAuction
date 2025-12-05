from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel, ConfigDict


# ===== User Schemas =====

class UserCreate(BaseModel):
    username: str
    password: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    address_street: Optional[str] = None
    address_number: Optional[str] = None
    address_city: Optional[str] = None
    address_country: Optional[str] = None
    address_postal_code: Optional[str] = None


class UserOut(BaseModel):
    user_id: str
    username: str

    model_config = ConfigDict(from_attributes=True)


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ===== Item Schemas =====

class ItemCreate(BaseModel):
    title: str
    description: Optional[str] = None
    keywords: Optional[str] = None
    quantity: int = 1
    condition: Optional[str] = None


class ItemOut(BaseModel):
    item_id: str
    title: str
    description: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


# ===== Auction Schemas =====

class AuctionCreate(BaseModel):
    item_id: str
    auction_type: str  # FORWARD or DUTCH
    start_price: int
    end_time: Optional[datetime] = None  # for forward (L) and dutch expiry
    reserve_price: Optional[int] = None
    dutch_step: Optional[int] = None
    dutch_step_interval_seconds: Optional[int] = None


class AuctionOut(BaseModel):
    auction_id: str
    item_id: str
    auction_type: str
    current_price: int
    status: str
    time_remaining_seconds: Optional[int] = None

    model_config = ConfigDict(from_attributes=True)


# ===== Bid Schemas =====

class BidRequest(BaseModel):
    amount: int
