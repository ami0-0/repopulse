export interface Metrics {
  stars: number;
  forks: number;
  open_issues: number;
  watchers: number;
  commits_30d: number;
  closed_issues_30d: number;
  merged_prs_30d: number;
  contributors: number;
  pulse_score: number;
}

export interface Snapshot {
  id: number;
  full_name: string;
  html_url: string;
  description: string | null;
  metrics: Metrics;
  source: 'live' | 'cache';
  fetched_at: string;
}

export interface HistoryResponse {
  repository: string;
  latest: Snapshot | null;
  history: Snapshot[];
}
