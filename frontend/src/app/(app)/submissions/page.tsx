"use client";

import { useEffect, useState } from "react";
import api from "@/lib/api";

type Criterion = {
  name?: string;
  score?: number;
  max?: number;
  comment?: string;
};

type SubmissionRow = {
  id: string;
  topic_id?: string | null;
  topic_name?: string | null;
  status?: string;
  total_score?: number | null;
  max_score?: number | null;
  created_at?: string | null;
};

type Mark = {
  total_score?: number | null;
  max_score?: number | null;
  feedback?: string | null;
  scores?: Criterion[] | null;
};

type Pagination = {
  page: number;
  total_pages: number;
  total_items: number;
};

function formatDate(value?: string | null): string {
  if (!value) return "";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleDateString();
}

function statusClass(status?: string): string {
  if (status === "graded") return "bg-success/10 text-success";
  if (status === "failed") return "bg-danger/10 text-danger";
  if (status === "needs_review") return "bg-warning/10 text-warning";
  return "bg-primary/10 text-primary";
}

function errorStatus(error: unknown): number | undefined {
  if (typeof error === "object" && error !== null && "response" in error) {
    return (error as { response?: { status?: number } }).response?.status;
  }
  return undefined;
}

export default function Submissions() {
  const [rows, setRows] = useState<SubmissionRow[]>([]);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [totalItems, setTotalItems] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [expandedId, setExpandedId] = useState<string | null>(null);
  const [mark, setMark] = useState<Mark | null>(null);
  const [markLoading, setMarkLoading] = useState(false);
  const [markNotFound, setMarkNotFound] = useState(false);
  const [markError, setMarkError] = useState<string | null>(null);

  useEffect(() => {
    let alive = true;
    api
      .get("/submissions/", { params: { page, page_size: 20 } })
      .then((res) => {
        if (!alive) return;
        setError(null);
        const data = Array.isArray(res.data?.data) ? (res.data.data as SubmissionRow[]) : [];
        const pagination = (res.data?.pagination ?? {}) as Partial<Pagination>;
        setRows(data);
        setTotalPages(typeof pagination.total_pages === "number" ? pagination.total_pages : 1);
        setTotalItems(typeof pagination.total_items === "number" ? pagination.total_items : data.length);
        if (typeof pagination.page === "number") setPage(pagination.page);
      })
      .catch(() => {
        if (!alive) return;
        setError("Unable to load your submissions right now. Please try again shortly.");
        setRows([]);
      })
      .finally(() => {
        if (alive) setLoading(false);
      });
    return () => {
      alive = false;
    };
  }, [page]);

  function goToPage(next: number) {
    setLoading(true);
    setError(null);
    setPage(next);
  }

  async function toggleRow(id: string) {
    if (expandedId === id) {
      setExpandedId(null);
      setMark(null);
      setMarkNotFound(false);
      setMarkError(null);
      return;
    }
    setExpandedId(id);
    setMark(null);
    setMarkNotFound(false);
    setMarkError(null);
    setMarkLoading(true);
    try {
      const res = await api.get(`/submissions/${id}/mark`);
      setMark(res.data as Mark);
    } catch (e: unknown) {
      if (errorStatus(e) === 404) {
        setMarkNotFound(true);
      } else {
        setMarkError("Unable to load grading details for this submission.");
      }
    } finally {
      setMarkLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Submissions</h1>
        <p className="text-sm text-muted mt-0.5">
          Your submitted work and grading results. Select a submission to see its feedback.
        </p>
      </div>

      {loading ? (
        <div className="space-y-3" aria-hidden="true">
          <div className="h-16 rounded-xl border border-border bg-surface animate-pulse" />
          <div className="h-16 rounded-xl border border-border bg-surface animate-pulse" />
          <div className="h-16 rounded-xl border border-border bg-surface animate-pulse" />
        </div>
      ) : error ? (
        <div className="rounded-lg border border-danger/30 bg-danger/5 p-3 text-sm text-danger">
          {error}
        </div>
      ) : rows.length === 0 ? (
        <div className="rounded-xl border border-dashed border-border bg-surface/60 p-10 text-center">
          <p className="text-sm text-muted">No submissions yet.</p>
        </div>
      ) : (
        <>
          <div className="rounded-xl border border-border bg-surface">
            <ul className="divide-y divide-border">
              {rows.map((row) => {
                const expanded = expandedId === row.id;
                return (
                  <li key={row.id}>
                    <button
                      type="button"
                      onClick={() => toggleRow(row.id)}
                      aria-expanded={expanded}
                      className="flex w-full items-center justify-between gap-3 px-4 py-3 text-left hover:bg-primary/5"
                    >
                      <span className="flex min-w-0 flex-col gap-0.5">
                        <span className="truncate text-sm font-medium">
                          {row.topic_name ?? row.topic_id ?? "General"}
                        </span>
                        <span className="text-xs text-muted">{formatDate(row.created_at)}</span>
                      </span>
                      <span className="flex shrink-0 items-center gap-3">
                        {row.total_score != null && (
                          <span className="text-sm font-semibold">
                            {row.total_score}/{row.max_score ?? ""}
                          </span>
                        )}
                        <span
                          className={`text-xs font-semibold px-2 py-0.5 rounded-full ${statusClass(row.status)}`}
                        >
                          {row.status ?? ""}
                        </span>
                      </span>
                    </button>

                    {expanded && (
                      <div className="border-t border-border bg-background/60 px-4 py-3">
                        {markLoading ? (
                          <p className="text-sm text-muted">Loading grading details…</p>
                        ) : markNotFound ? (
                          <p className="text-sm text-muted">Not graded yet</p>
                        ) : markError ? (
                          <p className="text-sm text-danger">{markError}</p>
                        ) : mark ? (
                          <div className="space-y-2">
                            {(mark.total_score != null || mark.max_score != null) && (
                              <p className="text-sm font-semibold">
                                {mark.total_score ?? 0} / {mark.max_score ?? 0}
                              </p>
                            )}
                            {mark.feedback && (
                              <p className="text-sm text-muted whitespace-pre-wrap">{mark.feedback}</p>
                            )}
                            {Array.isArray(mark.scores) && mark.scores.length > 0 && (
                              <ul className="space-y-1.5">
                                {mark.scores.map((criterion, idx) => (
                                  <li key={idx} className="text-sm">
                                    <span className="font-medium">{criterion.name ?? `Criterion ${idx + 1}`}</span>
                                    {criterion.score != null && (
                                      <span className="text-muted">
                                        {" "}
                                        {criterion.score}/{criterion.max ?? ""}
                                      </span>
                                    )}
                                    {criterion.comment && (
                                      <span className="block text-xs text-muted">{criterion.comment}</span>
                                    )}
                                  </li>
                                ))}
                              </ul>
                            )}
                          </div>
                        ) : (
                          <p className="text-sm text-muted">Not graded yet</p>
                        )}
                      </div>
                    )}
                  </li>
                );
              })}
            </ul>
          </div>

          <div className="flex items-center justify-between">
            <button
              type="button"
              onClick={() => goToPage(Math.max(1, page - 1))}
              disabled={loading || page <= 1}
              className="inline-flex items-center rounded-lg border border-border bg-surface px-4 py-2 text-sm font-semibold hover:border-primary/40 disabled:opacity-50"
            >
              Previous
            </button>
            <span className="text-xs text-muted">
              Page {page} of {Math.max(totalPages, 1)} ({totalItems} submissions)
            </span>
            <button
              type="button"
              onClick={() => goToPage(page + 1)}
              disabled={loading || page >= totalPages}
              className="inline-flex items-center rounded-lg border border-border bg-surface px-4 py-2 text-sm font-semibold hover:border-primary/40 disabled:opacity-50"
            >
              Next
            </button>
          </div>
        </>
      )}
    </div>
  );
}
