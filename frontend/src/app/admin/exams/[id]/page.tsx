"use client";

export const dynamic = "force-dynamic";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { AssessIQApiError, apiFetch, apiFetchPage } from "@/lib/api";
import { PageHeader, DataTable, FormField, Pagination } from "@/components/admin/ui";
import {
  Badge,
  EmptyState,
  ErrorAlert,
  Spinner,
} from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { cn } from "@/lib/utils";

interface Exam {
  id: string;
  code: string;
  name: string;
  description?: string | null;
  is_active: boolean;
}

interface ExamPattern {
  id: string;
  exam_id: string;
  name: string;
  total_questions: number | null;
  marks_per_correct: number | null;
  negative_marking_penalty: number | null;
  duration_minutes: number | null;
  difficulty_distribution: string | null;
  is_default: boolean;
  created_at: string;
}

interface SubjectRef {
  id: string;
  code: string;
  name: string;
}

interface ExamSubjectRow {
  id: string;
  exam_id: string;
  subject_id: string;
  weightage: number | null;
  created_at: string;
  subject: SubjectRef | null;
}

interface Subject {
  id: string;
  code: string;
  name: string;
}

interface SyllabusVersion {
  id: string;
  exam_id: string;
  version: string;
  title: string;
  description: string | null;
  effective_from: string | null;
  is_active: boolean;
  created_at: string;
}

interface PatternForm {
  name: string;
  total_questions: string;
  marks_per_correct: string;
  negative_marking_penalty: string;
  duration_minutes: string;
  difficulty_distribution: string;
  is_default: boolean;
}

const EMPTY_PATTERN: PatternForm = {
  name: "",
  total_questions: "",
  marks_per_correct: "",
  negative_marking_penalty: "",
  duration_minutes: "",
  difficulty_distribution: "",
  is_default: false,
};

interface SyllabusForm {
  version: string;
  title: string;
  description: string;
  effective_from: string;
  is_active: boolean;
}

const EMPTY_SYLLABUS: SyllabusForm = {
  version: "",
  title: "",
  description: "",
  effective_from: "",
  is_active: true,
};

function numOrNull(value: string): number | null {
  const trimmed = value.trim();
  if (trimmed === "") return null;
  const parsed = Number(trimmed);
  return Number.isFinite(parsed) ? parsed : null;
}

function textOrNull(value: string): string | null {
  const trimmed = value.trim();
  return trimmed === "" ? null : trimmed;
}

type Tab = "patterns" | "subjects" | "syllabus";

const TABS: { id: Tab; label: string }[] = [
  { id: "patterns", label: "Exam patterns" },
  { id: "subjects", label: "Subject weightage" },
  { id: "syllabus", label: "Syllabus versions" },
];

