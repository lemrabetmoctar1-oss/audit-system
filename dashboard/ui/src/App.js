import React, { useState, useEffect, useRef, useCallback } from 'react';

// ─── Theme ────────────────────────────────────────────────
const T = {
  bg: '#0a0a0a',
  card: '#141414',
  cardHover: '#1a1a1a',
  border: '#222',
  borderActive: '#333',
  text: '#e0e0e0',
  textDim: '#666',
  textMuted: '#444',
  green: '#00ff88',
  red: '#ff4444',
  blue: '#4488ff',
  yellow: '#ffcc00',
  magenta: '#ff44ff',
  cyan: '#00ddff',
  orange: '#ff8800',
};

// ─── Styles ───────────────────────────────────────────────
const S = {
  app: { minHeight: '100vh', background: T.bg, color: T.text, fontFamily: "'SF Mono', 'Fira Code', 'Courier New', monospace", display: 'flex', flexDirection: 'column' },
  header: { height: '56px', background: '#111', borderBottom: `1px solid ${T.border}`, display: 'flex', alignItems: 'center', padding: '0 20px', justifyContent: 'space-between', position: 'sticky', top: 0, zIndex: 10 },
  logo: { fontSize: '16px', fontWeight: 'bold', color: T.green },
  main: { display: 'flex', flex: 1, overflow: 'hidden' },
  leftSidebar: { width: '280px', background: '#0d0d0d', borderRight: `1px solid ${T.border}`, overflowY: 'auto', padding: '12px' },
  center: { flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden' },
  rightSidebar: { width: '260px', background: '#0d0d0d', borderLeft: `1px solid ${T.border}`, overflowY: 'auto', padding: '12px' },
  agentCard: { background: T.card, border: `1px solid ${T.border}`, borderRadius: '8px', padding: '10px', marginBottom: '6px', cursor: 'pointer', transition: 'all 0.2s' },
  agentCardRunning: { borderColor: T.green, boxShadow: `0 0 12px rgba(0,255,136,0.15)` },
  agentCardDone: { borderColor: T.blue },
  agentCardError: { borderColor: T.red },
  tabs: { display: 'flex', borderBottom: `1px solid ${T.border}`, background: '#0d0d0d' },
  tab: { padding: '10px 16px', cursor: 'pointer', fontSize: '12px', textTransform: 'uppercase', letterSpacing: '1px', borderBottom: '2px solid transparent', color: T.textDim },
  tabActive: { color: T.green, borderBottomColor: T.green },
  content: { flex: 1, overflowY: 'auto', padding: '16px' },
  input: { width: '100%', background: T.card, border: `1px solid ${T.border}`, borderRadius: '8px', padding: '10px 14px', color: T.text, fontSize: '13px', outline: 'none', marginBottom: '8px' },
  button: { background: T.green, color: T.bg, border: 'none', borderRadius: '8px', padding: '10px 20px', fontSize: '13px', fontWeight: 'bold', cursor: 'pointer', marginRight: '8px' },
  buttonDanger: { background: T.red, color: '#fff' },
  buttonDisabled: { background: '#333', color: '#666', cursor: 'not-allowed' },
  select: { background: T.card, border: `1px solid ${T.border}`, borderRadius: '8px', padding: '10px 14px', color: T.text, fontSize: '13px', outline: 'none', marginRight: '8px' },
  logLine: { fontSize: '11px', padding: '2px 0', borderBottom: `1px solid ${T.card}`, color: T.textDim, wordBreak: 'break-all' },
  logTime: { color: T.textMuted, marginRight: '8px' },
  finding: { background: T.card, border: `1px solid ${T.border}`, borderRadius: '8px', padding: '12px', marginBottom: '8px' },
  sectionTitle: { fontSize: '10px', textTransform: 'uppercase', letterSpacing: '2px', color: T.textDim, marginBottom: '8px', marginTop: '16px' },
  badge: { display: 'inline-block', padding: '2px 8px', borderRadius: '4px', fontSize: '10px', fontWeight: 'bold', textTransform: 'uppercase' },
  progressBar: { height: '4px', background: '#222', borderRadius: '2px', overflow: 'hidden', marginTop: '4px' },
  progressFill: { height: '100%', borderRadius: '2px', transition: 'width 0.3s' },
};

// ─── Status helpers ───────────────────────────────────────
function statusColor(s) {
  if (s === 'running') return T.green;
  if (s === 'done') return T.blue;
  if (s === 'error') return T.red;
  return T.textDim;
}
function statusIcon(s) {
  if (s === 'running') return '●';
  if (s === 'done') return '✓';
  if (s === 'error') return '✗';
  return '○';
}
function severityColor(s) {
  const m = { Critical: T.red, High: T.orange, Medium: T.yellow, Low: T.blue, Informational: T.textDim };
  return m[s] || T.textDim;
}
function severityBorder(s) {
  return { borderLeft: `3px solid ${severityColor(s)}` };
}

// ─── Agent Card ───────────────────────────────────────────
function AgentCard({ agent, onClick }) {
  const cardStyle = {
    ...S.agentCard,
    ...(agent.status === 'running' ? S.agentCardRunning : {}),
    ...(agent.status === 'done' ? S.agentCardDone : {}),
    ...(agent.status === 'error' ? S.agentCardError : {}),
  };
  return (
    <div style={cardStyle} onClick={onClick}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <span style={{ fontSize: '12px', fontWeight: 'bold' }}>
          {agent.emoji} {agent.name}
        </span>
        <span style={{ fontSize: '10px', color: statusColor(agent.status) }}>
          {statusIcon(agent.status)} {agent.status}
        </span>
      </div>
      <div style={{ fontSize: '10px', color: T.textDim, marginTop: '2px' }}>{agent.model}</div>
      <div style={S.progressBar}>
        <div style={{ ...S.progressFill, width: `${agent.progress}%`, background: statusColor(agent.status) }} />
      </div>
      {agent.output && (
        <div style={{ fontSize: '10px', color: T.textMuted, marginTop: '4px', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
          {agent.output}
        </div>
      )}
    </div>
  );
}

// ─── Main App ─────────────────────────────────────────────
function App() {
  const [state, setState] = useState({ current_audit: null, agents: {}, findings: [], report: '', logs: [], is_running: false });
  const [tab, setTab] = useState('audit');
  const [target, setTarget] = useState('');
  const [chain, setChain] = useState('ethereum');
  const [tools, setTools] = useState({});
  const [ragStats, setRagStats] = useState({ total_documents: 0 });
  const [selectedAgent, setSelectedAgent] = useState(null);
  const wsRef = useRef(null);
  const logsRef = useRef(null);

  // Connect WebSocket
  useEffect(() => {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const ws = new WebSocket(`${protocol}//${window.location.host}/ws`);
    wsRef.current = ws;

    ws.onmessage = (e) => {
      const msg = JSON.parse(e.data);
      if (msg.type === 'state') {
        setState(msg.data);
      } else if (msg.type === 'log') {
        setState(prev => ({ ...prev, logs: [...prev.logs.slice(-200), msg.data] }));
      } else if (msg.type === 'audit_started') {
        setState(prev => ({ ...prev, current_audit: msg.data, is_running: true }));
      } else if (msg.type === 'audit_complete') {
        setState(prev => ({ ...prev, is_running: false, report: msg.report || prev.report }));
      } else if (msg.type === 'audit_stopped') {
        setState(prev => ({ ...prev, is_running: false, current_audit: null }));
      }
    };

    ws.onclose = () => setTimeout(() => window.location.reload(), 3000);

    // Fetch tools and rag stats
    fetch('/api/tools/status').then(r => r.json()).then(setTools).catch(() => {});
    fetch('/api/rag/stats').then(r => r.json()).then(setRagStats).catch(() => {});

    return () => ws.close();
  }, []);

  // Auto-scroll logs
  useEffect(() => {
    if (logsRef.current) logsRef.current.scrollTop = logsRef.current.scrollHeight;
  }, [state.logs]);

  const startAudit = useCallback(() => {
    if (!target.trim()) return;
    fetch('/api/audit/start', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ target, chain }),
    });
    setTab('logs');
  }, [target, chain]);

  const stopAudit = useCallback(() => {
    fetch('/api/audit/stop', { method: 'POST' });
  }, []);

  const agentOrder = ['recon', 'logic_mapper', 'knowledge_rag', 'attacker', 'poc_builder', 'reasoning', 'reporter'];
  const findingsBySeverity = {};
  (state.findings || []).forEach(f => {
    const sev = f.severity || 'Unknown';
    if (!findingsBySeverity[sev]) findingsBySeverity[sev] = [];
    findingsBySeverity[sev].push(f);
  });

  return (
    <div style={S.app}>
      {/* Header */}
      <div style={S.header}>
        <div style={S.logo}>⚡ AGENT HUB</div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          {state.current_audit && (
            <>
              <span style={{ fontSize: '11px', color: T.textDim }}>
                {state.current_audit.target}
              </span>
              <span style={{ ...S.badge, background: T.green + '22', color: T.green }}>
                {state.current_audit.chain}
              </span>
            </>
          )}
          <span style={{
            ...S.badge,
            background: state.is_running ? T.green + '22' : T.textDim + '22',
            color: state.is_running ? T.green : T.textDim,
          }}>
            {state.is_running ? '● RUNNING' : '○ IDLE'}
          </span>
        </div>
      </div>

      <div style={S.main}>
        {/* Left Sidebar — Agents */}
        <div style={S.leftSidebar}>
          <div style={S.sectionTitle}>Agents</div>
          {agentOrder.map(id => {
            const agent = state.agents[id];
            if (!agent) return null;
            return (
              <AgentCard
                key={id}
                agent={agent}
                onClick={() => setSelectedAgent(selectedAgent === id ? null : id)}
              />
            );
          })}

          {/* Selected agent detail */}
          {selectedAgent && state.agents[selectedAgent] && (
            <div style={{ ...S.agentCard, marginTop: '12px', borderColor: T.borderActive }}>
              <div style={{ fontSize: '12px', fontWeight: 'bold', marginBottom: '8px' }}>
                {state.agents[selectedAgent].emoji} {state.agents[selectedAgent].name}
              </div>
              <div style={{ fontSize: '11px', color: T.textDim, whiteSpace: 'pre-wrap' }}>
                {state.agents[selectedAgent].output || 'No output yet'}
              </div>
            </div>
          )}
        </div>

        {/* Center — Tabs */}
        <div style={S.center}>
          <div style={S.tabs}>
            {['audit', 'findings', 'report', 'logs'].map(t => (
              <div
                key={t}
                style={{ ...S.tab, ...(tab === t ? S.tabActive : {}) }}
                onClick={() => setTab(t)}
              >
                {t === 'findings' && state.findings?.length > 0 && (
                  <span style={{ marginLeft: '4px', color: T.yellow }}>({state.findings.length})</span>
                )}
                {t}
              </div>
            ))}
          </div>

          <div style={S.content}>
            {/* Audit Tab */}
            {tab === 'audit' && (
              <div>
                <div style={{ fontSize: '14px', fontWeight: 'bold', marginBottom: '16px' }}>Start New Audit</div>
                <input
                  style={S.input}
                  placeholder="GitHub repo URL or local path..."
                  value={target}
                  onChange={e => setTarget(e.target.value)}
                />
                <div style={{ display: 'flex', alignItems: 'center' }}>
                  <select style={S.select} value={chain} onChange={e => setChain(e.target.value)}>
                    <option value="ethereum">Ethereum</option>
                    <option value="polygon">Polygon</option>
                    <option value="arbitrum">Arbitrum</option>
                    <option value="optimism">Optimism</option>
                    <option value="base">Base</option>
                    <option value="bsc">BSC</option>
                    <option value="avalanche">Avalanche</option>
                  </select>
                  {!state.is_running ? (
                    <button style={S.button} onClick={startAudit} disabled={!target.trim()}>
                      ▶ Start Audit
                    </button>
                  ) : (
                    <button style={{ ...S.button, ...S.buttonDanger }} onClick={stopAudit}>
                      ■ Stop
                    </button>
                  )}
                </div>

                {state.current_audit && (
                  <div style={{ marginTop: '24px', padding: '16px', background: T.card, borderRadius: '8px', border: `1px solid ${T.border}` }}>
                    <div style={{ fontSize: '12px', fontWeight: 'bold', marginBottom: '8px' }}>Current Audit</div>
                    <div style={{ fontSize: '11px', color: T.textDim }}>
                      Target: {state.current_audit.target}<br />
                      Chain: {state.current_audit.chain}<br />
                      Started: {new Date(state.current_audit.start_time).toLocaleTimeString()}
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* Findings Tab */}
            {tab === 'findings' && (
              <div>
                <div style={{ fontSize: '14px', fontWeight: 'bold', marginBottom: '16px' }}>
                  Findings {state.findings?.length > 0 && `(${state.findings.length})`}
                </div>
                {Object.keys(findingsBySeverity).length === 0 ? (
                  <div style={{ color: T.textDim, fontSize: '13px' }}>No findings yet. Start an audit to see results.</div>
                ) : (
                  ['Critical', 'High', 'Medium', 'Low', 'Informational', 'Unknown'].map(sev => {
                    const items = findingsBySeverity[sev];
                    if (!items) return null;
                    return (
                      <div key={sev}>
                        <div style={{ ...S.sectionTitle, color: severityColor(sev) }}>
                          {sev} ({items.length})
                        </div>
                        {items.map((f, i) => (
                          <div key={i} style={{ ...S.finding, ...severityBorder(sev) }}>
                            <div style={{ fontSize: '13px', fontWeight: 'bold' }}>{f.title || 'Untitled'}</div>
                            <div style={{ fontSize: '11px', color: T.textDim, marginTop: '4px' }}>
                              {f.contract && <span>{f.contract} • </span>}
                              Confidence: {((f.confidence || 0) * 100).toFixed(0)}%
                            </div>
                            {f.description && (
                              <div style={{ fontSize: '12px', color: T.textDim, marginTop: '8px', lineHeight: '1.5' }}>
                                {f.description}
                              </div>
                            )}
                            {f.attack_vector && (
                              <div style={{ fontSize: '11px', color: T.textMuted, marginTop: '6px' }}>
                                <strong>Attack:</strong> {f.attack_vector}
                              </div>
                            )}
                          </div>
                        ))}
                      </div>
                    );
                  })
                )}
              </div>
            )}

            {/* Report Tab */}
            {tab === 'report' && (
              <div>
                <div style={{ fontSize: '14px', fontWeight: 'bold', marginBottom: '16px' }}>Audit Report</div>
                {state.report ? (
                  <pre style={{ fontSize: '12px', lineHeight: '1.6', whiteSpace: 'pre-wrap', color: T.text }}>
                    {state.report}
                  </pre>
                ) : (
                  <div style={{ color: T.textDim, fontSize: '13px' }}>No report yet. Complete an audit to generate a report.</div>
                )}
              </div>
            )}

            {/* Logs Tab */}
            {tab === 'logs' && (
              <div ref={logsRef} style={{ height: '100%', overflowY: 'auto' }}>
                {state.logs.length === 0 ? (
                  <div style={{ color: T.textDim, fontSize: '13px' }}>No logs yet.</div>
                ) : (
                  state.logs.map((log, i) => (
                    <div key={i} style={S.logLine}>
                      <span style={S.logTime}>{new Date(log.time).toLocaleTimeString()}</span>
                      {log.message}
                    </div>
                  ))
                )}
              </div>
            )}
          </div>
        </div>

        {/* Right Sidebar */}
        <div style={S.rightSidebar}>
          <div style={S.sectionTitle}>RAG Database</div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', color: T.cyan }}>{ragStats.total_documents || 0}</div>
          <div style={{ fontSize: '10px', color: T.textDim }}>documents indexed</div>

          <div style={S.sectionTitle}>Tools</div>
          {Object.entries(tools).map(([name, info]) => (
            <div key={name} style={{ display: 'flex', justifyContent: 'space-between', fontSize: '11px', padding: '4px 0' }}>
              <span style={{ color: T.textDim }}>{name}</span>
              <span style={{ color: info.available ? T.green : T.red }}>
                {info.available ? '✓' : '✗'}
              </span>
            </div>
          ))}

          <div style={S.sectionTitle}>Quick Actions</div>
          <button style={{ ...S.button, width: '100%', fontSize: '11px', padding: '8px' }} onClick={() => {
            fetch('/api/rag/stats').then(r => r.json()).then(setRagStats).catch(() => {});
          }}>
            Refresh Stats
          </button>
        </div>
      </div>
    </div>
  );
}

export default App;
