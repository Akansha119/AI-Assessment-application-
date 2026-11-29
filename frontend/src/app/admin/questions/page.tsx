"use client";

export const dynamic = "force-dynamic";

import { useCallback, useEffect, useState } from "react";
import { apiFetch, apiFetchPage } from "@/lib/api";
import {
  PageHeader,
  DataTable,
  FormField,
  Pagination,
} from "@/components/admin/ui";
import { Badge, EmptyState, ErrorAlert, Spinner } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";

interface Ref {
  id: string;
  code?: string;
  name: string;
}

interface OptionRow {
  option_id: string;
  option_text: string;
  is_correct: boolean;
}

interface Version {
  id: string;
  version_number: number;
  question_text: string;
  difficulty: string;
  approval_status: string;
  explanation?: string | null;
  options: OptionRow[];
}

interface Question {
  id: string;
  exam_id: string;
  subject_id: string;
  topic_id?: string | null;
  category: string;
  question_type: string;
  status: string;
  current_version?: Version | null;
}

interface Match {
  question_id: string;
  version_id: string;
  question_text: string;
  status: string;
  score: number;
  method: string;
  exact: boolean;
  normalized: boolean;
}

const TYPES = [
  { value: "mcq_single", label: "Single correct" },
  { value: "mcq_multi", label: "Multiple correct" },
  { value: "true_false", label: "True / False" },
];

const STATUSES = [
  "draft",
  "pending",
  "approved",
  "published",
  "rejected",
  "changes_requested",
];

const EMPTY_OPTIONS: OptionRow[] = ["A", "B", "C", "D"].map((label) => ({
  option_id: label,
  option_text: "",
  is_correct: false,
}));

