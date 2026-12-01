"use client";

export const dynamic = "force-dynamic";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { apiFetch, apiFetchPage } from "@/lib/api";
import { StudentHeader } from "@/components/student-header";
import { Pagination } from "@/components/admin/ui";
import { Badge, EmptyState, ErrorAlert, Spinner } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  TEST_TYPE_LABELS,
  formatDuration,
  type Attempt,
  type TestSummary,
} from "@/lib/assessment";

export default function TestsPage() {
  const router = useRouter();
  const [tests, setTests] = useState<TestSummary[]>([]);
  const [total, setTotal] = useState(0);
  const [skip, setSkip] = useState(0);
  const [limit, setLimit] = useState(10);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [startingId, setStartingId] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const page = await apiFetchPage<TestSummary>(
        `/api/v1/tests?skip=${skip}&limit=${limit}`
      );
      setTests(page.items);
      setTotal(page.total);
      setError("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load tests");
    } finally {
      setLoading(false);
    }
  }, [skip, limit]);

  useEffect(() => {
    void load();
  }, [load]);

  async function start(test: TestSummary) {
    setStartingId(test.id);
    setError("");
    try {
      const attempt = await apiFetch<Attempt>(`/api/v1/attempts?test_id=${test.id}`, {
        method: "POST",
      });
      router.push(`/attempts/${attempt.id}`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to start the test");
      setStartingId(null);
    }
  }

  return (
    <div className="min-h-screen bg-muted/30">
      <StudentHeader />
      <main className="mx-auto max-w-5xl px-4 py-8">
        <div className="mb-6">
          <h1 className="text-2xl font-bold tracking-tight">Available tests</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Start a mock test. The server controls the timer and autosaves your answers.
          </p>
        </div>
        <ErrorAlert message={error} />

        {loading ? (
          <div className="flex justify-center py-16 text-muted-foreground">
            <Spinner className="mr-2" /> Loading tests…
          </div>
        ) : total === 0 ? (
          <EmptyState
            title="No tests available"
            description="Published tests will appear here once an administrator creates them."
          />
        ) : (
          <div className="space-y-3">
            {tests.map((test) => (
              <div
                key={test.id}
                className="flex flex-col gap-4 rounded-xl border bg-card p-5 shadow-sm sm:flex-row sm:items-center"
              >
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <h2 className="font-semibold">{test.title}</h2>
                    <Badge variant="secondary">
                      {TEST_TYPE_LABELS[test.test_type] ?? test.test_type}
                    </Badge>
                  </div>
                  {test.description && (
                    <p className="mt-1 line-clamp-2 text-sm text-muted-foreground">
                      {test.description}
                    </p>
                  )}
                  <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted-foreground">
                    <span>{test.question_count} questions</span>
                    <span>{test.total_marks} marks</span>
                    <span>Duration {formatDuration(test.duration_minutes * 60)}</span>
                    <span>
                      +{test.marks_per_correct} / −{test.negative_marks} per answer
                    </span>
                  </div>
                </div>
                <Button
                  onClick={() => start(test)}
                  disabled={startingId === test.id}
                >
                  {startingId === test.id ? "Starting…" : "Start test"}
                </Button>
              </div>
            ))}
          </div>
        )}
        {!loading && (
          <Pagination
            skip={skip}
            limit={limit}
            total={total}
            itemLabel="tests"
            pageSizes={[10, 25, 50]}
            onSkipChange={setSkip}
            onLimitChange={setLimit}
          />
        )}
      </main>
    </div>
  );
}
