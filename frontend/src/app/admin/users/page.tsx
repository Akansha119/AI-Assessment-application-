"use client";

export const dynamic = "force-dynamic";

import { useCallback, useEffect, useMemo, useState } from "react";
import {
  apiFetch,
  apiFetchPage,
  fetchCurrentUser,
  type SessionUser,
} from "@/lib/api";
import {
  PageHeader,
  DataTable,
  FormField,
  Pagination,
} from "@/components/admin/ui";
import { Badge, ErrorAlert, Spinner } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";

interface UserRow {
  id: string;
  email: string;
  display_alias?: string | null;
  is_active: boolean;
  created_at: string;
  roles?: string[];
}

interface Role {
  id: string;
  name: string;
  description?: string | null;
  is_system: boolean;
}

const ROLE_OPTIONS = [
  { value: "student", label: "Student (normal user)" },
  { value: "administrator", label: "Administrator" },
  { value: "question_reviewer", label: "Question reviewer" },
];

export default function AdminUsersPage() {
  const [users, setUsers] = useState<UserRow[]>([]);
  const [roles, setRoles] = useState<Role[]>([]);
  const [me, setMe] = useState<SessionUser | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [busyId, setBusyId] = useState<string | null>(null);
  const [total, setTotal] = useState(0);
  const [skip, setSkip] = useState(0);
  const [limit, setLimit] = useState(25);

  const [q, setQ] = useState("");
  const [roleFilter, setRoleFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");

  const [email, setEmail] = useState("");
  const [alias, setAlias] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState("student");
  const [active, setActive] = useState(true);
  const [editing, setEditing] = useState<UserRow | null>(null);
  const [editRoles, setEditRoles] = useState<string[]>([]);
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState("");

  const [roleName, setRoleName] = useState("");
  const [roleDescription, setRoleDescription] = useState("");
  const [creatingRole, setCreatingRole] = useState(false);
  const [roleError, setRoleError] = useState("");

  const roleIdByName = useMemo(
    () => new Map(roles.map((item) => [item.name, item.id])),
    [roles]
  );

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams({
        skip: String(skip),
        limit: String(limit),
      });
      if (q.trim()) params.set("q", q.trim());
      if (roleFilter) params.set("role", roleFilter);
      if (statusFilter) params.set("is_active", statusFilter);
      const [userPage, roleList, currentUser] = await Promise.all([
        apiFetchPage<UserRow>(`/api/v1/users?${params.toString()}`),
        apiFetch<Role[]>("/api/v1/roles").catch(() => [] as Role[]),
        fetchCurrentUser().catch(() => null),
      ]);
      setUsers(userPage.items);
      setTotal(userPage.total);
      setRoles(roleList);
      setMe(currentUser);
      setError("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load users");
    } finally {
      setLoading(false);
    }
  }, [q, roleFilter, statusFilter, skip, limit]);

  useEffect(() => {
    const timer = setTimeout(() => {
      void load();
    }, 300);
    return () => clearTimeout(timer);
  }, [load]);

  function resetFilters() {
    setQ("");
    setRoleFilter("");
    setStatusFilter("");
    setSkip(0);
  }

  function resetForm() {
    setEditing(null);
    setEmail("");
    setAlias("");
    setPassword("");
    setRole("student");
    setActive(true);
    setEditRoles([]);
    setFormError("");
  }

  function startEdit(user: UserRow) {
    setEditing(user);
    setEmail(user.email);
    setAlias(user.display_alias || "");
    setPassword("");
    setActive(user.is_active);
    setEditRoles(user.roles || []);
    setFormError("");
    setSuccess("");
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  async function createUser(event: React.FormEvent) {
    event.preventDefault();
    setFormError("");
    setSuccess("");
    setSaving(true);
    try {
      const created = await apiFetch<UserRow>("/api/v1/users", {
        method: "POST",
        body: JSON.stringify({
          email: email.trim(),
          password,
          display_alias: alias.trim() || null,
          role,
          is_active: active,
        }),
      });
      setSuccess(
        `Created ${created.email} as ${(created.roles || [role]).join(", ")}`
      );
      resetForm();
      await load();
    } catch (e) {
      setFormError(e instanceof Error ? e.message : "Could not create the user");
    } finally {
      setSaving(false);
    }
  }

  async function saveEdit(event: React.FormEvent) {
    event.preventDefault();
    if (!editing) return;
    setFormError("");
    setSuccess("");
    setSaving(true);
    try {
      const patch: Record<string, unknown> = {
        email: email.trim(),
        display_alias: alias.trim() || null,
        is_active: active,
      };
      if (password) patch.password = password;
      await apiFetch(`/api/v1/users/${editing.id}`, {
        method: "PATCH",
        body: JSON.stringify(patch),
      });

      const current = editing.roles || [];
      const next = editRoles;
      for (const name of next) {
        if (!current.includes(name)) {
          const roleId = roleIdByName.get(name);
          if (roleId) {
            await apiFetch(`/api/v1/users/${editing.id}/roles`, {
              method: "POST",
              body: JSON.stringify({ role_id: roleId }),
            });
          }
        }
      }
      for (const name of current) {
        if (!next.includes(name)) {
          const roleId = roleIdByName.get(name);
          if (roleId) {
            await apiFetch(`/api/v1/users/${editing.id}/roles/${roleId}`, {
              method: "DELETE",
            });
          }
        }
      }

      setSuccess(`Updated ${email.trim()}`);
      resetForm();
      await load();
    } catch (e) {
      setFormError(e instanceof Error ? e.message : "Could not update the user");
    } finally {
      setSaving(false);
    }
  }

  function toggleEditRole(name: string) {
    setEditRoles((current) =>
      current.includes(name)
        ? current.filter((item) => item !== name)
        : [...current, name]
    );
  }

  async function toggleActive(user: UserRow) {
    if (user.id === me?.id) {
      setError("You cannot deactivate your own account");
      return;
    }
    if (
      !confirm(
        user.is_active
          ? `Deactivate ${user.email}?`
          : `Reactivate ${user.email}?`
      )
    ) {
      return;
    }
    setBusyId(user.id);
    try {
      await apiFetch(`/api/v1/users/${user.id}`, {
        method: "PATCH",
        body: JSON.stringify({ is_active: !user.is_active }),
      });
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Update failed");
    } finally {
      setBusyId(null);
    }
  }

  async function createRole(event: React.FormEvent) {
    event.preventDefault();
    setRoleError("");
    setSuccess("");
    setCreatingRole(true);
    try {
      const created = await apiFetch<Role>("/api/v1/roles", {
        method: "POST",
        body: JSON.stringify({
          name: roleName.trim(),
          description: roleDescription.trim() || null,
        }),
      });
      setSuccess(`Created role ${created.name}`);
      setRoleName("");
      setRoleDescription("");
      await load();
    } catch (e) {
      setRoleError(e instanceof Error ? e.message : "Could not create the role");
    } finally {
      setCreatingRole(false);
    }
  }

  async function deleteRole(item: Role) {
    if (!confirm(`Delete role ${item.name}?`)) return;
    setRoleError("");
    setSuccess("");
    try {
      await apiFetch(`/api/v1/roles/${item.id}`, { method: "DELETE" });
      setSuccess(`Deleted role ${item.name}`);
      await load();
    } catch (e) {
      setRoleError(e instanceof Error ? e.message : "Could not delete the role");
    }
  }

  return (
    <div>
      <PageHeader
        title="Users"
        description="Create and edit users, manage roles, and search or filter accounts."
      />
      <ErrorAlert message={error} />
      {success && (
        <div className="mb-3 rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-3 text-sm text-emerald-700">
          {success}
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-[380px_1fr]">
        <div className="h-fit space-y-6">
          <div className="rounded-xl border bg-card p-5 shadow-sm">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="font-semibold">
                {editing ? "Edit user" : "Create user"}
              </h2>
              {editing && (
                <Button variant="ghost" size="sm" onClick={resetForm}>
                  Cancel
                </Button>
              )}
            </div>
            <ErrorAlert message={formError} />
            <form
              onSubmit={editing ? saveEdit : createUser}
              className="space-y-4"
            >
              <FormField label="Email" htmlFor="user-email">
                <Input
                  id="user-email"
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="person@example.com"
                  autoComplete="off"
                  required
                />
              </FormField>
              <FormField label="Display alias" htmlFor="user-alias">
                <Input
                  id="user-alias"
                  value={alias}
                  onChange={(e) => setAlias(e.target.value)}
                  placeholder="Optional"
                />
              </FormField>
              <FormField
                label={editing ? "New password" : "Password"}
                htmlFor="user-password"
                hint={
                  editing
                    ? "Leave blank to keep the current password."
                    : "At least 8 characters."
                }
              >
                <Input
                  id="user-password"
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  minLength={8}
                  autoComplete="new-password"
                  required={!editing}
                />
              </FormField>

              {editing ? (
                <div>
                  <p className="mb-2 text-sm font-medium">Roles</p>
                  <div className="space-y-2">
                    {roles.map((item) => (
                      <label
                        key={item.id}
                        className="flex items-center gap-2 text-sm"
                      >
                        <input
                          type="checkbox"
                          checked={editRoles.includes(item.name)}
                          onChange={() => toggleEditRole(item.name)}
                        />
                        <span>{item.name}</span>
                        {item.is_system && (
                          <span className="text-xs text-muted-foreground">
                            (system)
                          </span>
                        )}
                      </label>
                    ))}
                  </div>
                </div>
              ) : (
                <FormField label="Role" htmlFor="user-role">
                  <Select
                    id="user-role"
                    value={role}
                    onChange={(e) => setRole(e.target.value)}
                  >
                    {ROLE_OPTIONS.map((option) => (
                      <option key={option.value} value={option.value}>
                        {option.label}
                      </option>
                    ))}
                  </Select>
                </FormField>
              )}

              <label className="flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  checked={active}
                  onChange={(e) => setActive(e.target.checked)}
                />
                Account is active
              </label>
              <Button type="submit" className="w-full" disabled={saving}>
                {saving
                  ? "Saving…"
                  : editing
                    ? "Save changes"
                    : "Create user"}
              </Button>
            </form>
          </div>

          <div className="rounded-xl border bg-card p-5 shadow-sm">
            <h2 className="mb-4 font-semibold">Roles</h2>
            <ErrorAlert message={roleError} />
            <form onSubmit={createRole} className="space-y-3">
              <FormField
                label="New role name"
                htmlFor="role-name"
                hint="Lowercase letters, numbers and underscores."
              >
                <Input
                  id="role-name"
                  value={roleName}
                  onChange={(e) => setRoleName(e.target.value)}
                  placeholder="content_auditor"
                  pattern="[a-z][a-z0-9_]*"
                  minLength={2}
                  maxLength={50}
                  required
                />
              </FormField>
              <FormField label="Description" htmlFor="role-description">
                <Input
                  id="role-description"
                  value={roleDescription}
                  onChange={(e) => setRoleDescription(e.target.value)}
                  placeholder="Optional"
                />
              </FormField>
              <Button
                type="submit"
                variant="outline"
                className="w-full"
                disabled={creatingRole}
              >
                {creatingRole ? "Creating…" : "Create role"}
              </Button>
            </form>
            <div className="mt-4 space-y-2">
              {roles.map((item) => (
                <div
                  key={item.id}
                  className="flex items-center justify-between gap-2 rounded-md border px-3 py-2 text-sm"
                >
                  <div>
                    <span className="font-medium">{item.name}</span>
                    {item.is_system && (
                      <span className="ml-2 text-xs text-muted-foreground">
                        system
                      </span>
                    )}
                    {item.description && (
                      <p className="text-xs text-muted-foreground">
                        {item.description}
                      </p>
                    )}
                  </div>
                  {!item.is_system && (
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => deleteRole(item)}
                    >
                      Delete
                    </Button>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>

        <div>
          <div className="mb-4 flex flex-wrap items-end gap-3">
            <div className="min-w-[220px] flex-1">
              <FormField label="Search" htmlFor="user-search">
                <Input
                  id="user-search"
                  value={q}
                  onChange={(e) => {
                    setQ(e.target.value);
                    setSkip(0);
                  }}
                  placeholder="Search email or alias"
                />
              </FormField>
            </div>
            <div className="w-44">
              <FormField label="Role" htmlFor="user-role-filter">
                <Select
                  id="user-role-filter"
                  value={roleFilter}
                  onChange={(e) => {
                    setRoleFilter(e.target.value);
                    setSkip(0);
                  }}
                >
                  <option value="">All roles</option>
                  {roles.map((item) => (
                    <option key={item.id} value={item.name}>
                      {item.name}
                    </option>
                  ))}
                </Select>
              </FormField>
            </div>
            <div className="w-36">
              <FormField label="Status" htmlFor="user-status-filter">
                <Select
                  id="user-status-filter"
                  value={statusFilter}
                  onChange={(e) => {
                    setStatusFilter(e.target.value);
                    setSkip(0);
                  }}
                >
                  <option value="">All</option>
                  <option value="true">Active</option>
                  <option value="false">Inactive</option>
                </Select>
              </FormField>
            </div>
            <Button variant="outline" onClick={resetFilters}>
              Clear
            </Button>
          </div>

          {loading ? (
            <div className="flex justify-center py-16 text-muted-foreground">
              <Spinner className="mr-2" /> Loading users…
            </div>
          ) : (
            <DataTable
              headers={["Email", "Alias", "Roles", "Status", "Created", ""]}
            >
              {users.map((u) => (
                <tr key={u.id} className="hover:bg-muted/40">
                  <td className="px-4 py-3 font-medium">
                    {u.email}
                    {u.id === me?.id && (
                      <span className="ml-2 text-xs text-muted-foreground">
                        (you)
                      </span>
                    )}
                  </td>
                  <td className="px-4 py-3 text-muted-foreground">
                    {u.display_alias || "—"}
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex flex-wrap gap-1">
                      {(u.roles || []).length === 0 ? (
                        <span className="text-xs text-muted-foreground">
                          none
                        </span>
                      ) : (
                        u.roles!.map((name) => (
                          <Badge key={name} variant="secondary">
                            {name}
                          </Badge>
                        ))
                      )}
                    </div>
                  </td>
                  <td className="px-4 py-3">
                    <Badge variant={u.is_active ? "default" : "destructive"}>
                      {u.is_active ? "Active" : "Inactive"}
                    </Badge>
                  </td>
                  <td className="px-4 py-3 text-xs text-muted-foreground">
                    {new Date(u.created_at).toLocaleDateString()}
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex justify-end gap-2">
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => startEdit(u)}
                      >
                        Edit
                      </Button>
                      <Button
                        variant="outline"
                        size="sm"
                        disabled={busyId === u.id || u.id === me?.id}
                        onClick={() => toggleActive(u)}
                      >
                        {busyId === u.id
                          ? "…"
                          : u.is_active
                            ? "Deactivate"
                            : "Reactivate"}
                      </Button>
                    </div>
                  </td>
                </tr>
              ))}
              {users.length === 0 && (
                <tr>
                  <td
                    colSpan={6}
                    className="px-4 py-10 text-center text-sm text-muted-foreground"
                  >
                    No users match these filters.
                  </td>
                </tr>
              )}
            </DataTable>
          )}
          {!loading && (
            <Pagination
              skip={skip}
              limit={limit}
              total={total}
              itemLabel="users"
              onSkipChange={setSkip}
              onLimitChange={setLimit}
            />
          )}
        </div>
      </div>
    </div>
  );
}
