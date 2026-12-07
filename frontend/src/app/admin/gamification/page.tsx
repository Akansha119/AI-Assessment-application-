"use client";

export const dynamic = "force-dynamic";

import { useCallback, useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";
import {
  PageHeader,
  DataTable,
  FormField,
  StatCard,
} from "@/components/admin/ui";
import { Badge as BadgeChip, ErrorAlert, Spinner } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import type { Badge, RecomputeResult } from "@/lib/gamification";

const CATEGORIES = [
  "completion",
  "accuracy",
  "improvement",
  "consistency",
  "special",
];

const CRITERIA = [
  "tests_completed",
  "accuracy",
  "perfect_score",
  "streak",
  "improvement",
  "practice_days",
];

interface EditState {
  threshold: number;
  min_tests: number;
  is_active: boolean;
}

export default function AdminGamificationPage() {
  const [badges, setBadges] = useState<Badge[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const [recomputing, setRecomputing] = useState(false);
  const [result, setResult] = useState<RecomputeResult | null>(null);
  const [edits, setEdits] = useState<Record<string, EditState>>({});

  const [code, setCode] = useState("");
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [icon, setIcon] = useState("award");
  const [category, setCategory] = useState("special");
  const [criteriaType, setCriteriaType] = useState("tests_completed");
  const [threshold, setThreshold] = useState(1);
  const [minTests, setMinTests] = useState(0);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const data = await apiFetch<Badge[]>("/api/v1/gamification/badges");
      setBadges(data);
      setEdits(
        Object.fromEntries(
          data.map((badge) => [
            badge.id,
            {
              threshold: badge.threshold,
              min_tests: badge.min_tests,
              is_active: badge.is_active,
            },
          ])
        )
      );
      setError("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load badges");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  async function createBadge(event: React.FormEvent) {
    event.preventDefault();
    setSaving(true);
    setError("");
    try {
      await apiFetch<Badge>("/api/v1/gamification/badges", {
        method: "POST",
        body: JSON.stringify({
          code: code.trim(),
          name: name.trim(),
          description: description.trim(),
          icon: icon.trim() || "award",
          category,
          criteria_type: criteriaType,
          threshold,
          min_tests: minTests,
        }),
      });
      setCode("");
      setName("");
      setDescription("");
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to create badge");
    } finally {
      setSaving(false);
    }
  }

  async function saveBadge(badge: Badge) {
    const edit = edits[badge.id];
    if (!edit) return;
    setSaving(true);
    setError("");
    try {
      await apiFetch<Badge>(`/api/v1/gamification/badges/${badge.id}`, {
        method: "PATCH",
        body: JSON.stringify(edit),
      });
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to update badge");
    } finally {
      setSaving(false);
    }
  }

  async function deleteBadge(badge: Badge) {
    setSaving(true);
    setError("");
    try {
      await apiFetch<void>(`/api/v1/gamification/badges/${badge.id}`, {
        method: "DELETE",
      });
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to delete badge");
    } finally {
      setSaving(false);
    }
  }

  async function recompute() {
    setRecomputing(true);
    setError("");
    try {
      const data = await apiFetch<RecomputeResult>(
        "/api/v1/gamification/recompute",
        { method: "POST" }
      );
      setResult(data);
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Recompute failed");
    } finally {
      setRecomputing(false);
    }
  }

  return (
    <div>
      <PageHeader
        title="Gamification rules"
        description="Badges, streaks and leaderboards are derived from stored results; scoring is never changed."
        actions={
          <Button onClick={recompute} disabled={recomputing} variant="outline">
            {recomputing ? <Spinner /> : null}
            Recompute awards
          </Button>
        }
      />
      <ErrorAlert message={error} />

      {result && (
        <div className="mb-4 grid gap-4 sm:grid-cols-2">
          <StatCard label="Students processed" value={result.students_processed} />
          <StatCard label="New awards granted" value={result.awards_granted} />
        </div>
      )}

      <div className="grid gap-6 xl:grid-cols-3">
        <form
          onSubmit={createBadge}
          className="space-y-4 rounded-xl border bg-card p-5 shadow-sm"
        >
          <h2 className="font-semibold">Create custom badge</h2>
          <FormField label="Code" htmlFor="badge-code" hint="lowercase_with_underscores">
            <Input
              id="badge-code"
              value={code}
              onChange={(event) => setCode(event.target.value)}
              placeholder="chapter_champion"
            />
          </FormField>
          <FormField label="Name" htmlFor="badge-name">
            <Input
              id="badge-name"
              value={name}
              onChange={(event) => setName(event.target.value)}
            />
          </FormField>
          <FormField label="Description" htmlFor="badge-description">
            <Textarea
              id="badge-description"
              value={description}
              onChange={(event) => setDescription(event.target.value)}
            />
          </FormField>
          <FormField label="Icon" htmlFor="badge-icon" hint="Lucide name, e.g. award, star, flame">
            <Input
              id="badge-icon"
              value={icon}
              onChange={(event) => setIcon(event.target.value)}
            />
          </FormField>
          <div className="grid grid-cols-2 gap-3">
            <FormField label="Category" htmlFor="badge-category">
              <Select
                id="badge-category"
                value={category}
                onChange={(event) => setCategory(event.target.value)}
              >
                {CATEGORIES.map((value) => (
                  <option key={value} value={value}>
                    {value}
                  </option>
                ))}
              </Select>
            </FormField>
            <FormField label="Criteria" htmlFor="badge-criteria">
              <Select
                id="badge-criteria"
                value={criteriaType}
                onChange={(event) => setCriteriaType(event.target.value)}
              >
                {CRITERIA.map((value) => (
                  <option key={value} value={value}>
                    {value}
                  </option>
                ))}
              </Select>
            </FormField>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <FormField label="Threshold" htmlFor="badge-threshold">
              <Input
                id="badge-threshold"
                type="number"
                min={0}
                value={threshold}
                onChange={(event) => setThreshold(Number(event.target.value))}
              />
            </FormField>
            <FormField label="Min tests" htmlFor="badge-min-tests">
              <Input
                id="badge-min-tests"
                type="number"
                min={0}
                value={minTests}
                onChange={(event) => setMinTests(Number(event.target.value))}
              />
            </FormField>
          </div>
          <Button type="submit" disabled={saving}>
            Create badge
          </Button>
        </form>

        <div className="xl:col-span-2">
          <h2 className="mb-3 font-semibold">Badge definitions</h2>
          {loading ? (
            <Spinner />
          ) : (
            <DataTable
              headers={["Badge", "Category", "Criteria", "Threshold", "Min", "Active", ""]}
            >
              {badges.map((badge) => {
                const edit = edits[badge.id];
                return (
                  <tr key={badge.id}>
                    <td className="px-4 py-3">
                      <p className="font-medium">{badge.name}</p>
                      <p className="text-xs text-muted-foreground">{badge.code}</p>
                    </td>
                    <td className="px-4 py-3">
                      <BadgeChip variant="secondary">{badge.category}</BadgeChip>
                    </td>
                    <td className="px-4 py-3 text-xs">{badge.criteria_type}</td>
                    <td className="px-4 py-3">
                      <Input
                        type="number"
                        min={0}
                        className="h-8 w-24"
                        value={edit?.threshold ?? badge.threshold}
                        onChange={(event) =>
                          setEdits((current) => ({
                            ...current,
                            [badge.id]: {
                              ...(current[badge.id] || {
                                threshold: badge.threshold,
                                min_tests: badge.min_tests,
                                is_active: badge.is_active,
                              }),
                              threshold: Number(event.target.value),
                            },
                          }))
                        }
                      />
                    </td>
                    <td className="px-4 py-3">
                      <Input
                        type="number"
                        min={0}
                        className="h-8 w-20"
                        value={edit?.min_tests ?? badge.min_tests}
                        onChange={(event) =>
                          setEdits((current) => ({
                            ...current,
                            [badge.id]: {
                              ...(current[badge.id] || {
                                threshold: badge.threshold,
                                min_tests: badge.min_tests,
                                is_active: badge.is_active,
                              }),
                              min_tests: Number(event.target.value),
                            },
                          }))
                        }
                      />
                    </td>
                    <td className="px-4 py-3">
                      <input
                        type="checkbox"
                        checked={edit?.is_active ?? badge.is_active}
                        onChange={(event) =>
                          setEdits((current) => ({
                            ...current,
                            [badge.id]: {
                              ...(current[badge.id] || {
                                threshold: badge.threshold,
                                min_tests: badge.min_tests,
                                is_active: badge.is_active,
                              }),
                              is_active: event.target.checked,
                            },
                          }))
                        }
                      />
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex gap-2">
                        <Button
                          type="button"
                          variant="outline"
                          onClick={() => void saveBadge(badge)}
                          disabled={saving}
                        >
                          Save
                        </Button>
                        {!badge.is_system && (
                          <Button
                            type="button"
                            variant="ghost"
                            onClick={() => void deleteBadge(badge)}
                            disabled={saving}
                          >
                            Delete
                          </Button>
                        )}
                      </div>
                    </td>
                  </tr>
                );
              })}
            </DataTable>
          )}
        </div>
      </div>
    </div>
  );
}
