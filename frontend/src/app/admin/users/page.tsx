"use client";

export const dynamic = "force-dynamic";

import { useCallback, useEffect, useState } from "react";
import {
  apiFetch,
  apiFetchPage,
  fetchCurrentUser,
  type SessionUser,
} from "@/lib/api";
import { PageHeader, DataTable, Pagination } from "@/components/admin/ui";
import { Badge, ErrorAlert, Spinner } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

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
}

export default function AdminUsersPage() {
  const [users, setUsers] = useState<UserRow[]>([]);
  const [roles, setRoles] = useState<Role[]>([]);
  const [me, setMe] = useState<SessionUser | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [busyId, setBusyId] = useState<string | null>(null);
  const [total, setTotal] = useState(0);
  const [skip, setSkip] = useState(0);
  const [limit, setLimit] = useState(25);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [userPage, roleList, currentUser] = await Promise.all([
        apiFetchPage<UserRow>(`/api/v1/users?skip=${skip}&limit=${limit}`),
        apiFetch<Role[]>("/api/v1/roles").catch(() => [] as Role[]),
        fetchCurrentUser().catch(() => null),
      ]);
      const enriched = await Promise.all(
        userPage.items.map(async (u) => {
          try {
            const detail = await apiFetch<UserRow>(`/api/v1/users/${u.id}`);
            return { ...u, roles: detail.roles || [] };
          } catch {
            return { ...u, roles: [] as string[] };
          }
        })
      );
      setUsers(enriched);
      setTotal(userPage.total);
      setRoles(roleList);
      setMe(currentUser);
      setError("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load users");
    } finally {
      setLoading(false);
    }
  }, [skip, limit]);

  useEffect(() => {
    void load();
  }, [load]);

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

  return (
    <div>
      <PageHeader
        title="Users"
        description="View accounts and manage active status."
      />
      <ErrorAlert message={error} />
      {roles.length > 0 && (
        <p className="mb-3 text-xs text-muted-foreground">
          System roles: {roles.map((r) => r.name).join(", ")}
        </p>
      )}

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
                    <span className="text-xs text-muted-foreground">none</span>
                  ) : (
                    u.roles!.map((r) => (
                      <Badge key={r} variant="secondary">
                        {r}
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
              <td className="px-4 py-3 text-right">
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
              </td>
            </tr>
          ))}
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
  );
}
