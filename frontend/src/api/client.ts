import type { Snapshot, HistoryResponse } from './types';

const BASE = import.meta.env.VITE_API_BASE || '';

async function handle<T>(res: Response): Promise<T> {
  if (!res.ok) {
    const text = await res.text();
    let detail = text;
    try { detail = JSON.parse(text).detail || text; } catch { /* ignore */ }
    throw new Error(detail || `HTTP ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export async function collectPulse(owner: string, repo: string): Promise<Snapshot> {
  const res = await fetch(`${BASE}/api/pulse`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ owner, repo }),
  });
  return handle<Snapshot>(res);
}

export async function getHistory(owner: string, repo: string): Promise<HistoryResponse> {
  const res = await fetch(`${BASE}/api/pulse/${encodeURIComponent(owner)}/${encodeURIComponent(repo)}`);
  return handle<HistoryResponse>(res);
}

export async function getHealth(): Promise<{ status: string; service: string; time: string }> {
  const res = await fetch(`${BASE}/api/health`);
  return handle(res);
}
