import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";

import {
  createAuthor,
  createCategory,
  deleteAuthor,
  deleteCategory,
  listAuthors,
  listCategories,
  renameAuthor,
  renameCategory,
} from "../api/endpoints";
import { Empty, ErrorMessage, Loading, PageHeader } from "../components/ui";

interface NamedItem {
  id: number;
  name: string;
}

interface NameListProps {
  title: string;
  queryKey: string;
  list: () => Promise<NamedItem[]>;
  create: (name: string) => Promise<NamedItem>;
  rename: (id: number, name: string) => Promise<NamedItem>;
  remove: (id: number) => Promise<void>;
}

export function CatalogPage() {
  return (
    <>
      <PageHeader title="Authors & categories" />
      <div className="two-columns">
        <NameList
          title="Categories"
          queryKey="categories"
          list={listCategories}
          create={createCategory}
          rename={renameCategory}
          remove={deleteCategory}
        />
        <NameList
          title="Authors"
          queryKey="authors"
          list={listAuthors}
          create={createAuthor}
          rename={renameAuthor}
          remove={deleteAuthor}
        />
      </div>
    </>
  );
}

/** Shared editor for the two simple dictionaries: both are just a list of names. */
function NameList({ title, queryKey, list, create, rename, remove }: NameListProps) {
  const queryClient = useQueryClient();
  const items = useQuery({ queryKey: [queryKey], queryFn: list });
  const [newName, setNewName] = useState("");
  const [editing, setEditing] = useState<NamedItem | null>(null);

  const onChanged = () => {
    queryClient.invalidateQueries({ queryKey: [queryKey] });
    queryClient.invalidateQueries({ queryKey: ["books"] });
    queryClient.invalidateQueries({ queryKey: ["book"] });
  };

  const add = useMutation({
    mutationFn: () => create(newName),
    onSuccess: () => {
      setNewName("");
      onChanged();
    },
  });
  const save = useMutation({
    mutationFn: (item: NamedItem) => rename(item.id, item.name),
    onSuccess: () => {
      setEditing(null);
      onChanged();
    },
  });
  const del = useMutation({ mutationFn: remove, onSuccess: onChanged });

  function handleAdd(event: FormEvent) {
    event.preventDefault();
    add.mutate();
  }

  function handleSave(event: FormEvent) {
    event.preventDefault();
    if (editing) save.mutate(editing);
  }

  return (
    <section className="card">
      <h2>{title}</h2>
      <form className="row" onSubmit={handleAdd}>
        <input
          required
          maxLength={200}
          placeholder={`New ${title.toLowerCase().replace(/ies$/, "y").replace(/s$/, "")}`}
          value={newName}
          onChange={(e) => setNewName(e.target.value)}
          aria-label={`New ${title}`}
        />
        <button className="btn btn-primary" type="submit" disabled={add.isPending}>
          Add
        </button>
      </form>
      <ErrorMessage error={items.error ?? add.error ?? save.error ?? del.error} />
      {items.isPending && <Loading />}
      {items.data?.length === 0 && <Empty>Nothing here yet.</Empty>}
      <ul className="name-list">
        {items.data?.map((item) =>
          editing?.id === item.id ? (
            <li key={item.id}>
              <form className="row" onSubmit={handleSave}>
                <input
                  required
                  autoFocus
                  maxLength={200}
                  value={editing.name}
                  onChange={(e) => setEditing({ ...editing, name: e.target.value })}
                  aria-label="Name"
                />
                <button className="btn btn-primary" type="submit" disabled={save.isPending}>
                  Save
                </button>
                <button className="btn" type="button" onClick={() => setEditing(null)}>
                  Cancel
                </button>
              </form>
            </li>
          ) : (
            <li key={item.id}>
              <span>{item.name}</span>
              <span>
                <button className="btn btn-link" onClick={() => setEditing(item)}>
                  Rename
                </button>
                <button
                  className="btn btn-link danger"
                  disabled={del.isPending}
                  onClick={() => {
                    if (window.confirm(`Delete "${item.name}"?`)) del.mutate(item.id);
                  }}
                >
                  Delete
                </button>
              </span>
            </li>
          ),
        )}
      </ul>
    </section>
  );
}
