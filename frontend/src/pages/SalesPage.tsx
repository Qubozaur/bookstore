import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { Link, useSearchParams } from "react-router";

import { listSales } from "../api/endpoints";
import { Empty, ErrorMessage, Loading, PageHeader, Pagination } from "../components/ui";
import { formatDateTime, formatMoney } from "../lib/format";

const PAGE_SIZE = 20;

export function SalesPage() {
  const [params, setParams] = useSearchParams();
  const dateFrom = params.get("from") ?? "";
  const dateTo = params.get("to") ?? "";
  const page = Number(params.get("page") ?? "1");

  const sales = useQuery({
    queryKey: ["sales", { dateFrom, dateTo, page }],
    queryFn: () => listSales({ date_from: dateFrom, date_to: dateTo, page }),
    placeholderData: keepPreviousData,
  });

  function updateParams(changes: Record<string, string>) {
    const next = new URLSearchParams(params);
    for (const [key, value] of Object.entries(changes)) {
      if (value) next.set(key, value);
      else next.delete(key);
    }
    if (!("page" in changes)) next.delete("page");
    setParams(next);
  }

  return (
    <>
      <PageHeader title="Sales" />
      <div className="toolbar">
        <label className="inline-label">
          From
          <input
            type="date"
            value={dateFrom}
            onChange={(e) => updateParams({ from: e.target.value })}
          />
        </label>
        <label className="inline-label">
          To
          <input type="date" value={dateTo} onChange={(e) => updateParams({ to: e.target.value })} />
        </label>
        {(dateFrom || dateTo) && (
          <button className="btn btn-link" onClick={() => setParams({})}>
            Clear
          </button>
        )}
      </div>

      <ErrorMessage error={sales.error} />
      {sales.isPending && <Loading />}
      {sales.data?.items.length === 0 && <Empty>No sales in this period.</Empty>}
      {sales.data && sales.data.items.length > 0 && (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Sale</th>
                <th>Date</th>
                <th>Seller</th>
                <th className="num">Items</th>
                <th className="num">Total</th>
              </tr>
            </thead>
            <tbody>
              {sales.data.items.map((sale) => (
                <tr key={sale.id}>
                  <td>
                    <Link to={`/sales/${sale.id}`}>#{sale.id}</Link>
                  </td>
                  <td>{formatDateTime(sale.created_at)}</td>
                  <td>{sale.seller.full_name}</td>
                  <td className="num">
                    {sale.items.reduce((sum, item) => sum + item.quantity, 0)}
                  </td>
                  <td className="num">{formatMoney(sale.total)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {sales.data && (
        <Pagination
          page={page}
          pageSize={PAGE_SIZE}
          total={sales.data.total}
          onChange={(next) => updateParams({ page: String(next) })}
        />
      )}
    </>
  );
}
