// Single place that knows where the backend lives. Override in .env.local.
// 127.0.0.1 (not "localhost") on purpose: macOS browsers resolve localhost to
// IPv6 ::1 first, and uvicorn binds IPv4 only — that mismatch can hang fetches.
export const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE ?? "http://127.0.0.1:8000/api/v1";

export type Project = {
  project_id: string;
  status: string;
  title: string | null;
  video_path: string | null;
  subtitle_path: string | null;
  scenes: { narration: string }[];
};

async function post(path: string): Promise<Project> {
  const response = await fetch(`${API_BASE}${path}`, { method: "POST" });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(`${path} failed (${response.status}): ${detail}`);
  }
  return response.json();
}

export async function createProject(prompt: string): Promise<string> {
  const response = await fetch(`${API_BASE}/videos`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ prompt }),
  });
  if (!response.ok) {
    throw new Error(`create failed (${response.status})`);
  }
  const data = await response.json();
  return data.project_id as string;
}

export const runStep = (id: string, step: string): Promise<Project> =>
  post(`/videos/${id}/${step}`);

export type Health = {
  status: string;
  llm_provider: string;
  media_provider: string;
  tts_provider: string;
  renderer: string;
};

// /health lives at the server root, not under /api/v1.
const HEALTH_URL = API_BASE.replace(/\/api\/v1\/?$/, "") + "/health";

export async function checkHealth(): Promise<Health | null> {
  try {
    // Hard 3s timeout: a hanging socket must resolve to "offline", never leave
    // the UI stuck on "Checking…".
    const response = await fetch(HEALTH_URL, {
      cache: "no-store",
      signal: AbortSignal.timeout(3000),
    });
    if (!response.ok) return null;
    return await response.json();
  } catch {
    return null; // network error or timeout = backend not reachable
  }
}

export const videoUrl = (id: string): string => `${API_BASE}/videos/${id}/video`;
