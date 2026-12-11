"use client";

import { useEffect, useState } from "react";
import api from "@/lib/api";

type Question = {
  id: string;
  question_text: string;
  choices: string[];
};

type Result = {
  item_id: string;
  correct: boolean;
  correct_answer: string;
  explanation?: string;
};

type SubmitResponse = {
  score: number;
  total: number;
  percentage: number;
  results: Result[];
};

type Topic = {
  topic_id?: string;
  topic?: string;
};

export default function Assess() {
  const [items, setItems] = useState<Question[]>([]);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [submitted, setSubmitted] = useState(false);
  const [result, setResult] = useState<SubmitResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [assessmentId, setAssessmentId] = useState<string | null>(null);
  const [topics, setTopics] = useState<Topic[]>([]);
  const [topicId, setTopicId] = useState("");

  useEffect(() => {
    const requestedTopicId =
      typeof window !== "undefined"
        ? new URLSearchParams(window.location.search).get("topic_id")
        : null;
    api
      .get("/mastery/")
      .then((res) => {
        const rows: Topic[] = Array.isArray(res.data?.data) ? res.data.data : [];
        setTopics(rows);
        if (
          requestedTopicId &&
          rows.some((row) => row.topic_id === requestedTopicId)
        ) {
          setTopicId(requestedTopicId);
        } else if (rows[0]?.topic_id) {
          setTopicId(rows[0].topic_id);
        }
      })
      .catch(() => {
        // Topic selection is optional; assessment generation still works.
      });
  }, []);

  async function generate() {
    setLoading(true);
    setError(null);
    setResult(null);
    setSubmitted(false);
    setAnswers({});
    try {
      const res = await api.post("/assessments/generate", {
        count: 5,
        ...(topicId ? { topic_id: topicId } : {}),
      });
      const incoming = res.data?.items;
      setItems(Array.isArray(incoming) ? incoming : []);
      setAssessmentId(typeof res.data?.assessment_id === "string" ? res.data.assessment_id : null);
    } catch (e: unknown) {
      const detail =
        typeof e === "object" && e !== null && "response" in e
          ? (e as { response?: { data?: { detail?: string } } }).response?.data?.detail
          : undefined;
      setError(detail || "Unable to generate practice questions.");
      setItems([]);
      setAssessmentId(null);
    } finally {
      setLoading(false);
    }
  }

  async function submit() {
    if (!assessmentId || Object.keys(answers).length < items.length) return;
    setSubmitting(true);
    setError(null);
    try {
      const res = await api.post(`/assessments/${assessmentId}/submit`, {
        answers,
      });
      setResult(res.data as SubmitResponse);
      setSubmitted(true);
    } catch (e: unknown) {
      const detail =
        typeof e === "object" && e !== null && "response" in e
          ? (e as { response?: { data?: { detail?: string } } }).response?.data?.detail
          : undefined;
      setError(detail || "Unable to submit answers.");
    } finally {
      setSubmitting(false);
    }
  }

  const resultByItem = new Map(result?.results.map((r) => [r.item_id, r]) ?? []);

  return (
    <div className="max-w-3xl space-y-6">
      <div className="flex items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Practice assessment</h1>
          <p className="text-sm text-muted mt-0.5">
            Adaptive questions sized to where you actually are.
          </p>
        </div>
        <div className="flex items-center gap-2">
          {topics.length > 0 && (
            <select
              value={topicId}
              onChange={(e) => setTopicId(e.target.value)}
              className="rounded-lg border border-border bg-background px-2 py-1 text-xs outline-none focus:ring-2 focus:ring-primary"
            >
              <option value="">All topics</option>
              {topics.map((topic) => (
                <option key={topic.topic_id} value={topic.topic_id}>
                  {topic.topic ?? "Topic"}
                </option>
              ))}
            </select>
          )}
          <button
            onClick={generate}
            disabled={loading}
            className="shrink-0 inline-flex items-center rounded-lg bg-primary px-4 py-2 text-sm font-semibold text-white hover:bg-primary-600 disabled:opacity-50"
          >
            {loading ? "Generating…" : "New practice"}
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-danger/30 bg-danger/5 p-3 text-sm text-danger">
          {error}
        </div>
      )}

      {result && (
        <div className="rounded-xl border border-border bg-surface p-4">
          <div className="flex items-center justify-between gap-3">
            <h2 className="text-sm font-semibold">Result</h2>
            <span className="text-lg font-bold text-foreground">
              {result.score} / {result.total}
            </span>
          </div>
          <p className="mt-1 text-xs text-muted">
            {Math.round(result.percentage * 100)}% correct. Your mastery report has been updated.
          </p>
        </div>
      )}

      {items.length === 0 ? (
        <div className="rounded-xl border border-dashed border-border bg-surface/60 p-10 text-center">
          <p className="text-sm text-muted">
            No practice loaded yet. Generate a set to get started.
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {items.map((item, idx) => {
            const itemResult = resultByItem.get(item.id);
            return (
              <div key={item.id} className="rounded-xl border border-border bg-surface p-4">
                <div className="flex items-start gap-3">
                  <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-primary/10 text-xs font-semibold text-primary">
                    {idx + 1}
                  </span>
                  <p className="text-sm font-medium leading-relaxed">{item.question_text}</p>
                </div>
                <div className="mt-3 ml-9 space-y-1.5">
                  {item.choices.map((c, i) => {
                    const selected = answers[item.id] === c;
                    const isCorrect = submitted && itemResult?.correct_answer === c;
                    const isWrong = submitted && selected && itemResult?.correct_answer !== c;
                    return (
                      <label
                        key={i}
                        className={`flex cursor-pointer items-center gap-2.5 rounded-lg border px-3 py-2 text-sm transition-colors ${
                          selected
                            ? isCorrect
                              ? "border-success bg-success/5"
                              : isWrong
                              ? "border-danger bg-danger/5"
                              : "border-primary bg-primary/5"
                            : submitted && isCorrect
                            ? "border-success bg-success/5"
                            : "border-border hover:border-primary/40 hover:bg-primary/5"
                        }`}
                      >
                        <input
                          type="radio"
                          name={item.id}
                          value={c}
                          checked={selected}
                          disabled={submitted}
                          onChange={() =>
                            setAnswers((a) => ({ ...a, [item.id]: c }))
                          }
                          className="sr-only"
                        />
                        <span className="flex h-4 w-4 items-center justify-center rounded-full border border-border-strong text-[10px]">
                          {String.fromCharCode(65 + i)}
                        </span>
                        <span className="flex-1">{c}</span>
                      </label>
                    );
                  })}
                </div>
                {submitted && itemResult && !itemResult.correct && (
                  <p className="mt-2 ml-9 text-xs text-muted">
                    Correct answer: {itemResult.correct_answer}
                    {itemResult.explanation ? ` — ${itemResult.explanation}` : ""}
                  </p>
                )}
              </div>
            );
          })}

          <div className="flex justify-end">
            <button
              onClick={submit}
              disabled={submitting || submitted || Object.keys(answers).length < items.length}
              className="inline-flex items-center rounded-lg bg-primary px-5 py-2 text-sm font-semibold text-white hover:bg-primary-600 disabled:opacity-50"
            >
              {submitting ? "Submitting…" : submitted ? "Submitted" : "Check answers"}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
