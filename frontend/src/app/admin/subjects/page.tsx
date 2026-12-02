"use client";

export const dynamic = "force-dynamic";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { apiFetch, apiFetchPage } from "@/lib/api";
import { PageHeader, DataTable, FormField, Pagination } from "@/components/admin/ui";
import { EmptyState, ErrorAlert, Spinner } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";

interface Subject {
  id: string;
  code: string;
  name: string;
  description?: string | null;
  created_at: string;
}

interface SubjectForm {
  code: string;
  name: string;
  description: string;
}

const EMPTY_FORM: SubjectForm = { code: "", name: "", description: "" };

export default function AdminSubjectsPage() {
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [formError, setFormError] = useState("");
  const [saving, setSaving] = useState(false);
  const [form, setForm] = useState<SubjectForm>(EMPTY_FORM);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [total, setTotal] = useState(0);
  const [skip, setSkip] = useState(0);
  const [limit, setLimit] = useState(25);
  const [view, setView] = useState<"active" | "deactivated">("active");

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const page = await apiFetchPage<Subject>(
        `/api/v1/subjects?state=${view}&skip=${skip}&limit=${limit}`
      );
      setSubjects(page.items);
      setTotal(page.total);
      setError("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load subjects");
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

  function startEdit(subject: Subject) {
    setEditingId(subject.id);
    setForm({
      code: subject.code,
      name: subject.name,
      description: subject.description ?? "",
    });
    setFormError("");
  }

  async function submitSubject(e: React.FormEvent) {
    e.preventDefault();
    setFormError("");
    setSaving(true);
    const payload = {
      code: form.code.trim(),
      name: form.name.trim(),
      description: form.description.trim() || null,
    };
    try {
      if (editingId) {
        await apiFetch<Subject>(`/api/v1/subjects/${editingId}`, {
          method: "PATCH",
          body: JSON.stringify(payload),
        });
      } else {
        await apiFetch<Subject>("/api/v1/subjects", {
          method: "POST",
          body: JSON.stringify(payload),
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

  async function removeSubject(subject: Subject) {
    if (
      !confirm(
        `Deactivate subject "${subject.name}"? It and its topics move to Deactivated and can be restored.`
      )
    )
      return;
    try {
      await apiFetch(`/api/v1/subjects/${subject.id}`, { method: "DELETE" });
      if (editingId === subject.id) startCreate();
      if (subjects.length === 1 && skip > 0)
        setSkip(Math.max(0, skip - limit));
      else await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Delete failed");
    }
  }

  async function restoreSubject(subject: Subject) {
    try {
      await apiFetch(`/api/v1/subjects/${subject.id}/restore`, {
        method: "POST",
      });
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
        title="Subjects"
        description="Organize subjects that map to exam syllabi."
      />
      <ErrorAlert message={error} />

      <div className="grid gap-6 lg:grid-cols-[340px_1fr]">
        <div className="h-fit rounded-xl border bg-card p-5 shadow-sm">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="font-semibold">
              {editingId ? "Edit subject" : "New subject"}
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
          <form onSubmit={submitSubject} className="space-y-4">
            <ErrorAlert message={formError} />
            <FormField label="Code" htmlFor="subject-code">
              <Input
                id="subject-code"
                value={form.code}
                onChange={(e) => setForm({ ...form, code: e.target.value })}
                placeholder="HISTORY"
                required
              />
            </FormField>
            <FormField label="Name" htmlFor="subject-name">
              <Input
                id="subject-name"
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                placeholder="History"
                required
              />
            </FormField>
            <FormField label="Description" htmlFor="subject-desc">
              <Textarea
                id="subject-desc"
                value={form.description}
                onChange={(e) =>
                  setForm({ ...form, description: e.target.value })
                }
                placeholder="Optional"
              />
            </FormField>
            <Button type="submit" className="w-full" disabled={saving}>
              {saving
                ? "Saving…"
                : editingId
                  ? "Save changes"
                  : "Create subject"}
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
              <Spinner className="mr-2" /> Loading subjects…
            </div>
          ) : total === 0 ? (
            <EmptyState
              title={
                view === "deactivated"
                  ? "No deactivated subjects"
                  : "No subjects yet"
              }
              description={
                view === "deactivated"
                  ? "Subjects you deactivate will appear here and can be restored."
                  : "Create a subject to start building topics."
              }
            />
          ) : (
            <DataTable headers={["Code", "Name", "Created", ""]}>
              {subjects.map((s) => (
                <tr key={s.id} className="hover:bg-muted/40">
                  <td className="px-4 py-3 font-mono text-xs">{s.code}</td>
                  <td className="px-4 py-3">
                    <div className="font-medium">{s.name}</div>
                    {s.description && (
                      <div className="text-xs text-muted-foreground">
                        {s.description}
                      </div>
                    )}
                  </td>
                  <td className="px-4 py-3 text-xs text-muted-foreground">
                    {new Date(s.created_at).toLocaleDateString()}
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex flex-wrap items-center justify-end gap-2">
                      {view === "deactivated" ? (
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => restoreSubject(s)}
                        >
                          Restore
                        </Button>
                      ) : (
                        <>
                          <Link
                            href={`/admin/topics?subject=${s.id}`}
                            className="text-sm font-medium text-primary hover:underline"
                          >
                            Topics →
                          </Link>
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => startEdit(s)}
                          >
                            Edit
                          </Button>
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => removeSubject(s)}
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
              itemLabel="subjects"
              onSkipChange={setSkip}
              onLimitChange={setLimit}
            />
          )}
        </div>
      </div>
    </div>
  );
}
