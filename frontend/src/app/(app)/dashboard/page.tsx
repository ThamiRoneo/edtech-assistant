'use client';

import { useEffect, useState } from "react";
import dynamic from "next/dynamic";
import Link from "next/link";
import api from "@/lib/api";

const StatCard = dynamic(() => import("@/components/StatCard"), {
  loading: () => <div className="h-24 rounded-xl border border-border bg-surface animate-pulse" />,
});

const MasteryTrack = dynamic(() => import("@/components/MasteryTrack"), {
  loading: () => <div className="h-48 rounded-xl border border-border bg-surface animate-pulse" />,
});

type SummaryTopic = {
  id?: string;
  topic_id?: string;
  name?: string;
  topic?: string;
  score?: number;
  attempts?: number;
  gap?: boolean;
  mastered?: boolean;
};

type RecentSubmission = {
  id: string;
  topic_name?: string | null;
  topic_id?: string | null;
  status?: string;
  total_score?: number | null;
  max_score?: number | null;
  created_at?: string | null;
};

type DashboardSummary = {
  overall_mastery: number;
  topics_mastered: number;
  topics_tracked: number;
  gap_count: number;
  submissions_graded: number;
  topics: SummaryTopic[];
  recent_submissions: RecentSubmission[];
};

function formatDate(value?: string | null): string {
  if (!value) return "";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleDateString();
}

export default function Dashboard() {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let alive = true;
    api
      .get("/dashboard/summary")
      .then((res) => {
        if (!alive) return;
        setSummary(res.data as DashboardSummary);
      })
      .catch(() => {
        if (!alive) return;
        setError("Unable to load your progress right now. Please try again shortly.");
      });
    return () => {
      alive = false;
    };
  }, []);

  const loading = summary === null && !error;
  const topics = (summary?.topics ?? []).map((t) => ({
    id: t.id ?? t.topic_id ?? t.name ?? t.topic ?? "",
    name: t.name ?? t.topic ?? "Topic",
    score: t.score ?? 0,
    gap: t.gap,
  }));
  const recent = summary?.recent_submissions ?? [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Your progress</h1>
        <p className="text-sm text-muted mt-0.5">
          Here is where you stand across the curriculum today.
        </p>
      </div>

      {error && (
        <div className="rounded-lg border border-danger/30 bg-danger/5 p-3 text-sm text-danger">
          {error}
        </div>
      )}

      {loading ? (
        <>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4" aria-hidden="true">
            <div className="h-24 rounded-xl border border-border bg-surface animate-pulse" />
            <div className="h-24 rounded-xl border border-border bg-surface animate-pulse" />
            <div className="h-24 rounded-xl border border-border bg-surface animate-pulse" />
            <div className="h-24 rounded-xl border border-border bg-surface animate-pulse" />
          </div>
          <div className="h-48 rounded-xl border border-border bg-surface animate-pulse" aria-hidden="true" />
        </>
      ) : summary ? (
        <>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            <StatCard
              label="Overall mastery"
              value={`${Math.round((summary.overall_mastery ?? 0) * 100)}%`}
              hint="across all topics"
            />
            <StatCard
              label="Topics mastered"
              value={summary.topics_mastered}
              hint={`of ${summary.topics_tracked} tracked`}
            />
            <StatCard label="Gap areas" value={summary.gap_count} hint="needs attention" trend="down" />
            <StatCard label="Submissions graded" value={summary.submissions_graded} hint="graded" trend="up" />
          </div>

          <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
            <div className="xl:col-span-2">
              {topics.length === 0 ? (
                <div className="rounded-xl border border-dashed border-border bg-surface/60 p-10 text-center">
                  <p className="text-sm text-muted">
                    No topics tracked yet. Submit some work to start building your mastery.
                  </p>
                  <Link
                    href="/submit"
                    className="mt-3 inline-flex items-center rounded-lg bg-primary px-4 py-2 text-sm font-semibold text-white hover:bg-primary-600"
                  >
                    Start with Submit
                  </Link>
                </div>
              ) : (
                <MasteryTrack topics={topics} />
              )}
            </div>

            <div className="rounded-xl border border-border bg-surface p-4">
                <div className="flex items-center justify-between mb-3">
                  <h3 className="text-sm font-semibold">Recent submissions</h3>
                  <Link href="/submissions" className="text-xs font-semibold text-primary hover:underline">
                    View all
                  </Link>
                </div>
                {recent.length === 0 ? (
                  <p className="text-sm text-muted">No submissions yet.</p>
                ) : (
                  <ul className="divide-y divide-border">
                    {recent.map((r) => (
                      <li key={r.id} className="py-3 first:pt-0 last:pb-0">
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-sm font-medium">{r.topic_name ?? "General"}</span>
                          <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-primary/10 text-primary">
                            {r.status ?? ""}
                          </span>
                        </div>
                        <div className="flex items-center justify-between mt-1">
                          <span className="text-xs text-muted">
                            {r.total_score != null ? `${r.total_score}/${r.max_score ?? ""}` : r.status ?? ""}
                          </span>
                          <span className="text-xs text-muted">{formatDate(r.created_at)}</span>
                        </div>
                      </li>
                    ))}
                  </ul>
                )}
            </div>
          </div>
        </>
      ) : null}

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <Action
          href="/submit"
          title="Submit work"
          desc="Type a solution or upload a photo. Get rubric-grounded feedback."
          accent
        />
        <Action
          href="/mastery"
          title="Close your gaps"
          desc="Target the topics holding your mastery back."
        />
        <Action
          href="/assess"
          title="Take a practice test"
          desc="Adaptive questions sized to where you actually are."
        />
      </div>
    </div>
  );
}

function Action({
  href,
  title,
  desc,
  accent,
}: {
  href: string;
  title: string;
  desc: string;
  accent?: boolean;
}) {
  return (
    <a
      href={href}
      className={`block rounded-xl border p-4 transition-colors hover:-translate-y-0.5 transition-transform ${
        accent
          ? "border-primary bg-primary text-white"
          : "border-border bg-surface hover:border-primary/40"
      }`}
    >
      <div className="text-sm font-semibold">{title}</div>
      <p className={`mt-1 text-xs ${accent ? "text-white/80" : "text-muted"}`}>
        {desc}
      </p>
    </a>
  );
}
