/*
 * Agent Hub Dashboard — Backend API.
 * Express.js server that connects to the LangGraph audit system.
 * Provides REST API + WebSocket for real-time updates.
 */

const express = require('express');
const { WebSocketServer } = require('ws');
const http = require('http');
const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');

const app = express();
const server = http.createServer(app);
const wss = new WebSocketServer({ server });

app.use(express.json());
app.use(express.static(path.join(__dirname, '../ui/build')));

// ─── State ────────────────────────────────────────────────
const state = {
    currentAudit: null,
    agents: {
        recon: { status: 'idle', progress: 0, output: '' },
        logic_mapper: { status: 'idle', progress: 0, output: '' },
        knowledge_rag: { status: 'idle', progress: 0, output: '' },
        attacker: { status: 'idle', progress: 0, output: '' },
        poc_builder: { status: 'idle', progress: 0, output: '' },
        reasoning: { status: 'idle', progress: 0, output: '' },
        reporter: { status: 'idle', progress: 0, output: '' },
    },
    findings: [],
    report: '',
    logs: [],
};

// ─── Broadcast to all WebSocket clients ───────────────────
function broadcast(data) {
    const msg = JSON.stringify(data);
    wss.clients.forEach(client => {
        if (client.readyState === 1) {
            client.send(msg);
        }
    });
}

function log(message) {
    const entry = { time: new Date().toISOString(), message };
    state.logs.push(entry);
    broadcast({ type: 'log', data: entry });
    console.log(`[${entry.time}] ${message}`);
}

// ─── API Routes ───────────────────────────────────────────

// Get current state
app.get('/api/state', (req, res) => {
    res.json(state);
});

// Start an audit
app.post('/api/audit/start', (req, res) => {
    const { target, chain } = req.body;

    if (!target) {
        return res.status(400).json({ error: 'Target repo/path required' });
    }

    if (state.currentAudit) {
        return res.status(400).json({ error: 'Audit already running' });
    }

    // Reset state
    Object.keys(state.agents).forEach(name => {
        state.agents[name] = { status: 'idle', progress: 0, output: '' };
    });
    state.findings = [];
    state.report = '';
    state.logs = [];
    state.currentAudit = { target, chain: chain || 'ethereum', startTime: new Date().toISOString() };

    log(`Starting audit: ${target}`);

    // Run the Python audit system
    const pythonCmd = path.join(__dirname, '../venv/bin/python');
    const scriptPath = path.join(__dirname, '../main.py');

    const child = spawn(pythonCmd, [scriptPath, target, chain || 'ethereum'], {
        cwd: path.join(__dirname, '..'),
        env: { ...process.env },
    });

    child.stdout.on('data', (data) => {
        const text = data.toString();
        log(text.trim());

        // Parse agent progress from output
        const agentNames = ['RECON', 'LOGIC MAPPER', 'KNOWLEDGE RAG', 'ATTACKER', 'PoC BUILDER', 'REASONING', 'REPORTER'];
        agentNames.forEach(name => {
            if (text.includes(`[${name}]`)) {
                const agentKey = name.toLowerCase().replace(/ /g, '_');
                state.agents[agentKey] = {
                    status: text.includes('Done') ? 'done' : 'running',
                    progress: state.agents[agentKey]?.progress || 0,
                    output: text.trim(),
                };
                broadcast({ type: 'agent_update', agent: agentKey, data: state.agents[agentKey] });
            }
        });
    });

    child.stderr.on('data', (data) => {
        log(`ERROR: ${data.toString().trim()}`);
    });

    child.on('close', (code) => {
        log(`Audit process exited with code ${code}`);
        state.currentAudit = null;

        // Try to read the report
        const reportDir = path.join(__dirname, '..');
        if (fs.existsSync(reportDir)) {
            const reportFiles = fs.readdirSync(reportDir)
                .filter(f => f.startsWith('audit_report_') && f.endsWith('.md'));

            if (reportFiles.length > 0) {
                const latestReport = reportFiles.sort().pop();
                state.report = fs.readFileSync(
                    path.join(reportDir, latestReport), 'utf-8'
                );
            }
        }

        broadcast({ type: 'audit_complete', success: code === 0 });
    });

    res.json({ status: 'started', target });
});

// Stop current audit
app.post('/api/audit/stop', (req, res) => {
    log('Audit stop requested');
    res.json({ status: 'stopping' });
});

// Get RAG stats
app.get('/api/rag/stats', (req, res) => {
    res.json({ total_documents: 0, status: 'not_initialized' });
});

// ─── WebSocket ────────────────────────────────────────────
wss.on('connection', (ws) => {
    log('Dashboard client connected');
    ws.send(JSON.stringify({ type: 'state', data: state }));

    ws.on('close', () => {
        log('Dashboard client disconnected');
    });
});

// ─── Start Server ─────────────────────────────────────────
const PORT = process.env.PORT || 3000;
server.listen(PORT, () => {
    log(`Agent Hub Dashboard running on http://localhost:${PORT}`);
});
