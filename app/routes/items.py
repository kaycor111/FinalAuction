# app/routes/items.py
from datetime import datetime, timezone
from typing import Optional, List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.models import Item, Auction
from app.schema import ItemCreate, ItemOut, AuctionOut
from app.services.auth_service import get_db, get_current_user
from app.services.auction_service import compute_dutch_price, compute_time_remaining

router = APIRouter(prefix="/items", tags=["items"])


@router.post("/", response_model=ItemOut, status_code=201)
def create_item(
    item_in: ItemCreate,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    UC2: Seller uploads an item (simplified for now).
    """
    item = Item(
        seller_id=current_user.user_id,
        title=item_in.title,
        description=item_in.description,
        keywords=item_in.keywords,
        quantity=item_in.quantity,
        condition=item_in.condition,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.get("/", response_model=List[AuctionOut])
def list_active_auctions(
    keyword: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """
    UC2.1 & UC2.2: Search catalogue + display auctioned items.
    Returns RUNNING auctions with current price & time remaining.
    """
    now = datetime.now(timezone.utc)

    stmt = (
        select(Auction)
        .join(Item, Auction.item_id == Item.item_id)
        .where(Auction.status == "RUNNING")
    )

    if keyword:
        kw = f"%{keyword.lower()}%"
        stmt = stmt.where(
            func.lower(Item.title).like(kw)
            | func.lower(Item.description).like(kw)
            | func.lower(Item.keywords).like(kw)
        )

    auctions = db.execute(stmt).scalars().all()
    out: List[AuctionOut] = []

    for a in auctions:
        curr_price = a.current_price or a.start_price
        if a.auction_type == "DUTCH":
            curr_price = compute_dutch_price(a, now)
        time_rem = compute_time_remaining(a, now)
        out.append(
            AuctionOut(
                auction_id=a.auction_id,
                item_id=a.item_id,
                auction_type=a.auction_type,
                current_price=curr_price,
                status=a.status,
                time_remaining_seconds=time_rem,
            )
        )
    return out


@router.get("/{item_id}", response_model=List[AuctionOut])
def get_item_auctions(item_id: str, db: Session = Depends(get_db)):
    """
    UC2.3: Item selection – list running auctions for a given item.
    """
    now = datetime.now(timezone.utc)
    stmt = select(Auction).where(
        Auction.item_id == item_id,
        Auction.status == "RUNNING",
    )
    auctions = db.execute(stmt).scalars().all()
    if not auctions:
        raise HTTPException(status_code=404, detail="No running auctions for this item")

    out: List[AuctionOut] = []
    for a in auctions:
        curr_price = a.current_price or a.start_price
        if a.auction_type == "DUTCH":
            curr_price = compute_dutch_price(a, now)
        time_rem = compute_time_remaining(a, now)
        out.append(
            AuctionOut(
                auction_id=a.auction_id,
                item_id=a.item_id,
                auction_type=a.auction_type,
                current_price=a.current_price,
                status=a.status,
                time_remaining_seconds=time_rem,
            )
        )
    return out
