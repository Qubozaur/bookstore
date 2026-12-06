import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { Link, useSearchParams } from "react-router";

import { listBooks, listCategories } from "../api/endpoints";
import type { BookSort } from "../api/types";
import { useAuth } from "../auth/useAuth";
import { Empty, ErrorMessage, Loading, PageHeader, Pagination, StockBadge } from "../components/ui";
import { formatMoney } from "../lib/format";

const PAGE_SIZE = 20;

const SORT_OPTIONS: { value: BookSort; label: string }[] = [
  { value: "title", label: "Title A-Z" },
  { value: "-title", label: "Title Z-A" },
  { value: "price", label: "Price: low to high" },
  { value: "-price", label: "Price: high to low" },
  { value: "stock", label: "Stock: lowest first" },
  { value: "-stock", label: "Stock: highest first" },
  { value: "newest", label: "Recently added" },
];

export function BooksPage() {
  const { user } = useAuth();
  const isAdmin = user?.role === "admin";

  const [params, setParams] = useSearchParams();
  const q = params.get("q") ?? "";
  const categoryId = params.get("category") ?? "";
  const sort = (params.get("sort") as BookSort | null) ?? "title";
  const includeInactive = params.get("inactive") === "1";
  const page = Number(params.get("page") ?? "1");

  const [search, setSearch] = useState(q);

  const categories = useQuery({ queryKey: ["categories"], queryFn: listCategories });
  const books = useQuery({
    queryKey: ["books", { q, categoryId, sort, includeInactive, page }],
    queryFn: () =>
      listBooks({
        q,
        category_id: categoryId ? Number(categoryId) : undefined,
        sort,
        include_inactive: includeInactive,
        page,
        page_size: PAGE_SIZE,
      }),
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

  function handleSearch(event: FormEvent) {
    event.preventDefault();
    updateParams({ q: search.trim() });
  }

  return (
    <>
      <PageHeader
        title="Books"
        actions={
          isAdmin && (
            <Link className="btn btn-primary" to="/books/new">
              Add book
            </Link>
          )
        }
      />

      <div className="toolbar">
        <form className="search" onSubmit={handleSearch}>
          <input
            type="search"
            placeholder="Title, author or ISBN"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            aria-label="Search books"
          />
          <button className="btn" type="submit">
            Search
          </button>
        </form>
        <select
          value={categoryId}
          onChange={(e) => updateParams({ category: e.target.value })}
          aria-label="Category"
        >
          <option value="">All categories</option>
          {categories.data?.map((category) => (
            <option key={category.id} value={category.id}>
              {category.name}
            </option>
          ))}
        </select>
        <select
          value={sort}
          onChange={(e) => updateParams({ sort: e.target.value })}
          aria-label="Sort"
        >
          {SORT_OPTIONS.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
        {isAdmin && (
          <label className="checkbox">
            <input
              type="checkbox"
              checked={includeInactive}
              onChange={(e) => updateParams({ inactive: e.target.checked ? "1" : "" })}
            />
            Show withdrawn
          </label>
        )}
      </div>

      <ErrorMessage error={books.error} />
      {books.isPending && <Loading />}
      {books.data && books.data.items.length === 0 && <Empty>No books match these filters.</Empty>}
      {books.data && books.data.items.length > 0 && (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Title</th>
                <th>Authors</th>
                <th>Category</th>
                <th>ISBN</th>
                <th className="num">Price</th>
                <th className="num">Stock</th>
              </tr>
            </thead>
            <tbody>
              {books.data.items.map((book) => (
                <tr key={book.id} className={book.is_active ? undefined : "row-muted"}>
                  <td>
                    <Link to={`/books/${book.id}`}>{book.title}</Link>
                    {!book.is_active && <span className="badge">withdrawn</span>}
                  </td>
                  <td>{book.authors.map((author) => author.name).join(", ")}</td>
                  <td>{book.category?.name ?? "-"}</td>
                  <td className="mono">{book.isbn}</td>
                  <td className="num">{formatMoney(book.price)}</td>
                  <td className="num">
                    <StockBadge quantity={book.stock_quantity} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {books.data && (
        <Pagination
          page={page}
          pageSize={PAGE_SIZE}
          total={books.data.total}
          onChange={(next) => updateParams({ page: String(next) })}
        />
      )}
    </>
  );
}
