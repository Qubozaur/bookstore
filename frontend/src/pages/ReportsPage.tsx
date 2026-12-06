import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Link } from "react-router";

import { getBestsellers, getLowStock, getSalesSummary } from "../api/endpoints";
import { Empty, ErrorMessage, Loading, PageHeader, StockBadge } from "../components/ui";
import { formatMoney, toCents } from "../lib/format";

export function ReportsPage() {
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [threshold, setThreshold] = useState(5);

  const summary = useQuery({
    queryKey: ["reports", "summary", dateFrom, dateTo],
    queryFn: () => getSalesSummary({ date_from: dateFrom, date_to: dateTo }),
    placeholderData: keepPreviousData,
  });
  const bestsellers = useQuery({
    queryKey: ["reports", "bestsellers"],
    queryFn: () => getBestsellers(10),
  });
  const lowStock = useQuery({
    queryKey: ["reports", "low-stock", threshold],
    queryFn: () => getLowStock(threshold),
    placeholderData: keepPreviousData,
  });

  const s = summary.data;
  const averageCents = s && s.sales_count > 0 ? Math.round(toCents(s.revenue) / s.sales_count) : 0;

  return (
    <>
      <PageHeader title="Reports" />

      <section className="card">
        <div className="section-header">
          <h2>Sales summary</h2>
          <div className="toolbar">
            <label className="inline-label">
              From
              <input
                type="date"
                value={dateFrom || s?.date_from || ""}
                onChange={(e) => setDateFrom(e.target.value)}
              />
            </label>
            <label className="inline-label">
              To
              <input
                type="date"
                value={dateTo || s?.date_to || ""}
                onChange={(e) => setDateTo(e.target.value)}
              />
            </label>
          </div>
        </div>
        <ErrorMessage error={summary.error} />
        {summary.isPending && <Loading />}
        {s && (
          <div className="stats">
            <Stat label="Revenue" value={formatMoney(s.revenue)} />
            <Stat label="Sales" value={s.sales_count.toString()} />
            <Stat label="Books sold" value={s.items_sold.toString()} />
            <Stat label="Average sale" value={formatMoney(averageCents)} />
          </div>
        )}
      </section>

      <div className="two-columns">
        <section className="card">
          <h2>Bestsellers (all time)</h2>
          <ErrorMessage error={bestsellers.error} />
          {bestsellers.isPending && <Loading />}
          {bestsellers.data?.length === 0 && <Empty>No sales yet.</Empty>}
          {bestsellers.data && bestsellers.data.length > 0 && (
            <table>
              <thead>
                <tr>
                  <th className="num">#</th>
                  <th>Book</th>
                  <th className="num">Copies sold</th>
                </tr>
              </thead>
              <tbody>
                {bestsellers.data.map((entry, index) => (
                  <tr key={entry.book.id}>
                    <td className="num">{index + 1}</td>
                    <td>
                      <Link to={`/books/${entry.book.id}`}>{entry.book.title}</Link>
                    </td>
                    <td className="num">{entry.quantity_sold}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>

        <section className="card">
          <div className="section-header">
            <h2>Low stock</h2>
            <label className="inline-label">
              At most
              <input
                className="qty"
                type="number"
                min={0}
                value={threshold}
                onChange={(e) => setThreshold(Math.max(0, Number(e.target.value) || 0))}
              />
            </label>
          </div>
          <ErrorMessage error={lowStock.error} />
          {lowStock.isPending && <Loading />}
          {lowStock.data?.length === 0 && <Empty>All books are well stocked.</Empty>}
          {lowStock.data && lowStock.data.length > 0 && (
            <table>
              <thead>
                <tr>
                  <th>Book</th>
                  <th className="num">Stock</th>
                </tr>
              </thead>
              <tbody>
                {lowStock.data.map((book) => (
                  <tr key={book.id}>
                    <td>
                      <Link to={`/books/${book.id}`}>{book.title}</Link>
                    </td>
                    <td className="num">
                      <StockBadge quantity={book.stock_quantity} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>
      </div>
    </>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="stat">
      <div className="stat-label">{label}</div>
      <div className="stat-value">{value}</div>
    </div>
  );
}
