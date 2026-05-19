"""
Agent Hub — FastAPI Backend
Web server that serves the React frontend and provides API + WebSocket.
"""

import os
import sys
import json
import asyncio
import subprocess
import signal
from datetime import datetime
from typing import Optional
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import dotenv

# Load environment
dotenv.load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
os.chdir(PROJECT_ROOT)

app = FastAPI(title="Agent Hub", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── State ────────────────────────────────────────────────
class HubState:
    def __init__(self):
        self.audit_process: Optional[subprocess.Popen] = None
        self.current_audit = None
        self.agents = {
            "recon": {"name": "RECON", "emoji": "🔍", "model": "gemini-2.0-flash", "status": "idle", "progress": 0, "output": ""},
            "logic_mapper": {"name": "LOGIC MAPPER", "emoji": "🧠", "model": "gemini-2.0-flash", "status": "idle", "progress": 0, "output": ""},
            "knowledge_rag": {"name": "KNOWLEDGE RAG", "emoji": "📚", "model": "gemini-2.0-flash", "status": "idle", "progress": 0, "output": ""},
            "attacker": {"name": "ATTACKER", "emoji": "⚔️", "model": "deepseek-chat", "status": "idle", "progress": 0, "output": ""},
            "poc_builder": {"name": "PoC BUILDER", "emoji": "💣", "model": "qwen-2.5-coder-32b", "status": "idle", "progress": 0, "output": ""},
            "reasoning": {"name": "REASONING", "emoji": "🎯", "model": "deepseek-chat", "status": "idle", "progress": 0, "output": ""},
            "reporter": {"name": "REPORTER", "emoji": "📝", "model": "gemini-2.0-flash", "status": "idle", "progress": 0, "output": ""},
        }
        self.findings = []
        self.report = ""
        self.logs = []
        self.connected_clients: list[WebSocket] = []

    def to_dict(self):
        return {
            "current_audit": self.current_audit,
            "agents": self.agents,
            "findings": self.findings,
            "report": self.report,
            "logs": self.logs[-100:],
            "is_running": self.audit_process is not None and self.audit_process.poll() is None,
        }

state = HubState()

# ─── WebSocket Manager ────────────────────────────────────
async def broadcast(data: dict):
    disconnected = []
    for client in state.connected_clients:
        try:
            await client.send_json(data)
        except:
            disconnected.append(client)
    for client in disconnected:
        state.connected_clients.remove(client)

# ─── Request Models ───────────────────────────────────────
class StartAuditRequest(BaseModel):
    target: str
    chain: str = "ethereum"

# ─── API Endpoints ────────────────────────────────────────

@app.get("/api/state")
async def get_state():
    return state.to_dict()

@app.get("/api/agents")
async def get_agents():
    return state.agents

@app.get("/api/findings")
async def get_findings():
    return state.findings

@app.get("/api/report")
async def get_report():
    return {"report": state.report}

@app.get("/api/rag/stats")
async def get_rag_stats():
    try:
        import sys, os
        sys.path.insert(0, str(PROJECT_ROOT))
        os.chdir(PROJECT_ROOT)
        from rag.database import get_rag_stats
        result = get_rag_stats()
        return result
    except Exception as e:
        import traceback
        return {"error": str(e), "trace": traceback.format_exc(), "total_documents": 0}

@app.get("/api/tools/status")
async def get_tools_status():
    tools = {
        "slither": "slither",
        "aderyn": "aderyn",
        "echidna": "echidna",
        "forge": "forge",
        "anvil": "anvil",
        "ollama": "ollama",
    }
    results = {}
    for name, cmd in tools.items():
        try:
            r = subprocess.run([cmd, "--version"], capture_output=True, text=True, timeout=5)
            results[name] = {"available": True, "version": r.stdout.strip().split("\n")[0] if r.stdout else "installed"}
        except:
            results[name] = {"available": False, "version": "not found"}
    return results

@app.post("/api/audit/start")
async def start_audit(req: StartAuditRequest):
    if state.audit_process and state.audit_process.poll() is None:
        return JSONResponse({"error": "Audit already running"}, status_code=400)

    # Reset state
    for agent in state.agents.values():
        agent["status"] = "idle"
        agent["progress"] = 0
        agent["output"] = ""
    state.findings = []
    state.report = ""
    state.logs = []
    state.current_audit = {
        "target": req.target,
        "chain": req.chain,
        "start_time": datetime.now().isoformat(),
    }

    await broadcast({"type": "audit_started", "data": state.current_audit})

    # Start audit subprocess
    python_path = os.path.join(PROJECT_ROOT, "venv", "bin", "python")
    env = os.environ.copy()
    env["OPENROUTER_API_KEY"] = os.getenv("OPENROUTER_API_KEY", "")

    state.audit_process = subprocess.Popen(
        [python_path, "main.py", req.target, req.chain],
        cwd=str(PROJECT_ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        env=env,
        text=True,
        bufsize=1,
    )

    # Start background task to read output
    asyncio.create_task(read_audit_output())

    return {"status": "started", "target": req.target, "chain": req.chain}

@app.post("/api/audit/stop")
async def stop_audit():
    if state.audit_process and state.audit_process.poll() is None:
        state.audit_process.terminate()
        state.audit_process.wait(timeout=10)
        state.audit_process = None
        state.current_audit = None
        for agent in state.agents.values():
            if agent["status"] == "running":
                agent["status"] = "idle"
        await broadcast({"type": "audit_stopped"})
        return {"status": "stopped"}
    return {"status": "not_running"}

# ─── Background: Read Audit Output ────────────────────────
async def read_audit_output():
    """Read audit subprocess output and broadcast via WebSocket."""
    if not state.audit_process:
        return

    process = state.audit_process
    agent_names = {
        "RECON": "recon",
        "LOGIC MAPPER": "logic_mapper",
        "KNOWLEDGE RAG": "knowledge_rag",
        "ATTACKER": "attacker",
        "PoC BUILDER": "poc_builder",
        "REASONING": "reasoning",
        "REPORTER": "reporter",
    }

    while process.poll() is None:
        line = process.stdout.readline()
        if not line:
            await asyncio.sleep(0.1)
            continue

        line = line.strip()
        if not line:
            continue

        # Add to logs
        log_entry = {"time": datetime.now().isoformat(), "message": line}
        state.logs.append(log_entry)

        # Parse agent output
        for name, agent_id in agent_names.items():
            if f"[{name}]" in line:
                state.agents[agent_id]["status"] = "running"
                state.agents[agent_id]["output"] = line
                if "Done" in line:
                    state.agents[agent_id]["status"] = "done"
                    state.agents[agent_id]["progress"] = 100
                break

        await broadcast({"type": "log", "data": log_entry})

    # Process finished
    return_code = process.poll()
    state.audit_process = None

    # Try to read report
    report_files = sorted([f for f in os.listdir(PROJECT_ROOT) if f.startswith("audit_report_") and f.endswith(".md")])
    if report_files:
        report_path = os.path.join(PROJECT_ROOT, report_files[-1])
        with open(report_path, "r") as f:
            state.report = f.read()

    await broadcast({
        "type": "audit_complete",
        "success": return_code == 0,
        "report": state.report,
    })

# ─── WebSocket ─────────────────────────────────────────────
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    state.connected_clients.append(websocket)
    try:
        # Send current state on connect
        await websocket.send_json({"type": "state", "data": state.to_dict()})
        while True:
            # Keep connection alive, handle incoming messages
            data = await websocket.receive_text()
            msg = json.loads(data)
            if msg.get("type") == "ping":
                await websocket.send_json({"type": "pong"})
    except WebSocketDisconnect:
        state.connected_clients.remove(websocket)

# ─── Serve React Frontend ─────────────────────────────────
build_dir = os.path.join(os.path.dirname(__file__), "..", "ui", "build")
if os.path.exists(build_dir):
    app.mount("/", StaticFiles(directory=build_dir, html=True), name="frontend")

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 3000))
    print(f"\n⚡ Agent Hub running at http://localhost:{port}\n")
    uvicorn.run(app, host="0.0.0.0", port=port, log_level="warning")
