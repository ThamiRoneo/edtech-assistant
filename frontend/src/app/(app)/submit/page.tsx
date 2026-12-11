"use client";

import { useEffect, useRef, useState } from "react";
import api from "@/lib/api";

type Topic = {
  topic_id?: string;
  topic?: string;
  score?: number;
};

type Mark = {
  total_score?: number | null;
  max_score?: number | null;
  feedback?: string | null;
  graded_by?: string | null;
  scores?: { name?: string; score?: number; max?: number; comment?: string }[] | null;
};

type UploadedImage = { name: string; key: string };

const MAX_IMAGES = 5;

const TERMINAL_STATUSES = new Set(["graded", "failed", "needs_review"]);

function errorMessage(error: unknown, fallback: string): string {
  const detail =
    typeof error === "object" && error !== null && "response" in error
      ? (error as { response?: { data?: { detail?: string } } }).response?.data?.detail
      : undefined;
  return detail || (error instanceof Error ? error.message : fallback);
}

export default function Submit() {
  const [text, setText] = useState("");
  const [topics, setTopics] = useState<Topic[]>([]);
  const [topicId, setTopicId] = useState("");
  const [loading, setLoading] = useState(false);
  const [status, setStatus] = useState<string | null>(null);
  const [mark, setMark] = useState<Mark | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [images, setImages] = useState<UploadedImage[]>([]);
  const [uploading, setUploading] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);
  const activeRef = useRef(true);

  useEffect(() => {
    activeRef.current = true;
    api
      .get("/mastery/")
      .then((res) => {
        const rows: Topic[] = Array.isArray(res.data?.data) ? res.data.data : [];
        if (!activeRef.current) return;
        setTopics(rows);
        if (rows[0]?.topic_id) setTopicId(rows[0].topic_id);
      })
      .catch(() => {
        // Topic selection is optional; the submission still works without it.
      });
    return () => {
      activeRef.current = false;
    };
  }, []);

  async function pollForGrade(submissionId: string) {
    for (let attempt = 0; attempt < 20; attempt += 1) {
      await new Promise((resolve) => setTimeout(resolve, 1500));
      if (!activeRef.current) return;

      const res = await api.get(`/submissions/${submissionId}`);
      const current = String(res.data?.status ?? "pending");
      setStatus(`Status: ${current}`);
      if (!TERMINAL_STATUSES.has(current)) continue;

      try {
        const markRes = await api.get(`/submissions/${submissionId}/mark`);
        if (activeRef.current) setMark(markRes.data as Mark);
      } catch {
        // Failed submissions may not have a mark.
      }
      return;
    }
    setStatus("Still grading — check this page again shortly.");
  }

  async function uploadFile(file: File): Promise<UploadedImage> {
    const presign = await api.post("/uploads/presigned", {
      filename: file.name,
      content_type: file.type,
    });
    const { upload_url: uploadUrl, key } = presign.data as {
      upload_url: string;
      key: string;
    };
    const put = await fetch(uploadUrl, {
      method: "PUT",
      headers: { "Content-Type": file.type },
      body: file,
    });
    if (!put.ok) throw new Error(`Upload failed for ${file.name} (${put.status})`);
    return { name: file.name, key };
  }

  async function onFilesSelected(files: FileList | null) {
    if (!files || files.length === 0) return;
    setError(null);
    setUploading(true);
    try {
      const room = Math.max(0, MAX_IMAGES - images.length);
      const chosen = Array.from(files).slice(0, room);
      const uploaded: UploadedImage[] = [];
      let uploadError: unknown = null;
      for (const file of chosen) {
        try {
          uploaded.push(await uploadFile(file));
        } catch (e: unknown) {
          uploadError = e;
        }
      }
      if (uploaded.length > 0) {
        setImages((prev) => [...prev, ...uploaded].slice(0, MAX_IMAGES));
      }
      if (uploadError) {
        setError(errorMessage(uploadError, "Unable to upload photo."));
      } else if (files.length > room) {
        setError(`Only ${MAX_IMAGES} images per submission.`);
      }
    } finally {
      setUploading(false);
    }
  }

  function removeImage(key: string) {
    setImages((prev) => prev.filter((img) => img.key !== key));
  }

  async function submit() {
    if (uploading) return;
    if (!text.trim() && images.length === 0) return;
    setLoading(true);
    setStatus(null);
    setMark(null);
    setError(null);
    try {
      const res = await api.post("/submissions/", {
        content_text: text,
        image_keys: images.map((img) => img.key),
        ...(topicId ? { topic_id: topicId } : {}),
      });
      setText("");
      setImages([]);
      setStatus(`Submitted (${res.data.status}). Waiting for grading…`);
      await pollForGrade(String(res.data.id));
    } catch (submitError: unknown) {
      setError(errorMessage(submitError, "Unable to submit."));
    } finally {
      if (activeRef.current) setLoading(false);
    }
  }

  return (
    <div className="max-w-2xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Submit your work</h1>
        <p className="text-sm text-muted mt-0.5">
          Type your solution. The grader checks it against the curriculum rubric
          and updates your mastery report.
        </p>
      </div>

      <div className="rounded-xl border border-border bg-surface p-4">
        <div className="flex items-center justify-between gap-3">
          <label className="text-xs font-semibold uppercase tracking-wide text-muted" htmlFor="topic">
            Topic
          </label>
          <select
            id="topic"
            value={topicId}
            onChange={(e) => setTopicId(e.target.value)}
            className="rounded-lg border border-border bg-background px-2 py-1 text-xs outline-none focus:ring-2 focus:ring-primary"
          >
            {topics.length === 0 && <option value="">General</option>}
            {topics.map((topic) => (
              <option key={topic.topic_id} value={topic.topic_id}>
                {topic.topic ?? "Topic"}
              </option>
            ))}
          </select>
        </div>

        <label className="mt-4 block text-xs font-semibold uppercase tracking-wide text-muted" htmlFor="solution">
          Your solution
        </label>
        <textarea
          id="solution"
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Type your math solution here. For example: To solve 3x + 5 = 20, subtract 5 from both sides…"
          rows={10}
          className="mt-2 w-full resize-y rounded-lg border border-border bg-background p-3 text-sm outline-none focus:ring-2 focus:ring-primary"
        />
        {images.length > 0 && (
          <ul className="mt-3 space-y-1.5">
            {images.map((img) => (
              <li
                key={img.key}
                className="flex items-center justify-between gap-2 rounded-lg border border-border bg-background px-3 py-1.5 text-xs"
              >
                <span className="truncate">{img.name}</span>
                <button
                  type="button"
                  onClick={() => removeImage(img.key)}
                  className="shrink-0 font-semibold text-muted hover:text-danger"
                  aria-label={`Remove ${img.name}`}
                >
                  Remove
                </button>
              </li>
            ))}
          </ul>
        )}
        <div className="mt-3 flex items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <input
              ref={fileRef}
              type="file"
              accept="image/*"
              multiple
              className="sr-only"
              onChange={(e) => {
                void onFilesSelected(e.currentTarget.files);
                e.currentTarget.value = "";
              }}
            />
            <button
              type="button"
              onClick={() => fileRef.current?.click()}
              disabled={uploading || images.length >= MAX_IMAGES}
              className="inline-flex items-center gap-1.5 rounded-lg border border-border px-3 py-1.5 text-xs text-muted hover:bg-primary/5 hover:text-foreground disabled:opacity-60"
            >
              <PhotoIcon /> {uploading ? "Uploading…" : "Upload photo"}
            </button>
            <span className="text-xs text-muted">Images are graded with your rubric</span>
          </div>
          <button
            onClick={submit}
            disabled={loading || uploading || (!text.trim() && images.length === 0)}
            className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-4 py-2 text-sm font-semibold text-white hover:bg-primary-600 disabled:opacity-50"
          >
            {loading ? "Grading…" : "Submit for grading"}
          </button>
        </div>
      </div>

      {status && (
        <div className="rounded-lg border border-border bg-surface p-3 text-sm text-muted">
          {status}
        </div>
      )}
      {error && (
        <div className="rounded-lg border border-danger/30 bg-danger/5 p-3 text-sm text-danger">
          {error}
        </div>
      )}
      {mark && (
        <div className="rounded-xl border border-border bg-surface p-4">
          <div className="flex items-center justify-between gap-3">
            <h2 className="text-sm font-semibold">Grade</h2>
            <span className="text-lg font-bold text-foreground">
              {mark.total_score ?? 0} / {mark.max_score ?? 0}
            </span>
          </div>
          {mark.graded_by === "unavailable" ? (
            <p className="mt-2 rounded-lg border border-warning/30 bg-warning/5 p-3 text-xs text-warning">
              {mark.feedback}
            </p>
          ) : (
            <p className="mt-2 text-sm text-muted">{mark.feedback}</p>
          )}
          {Array.isArray(mark.scores) && mark.scores.length > 0 && (
            <ul className="mt-3 space-y-2 border-t border-border/60 pt-3">
              {mark.scores.map((s, i) => (
                <li key={`${s.name ?? "criterion"}-${i}`} className="flex items-start justify-between gap-3 text-sm">
                  <div>
                    <span className="font-medium">{s.name ?? "Criterion"}</span>
                    {s.comment && <p className="mt-0.5 text-xs text-muted">{s.comment}</p>}
                  </div>
                  <span className="shrink-0 font-semibold text-foreground">
                    {s.score ?? 0} / {s.max ?? 0}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}

function PhotoIcon() {
  return (
    <svg width="14" height="14" viewBox="0 0 14 14" fill="none" aria-hidden="true">
      <rect x="1" y="2" width="12" height="10" rx="1.5" stroke="currentColor" strokeWidth="1.2" />
      <circle cx="5" cy="5.5" r="1.4" stroke="currentColor" strokeWidth="1.2" />
      <path d="M2 10l3-3 2.5 2.5L10 6l2 2" stroke="currentColor" strokeWidth="1.2" strokeLinejoin="round" />
    </svg>
  );
}
