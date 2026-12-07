import { useEffect, useState } from 'react';
import { collectPulse, getHistory, getHealth } from './api/client';
import type { Snapshot, HistoryResponse } from './api/types';

function formatDate(iso: string): string {
  const d = new Date(iso);
  return d.toLocaleString('ru-RU');
}

function MetricCard({ label, value, tone }: { label: string; value: number | string; tone?: 'accent' | 'green' }) {
  return (
    <div className="metric">
      <div className="label">{label}</div>
      <div className={`value ${tone || ''}`}>{value}</div>
    </div>
  );
}

export default function App() {
  const [owner, setOwner] = useState('facebook');
  const [repo, setRepo] = useState('react');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [data, setData] = useState<HistoryResponse | null>(null);
  const [healthy, setHealthy] = useState<boolean | null>(null);

  useEffect(() => {
    getHealth().then(() => setHealthy(true)).catch(() => setHealthy(false));
  }, []);

  async function load(targetOwner?: string, targetRepo?: string) {
    const o = (targetOwner ?? owner).trim();
    const r = (targetRepo ?? repo).trim();
    if (!o || !r) {
      setError('Укажите owner и repo.');
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const snap = await collectPulse(o, r);
      const history = await getHistory(o, r);
      // ensure latest is the one we just got
      if (!history.latest) {
        history.latest = snap;
      }
      setData(history);
      setHealthy(true);
    } catch (e: unknown) {
      const msg = e instanceof Error ? e.message : 'Неизвестная ошибка';
      setError(msg);
      // try to show cached history anyway
      try {
        const history = await getHistory(o, r);
        setData(history);
      } catch { /* ignore */ }
    } finally {
      setLoading(false);
    }
  }

  function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    void load();
  }

  const latest: Snapshot | null = data?.latest ?? null;

  return (
    <div className="container">
      <header className="header">
        <div className="brand">
          <h1>Repo<span>Pulse</span></h1>
          <p>Мониторинг активности GitHub-репозиториев: метрики, снимки, история.</p>
        </div>
        <div className={`badge ${healthy === false ? 'offline' : ''}`}>
          <span className="dot" />
          {healthy === null ? 'Проверка API...' : healthy ? 'API доступен' : 'API недоступен'}
        </div>
      </header>

      <section className="card search-card">
        <form className="search-form" onSubmit={onSubmit}>
          <div className="field">
            <label htmlFor="owner">Владелец (owner)</label>
            <input id="owner" value={owner} onChange={e => setOwner(e.target.value)} placeholder="например, facebook" />
          </div>
          <div className="field">
            <label htmlFor="repo">Репозиторий (repo)</label>
            <input id="repo" value={repo} onChange={e => setRepo(e.target.value)} placeholder="например, react" />
          </div>
          <button className="btn" type="submit" disabled={loading}>
            {loading ? 'Собираем...' : 'Собрать пульс'}
          </button>
        </form>
        <div className="hint">
          Примеры: <a href="#" onClick={(e) => { e.preventDefault(); setOwner('microsoft'); setRepo('vscode'); void load('microsoft','vscode'); }}>microsoft/vscode</a>
          {' · '}
          <a href="#" onClick={(e) => { e.preventDefault(); setOwner('vercel'); setRepo('next.js'); void load('vercel','next.js'); }}>vercel/next.js</a>
          {' · '}
          <a href="#" onClick={(e) => { e.preventDefault(); setOwner('psf'); setRepo('requests'); void load('psf','requests'); }}>psf/requests</a>
        </div>
        {error && <div className="error">Ошибка: {error}</div>}
      </section>

      {latest && (
        <section className="card">
          <div className="repo-header">
            <div className="repo-title">
              <h2>
                <a href={latest.html_url} target="_blank" rel="noreferrer">{latest.full_name}</a>
              </h2>
              <p>{latest.description || 'Описание отсутствует.'}</p>
            </div>
            <div className="meta">
              <span className={`pill ${latest.source}`}>{latest.source === 'live' ? 'LIVE' : 'CACHE'}</span>
              <span className="pulse-score">Pulse Score <strong>{latest.metrics.pulse_score}</strong></span>
            </div>
          </div>
          <div className="hint" style={{ marginTop: 0, marginBottom: 10 }}>
            Обновлено: {formatDate(latest.fetched_at)} · Источник: {latest.source === 'live' ? 'GitHub API (актуальные данные)' : 'кэш (GitHub API недоступен)'}
          </div>

          <div className="metrics-grid">
            <MetricCard label="Звёзды" value={latest.metrics.stars} tone="accent" />
            <MetricCard label="Форки" value={latest.metrics.forks} />
            <MetricCard label="Открытые issues" value={latest.metrics.open_issues} />
            <MetricCard label="Watchers" value={latest.metrics.watchers} />
            <MetricCard label="Коммиты (30 дн.)" value={latest.metrics.commits_30d} tone="green" />
            <MetricCard label="Закрытые issues (30 дн.)" value={latest.metrics.closed_issues_30d} />
            <MetricCard label="Merged PR (30 дн.)" value={latest.metrics.merged_prs_30d} tone="green" />
            <MetricCard label="Контрибьюторы" value={latest.metrics.contributors} />
          </div>
        </section>
      )}

      <h3 className="section-title">История снимков</h3>
      <section className="card">
        {data && data.history.length > 0 ? (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Время</th>
                  <th>Pulse</th>
                  <th>Stars</th>
                  <th>Commits 30d</th>
                  <th>Closed issues 30d</th>
                  <th>Merged PR 30d</th>
                  <th>Contributors</th>
                  <th>Источник</th>
                </tr>
              </thead>
              <tbody>
                {data.history.map((s) => (
                  <tr key={s.id}>
                    <td>{formatDate(s.fetched_at)}</td>
                    <td><strong style={{ color: '#80ed99' }}>{s.metrics.pulse_score}</strong></td>
                    <td>{s.metrics.stars}</td>
                    <td>{s.metrics.commits_30d}</td>
                    <td>{s.metrics.closed_issues_30d}</td>
                    <td>{s.metrics.merged_prs_30d}</td>
                    <td>{s.metrics.contributors}</td>
                    <td><span className={`pill ${s.source}`}>{s.source.toUpperCase()}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="empty">
            Пока нет данных. Выберите репозиторий и нажмите «Собрать пульс».
          </div>
        )}
      </section>

      <div className="footer">
        RepoPulse · Учебный проект СПбПУ ИКНК (ВШПИ), группа 5130904/40107 · 2026
      </div>
    </div>
  );
}
