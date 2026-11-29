"use client";

export const dynamic = "force-dynamic";

import { useCallback, useEffect, useState } from "react";
import { API_BASE_URL, apiFetchPage, getAccessToken } from "@/lib/api";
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

interface Source {
  id: string;
  title: string;
  source_type: string;
  publisher?: string | null;
  edition?: string | null;
  is_active: boolean;
  is_disputed: boolean;
}

interface Chunk {
  id: string;
  chunk_index: number;
  content: string;
  token_count: number;
}

interface Version {
  id: string;
  version_label: string;
  is_active: boolean;
  created_at: string;
}

const TYPES = ["book", "article", "website", "report", "pdf", "other"];

export default function AdminSourcesPage() {
  const [sources, setSources] = useState<Source[]>([]);
  const [total, setTotal] = useState(0);
  const [skip, setSkip] = useState(0);
  const [limit, setLimit] = useState(25);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [formError, setFormError] = useState("");
  const [saving, setSaving] = useState(false);

  const [title, setTitle] = useState("");
  const [sourceType, setSourceType] = useState("book");
  const [publisher, setPublisher] = useState("");
  const [edition, setEdition] = useState("");
  const [description, setDescription] = useState("");

  const [selected, setSelected] = useState<Source | null>(null);
  const [chunks, setChunks] = useState<Chunk[]>([]);
  const [chunkTotal, setChunkTotal] = useState(0);
  const [versions, setVersions] = useState<Version[]>([]);
  const [chunkSkip, setChunkSkip] = useState(0);
  const [uploading, setUploading] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [versionLabel, setVersionLabel] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const page = await apiFetchPage<Source>(
        `/api/v1/sources?skip=${skip}&limit=${limit}`
      );
      setSources(page.items);
      setTotal(page.total);
      setError("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load sources");
    } finally {
      setLoading(false);
    }
  }, [skip, limit]);

  useEffect(() => {
    void load();
  }, [load]);

  const loadDetail = useCallback(
    async (source: Source, chunkOffset = 0) => {
      try {
        const [chunkPage, versionPage] = await Promise.all([
          apiFetchPage<Chunk>(
            `/api/v1/sources/${source.id}/chunks?skip=${chunkOffset}&limit=10`
          ),
          apiFetchPage<Version>(
            `/api/v1/sources/${source.id}/versions?limit=10`
          ),
        ]);
        setChunks(chunkPage.items);
        setChunkTotal(chunkPage.total);
        setVersions(versionPage.items);
        setChunkSkip(chunkOffset);
      } catch (e) {
        setError(e instanceof Error ? e.message : "Failed to load source detail");
      }
    },
    []
  );

  async function createSource(event: React.FormEvent) {
    event.preventDefault();
    setFormError("");
    setSaving(true);
    try {
      const created = await fetchJson<Source>("/api/v1/sources", {
        method: "POST",
        body: JSON.stringify({
          title: title.trim(),
          source_type: sourceType,
          publisher: publisher.trim() || null,
          edition: edition.trim() || null,
          description: description.trim() || null,
        }),
      });
      setTitle("");
      setPublisher("");
      setEdition("");
      setDescription("");
      setSelected(created);
      await load();
      await loadDetail(created);
    } catch (e) {
      setFormError(e instanceof Error ? e.message : "Save failed");
    } finally {
      setSaving(false);
    }
  }

  async function uploadDocument(event: React.FormEvent) {
    event.preventDefault();
    if (!selected || !file) {
      setFormError("Choose a source and a file");
      return;
    }
    setFormError("");
    setUploading(true);
    try {
      const form = new FormData();
      form.append("file", file);
      if (versionLabel.trim()) form.append("version_label", versionLabel.trim());
      const token = getAccessToken();
      const response = await fetch(
        `${API_BASE_URL}/api/v1/sources/${selected.id}/documents`,
        {
          method: "POST",
          headers: token ? { Authorization: `Bearer ${token}` } : undefined,
          body: form,
        }
      );
      if (!response.ok) {
        const body = (await response.json().catch(() => ({}))) as {
          detail?: string;
        };
        throw new Error(body.detail || `Upload failed (${response.status})`);
      }
      setFile(null);
      setVersionLabel("");
      await loadDetail(selected);
    } catch (e) {
      setFormError(e instanceof Error ? e.message : "Upload failed");
    } finally {
      setUploading(false);
    }
  }

  return (
    <div>
      <PageHeader
        title="Sources"
        description="Register reference material, upload documents and inspect extracted chunks."
      />
      <ErrorAlert message={error} />
      <ErrorAlert message={formError} />

      <div className="grid gap-6 lg:grid-cols-[360px_1fr]">
        <div className="h-fit rounded-xl border bg-card p-5 shadow-sm">
          <h2 className="mb-4 font-semibold">Register source</h2>
          <form onSubmit={createSource} className="space-y-4">
            <FormField label="Title" htmlFor="source-title">
              <Input
                id="source-title"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="NCERT Class 12 History"
                required
              />
            </FormField>
            <FormField label="Type" htmlFor="source-type">
              <Select
                id="source-type"
                value={sourceType}
                onChange={(e) => setSourceType(e.target.value)}
              >
                {TYPES.map((type) => (
                  <option key={type} value={type}>
                    {type}
                  </option>
                ))}
              </Select>
            </FormField>
            <div className="grid grid-cols-2 gap-3">
              <FormField label="Publisher" htmlFor="source-publisher">
                <Input
                  id="source-publisher"
                  value={publisher}
                  onChange={(e) => setPublisher(e.target.value)}
                  placeholder="NCERT"
                />
              </FormField>
              <FormField label="Edition" htmlFor="source-edition">
                <Input
                  id="source-edition"
                  value={edition}
                  onChange={(e) => setEdition(e.target.value)}
                  placeholder="2020"
                />
              </FormField>
            </div>
            <FormField label="Description" htmlFor="source-description">
              <Textarea
                id="source-description"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Optional"
              />
            </FormField>
            <Button type="submit" className="w-full" disabled={saving}>
              {saving ? "Saving…" : "Register source"}
            </Button>
          </form>
        </div>

        <div>
          {loading ? (
            <div className="flex justify-center py-16 text-muted-foreground">
              <Spinner className="mr-2" /> Loading sources…
            </div>
          ) : total === 0 ? (
            <EmptyState
              title="No sources yet"
              description="Register a source to upload reference documents."
            />
          ) : (
            <DataTable headers={["Title", "Type", "Publisher", "Status", ""]}>
              {sources.map((source) => (
                <tr key={source.id} className="hover:bg-muted/40">
                  <td className="px-4 py-3 font-medium">{source.title}</td>
                  <td className="px-4 py-3 text-xs text-muted-foreground">
                    {source.source_type}
                  </td>
                  <td className="px-4 py-3 text-xs text-muted-foreground">
                    {source.publisher || "—"}
                  </td>
                  <td className="px-4 py-3">
                    <Badge variant={source.is_active ? "default" : "secondary"}>
                      {source.is_active ? "Active" : "Retired"}
                    </Badge>
                    {source.is_disputed && (
                      <Badge variant="destructive" className="ml-2">
                        Disputed
                      </Badge>
                    )}
                  </td>
                  <td className="px-4 py-3 text-right">
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => {
                        setSelected(source);
                        void loadDetail(source);
                      }}
                    >
                      Documents
                    </Button>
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
              itemLabel="sources"
              onSkipChange={setSkip}
              onLimitChange={setLimit}
            />
          )}

          {selected && (
            <div className="mt-6 rounded-xl border bg-card p-5 shadow-sm">
              <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
                <h3 className="font-semibold">{selected.title}</h3>
                <span className="text-xs text-muted-foreground">
                  {versions.length} version{versions.length === 1 ? "" : "s"}
                </span>
              </div>

              <form
                onSubmit={uploadDocument}
                className="mb-5 flex flex-wrap items-end gap-3 rounded-lg border bg-muted/20 p-3"
              >
                <FormField label="Document" htmlFor="source-file">
                  <input
                    id="source-file"
                    type="file"
                    accept=".txt,.md,.csv,.json,.html"
                    onChange={(e) => setFile(e.target.files?.[0] ?? null)}
                    className="text-sm"
                  />
                </FormField>
                <FormField label="Version label" htmlFor="source-version">
                  <Input
                    id="source-version"
                    value={versionLabel}
                    onChange={(e) => setVersionLabel(e.target.value)}
                    placeholder="auto"
                  />
                </FormField>
                <Button type="submit" disabled={uploading || !file}>
                  {uploading ? "Uploading…" : "Upload"}
                </Button>
              </form>

              {chunkTotal === 0 ? (
                <p className="text-sm text-muted-foreground">
                  No chunks extracted yet. Upload a text-based document (.txt, .md).
                </p>
              ) : (
                <>
                  <ul className="space-y-2">
                    {chunks.map((chunk) => (
                      <li
                        key={chunk.id}
                        className="rounded-md border bg-background p-3 text-sm"
                      >
                        <div className="mb-1 text-xs text-muted-foreground">
                          Chunk {chunk.chunk_index + 1} · {chunk.token_count} tokens
                        </div>
                        <p className="whitespace-pre-wrap">{chunk.content}</p>
                      </li>
                    ))}
                  </ul>
                  <Pagination
                    skip={chunkSkip}
                    limit={10}
                    total={chunkTotal}
                    itemLabel="chunks"
                    pageSizes={[10]}
                    onSkipChange={(next) => void loadDetail(selected, next)}
                    onLimitChange={() => undefined}
                  />
                </>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

async function fetchJson<T>(path: string, init: RequestInit): Promise<T> {
  const token = getAccessToken();
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(init.headers as Record<string, string> | undefined),
    },
  });
  if (!response.ok) {
    const body = (await response.json().catch(() => ({}))) as { detail?: string };
    throw new Error(body.detail || `Request failed (${response.status})`);
  }
  return response.json() as Promise<T>;
}
