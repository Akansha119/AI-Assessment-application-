"use client";

export const dynamic = "force-dynamic";

import { useCallback, useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { apiFetch } from "@/lib/api";
import { StudentHeader } from "@/components/student-header";
import { StatCard } from "@/components/admin/ui";
import { Badge, ErrorAlert, Spinner } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import {
  formatDuration,
  type AnalyticsItem,
  type ResultAnalytics,
  type ResultDetail,
} from "@/lib/assessment";

export default function ResultDetailPage() {
  const params = useParams();
  const resultId = String(params.id);
  const [result, setResult] = useState<ResultDetail | null>(null);
  const [analytics, setAnalytics] = useState<ResultAnalytics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [detail, breakdown] = await Promise.all([
        apiFetch<ResultDetail>(`/api/v1/results/${resultId}`),
        apiFetch<ResultAnalytics>(`/api/v1/results/${resultId}/analytics`),
      ]);
      setResult(detail);
      setAnalytics(breakdown);
      setError("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load the result");
    } finally {
      setLoading(false);
    }
  }, [resultId]);

  useEffect(() => {
    void load();
  }, [load]);

  if (loading) {
    return (
      <div className="min-h-screen bg-muted/30">
        <StudentHeader />
        <div className="flex justify-center py-24 text-muted-foreground">
          <Spinner className="mr-2" /> Loading result…
        </div>
      </div>
    );
  }

  if (!result) {
    return (
      <div className="min-h-screen bg-muted/30">
        <StudentHeader />
        <main className="mx-auto max-w-3xl px-4 py-10">
          <ErrorAlert message={error || "Result not found"} />
          <Link href="/results" className="mt-4 inline-block text-sm text-primary underline">
            Back to results
          </Link>
        </main>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-muted/30">
      <StudentHeader />
      <main className="mx-auto max-w-5xl px-4 py-8">
        <div className="mb-6 flex flex-wrap items-start justify-between gap-3">
          <div>
            <h1 className="text-2xl font-bold tracking-tight">{result.test_title}</h1>
            <p className="mt-1 text-sm text-muted-foreground">
              Submitted{" "}
              {result.submitted_at ? new Date(result.submitted_at).toLocaleString() : "—"} ·
              time taken {formatDuration(result.time_taken_seconds)}
            </p>
          </div>
          <Link href="/results">
            <Button variant="outline">All results</Button>
          </Link>
        </div>
        <ErrorAlert message={error} />

        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <StatCard
            label="Marks"
            value={`${result.marks_obtained} / ${result.total_marks}`}
            hint={`${result.marks_percentage}% of total`}
          />
          <StatCard
            label="Accuracy"
            value={`${result.accuracy}%`}
            hint={`${result.correct_count} correct · ${result.incorrect_count} wrong`}
          />
          <StatCard
            label="Unanswered"
            value={result.unanswered_count}
            hint={`${result.correct_count + result.incorrect_count + result.unanswered_count} questions`}
          />
          <StatCard
            label="Avg. time / answer"
            value={`${result.avg_response_time_seconds}s`}
            hint="answered questions only"
          />
        </div>

        {analytics && (
          <div className="mt-8 grid gap-4 lg:grid-cols-3">
            <Breakdown title="By subject" items={analytics.by_subject} />
            <Breakdown title="By topic" items={analytics.by_topic} />
            <Breakdown title="By difficulty" items={analytics.by_difficulty} />
          </div>
        )}

        <div className="mt-8">
          <h2 className="mb-3 text-lg font-semibold">Question review</h2>
          <div className="space-y-3">
            {result.questions.map((question) => (
              <div key={question.question_version_id} className="rounded-xl border bg-card p-5 shadow-sm">
                <div className="mb-2 flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
                  <span>Q{question.display_order}</span>
                  <Badge variant="secondary">{question.difficulty}</Badge>
                  <span>{question.marks_awarded} marks</span>
                  {question.is_correct === true && (
                    <Badge variant="default">Correct</Badge>
                  )}
                  {question.is_correct === false && (
                    <Badge variant="destructive">Incorrect</Badge>
                  )}
                  {question.is_correct === null && (
                    <Badge variant="outline">Unanswered</Badge>
                  )}
                </div>
                <p className="mb-3 whitespace-pre-wrap font-medium">{question.question_text}</p>
                <div className="space-y-1.5">
                  {question.options.map((option) => {
                    const selected = question.selected_option_ids.includes(option.option_id);
                    const correct = option.is_correct;
                    return (
                      <div
                        key={option.option_id}
                        className={cn(
                          "flex items-start gap-3 rounded-md border p-2.5 text-sm",
                          correct && "border-emerald-500/60 bg-emerald-500/10",
                          selected && !correct && "border-destructive/60 bg-destructive/10",
                          !correct && !selected && "border-input"
                        )}
                      >
                        <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full border text-xs font-semibold">
                          {option.option_id}
                        </span>
                        <span className="flex-1 pt-0.5">{option.option_text}</span>
                        <span className="text-xs text-muted-foreground">
                          {correct ? "correct" : selected ? "your answer" : ""}
                        </span>
                      </div>
                    );
                  })}
                </div>
                {question.explanation && (
                  <p className="mt-3 rounded-md bg-muted/60 p-3 text-sm">
                    <span className="font-medium">Explanation: </span>
                    {question.explanation}
                  </p>
                )}
              </div>
            ))}
          </div>
        </div>
      </main>
    </div>
  );
}

function Breakdown({ title, items }: { title: string; items: AnalyticsItem[] }) {
  return (
    <div className="rounded-xl border bg-card p-4 shadow-sm">
      <h3 className="mb-2 text-sm font-semibold">{title}</h3>
      {items.length === 0 ? (
        <p className="text-xs text-muted-foreground">No data</p>
      ) : (
        <table className="w-full text-xs">
          <thead>
            <tr className="text-muted-foreground">
              <th className="py-1 text-left font-medium">Name</th>
              <th className="py-1 text-right font-medium">Correct</th>
              <th className="py-1 text-right font-medium">Acc.</th>
            </tr>
          </thead>
          <tbody>
            {items.map((item) => (
              <tr key={item.name} className="border-t">
                <td className="py-1.5">{item.name}</td>
                <td className="py-1.5 text-right">
                  {item.correct}/{item.total}
                </td>
                <td className="py-1.5 text-right font-medium">{item.accuracy}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
