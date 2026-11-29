"use client";

export const dynamic = "force-dynamic";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { getAccessToken, fetchCurrentUser, isAdminUser } from "@/lib/api";

export default function Home() {
  const [checked, setChecked] = useState(false);
  const router = useRouter();

  useEffect(() => {
    const token = getAccessToken();
    setChecked(true);
    if (!token) {
      router.push("/login");
      return;
    }
    (async () => {
      try {
        const me = await fetchCurrentUser();
        router.push(isAdminUser(me) ? "/admin" : "/dashboard");
      } catch {
        router.push("/dashboard");
      }
    })();
  }, [router]);

  if (!checked) {
    return (
      <div className="flex items-center justify-center min-h-screen bg-background">
        <span>Loading...</span>
      </div>
    );
  }
  return null;
}
