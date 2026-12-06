import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Link } from "react-router";

import { createSale, listBooks } from "../api/endpoints";
import type { Book, Sale } from "../api/types";
import { Empty, ErrorMessage, PageHeader, StockBadge } from "../components/ui";
import { formatMoney, toCents } from "../lib/format";
import { useDebouncedValue } from "../lib/useDebouncedValue";

interface CartLine {
  book: Book;
  quantity: number;
}

export function PosPage() {
  const queryClient = useQueryClient();
  const [search, setSearch] = useState("");
  const [cart, setCart] = useState<CartLine[]>([]);
  const [lastSale, setLastSale] = useState<Sale | null>(null);
  const query = useDebouncedValue(search.trim());

  const results = useQuery({
    queryKey: ["books", { q: query, pos: true }],
    queryFn: () => listBooks({ q: query, page_size: 8 }),
    placeholderData: keepPreviousData,
  });

  const checkout = useMutation({
    mutationFn: () =>
      createSale(cart.map((line) => ({ book_id: line.book.id, quantity: line.quantity }))),
    onSuccess: (sale) => {
      setLastSale(sale);
      setCart([]);
      queryClient.invalidateQueries({ queryKey: ["books"] });
      queryClient.invalidateQueries({ queryKey: ["book"] });
      queryClient.invalidateQueries({ queryKey: ["movements"] });
      queryClient.invalidateQueries({ queryKey: ["sales"] });
      queryClient.invalidateQueries({ queryKey: ["reports"] });
    },
  });

  function quantityInCart(bookId: number): number {
    return cart.find((line) => line.book.id === bookId)?.quantity ?? 0;
  }

  function addToCart(book: Book) {
    setLastSale(null);
    checkout.reset();
    setCart((current) => {
      const existing = current.find((line) => line.book.id === book.id);
      if (existing) {
        return current.map((line) =>
          line.book.id === book.id ? { ...line, quantity: line.quantity + 1 } : line,
        );
      }
      return [...current, { book, quantity: 1 }];
    });
  }

  function setQuantity(bookId: number, quantity: number) {
    setCart((current) =>
      current.map((line) => (line.book.id === bookId ? { ...line, quantity } : line)),
    );
  }

  function removeLine(bookId: number) {
    setCart((current) => current.filter((line) => line.book.id !== bookId));
  }

  const totalCents = cart.reduce((sum, line) => sum + toCents(line.book.price) * line.quantity, 0);

  return (
    <>
      <PageHeader title="Point of sale" />
      <div className="pos">
        <section className="card">
          <input
            type="search"
            placeholder="Scan ISBN or search by title / author"
            autoFocus
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            aria-label="Search books"
          />
          <ErrorMessage error={results.error} />
          {results.data?.items.length === 0 && <Empty>No books found.</Empty>}
          <ul className="pos-results">
            {results.data?.items.map((book) => {
              const remaining = book.stock_quantity - quantityInCart(book.id);
              return (
                <li key={book.id}>
                  <div>
                    <strong>{book.title}</strong>
                    <div className="muted small">
                      {book.authors.map((author) => author.name).join(", ")} &middot; {book.isbn}
                    </div>
                  </div>
                  <div className="pos-result-side">
                    <span>{formatMoney(book.price)}</span>
                    <StockBadge quantity={book.stock_quantity} />
                    <button
                      className="btn btn-primary"
                      disabled={remaining <= 0}
                      onClick={() => addToCart(book)}
                    >
                      Add
                    </button>
                  </div>
                </li>
              );
            })}
          </ul>
        </section>

        <section className="card cart">
          <h2>Cart</h2>
          {lastSale && (
            <p className="alert alert-success">
              Sale <Link to={`/sales/${lastSale.id}`}>#{lastSale.id}</Link> completed:{" "}
              {formatMoney(lastSale.total)}
            </p>
          )}
          <ErrorMessage error={checkout.error} />
          {cart.length === 0 ? (
            <Empty>Cart is empty.</Empty>
          ) : (
            <table>
              <thead>
                <tr>
                  <th>Book</th>
                  <th className="num">Qty</th>
                  <th className="num">Amount</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {cart.map((line) => (
                  <tr key={line.book.id}>
                    <td>
                      {line.book.title}
                      <div className="muted small">{formatMoney(line.book.price)} each</div>
                    </td>
                    <td className="num">
                      <input
                        className="qty"
                        type="number"
                        min={1}
                        max={line.book.stock_quantity}
                        value={line.quantity}
                        onChange={(e) =>
                          setQuantity(
                            line.book.id,
                            Math.min(
                              Math.max(1, Number(e.target.value) || 1),
                              line.book.stock_quantity,
                            ),
                          )
                        }
                        aria-label={`Quantity of ${line.book.title}`}
                      />
                    </td>
                    <td className="num">
                      {formatMoney(toCents(line.book.price) * line.quantity)}
                    </td>
                    <td>
                      <button className="btn btn-link" onClick={() => removeLine(line.book.id)}>
                        Remove
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
          <div className="cart-footer">
            <div className="cart-total">
              <span>Total</span>
              <strong>{formatMoney(totalCents)}</strong>
            </div>
            <button
              className="btn btn-primary btn-large"
              disabled={cart.length === 0 || checkout.isPending}
              onClick={() => checkout.mutate()}
            >
              {checkout.isPending ? "Processing..." : "Complete sale"}
            </button>
          </div>
        </section>
      </div>
    </>
  );
}
