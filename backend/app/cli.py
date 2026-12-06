"""Admin commands.

python -m app.cli create-admin --email admin@example.com --name "Admin"
python -m app.cli seed-demo
python -m app.cli rebuild-bestsellers
"""

import argparse
import getpass
import sys
from decimal import Decimal

from sqlalchemy import select

from app.cache import invalidate_catalog
from app.db import SessionLocal
from app.models import Author, Book, Category, MovementReason, StockMovement, User, UserRole
from app.redis_client import get_redis
from app.security import hash_password
from app.services.reports import rebuild_bestsellers

DEMO_BOOKS = [
    ("9780547928227", "The Hobbit", ["J.R.R. Tolkien"], "Fantasy", "39.90", 1937, 12),
    ("9780261103252", "The Lord of the Rings", ["J.R.R. Tolkien"], "Fantasy", "89.00", 1954, 4),
    ("9780451524935", "1984", ["George Orwell"], "Classics", "29.99", 1949, 20),
    ("9780452284234", "Animal Farm", ["George Orwell"], "Classics", "24.50", 1945, 2),
    ("9780132350884", "Clean Code", ["Robert C. Martin"], "Programming", "149.00", 2008, 6),
    (
        "9780201616224",
        "The Pragmatic Programmer",
        ["Andrew Hunt", "David Thomas"],
        "Programming",
        "159.00",
        1999,
        3,
    ),
    ("9780553293357", "Foundation", ["Isaac Asimov"], "Science Fiction", "34.90", 1951, 9),
    ("9780441172719", "Dune", ["Frank Herbert"], "Science Fiction", "49.90", 1965, 0),
]


def create_admin(email: str, name: str) -> None:
    if sys.stdin.isatty():
        password = getpass.getpass("Password (min. 8 characters): ")
    else:
        password = sys.stdin.readline().strip()
    if len(password) < 8:
        sys.exit("Password is too short.")
    with SessionLocal() as db:
        email = email.strip().lower()
        if db.scalar(select(User).where(User.email == email)):
            sys.exit(f"User {email} already exists.")
        db.add(
            User(
                email=email,
                full_name=name,
                password_hash=hash_password(password),
                role=UserRole.ADMIN,
            )
        )
        db.commit()
    print(f"Admin {email} created.")


def seed_demo() -> None:
    with SessionLocal() as db:
        if db.scalar(select(Book.id).limit(1)) is not None:
            sys.exit("Catalog is not empty, demo data not loaded.")
        admin = db.scalar(select(User).where(User.role == UserRole.ADMIN).order_by(User.id))
        if admin is None:
            sys.exit(
                "Create an admin first (create-admin), demo deliveries are recorded as theirs."
            )

        authors: dict[str, Author] = {}
        categories: dict[str, Category] = {}
        for isbn, title, author_names, category_name, price, year, stock in DEMO_BOOKS:
            for author_name in author_names:
                authors.setdefault(author_name, Author(name=author_name))
            category = categories.setdefault(category_name, Category(name=category_name))
            book = Book(
                isbn=isbn,
                title=title,
                authors=[authors[author_name] for author_name in author_names],
                category=category,
                price=Decimal(price),
                publication_year=year,
                stock_quantity=stock,
            )
            db.add(book)
            if stock:
                db.add(
                    StockMovement(
                        book=book,
                        change=stock,
                        reason=MovementReason.DELIVERY,
                        note="Initial stock (demo data)",
                        user=admin,
                    )
                )
        db.commit()
    invalidate_catalog(get_redis())
    print(f"Loaded {len(DEMO_BOOKS)} demo books.")


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    commands = parser.add_subparsers(dest="command", required=True)

    admin_parser = commands.add_parser("create-admin", help="create an administrator account")
    admin_parser.add_argument("--email", required=True)
    admin_parser.add_argument("--name", default="Administrator")

    commands.add_parser("seed-demo", help="load sample books into an empty catalog")
    commands.add_parser("rebuild-bestsellers", help="recompute the Redis bestseller ranking")

    args = parser.parse_args()
    if args.command == "create-admin":
        create_admin(args.email, args.name)
    elif args.command == "seed-demo":
        seed_demo()
    elif args.command == "rebuild-bestsellers":
        with SessionLocal() as db:
            totals = rebuild_bestsellers(db, get_redis())
        print(f"Ranking rebuilt for {len(totals)} books.")


if __name__ == "__main__":
    main()
