"use client";

import { useEffect, useRef, useState } from "react";
import {
  checkHealth,
  createProject,
  runStep,
  videoUrl,
  Health,
  Project,
} from "./api";

// The pipeline, driven step-by-step so the user sees real progress rather than
// one opaque spinner. (The backend also exposes /generate and /agent that do all
// of this in a single call.)
const STEPS = [
  { key: "script", label: "Writing the script" },
  { key: "media", label: "Finding stock footage" },
  { key: "narration", label: "Recording narration" },
  { key: "subtitles", label: "Timing subtitles" },
  { key: "render", label: "Rendering the video" },
] as const;

type StepState = "pending" | "running" | "done" | "failed";

export default function Home() {
  const [prompt, setPrompt] = useState(
    "Create a 30-second documentary about Mount Everest."
  );
  const [busy, setBusy] = useState(false);
  const [states, setStates] = useState<Record<string, StepState>>({});
  const [stepSeconds, setStepSeconds] = useState<Record<string, number>>({});
  const [elapsed, setElapsed] = useState(0);
  const [project, setProject] = useState<Project | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [videoId, setVideoId] = useState<string | null>(null);
  const [health, setHealth] = useState<Health | null | "checking">("checking");
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);

  // Poll the backend every 5s so the status pill stays truthful — it flips to
  // red the moment the backend goes down, and back to green when it returns.
  useEffect(() => {
    let cancelled = false;
    const ping = async () => {
      const result = await checkHealth();
      if (!cancelled) setHealth(result);
    };
    ping();
    const interval = setInterval(ping, 5000);
    return () => {
      cancelled = true;
      clearInterval(interval);
    };
  }, []);

  // One ticking clock while generating — total elapsed seconds.
  useEffect(() => {
    if (busy) {
      const startedAt = Date.now();
      timerRef.current = setInterval(
        () => setElapsed(Math.floor((Date.now() - startedAt) / 1000)),
        1000
      );
    }
    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
    };
  }, [busy]);

  const doneCount = STEPS.filter((s) => states[s.key] === "done").length;
  const progressPct = busy || doneCount > 0 ? (doneCount / STEPS.length) * 100 : 0;

  async function onGenerate() {
    setBusy(true);
    setError(null);
    setProject(null);
    setVideoId(null);
    setElapsed(0);
    setStepSeconds({});
    setStates(Object.fromEntries(STEPS.map((s) => [s.key, "pending"])));

    try {
      const id = await createProject(prompt);
      let latest: Project | null = null;
      for (const step of STEPS) {
        setStates((s) => ({ ...s, [step.key]: "running" }));
        const startedAt = Date.now();
        latest = await runStep(id, step.key);
        setStepSeconds((s) => ({
          ...s,
          [step.key]: Math.round((Date.now() - startedAt) / 1000),
        }));
        setStates((s) => ({ ...s, [step.key]: "done" }));
      }
      setProject(latest);
      setVideoId(id);
    } catch (err) {
      setStates((s) => {
        const running = Object.keys(s).find((k) => s[k] === "running");
        return running ? { ...s, [running]: "failed" } : s;
      });
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="mx-auto max-w-2xl px-6 py-16">
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-3xl font-semibold tracking-tight">MiniMontage</h1>
          <p className="mt-2 text-neutral-400">
            Turn a prompt into a narrated video.
          </p>
        </div>
        <BackendPill health={health} />
      </div>

      {health === null && (
        <p className="mt-6 rounded-lg border border-amber-900 bg-amber-950 p-4 text-sm text-amber-300">
          Backend is not reachable. Start it with{" "}
          <code className="rounded bg-neutral-900 px-1.5 py-0.5">
            cd backend && uv run uvicorn app.main:app --reload
          </code>{" "}
          — this page rechecks every 5 seconds.
        </p>
      )}

      <textarea
        className="mt-8 w-full rounded-lg border border-neutral-800 bg-neutral-900 p-4 text-sm outline-none focus:border-neutral-600 disabled:opacity-50"
        rows={3}
        value={prompt}
        onChange={(e) => setPrompt(e.target.value)}
        disabled={busy}
      />

      <button
        onClick={onGenerate}
        disabled={
          busy || prompt.trim().length < 10 || health === null || health === "checking"
        }
        className="mt-4 inline-flex items-center gap-2 rounded-lg bg-indigo-500 px-5 py-2.5 text-sm font-medium text-white transition hover:bg-indigo-400 disabled:cursor-not-allowed disabled:opacity-40"
      >
        {busy && <Spinner />}
        {busy ? `Generating… ${elapsed}s` : "Generate video"}
      </button>

      {(busy || doneCount > 0) && !project && (
        <div className="mt-8">
          {/* Overall progress bar */}
          <div className="flex items-center justify-between text-xs text-neutral-400">
            <span>
              {busy
                ? STEPS.find((s) => states[s.key] === "running")?.label ??
                  "Starting…"
                : error
                  ? "Stopped"
                  : "Done"}
            </span>
            <span>
              {doneCount}/{STEPS.length} steps
            </span>
          </div>
          <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-neutral-800">
            <div
              className="h-full rounded-full bg-indigo-500 transition-all duration-700 ease-out"
              style={{ width: `${progressPct}%` }}
            />
          </div>

          {/* Per-step checklist */}
          <ol className="mt-6 space-y-2">
            {STEPS.map((step) => (
              <li key={step.key} className="flex items-center gap-3 text-sm">
                <StatusDot state={states[step.key]} />
                <span
                  className={
                    states[step.key] === "done"
                      ? "text-neutral-300"
                      : states[step.key] === "running"
                        ? "text-white"
                        : states[step.key] === "failed"
                          ? "text-red-400"
                          : "text-neutral-500"
                  }
                >
                  {step.label}
                </span>
                {states[step.key] === "done" &&
                  stepSeconds[step.key] !== undefined && (
                    <span className="text-xs text-neutral-500">
                      {stepSeconds[step.key]}s
                    </span>
                  )}
                {states[step.key] === "running" && (
                  <Spinner className="h-3 w-3 text-neutral-400" />
                )}
              </li>
            ))}
          </ol>
        </div>
      )}

      {error && (
        <p className="mt-6 rounded-lg border border-red-900 bg-red-950 p-4 text-sm text-red-300">
          {error}
        </p>
      )}

      {project && videoId && (
        <section className="mt-10">
          <h2 className="text-lg font-medium">
            {project.title ?? "Your video"}
          </h2>
          <p className="mt-1 text-xs text-neutral-500">
            Generated in {elapsed}s
          </p>
          <video
            className="mt-3 w-full rounded-lg border border-neutral-800"
            src={videoUrl(videoId)}
            controls
          />
          <a
            className="mt-3 inline-block text-sm text-indigo-400 hover:underline"
            href={videoUrl(videoId)}
            download
          >
            Download MP4 ↓
          </a>
        </section>
      )}
    </main>
  );
}

