"use client";

export const dynamic = "force-dynamic";

import { useCallback, useEffect, useState } from "react";
import { apiFetch, apiFetchPage } from "@/lib/api";
import { PageHeader, FormField, Pagination } from "@/components/admin/ui";
import { Badge, EmptyState, ErrorAlert, Spinner } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import {
  TEST_TYPE_LABELS,
  type TestDetail,
  type TestSummary,
} from "@/lib/assessment";

interface Exam {
  id: string;
  name: string;
}

interface Subject {
  id: string;
  name: string;
}

export default function AdminTestsPage() {
  const [tests, setTests] = useState<TestSummary[]>([]);
  const [total, setTotal] = useState(0);
  const [skip, setSkip] = useState(0);
  const [limit, setLimit] = useState(25);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [formError, setFormError] = useState("");
  const [saving, setSaving] = useState(false);
  const [busyId, setBusyId] = useState<string | null>(null);

  const [exams, setExams] = useState<Exam[]>([]);
  const [subjects, setSubjects] = useState<Subject[]>([]);

  const [examId, setExamId] = useState("");
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [testType, setTestType] = useState("custom_practice");
  const [subjectId, setSubjectId] = useState("");
  const [duration, setDuration] = useState("30");
  const [marksPerCorrect, setMarksPerCorrect] = useState("1");
  const [negativeMarks, setNegativeMarks] = useState("0");
  const [count, setCount] = useState("10");
  const [difficulty, setDifficulty] = useState("");
  const [randomizeQuestions, setRandomizeQuestions] = useState(false);
  const [randomizeOptions, setRandomizeOptions] = useState(false);

  const [selected, setSelected] = useState<TestDetail | null>(null);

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

  useEffect(() => {
    (async () => {
      try {
        const [examPage, subjectPage] = await Promise.all([
          apiFetchPage<Exam>("/api/v1/exams?limit=100"),
          apiFetchPage<Subject>("/api/v1/subjects?limit=100"),
        ]);
        setExams(examPage.items);
        setSubjects(subjectPage.items);
        if (examPage.items[0]) setExamId((current) => current || examPage.items[0].id);
      } catch {
        // handled by list errors
      }
    })();
  }, []);

  async function createTest(event: React.FormEvent) {
    event.preventDefault();
    setFormError("");
    setSaving(true);
    try {
      const created = await apiFetch<TestSummary>("/api/v1/tests", {
        method: "POST",
        body: JSON.stringify({
          exam_id: examId,
          title: title.trim(),
          description: description.trim() || null,
          test_type: testType,
          subject_id: subjectId || null,
          duration_minutes: Number(duration),
          marks_per_correct: Number(marksPerCorrect),
          negative_marks: Number(negativeMarks),
          count: Number(count),
          difficulty: difficulty || null,
          randomize_questions: randomizeQuestions,
          randomize_options: randomizeOptions,
        }),
      });
      setTitle("");
      setDescription("");
      await load();
      await openDetail(created.id);
    } catch (e) {
      setFormError(e instanceof Error ? e.message : "Could not create the test");
    } finally {
      setSaving(false);
    }
  }

  async function openDetail(id: string) {
    try {
      const detail = await apiFetch<TestDetail>(`/api/v1/tests/${id}`);
      setSelected(detail);
    } catch (e) {
      setFormError(e instanceof Error ? e.message : "Could not load the test");
    }
  }

  async function act(id: string, action: "publish" | "retire") {
    setBusyId(id);
    setFormError("");
    try {
      await apiFetch(`/api/v1/tests/${id}/${action}`, { method: "POST" });
      await load();
      if (selected?.id === id) await openDetail(id);
    } catch (e) {
      setFormError(e instanceof Error ? e.message : `Could not ${action} the test`);
    } finally {
      setBusyId(null);
    }
  }

  return (
    <div>
      <PageHeader
        title="Tests"
        description="Assemble published questions into timed assessments and publish them to students."
      />
      <ErrorAlert message={error} />
      <ErrorAlert message={formError} />

      <div className="grid gap-6 lg:grid-cols-[380px_1fr]">
        <div className="h-fit rounded-xl border bg-card p-5 shadow-sm">
          <h2 className="mb-4 font-semibold">Create test</h2>
          <form onSubmit={createTest} className="space-y-4">
            <FormField label="Exam" htmlFor="test-exam">
              <Select
                id="test-exam"
                value={examId}
                onChange={(e) => setExamId(e.target.value)}
                required
              >
                {exams.map((exam) => (
                  <option key={exam.id} value={exam.id}>
                    {exam.name}
                  </option>
                ))}
              </Select>
            </FormField>
            <FormField label="Title" htmlFor="test-title">
              <Input
                id="test-title"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="Full-length mock #1"
                required
              />
            </FormField>
            <div className="grid grid-cols-2 gap-3">
              <FormField label="Type" htmlFor="test-type">
                <Select
                  id="test-type"
                  value={testType}
                  onChange={(e) => setTestType(e.target.value)}
                >
                  {Object.entries(TEST_TYPE_LABELS).map(([value, label]) => (
                    <option key={value} value={value}>
                      {label}
                    </option>
                  ))}
                </Select>
              </FormField>
              <FormField label="Subject (optional)" htmlFor="test-subject">
                <Select
                  id="test-subject"
                  value={subjectId}
                  onChange={(e) => setSubjectId(e.target.value)}
                >
                  <option value="">Any subject</option>
                  {subjects.map((subject) => (
                    <option key={subject.id} value={subject.id}>
                      {subject.name}
                    </option>
                  ))}
                </Select>
              </FormField>
            </div>
            <FormField label="Description" htmlFor="test-description">
              <Textarea
                id="test-description"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Optional instructions"
              />
            </FormField>
            <div className="grid grid-cols-2 gap-3">
              <FormField label="Duration (min)" htmlFor="test-duration">
                <Input
                  id="test-duration"
                  type="number"
                  min={1}
                  max={600}
                  value={duration}
                  onChange={(e) => setDuration(e.target.value)}
                />
              </FormField>
              <FormField label="Question count" htmlFor="test-count">
                <Input
                  id="test-count"
                  type="number"
                  min={1}
                  max={200}
                  value={count}
                  onChange={(e) => setCount(e.target.value)}
                />
              </FormField>
              <FormField label="Marks / correct" htmlFor="test-marks">
                <Input
                  id="test-marks"
                  type="number"
                  step="0.25"
                  min={0}
                  value={marksPerCorrect}
                  onChange={(e) => setMarksPerCorrect(e.target.value)}
                />
              </FormField>
              <FormField label="Negative / wrong" htmlFor="test-negative">
                <Input
                  id="test-negative"
                  type="number"
                  step="0.25"
                  min={0}
                  value={negativeMarks}
                  onChange={(e) => setNegativeMarks(e.target.value)}
                />
              </FormField>
            </div>
            <FormField
              label="Difficulty (optional)"
              htmlFor="test-difficulty"
              hint="Only published questions matching the filters are selected."
            >
              <Select
                id="test-difficulty"
                value={difficulty}
                onChange={(e) => setDifficulty(e.target.value)}
              >
                <option value="">Any difficulty</option>
                <option value="easy">Easy</option>
                <option value="medium">Medium</option>
                <option value="hard">Hard</option>
              </Select>
            </FormField>
            <div className="space-y-2 text-sm">
              <label className="flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={randomizeQuestions}
                  onChange={(e) => setRandomizeQuestions(e.target.checked)}
                />
                Randomize question order per attempt
              </label>
              <label className="flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={randomizeOptions}
                  onChange={(e) => setRandomizeOptions(e.target.checked)}
                />
                Randomize option order per attempt
              </label>
            </div>
            <Button type="submit" className="w-full" disabled={saving || !examId}>
              {saving ? "Creating…" : "Create draft test"}
            </Button>
          </form>
        </div>

        <div>
          {loading ? (
            <div className="flex justify-center py-16 text-muted-foreground">
              <Spinner className="mr-2" /> Loading tests…
            </div>
          ) : total === 0 ? (
            <EmptyState
              title="No tests yet"
              description="Create a draft test from published questions."
            />
          ) : (
            <div className="overflow-x-auto rounded-lg border bg-card">
              <table className="w-full text-sm">
                <thead className="bg-muted/50 text-left text-xs uppercase text-muted-foreground">
                  <tr>
                    <th className="px-4 py-2 font-medium">Title</th>
                    <th className="px-4 py-2 font-medium">Type</th>
                    <th className="px-4 py-2 font-medium">Questions</th>
                    <th className="px-4 py-2 font-medium">Marks</th>
                    <th className="px-4 py-2 font-medium">Status</th>
                    <th className="px-4 py-2" />
                  </tr>
                </thead>
                <tbody>
                  {tests.map((test) => (
                    <tr key={test.id} className="border-t hover:bg-muted/30">
                      <td className="px-4 py-3">
                        <button
                          type="button"
                          className="text-left font-medium hover:underline"
                          onClick={() => void openDetail(test.id)}
                        >
                          {test.title}
                        </button>
                      </td>
                      <td className="px-4 py-3 text-xs text-muted-foreground">
                        {TEST_TYPE_LABELS[test.test_type] ?? test.test_type}
                      </td>
                      <td className="px-4 py-3">{test.question_count}</td>
                      <td className="px-4 py-3">{test.total_marks}</td>
                      <td className="px-4 py-3">
                        <Badge
                          variant={
                            test.status === "published"
                              ? "default"
                              : test.status === "retired"
                                ? "secondary"
                                : "outline"
                          }
                        >
                          {test.status}
                        </Badge>
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex justify-end gap-2">
                          {test.status === "draft" && (
                            <Button
                              size="sm"
                              disabled={busyId === test.id}
                              onClick={() => void act(test.id, "publish")}
                            >
                              Publish
                            </Button>
                          )}
                          {test.status !== "retired" && (
                            <Button
                              variant="outline"
                              size="sm"
                              disabled={busyId === test.id}
                              onClick={() => void act(test.id, "retire")}
                            >
                              Retire
                            </Button>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          {!loading && (
            <Pagination
              skip={skip}
              limit={limit}
              total={total}
              itemLabel="tests"
              onSkipChange={setSkip}
              onLimitChange={setLimit}
            />
          )}

          {selected && (
            <div className="mt-6 rounded-xl border bg-card p-5 shadow-sm">
              <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h3 className="font-semibold">{selected.title}</h3>
                  <p className="text-xs text-muted-foreground">
                    {selected.question_count} questions · {selected.total_marks} marks ·{" "}
                    {selected.duration_minutes} min
                  </p>
                </div>
                <Badge>{selected.status}</Badge>
              </div>
              <div className="space-y-3">
                {selected.questions.map((question) => (
                  <div key={question.question_version_id} className="rounded-md border p-3">
                    <div className="mb-1 flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
                      <span>Q{question.display_order}</span>
                      <Badge variant="secondary">{question.difficulty}</Badge>
                      <span>{question.marks} marks</span>
                    </div>
                    <p className="text-sm font-medium">{question.question_text}</p>
                    <ul className="mt-2 space-y-1 text-xs">
                      {question.options.map((option) => (
                        <li
                          key={option.option_id}
                          className={option.is_correct ? "font-medium text-emerald-600" : ""}
                        >
                          {option.option_id}. {option.option_text}
                          {option.is_correct ? " (correct)" : ""}
                        </li>
                      ))}
                    </ul>
                    {question.explanation && (
                      <p className="mt-2 text-xs text-muted-foreground">
                        {question.explanation}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
