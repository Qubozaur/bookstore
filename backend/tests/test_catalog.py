from fastapi.testclient import TestClient

from app.schemas import normalize_isbn


def _create_author(client: TestClient, headers, name: str) -> int:
    response = client.post("/api/authors", json={"name": name}, headers=headers)
    assert response.status_code == 201
    return response.json()["id"]


def _create_category(client: TestClient, headers, name: str) -> int:
    response = client.post("/api/categories", json={"name": name}, headers=headers)
    assert response.status_code == 201
    return response.json()["id"]


def test_isbn_normalization():
    assert normalize_isbn("978-0-547-92822-7") == "9780547928227"
    assert normalize_isbn("0-306-40615-2") == "0306406152"
    assert normalize_isbn("080442957x") == "080442957X"


def test_create_book_full_flow(client: TestClient, admin_headers):
    author_id = _create_author(client, admin_headers, "Frank Herbert")
    category_id = _create_category(client, admin_headers, "Science Fiction")

    response = client.post(
        "/api/books",
        json={
            "isbn": "978-0-441-17271-9",
            "title": "  Dune ",
            "price": "49.90",
            "publication_year": 1965,
            "category_id": category_id,
            "author_ids": [author_id],
        },
        headers=admin_headers,
    )

    assert response.status_code == 201
    book = response.json()
    assert book["isbn"] == "9780441172719"
    assert book["title"] == "Dune"
    assert book["price"] == "49.90"
    assert book["stock_quantity"] == 0
    assert book["category"]["name"] == "Science Fiction"
    assert [a["name"] for a in book["authors"]] == ["Frank Herbert"]


def test_invalid_isbn_and_negative_price_are_rejected(client: TestClient, admin_headers):
    response = client.post(
        "/api/books",
        json={"isbn": "9780441172710", "title": "X", "price": "-1"},
        headers=admin_headers,
    )

    assert response.status_code == 422
    fields = {error["loc"][-1] for error in response.json()["detail"]}
    assert fields == {"isbn", "price"}


def test_duplicate_isbn_conflicts(client: TestClient, admin_headers, make_book):
    book = make_book()

    response = client.post(
        "/api/books", json={"isbn": book.isbn, "title": "Copy", "price": "1"}, headers=admin_headers
    )

    assert response.status_code == 409


def test_unknown_author_is_rejected(client: TestClient, admin_headers):
    response = client.post(
        "/api/books",
        json={"isbn": "9780441172719", "title": "Dune", "price": "1", "author_ids": [999]},
        headers=admin_headers,
    )

    assert response.status_code == 404


def test_seller_cannot_modify_catalog(client: TestClient, seller_headers, make_book):
    book = make_book()

    assert (
        client.post("/api/authors", json={"name": "X"}, headers=seller_headers).status_code == 403
    )
    response = client.patch(f"/api/books/{book.id}", json={"price": "1"}, headers=seller_headers)
    assert response.status_code == 403


def test_search_by_title_author_and_isbn(client: TestClient, seller_headers, make_book):
    dune = make_book(title="Dune", author="Frank Herbert")
    make_book(title="Foundation", author="Isaac Asimov")

    def titles(query: str) -> list[str]:
        response = client.get("/api/books", params={"q": query}, headers=seller_headers)
        return [book["title"] for book in response.json()["items"]]

    assert titles("dun") == ["Dune"]
    assert titles("asimov") == ["Foundation"]
    assert titles(dune.isbn[-6:]) == ["Dune"]
    assert titles("100%") == []


def test_pagination_and_sorting(client: TestClient, seller_headers, make_book):
    for title, price in [("A", "30"), ("B", "10"), ("C", "20")]:
        make_book(title=title, price=price)

    response = client.get(
        "/api/books", params={"sort": "-price", "page": 1, "page_size": 2}, headers=seller_headers
    )

    page = response.json()
    assert page["total"] == 3
    assert [book["title"] for book in page["items"]] == ["A", "C"]


def test_update_clears_category_with_explicit_null(client: TestClient, admin_headers, make_book):
    book = make_book(category="Fantasy")

    response = client.patch(
        f"/api/books/{book.id}", json={"category_id": None}, headers=admin_headers
    )

    assert response.status_code == 200
    assert response.json()["category"] is None


def test_update_rejects_null_title(client: TestClient, admin_headers, make_book):
    book = make_book()

    response = client.patch(f"/api/books/{book.id}", json={"title": None}, headers=admin_headers)

    assert response.status_code == 422


def test_soft_delete_hides_book_from_catalog(client: TestClient, admin_headers, make_book):
    book = make_book(title="Old")

    assert client.delete(f"/api/books/{book.id}", headers=admin_headers).status_code == 204

    active = client.get("/api/books", headers=admin_headers).json()
    everything = client.get(
        "/api/books", params={"include_inactive": True}, headers=admin_headers
    ).json()
    assert active["total"] == 0
    assert everything["items"][0]["is_active"] is False


def test_cached_list_is_invalidated_after_update(
    client: TestClient, admin_headers, make_book, redis
):
    book = make_book(title="Before")
    client.get("/api/books", headers=admin_headers)
    assert any(key.startswith("catalog:v0:books") for key in redis.keys("catalog:*"))

    client.patch(f"/api/books/{book.id}", json={"title": "After"}, headers=admin_headers)

    titles = [b["title"] for b in client.get("/api/books", headers=admin_headers).json()["items"]]
    assert titles == ["After"]


def test_catalog_works_when_redis_is_down(client: TestClient, seller_headers, make_book, redis):
    make_book(title="Dune")
    redis.connected = False

    response = client.get("/api/books", headers=seller_headers)

    assert response.status_code == 200
    assert response.json()["total"] == 1


def test_author_in_use_cannot_be_deleted(client: TestClient, admin_headers, make_book):
    book = make_book()
    author_id = book.authors[0].id

    assert client.delete(f"/api/authors/{author_id}", headers=admin_headers).status_code == 409


def test_unused_category_can_be_deleted(client: TestClient, admin_headers):
    category_id = _create_category(client, admin_headers, "Poetry")

    assert client.delete(f"/api/categories/{category_id}", headers=admin_headers).status_code == 204
    assert client.get("/api/categories", headers=admin_headers).json() == []


def test_duplicate_category_conflicts(client: TestClient, admin_headers):
    _create_category(client, admin_headers, "Poetry")

    response = client.post("/api/categories", json={"name": "Poetry"}, headers=admin_headers)

    assert response.status_code == 409
