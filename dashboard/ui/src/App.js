import React, { useState, useEffect, useCallback } from 'react';

// ─── Styles ───────────────────────────────────────────────
const styles = {
    container: {
        minHeight: '100vh',
        background: '#0a0a0a',
        color: '#e0e0e0',
        fontFamily: "'SF Mono', 'Fira Code', monospace",
    },
    header: {
        background: '#111',
        borderBottom: '1px solid #222',
        padding: '16px 24px',
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
    },
    title: {
        fontSize: '18px',
        fontWeight: 'bold',
        color: '#00ff88',
    },
    main: {
        display: 'grid',
        gridTemplateColumns: '300px 1fr 350px',
        height: 'calc(100vh - 60px)',
    },
    sidebar: {
        background: '#111',
        borderRight: '1px solid #222',
        padding: '16px',
        overflowY: 'auto',
    },
    center: {
        padding: '16px',
        overflowY: 'auto',
    },
    rightPanel: {
        background: '#111',
        borderLeft: '1px solid #222',
        padding: '16px',
        overflowY: 'auto',
    },
    agentCard: {
        background: '#1a1a1a',
        border: '1px solid #333',
        borderRadius: '8px',
        padding: '12px',
        marginBottom: '8px',
    },
    agentRunning: {
        borderColor: '#00ff88',
        boxShadow: '0 0 10px rgba(0, 255, 136, 0.2)',
    },
    agentDone: {
        borderColor: '#4488ff',
    },
    agentIdle: {
        opacity: 0.5,
    },
    agentName: {
        fontSize: '12px',
        fontWeight: 'bold',
        textTransform: 'uppercase',
        letterSpacing: '1px',
    },
    agentStatus: {
        fontSize: '10px',
        marginTop: '4px',
    },
    statusIdle: { color: '#666' },
    statusRunning: { color: '#00ff88' },
    statusDone: { color: '#4488ff' },
    input: {
        width: '100%',
        background: '#1a1a1a',
        border: '1px solid #333',
        borderRadius: '8px',
        padding: '12px',
        color: '#e0e0e0',
        fontSize: '13px',
        marginBottom: '8px',
        outline: 'none',
    },
    button: {
        width: '100%',
        background: '#00ff88',
        color: '#0a0a0a',
        border: 'none',
        borderRadius: '8px',
        padding: '12px',
        fontSize: '13px',
        fontWeight: 'bold',
        cursor: 'pointer',
        marginBottom: '8px',
    },
    buttonDisabled: {
        background: '#333',
        color: '#666',
        cursor: 'not-allowed',
    },
    logEntry: {
        fontSize: '11px',
        padding: '4px 0',
        borderBottom: '1px solid #1a1a1a',
        color: '#888',
    },
    logTime: {
        color: '#555',
        marginRight: '8px',
    },
    finding: {
        background: '#1a1a1a',
        border: '1px solid #333',
        borderRadius: '8px',
        padding: '12px',
        marginBottom: '8px',
    },
    severityCritical: { borderLeft: '3px solid #ff0044' },
    severityHigh: { borderLeft: '3px solid #ff8800' },
    severityMedium: { borderLeft: '3px solid #ffcc00' },
    severityLow: { borderLeft: '3px solid #4488ff' },
    severityInfo: { borderLeft: '3px solid #666' },
    sectionTitle: {
        fontSize: '11px',
        textTransform: 'uppercase',
        letterSpacing: '2px',
        color: '#666',
        marginBottom: '12px',
    },
    reportContent: {
        fontSize: '13px',
        lineHeight: '1.6',
        whiteSpace: 'pre-wrap',
    },
};

// ─── Agent Status Component ───────────────────────────────
function AgentCard({ name, data }) {
    const status = data?.status || 'idle';
    const cardStyle = {
        ...styles.agentCard,
        ...(status === 'running' ? styles.agentRunning : {}),
        ...(status === 'done' ? styles.agentDone : {}),
        ...(status === 'idle' ? styles.agentIdle : {}),
    };

    const statusColor = {
        idle: styles.statusIdle,
        running: styles.statusRunning,
        done: styles.statusDone,
    };

    const statusIcon = {
        idle: '○',
        running: '●',
        done: '✓',
    };

    return (
        <div style={cardStyle}>
            <div style={styles.agentName}>{name.replace(/_/g, ' ')}</div>
            <div style={{ ...styles.agentStatus, ...statusColor[status] }}>
                {statusIcon[status]} {status}
            </div>
        </div>
    );
}

