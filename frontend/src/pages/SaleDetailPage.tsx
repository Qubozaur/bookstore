import { useQuery } from "@tanstack/react-query";
import { Link, useParams } from "react-router";

import { getSale } from "../api/endpoints";
import { ErrorMessage, Loading, PageHeader } from "../components/ui";
import { formatDateTime, formatMoney, toCents } from "../lib/format";

export function SaleDetailPage() {
  const saleId = Number(useParams().id);
  const sale = useQuery({ queryKey: ["sales", saleId], queryFn: () => getSale(saleId) });

  if (sale.error) return <ErrorMessage error={sale.error} />;
  if (!sale.data) return <Loading />;
  const data = sale.data;

  return (
    <>
      <PageHeader
        title={`Sale #${data.id}`}
        actions={
          <button className="btn no-print" onClick={() => window.print()}>
            Print receipt
          </button>
        }
      />
      <section className="card receipt">
        <p className="muted">
          {formatDateTime(data.created_at)} &middot; Seller: {data.seller.full_name}
        </p>
        <table>
          <thead>
            <tr>
              <th>Book</th>
              <th className="num">Qty</th>
              <th className="num">Unit price</th>
              <th className="num">Amount</th>
            </tr>
          </thead>
          <tbody>
            {data.items.map((item) => (
              <tr key={item.book.id}>
                <td>
                  <Link to={`/books/${item.book.id}`}>{item.book.title}</Link>
                  <div className="muted small mono">{item.book.isbn}</div>
                </td>
                <td className="num">{item.quantity}</td>
                <td className="num">{formatMoney(item.unit_price)}</td>
                <td className="num">{formatMoney(toCents(item.unit_price) * item.quantity)}</td>
              </tr>
            ))}
          </tbody>
          <tfoot>
            <tr>
              <th colSpan={3}>Total</th>
              <th className="num">{formatMoney(data.total)}</th>
            </tr>
          </tfoot>
        </table>
      </section>
    </>
  );
}
