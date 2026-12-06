import { request } from "./client";
import type {
  Author,
  Bestseller,
  Book,
  BookFilters,
  BookInput,
  Category,
  LowStockBook,
  Page,
  Role,
  Sale,
  SalesSummary,
  StockMovement,
  User,
} from "./types";

export async function login(email: string, password: string): Promise<string> {
  const form = new URLSearchParams({ username: email, password });
  const { access_token } = await request<{ access_token: string }>("/auth/login", {
    method: "POST",
    form,
  });
  return access_token;
}

export const getMe = () => request<User>("/auth/me");

export const listUsers = () => request<User[]>("/users");

export const createUser = (data: {
  email: string;
  full_name: string;
  password: string;
  role: Role;
}) => request<User>("/users", { method: "POST", json: data });

export const updateUser = (
  id: number,
  data: Partial<{ full_name: string; password: string; role: Role; is_active: boolean }>,
) => request<User>(`/users/${id}`, { method: "PATCH", json: data });

export const listAuthors = () => request<Author[]>("/authors");
export const createAuthor = (name: string) =>
  request<Author>("/authors", { method: "POST", json: { name } });
export const renameAuthor = (id: number, name: string) =>
  request<Author>(`/authors/${id}`, { method: "PUT", json: { name } });
export const deleteAuthor = (id: number) =>
  request<void>(`/authors/${id}`, { method: "DELETE" });

export const listCategories = () => request<Category[]>("/categories");
export const createCategory = (name: string) =>
  request<Category>("/categories", { method: "POST", json: { name } });
export const renameCategory = (id: number, name: string) =>
  request<Category>(`/categories/${id}`, { method: "PUT", json: { name } });
export const deleteCategory = (id: number) =>
  request<void>(`/categories/${id}`, { method: "DELETE" });

export const listBooks = (filters: BookFilters) =>
  request<Page<Book>>("/books", { query: { ...filters } });
export const getBook = (id: number) => request<Book>(`/books/${id}`);
export const createBook = (data: BookInput) =>
  request<Book>("/books", { method: "POST", json: data });
export const updateBook = (id: number, data: Partial<BookInput> & { is_active?: boolean }) =>
  request<Book>(`/books/${id}`, { method: "PATCH", json: data });

export const listStockMovements = (bookId: number) =>
  request<StockMovement[]>(`/books/${bookId}/stock-movements`);
export const recordStockMovement = (
  bookId: number,
  data: { reason: "delivery" | "adjustment"; change: number; note: string },
) => request<StockMovement>(`/books/${bookId}/stock-movements`, { method: "POST", json: data });

export const createSale = (items: { book_id: number; quantity: number }[]) =>
  request<Sale>("/sales", { method: "POST", json: { items } });
export const listSales = (filters: { date_from?: string; date_to?: string; page?: number }) =>
  request<Page<Sale>>("/sales", { query: filters });
export const getSale = (id: number) => request<Sale>(`/sales/${id}`);

export const getSalesSummary = (range: { date_from?: string; date_to?: string }) =>
  request<SalesSummary>("/reports/summary", { query: range });
export const getBestsellers = (limit = 10) =>
  request<Bestseller[]>("/reports/bestsellers", { query: { limit } });
export const getLowStock = (threshold: number) =>
  request<LowStockBook[]>("/reports/low-stock", { query: { threshold } });
