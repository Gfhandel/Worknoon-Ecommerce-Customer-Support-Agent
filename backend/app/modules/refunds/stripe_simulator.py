import math
import time
import uuid
from enum import Enum
from pydantic import BaseModel


class StripeRefundStatus(str, Enum):
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class StripeRefundResponse(BaseModel):
    id: str
    object: str = "refund"
    amount_cents: int
    currency: str
    charge: str
    status: StripeRefundStatus
    reason: str
    created: int


def simulate_stripe_refund(
    order_id: str,
    amount: float,
    currency: str,
    reason: str,
) -> StripeRefundResponse:
    """Simulate a Stripe Refund API call for an e-commerce order."""
    if isinstance(amount, bool) or not isinstance(amount, (int, float)) or not math.isfinite(amount) or amount <= 0:
        raise ValueError(f"Invalid refund amount for Stripe: {amount!r}. Must be a finite positive number.")

    amount_cents = round(float(amount) * 100)
    if amount_cents <= 0:
        raise ValueError("Refund amount in cents must be greater than zero.")

    return StripeRefundResponse(
        id=f"re_{uuid.uuid4().hex[:24]}",
        amount_cents=amount_cents,
        currency=currency.lower(),
        charge=f"ch_{order_id.lower().replace('-', '_')}",
        status=StripeRefundStatus.SUCCEEDED,
        reason=reason,
        created=int(time.time()),
    )
