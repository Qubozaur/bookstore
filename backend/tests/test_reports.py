from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient


def test_summary_counts_sales_in_range(client: TestClient, seller_headers, make_book):
    book = make_book(price="12.50", stock=10)
    for quantity in (1, 3):
        client.post(
            "/api/sales",
            json={"items": [{"book_id": book.id, "quantity": quantity}]},
            headers=seller_headers,
        )
    today = datetime.now(UTC).date()

    summary = client.get("/api/reports/summary", headers=seller_headers).json()
    empty = client.get(
        "/api/reports/summary",
        params={
            "date_from": (today - timedelta(days=10)).isoformat(),
            "date_to": (today - timedelta(days=1)).isoformat(),
        },
        headers=seller_headers,
    ).json()

    assert summary["sales_count"] == 2
    assert summary["items_sold"] == 4
    assert summary["revenue"] == "50.00"
    assert summary["date_to"] == today.isoformat()
    assert (empty["sales_count"], empty["items_sold"], empty["revenue"]) == (0, 0, "0.00")


def test_summary_rejects_reversed_range(client: TestClient, seller_headers):
    response = client.get(
        "/api/reports/summary",
        params={"date_from": "2026-02-01", "date_to": "2026-01-01"},
        headers=seller_headers,
    )

    assert response.status_code == 422


def test_low_stock(client: TestClient, seller_headers, make_book):
    make_book(title="Empty", stock=0)
    make_book(title="Few", stock=2)
    make_book(title="Plenty", stock=50)
    make_book(title="Retired", stock=0, is_active=False)

    response = client.get("/api/reports/low-stock", params={"threshold": 3}, headers=seller_headers)

    assert [(b["title"], b["stock_quantity"]) for b in response.json()] == [
        ("Empty", 0),
        ("Few", 2),
    ]


def test_health(client: TestClient):
    assert client.get("/api/health").json() == {"status": "ok", "database": "ok", "redis": "ok"}
