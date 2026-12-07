"use client";

export const dynamic = "force-dynamic";

import { useCallback, useEffect, useState } from "react";
import {
  Award,
  CalendarCheck,
  Crosshair,
  Flag,
  Flame,
  Medal,
  Star,
  Target,
  TrendingUp,
  Trophy,
  Zap,
} from "lucide-react";
import { apiFetch, apiFetchPage } from "@/lib/api";
import { StudentHeader } from "@/components/student-header";
import { Badge, ErrorAlert, Spinner } from "@/components/ui/badge";
import { Select } from "@/components/ui/select";
import { cn } from "@/lib/utils";
import type {
  GamificationSummary,
  Leaderboard,
  LeaderboardEntry,
} from "@/lib/gamification";

const ICONS: Record<string, React.ComponentType<{ className?: string }>> = {
  flag: Flag,
  zap: Zap,
  medal: Medal,
  target: Target,
  crosshair: Crosshair,
  star: Star,
  "trending-up": TrendingUp,
  flame: Flame,
  "calendar-check": CalendarCheck,
};

const CATEGORIES = [
  { value: "overall", label: "Overall" },
  { value: "accuracy", label: "Accuracy" },
  { value: "improvement", label: "Improvement" },
  { value: "consistency", label: "Consistency" },
];

interface ExamRef {
  id: string;
  name: string;
}

