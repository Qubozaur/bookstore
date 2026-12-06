import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";

import { createUser, listUsers, updateUser } from "../api/endpoints";
import type { Role } from "../api/types";
import { useAuth } from "../auth/useAuth";
import { ErrorMessage, Loading, PageHeader } from "../components/ui";

export function UsersPage() {
  const { user: me } = useAuth();
  const queryClient = useQueryClient();
  const users = useQuery({ queryKey: ["users"], queryFn: listUsers });

  const update = useMutation({
    mutationFn: ({ id, ...data }: { id: number; role?: Role; is_active?: boolean }) =>
      updateUser(id, data),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["users"] }),
  });

  return (
    <>
      <PageHeader title="Users" />
      <NewUserForm />

      <ErrorMessage error={users.error ?? update.error} />
      {users.isPending && <Loading />}
      {users.data && (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Name</th>
                <th>E-mail</th>
                <th>Role</th>
                <th>Status</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {users.data.map((user) => {
                const isMe = user.id === me?.id;
                return (
                  <tr key={user.id} className={user.is_active ? undefined : "row-muted"}>
                    <td>
                      {user.full_name} {isMe && <span className="badge">you</span>}
                    </td>
                    <td>{user.email}</td>
                    <td>
                      <select
                        value={user.role}
                        disabled={isMe || update.isPending}
                        onChange={(e) => update.mutate({ id: user.id, role: e.target.value as Role })}
                        aria-label={`Role of ${user.full_name}`}
                      >
                        <option value="seller">Seller</option>
                        <option value="admin">Admin</option>
                      </select>
                    </td>
                    <td>{user.is_active ? "Active" : "Deactivated"}</td>
                    <td>
                      {!isMe && (
                        <button
                          className="btn btn-link"
                          disabled={update.isPending}
                          onClick={() => update.mutate({ id: user.id, is_active: !user.is_active })}
                        >
                          {user.is_active ? "Deactivate" : "Activate"}
                        </button>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}

function NewUserForm() {
  const queryClient = useQueryClient();
  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState<Role>("seller");

  const create = useMutation({
    mutationFn: () => createUser({ email, full_name: fullName, password, role }),
    onSuccess: () => {
      setEmail("");
      setFullName("");
      setPassword("");
      setRole("seller");
      queryClient.invalidateQueries({ queryKey: ["users"] });
    },
  });

  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    create.mutate();
  }

  return (
    <form className="card inline-form" onSubmit={handleSubmit}>
      <h2>Add user</h2>
      <ErrorMessage error={create.error} />
      <div className="row">
        <input
          required
          placeholder="Full name"
          value={fullName}
          onChange={(e) => setFullName(e.target.value)}
          aria-label="Full name"
        />
        <input
          required
          type="email"
          placeholder="E-mail"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          aria-label="E-mail"
        />
        <input
          required
          type="password"
          minLength={8}
          autoComplete="new-password"
          placeholder="Password (min. 8)"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          aria-label="Password"
        />
        <select value={role} onChange={(e) => setRole(e.target.value as Role)} aria-label="Role">
          <option value="seller">Seller</option>
          <option value="admin">Admin</option>
        </select>
        <button className="btn btn-primary" type="submit" disabled={create.isPending}>
          Add
        </button>
      </div>
    </form>
  );
}
