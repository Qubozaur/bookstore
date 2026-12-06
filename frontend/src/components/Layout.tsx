import { NavLink, Outlet } from "react-router";

import { useAuth } from "../auth/useAuth";

const NAV_ITEMS = [
  { to: "/pos", label: "Point of sale", adminOnly: false },
  { to: "/books", label: "Books", adminOnly: false },
  { to: "/sales", label: "Sales", adminOnly: false },
  { to: "/reports", label: "Reports", adminOnly: false },
  { to: "/catalog", label: "Authors & categories", adminOnly: true },
  { to: "/users", label: "Users", adminOnly: true },
];

export function Layout() {
  const { user, logout } = useAuth();
  const isAdmin = user?.role === "admin";

  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand">Bookstore</div>
        <nav>
          {NAV_ITEMS.filter((item) => isAdmin || !item.adminOnly).map((item) => (
            <NavLink key={item.to} to={item.to} className="nav-link">
              {item.label}
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-footer">
          <div>{user?.full_name}</div>
          <div className="muted">{user?.role}</div>
          <button className="btn btn-link" onClick={logout}>
            Log out
          </button>
        </div>
      </aside>
      <main className="content">
        <Outlet />
      </main>
    </div>
  );
}
