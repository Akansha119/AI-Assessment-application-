"use client";

export const dynamic = "force-dynamic";

import { useCallback, useEffect, useRef, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import { apiFetch } from "@/lib/api";
import { StudentHeader } from "@/components/student-header";
import { Badge, ErrorAlert, Spinner } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import { formatDuration, type Attempt, type AttemptQuestion } from "@/lib/assessment";

interface AnswerSaved {
  question_version_id: string;
  selected_option_ids: string[];
  is_marked_for_review: boolean;
  time_spent_seconds: number;
}

export default function AttemptPage() {
  const params = useParams();
  const router = useRouter();
  const attemptId = String(params.id);
  const [attempt, setAttempt] = useState<Attempt | null>(null);
  const [index, setIndex] = useState(0);
  const [secondsLeft, setSecondsLeft] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [saving, setSaving] = useState(false);

  const deadlineRef = useRef(0);
  const lastSaveRef = useRef(Date.now());
  const submittingRef = useRef(false);
  const submitRef = useRef<(auto?: boolean) => void>(() => undefined);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const data = await apiFetch<Attempt>(`/api/v1/attempts/${attemptId}`);
      setAttempt(data);
      setSecondsLeft(data.remaining_seconds);
      deadlineRef.current = Date.now() + data.remaining_seconds * 1000;
      lastSaveRef.current = Date.now();
      setError("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load the attempt");
    } finally {
      setLoading(false);
    }
  }, [attemptId]);

  useEffect(() => {
    void load();
  }, [load]);

  const submitAttempt = useCallback(
    async (auto = false) => {
      if (!attempt || submittingRef.current) return;
      if (!auto && !window.confirm("Submit the test now? You cannot change answers afterwards.")) {
        return;
      }
      submittingRef.current = true;
      setSubmitting(true);
      try {
        const result = await apiFetch<{ id: string }>(
          `/api/v1/attempts/${attempt.id}/submit`,
          { method: "POST" }
        );
        router.push(`/results/${result.id}`);
      } catch (e) {
        setError(e instanceof Error ? e.message : "Submission failed");
        await load();
      } finally {
        submittingRef.current = false;
        setSubmitting(false);
      }
    },
    [attempt, load, router]
  );

  useEffect(() => {
    submitRef.current = submitAttempt;
  }, [submitAttempt]);

  const attemptKey = attempt?.id;
  const attemptStatus = attempt?.status;

  useEffect(() => {
    if (!attemptKey || attemptStatus !== "in_progress") return;
    const tick = () => {
      const left = Math.max(
        0,
        Math.round((deadlineRef.current - Date.now()) / 1000)
      );
      setSecondsLeft(left);
      if (left <= 0) {
        submitRef.current(true);
      }
    };
    tick();
    const timer = setInterval(tick, 1000);
    return () => clearInterval(timer);
  }, [attemptKey, attemptStatus]);

  const current = attempt?.questions[index];

  function applyAnswer(saved: AnswerSaved) {
    setAttempt((prev) => {
      if (!prev) return prev;
      return {
        ...prev,
        questions: prev.questions.map((question) =>
          question.question_version_id === saved.question_version_id
            ? {
                ...question,
                selected_option_ids: saved.selected_option_ids,
                is_marked_for_review: saved.is_marked_for_review,
                time_spent_seconds: saved.time_spent_seconds,
              }
            : question
        ),
      };
    });
  }

  async function save(
    question: AttemptQuestion,
    selected: string[],
    flag?: boolean
  ) {
    if (!attempt) return;
    const delta = Math.min(
      3600,
      Math.max(0, Math.round((Date.now() - lastSaveRef.current) / 1000))
    );
    lastSaveRef.current = Date.now();
    setSaving(true);
    try {
      const saved = await apiFetch<AnswerSaved>(
        `/api/v1/attempts/${attempt.id}/answers`,
        {
          method: "POST",
          body: JSON.stringify({
            question_version_id: question.question_version_id,
            selected_option_ids: selected,
            time_spent_seconds: delta,
            is_marked_for_review: flag,
          }),
        }
      );
      applyAnswer(saved);
      setError("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not save the answer");
      await load();
    } finally {
      setSaving(false);
    }
  }

  function choose(optionId: string) {
    if (!current || attempt?.status !== "in_progress") return;
    const multi = current.question_type === "mcq_multi";
    const selected = multi
      ? current.selected_option_ids.includes(optionId)
        ? current.selected_option_ids.filter((id) => id !== optionId)
        : [...current.selected_option_ids, optionId]
      : [optionId];
    void save(current, selected);
  }

  async function toggleFlag() {
    if (!current) return;
    await save(current, current.selected_option_ids, !current.is_marked_for_review);
  }

  async function go(next: number) {
    if (!attempt || !current) return;
    if (current.selected_option_ids.length > 0) {
      await save(current, current.selected_option_ids);
    } else {
      lastSaveRef.current = Date.now();
    }
    setIndex(Math.min(attempt.questions.length - 1, Math.max(0, next)));
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-muted/30">
        <StudentHeader />
        <div className="flex justify-center py-24 text-muted-foreground">
          <Spinner className="mr-2" /> Loading attempt…
        </div>
      </div>
    );
  }

  if (!attempt) {
    return (
      <div className="min-h-screen bg-muted/30">
        <StudentHeader />
        <main className="mx-auto max-w-3xl px-4 py-10">
          <ErrorAlert message={error || "Attempt not found"} />
          <Link href="/tests" className="mt-4 inline-block text-sm text-primary underline">
            Back to tests
          </Link>
        </main>
      </div>
    );
  }

  if (attempt.status !== "in_progress") {
    return (
      <div className="min-h-screen bg-muted/30">
        <StudentHeader />
        <main className="mx-auto max-w-3xl px-4 py-10">
          <div className="rounded-xl border bg-card p-8 text-center shadow-sm">
            <h1 className="text-xl font-semibold">{attempt.test_title}</h1>
            <p className="mt-2 text-sm text-muted-foreground">
              This attempt is {attempt.status.replace("_", " ")}.
            </p>
            {attempt.result ? (
              <Link href={`/results/${attempt.result.id}`} className="mt-5 inline-block">
                <Button>View result</Button>
              </Link>
            ) : (
              <Link href="/tests" className="mt-5 inline-block">
                <Button variant="outline">Back to tests</Button>
              </Link>
            )}
          </div>
        </main>
      </div>
    );
  }

  const answeredCount = attempt.questions.filter(
    (question) => question.selected_option_ids.length > 0
  ).length;
  const flaggedCount = attempt.questions.filter(
    (question) => question.is_marked_for_review
  ).length;

  return (
    <div className="min-h-screen bg-muted/30">
      <StudentHeader />
      <main className="mx-auto max-w-6xl px-4 py-6">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-xl font-bold">{attempt.test_title}</h1>
            <p className="text-xs text-muted-foreground">
              {answeredCount}/{attempt.questions.length} answered · {flaggedCount} marked
              for review
              {saving && <span className="ml-2">saving…</span>}
            </p>
          </div>
          <div className="flex items-center gap-3">
            <span
              className={cn(
                "rounded-lg border px-3 py-2 font-mono text-lg font-semibold",
                secondsLeft <= 60 ? "border-destructive text-destructive" : ""
              )}
              aria-label="Time remaining"
            >
              {formatDuration(secondsLeft)}
            </span>
            <Button onClick={() => void submitAttempt(false)} disabled={submitting}>
              {submitting ? "Submitting…" : "Submit test"}
            </Button>
          </div>
        </div>
        <ErrorAlert message={error} />

        <div className="mt-4 grid gap-4 lg:grid-cols-[220px_1fr]">
          <aside className="h-fit rounded-xl border bg-card p-3 shadow-sm">
            <p className="mb-2 text-xs font-medium uppercase text-muted-foreground">
              Question palette
            </p>
            <div className="grid grid-cols-5 gap-2">
              {attempt.questions.map((question, position) => {
                const answered = question.selected_option_ids.length > 0;
                const flagged = question.is_marked_for_review;
                return (
                  <button
                    key={question.question_version_id}
                    type="button"
                    onClick={() => void go(position)}
                    className={cn(
                      "flex h-9 items-center justify-center rounded-md border text-sm font-medium",
                      position === index && "ring-2 ring-primary",
                      answered
                        ? "border-primary bg-primary/15"
                        : "border-input bg-background",
                      flagged && "border-amber-500 text-amber-600"
                    )}
                  >
                    {position + 1}
                  </button>
                );
              })}
            </div>
            <div className="mt-3 space-y-1 text-xs text-muted-foreground">
              <p>Answered: {answeredCount}</p>
              <p>Marked: {flaggedCount}</p>
              <p>Unanswered: {attempt.questions.length - answeredCount}</p>
            </div>
          </aside>

          {current && (
            <section className="rounded-xl border bg-card p-5 shadow-sm">
              <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2 text-xs text-muted-foreground">
                  <span>
                    Question {index + 1} of {attempt.questions.length}
                  </span>
                  <Badge variant="secondary">{current.difficulty}</Badge>
                  <span>{current.marks} marks</span>
                  {current.question_type === "mcq_multi" && (
                    <Badge variant="outline">Multiple answers</Badge>
                  )}
                </div>
                <Button
                  variant={current.is_marked_for_review ? "secondary" : "outline"}
                  size="sm"
                  onClick={() => void toggleFlag()}
                >
                  {current.is_marked_for_review ? "Unmark review" : "Mark for review"}
                </Button>
              </div>

              <p className="mb-4 whitespace-pre-wrap text-base font-medium">
                {current.question_text}
              </p>

              <div className="space-y-2">
                {current.options.map((option) => {
                  const selected = current.selected_option_ids.includes(option.option_id);
                  return (
                    <button
                      key={option.option_id}
                      type="button"
                      onClick={() => choose(option.option_id)}
                      className={cn(
                        "flex w-full items-start gap-3 rounded-lg border p-3 text-left text-sm transition",
                        selected
                          ? "border-primary bg-primary/10"
                          : "border-input hover:bg-accent"
                      )}
                    >
                      <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full border text-xs font-semibold">
                        {option.option_id}
                      </span>
                      <span className="pt-0.5">{option.option_text}</span>
                    </button>
                  );
                })}
              </div>

              <div className="mt-5 flex items-center justify-between border-t pt-4">
                <Button
                  variant="outline"
                  onClick={() => void go(index - 1)}
                  disabled={index === 0}
                >
                  Previous
                </Button>
                {index < attempt.questions.length - 1 ? (
                  <Button onClick={() => void go(index + 1)}>Next</Button>
                ) : (
                  <Button onClick={() => void submitAttempt(false)} disabled={submitting}>
                    Submit test
                  </Button>
                )}
              </div>
            </section>
          )}
        </div>
      </main>
    </div>
  );
}
