"use client";

export const dynamic = "force-dynamic";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  ArrowRight,
  BookOpen,
  GraduationCap,
  ListTree,
  RefreshCw,
  Users,
} from "lucide-react";
import { apiFetch, apiFetchPage, fetchCurrentUser, type SessionUser } from "@/lib/api";
import type { AdminAnalytics } from "@/lib/analytics";
import { PageHeader, StatCard, DataTable } from "@/components/admin/ui";
import { ErrorAlert, Spinner } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

interface Subject {
  id: string;
  code: string;
  name: string;
}

export default function AdminDashboardPage() {
  const [user, setUser] = useState<SessionUser | null>(null);
  const [overview, setOverview] = useState<AdminAnalytics | null>(null);
  const [subjectTotal, setSubjectTotal] = useState(0);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);

  const load = useCallback(async (showSpinner: boolean) => {
    if (showSpinner) setLoading(true);
    else setRefreshing(true);
    try {
      const [me, stats, subjectPage] = await Promise.all([
        fetchCurrentUser(),
        apiFetch<AdminAnalytics>("/api/v1/analytics/overview"),
        apiFetchPage<Subject>("/api/v1/subjects?limit=100"),
      ]);
      setUser(me);
      setOverview(stats);
      setSubjectTotal(subjectPage.total);
      setLastUpdated(new Date());
      setError("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load dashboard");
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    void load(true);
  }, [load]);

  useEffect(() => {
    function onFocus() {
      void load(false);
    }
    window.addEventListener("focus", onFocus);
    const timer = window.setInterval(onFocus, 60000);
    return () => {
      window.removeEventListener("focus", onFocus);
      window.clearInterval(timer);
    };
  }, [load]);

  if (loading) {
    return (
      <div className="flex items-center justify-center py-24 text-muted-foreground">
        <Spinner className="mr-2" /> Loading stats…
      </div>
    );
  }

  const examData = (overview?.by_exam || []).map((item) => ({
    name: item.name,
    accuracy: item.accuracy,
    results: item.results,
  }));

  return (
    <div>
      <PageHeader
        title="Admin dashboard"
        description={`Welcome back, ${user?.display_alias || user?.email || "admin"}. Live performance across the platform.`}
        actions={
          <Button
            variant="outline"
            size="sm"
            onClick={() => void load(false)}
            disabled={refreshing}
          >
            <RefreshCw
              className={`mr-2 h-4 w-4 ${refreshing ? "animate-spin" : ""}`}
            />
            Refresh
          </Button>
        }
      />
      <ErrorAlert message={error} />
      {lastUpdated && (
        <p className="mb-4 text-xs text-muted-foreground">
          Updated {lastUpdated.toLocaleTimeString()} · refreshes on focus and
          every 60s
        </p>
      )}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard label="Students" value={overview?.students ?? 0} />
        <StatCard label="Tests" value={overview?.tests ?? 0} />
        <StatCard
          label="Attempts"
          value={overview?.attempts ?? 0}
          hint={`${overview?.results ?? 0} completed`}
        />
        <StatCard label="Subjects" value={subjectTotal} />
      </div>

      <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          label="Average score"
          value={`${overview?.average_marks_percentage ?? 0}%`}
        />
        <StatCard
          label="Average accuracy"
          value={`${overview?.average_accuracy ?? 0}%`}
        />
        <StatCard
          label="Average time / test"
          value={`${overview?.average_time_seconds ?? 0}s`}
        />
        <StatCard label="Results" value={overview?.results ?? 0} />
      </div>

      <div className="mt-6 grid gap-4 lg:grid-cols-2">
        <div className="rounded-xl border bg-card p-5 shadow-sm">
          <h2 className="mb-1 font-semibold">Accuracy by exam</h2>
          <p className="mb-4 text-xs text-muted-foreground">
            Average accuracy across completed attempts.
          </p>
          {examData.length === 0 ? (
            <p className="py-16 text-center text-sm text-muted-foreground">
              No completed attempts yet.
            </p>
          ) : (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={examData} margin={{ left: -20, right: 10 }}>
                  <CartesianGrid strokeDasharray="3 3" opacity={0.3} />
                  <XAxis dataKey="name" fontSize={12} />
                  <YAxis domain={[0, 100]} fontSize={12} unit="%" />
                  <Tooltip />
                  <Bar dataKey="accuracy" name="Accuracy" fill="#2563eb" unit="%" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div>
          <div className="mb-3 flex items-center justify-between">
            <h2 className="font-semibold">Recent results</h2>
            <Link
              href="/results"
              className="text-sm font-medium text-primary hover:underline"
            >
              View all
            </Link>
          </div>
          {overview && overview.recent_results.length > 0 ? (
            <DataTable headers={["Student", "Test", "Score", "Accuracy"]}>
              {overview.recent_results.map((item) => (
                <tr key={item.result_id} className="hover:bg-muted/40">
                  <td className="px-4 py-3">
                    <p className="font-medium">{item.student_name || "—"}</p>
                    <p className="text-xs text-muted-foreground">
                      {item.exam_name || "—"}
                    </p>
                  </td>
                  <td className="px-4 py-3 text-muted-foreground">
                    {item.test_title}
                  </td>
                  <td className="px-4 py-3">
                    {item.marks_obtained} / {item.total_marks}
                    <span className="ml-1 text-xs text-muted-foreground">
                      ({item.marks_percentage}%)
                    </span>
                  </td>
                  <td className="px-4 py-3">{item.accuracy}%</td>
                </tr>
              ))}
            </DataTable>
          ) : (
            <div className="rounded-xl border bg-card p-8 text-center text-sm text-muted-foreground">
              No results yet.
            </div>
          )}
        </div>
      </div>

      <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { href: "/admin/exams", label: "Manage exams", icon: GraduationCap },
          { href: "/admin/subjects", label: "Manage subjects", icon: BookOpen },
          { href: "/admin/topics", label: "Manage topics", icon: ListTree },
          { href: "/admin/users", label: "Manage users", icon: Users },
        ].map((item) => {
          const Icon = item.icon;
          return (
            <Link
              key={item.href}
              href={item.href}
              className="group rounded-xl border bg-card p-5 shadow-sm transition hover:border-primary/40 hover:shadow"
            >
              <div className="flex items-center justify-between">
                <span className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary/10 text-primary">
                  <Icon className="h-5 w-5" />
                </span>
                <ArrowRight className="h-4 w-4 text-muted-foreground transition group-hover:translate-x-0.5 group-hover:text-primary" />
              </div>
              <p className="mt-3 font-medium">{item.label}</p>
            </Link>
          );
        })}
      </div>
    </div>
  );
}
