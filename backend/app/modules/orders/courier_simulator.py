from datetime import date, datetime, time, timedelta, timezone
from typing import List, Tuple
from pydantic import BaseModel

from app.modules.orders.enums import OrderCarrier, OrderStatus


class CourierEvent(BaseModel):
    timestamp: datetime
    location: str
    status: str
    description: str


_CARRIER_HUBS = {
    OrderCarrier.FEDEX: (
        "Memphis, TN (FedEx SuperHub)",
        "Newark, NJ (FedEx Regional Sort)",
        "Local FedEx Delivery Facility",
    ),
    OrderCarrier.UPS: (
        "Louisville, KY (UPS Worldport)",
        "Chicago, IL (UPS Hodgkins Hub)",
        "Local UPS Customer Center",
    ),
    OrderCarrier.DHL: (
        "Cincinnati, OH (DHL Americas Hub)",
        "JFK Gateway, NY (DHL Express)",
        "Local DHL Service Point",
    ),
}

_STATUS_PROGRESSION: dict[OrderStatus, OrderStatus] = {
    OrderStatus.PROCESSING: OrderStatus.SHIPPED,
    OrderStatus.SHIPPED: OrderStatus.IN_TRANSIT,
    OrderStatus.IN_TRANSIT: OrderStatus.DELIVERED,
}


def get_next_order_status(current: OrderStatus) -> OrderStatus:
    """Return the next simulated carrier scan status for an order."""
    if current not in _STATUS_PROGRESSION:
        raise ValueError(
            f"Order with status '{current.value}' cannot advance to a next carrier scan."
        )
    return _STATUS_PROGRESSION[current]


def simulate_courier_tracking(
    carrier: OrderCarrier,
    tracking_number: str,
    status: OrderStatus,
    created_at: datetime,
    estimated_delivery: date,
) -> Tuple[str, List[CourierEvent]]:
    """Generate deterministic simulated carrier scan checkpoints up to the order's status."""
    hub_origin, hub_transit, hub_local = _CARRIER_HUBS.get(
        carrier,
        ("Origin Fulfillment Center", "Regional Transit Hub", "Local Delivery Facility"),
    )
    base_ts = created_at if created_at.tzinfo else created_at.replace(tzinfo=timezone.utc)
    delivery_ts = datetime.combine(estimated_delivery, time(hour=14, minute=30, tzinfo=timezone.utc))

    events: List[CourierEvent] = [
        CourierEvent(
            timestamp=base_ts,
            location="Merchant Warehouse",
            status=OrderStatus.PROCESSING.value,
            description=f"Shipping label created for {tracking_number} ({carrier.value}).",
        )
    ]

    if status in (OrderStatus.SHIPPED, OrderStatus.IN_TRANSIT, OrderStatus.DELIVERED):
        events.append(
            CourierEvent(
                timestamp=base_ts + timedelta(hours=6),
                location=hub_origin,
                status=OrderStatus.SHIPPED.value,
                description=f"Package picked up by {carrier.value} and departed origin facility.",
            )
        )

    if status in (OrderStatus.IN_TRANSIT, OrderStatus.DELIVERED):
        events.append(
            CourierEvent(
                timestamp=base_ts + timedelta(days=1, hours=4),
                location=hub_transit,
                status=OrderStatus.IN_TRANSIT.value,
                description="Arrived at regional sort facility and in transit to destination.",
            )
        )

    if status == OrderStatus.DELIVERED:
        delivered_at = min(delivery_ts, datetime.now(timezone.utc))
        if delivered_at <= events[-1].timestamp:
            delivered_at = events[-1].timestamp + timedelta(hours=8)
        events.append(
            CourierEvent(
                timestamp=delivered_at,
                location=hub_local,
                status=OrderStatus.DELIVERED.value,
                description="Delivered to customer address — left at front door.",
            )
        )

    if status == OrderStatus.REFUNDED:
        events.append(
            CourierEvent(
                timestamp=base_ts + timedelta(hours=12),
                location="Merchant Returns Center",
                status=OrderStatus.REFUNDED.value,
                description="Shipment cancelled / order refunded.",
            )
        )

    current_location = events[-1].location
    return current_location, list(reversed(events))
