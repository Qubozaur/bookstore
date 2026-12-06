import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { Link, useNavigate, useParams } from "react-router";

import { createBook, getBook, listAuthors, listCategories, updateBook } from "../api/endpoints";
import type { Book, BookInput } from "../api/types";
import { ErrorMessage, Loading, PageHeader } from "../components/ui";

export function BookFormPage() {
  const { id } = useParams();
  const bookId = id ? Number(id) : null;
  const book = useQuery({
    queryKey: ["book", bookId],
    queryFn: () => getBook(bookId!),
    enabled: bookId !== null,
  });

  if (bookId === null) return <BookForm />;
  if (book.error) return <ErrorMessage error={book.error} />;
  if (!book.data) return <Loading />;
  return <BookForm key={book.data.id} book={book.data} />;
}

function BookForm({ book }: { book?: Book }) {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const authors = useQuery({ queryKey: ["authors"], queryFn: listAuthors });
  const categories = useQuery({ queryKey: ["categories"], queryFn: listCategories });

  const [isbn, setIsbn] = useState(book?.isbn ?? "");
  const [title, setTitle] = useState(book?.title ?? "");
  const [description, setDescription] = useState(book?.description ?? "");
  const [price, setPrice] = useState(book?.price ?? "");
  const [year, setYear] = useState(book?.publication_year?.toString() ?? "");
  const [categoryId, setCategoryId] = useState(book?.category?.id.toString() ?? "");
  const [authorIds, setAuthorIds] = useState<number[]>(book?.authors.map((a) => a.id) ?? []);
  const [authorFilter, setAuthorFilter] = useState("");

  const save = useMutation({
    mutationFn: (data: BookInput) => (book ? updateBook(book.id, data) : createBook(data)),
    onSuccess: (saved) => {
      queryClient.invalidateQueries({ queryKey: ["books"] });
      queryClient.setQueryData(["book", saved.id], saved);
      navigate(`/books/${saved.id}`);
    },
  });

  function toggleAuthor(authorId: number) {
    setAuthorIds((current) =>
      current.includes(authorId) ? current.filter((x) => x !== authorId) : [...current, authorId],
    );
  }

  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    save.mutate({
      isbn,
      title,
      description,
      price,
      publication_year: year ? Number(year) : null,
      category_id: categoryId ? Number(categoryId) : null,
      author_ids: authorIds,
    });
  }

  const visibleAuthors = (authors.data ?? []).filter((author) =>
    author.name.toLowerCase().includes(authorFilter.trim().toLowerCase()),
  );

  return (
    <>
      <PageHeader title={book ? `Edit: ${book.title}` : "Add book"} />
      <form className="card form" onSubmit={handleSubmit}>
        <ErrorMessage error={save.error} />
        <div className="form-grid">
          <label>
            ISBN
            <input required value={isbn} onChange={(e) => setIsbn(e.target.value)} />
          </label>
          <label>
            Title
            <input required maxLength={300} value={title} onChange={(e) => setTitle(e.target.value)} />
          </label>
          <label>
            Price
            <input
              required
              type="number"
              min="0"
              step="0.01"
              value={price}
              onChange={(e) => setPrice(e.target.value)}
            />
          </label>
          <label>
            Publication year
            <input
              type="number"
              min="1450"
              max="2100"
              value={year}
              onChange={(e) => setYear(e.target.value)}
            />
          </label>
          <label>
            Category
            <select value={categoryId} onChange={(e) => setCategoryId(e.target.value)}>
              <option value="">No category</option>
              {categories.data?.map((category) => (
                <option key={category.id} value={category.id}>
                  {category.name}
                </option>
              ))}
            </select>
          </label>
        </div>

        <fieldset>
          <legend>
            Authors <span className="muted">({authorIds.length} selected)</span>
          </legend>
          <input
            type="search"
            placeholder="Filter authors"
            value={authorFilter}
            onChange={(e) => setAuthorFilter(e.target.value)}
          />
          <div className="checklist">
            {visibleAuthors.map((author) => (
              <label key={author.id} className="checkbox">
                <input
                  type="checkbox"
                  checked={authorIds.includes(author.id)}
                  onChange={() => toggleAuthor(author.id)}
                />
                {author.name}
              </label>
            ))}
          </div>
          <p className="muted small">
            Missing an author? Add them in <Link to="/catalog">Authors &amp; categories</Link>.
          </p>
        </fieldset>

        <label>
          Description
          <textarea
            rows={4}
            maxLength={5000}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
          />
        </label>

        <div className="form-actions">
          <button className="btn btn-primary" type="submit" disabled={save.isPending}>
            {save.isPending ? "Saving..." : "Save"}
          </button>
          <Link className="btn" to={book ? `/books/${book.id}` : "/books"}>
            Cancel
          </Link>
        </div>
      </form>
    </>
  );
}
