"use client";

export const dynamic = "force-dynamic";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  apiFetchPage,
  type SessionUser,
  fetchCurrentUser,
} from "@/lib/api";
import { PageHeader, StatCard } from "@/components/admin/ui";
import { ErrorAlert, Spinner } from "@/components/ui/badge";
import {
  BookOpen,
  GraduationCap,
  ListTree,
  Users,
  ArrowRight,
} from "lucide-react";

interface Exam {
  id: string;
  code: string;
  name: string;
  is_active: boolean;
}
interface Subject {
  id: string;
  code: string;
  name: string;
}
interface Topic {
  id: string;
  name: string;
}
interface UserRow {
  id: string;
  email: string;
  is_active: boolean;
}

export default function AdminDashboardPage() {
  const [user, setUser] = useState<SessionUser | null>(null);
  const [exams, setExams] = useState<Exam[]>([]);
  const [users, setUsers] = useState<UserRow[]>([]);
  const [topicCount, setTopicCount] = useState(0);
  const [examTotal, setExamTotal] = useState(0);
  const [subjectTotal, setSubjectTotal] = useState(0);
  const [userTotal, setUserTotal] = useState(0);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      try {
        const me = await fetchCurrentUser();
        setUser(me);
        const [examPage, subjectPage, userPage] = await Promise.all([
          apiFetchPage<Exam>("/api/v1/exams?limit=100"),
          apiFetchPage<Subject>("/api/v1/subjects?limit=100"),
          apiFetchPage<UserRow>("/api/v1/users?limit=100"),
        ]);
        setExams(examPage.items);
        setExamTotal(examPage.total);
        setSubjectTotal(subjectPage.total);
        setUsers(userPage.items);
        setUserTotal(userPage.total);

        let topics = 0;
        for (const s of subjectPage.items) {
          try {
            const list = await apiFetchPage<Topic>(
              `/api/v1/topics?subject_id=${s.id}&limit=100`
            );
            topics += list.total;
          } catch {
            /* skip subject without access */
          }
        }
        setTopicCount(topics);
      } catch (e) {
        setError(e instanceof Error ? e.message : "Failed to load dashboard");
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center py-24 text-muted-foreground">
        <Spinner className="mr-2" /> Loading stats…
      </div>
    );
  }

  const activeExams = exams.filter((e) => e.is_active).length;
  const activeUsers = users.filter((u) => u.is_active).length;

  return (
    <div>
      <PageHeader
        title="Admin dashboard"
        description={`Welcome back, ${user?.display_alias || user?.email || "admin"}. Manage examinations, content, and users.`}
      />
      <ErrorAlert message={error} />

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          label="Exams"
          value={examTotal}
          hint={`${activeExams} active on this page`}
        />
        <StatCard label="Subjects" value={subjectTotal} />
        <StatCard label="Topics" value={topicCount} />
        <StatCard
          label="Users"
          value={userTotal}
          hint={`${activeUsers} active on this page`}
        />
      </div>

      <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { href: "/admin/exams", label: "Manage exams", icon: GraduationCap },
          { href: "/admin/subjects", label: "Manage subjects", icon: BookOpen },
          { href: "/admin/topics", label: "Manage topics", icon: ListTree },
          { href: "/admin/users", label: "Manage users", icon: Users },
        ].map((item) => {
          const Icon = item.icon;
          return (
            <Link
              key={item.href}
              href={item.href}
              className="group rounded-xl border bg-card p-5 shadow-sm transition hover:border-primary/40 hover:shadow"
            >
              <div className="flex items-center justify-between">
                <span className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary/10 text-primary">
                  <Icon className="h-5 w-5" />
                </span>
                <ArrowRight className="h-4 w-4 text-muted-foreground transition group-hover:translate-x-0.5 group-hover:text-primary" />
              </div>
              <p className="mt-3 font-medium">{item.label}</p>
            </Link>
          );
        })}
      </div>
    </div>
  );
}
