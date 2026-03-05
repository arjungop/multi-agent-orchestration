"use client";

import { useState, useEffect, useRef } from "react";

const AGENTS = ["Planner", "Researcher", "Writer", "Reviewer"];

const STATUS_AGENT_MAP: Record<string, string> = {
  planning: "Planner",
  researching: "Researcher",
  writing: "Writer",
  reviewing: "Reviewer",
  revising: "Writer",
};

interface AgentLog {
  agent: string;
  status: string;
  input: string;
  output: string;
  iteration: number;
}

interface Task {
  id: string;
  query: string;
  status: string;
  agent_logs: AgentLog[];
  final_report: string | null;
  error: string | null;
}

export default function Home() {
  const [query, setQuery] = useState("");
  const [task, setTask] = useState<Task | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);

  // Poll task status every 2 seconds
  useEffect(() => {
    if (!task?.id || task.status === "done" || task.status === "failed") {
      if (intervalRef.current) clearInterval(intervalRef.current);
      return;
    }

    intervalRef.current = setInterval(async () => {
      try {
        const res = await fetch(`http://localhost:8000/tasks/${task.id}`);
        const data: Task = await res.json();
        setTask(data);
        if (data.status === "done" || data.status === "failed") {
          clearInterval(intervalRef.current!);
        }
      } catch {
        // network hiccup — keep polling
      }
    }, 2000);

    return () => {
      if (intervalRef.current) clearInterval(intervalRef.current);
    };
  }, [task?.id, task?.status]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!query.trim()) return;
    setError(null);
    setLoading(true);
    setTask(null);

    try {
      const res = await fetch("http://localhost:8000/tasks", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query }),
      });
      if (!res.ok) throw new Error(`Server error: ${res.status}`);
      const data: Task = await res.json();
      setTask(data);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to submit task.");
    } finally {
      setLoading(false);
    }
  }

  const activeAgent = task ? STATUS_AGENT_MAP[task.status] ?? null : null;

  // Latest log per agent (highest iteration)
  const latestLogs = task
    ? AGENTS.reduce<Record<string, AgentLog>>((acc, name) => {
        const logs = task.agent_logs.filter((l) => l.agent === name);
        if (logs.length > 0)
          acc[name] = logs.reduce((a, b) => (b.iteration >= a.iteration ? b : a));
        return acc;
      }, {})
    : {};

  const reviewerLog = latestLogs["Reviewer"];
  const revisionRequested =
    reviewerLog &&
    task?.status !== "done" &&
    reviewerLog.output?.includes("Revision Requested");

  return (
    <main className="min-h-screen bg-gray-50 py-12 px-4">
      <div className="max-w-2xl mx-auto space-y-8">

        {/* Header */}
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Multi-Agent Orchestrator</h1>
          <p className="text-sm text-gray-500 mt-1">
            Submit a research topic — four agents will collaborate to produce a report.
          </p>
        </div>

        {/* Submit form */}
        <form onSubmit={handleSubmit} className="flex gap-2">
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="e.g. Pros and cons of microservices vs monoliths"
            className="flex-1 rounded-lg border border-gray-300 px-4 py-2 text-sm text-gray-900 placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500"
            disabled={loading}
          />
          <button
            type="submit"
            disabled={loading || !query.trim()}
            className="rounded-lg bg-blue-600 px-5 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
          >
            {loading ? "Submitting…" : "Submit"}
          </button>
        </form>

        {error && (
          <p className="rounded-lg bg-red-50 border border-red-200 px-4 py-3 text-sm text-red-700">
            {error}
          </p>
        )}

        {/* Pipeline progress */}
        {task && (
          <div className="rounded-xl border border-gray-200 bg-white p-6 space-y-4">
            <h2 className="text-sm font-semibold text-gray-700 uppercase tracking-wide">
              Pipeline
            </h2>

            <ol className="space-y-3">
              {AGENTS.map((agentName, idx) => {
                const log = latestLogs[agentName];
                const isActive = activeAgent === agentName;
                const isDone = !!log && !isActive;
                const isRevising = agentName === "Writer" && task.status === "revising";

                return (
                  <li key={agentName} className="flex items-start gap-3">
                    <div
                      className={`mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-xs font-semibold
                        ${isActive ? "bg-blue-600 text-white animate-pulse" : ""}
                        ${isDone ? "bg-green-500 text-white" : ""}
                        ${!isActive && !isDone ? "bg-gray-200 text-gray-500" : ""}
                      `}
                    >
                      {isDone ? "✓" : idx + 1}
                    </div>

                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2">
                        <span
                          className={`text-sm font-medium ${
                            isActive ? "text-blue-700" : isDone ? "text-gray-900" : "text-gray-400"
                          }`}
                        >
                          {agentName}
                          {isRevising ? " (Revising)" : ""}
                        </span>
                        {isActive && (
                          <span className="text-xs text-blue-500">Running…</span>
                        )}
                        {log && !isActive && (
                          <span className="text-xs text-gray-400">iter {log.iteration}</span>
                        )}
                      </div>

                      {agentName === "Reviewer" && revisionRequested && (
                        <p className="mt-1 text-xs text-amber-700 bg-amber-50 rounded px-2 py-1">
                          Revision requested — sending back to Writer…
                        </p>
                      )}
                    </div>
                  </li>
                );
              })}
            </ol>

            <div className="pt-2 border-t border-gray-100">
              <span
                className={`inline-block rounded-full px-3 py-1 text-xs font-medium
                  ${task.status === "done" ? "bg-green-100 text-green-700" : ""}
                  ${task.status === "failed" ? "bg-red-100 text-red-700" : ""}
                  ${!["done", "failed"].includes(task.status) ? "bg-blue-100 text-blue-700" : ""}
                `}
              >
                {task.status}
              </span>
            </div>
          </div>
        )}

        {/* Final report */}
        {task?.status === "done" && task.final_report && (
          <div className="rounded-xl border border-gray-200 bg-white p-6 space-y-3">
            <h2 className="text-sm font-semibold text-gray-700 uppercase tracking-wide">
              Final Report
            </h2>
            <pre className="whitespace-pre-wrap text-sm text-gray-800 font-sans leading-relaxed">
              {task.final_report}
            </pre>
          </div>
        )}

        {/* Error state */}
        {task?.status === "failed" && (
          <div className="rounded-lg bg-red-50 border border-red-200 px-4 py-3 text-sm text-red-700">
            Pipeline failed: {task.error ?? "Unknown error"}
          </div>
        )}
      </div>
    </main>
  );
}
