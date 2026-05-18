# Audit System — Smart Contract Security Auditing

An automated smart contract security auditing system powered by 7 AI agents.
Uses LangGraph for agent orchestration, ChromaDB for RAG, and Foundry for PoC execution.

## Architecture

```
[Recon] → [Logic Mapper] → [Knowledge RAG] → [Attacker] → [PoC Builder] → [Reasoning] → [Reporter]
```

All agents communicate through a shared state object managed by LangGraph.

## Agents

| # | Agent | Model | Job |
|---|-------|-------|-----|
| 1 | Recon | gemini-2.0-flash | Fetch source, docs, map dependencies |
| 2 | Logic Mapper | gemini-2.0-flash | Understand protocol, map invariants |
| 3 | Knowledge RAG | gemini-2.0-flash | Search 2000+ audit reports |
| 4 | Attacker | deepseek-chat | Multi-pass vulnerability finding |
| 5 | PoC Builder | qwen-2.5-coder-32b | Generate & execute exploits on mainnet fork |
| 6 | Reasoning | deepseek-chat | Score severity, kill false positives |
| 7 | Reporter | gemini-2.0-flash | Format final audit report |

## Tools

- **Slither** — Static analysis (reentrancy, unchecked transfers, etc.)
- **Aderyn** (Cyfrin) — Solidity-specific security analysis
- **Echidna** — Symbolic execution / fuzzing
- **Foundry** (Anvil + Forge) — Mainnet fork testing, PoC execution
- **ChromaDB** — RAG vector database for knowledge

## Setup

```bash
# 1. Clone and enter the repo
cd audit-system

# 2. Create virtual environment (Python 3.11)
python3.11 -m venv venv
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
# Edit .env with your OpenRouter API key

# 5. Start Ollama (for RAG embeddings)
ollama serve
ollama pull nomic-embed-text

# 6. Ingest audit reports into RAG
python rag/ingest.py ./audit_reports/

# 7. Run an audit
python main.py https://github.com/user/protocol ethereum

# 8. Start the dashboard
cd dashboard/api && npm install && node server.js
```

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `OPENROUTER_API_KEY` | Yes | API key for OpenRouter (free tier works) |
| `MAINNET_FORK_URL` | No | Alchemy/Infura URL for mainnet fork testing |

## Dashboard

The Agent Hub Dashboard runs on `http://localhost:3000` and provides:
- Real-time agent status monitoring
- Live audit logs
- Audit report viewer
- Start/stop audit controls

## Cost

Everything runs at $0:
- OpenRouter free tier for LLM API
- Ollama local for embeddings
- All tools are open source
- Optional: VPS deployment (~$9/mo) for 24/7 operation
