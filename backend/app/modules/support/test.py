import uuid
from sqlalchemy import event
from app.conftest import make_auth_headers, sent_emails
from app.modules.auth.enums import UserRole
from app.modules.support.models import SupportTicket


@event.listens_for(SupportTicket, "before_insert")
def _sqlite_ticket_number_fallback(mapper, connection, target):
    if connection.dialect.name == "sqlite" and not target.ticket_number:
        target.ticket_number = f"TK-{uuid.uuid4().hex[:6]}"


async def test_customer_ticket_lifecycle_and_manager_resolution(client):
    customer_headers = make_auth_headers("usr_alice", "alice@techcorp.io", UserRole.CUSTOMER)
    manager_headers = make_auth_headers("usr_carol", "carol.lead@techcorp.io", UserRole.MANAGER)

    # Manager cannot create a support ticket for themselves
    mgr_create = await client.post(
        "/api/support/tickets",
        json={
            "subject": "Admin self ticket",
            "description": "Managers should not create self tickets",
            "category": "GENERAL_SUPPORT",
            "urgency": "LOW",
        },
        headers=manager_headers,
    )
    assert mgr_create.status_code == 403

    # Customer creates a ticket -> email sent
    sent_emails.clear()
    create_res = await client.post(
        "/api/support/tickets",
        json={
            "subject": "Keyboard keycap missing",
            "description": "My mechanical keyboard arrived missing the Escape keycap.",
            "category": "HARDWARE",
            "urgency": "MEDIUM",
        },
        headers=customer_headers,
    )
    assert create_res.status_code == 200
    ticket = create_res.json()
    assert ticket["status"] == "OPEN"
    assert len(sent_emails) == 1
    assert ticket["ticket_number"] in sent_emails[0][1]

    # Customer cannot list all tickets or update ticket status
    assert (await client.get("/api/support/tickets/all", headers=customer_headers)).status_code == 403
    assert (
        await client.patch(
            f"/api/support/tickets/{ticket['id']}/status",
            json={"status": "RESOLVED"},
            headers=customer_headers,
        )
    ).status_code == 403

    # Manager lists all tickets and resolves it -> email sent
    all_res = await client.get("/api/support/tickets/all", headers=manager_headers)
    assert all_res.status_code == 200
    assert any(t["id"] == ticket["id"] for t in all_res.json())

    sent_emails.clear()
    resolve_res = await client.patch(
        f"/api/support/tickets/{ticket['id']}/status",
        json={"status": "RESOLVED"},
        headers=manager_headers,
    )
    assert resolve_res.status_code == 200
    assert resolve_res.json()["status"] == "RESOLVED"
    assert len(sent_emails) == 1
    assert "RESOLVED" in sent_emails[0][1]
