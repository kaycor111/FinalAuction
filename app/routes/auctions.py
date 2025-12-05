# app/routes/auctions.py
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.schema import AuctionCreate, AuctionOut, BidRequest
from app.services.auth_service import get_db, get_current_user
from app.services.auction_service import (
    create_auction_service,
    place_bid_service,
    buy_now_service,
)

router = APIRouter(prefix="/auctions", tags=["auctions"])


@router.post("/", response_model=AuctionOut, status_code=201)
def create_auction(
    auction_in: AuctionCreate,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    UC3: Create auction (forward or Dutch).
    """
    return create_auction_service(auction_in, current_user, db)


@router.post("/{auction_id}/bid", response_model=AuctionOut)
def place_bid(
    auction_id: str,
    bid_req: BidRequest,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    UC3.1: Forward auction bidding.
    """
    return place_bid_service(auction_id, bid_req, current_user, db)


@router.post("/{auction_id}/buy-now", response_model=AuctionOut)
def buy_now(
    auction_id: str,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    UC3.2: Dutch auction buy-now.
    """
    return buy_now_service(auction_id, current_user, db)
