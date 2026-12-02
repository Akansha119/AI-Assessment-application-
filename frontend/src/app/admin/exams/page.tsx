"use client";

export const dynamic = "force-dynamic";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { apiFetch, apiFetchPage } from "@/lib/api";
import { PageHeader, DataTable, FormField, Pagination } from "@/components/admin/ui";
import {
  Badge,
  EmptyState,
  ErrorAlert,
  Spinner,
} from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";

interface Exam {
  id: string;
  code: string;
  name: string;
  description?: string | null;
  is_active: boolean;
  created_at: string;
}

interface ExamForm {
  code: string;
  name: string;
  description: string;
  is_active: boolean;
}

const EMPTY_FORM: ExamForm = {
  code: "",
  name: "",
  description: "",
  is_active: true,
};

export default function AdminExamsPage() {
  const [exams, setExams] = useState<Exam[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [formError, setFormError] = useState("");
  const [saving, setSaving] = useState(false);
  const [form, setForm] = useState<ExamForm>(EMPTY_FORM);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [total, setTotal] = useState(0);
  const [skip, setSkip] = useState(0);
  const [limit, setLimit] = useState(25);
  const [view, setView] = useState<"active" | "deactivated">("active");

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const page = await apiFetchPage<Exam>(
        `/api/v1/exams?state=${view}&skip=${skip}&limit=${limit}`
      );
      setExams(page.items);
      setTotal(page.total);
      setError("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load exams");
    } finally {
      setLoading(false);
    }
  }, [skip, limit, view]);

  useEffect(() => {
    void load();
  }, [load]);

  function startCreate() {
    setEditingId(null);
    setForm(EMPTY_FORM);
    setFormError("");
  }

  function startEdit(exam: Exam) {
    setEditingId(exam.id);
    setForm({
      code: exam.code,
      name: exam.name,
      description: exam.description ?? "",
      is_active: exam.is_active,
    });
    setFormError("");
  }

  async function submitExam(e: React.FormEvent) {
    e.preventDefault();
    setFormError("");
    setSaving(true);
    const payload = {
      name: form.name.trim(),
      description: form.description.trim() || null,
      is_active: form.is_active,
    };
    try {
      if (editingId) {
        await apiFetch<Exam>(`/api/v1/exams/${editingId}`, {
          method: "PATCH",
          body: JSON.stringify(payload),
        });
      } else {
        await apiFetch<Exam>("/api/v1/exams", {
          method: "POST",
          body: JSON.stringify({ ...payload, code: form.code.trim() }),
        });
      }
      startCreate();
      setView("active");
      const nextSkip = Math.floor(total / limit) * limit;
      if (nextSkip !== skip) setSkip(nextSkip);
      else await load();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : "Save failed");
    } finally {
      setSaving(false);
    }
  }

  async function removeExam(exam: Exam) {
    if (!confirm(`Deactivate exam "${exam.name}"?`)) return;
    try {
      await apiFetch(`/api/v1/exams/${exam.id}`, { method: "DELETE" });
      if (exams.length === 1 && skip > 0) setSkip(Math.max(0, skip - limit));
      else await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Delete failed");
    }
  }

  async function restoreExam(exam: Exam) {
    try {
      await apiFetch(`/api/v1/exams/${exam.id}/restore`, { method: "POST" });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Restore failed");
    }
  }

  function switchView(next: "active" | "deactivated") {
    setView(next);
    setSkip(0);
    startCreate();
  }

  return (
    <div>
      <PageHeader
        title="Examinations"
        description="Create and manage competitive exams, their patterns, subjects and syllabus."
      />
      <ErrorAlert message={error} />

      <div className="grid gap-6 lg:grid-cols-[340px_1fr]">
        <div className="h-fit rounded-xl border bg-card p-5 shadow-sm">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="font-semibold">
              {editingId ? "Edit exam" : "New exam"}
            </h2>
            {editingId && (
              <button
                type="button"
                onClick={startCreate}
                className="text-xs font-medium text-muted-foreground hover:text-foreground"
              >
                Cancel
              </button>
            )}
          </div>
          <form onSubmit={submitExam} className="space-y-4">
            <ErrorAlert message={formError} />
            <FormField label="Code" htmlFor="exam-code">
              <Input
                id="exam-code"
                value={form.code}
                onChange={(e) => setForm({ ...form, code: e.target.value })}
                placeholder="UPSC-CSE"
                required
                disabled={!!editingId}
              />
            </FormField>
            <FormField label="Name" htmlFor="exam-name">
              <Input
                id="exam-name"
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                placeholder="UPSC Civil Services"
                required
              />
            </FormField>
            <FormField label="Description" htmlFor="exam-desc">
              <Textarea
                id="exam-desc"
                value={form.description}
                onChange={(e) =>
                  setForm({ ...form, description: e.target.value })
                }
                placeholder="Optional description"
              />
            </FormField>
            <label className="flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                checked={form.is_active}
                onChange={(e) =>
                  setForm({ ...form, is_active: e.target.checked })
                }
                className="h-4 w-4 rounded border-input"
              />
              Active
            </label>
            <Button type="submit" className="w-full" disabled={saving}>
              {saving
                ? "Saving…"
                : editingId
                  ? "Save changes"
                  : "Create exam"}
            </Button>
          </form>
        </div>

        <div>
          <div className="mb-4 flex gap-2">
            <Button
              variant={view === "active" ? "default" : "outline"}
              size="sm"
              onClick={() => switchView("active")}
            >
              Active
            </Button>
            <Button
              variant={view === "deactivated" ? "default" : "outline"}
              size="sm"
              onClick={() => switchView("deactivated")}
            >
              Deactivated
            </Button>
          </div>
          {loading ? (
            <div className="flex justify-center py-16 text-muted-foreground">
              <Spinner className="mr-2" /> Loading exams…
            </div>
          ) : total === 0 ? (
            <EmptyState
              title={
                view === "deactivated"
                  ? "No deactivated exams"
                  : "No exams yet"
              }
              description={
                view === "deactivated"
                  ? "Exams you deactivate will appear here and can be restored."
                  : "Create your first examination using the form."
              }
            />
          ) : (
            <DataTable headers={["Code", "Name", "Status", "Created", ""]}>
              {exams.map((exam) => (
                <tr key={exam.id} className="hover:bg-muted/40">
                  <td className="px-4 py-3 font-mono text-xs">{exam.code}</td>
                  <td className="px-4 py-3">
                    <div className="font-medium">{exam.name}</div>
                    {exam.description && (
                      <div className="text-xs text-muted-foreground">
                        {exam.description}
                      </div>
                    )}
                  </td>
                  <td className="px-4 py-3">
                    {view === "deactivated" ? (
                      <Badge variant="destructive">Deactivated</Badge>
                    ) : (
                      <Badge variant={exam.is_active ? "default" : "secondary"}>
                        {exam.is_active ? "Active" : "Inactive"}
                      </Badge>
                    )}
                  </td>
                  <td className="px-4 py-3 text-xs text-muted-foreground">
                    {new Date(exam.created_at).toLocaleDateString()}
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex flex-wrap justify-end gap-2">
                      {view === "deactivated" ? (
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => restoreExam(exam)}
                        >
                          Restore
                        </Button>
                      ) : (
                        <>
                          <Link
                            href={`/admin/exams/${exam.id}`}
                            className="inline-flex h-8 items-center rounded-md border border-input px-3 text-xs font-medium hover:bg-accent"
                          >
                            Manage
                          </Link>
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => startEdit(exam)}
                          >
                            Edit
                          </Button>
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => removeExam(exam)}
                          >
                            Deactivate
                          </Button>
                        </>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </DataTable>
          )}
          {!loading && (
            <Pagination
              skip={skip}
              limit={limit}
              total={total}
              itemLabel="exams"
              onSkipChange={setSkip}
              onLimitChange={setLimit}
            />
          )}
        </div>
      </div>
    </div>
  );
}
