import { Link, Navigate, Route, Routes } from "react-router";

import { Layout } from "./components/Layout";
import { RequireAuth } from "./components/RequireAuth";
import { BookDetailPage } from "./pages/BookDetailPage";
import { BookFormPage } from "./pages/BookFormPage";
import { BooksPage } from "./pages/BooksPage";
import { CatalogPage } from "./pages/CatalogPage";
import { LoginPage } from "./pages/LoginPage";
import { PosPage } from "./pages/PosPage";
import { ReportsPage } from "./pages/ReportsPage";
import { SaleDetailPage } from "./pages/SaleDetailPage";
import { SalesPage } from "./pages/SalesPage";
import { UsersPage } from "./pages/UsersPage";

export function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route
        element={
          <RequireAuth>
            <Layout />
          </RequireAuth>
        }
      >
        <Route index element={<Navigate to="/pos" replace />} />
        <Route path="pos" element={<PosPage />} />
        <Route path="books" element={<BooksPage />} />
        <Route path="books/:id" element={<BookDetailPage />} />
        <Route
          path="books/new"
          element={
            <RequireAuth role="admin">
              <BookFormPage />
            </RequireAuth>
          }
        />
        <Route
          path="books/:id/edit"
          element={
            <RequireAuth role="admin">
              <BookFormPage />
            </RequireAuth>
          }
        />
        <Route path="sales" element={<SalesPage />} />
        <Route path="sales/:id" element={<SaleDetailPage />} />
        <Route path="reports" element={<ReportsPage />} />
        <Route
          path="catalog"
          element={
            <RequireAuth role="admin">
              <CatalogPage />
            </RequireAuth>
          }
        />
        <Route
          path="users"
          element={
            <RequireAuth role="admin">
              <UsersPage />
            </RequireAuth>
          }
        />
        <Route
          path="*"
          element={
            <p className="empty">
              Page not found. <Link to="/pos">Go to point of sale</Link>
            </p>
          }
        />
      </Route>
    </Routes>
  );
}
