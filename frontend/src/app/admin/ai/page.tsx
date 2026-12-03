"use client";

export const dynamic = "force-dynamic";

import { useCallback, useEffect, useState } from "react";
import { apiFetch, apiFetchPage } from "@/lib/api";
import {
  PageHeader,
  DataTable,
  FormField,
  StatCard,
} from "@/components/admin/ui";
import { Badge, EmptyState, ErrorAlert, Spinner } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import type { AIUsage, GenerationJob } from "@/lib/ai";

interface Ref {
  id: string;
  name: string;
}

interface SourceRef {
  id: string;
  title: string;
}

const DIFFICULTIES = ["easy", "medium", "hard"];

export default function AdminAIPage() {
  const [exams, setExams] = useState<Ref[]>([]);
  const [subjects, setSubjects] = useState<Ref[]>([]);
  const [topics, setTopics] = useState<Ref[]>([]);
  const [sources, setSources] = useState<SourceRef[]>([]);
  const [jobs, setJobs] = useState<GenerationJob[]>([]);
  const [usage, setUsage] = useState<AIUsage | null>(null);

  const [examId, setExamId] = useState("");
  const [subjectId, setSubjectId] = useState("");
  const [topicId, setTopicId] = useState("");
  const [count, setCount] = useState(5);
  const [difficulty, setDifficulty] = useState("medium");
  const [instructions, setInstructions] = useState("");
  const [sourceIds, setSourceIds] = useState<string[]>([]);

  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<GenerationJob | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [examPage, subjectPage, sourcePage, jobPage, usageData] =
        await Promise.all([
          apiFetchPage<Ref>("/api/v1/exams?limit=100"),
          apiFetchPage<Ref>("/api/v1/subjects?limit=100"),
          apiFetchPage<SourceRef>("/api/v1/sources?limit=100"),
          apiFetchPage<GenerationJob>("/api/v1/ai/generation-jobs?limit=20"),
          apiFetch<AIUsage>("/api/v1/ai/usage"),
        ]);
      setExams(examPage.items);
      setSubjects(subjectPage.items);
      setSources(sourcePage.items);
      setJobs(jobPage.items);
      setUsage(usageData);
      setError("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load AI console");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    if (!subjectId) {
      setTopics([]);
      setTopicId("");
      return;
    }
    apiFetchPage<Ref>(`/api/v1/topics?subject_id=${subjectId}&limit=100`)
      .then((page) => setTopics(page.items))
      .catch(() => setTopics([]));
  }, [subjectId]);

  async function generate(event: React.FormEvent) {
    event.preventDefault();
    if (!examId || !subjectId) {
      setError("Choose an exam and subject first.");
      return;
    }
    setGenerating(true);
    setError("");
    setResult(null);
    try {
      const job = await apiFetch<GenerationJob>("/api/v1/ai/generate-questions", {
        method: "POST",
        body: JSON.stringify({
          exam_id: examId,
          subject_id: subjectId,
          topic_id: topicId || null,
          count,
          difficulty,
          instructions: instructions.trim() || null,
          source_ids: sourceIds.length ? sourceIds : null,
        }),
      });
      setResult(job);
      if (job.status === "failed") {
        setError(job.error || "Generation did not produce any drafts.");
      }
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Generation failed");
    } finally {
      setGenerating(false);
    }
  }

  return (
    <div>
      <PageHeader
        title="AI question generation"
        description="Generate source-grounded draft questions. Drafts must still pass review and publication before appearing in tests."
      />
      <ErrorAlert message={error} />

      {usage && (
        <div className="mb-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <StatCard label="Generation jobs" value={usage.generation_jobs} />
          <StatCard label="Completed jobs" value={usage.jobs_completed} />
          <StatCard label="Drafts generated" value={usage.drafts_generated} />
          <StatCard label="Tutor messages" value={usage.messages} />
        </div>
      )}

      <div className="grid gap-6 xl:grid-cols-5">
        <form
          onSubmit={generate}
          className="space-y-4 rounded-xl border bg-card p-5 shadow-sm xl:col-span-2"
        >
          <h2 className="font-semibold">New generation job</h2>
          <FormField label="Exam" htmlFor="ai-exam">
            <Select
              id="ai-exam"
              value={examId}
              onChange={(event) => setExamId(event.target.value)}
            >
              <option value="">Select exam</option>
              {exams.map((exam) => (
                <option key={exam.id} value={exam.id}>
                  {exam.name}
                </option>
              ))}
            </Select>
          </FormField>
          <FormField label="Subject" htmlFor="ai-subject">
            <Select
              id="ai-subject"
              value={subjectId}
              onChange={(event) => setSubjectId(event.target.value)}
            >
              <option value="">Select subject</option>
              {subjects.map((subject) => (
                <option key={subject.id} value={subject.id}>
                  {subject.name}
                </option>
              ))}
            </Select>
          </FormField>
          <FormField label="Topic (optional)" htmlFor="ai-topic">
            <Select
              id="ai-topic"
              value={topicId}
              onChange={(event) => setTopicId(event.target.value)}
              disabled={!subjectId}
            >
              <option value="">All topics</option>
              {topics.map((topic) => (
                <option key={topic.id} value={topic.id}>
                  {topic.name}
                </option>
              ))}
            </Select>
          </FormField>
          <div className="grid grid-cols-2 gap-3">
            <FormField label="Questions" htmlFor="ai-count">
              <Input
                id="ai-count"
                type="number"
                min={1}
                max={20}
                value={count}
                onChange={(event) => setCount(Number(event.target.value))}
              />
            </FormField>
            <FormField label="Difficulty" htmlFor="ai-difficulty">
              <Select
                id="ai-difficulty"
                value={difficulty}
                onChange={(event) => setDifficulty(event.target.value)}
              >
                {DIFFICULTIES.map((value) => (
                  <option key={value} value={value}>
                    {value}
                  </option>
                ))}
              </Select>
            </FormField>
          </div>
          <FormField
            label="Source filter (optional)"
            htmlFor="ai-sources"
            hint="Leave empty to search all indexed sources."
          >
            <select
              id="ai-sources"
              multiple
              value={sourceIds}
              onChange={(event) =>
                setSourceIds(
                  Array.from(event.target.selectedOptions, (option) => option.value)
                )
              }
              className="min-h-28 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
            >
              {sources.map((source) => (
                <option key={source.id} value={source.id}>
                  {source.title}
                </option>
              ))}
            </select>
          </FormField>
          <FormField label="Instructions (optional)" htmlFor="ai-instructions">
            <Textarea
              id="ai-instructions"
              value={instructions}
              onChange={(event) => setInstructions(event.target.value)}
              placeholder="Focus on numerical problems from chapter 3."
            />
          </FormField>
          <Button type="submit" disabled={generating}>
            {generating ? <Spinner /> : null}
            {generating ? "Generating…" : "Generate drafts"}
          </Button>
        </form>

        <div className="space-y-6 xl:col-span-3">
          {result && (
            <div className="rounded-xl border bg-card p-5 shadow-sm">
              <div className="flex flex-wrap items-center gap-2">
                <h2 className="font-semibold">Latest job</h2>
                <Badge
                  variant={result.status === "completed" ? "default" : "destructive"}
                >
                  {result.status}
                </Badge>
                <span className="text-sm text-muted-foreground">
                  {result.count_generated}/{result.count_requested} drafts
                </span>
              </div>
              {result.error && (
                <p className="mt-2 text-sm text-muted-foreground">{result.error}</p>
              )}
              <div className="mt-4 space-y-3">
                {result.questions.map((question) => (
                  <div key={question.id} className="rounded-lg border p-3 text-sm">
                    <p className="font-medium">
                      {question.current_version?.question_text}
                    </p>
                    <div className="mt-2 flex flex-wrap gap-2 text-xs text-muted-foreground">
                      <Badge variant="secondary">{question.status}</Badge>
                      <span>{question.current_version?.difficulty}</span>
                      <span>
                        {question.current_version?.sources.length || 0} source citation(s)
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          <div>
            <h2 className="mb-3 font-semibold">Recent jobs</h2>
            {loading ? (
              <Spinner />
            ) : jobs.length === 0 ? (
              <EmptyState
                title="No generation jobs yet"
                description="Upload a source with indexed text, then generate drafts above."
              />
            ) : (
              <DataTable
                headers={["Created", "Status", "Drafts", "Provider", "Error"]}
              >
                {jobs.map((job) => (
                  <tr key={job.id}>
                    <td className="px-4 py-3">
                      {new Date(job.created_at).toLocaleString()}
                    </td>
                    <td className="px-4 py-3">
                      <Badge
                        variant={
                          job.status === "completed" ? "default" : "destructive"
                        }
                      >
                        {job.status}
                      </Badge>
                    </td>
                    <td className="px-4 py-3">
                      {job.count_generated}/{job.count_requested}
                    </td>
                    <td className="px-4 py-3">
                      {job.provider} · {job.model}
                    </td>
                    <td className="max-w-xs truncate px-4 py-3 text-muted-foreground">
                      {job.error || "—"}
                    </td>
                  </tr>
                ))}
              </DataTable>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
