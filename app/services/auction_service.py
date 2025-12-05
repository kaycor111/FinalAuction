# app/services/auction_service.py
from datetime import datetime, timezone
from typing import Optional

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Auction, Bid, Item, User
from app.schema import AuctionCreate, AuctionOut, BidRequest


# ================== HELPERS ==================

def compute_dutch_price(a: Auction, now: datetime) -> int:
    """
    Compute current Dutch auction price given time.
    """
    if not a.dutch_step or not a.dutch_step_interval_seconds:
        return a.current_price or a.start_price
    if now < a.start_time:
        return a.start_price
    elapsed = (now - a.start_time).total_seconds()
    steps = int(elapsed // a.dutch_step_interval_seconds)
    price = a.start_price - steps * a.dutch_step
    if a.reserve_price is not None:
        price = max(price, a.reserve_price)
    return max(price, 0)


def compute_time_remaining(a: Auction, now: datetime) -> Optional[int]:
    """
    Compute remaining time in seconds until auction end, or None if no end_time.
    """
    if not a.end_time:
        return None
    diff = int((a.end_time - now).total_seconds())
    return diff if diff > 0 else 0


# ================== SERVICE FUNCTIONS ==================

def create_auction_service(
    auction_in: AuctionCreate,
    current_user: User,
    db: Session,
) -> AuctionOut:
    """
    Business logic for creating an auction (UC3 start).
    """
    item = db.get(Item, auction_in.item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    if item.seller_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Not owner of item")

    if auction_in.auction_type not in ("FORWARD", "DUTCH"):
        raise HTTPException(status_code=400, detail="Invalid auction type")

    if auction_in.auction_type == "DUTCH":
        if not auction_in.dutch_step or not auction_in.dutch_step_interval_seconds:
            raise HTTPException(
                status_code=400,
                detail="Dutch auctions require dutch_step and dutch_step_interval_seconds",
            )

    a = Auction(
        item_id=auction_in.item_id,
        auction_type=auction_in.auction_type,
        start_price=auction_in.start_price,
        current_price=auction_in.start_price,
        reserve_price=auction_in.reserve_price,
        end_time=auction_in.end_time,
        dutch_step=auction_in.dutch_step,
        dutch_step_interval_seconds=auction_in.dutch_step_interval_seconds,
        status="RUNNING",
    )
    db.add(a)
    db.commit()
    db.refresh(a)

    now = datetime.now(timezone.utc)
    time_rem = compute_time_remaining(a, now)
    return AuctionOut(
        auction_id=a.auction_id,
        item_id=a.item_id,
        auction_type=a.auction_type,
        current_price=a.current_price,
        status=a.status,
        time_remaining_seconds=time_rem,
    )


def place_bid_service(
    auction_id: str,
    bid_req: BidRequest,
    current_user: User,
    db: Session,
) -> AuctionOut:
    """
    Business logic for UC3.1 forward auction bidding.
    Ensures atomicity via SELECT ... FOR UPDATE.
    """
    now = datetime.now(timezone.utc)

    with db.begin():
        a = (
            db.execute(
                select(Auction)
                .where(Auction.auction_id == auction_id)
                .with_for_update()
            )
        ).scalar_one_or_none()

        if not a:
            raise HTTPException(status_code=404, detail="Auction not found")
        if a.auction_type != "FORWARD":
            raise HTTPException(status_code=400, detail="Use /buy-now for Dutch auctions")
        if a.status != "RUNNING":
            raise HTTPException(status_code=400, detail="Auction not running")

        if a.end_time and now >= a.end_time:
            a.status = "ENDED"
            db.add(a)
            raise HTTPException(status_code=400, detail="Auction has ended")

        current_price = a.current_price or a.start_price
        if bid_req.amount <= current_price:
            raise HTTPException(
                status_code=400,
                detail=f"Bid must be > current price ({current_price})",
            )

        b = Bid(
            auction_id=a.auction_id,
            bidder_id=current_user.user_id,
            amount=bid_req.amount,
        )
        db.add(b)

        a.current_price = bid_req.amount
        db.add(a)

    db.refresh(a)
    time_rem = compute_time_remaining(a, now)
    return AuctionOut(
        auction_id=a.auction_id,
        item_id=a.item_id,
        auction_type=a.auction_type,
        current_price=a.current_price,
        status=a.status,
        time_remaining_seconds=time_rem,
    )


def buy_now_service(
    auction_id: str,
    current_user: User,
    db: Session,
) -> AuctionOut:
    """
    Business logic for UC3.2 Dutch auction buy-now.
    Ends auction atomically for the first successful caller.
    """
    now = datetime.now(timezone.utc)

    with db.begin():
        a = (
            db.execute(
                select(Auction)
                .where(Auction.auction_id == auction_id)
                .with_for_update()
            )
        ).scalar_one_or_none()

        if not a:
            raise HTTPException(status_code=404, detail="Auction not found")
        if a.auction_type != "DUTCH":
            raise HTTPException(
                status_code=400, detail="buy-now only for Dutch auctions"
            )
        if a.status != "RUNNING":
            raise HTTPException(status_code=400, detail="Auction not running")

        if a.end_time and now >= a.end_time:
            a.status = "ENDED"
            db.add(a)
            raise HTTPException(status_code=400, detail="Auction expired")

        curr_price = compute_dutch_price(a, now)

        a.current_price = curr_price
        a.winner_user_id = current_user.user_id
        a.status = "ENDED"
        db.add(a)

    db.refresh(a)
    return AuctionOut(
        auction_id=a.auction_id,
        item_id=a.item_id,
        auction_type=a.auction_type,
        current_price=a.current_price,
        status=a.status,
        time_remaining_seconds=0,
    )
