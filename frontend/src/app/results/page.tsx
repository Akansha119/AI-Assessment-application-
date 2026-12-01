"use client";

export const dynamic = "force-dynamic";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { apiFetchPage } from "@/lib/api";
import { StudentHeader } from "@/components/student-header";
import { Pagination } from "@/components/admin/ui";
import { Badge, EmptyState, ErrorAlert, Spinner } from "@/components/ui/badge";
import { formatDuration, type ResultSummary } from "@/lib/assessment";

export default function ResultsPage() {
  const [results, setResults] = useState<ResultSummary[]>([]);
  const [total, setTotal] = useState(0);
  const [skip, setSkip] = useState(0);
  const [limit, setLimit] = useState(10);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const page = await apiFetchPage<ResultSummary>(
        `/api/v1/results?skip=${skip}&limit=${limit}`
      );
      setResults(page.items);
      setTotal(page.total);
      setError("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load results");
    } finally {
      setLoading(false);
    }
  }, [skip, limit]);

  useEffect(() => {
    void load();
  }, [load]);

  return (
    <div className="min-h-screen bg-muted/30">
      <StudentHeader />
      <main className="mx-auto max-w-5xl px-4 py-8">
        <div className="mb-6">
          <h1 className="text-2xl font-bold tracking-tight">Your results</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Review scores, accuracy and question-level explanations for past attempts.
          </p>
        </div>
        <ErrorAlert message={error} />

        {loading ? (
          <div className="flex justify-center py-16 text-muted-foreground">
            <Spinner className="mr-2" /> Loading results…
          </div>
        ) : total === 0 ? (
          <EmptyState
            title="No results yet"
            description="Complete a test to see your score and analytics."
          />
        ) : (
          <div className="space-y-3">
            {results.map((result) => (
              <Link
                key={result.id}
                href={`/results/${result.id}`}
                className="flex flex-col gap-3 rounded-xl border bg-card p-5 shadow-sm transition hover:border-primary/40 sm:flex-row sm:items-center"
              >
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <h2 className="font-semibold">{result.test_title}</h2>
                    <Badge variant={result.status === "submitted" ? "default" : "secondary"}>
                      {result.status}
                    </Badge>
                  </div>
                  <p className="mt-1 text-xs text-muted-foreground">
                    {result.submitted_at
                      ? new Date(result.submitted_at).toLocaleString()
                      : "—"}{" "}
                    · {formatDuration(result.time_taken_seconds)} taken
                  </p>
                </div>
                <div className="grid grid-cols-4 gap-4 text-center text-xs">
                  <div>
                    <p className="text-lg font-semibold">{result.marks_obtained}</p>
                    <p className="text-muted-foreground">of {result.total_marks}</p>
                  </div>
                  <div>
                    <p className="text-lg font-semibold">{result.accuracy}%</p>
                    <p className="text-muted-foreground">accuracy</p>
                  </div>
                  <div>
                    <p className="text-lg font-semibold text-emerald-600">
                      {result.correct_count}
                    </p>
                    <p className="text-muted-foreground">correct</p>
                  </div>
                  <div>
                    <p className="text-lg font-semibold text-destructive">
                      {result.incorrect_count}
                    </p>
                    <p className="text-muted-foreground">wrong</p>
                  </div>
                </div>
              </Link>
            ))}
          </div>
        )}
        {!loading && (
          <Pagination
            skip={skip}
            limit={limit}
            total={total}
            itemLabel="results"
            pageSizes={[10, 25, 50]}
            onSkipChange={setSkip}
            onLimitChange={setLimit}
          />
        )}
      </main>
    </div>
  );
}