export default function ExamDetailPage() {
  const params = useParams<{ id: string }>();
  const examId = String(params.id);

  const [exam, setExam] = useState<Exam | null>(null);
  const [patterns, setPatterns] = useState<ExamPattern[]>([]);
  const [patternTotal, setPatternTotal] = useState(0);
  const [mappingRows, setMappingRows] = useState<ExamSubjectRow[]>([]);
  const [mappingTotal, setMappingTotal] = useState(0);
  const [mappings, setMappings] = useState<ExamSubjectRow[]>([]);
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [syllabi, setSyllabi] = useState<SyllabusVersion[]>([]);
  const [syllabusTotal, setSyllabusTotal] = useState(0);
  const [patternPage, setPatternPage] = useState({ skip: 0, limit: 10 });
  const [mappingPage, setMappingPage] = useState({ skip: 0, limit: 10 });
  const [syllabusPage, setSyllabusPage] = useState({ skip: 0, limit: 10 });

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notFound, setNotFound] = useState(false);
  const [tab, setTab] = useState<Tab>("patterns");
  const [formError, setFormError] = useState("");
  const [saving, setSaving] = useState(false);

  const [patternForm, setPatternForm] = useState<PatternForm>(EMPTY_PATTERN);
  const [editingPatternId, setEditingPatternId] = useState<string | null>(null);

  const [mappingSubjectId, setMappingSubjectId] = useState("");
  const [mappingWeightage, setMappingWeightage] = useState("");
  const [editingMappingId, setEditingMappingId] = useState<string | null>(null);

  const [syllabusForm, setSyllabusForm] =
    useState<SyllabusForm>(EMPTY_SYLLABUS);
  const [editingSyllabusId, setEditingSyllabusId] = useState<string | null>(
    null
  );

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [
        examData,
        patternData,
        mappingData,
        allMappingData,
        subjectData,
        syllabusData,
      ] = await Promise.all([
        apiFetch<Exam>(`/api/v1/exams/${examId}`),
        apiFetchPage<ExamPattern>(
          `/api/v1/exam-patterns?exam_id=${examId}&skip=${patternPage.skip}&limit=${patternPage.limit}`
        ),
        apiFetchPage<ExamSubjectRow>(
          `/api/v1/exam-subjects?exam_id=${examId}&skip=${mappingPage.skip}&limit=${mappingPage.limit}`
        ),
        apiFetch<ExamSubjectRow[]>(
          `/api/v1/exam-subjects?exam_id=${examId}&limit=100`
        ),
        apiFetch<Subject[]>("/api/v1/subjects"),
        apiFetchPage<SyllabusVersion>(
          `/api/v1/syllabus-versions?exam_id=${examId}&skip=${syllabusPage.skip}&limit=${syllabusPage.limit}`
        ),
      ]);
      setExam(examData);
      setPatterns(patternData.items);
      setPatternTotal(patternData.total);
      setMappingRows(mappingData.items);
      setMappingTotal(mappingData.total);
      setMappings(allMappingData);
      setSubjects(subjectData);
      setSyllabi(syllabusData.items);
      setSyllabusTotal(syllabusData.total);
      setError("");
    } catch (e) {
      if (e instanceof AssessIQApiError && e.status === 404) {
        setNotFound(true);
      } else {
        setError(e instanceof Error ? e.message : "Failed to load exam");
      }
    } finally {
      setLoading(false);
    }
  }, [examId, patternPage, mappingPage, syllabusPage]);

  useEffect(() => {
    void load();
  }, [load]);

  const unmappedSubjects = useMemo(() => {
    const mapped = new Set(mappings.map((m) => m.subject_id));
    return subjects.filter((s) => !mapped.has(s.id));
  }, [mappings, subjects]);

  function resetPatternForm() {
    setPatternForm(EMPTY_PATTERN);
    setEditingPatternId(null);
    setFormError("");
  }

  function editPattern(pattern: ExamPattern) {
    setEditingPatternId(pattern.id);
    setPatternForm({
      name: pattern.name,
      total_questions:
        pattern.total_questions === null
          ? ""
          : String(pattern.total_questions),
      marks_per_correct:
        pattern.marks_per_correct === null
          ? ""
          : String(pattern.marks_per_correct),
      negative_marking_penalty:
        pattern.negative_marking_penalty === null
          ? ""
          : String(pattern.negative_marking_penalty),
      duration_minutes:
        pattern.duration_minutes === null
          ? ""
          : String(pattern.duration_minutes),
      difficulty_distribution: pattern.difficulty_distribution ?? "",
      is_default: pattern.is_default,
    });
    setFormError("");
  }

  async function submitPattern(e: React.FormEvent) {
    e.preventDefault();
    setFormError("");
    setSaving(true);
    const payload = {
      name: patternForm.name.trim(),
      total_questions: numOrNull(patternForm.total_questions),
      marks_per_correct: numOrNull(patternForm.marks_per_correct),
      negative_marking_penalty: numOrNull(
        patternForm.negative_marking_penalty
      ),
      duration_minutes: numOrNull(patternForm.duration_minutes),
      difficulty_distribution: textOrNull(
        patternForm.difficulty_distribution
      ),
      is_default: patternForm.is_default,
    };
    try {
      if (editingPatternId) {
        await apiFetch<ExamPattern>(
          `/api/v1/exam-patterns/${editingPatternId}`,
          { method: "PATCH", body: JSON.stringify(payload) }
        );
      } else {
        await apiFetch<ExamPattern>("/api/v1/exam-patterns", {
          method: "POST",
          body: JSON.stringify({ ...payload, exam_id: examId }),
        });
      }
      resetPatternForm();
      const nextSkip =
        Math.floor(patternTotal / patternPage.limit) * patternPage.limit;
      if (nextSkip !== patternPage.skip)
        setPatternPage({ ...patternPage, skip: nextSkip });
      else await load();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : "Save failed");
    } finally {
      setSaving(false);
    }
  }

  async function deletePattern(pattern: ExamPattern) {
    if (!confirm(`Delete pattern "${pattern.name}"?`)) return;
    try {
      await apiFetch(`/api/v1/exam-patterns/${pattern.id}`, {
        method: "DELETE",
      });
      if (patterns.length === 1 && patternPage.skip > 0)
        setPatternPage({
          ...patternPage,
          skip: Math.max(0, patternPage.skip - patternPage.limit),
        });
      else await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Delete failed");
    }
  }

  async function addMapping(e: React.FormEvent) {
    e.preventDefault();
    setFormError("");
    if (!mappingSubjectId) {
      setFormError("Select a subject to map");
      return;
    }
    setSaving(true);
    try {
      await apiFetch<ExamSubjectRow>("/api/v1/exam-subjects", {
        method: "POST",
        body: JSON.stringify({
          exam_id: examId,
          subject_id: mappingSubjectId,
          weightage: numOrNull(mappingWeightage),
        }),
      });
      setMappingSubjectId("");
      setMappingWeightage("");
      const nextSkip =
        Math.floor(mappingTotal / mappingPage.limit) * mappingPage.limit;
      if (nextSkip !== mappingPage.skip)
        setMappingPage({ ...mappingPage, skip: nextSkip });
      else await load();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : "Save failed");
    } finally {
      setSaving(false);
    }
  }

  async function saveMappingWeightage(row: ExamSubjectRow, value: string) {
    setSaving(true);
    setFormError("");
    try {
      await apiFetch<ExamSubjectRow>(`/api/v1/exam-subjects/${row.id}`, {
        method: "PATCH",
        body: JSON.stringify({ weightage: numOrNull(value) }),
      });
      setEditingMappingId(null);
      await load();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : "Save failed");
    } finally {
      setSaving(false);
    }
  }

  async function removeMapping(row: ExamSubjectRow) {
    const label = row.subject?.name ?? "this subject";
    if (!confirm(`Remove ${label} from this exam?`)) return;
    try {
      await apiFetch(`/api/v1/exam-subjects/${row.id}`, {
        method: "DELETE",
      });
      if (mappingRows.length === 1 && mappingPage.skip > 0)
        setMappingPage({
          ...mappingPage,
          skip: Math.max(0, mappingPage.skip - mappingPage.limit),
        });
      else await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Delete failed");
    }
  }

  function resetSyllabusForm() {
    setSyllabusForm(EMPTY_SYLLABUS);
    setEditingSyllabusId(null);
    setFormError("");
  }

  function editSyllabus(version: SyllabusVersion) {
    setEditingSyllabusId(version.id);
    setSyllabusForm({
      version: version.version,
      title: version.title,
      description: version.description ?? "",
      effective_from: version.effective_from ?? "",
      is_active: version.is_active,
    });
    setFormError("");
  }

  async function submitSyllabus(e: React.FormEvent) {
    e.preventDefault();
    setFormError("");
    setSaving(true);
    const payload = {
      version: syllabusForm.version.trim(),
      title: syllabusForm.title.trim(),
      description: textOrNull(syllabusForm.description),
      effective_from: textOrNull(syllabusForm.effective_from),
      is_active: syllabusForm.is_active,
    };
    try {
      if (editingSyllabusId) {
        await apiFetch<SyllabusVersion>(
          `/api/v1/syllabus-versions/${editingSyllabusId}`,
          { method: "PATCH", body: JSON.stringify(payload) }
        );
      } else {
        await apiFetch<SyllabusVersion>("/api/v1/syllabus-versions", {
          method: "POST",
          body: JSON.stringify({ ...payload, exam_id: examId }),
        });
      }
      resetSyllabusForm();
      const nextSkip =
        Math.floor(syllabusTotal / syllabusPage.limit) * syllabusPage.limit;
      if (nextSkip !== syllabusPage.skip)
        setSyllabusPage({ ...syllabusPage, skip: nextSkip });
      else await load();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : "Save failed");
    } finally {
      setSaving(false);
    }
  }

  async function activateSyllabus(version: SyllabusVersion) {
    setSaving(true);
    setFormError("");
    try {
      await apiFetch<SyllabusVersion>(
        `/api/v1/syllabus-versions/${version.id}/activate`,
        { method: "POST" }
      );
      await load();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : "Activation failed");
    } finally {
      setSaving(false);
    }
  }

  async function deleteSyllabus(version: SyllabusVersion) {
    if (!confirm(`Delete syllabus version "${version.version}"?`)) return;
    try {
      await apiFetch(`/api/v1/syllabus-versions/${version.id}`, {
        method: "DELETE",
      });
      if (syllabi.length === 1 && syllabusPage.skip > 0)
        setSyllabusPage({
          ...syllabusPage,
          skip: Math.max(0, syllabusPage.skip - syllabusPage.limit),
        });
      else await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Delete failed");
    }
  }

  if (notFound) {
    return (
      <div>
        <PageHeader title="Exam not found" />
        <EmptyState
          title="This examination does not exist"
          description="It may have been removed."
          action={
            <Link
              href="/admin/exams"
              className="text-sm font-medium text-primary hover:underline"
            >
              Back to exams
            </Link>
          }
        />
      </div>
    );
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center py-24 text-muted-foreground">
        <Spinner className="mr-2" /> Loading exam…
      </div>
    );
  }

  if (!exam) {
    return <ErrorAlert message={error || "Failed to load exam"} />;
  }

  return (
    <div>
      <div className="mb-2">
        <Link
          href="/admin/exams"
          className="text-xs font-medium text-muted-foreground hover:text-foreground"
        >
          ← All examinations
        </Link>
      </div>
      <PageHeader
        title={exam.name}
        description={`${exam.code} — configure patterns, subjects and syllabus.`}
        actions={
          <Badge variant={exam.is_active ? "default" : "secondary"}>
            {exam.is_active ? "Active" : "Inactive"}
          </Badge>
        }
      />
      <ErrorAlert message={error} />

      <div className="mb-6 flex flex-wrap gap-1 rounded-lg border bg-card p-1">
        {TABS.map((item) => (
          <button
            key={item.id}
            type="button"
            onClick={() => {
              setTab(item.id);
              setFormError("");
            }}
            className={cn(
              "rounded-md px-3 py-2 text-sm font-medium transition-colors",
              tab === item.id
                ? "bg-primary text-primary-foreground"
                : "text-muted-foreground hover:bg-accent hover:text-accent-foreground"
            )}
          >
            {item.label}
          </button>
        ))}
      </div>

      {tab === "patterns" && (
        <div className="grid gap-6 lg:grid-cols-[340px_1fr]">
          <div className="h-fit rounded-xl border bg-card p-5 shadow-sm">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="font-semibold">
                {editingPatternId ? "Edit pattern" : "New pattern"}
              </h2>
              {editingPatternId && (
                <button
                  type="button"
                  onClick={resetPatternForm}
                  className="text-xs font-medium text-muted-foreground hover:text-foreground"
                >
                  Cancel
                </button>
              )}
            </div>
            <form onSubmit={submitPattern} className="space-y-4">
              <ErrorAlert message={formError} />
              <FormField label="Name" htmlFor="pattern-name">
                <Input
                  id="pattern-name"
                  value={patternForm.name}
                  onChange={(e) =>
                    setPatternForm({ ...patternForm, name: e.target.value })
                  }
                  placeholder="Prelims"
                  required
                />
              </FormField>
              <div className="grid grid-cols-2 gap-3">
                <FormField label="Questions" htmlFor="pattern-questions">
                  <Input
                    id="pattern-questions"
                    type="number"
                    min={0}
                    value={patternForm.total_questions}
                    onChange={(e) =>
                      setPatternForm({
                        ...patternForm,
                        total_questions: e.target.value,
                      })
                    }
                    placeholder="100"
                  />
                </FormField>
                <FormField label="Duration (min)" htmlFor="pattern-duration">
                  <Input
                    id="pattern-duration"
                    type="number"
                    min={1}
                    value={patternForm.duration_minutes}
                    onChange={(e) =>
                      setPatternForm({
                        ...patternForm,
                        duration_minutes: e.target.value,
                      })
                    }
                    placeholder="120"
                  />
                </FormField>
                <FormField label="Marks / correct" htmlFor="pattern-marks">
                  <Input
                    id="pattern-marks"
                    type="number"
                    min={0}
                    step="0.25"
                    value={patternForm.marks_per_correct}
                    onChange={(e) =>
                      setPatternForm({
                        ...patternForm,
                        marks_per_correct: e.target.value,
                      })
                    }
                    placeholder="2"
                  />
                </FormField>
                <FormField label="Negative penalty" htmlFor="pattern-negative">
                  <Input
                    id="pattern-negative"
                    type="number"
                    min={0}
                    step="0.25"
                    value={patternForm.negative_marking_penalty}
                    onChange={(e) =>
                      setPatternForm({
                        ...patternForm,
                        negative_marking_penalty: e.target.value,
                      })
                    }
                    placeholder="0.5"
                  />
                </FormField>
              </div>
              <FormField
                label="Difficulty distribution"
                htmlFor="pattern-difficulty"
                hint="Free-form, e.g. Easy 40% / Medium 40% / Hard 20%"
              >
                <Textarea
                  id="pattern-difficulty"
                  value={patternForm.difficulty_distribution}
                  onChange={(e) =>
                    setPatternForm({
                      ...patternForm,
                      difficulty_distribution: e.target.value,
                    })
                  }
                  placeholder="Easy 40% / Medium 40% / Hard 20%"
                />
              </FormField>
              <label className="flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  checked={patternForm.is_default}
                  onChange={(e) =>
                    setPatternForm({
                      ...patternForm,
                      is_default: e.target.checked,
                    })
                  }
                  className="h-4 w-4 rounded border-input"
                />
                Default pattern for this exam
              </label>
              <Button type="submit" className="w-full" disabled={saving}>
                {saving
                  ? "Saving…"
                  : editingPatternId
                    ? "Save changes"
                    : "Create pattern"}
              </Button>
            </form>
          </div>

          <div>
            {patternTotal === 0 ? (
              <EmptyState
                title="No patterns yet"
                description="Define how this exam is structured: question count, duration and marking."
              />
            ) : (
              <DataTable
                headers={[
                  "Name",
                  "Questions",
                  "Duration",
                  "Marking",
                  "Default",
                  "",
                ]}
              >
                {patterns.map((p) => (
                  <tr key={p.id} className="hover:bg-muted/40">
                    <td className="px-4 py-3 font-medium">{p.name}</td>
                    <td className="px-4 py-3 text-xs text-muted-foreground">
                      {p.total_questions ?? "—"}
                    </td>
                    <td className="px-4 py-3 text-xs text-muted-foreground">
                      {p.duration_minutes ? `${p.duration_minutes} min` : "—"}
                    </td>
                    <td className="px-4 py-3 text-xs text-muted-foreground">
                      +{p.marks_per_correct ?? 0} / −
                      {p.negative_marking_penalty ?? 0}
                    </td>
                    <td className="px-4 py-3">
                      {p.is_default ? (
                        <Badge>Default</Badge>
                      ) : (
                        <span className="text-xs text-muted-foreground">—</span>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex justify-end gap-2">
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => editPattern(p)}
                        >
                          Edit
                        </Button>
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => deletePattern(p)}
                        >
                          Delete
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))}
              </DataTable>
            )}
            {patternTotal > 0 && (
              <Pagination
                skip={patternPage.skip}
                limit={patternPage.limit}
                total={patternTotal}
                itemLabel="patterns"
                onSkipChange={(next) =>
                  setPatternPage((prev) => ({ ...prev, skip: next }))
                }
                onLimitChange={(next) =>
                  setPatternPage((prev) => ({ ...prev, limit: next }))
                }
              />
            )}
          </div>
        </div>
      )}

      {tab === "subjects" && (
        <div className="grid gap-6 lg:grid-cols-[340px_1fr]">
          <div className="h-fit rounded-xl border bg-card p-5 shadow-sm">
            <h2 className="mb-4 font-semibold">Map a subject</h2>
            <form onSubmit={addMapping} className="space-y-4">
              <ErrorAlert message={formError} />
              <FormField label="Subject" htmlFor="mapping-subject">
                <Select
                  id="mapping-subject"
                  value={mappingSubjectId}
                  onChange={(e) => setMappingSubjectId(e.target.value)}
                  disabled={unmappedSubjects.length === 0}
                >
                  <option value="">Select subject…</option>
                  {unmappedSubjects.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.code} — {s.name}
                    </option>
                  ))}
                </Select>
              </FormField>
              <FormField
                label="Weightage"
                htmlFor="mapping-weightage"
                hint="Relative importance, e.g. 25 (out of 100)"
              >
                <Input
                  id="mapping-weightage"
                  type="number"
                  min={0}
                  step="0.01"
                  value={mappingWeightage}
                  onChange={(e) => setMappingWeightage(e.target.value)}
                  placeholder="25"
                />
              </FormField>
              <Button
                type="submit"
                className="w-full"
                disabled={saving || unmappedSubjects.length === 0}
              >
                {saving ? "Saving…" : "Add subject"}
              </Button>
              {unmappedSubjects.length === 0 && (
                <p className="text-xs text-muted-foreground">
                  All subjects are already mapped. Create more under Subjects.
                </p>
              )}
            </form>
          </div>

          <div>
            {mappingTotal === 0 ? (
              <EmptyState
                title="No subjects mapped"
                description="Map the subjects that appear in this examination."
              />
            ) : (
              <DataTable headers={["Subject", "Code", "Weightage", ""]}>
                {mappingRows.map((row) => (
                  <tr key={row.id} className="hover:bg-muted/40">
                    <td className="px-4 py-3 font-medium">
                      {row.subject?.name ?? "Unknown subject"}
                    </td>
                    <td className="px-4 py-3 font-mono text-xs">
                      {row.subject?.code ?? "—"}
                    </td>
                    <td className="px-4 py-3">
                      {editingMappingId === row.id ? (
                        <MappingWeightageEditor
                          initialValue={
                            row.weightage === null ? "" : String(row.weightage)
                          }
                          disabled={saving}
                          onCancel={() => setEditingMappingId(null)}
                          onSave={(value) =>
                            saveMappingWeightage(row, value)
                          }
                        />
                      ) : (
                        <span className="text-sm">
                          {row.weightage ?? "—"}
                        </span>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex justify-end gap-2">
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => setEditingMappingId(row.id)}
                        >
                          Edit
                        </Button>
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => removeMapping(row)}
                        >
                          Remove
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))}
              </DataTable>
            )}
            {mappingTotal > 0 && (
              <Pagination
                skip={mappingPage.skip}
                limit={mappingPage.limit}
                total={mappingTotal}
                itemLabel="subject mappings"
                onSkipChange={(next) =>
                  setMappingPage((prev) => ({ ...prev, skip: next }))
                }
                onLimitChange={(next) =>
                  setMappingPage((prev) => ({ ...prev, limit: next }))
                }
              />
            )}
          </div>
        </div>
      )}

      {tab === "syllabus" && (
        <div className="grid gap-6 lg:grid-cols-[340px_1fr]">
          <div className="h-fit rounded-xl border bg-card p-5 shadow-sm">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="font-semibold">
                {editingSyllabusId ? "Edit version" : "New syllabus version"}
              </h2>
              {editingSyllabusId && (
                <button
                  type="button"
                  onClick={resetSyllabusForm}
                  className="text-xs font-medium text-muted-foreground hover:text-foreground"
                >
                  Cancel
                </button>
              )}
            </div>
            <form onSubmit={submitSyllabus} className="space-y-4">
              <ErrorAlert message={formError} />
              <FormField label="Version" htmlFor="syllabus-version">
                <Input
                  id="syllabus-version"
                  value={syllabusForm.version}
                  onChange={(e) =>
                    setSyllabusForm({
                      ...syllabusForm,
                      version: e.target.value,
                    })
                  }
                  placeholder="2026.1"
                  required
                />
              </FormField>
              <FormField label="Title" htmlFor="syllabus-title">
                <Input
                  id="syllabus-title"
                  value={syllabusForm.title}
                  onChange={(e) =>
                    setSyllabusForm({ ...syllabusForm, title: e.target.value })
                  }
                  placeholder="Official syllabus 2026"
                  required
                />
              </FormField>
              <FormField label="Effective from" htmlFor="syllabus-effective">
                <Input
                  id="syllabus-effective"
                  value={syllabusForm.effective_from}
                  onChange={(e) =>
                    setSyllabusForm({
                      ...syllabusForm,
                      effective_from: e.target.value,
                    })
                  }
                  placeholder="2026-01-01"
                />
              </FormField>
              <FormField label="Description" htmlFor="syllabus-desc">
                <Textarea
                  id="syllabus-desc"
                  value={syllabusForm.description}
                  onChange={(e) =>
                    setSyllabusForm({
                      ...syllabusForm,
                      description: e.target.value,
                    })
                  }
                  placeholder="Optional notes about this version"
                />
              </FormField>
              <label className="flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  checked={syllabusForm.is_active}
                  onChange={(e) =>
                    setSyllabusForm({
                      ...syllabusForm,
                      is_active: e.target.checked,
                    })
                  }
                  className="h-4 w-4 rounded border-input"
                />
                Active version
              </label>
              <Button type="submit" className="w-full" disabled={saving}>
                {saving
                  ? "Saving…"
                  : editingSyllabusId
                    ? "Save changes"
                    : "Create version"}
              </Button>
            </form>
          </div>

          <div>
            {syllabusTotal === 0 ? (
              <EmptyState
                title="No syllabus versions"
                description="Track syllabus revisions and mark one as active."
              />
            ) : (
              <DataTable
                headers={["Version", "Title", "Effective", "Status", ""]}
              >
                {syllabi.map((s) => (
                  <tr key={s.id} className="hover:bg-muted/40">
                    <td className="px-4 py-3 font-mono text-xs">{s.version}</td>
                    <td className="px-4 py-3">
                      <div className="font-medium">{s.title}</div>
                      {s.description && (
                        <div className="text-xs text-muted-foreground">
                          {s.description}
                        </div>
                      )}
                    </td>
                    <td className="px-4 py-3 text-xs text-muted-foreground">
                      {s.effective_from || "—"}
                    </td>
                    <td className="px-4 py-3">
                      <Badge variant={s.is_active ? "default" : "secondary"}>
                        {s.is_active ? "Active" : "Inactive"}
                      </Badge>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex justify-end gap-2">
                        {!s.is_active && (
                          <Button
                            variant="outline"
                            size="sm"
                            disabled={saving}
                            onClick={() => activateSyllabus(s)}
                          >
                            Activate
                          </Button>
                        )}
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => editSyllabus(s)}
                        >
                          Edit
                        </Button>
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => deleteSyllabus(s)}
                        >
                          Delete
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))}
              </DataTable>
            )}
            {syllabusTotal > 0 && (
              <Pagination
                skip={syllabusPage.skip}
                limit={syllabusPage.limit}
                total={syllabusTotal}
                itemLabel="syllabus versions"
                onSkipChange={(next) =>
                  setSyllabusPage((prev) => ({ ...prev, skip: next }))
                }
                onLimitChange={(next) =>
                  setSyllabusPage((prev) => ({ ...prev, limit: next }))
                }
              />
            )}
          </div>
        </div>
      )}
    </div>
  );
}

function MappingWeightageEditor({
  initialValue,
  disabled,
  onSave,
  onCancel,
}: {
  initialValue: string;
  disabled: boolean;
  onSave: (value: string) => void;
  onCancel: () => void;
}) {
  const [value, setValue] = useState(initialValue);
  return (
    <div className="flex items-center gap-2">
      <Input
        type="number"
        min={0}
        step="0.01"
        value={value}
        onChange={(e) => setValue(e.target.value)}
        className="h-8 w-24"
        aria-label="Weightage"
      />
      <Button
        size="sm"
        disabled={disabled}
        onClick={() => onSave(value)}
        type="button"
      >
        Save
      </Button>
      <Button
        size="sm"
        variant="ghost"
        onClick={onCancel}
        type="button"
      >
        Cancel
      </Button>
    </div>
  );
}
