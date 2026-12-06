from fastapi.testclient import TestClient


def _move(client: TestClient, headers, book_id: int, reason: str, change: int):
    return client.post(
        f"/api/books/{book_id}/stock-movements",
        json={"reason": reason, "change": change, "note": "test"},
        headers=headers,
    )


def test_delivery_increases_stock_and_is_logged(client: TestClient, admin_headers, make_book):
    book = make_book(stock=2)

    response = _move(client, admin_headers, book.id, "delivery", 5)

    assert response.status_code == 201
    assert response.json()["user"]["full_name"] == "Admin"
    assert client.get(f"/api/books/{book.id}", headers=admin_headers).json()["stock_quantity"] == 7
    history = client.get(f"/api/books/{book.id}/stock-movements", headers=admin_headers).json()
    assert [(m["reason"], m["change"]) for m in history] == [("delivery", 5)]


def test_adjustment_can_decrease_but_not_below_zero(client: TestClient, admin_headers, make_book):
    book = make_book(stock=3)

    assert _move(client, admin_headers, book.id, "adjustment", -2).status_code == 201
    response = _move(client, admin_headers, book.id, "adjustment", -2)

    assert response.status_code == 422
    assert client.get(f"/api/books/{book.id}", headers=admin_headers).json()["stock_quantity"] == 1


def test_invalid_movements_are_rejected(client: TestClient, admin_headers, make_book):
    book = make_book()

    assert _move(client, admin_headers, book.id, "delivery", -1).status_code == 422
    assert _move(client, admin_headers, book.id, "adjustment", 0).status_code == 422
    assert _move(client, admin_headers, book.id, "sale", -1).status_code == 422
    assert _move(client, admin_headers, 999, "delivery", 1).status_code == 404


def test_seller_cannot_change_stock(client: TestClient, seller_headers, make_book):
    book = make_book()

    assert _move(client, seller_headers, book.id, "delivery", 1).status_code == 403