function Spinner({ className = "h-4 w-4 text-white" }: { className?: string }) {
  return (
    <svg
      className={`animate-spin ${className}`}
      viewBox="0 0 24 24"
      fill="none"
      aria-hidden="true"
    >
      <circle
        className="opacity-25"
        cx="12"
        cy="12"
        r="10"
        stroke="currentColor"
        strokeWidth="4"
      />
      <path
        className="opacity-75"
        fill="currentColor"
        d="M4 12a8 8 0 018-8v4a4 4 0 00-4 4H4z"
      />
    </svg>
  );
}

function BackendPill({ health }: { health: Health | null | "checking" }) {
  const [dot, label, cls] =
    health === "checking"
      ? ["bg-neutral-500 animate-pulse", "Checking backend…", "text-neutral-400 border-neutral-800"]
      : health === null
        ? ["bg-red-500", "Backend offline", "text-red-300 border-red-900"]
        : ["bg-green-500", `Backend ready · ${health.llm_provider}`, "text-green-300 border-green-900"];
  return (
    <span
      className={`inline-flex shrink-0 items-center gap-2 rounded-full border px-3 py-1 text-xs ${cls}`}
      title={
        health && health !== "checking"
          ? `llm=${health.llm_provider} media=${health.media_provider} tts=${health.tts_provider} renderer=${health.renderer}`
          : undefined
      }
    >
      <span className={`h-2 w-2 rounded-full ${dot}`} />
      {label}
    </span>
  );
}

function StatusDot({ state }: { state: StepState }) {
  const color =
    state === "done"
      ? "bg-green-500"
      : state === "running"
        ? "bg-indigo-400 animate-pulse"
        : state === "failed"
          ? "bg-red-500"
          : "bg-neutral-700";
  return <span className={`h-2.5 w-2.5 shrink-0 rounded-full ${color}`} />;
}
