"use client";

export const dynamic = "force-dynamic";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  apiFetch,
  getAccessToken,
  isAdminUser,
  removeAccessToken,
  type SessionUser,
} from "@/lib/api";
import type { StudentAnalytics } from "@/lib/analytics";
import { formatDuration } from "@/lib/assessment";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { EmptyState, Spinner } from "@/components/ui/badge";
import { StatCard } from "@/components/admin/ui";

function shortDate(value?: string | null) {
  if (!value) return "—";
  return new Date(value).toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
  });
}

export default function DashboardPage() {
  const [user, setUser] = useState<SessionUser | null>(null);
  const [analytics, setAnalytics] = useState<StudentAnalytics | null>(null);
  const [loading, setLoading] = useState(true);
  const router = useRouter();

  useEffect(() => {
    const token = getAccessToken();
    if (!token) {
      router.push("/login");
      return;
    }
    (async () => {
      try {
        const [me, stats] = await Promise.all([
          apiFetch<SessionUser>("/api/v1/auth/me"),
          apiFetch<StudentAnalytics>("/api/v1/analytics/me").catch(() => null),
        ]);
        setUser(me);
        setAnalytics(stats);
      } catch {
        removeAccessToken();
        router.push("/login");
      } finally {
        setLoading(false);
      }
    })();
  }, [router]);

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background text-muted-foreground">
        <Spinner className="mr-2" /> Loading dashboard…
      </div>
    );
  }

  if (!user) {
    return null;
  }

  const trend = (analytics?.trend || []).map((point, index) => ({
    name: shortDate(point.submitted_at) || `#${index + 1}`,
    marks: point.marks_percentage,
    accuracy: point.accuracy,
  }));
  const subjectData = (analytics?.by_subject || []).map((item) => ({
    name: item.name,
    accuracy: item.accuracy,
    total: item.total,
  }));
  const topicData = (analytics?.by_topic || [])
    .slice(0, 6)
    .map((item) => ({
      name: item.name,
      accuracy: item.accuracy,
      total: item.total,
    }));
  const difficultyData = (analytics?.by_difficulty || []).map((item) => ({
    name: item.name,
    accuracy: item.accuracy,
    total: item.total,
  }));
  const hasAttempts = (analytics?.tests_taken || 0) > 0;
  const testsTaken = analytics?.tests_taken ?? 0;

  return (
    <div className="min-h-screen bg-muted/30">
      <div className="mx-auto max-w-6xl px-4 py-8">
        <div className="mb-6 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h1 className="text-2xl font-bold tracking-tight">Dashboard</h1>
            <p className="text-sm text-muted-foreground">
              Welcome back, {user.display_alias || user.email}
            </p>
          </div>
          <div className="flex gap-2">
            {isAdminUser(user) && (
              <Button variant="outline" onClick={() => router.push("/admin")}>
                Open admin
              </Button>
            )}
            <Button
              onClick={() => {
                removeAccessToken();
                router.push("/login");
                router.refresh();
              }}
            >
              Sign out
            </Button>
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <StatCard
            label="Tests taken"
            value={testsTaken}
            hint={
              hasAttempts
                ? `${analytics?.correct_count} correct · ${analytics?.incorrect_count} wrong`
                : "No completed attempts yet"
            }
          />
          <StatCard
            label="Average score"
            value={`${analytics?.marks_percentage ?? 0}%`}
            hint={`${analytics?.marks_obtained ?? 0} / ${analytics?.total_marks ?? 0} marks`}
          />
          <StatCard
            label="Accuracy"
            value={`${analytics?.accuracy ?? 0}%`}
            hint={`${analytics?.unanswered_count ?? 0} unanswered`}
          />
          <StatCard
            label="Avg response time"
            value={`${analytics?.avg_response_time_seconds ?? 0}s`}
            hint={`${formatDuration(analytics?.total_time_seconds ?? 0)} total`}
          />
        </div>

        {!hasAttempts ? (
          <div className="mt-6">
            <EmptyState
              title="Your analytics will appear here"
              description="Complete a test to unlock marks, accuracy, topic strengths and trends. The demo account starts empty on the new database."
              action={
                <Link href="/tests">
                  <Button>Browse tests</Button>
                </Link>
              }
            />
          </div>
        ) : (
          <>
            <div className="mt-6 grid gap-4 lg:grid-cols-3">
              <Card className="lg:col-span-2">
                <CardHeader>
                  <CardTitle className="text-base">
                    Performance over time
                  </CardTitle>
                  <CardDescription>
                    Marks percentage and accuracy across your attempts.
                  </CardDescription>
                </CardHeader>
                <CardContent className="h-72">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart
                      data={trend}
                      margin={{ left: -20, right: 10, top: 10 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" opacity={0.3} />
                      <XAxis dataKey="name" fontSize={12} />
                      <YAxis domain={[0, 100]} fontSize={12} unit="%" />
                      <Tooltip />
                      <Legend />
                      <Line
                        type="monotone"
                        dataKey="marks"
                        name="Marks %"
                        stroke="#2563eb"
                        strokeWidth={2}
                      />
                      <Line
                        type="monotone"
                        dataKey="accuracy"
                        name="Accuracy %"
                        stroke="#16a34a"
                        strokeWidth={2}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle className="text-base">Insights</CardTitle>
                  <CardDescription>What to focus on next.</CardDescription>
                </CardHeader>
                <CardContent className="space-y-3 text-sm">
                  <div>
                    <p className="text-muted-foreground">Strongest topic</p>
                    <p className="font-medium">
                      {analytics?.strongest_topic || "Not enough data"}
                    </p>
                  </div>
                  <div>
                    <p className="text-muted-foreground">Weakest topic</p>
                    <p className="font-medium">
                      {analytics?.weakest_topic || "Not enough data"}
                    </p>
                  </div>
                  <div>
                    <p className="text-muted-foreground">Repeated mistakes</p>
                    <p className="font-medium">
                      {analytics?.repeated_mistakes ?? 0} question
                      {(analytics?.repeated_mistakes ?? 0) === 1 ? "" : "s"}{" "}
                      missed more than once
                    </p>
                  </div>
                </CardContent>
              </Card>
            </div>

            <div className="mt-6 grid gap-4 lg:grid-cols-2">
              <Card>
                <CardHeader>
                  <CardTitle className="text-base">
                    Accuracy by subject
                  </CardTitle>
                </CardHeader>
                <CardContent className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={subjectData}
                      margin={{ left: -20, right: 10 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" opacity={0.3} />
                      <XAxis dataKey="name" fontSize={12} />
                      <YAxis domain={[0, 100]} fontSize={12} unit="%" />
                      <Tooltip />
                      <Bar
                        dataKey="accuracy"
                        name="Accuracy"
                        fill="#2563eb"
                        unit="%"
                      />
                    </BarChart>
                  </ResponsiveContainer>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle className="text-base">Accuracy by topic</CardTitle>
                </CardHeader>
                <CardContent className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={topicData}
                      margin={{ left: -20, right: 10 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" opacity={0.3} />
                      <XAxis dataKey="name" fontSize={12} />
                      <YAxis domain={[0, 100]} fontSize={12} unit="%" />
                      <Tooltip />
                      <Bar
                        dataKey="accuracy"
                        name="Accuracy"
                        fill="#16a34a"
                        unit="%"
                      />
                    </BarChart>
                  </ResponsiveContainer>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle className="text-base">
                    Accuracy by difficulty
                  </CardTitle>
                </CardHeader>
                <CardContent className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={difficultyData}
                      margin={{ left: -20, right: 10 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" opacity={0.3} />
                      <XAxis dataKey="name" fontSize={12} />
                      <YAxis domain={[0, 100]} fontSize={12} unit="%" />
                      <Tooltip />
                      <Bar
                        dataKey="accuracy"
                        name="Accuracy"
                        fill="#f59e0b"
                        unit="%"
                      />
                    </BarChart>
                  </ResponsiveContainer>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle className="text-base">Jump back in</CardTitle>
                </CardHeader>
                <CardContent className="grid gap-3 sm:grid-cols-2">
                  <Link
                    href="/tests"
                    className="rounded-lg border p-4 transition hover:border-primary/40"
                  >
                    <p className="font-medium">Tests</p>
                    <p className="text-xs text-muted-foreground">
                      Attempt mock and topic-wise tests.
                    </p>
                  </Link>
                  <Link
                    href="/results"
                    className="rounded-lg border p-4 transition hover:border-primary/40"
                  >
                    <p className="font-medium">Results</p>
                    <p className="text-xs text-muted-foreground">
                      Review scores and explanations.
                    </p>
                  </Link>
                </CardContent>
              </Card>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
