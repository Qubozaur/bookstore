from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient

from app.services.reports import BESTSELLERS_KEY


def _sell(client: TestClient, headers, *items: tuple[int, int]):
    return client.post(
        "/api/sales",
        json={"items": [{"book_id": book_id, "quantity": qty} for book_id, qty in items]},
        headers=headers,
    )


def _stock(client: TestClient, headers, book_id: int) -> int:
    return client.get(f"/api/books/{book_id}", headers=headers).json()["stock_quantity"]


def test_sale_decreases_stock_and_uses_database_prices(
    client: TestClient, seller_headers, make_book
):
    dune = make_book(title="Dune", price="49.90", stock=5)
    hobbit = make_book(title="Hobbit", price="10.05", stock=5)

    response = _sell(client, seller_headers, (dune.id, 2), (hobbit.id, 1))

    assert response.status_code == 201
    sale = response.json()
    assert sale["total"] == "109.85"
    assert sale["seller"]["full_name"] == "Seller"
    assert {item["book"]["title"]: item["unit_price"] for item in sale["items"]} == {
        "Dune": "49.90",
        "Hobbit": "10.05",
    }
    assert _stock(client, seller_headers, dune.id) == 3
    assert _stock(client, seller_headers, hobbit.id) == 4


def test_duplicate_lines_are_merged(client: TestClient, seller_headers, make_book):
    book = make_book(stock=5)

    sale = _sell(client, seller_headers, (book.id, 1), (book.id, 2)).json()

    assert [(item["book"]["id"], item["quantity"]) for item in sale["items"]] == [(book.id, 3)]
    assert _stock(client, seller_headers, book.id) == 2


def test_insufficient_stock_rolls_back_whole_sale(client: TestClient, seller_headers, make_book):
    plenty = make_book(title="Plenty", stock=10)
    scarce = make_book(title="Scarce", stock=1)

    response = _sell(client, seller_headers, (plenty.id, 3), (scarce.id, 2))

    assert response.status_code == 409
    assert "Scarce" in response.json()["detail"]
    assert _stock(client, seller_headers, plenty.id) == 10
    assert _stock(client, seller_headers, scarce.id) == 1
    assert client.get("/api/sales", headers=seller_headers).json()["total"] == 0


def test_inactive_or_unknown_book_cannot_be_sold(client: TestClient, seller_headers, make_book):
    retired = make_book(is_active=False)

    assert _sell(client, seller_headers, (retired.id, 1)).status_code == 404
    assert _sell(client, seller_headers, (999, 1)).status_code == 404


def test_sale_validation(client: TestClient, seller_headers, make_book):
    book = make_book()

    assert client.post("/api/sales", json={"items": []}, headers=seller_headers).status_code == 422
    assert _sell(client, seller_headers, (book.id, 0)).status_code == 422


def test_sale_writes_stock_movements(client: TestClient, admin_headers, make_book):
    book = make_book(stock=5)

    sale = _sell(client, admin_headers, (book.id, 2)).json()

    history = client.get(f"/api/books/{book.id}/stock-movements", headers=admin_headers).json()
    assert [(m["reason"], m["change"], m["sale_id"]) for m in history] == [("sale", -2, sale["id"])]


def test_list_and_get_sales(client: TestClient, seller_headers, make_book):
    book = make_book(stock=10)
    first = _sell(client, seller_headers, (book.id, 1)).json()
    second = _sell(client, seller_headers, (book.id, 2)).json()

    page = client.get("/api/sales", headers=seller_headers).json()
    today = datetime.now(UTC).date()
    tomorrow = (today + timedelta(days=1)).isoformat()
    future = client.get("/api/sales", params={"date_from": tomorrow}, headers=seller_headers)

    assert [sale["id"] for sale in page["items"]] == [second["id"], first["id"]]
    assert future.json()["total"] == 0
    assert client.get(f"/api/sales/{first['id']}", headers=seller_headers).json() == first
    assert client.get("/api/sales/999", headers=seller_headers).status_code == 404


def test_sale_updates_cached_stock(client: TestClient, seller_headers, make_book):
    book = make_book(stock=5)
    assert _stock(client, seller_headers, book.id) == 5

    _sell(client, seller_headers, (book.id, 1))

    assert _stock(client, seller_headers, book.id) == 4


def test_bestsellers_ranking(client: TestClient, seller_headers, make_book, redis):
    dune = make_book(title="Dune", stock=20)
    hobbit = make_book(title="Hobbit", stock=20)
    _sell(client, seller_headers, (dune.id, 1), (hobbit.id, 3))

    first = client.get("/api/reports/bestsellers", headers=seller_headers).json()
    _sell(client, seller_headers, (dune.id, 5))
    second = client.get("/api/reports/bestsellers", headers=seller_headers).json()

    assert [(b["book"]["title"], b["quantity_sold"]) for b in first] == [("Hobbit", 3), ("Dune", 1)]
    assert [(b["book"]["title"], b["quantity_sold"]) for b in second] == [
        ("Dune", 6),
        ("Hobbit", 3),
    ]

    redis.delete(BESTSELLERS_KEY)
    rebuilt = client.get("/api/reports/bestsellers", headers=seller_headers).json()
    assert rebuilt == second


def test_bestsellers_without_redis(client: TestClient, seller_headers, make_book, redis):
    book = make_book(stock=5)
    _sell(client, seller_headers, (book.id, 2))
    redis.connected = False

    response = client.get("/api/reports/bestsellers", headers=seller_headers)

    assert response.status_code == 200
    assert response.json()[0]["quantity_sold"] == 2