// ─── Main App ─────────────────────────────────────────────
function App() {
    const [state, setState] = useState({
        currentAudit: null,
        agents: {},
        findings: [],
        report: '',
        logs: [],
    });
    const [target, setTarget] = useState('');
    const [chain, setChain] = useState('ethereum');
    const [ws, setWs] = useState(null);

    // Connect to WebSocket
    useEffect(() => {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${protocol}//${window.location.host}`;
        const socket = new WebSocket(wsUrl);

        socket.onopen = () => console.log('WebSocket connected');
        socket.onmessage = (event) => {
            const msg = JSON.parse(event.data);
            if (msg.type === 'state') {
                setState(msg.data);
            } else if (msg.type === 'log') {
                setState(prev => ({
                    ...prev,
                    logs: [...prev.logs.slice(-100), msg.data],
                }));
            } else if (msg.type === 'agent_update') {
                setState(prev => ({
                    ...prev,
                    agents: {
                        ...prev.agents,
                        [msg.agent]: msg.data,
                    },
                }));
            } else if (msg.type === 'audit_complete') {
                setState(prev => ({ ...prev, currentAudit: null }));
            }
        };
        socket.onclose = () => console.log('WebSocket disconnected');

        setWs(socket);
        return () => socket.close();
    }, []);

    // Fetch initial state
    useEffect(() => {
        fetch('/api/state')
            .then(res => res.json())
            .then(data => setState(data))
            .catch(() => {});
    }, []);

    const startAudit = useCallback(() => {
        if (!target) return;
        fetch('/api/audit/start', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ target, chain }),
        });
    }, [target, chain]);

    const agentNames = ['recon', 'logic_mapper', 'knowledge_rag', 'attacker', 'poc_builder', 'reasoning', 'reporter'];

    return (
        <div style={styles.container}>
            {/* Header */}
            <div style={styles.header}>
                <div style={styles.title}>⚡ AGENT HUB — Audit System</div>
                <div style={{ fontSize: '12px', color: '#666' }}>
                    {state.currentAudit ? `Auditing: ${state.currentAudit.target}` : 'Ready'}
                </div>
            </div>

            <div style={styles.main}>
                {/* Left Sidebar — Agents */}
                <div style={styles.sidebar}>
                    <div style={styles.sectionTitle}>Agents</div>
                    {agentNames.map(name => (
                        <AgentCard key={name} name={name} data={state.agents?.[name]} />
                    ))}
                </div>

                {/* Center — Controls & Report */}
                <div style={styles.center}>
                    {/* Audit Controls */}
                    <div style={styles.sectionTitle}>New Audit</div>
                    <input
                        style={styles.input}
                        placeholder="GitHub repo URL or local path..."
                        value={target}
                        onChange={e => setTarget(e.target.value)}
                    />
                    <input
                        style={styles.input}
                        placeholder="Chain (ethereum, polygon, arbitrum...)"
                        value={chain}
                        onChange={e => setChain(e.target.value)}
                    />
                    <button
                        style={{
                            ...styles.button,
                            ...(state.currentAudit ? styles.buttonDisabled : {}),
                        }}
                        onClick={startAudit}
                        disabled={!!state.currentAudit}
                    >
                        {state.currentAudit ? 'Audit Running...' : 'Start Audit'}
                    </button>

                    {/* Report */}
                    {state.report && (
                        <>
                            <div style={{ ...styles.sectionTitle, marginTop: '24px' }}>Audit Report</div>
                            <div style={styles.reportContent}>{state.report}</div>
                        </>
                    )}

                    {/* Findings */}
                    {state.findings && state.findings.length > 0 && (
                        <>
                            <div style={{ ...styles.sectionTitle, marginTop: '24px' }}>
                                Findings ({state.findings.length})
                            </div>
                            {state.findings.map((f, i) => (
                                <div
                                    key={i}
                                    style={{
                                        ...styles.finding,
                                        ...styles[`severity${f.severity}`] || {},
                                    }}
                                >
                                    <div style={{ fontWeight: 'bold' }}>{f.title}</div>
                                    <div style={{ fontSize: '11px', color: '#888', marginTop: '4px' }}>
                                        {f.severity} • {f.contract}
                                    </div>
                                </div>
                            ))}
                        </>
                    )}
                </div>

                {/* Right Panel — Logs */}
                <div style={styles.rightPanel}>
                    <div style={styles.sectionTitle}>Live Logs</div>
                    {state.logs.map((log, i) => (
                        <div key={i} style={styles.logEntry}>
                            <span style={styles.logTime}>
                                {new Date(log.time).toLocaleTimeString()}
                            </span>
                            {log.message}
                        </div>
                    ))}
                </div>
            </div>
        </div>
    );
}

export default App;
