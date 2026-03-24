from datetime import datetime
from typing import List, Optional

from app import db
from app.models.purchase_history import PurchaseHistory
from app.services.order_service import ORDER_STATUSES


DEFAULT_HISTORY_STATUS = ORDER_STATUSES[0]


def list_history_for_user(user_id: int) -> List[PurchaseHistory]:
    entries = (
        PurchaseHistory.query.filter_by(user_id=user_id)
        .order_by(PurchaseHistory.purchased_at.desc(), PurchaseHistory.id.desc())
        .all()
    )

    for entry in entries:
        entry.status = getattr(entry.order, "status", None) or entry.status or DEFAULT_HISTORY_STATUS

    return entries


def create_entry(
    *,
    user_id: int,
    product_name: str,
    quantity: int,
    unit_price: float,
    total_price: float,
    order_id: Optional[int] = None,
    status: str = DEFAULT_HISTORY_STATUS,
    purchased_at: Optional[datetime] = None,
    commit: bool = True,
) -> PurchaseHistory:
    entry = PurchaseHistory(
        user_id=user_id,
        order_id=order_id,
        product_name=product_name,
        quantity=quantity,
        unit_price=unit_price,
        total_price=total_price,
        status=status,
        purchased_at=purchased_at or datetime.utcnow(),
    )
    db.session.add(entry)
    if commit:
        db.session.commit()
    return entry
