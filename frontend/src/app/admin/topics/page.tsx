"use client";

export const dynamic = "force-dynamic";

import { Suspense, useCallback, useEffect, useMemo, useState } from "react";
import { useSearchParams } from "next/navigation";
import { apiFetch, apiFetchPage } from "@/lib/api";
import { PageHeader, DataTable, FormField, Pagination } from "@/components/admin/ui";
import { EmptyState, ErrorAlert, Spinner } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";

interface Subject {
  id: string;
  code: string;
  name: string;
}
interface Topic {
  id: string;
  subject_id: string;
  parent_id?: string | null;
  name: string;
  description?: string | null;
  created_at: string;
}

interface TopicForm {
  name: string;
  description: string;
  parent_id: string;
}

const EMPTY_FORM: TopicForm = { name: "", description: "", parent_id: "" };

function TopicsContent() {
  const searchParams = useSearchParams();
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [roots, setRoots] = useState<Topic[]>([]);
  const [children, setChildren] = useState<Record<string, Topic[]>>({});
  const [subjectId, setSubjectId] = useState(searchParams.get("subject") || "");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [formError, setFormError] = useState("");
  const [saving, setSaving] = useState(false);
  const [form, setForm] = useState<TopicForm>(EMPTY_FORM);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [total, setTotal] = useState(0);
  const [skip, setSkip] = useState(0);
  const [limit, setLimit] = useState(25);

  useEffect(() => {
    (async () => {
      try {
        const list = await apiFetch<Subject[]>("/api/v1/subjects");
        setSubjects(list);
        if (!subjectId && list.length > 0) {
          setSubjectId(list[0].id);
        }
      } catch (e) {
        setError(e instanceof Error ? e.message : "Failed to load subjects");
      } finally {
        setLoading(false);
      }
    })();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const loadTopics = useCallback(async () => {
    if (!subjectId) {
      setRoots([]);
      setChildren({});
      setTotal(0);
      return;
    }
    setLoading(true);
    try {
      const page = await apiFetchPage<Topic>(
        `/api/v1/topics?subject_id=${subjectId}&skip=${skip}&limit=${limit}`
      );
      const rootList = page.items;
      const childLists = await Promise.all(
        rootList.map((root) =>
          apiFetch<Topic[]>(`/api/v1/topics/${root.id}/children`).catch(
            () => [] as Topic[]
          )
        )
      );
      const map: Record<string, Topic[]> = {};
      rootList.forEach((root, index) => {
        map[root.id] = childLists[index];
      });
      setRoots(rootList);
      setTotal(page.total);
      setChildren(map);
      setError("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load topics");
    } finally {
      setLoading(false);
    }
  }, [subjectId, skip, limit]);

  useEffect(() => {
    void loadTopics();
  }, [loadTopics]);

  const parentOptions = useMemo(
    () => roots.filter((r) => r.id !== editingId),
    [roots, editingId]
  );

  function startCreate() {
    setEditingId(null);
    setForm(EMPTY_FORM);
    setFormError("");
  }

  function startEdit(topic: Topic) {
    setEditingId(topic.id);
    setForm({
      name: topic.name,
      description: topic.description ?? "",
      parent_id: topic.parent_id ?? "",
    });
    setFormError("");
  }

  async function submitTopic(e: React.FormEvent) {
    e.preventDefault();
    setFormError("");
    if (!subjectId) {
      setFormError("Select a subject first");
      return;
    }
    setSaving(true);
    const payload = {
      name: form.name.trim(),
      description: form.description.trim() || null,
      parent_id: form.parent_id || null,
    };
    try {
      if (editingId) {
        await apiFetch<Topic>(`/api/v1/topics/${editingId}`, {
          method: "PATCH",
          body: JSON.stringify(payload),
        });
      } else {
        await apiFetch<Topic>("/api/v1/topics", {
          method: "POST",
          body: JSON.stringify({ ...payload, subject_id: subjectId }),
        });
      }
      startCreate();
      if (!form.parent_id) {
        const nextSkip = Math.floor(total / limit) * limit;
        if (nextSkip !== skip) setSkip(nextSkip);
        else await loadTopics();
      } else {
        await loadTopics();
      }
    } catch (err) {
      setFormError(err instanceof Error ? err.message : "Save failed");
    } finally {
      setSaving(false);
    }
  }

  async function removeTopic(topic: Topic) {
    if (!confirm(`Delete topic "${topic.name}"?`)) return;
    setFormError("");
    try {
      await apiFetch(`/api/v1/topics/${topic.id}`, { method: "DELETE" });
      if (editingId === topic.id) startCreate();
      if (!topic.parent_id && roots.length === 1 && skip > 0)
        setSkip(Math.max(0, skip - limit));
      else await loadTopics();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : "Delete failed");
    }
  }

  const subjectName =
    subjects.find((s) => s.id === subjectId)?.name || "selected subject";

  return (
    <div>
      <PageHeader
        title="Topics"
        description="Build the topic hierarchy under each subject."
        actions={
          <div className="w-full sm:w-64">
            <Select
              value={subjectId}
              onChange={(e) => {
                setSubjectId(e.target.value);
                setSkip(0);
                startCreate();
              }}
              aria-label="Select subject"
            >
              <option value="">Select subject…</option>
              {subjects.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.code} — {s.name}
                </option>
              ))}
            </Select>
          </div>
        }
      />
      <ErrorAlert message={error} />

      {subjects.length === 0 && !loading ? (
        <EmptyState
          title="No subjects yet"
          description="Create subjects first, then add topics."
        />
      ) : (
        <div className="grid gap-6 lg:grid-cols-[340px_1fr]">
          <div className="h-fit rounded-xl border bg-card p-5 shadow-sm">
            <div className="mb-1 flex items-center justify-between">
              <h2 className="font-semibold">
                {editingId ? "Edit topic" : "New topic"}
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
            <p className="mb-4 text-xs text-muted-foreground">
              Under {subjectName}
            </p>
            <form onSubmit={submitTopic} className="space-y-4">
              <ErrorAlert message={formError} />
              <FormField label="Name" htmlFor="topic-name">
                <Input
                  id="topic-name"
                  value={form.name}
                  onChange={(e) => setForm({ ...form, name: e.target.value })}
                  placeholder="e.g. Indus Valley Civilization"
                  required
                  disabled={!subjectId}
                />
              </FormField>
              <FormField
                label="Parent topic"
                htmlFor="topic-parent"
                hint="Leave empty for a top-level topic"
              >
                <Select
                  id="topic-parent"
                  value={form.parent_id}
                  onChange={(e) =>
                    setForm({ ...form, parent_id: e.target.value })
                  }
                  disabled={!subjectId}
                >
                  <option value="">None (top level)</option>
                  {parentOptions.map((t) => (
                    <option key={t.id} value={t.id}>
                      {t.name}
                    </option>
                  ))}
                </Select>
              </FormField>
              <FormField label="Description" htmlFor="topic-desc">
                <Textarea
                  id="topic-desc"
                  value={form.description}
                  onChange={(e) =>
                    setForm({ ...form, description: e.target.value })
                  }
                  placeholder="Optional"
                  disabled={!subjectId}
                />
              </FormField>
              <Button
                type="submit"
                className="w-full"
                disabled={saving || !subjectId}
              >
                {saving
                  ? "Saving…"
                  : editingId
                    ? "Save changes"
                    : "Create topic"}
              </Button>
            </form>
          </div>

          <div>
            {!subjectId ? (
              <EmptyState
                title="Select a subject"
                description="Pick a subject to view or add topics."
              />
            ) : loading ? (
              <div className="flex justify-center py-16 text-muted-foreground">
                <Spinner className="mr-2" /> Loading topics…
              </div>
            ) : total === 0 ? (
              <EmptyState
                title="No topics yet"
                description={`Add the first topic under ${subjectName}.`}
              />
            ) : (
              <DataTable headers={["Topic", "Type", ""]}>
                {roots.map((root) => (
                  <TopicRows
                    key={root.id}
                    root={root}
                    childrenByParent={children}
                    onEdit={startEdit}
                    onDelete={removeTopic}
                  />
                ))}
              </DataTable>
            )}
            {!loading && subjectId && (
              <Pagination
                skip={skip}
                limit={limit}
                total={total}
                itemLabel="top-level topics"
                onSkipChange={setSkip}
                onLimitChange={setLimit}
              />
            )}
          </div>
        </div>
      )}
    </div>
  );
}