export default function AdminQuestionsPage() {
  const [questions, setQuestions] = useState<Question[]>([]);
  const [total, setTotal] = useState(0);
  const [skip, setSkip] = useState(0);
  const [limit, setLimit] = useState(25);
  const [statusFilter, setStatusFilter] = useState("");
  const [examFilter, setExamFilter] = useState("");

  const [exams, setExams] = useState<Ref[]>([]);
  const [subjects, setSubjects] = useState<Ref[]>([]);
  const [topics, setTopics] = useState<Ref[]>([]);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [formError, setFormError] = useState("");
  const [saving, setSaving] = useState(false);
  const [busyId, setBusyId] = useState<string | null>(null);

  const [editingId, setEditingId] = useState<string | null>(null);
  const [examId, setExamId] = useState("");
  const [subjectId, setSubjectId] = useState("");
  const [topicId, setTopicId] = useState("");
  const [questionType, setQuestionType] = useState("mcq_single");
  const [category, setCategory] = useState("historical");
  const [difficulty, setDifficulty] = useState("medium");
  const [questionText, setQuestionText] = useState("");
  const [explanation, setExplanation] = useState("");
  const [options, setOptions] = useState<OptionRow[]>(EMPTY_OPTIONS);

  const [dupFor, setDupFor] = useState<string | null>(null);
  const [duplicates, setDuplicates] = useState<Match[]>([]);

  const loadRefs = useCallback(async () => {
    try {
      const [examPage, subjectPage] = await Promise.all([
        apiFetchPage<Ref>("/api/v1/exams?limit=100"),
        apiFetchPage<Ref>("/api/v1/subjects?limit=100"),
      ]);
      setExams(examPage.items);
      setSubjects(subjectPage.items);
    } catch {
      // handled by the main list request
    }
  }, []);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams({
        skip: String(skip),
        limit: String(limit),
      });
      if (statusFilter) params.set("status", statusFilter);
      if (examFilter) params.set("exam_id", examFilter);
      const page = await apiFetchPage<Question>(
        `/api/v1/questions/manage?${params.toString()}`
      );
      setQuestions(page.items);
      setTotal(page.total);
      setError("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load questions");
    } finally {
      setLoading(false);
    }
  }, [skip, limit, statusFilter, examFilter]);

  useEffect(() => {
    void loadRefs();
  }, [loadRefs]);

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    if (!subjectId) {
      setTopics([]);
      return;
    }
    apiFetchPage<Ref>(`/api/v1/topics?subject_id=${subjectId}&limit=100`)
      .then((page) => setTopics(page.items))
      .catch(() => setTopics([]));
  }, [subjectId]);

  function resetForm() {
    setEditingId(null);
    setExamId("");
    setSubjectId("");
    setTopicId("");
    setQuestionType("mcq_single");
    setCategory("historical");
    setDifficulty("medium");
    setQuestionText("");
    setExplanation("");
    setOptions(EMPTY_OPTIONS.map((o) => ({ ...o })));
    setFormError("");
  }

  function changeType(next: string) {
    setQuestionType(next);
    if (next === "true_false") {
      setOptions([
        { option_id: "A", option_text: "True", is_correct: false },
        { option_id: "B", option_text: "False", is_correct: false },
      ]);
    } else if (options.length < 2) {
      setOptions(EMPTY_OPTIONS.map((o) => ({ ...o })));
    }
  }

  function toggleCorrect(index: number) {
    setOptions((current) =>
      current.map((option, position) => {
        if (questionType === "mcq_multi") {
          return position === index
            ? { ...option, is_correct: !option.is_correct }
            : option;
        }
        return { ...option, is_correct: position === index };
      })
    );
  }

  function startEdit(question: Question) {
    const version = question.current_version;
    if (!version) return;
    setEditingId(question.id);
    setExamId(question.exam_id);
    setSubjectId(question.subject_id);
    setTopicId(question.topic_id || "");
    setQuestionType(question.question_type);
    setCategory(question.category);
    setDifficulty(version.difficulty);
    setQuestionText(version.question_text);
    setExplanation(version.explanation || "");
    setOptions(
      version.options.map((option) => ({
        option_id: option.option_id,
        option_text: option.option_text,
        is_correct: option.is_correct,
      }))
    );
    setFormError("");
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  async function submitQuestion(event: React.FormEvent) {
    event.preventDefault();
    setFormError("");
    const cleanOptions = options
      .filter((option) => option.option_text.trim())
      .map((option) => ({
        option_id: option.option_id,
        option_text: option.option_text.trim(),
        is_correct: option.is_correct,
      }));
    if (!editingId && (!examId || !subjectId)) {
      setFormError("Select an exam and subject");
      return;
    }
    if (cleanOptions.length < 2) {
      setFormError("Provide at least two options");
      return;
    }
    if (!cleanOptions.some((option) => option.is_correct)) {
      setFormError("Mark the correct option");
      return;
    }
    setSaving(true);
    try {
      const content = {
        question_text: questionText.trim(),
        explanation: explanation.trim() || null,
        difficulty,
        options: cleanOptions,
        sources: [],
      };
      if (editingId) {
        await apiFetch<Question>(`/api/v1/questions/${editingId}`, {
          method: "PATCH",
          body: JSON.stringify(content),
        });
      } else {
        await apiFetch<Question>("/api/v1/questions", {
          method: "POST",
          body: JSON.stringify({
            ...content,
            exam_id: examId,
            subject_id: subjectId,
            topic_id: topicId || null,
            question_type: questionType,
            category,
          }),
        });
      }
      resetForm();
      if (skip === 0) await load();
      else setSkip(0);
    } catch (e) {
      setFormError(e instanceof Error ? e.message : "Save failed");
    } finally {
      setSaving(false);
    }
  }

  async function runAction(
    question: Question,
    action: "submit" | "publish" | "duplicates"
  ) {
    setBusyId(question.id);
    setFormError("");
    try {
      if (action === "duplicates") {
        const result = await apiFetch<{ matches: Match[] }>(
          `/api/v1/questions/${question.id}/duplicate-check`,
          { method: "POST", body: JSON.stringify({}) }
        );
        setDupFor(question.id);
        setDuplicates(result.matches);
      } else {
        await apiFetch(`/api/v1/questions/${question.id}/${action}`, {
          method: "POST",
        });
        await load();
      }
    } catch (e) {
      setFormError(e instanceof Error ? e.message : "Action failed");
    } finally {
      setBusyId(null);
    }
  }

  const editable = (question: Question) =>
    ["draft", "changes_requested"].includes(
      question.current_version?.approval_status || question.status
    );

  return (
    <div>
      <PageHeader
        title="Question bank"
        description="Create questions, submit them for review, publish approved versions and check for duplicates."
      />
      <ErrorAlert message={error} />
      <ErrorAlert message={formError} />

      <div className="grid gap-6 lg:grid-cols-[380px_1fr]">
        <div className="h-fit rounded-xl border bg-card p-5 shadow-sm">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="font-semibold">
              {editingId ? "Edit draft" : "New question"}
            </h2>
            {editingId && (
              <button
                type="button"
                onClick={resetForm}
                className="text-xs font-medium text-muted-foreground hover:text-foreground"
              >
                Cancel
              </button>
            )}
          </div>
          <form onSubmit={submitQuestion} className="space-y-4">
            <FormField label="Exam" htmlFor="q-exam">
              <Select
                id="q-exam"
                value={examId}
                onChange={(e) => setExamId(e.target.value)}
                disabled={!!editingId}
                required
              >
                <option value="">Select exam…</option>
                {exams.map((exam) => (
                  <option key={exam.id} value={exam.id}>
                    {exam.code ? `${exam.code} — ${exam.name}` : exam.name}
                  </option>
                ))}
              </Select>
            </FormField>
            <FormField label="Subject" htmlFor="q-subject">
              <Select
                id="q-subject"
                value={subjectId}
                onChange={(e) => {
                  setSubjectId(e.target.value);
                  setTopicId("");
                }}
                disabled={!!editingId}
                required
              >
                <option value="">Select subject…</option>
                {subjects.map((subject) => (
                  <option key={subject.id} value={subject.id}>
                    {subject.code ? `${subject.code} — ${subject.name}` : subject.name}
                  </option>
                ))}
              </Select>
            </FormField>
            <FormField
              label="Topic"
              htmlFor="q-topic"
              hint="Optional, topics are loaded for the chosen subject"
            >
              <Select
                id="q-topic"
                value={topicId}
                onChange={(e) => setTopicId(e.target.value)}
                disabled={!!editingId || !subjectId}
              >
                <option value="">No specific topic</option>
                {topics.map((topic) => (
                  <option key={topic.id} value={topic.id}>
                    {topic.name}
                  </option>
                ))}
              </Select>
            </FormField>
            <div className="grid grid-cols-2 gap-3">
              <FormField label="Type" htmlFor="q-type">
                <Select
                  id="q-type"
                  value={questionType}
                  onChange={(e) => changeType(e.target.value)}
                  disabled={!!editingId}
                >
                  {TYPES.map((type) => (
                    <option key={type.value} value={type.value}>
                      {type.label}
                    </option>
                  ))}
                </Select>
              </FormField>
              <FormField label="Difficulty" htmlFor="q-difficulty">
                <Select
                  id="q-difficulty"
                  value={difficulty}
                  onChange={(e) => setDifficulty(e.target.value)}
                >
                  {["easy", "medium", "hard"].map((level) => (
                    <option key={level} value={level}>
                      {level}
                    </option>
                  ))}
                </Select>
              </FormField>
            </div>
            <FormField label="Question" htmlFor="q-text">
              <Textarea
                id="q-text"
                value={questionText}
                onChange={(e) => setQuestionText(e.target.value)}
                placeholder="Question text"
                required
                minLength={5}
              />
            </FormField>
            <div className="space-y-2">
              <p className="text-sm font-medium">Options</p>
              {options.map((option, index) => (
                <div key={option.option_id} className="flex items-center gap-2">
                  <input
                    type={questionType === "mcq_multi" ? "checkbox" : "radio"}
                    name="correct-option"
                    checked={option.is_correct}
                    onChange={() => toggleCorrect(index)}
                    aria-label={`Mark option ${option.option_id} correct`}
                    className="h-4 w-4"
                  />
                  <span className="w-4 text-xs text-muted-foreground">
                    {option.option_id}
                  </span>
                  <Input
                    value={option.option_text}
                    onChange={(e) =>
                      setOptions((current) =>
                        current.map((item, position) =>
                          position === index
                            ? { ...item, option_text: e.target.value }
                            : item
                        )
                      )
                    }
                    placeholder={`Option ${option.option_id}`}
                    disabled={
                      questionType === "true_false" &&
                      option.option_id !== "A" &&
                      option.option_id !== "B"
                    }
                  />
                </div>
              ))}
              {questionType !== "true_false" && options.length < 4 && (
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() =>
                    setOptions((current) => [
                      ...current,
                      {
                        option_id: String.fromCharCode(65 + current.length),
                        option_text: "",
                        is_correct: false,
                      },
                    ])
                  }
                >
                  Add option
                </Button>
              )}
            </div>
            <FormField label="Explanation" htmlFor="q-explanation">
              <Textarea
                id="q-explanation"
                value={explanation}
                onChange={(e) => setExplanation(e.target.value)}
                placeholder="Optional explanation shown after publication"
              />
            </FormField>
            <Button type="submit" className="w-full" disabled={saving}>
              {saving
                ? "Saving…"
                : editingId
                  ? "Save draft changes"
                  : "Create question"}
            </Button>
          </form>
        </div>

        <div>
          <div className="mb-3 flex flex-wrap gap-2">
            <Select
              value={statusFilter}
              onChange={(e) => {
                setStatusFilter(e.target.value);
                setSkip(0);
              }}
              aria-label="Filter by status"
              className="w-44"
            >
              <option value="">All statuses</option>
              {STATUSES.map((status) => (
                <option key={status} value={status}>
                  {status}
                </option>
              ))}
            </Select>
            <Select
              value={examFilter}
              onChange={(e) => {
                setExamFilter(e.target.value);
                setSkip(0);
              }}
              aria-label="Filter by exam"
              className="w-56"
            >
              <option value="">All exams</option>
              {exams.map((exam) => (
                <option key={exam.id} value={exam.id}>
                  {exam.code || exam.name}
                </option>
              ))}
            </Select>
          </div>

          {dupFor && (
            <div className="mb-4 rounded-xl border bg-muted/30 p-4 text-sm">
              <div className="mb-2 flex items-center justify-between">
                <span className="font-medium">Duplicate check</span>
                <button
                  type="button"
                  className="text-xs text-muted-foreground hover:text-foreground"
                  onClick={() => {
                    setDupFor(null);
                    setDuplicates([]);
                  }}
                >
                  Dismiss
                </button>
              </div>
              {duplicates.length === 0 ? (
                <p className="text-muted-foreground">No similar questions found.</p>
              ) : (
                <ul className="space-y-2">
                  {duplicates.map((match) => (
                    <li
                      key={match.version_id}
                      className="rounded-md border bg-background p-2"
                    >
                      <div className="flex items-center justify-between gap-3">
                        <span className="truncate">{match.question_text}</span>
                        <Badge variant="secondary">
                          {match.method} · {match.score}
                        </Badge>
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}

          {loading ? (
            <div className="flex justify-center py-16 text-muted-foreground">
              <Spinner className="mr-2" /> Loading questions…
            </div>
          ) : total === 0 ? (
            <EmptyState
              title="No questions yet"
              description="Create a question with the form to start the bank."
            />
          ) : (
            <DataTable
              headers={["Question", "Type", "Difficulty", "Status", ""]}
            >
              {questions.map((question) => {
                const version = question.current_version;
                return (
                  <tr key={question.id} className="hover:bg-muted/40">
                    <td className="max-w-md px-4 py-3">
                      <div className="truncate font-medium">
                        {version?.question_text ?? "—"}
                      </div>
                      <div className="text-xs text-muted-foreground">
                        v{version?.version_number ?? 1} · {question.category}
                      </div>
                    </td>
                    <td className="px-4 py-3 text-xs text-muted-foreground">
                      {question.question_type}
                    </td>
                    <td className="px-4 py-3 text-xs text-muted-foreground">
                      {version?.difficulty ?? "—"}
                    </td>
                    <td className="px-4 py-3">
                      <Badge
                        variant={
                          question.status === "published"
                            ? "default"
                            : question.status === "rejected"
                              ? "destructive"
                              : "secondary"
                        }
                      >
                        {question.status}
                      </Badge>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex flex-wrap justify-end gap-2">
                        {editable(question) && (
                          <>
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={() => startEdit(question)}
                            >
                              Edit
                            </Button>
                            <Button
                              variant="outline"
                              size="sm"
                              disabled={busyId === question.id}
                              onClick={() => runAction(question, "submit")}
                            >
                              Submit
                            </Button>
                          </>
                        )}
                        {question.status !== "published" && (
                          <Button
                            variant="outline"
                            size="sm"
                            disabled={busyId === question.id}
                            onClick={() => runAction(question, "publish")}
                          >
                            Publish
                          </Button>
                        )}
                        <Button
                          variant="ghost"
                          size="sm"
                          disabled={busyId === question.id}
                          onClick={() => runAction(question, "duplicates")}
                        >
                          Duplicates
                        </Button>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </DataTable>
          )}
          {!loading && (
            <Pagination
              skip={skip}
              limit={limit}
              total={total}
              itemLabel="questions"
              onSkipChange={setSkip}
              onLimitChange={setLimit}
            />
          )}
        </div>
      </div>
    </div>
  );
}