export default function AchievementsPage() {
  const [summary, setSummary] = useState<GamificationSummary | null>(null);
  const [exams, setExams] = useState<ExamRef[]>([]);
  const [examId, setExamId] = useState("");
  const [category, setCategory] = useState("overall");
  const [board, setBoard] = useState<Leaderboard | null>(null);
  const [loading, setLoading] = useState(true);
  const [boardLoading, setBoardLoading] = useState(false);
  const [error, setError] = useState("");

  const loadBoard = useCallback(async () => {
    setBoardLoading(true);
    try {
      const params = new URLSearchParams({ category, limit: "10" });
      if (examId) params.set("exam_id", examId);
      const data = await apiFetch<Leaderboard>(
        `/api/v1/gamification/leaderboards?${params.toString()}`
      );
      setBoard(data);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load leaderboard");
    } finally {
      setBoardLoading(false);
    }
  }, [category, examId]);

  useEffect(() => {
    void (async () => {
      setLoading(true);
      try {
        const [summaryData, examPage] = await Promise.all([
          apiFetch<GamificationSummary>("/api/v1/gamification/summary"),
          apiFetchPage<ExamRef>("/api/v1/exams?limit=100"),
        ]);
        setSummary(summaryData);
        setExams(examPage.items);
      } catch (e) {
        setError(e instanceof Error ? e.message : "Failed to load achievements");
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  useEffect(() => {
    void loadBoard();
  }, [loadBoard]);

  const awarded = new Set(
    summary?.awards.map((award) => award.badge.code) || []
  );

  return (
    <div className="min-h-screen bg-muted/40">
      <StudentHeader />
      <main className="mx-auto max-w-6xl px-4 py-6">
        <div className="mb-6">
          <h1 className="text-2xl font-bold tracking-tight">Achievements</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Consistency and improvement count as much as high scores.
          </p>
        </div>
        <ErrorAlert message={error} />

        {loading ? (
          <div className="flex justify-center py-20">
            <Spinner />
          </div>
        ) : (
          <>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <Stat
                label="Current streak"
                value={`${summary?.streak.current_streak ?? 0} day(s)`}
                icon={<Flame className="h-5 w-5 text-orange-500" />}
              />
              <Stat
                label="Longest streak"
                value={`${summary?.streak.longest_streak ?? 0} day(s)`}
                icon={<Trophy className="h-5 w-5 text-amber-500" />}
              />
              <Stat
                label="Practice days"
                value={summary?.streak.total_practice_days ?? 0}
                icon={<CalendarCheck className="h-5 w-5 text-emerald-600" />}
              />
              <Stat
                label="Badges earned"
                value={`${awarded.size}/${summary?.badges.length ?? 0}`}
                icon={<Award className="h-5 w-5 text-primary" />}
              />
            </div>

            <section className="mt-8">
              <h2 className="mb-3 text-lg font-semibold">Badges</h2>
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                {(summary?.badges || []).map((badge) => {
                  const Icon = ICONS[badge.icon] || Award;
                  const earned = badge.awarded;
                  return (
                    <div
                      key={badge.id}
                      className={cn(
                        "rounded-xl border bg-card p-4 shadow-sm",
                        !earned && "opacity-60"
                      )}
                    >
                      <div className="flex items-start gap-3">
                        <span
                          className={cn(
                            "flex h-10 w-10 shrink-0 items-center justify-center rounded-full",
                            earned
                              ? "bg-primary/10 text-primary"
                              : "bg-muted text-muted-foreground"
                          )}
                        >
                          <Icon className="h-5 w-5" />
                        </span>
                        <div className="min-w-0">
                          <div className="flex flex-wrap items-center gap-2">
                            <p className="font-semibold">{badge.name}</p>
                            {earned && <Badge>Earned</Badge>}
                          </div>
                          <p className="mt-1 text-sm text-muted-foreground">
                            {badge.description}
                          </p>
                          <p className="mt-2 text-xs uppercase tracking-wide text-muted-foreground">
                            {badge.category}
                          </p>
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            </section>

            <section className="mt-8">
              <div className="mb-3 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
                <div>
                  <h2 className="text-lg font-semibold">Leaderboards</h2>
                  <p className="text-sm text-muted-foreground">
                    Aliases only; scores and correctness are never changed.
                  </p>
                </div>
                <div className="flex flex-col gap-2 sm:flex-row">
                  <Select
                    value={examId}
                    onChange={(event) => setExamId(event.target.value)}
                    aria-label="Filter leaderboard by exam"
                  >
                    <option value="">All exams</option>
                    {exams.map((exam) => (
                      <option key={exam.id} value={exam.id}>
                        {exam.name}
                      </option>
                    ))}
                  </Select>
                  <Select
                    value={category}
                    onChange={(event) => setCategory(event.target.value)}
                    aria-label="Leaderboard category"
                  >
                    {CATEGORIES.map((item) => (
                      <option key={item.value} value={item.value}>
                        {item.label}
                      </option>
                    ))}
                  </Select>
                </div>
              </div>

              <div className="overflow-hidden rounded-xl border bg-card shadow-sm">
                {boardLoading ? (
                  <div className="flex justify-center py-10">
                    <Spinner />
                  </div>
                ) : !board || board.entries.length === 0 ? (
                  <p className="p-8 text-center text-sm text-muted-foreground">
                    No completed tests yet. Take a test to join the leaderboard.
                  </p>
                ) : (
                  <table className="w-full text-sm">
                    <thead className="border-b bg-muted/50 text-left text-muted-foreground">
                      <tr>
                        <th className="px-4 py-3 font-medium">Rank</th>
                        <th className="px-4 py-3 font-medium">Student</th>
                        <th className="px-4 py-3 font-medium">Tests</th>
                        <th className="px-4 py-3 font-medium">Marks</th>
                        <th className="px-4 py-3 font-medium">Accuracy</th>
                        <th className="px-4 py-3 font-medium">Improvement</th>
                        <th className="px-4 py-3 font-medium">Streak</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y">
                      {board.entries.map((entry: LeaderboardEntry) => (
                        <tr key={`${entry.rank}-${entry.display_alias}`}>
                          <td className="px-4 py-3 font-semibold">#{entry.rank}</td>
                          <td className="px-4 py-3">{entry.display_alias}</td>
                          <td className="px-4 py-3">{entry.tests}</td>
                          <td className="px-4 py-3">{entry.marks_percentage}%</td>
                          <td className="px-4 py-3">{entry.accuracy}%</td>
                          <td className="px-4 py-3">+{entry.improvement}</td>
                          <td className="px-4 py-3">{entry.current_streak} day(s)</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </div>
            </section>
          </>
        )}
      </main>
    </div>
  );
}

function Stat({
  label,
  value,
  icon,
}: {
  label: string;
  value: string | number;
  icon: React.ReactNode;
}) {
  return (
    <div className="rounded-xl border bg-card p-5 shadow-sm">
      <div className="flex items-center justify-between">
        <p className="text-sm text-muted-foreground">{label}</p>
        {icon}
      </div>
      <p className="mt-2 text-2xl font-bold tracking-tight">{value}</p>
    </div>
  );
}
