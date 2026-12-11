from app.conftest import make_auth_headers
from app.modules.auth.enums import UserRole


async def test_customer_lists_only_own_orders(client):
    headers = make_auth_headers("usr_alice", "alice@techcorp.io", UserRole.CUSTOMER)
    res = await client.get("/api/orders", headers=headers)
    assert res.status_code == 200
    order_numbers = {o["order_number"] for o in res.json()}
    assert order_numbers == {"ORD-1042", "ORD-2089"}


async def test_customer_cannot_view_another_customers_order(client):
    headers = make_auth_headers("usr_alice", "alice@techcorp.io", UserRole.CUSTOMER)
    res = await client.get("/api/orders/ORD-5000", headers=headers)
    assert res.status_code == 403


async def test_verified_active_customer_can_track_order(client):
    headers = make_auth_headers("usr_alice", "alice@techcorp.io", UserRole.CUSTOMER)
    res = await client.get("/api/orders/ORD-1042/tracking", headers=headers)
    assert res.status_code == 200
    body = res.json()
    assert body["tracking_number"] == "FX-8931201948US"
    assert body["current_location"]
    assert len(body["events"]) >= 1


async def test_manager_can_update_and_advance_order_status(client, monkeypatch):
    from app.modules.orders import service as orders_service_module

    captured = []
    monkeypatch.setattr(
        orders_service_module.send_email,
        "delay",
        lambda recipients, subject, body: captured.append({"recipients": recipients, "subject": subject}),
    )

    manager_headers = make_auth_headers("usr_carol", "carol.lead@techcorp.io", UserRole.MANAGER)
    customer_headers = make_auth_headers("usr_alice", "alice@techcorp.io", UserRole.CUSTOMER)

    # Customer cannot update order status
    forbidden = await client.patch(
        "/api/orders/ORD-2089/status",
        json={"status": "SHIPPED"},
        headers=customer_headers,
    )
    assert forbidden.status_code == 403

    # Manager sets ORD-2089 to PROCESSING, then advances via Next Scan (PROCESSING -> SHIPPED)
    res_set = await client.patch(
        "/api/orders/ORD-2089/status",
        json={"status": "PROCESSING"},
        headers=manager_headers,
    )
    assert res_set.status_code == 200
    assert res_set.json()["status"] == "PROCESSING"

    res = await client.post("/api/orders/ORD-2089/advance", headers=manager_headers)
    assert res.status_code == 200
    assert res.json()["status"] == "SHIPPED"
    assert any("ORD-2089" in mail["subject"] for mail in captured)

    # Restore ORD-2089 to DELIVERED
    res2 = await client.patch(
        "/api/orders/ORD-2089/status",
        json={"status": "DELIVERED"},
        headers=manager_headers,
    )
    assert res2.status_code == 200
    assert res2.json()["status"] == "DELIVERED"

    # Advancing a DELIVERED order returns 400
    res_done = await client.post("/api/orders/ORD-2089/advance", headers=manager_headers)
    assert res_done.status_code == 400
