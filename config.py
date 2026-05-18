"""
Audit System Configuration
All models, API keys, and settings in one place.
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ─── API Keys ───────────────────────────────────────────────
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"

# ─── Model Assignments (OpenRouter free tier) ──────────────
MODELS = {
    "recon": "google/gemini-2.0-flash-001",
    "logic_mapper": "google/gemini-2.0-flash-001",
    "attacker": "deepseek/deepseek-chat",
    "knowledge_rag": "google/gemini-2.0-flash-001",
    "poc_builder": "qwen/qwen-2.5-coder-32b-instruct",
    "reasoning": "deepseek/deepseek-chat",
    "reporter": "google/gemini-2.0-flash-001",
}

# ─── RAG Configuration ─────────────────────────────────────
RAG_DB_PATH = "./rag/chroma_db"
RAG_COLLECTION = "audit_reports"
EMBEDDING_MODEL = "nomic-embed-text"  # Ollama local

# ─── Ollama ────────────────────────────────────────────────
OLLAMA_BASE_URL = "http://localhost:11434"

# ─── Tools ─────────────────────────────────────────────────
SLITHER_PATH = "slither"
ECHIDNA_PATH = "echidna"
ADERYN_PATH = "aderyn"
FORGE_PATH = "forge"
ANVIL_PATH = "anvil"

# ─── Audit Settings ────────────────────────────────────────
MAX_AGENT_TURNS = 10          # Max iterations per agent
MAX_TOTAL_TURNS = 70          # Max total iterations for full audit
MAINNET_FORK_URL = os.getenv("MAINNET_FORK_URL", "")  # Alchemy/Infura URL
MAINNET_CHAIN_ID = 1

# ─── Dashboard ─────────────────────────────────────────────
DASHBOARD_PORT = 3000
DASHBOARD_WS_PORT = 3001
