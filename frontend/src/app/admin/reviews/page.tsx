"use client";

export const dynamic = "force-dynamic";

import { useCallback, useEffect, useState } from "react";
import { apiFetch, apiFetchPage } from "@/lib/api";
import {
  PageHeader,
  DataTable,
  Pagination,
} from "@/components/admin/ui";
import { Badge, EmptyState, ErrorAlert, Spinner } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Select } from "@/components/ui/select";

interface Version {
  id: string;
  version_number: number;
  question_text: string;
  difficulty: string;
  approval_status: string;
  explanation?: string | null;
}

interface Review {
  id: string;
  version_id: string;
  decision: string;
  notes?: string | null;
  reviewed_at?: string | null;
  created_at: string;
  question_id?: string | null;
  exam_id?: string | null;
  question_text?: string | null;
  version_number?: number | null;
  version?: Version | null;
}

const DECISIONS = ["pending", "approved", "rejected", "changes_requested", "all"];

export default function AdminReviewsPage() {
  const [reviews, setReviews] = useState<Review[]>([]);
  const [total, setTotal] = useState(0);
  const [skip, setSkip] = useState(0);
  const [limit, setLimit] = useState(25);
  const [decision, setDecision] = useState("pending");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [busyId, setBusyId] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const page = await apiFetchPage<Review>(
        `/api/v1/question-reviews?decision=${decision}&skip=${skip}&limit=${limit}`
      );
      setReviews(page.items);
      setTotal(page.total);
      setError("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load reviews");
    } finally {
      setLoading(false);
    }
  }, [decision, skip, limit]);

  useEffect(() => {
    void load();
  }, [load]);

  async function decide(
    review: Review,
    verdict: "approved" | "rejected" | "changes_requested"
  ) {
    const notes = window.prompt(
      verdict === "approved"
        ? "Optional approval notes"
        : "Reason / requested changes (optional)",
      ""
    );
    if (notes === null) return;
    setBusyId(review.id);
    setError("");
    try {
      await apiFetch(`/api/v1/question-reviews/${review.id}/decision`, {
        method: "POST",
        body: JSON.stringify({
          decision: verdict,
          notes: notes.trim() || null,
          publish: verdict === "approved",
        }),
      });
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Decision failed");
    } finally {
      setBusyId(null);
    }
  }

  return (
    <div>
      <PageHeader
        title="Review queue"
        description="Approve, reject or request corrections on submitted question versions."
      />
      <ErrorAlert message={error} />

      <div className="mb-3 flex items-center gap-2">
        <Select
          value={decision}
          onChange={(e) => {
            setDecision(e.target.value);
            setSkip(0);
          }}
          aria-label="Filter reviews by decision"
          className="w-52"
        >
          {DECISIONS.map((value) => (
            <option key={value} value={value}>
              {value === "all" ? "All decisions" : value}
            </option>
          ))}
        </Select>
        <span className="text-xs text-muted-foreground">
          {total} review{total === 1 ? "" : "s"}
        </span>
      </div>

      {loading ? (
        <div className="flex justify-center py-16 text-muted-foreground">
          <Spinner className="mr-2" /> Loading reviews…
        </div>
      ) : total === 0 ? (
        <EmptyState
          title="Nothing to review"
          description="Submitted question versions will appear here."
        />
      ) : (
        <DataTable headers={["Question", "Version", "Submitted", "Status", ""]}>
          {reviews.map((review) => (
            <tr key={review.id} className="hover:bg-muted/40">
              <td className="max-w-md px-4 py-3">
                <div className="truncate font-medium">
                  {review.question_text ?? review.version?.question_text ?? "—"}
                </div>
                {review.version?.explanation && (
                  <div className="truncate text-xs text-muted-foreground">
                    {review.version.explanation}
                  </div>
                )}
              </td>
              <td className="px-4 py-3 text-xs text-muted-foreground">
                v{review.version_number ?? review.version?.version_number ?? 1} ·{" "}
                {review.version?.difficulty ?? "—"}
              </td>
              <td className="px-4 py-3 text-xs text-muted-foreground">
                {new Date(review.created_at).toLocaleString()}
              </td>
              <td className="px-4 py-3">
                <Badge
                  variant={
                    review.decision === "approved"
                      ? "default"
                      : review.decision === "rejected"
                        ? "destructive"
                        : "secondary"
                  }
                >
                  {review.decision}
                </Badge>
              </td>
              <td className="px-4 py-3">
                {review.decision === "pending" ? (
                  <div className="flex flex-wrap justify-end gap-2">
                    <Button
                      size="sm"
                      disabled={busyId === review.id}
                      onClick={() => decide(review, "approved")}
                    >
                      Approve
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      disabled={busyId === review.id}
                      onClick={() => decide(review, "changes_requested")}
                    >
                      Request changes
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      disabled={busyId === review.id}
                      onClick={() => decide(review, "rejected")}
                    >
                      Reject
                    </Button>
                  </div>
                ) : (
                  <div className="text-right text-xs text-muted-foreground">
                    {review.notes || "No notes"}
                  </div>
                )}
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
          itemLabel="reviews"
          onSkipChange={setSkip}
          onLimitChange={setLimit}
        />
      )}
    </div>
  );
}
