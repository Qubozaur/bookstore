export type Role = "admin" | "seller";

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: Role;
  is_active: boolean;
  created_at: string;
}

export interface UserBrief {
  id: number;
  full_name: string;
}

export interface Author {
  id: number;
  name: string;
}

export interface Category {
  id: number;
  name: string;
}

export interface Book {
  id: number;
  isbn: string;
  title: string;
  description: string;
  price: string;
  publication_year: number | null;
  category: Category | null;
  authors: Author[];
  stock_quantity: number;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface BookInput {
  isbn: string;
  title: string;
  description: string;
  price: string;
  publication_year: number | null;
  category_id: number | null;
  author_ids: number[];
}

export type BookSort = "title" | "-title" | "price" | "-price" | "stock" | "-stock" | "newest";

export interface BookFilters {
  q?: string;
  category_id?: number;
  include_inactive?: boolean;
  sort?: BookSort;
  page?: number;
  page_size?: number;
}

export interface Page<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}

export type MovementReason = "delivery" | "adjustment" | "sale";

export interface StockMovement {
  id: number;
  book_id: number;
  change: number;
  reason: MovementReason;
  note: string;
  sale_id: number | null;
  user: UserBrief;
  created_at: string;
}

export interface SaleBook {
  id: number;
  isbn: string;
  title: string;
}

export interface Sale {
  id: number;
  seller: UserBrief;
  total: string;
  created_at: string;
  items: { book: SaleBook; quantity: number; unit_price: string }[];
}

export interface SalesSummary {
  date_from: string;
  date_to: string;
  sales_count: number;
  items_sold: number;
  revenue: string;
}

export interface Bestseller {
  book: SaleBook;
  quantity_sold: number;
}

export interface LowStockBook {
  id: number;
  isbn: string;
  title: string;
  stock_quantity: number;
}
