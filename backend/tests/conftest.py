import os

os.environ.setdefault("BCRYPT_ROUNDS", "4")

from collections.abc import Callable, Iterator
from decimal import Decimal

import fakeredis
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base, get_db
from app.main import create_app
from app.models import Author, Book, Category, User, UserRole
from app.redis_client import get_redis
from app.security import hash_password

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL", "sqlite://")

PASSWORD = "correct-horse-battery"

Headers = dict[str, str]


@pytest.fixture
def engine() -> Iterator[Engine]:
    if TEST_DATABASE_URL.startswith("sqlite"):
        engine = create_engine(
            TEST_DATABASE_URL, connect_args={"check_same_thread": False}, poolclass=StaticPool
        )
    else:
        engine = create_engine(TEST_DATABASE_URL)
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


@pytest.fixture
def db(session_factory: sessionmaker[Session]) -> Iterator[Session]:
    with session_factory() as session:
        yield session


@pytest.fixture
def redis() -> fakeredis.FakeRedis:
    return fakeredis.FakeRedis(decode_responses=True)


@pytest.fixture
def client(
    session_factory: sessionmaker[Session], redis: fakeredis.FakeRedis
) -> Iterator[TestClient]:
    app = create_app()

    def override_get_db() -> Iterator[Session]:
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_redis] = lambda: redis
    with TestClient(app) as test_client:
        yield test_client


def login(client: TestClient, email: str, password: str = PASSWORD) -> Headers:
    response = client.post("/api/auth/login", data={"username": email, "password": password})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def make_user(db: Session) -> Callable[..., User]:
    def _make(email: str, role: UserRole = UserRole.SELLER, is_active: bool = True) -> User:
        user = User(
            email=email,
            full_name=email.split("@")[0].title(),
            password_hash=hash_password(PASSWORD),
            role=role,
            is_active=is_active,
        )
        db.add(user)
        db.commit()
        return user

    return _make


@pytest.fixture
def admin_headers(client: TestClient, make_user) -> Headers:
    make_user("admin@example.com", role=UserRole.ADMIN)
    return login(client, "admin@example.com")


@pytest.fixture
def seller_headers(client: TestClient, make_user) -> Headers:
    make_user("seller@example.com")
    return login(client, "seller@example.com")


@pytest.fixture
def make_book(db: Session) -> Callable[..., Book]:
    counter = iter(range(1, 1000))

    def _make(
        title: str = "Some Book",
        price: str = "10.00",
        stock: int = 10,
        author: str = "Jane Writer",
        category: str | None = None,
        is_active: bool = True,
    ) -> Book:
        prefix = f"978{next(counter):09d}"
        check = (
            10 - sum(int(d) * (1 if i % 2 == 0 else 3) for i, d in enumerate(prefix)) % 10
        ) % 10
        book = Book(
            isbn=f"{prefix}{check}",
            title=title,
            price=Decimal(price),
            stock_quantity=stock,
            authors=[Author(name=author)],
            category=Category(name=category) if category else None,
            is_active=is_active,
        )
        db.add(book)
        db.commit()
        return book

    return _make
