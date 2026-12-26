'use client';

import { useState } from 'react';

type Leg = { source_text?: string | null; player?: string | null; market?: string | null; team?: string | null; threshold?: string | null; odds_text?: string | null; status: string; status_evidence?: string | null; review_required: boolean };
type Position = { source_text?: string | null; bet_type?: string | null; stake_text?: string | null; stake_amount?: number | null; odds_text?: string | null; status_summary_text?: string | null; status: string; legs: Leg[]; profit_boost_text?: string | null; exact_payout_supported: boolean; review_required: boolean };
type Draft = { import_id: string; image_hash: string; positions: Position[]; warnings: string[]; duplicate: boolean };

function apiBase() {
  if (process.env.NEXT_PUBLIC_API_URL) return process.env.NEXT_PUBLIC_API_URL;
  if (typeof window !== 'undefined' && window.location.hostname.endsWith('.app.github.dev')) {
    return `${window.location.protocol}//${window.location.hostname.replace(/-\d+(?=\.app\.github\.dev$)/, '-8000')}`;
  }
  return 'http://localhost:8000';
}

const statuses = ['pending', 'won', 'lost', 'void', 'live', 'unknown'];

export default function Home() {
  const [draft, setDraft] = useState<Draft | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  const [bets, setBets] = useState<Position[]>([]);
  const [token, setToken] = useState('');

  async function upload(file?: File) {
    if (!file) return;
    setBusy(true); setMessage('');
    try {
      const body = new FormData(); body.append('file', file);
      const response = await fetch(`${apiBase()}/imports/image/preview`, { method: 'POST', credentials: 'include', headers: { Authorization: `Bearer ${token}` }, body });
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail ?? 'Import preview failed');
      setDraft(result); setMessage(result.duplicate ? 'This exact image was already imported.' : 'Review every extracted position before confirming.');
    } catch (error) { setMessage(error instanceof Error ? error.message : 'Import preview failed'); }
    finally { setBusy(false); }
  }

  function updatePosition(index: number, key: keyof Position, value: string) {
    if (!draft) return;
    const positions = [...draft.positions]; positions[index] = { ...positions[index], [key]: value, review_required: true };
    setDraft({ ...draft, positions });
  }

  function updateLeg(pi: number, li: number, key: keyof Leg, value: string) {
    if (!draft) return;
    const positions = [...draft.positions]; const legs = [...positions[pi].legs];
    legs[li] = { ...legs[li], [key]: value, review_required: true };
    positions[pi] = { ...positions[pi], legs }; setDraft({ ...draft, positions });
  }

  async function refresh() {
    try {
      const response = await fetch(`${apiBase()}/bets`, { credentials: 'include', headers: { Authorization: `Bearer ${token}` } });
      if (response.ok) { setBets(await response.json()); setMessage('Connected to the ledger.'); }
      else setMessage('Enter the configured access token to view the ledger.');
    } catch { setMessage('Ledger backend is unavailable.'); }
  }

  async function commit() {
    if (!draft || draft.duplicate) return;
    setBusy(true);
    try {
      const response = await fetch(`${apiBase()}/imports/${draft.import_id}/commit`, { method: 'POST', credentials: 'include', headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` }, body: JSON.stringify({ confirmed: true, positions: draft.positions }) });
      const result = await response.json(); if (!response.ok) throw new Error(result.detail ?? 'Commit failed');
      setMessage(`Imported ${result.committed} positions.`); setDraft(null); await refresh();
    } catch (error) { setMessage(error instanceof Error ? error.message : 'Commit failed'); }
    finally { setBusy(false); }
  }

  return <main className="container">
    <header className="header"><div><p className="eyebrow">BETFOLIO</p><h1>Position ledger</h1><p className="muted">Import a Pikkit screenshot, review the extraction, then confirm it.</p></div><div className="row"><input aria-label="Local access token" type="password" placeholder="Local access token" value={token} onChange={e => setToken(e.target.value)} /><button onClick={refresh} className="button">Sign in</button></div></header>
    <section className="panel"><h2>Image import</h2><label className="upload"><input type="file" accept="image/*" onChange={e => upload(e.target.files?.[0])} disabled={busy} />{busy ? 'Processing…' : 'Choose screenshot'}</label><p className="muted">Long screenshots are segmented with overlap. Images are processed in memory and not retained by this local app.</p>{message && <p role="status">{message}</p>}</section>
    {draft && !draft.duplicate && <section className="panel"><div className="sectionHeader"><h2>Review import ({draft.positions.length} positions)</h2><button onClick={commit} disabled={busy} className="button">Confirm and import</button></div>{draft.warnings.map((warning, i) => <p key={i} className="warning">{warning}</p>)}
      {draft.positions.map((position, pi) => <article key={pi} className="positionCard"><div className="row"><input aria-label="Bet type" value={position.bet_type ?? ''} placeholder="Bet type" onChange={e => updatePosition(pi, 'bet_type', e.target.value)} /><input aria-label="Stake text" value={position.stake_text ?? ''} placeholder="Stake as shown" onChange={e => updatePosition(pi, 'stake_text', e.target.value)} /><select aria-label="Position status" value={position.status} onChange={e => updatePosition(pi, 'status', e.target.value)}>{statuses.map(s => <option key={s}>{s}</option>)}</select></div><p className="muted">{position.source_text ?? 'No parent text extracted'}</p>{position.status_summary_text && <p>Settlement summary: {position.status_summary_text}</p>}{position.profit_boost_text && <p className="warning">Independent boost: {position.profit_boost_text}</p>}{!position.exact_payout_supported && <p className="warning">Exact payout unsupported until round robin combinations are verified.</p>}
        {position.legs.map((leg, li) => <div key={li} className="legCard"><div className="row"><input aria-label={`Leg ${li + 1} text`} value={leg.source_text ?? ''} placeholder="Original leg text" onChange={e => updateLeg(pi, li, 'source_text', e.target.value)} /><select aria-label={`Leg ${li + 1} status`} value={leg.status} onChange={e => updateLeg(pi, li, 'status', e.target.value)}>{statuses.map(s => <option key={s}>{s}</option>)}</select></div><div className="row"><input aria-label="Player" value={leg.player ?? ''} placeholder="Player" onChange={e => updateLeg(pi, li, 'player', e.target.value)} /><input aria-label="Market" value={leg.market ?? ''} placeholder="Market" onChange={e => updateLeg(pi, li, 'market', e.target.value)} /><input aria-label="Threshold" value={leg.threshold ?? ''} placeholder="Line" onChange={e => updateLeg(pi, li, 'threshold', e.target.value)} /></div>{leg.status_evidence && <small>Status evidence: {leg.status_evidence}</small>}</div>)}
      </article>)}</section>}
    <section className="panel"><h2>Imported positions ({bets.length})</h2>{bets.length === 0 ? <p className="muted">No committed positions in this local session.</p> : bets.map((bet, i) => <article key={i} className="positionCard"><b>{bet.bet_type ?? 'Unknown wager'} · {bet.stake_text ?? 'Stake unknown'} · {bet.status}</b><p>{bet.source_text}</p><ul>{bet.legs.map((leg, j) => <li key={j}>{leg.source_text ?? 'Leg text unavailable'} — {leg.status}</li>)}</ul></article>)}</section>
  </main>;
}
