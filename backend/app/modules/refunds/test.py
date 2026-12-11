from app.conftest import make_auth_headers, sent_emails
from app.modules.auth.enums import UserRole


async def test_customer_refund_exceeding_limit_waits_for_manager_and_can_be_approved(client):
    customer_headers = make_auth_headers("usr_alice", "alice@techcorp.io", UserRole.CUSTOMER)
    manager_headers = make_auth_headers("usr_carol", "carol.lead@techcorp.io", UserRole.MANAGER)

    # Customer cannot view pending refunds list
    forbidden = await client.get("/api/refunds/pending", headers=customer_headers)
    assert forbidden.status_code == 403

    # ORD-2089 is $349 (> $100 auto-approve limit) -> PENDING_APPROVAL
    res = await client.post(
        "/api/refunds",
        json={"order_id": "ORD-2089", "reason": "Monitor arrived with dead pixels"},
        headers=customer_headers,
    )
    assert res.status_code == 200
    body = res.json()
    assert body["refund_status"] == "PENDING_APPROVAL"
    refund_id = body["refund_id"]

    # Manager sees it in pending list
    pending_res = await client.get("/api/refunds/pending", headers=manager_headers)
    assert pending_res.status_code == 200
    assert any(r["id"] == refund_id for r in pending_res.json())

    # Customer cannot approve their own refund
    cust_approve = await client.post(f"/api/refunds/{refund_id}/approve", headers=customer_headers)
    assert cust_approve.status_code == 403

    # Manager approves -> PROCESSED + email sent
    sent_emails.clear()
    mgr_approve = await client.post(f"/api/refunds/{refund_id}/approve", headers=manager_headers)
    assert mgr_approve.status_code == 200
    assert mgr_approve.json()["refund_status"] == "PROCESSED"
    assert len(sent_emails) == 1
    assert "ORD-2089" in sent_emails[0][1]
