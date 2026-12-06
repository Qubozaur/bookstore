import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { Link, useParams } from "react-router";

import { getBook, listStockMovements, recordStockMovement, updateBook } from "../api/endpoints";
import { useAuth } from "../auth/useAuth";
import { Empty, ErrorMessage, Loading, PageHeader, StockBadge } from "../components/ui";
import { formatDateTime, formatMoney } from "../lib/format";

const REASON_LABELS = { delivery: "Delivery", adjustment: "Adjustment", sale: "Sale" };

export function BookDetailPage() {
  const bookId = Number(useParams().id);
  const { user } = useAuth();
  const isAdmin = user?.role === "admin";
  const queryClient = useQueryClient();

  const book = useQuery({ queryKey: ["book", bookId], queryFn: () => getBook(bookId) });
  const movements = useQuery({
    queryKey: ["movements", bookId],
    queryFn: () => listStockMovements(bookId),
  });

  const setActive = useMutation({
    mutationFn: (isActive: boolean) => updateBook(bookId, { is_active: isActive }),
    onSuccess: (saved) => {
      queryClient.setQueryData(["book", bookId], saved);
      queryClient.invalidateQueries({ queryKey: ["books"] });
    },
  });

  if (book.error) return <ErrorMessage error={book.error} />;
  if (!book.data) return <Loading />;
  const data = book.data;

  return (
    <>
      <PageHeader
        title={data.title}
        actions={
          isAdmin && (
            <>
              <Link className="btn" to={`/books/${data.id}/edit`}>
                Edit
              </Link>
              <button
                className={data.is_active ? "btn btn-danger" : "btn"}
                disabled={setActive.isPending}
                onClick={() => {
                  const message = data.is_active
                    ? "Withdraw this book from the catalog? Sales history is kept."
                    : "Return this book to the catalog?";
                  if (window.confirm(message)) setActive.mutate(!data.is_active);
                }}
              >
                {data.is_active ? "Withdraw" : "Restore"}
              </button>
            </>
          )
        }
      />
      <ErrorMessage error={setActive.error} />

      <section className="card details">
        <dl>
          <dt>Authors</dt>
          <dd>{data.authors.map((author) => author.name).join(", ") || "-"}</dd>
          <dt>ISBN</dt>
          <dd className="mono">{data.isbn}</dd>
          <dt>Category</dt>
          <dd>{data.category?.name ?? "-"}</dd>
          <dt>Published</dt>
          <dd>{data.publication_year ?? "-"}</dd>
          <dt>Price</dt>
          <dd>{formatMoney(data.price)}</dd>
          <dt>Stock</dt>
          <dd>
            <StockBadge quantity={data.stock_quantity} />
          </dd>
          <dt>Status</dt>
          <dd>{data.is_active ? "In catalog" : "Withdrawn"}</dd>
        </dl>
        {data.description && <p className="description">{data.description}</p>}
      </section>

      {isAdmin && <StockMovementForm bookId={bookId} />}

      <h2>Stock history</h2>
      <ErrorMessage error={movements.error} />
      {movements.isPending && <Loading />}
      {movements.data?.length === 0 && <Empty>No stock changes recorded yet.</Empty>}
      {movements.data && movements.data.length > 0 && (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Date</th>
                <th>Reason</th>
                <th className="num">Change</th>
                <th>Note</th>
                <th>By</th>
              </tr>
            </thead>
            <tbody>
              {movements.data.map((movement) => (
                <tr key={movement.id}>
                  <td>{formatDateTime(movement.created_at)}</td>
                  <td>
                    {movement.sale_id ? (
                      <Link to={`/sales/${movement.sale_id}`}>Sale #{movement.sale_id}</Link>
                    ) : (
                      REASON_LABELS[movement.reason]
                    )}
                  </td>
                  <td className={`num ${movement.change > 0 ? "positive" : "negative"}`}>
                    {movement.change > 0 ? `+${movement.change}` : movement.change}
                  </td>
                  <td>{movement.note}</td>
                  <td>{movement.user.full_name}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}

function StockMovementForm({ bookId }: { bookId: number }) {
  const queryClient = useQueryClient();
  const [reason, setReason] = useState<"delivery" | "adjustment">("delivery");
  const [change, setChange] = useState("");
  const [note, setNote] = useState("");

  const record = useMutation({
    mutationFn: () => recordStockMovement(bookId, { reason, change: Number(change), note }),
    onSuccess: () => {
      setChange("");
      setNote("");
      queryClient.invalidateQueries({ queryKey: ["book", bookId] });
      queryClient.invalidateQueries({ queryKey: ["movements", bookId] });
      queryClient.invalidateQueries({ queryKey: ["books"] });
      queryClient.invalidateQueries({ queryKey: ["reports"] });
    },
  });

  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    record.mutate();
  }

  return (
    <form className="card inline-form" onSubmit={handleSubmit}>
      <h2>Change stock</h2>
      <ErrorMessage error={record.error} />
      <div className="row">
        <select
          value={reason}
          onChange={(e) => setReason(e.target.value as "delivery" | "adjustment")}
          aria-label="Reason"
        >
          <option value="delivery">Delivery (+)</option>
          <option value="adjustment">Adjustment (+/-)</option>
        </select>
        <input
          type="number"
          required
          step="1"
          min={reason === "delivery" ? 1 : undefined}
          placeholder={reason === "delivery" ? "Copies received" : "e.g. -2 for damaged"}
          value={change}
          onChange={(e) => setChange(e.target.value)}
          aria-label="Quantity change"
        />
        <input
          placeholder="Note (supplier, invoice, reason)"
          maxLength={255}
          value={note}
          onChange={(e) => setNote(e.target.value)}
          aria-label="Note"
        />
        <button className="btn btn-primary" type="submit" disabled={record.isPending}>
          Record
        </button>
      </div>
    </form>
  );
}
