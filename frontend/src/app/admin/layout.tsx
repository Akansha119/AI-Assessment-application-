"use client";

export const dynamic = "force-dynamic";

import { useCallback, useEffect, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import {
  fetchCurrentUser,
  isAdminUser,
  removeAccessToken,
  type SessionUser,
} from "@/lib/api";
import { AdminShell } from "@/components/admin/shell";

export default function AdminLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const router = useRouter();
  const pathname = usePathname();
  const [user, setUser] = useState<SessionUser | null>(null);
  const [status, setStatus] = useState<"loading" | "ok" | "denied">("loading");

  const load = useCallback(async () => {
    try {
      const me = await fetchCurrentUser();
      if (!isAdminUser(me)) {
        setStatus("denied");
        return;
      }
      setUser(me);
      setStatus("ok");
    } catch {
      setStatus("denied");
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load, pathname]);

  if (status === "loading") {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background">
        <span className="text-sm text-muted-foreground">Loading admin…</span>
      </div>
    );
  }

  if (status === "denied") {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background px-4">
        <div className="w-full max-w-md rounded-xl border bg-card p-8 text-center shadow">
          <h1 className="text-lg font-semibold">Admin access required</h1>
          <p className="mt-2 text-sm text-muted-foreground">
            Sign in with an administrator account to open the admin console.
          </p>
          <div className="mt-6 flex justify-center gap-3">
            <button
              type="button"
              className="h-10 rounded-md bg-primary px-4 text-sm font-medium text-primary-foreground hover:bg-primary/90"
              onClick={() => router.push("/login")}
            >
              Go to login
            </button>
            <button
              type="button"
              className="h-10 rounded-md border border-input px-4 text-sm font-medium hover:bg-accent"
              onClick={() => {
                removeAccessToken();
                router.push("/login");
              }}
            >
              Clear session
            </button>
          </div>
        </div>
      </div>
    );
  }

  return <AdminShell user={user!}>{children}</AdminShell>;
}