function TopicRows({
  root,
  childrenByParent,
  onEdit,
  onDelete,
}: {
  root: Topic;
  childrenByParent: Record<string, Topic[]>;
  onEdit: (topic: Topic) => void;
  onDelete: (topic: Topic) => void;
}) {
  const kids = childrenByParent[root.id] ?? [];
  return (
    <>
      <tr className="hover:bg-muted/40">
        <td className="px-4 py-3">
          <div className="font-medium">{root.name}</div>
          {root.description && (
            <div className="text-xs text-muted-foreground">
              {root.description}
            </div>
          )}
        </td>
        <td className="px-4 py-3 text-xs text-muted-foreground">Topic</td>
        <td className="px-4 py-3">
          <div className="flex justify-end gap-2">
            <Button variant="outline" size="sm" onClick={() => onEdit(root)}>
              Edit
            </Button>
            <Button variant="outline" size="sm" onClick={() => onDelete(root)}>
              Delete
            </Button>
          </div>
        </td>
      </tr>
      {kids.map((child) => (
        <tr key={child.id} className="bg-muted/20 hover:bg-muted/40">
          <td className="px-4 py-3 pl-10">
            <div className="font-medium">
              <span className="mr-2 text-muted-foreground">↳</span>
              {child.name}
            </div>
            {child.description && (
              <div className="pl-6 text-xs text-muted-foreground">
                {child.description}
              </div>
            )}
          </td>
          <td className="px-4 py-3 text-xs text-muted-foreground">Subtopic</td>
          <td className="px-4 py-3">
            <div className="flex justify-end gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => onEdit(child)}
              >
                Edit
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={() => onDelete(child)}
              >
                Delete
              </Button>
            </div>
          </td>
        </tr>
      ))}
    </>
  );
}

export default function AdminTopicsPage() {
  return (
    <Suspense
      fallback={
        <div className="flex justify-center py-16 text-muted-foreground">
          <Spinner className="mr-2" /> Loading…
        </div>
      }
    >
      <TopicsContent />
    </Suspense>
  );
}
