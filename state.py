"""
Shared State for the Audit System.
All agents read from and write to this state.
This is the backbone of the entire system.
"""

from typing import TypedDict, Optional
from pydantic import BaseModel, Field
from datetime import datetime


# ─── Finding Model ─────────────────────────────────────────
class Finding(BaseModel):
    """A single vulnerability finding."""
    id: str = Field(default="")
    agent: str = Field(default="")           # Which agent found it
    title: str = Field(default="")
    description: str = Field(default="")
    severity: str = Field(default="Unknown")  # Critical / High / Medium / Low / Informational
    confidence: float = Field(default=0.0)    # 0.0 to 1.0
    contract: str = Field(default="")         # Which contract/file
    line_numbers: list[int] = Field(default_factory=list)
    code_snippet: str = Field(default="")
    attack_vector: str = Field(default="")
    economic_impact: str = Field(default="")
    poc_code: str = Field(default="")         # Solidity PoC
    poc_result: str = Field(default="")       # Execution result
    recommendation: str = Field(default="")
    false_positive: bool = Field(default=False)
    similar_findings_rag: list[str] = Field(default_factory=list)
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())


# ─── Protocol Model ────────────────────────────────────────
class ProtocolModel(BaseModel):
    """Understanding of the protocol's intent and design."""
    name: str = Field(default="")
    description: str = Field(default="")
    purpose: str = Field(default="")          # What is this protocol supposed to do?
    economic_model: str = Field(default="")   # Who earns what, when, why
    invariants: list[str] = Field(default_factory=list)  # Things that should always be true
    actors: list[str] = Field(default_factory=list)      # User, Admin, Oracle, etc.
    key_functions: dict = Field(default_factory=dict)    # function_name -> description
    external_dependencies: list[str] = Field(default_factory=list)  # Other protocols
    risks_identified: list[str] = Field(default_factory=list)
    intent_vs_implementation_gaps: list[str] = Field(default_factory=list)


# ─── Attack Pattern ────────────────────────────────────────
class AttackPattern(BaseModel):
    """A known attack pattern from the RAG database."""
    pattern_id: str = Field(default="")
    name: str = Field(default="")
    category: str = Field(default="")         # reentrancy, oracle_manipulation, etc.
    description: str = Field(default="")
    pre_conditions: list[str] = Field(default_factory=list)
    detection_method: str = Field(default="")
    exploit_template: str = Field(default="")
    severity: str = Field(default="")
    source_report: str = Field(default="")


# ─── Main Shared State ─────────────────────────────────────
class AuditState(TypedDict):
    """
    Shared state that ALL agents read from and write to.
    This is passed between agents via LangGraph.
    """

    # ── Input ──────────────────────────────────────────────
    target_repo: str                # GitHub repo URL or local path
    target_contracts: list          # List of contract file paths
    chain: str                      # ethereum, polygon, arbitrum, etc.

    # ── Recon Output ───────────────────────────────────────
    contract_source: str            # Full source code
    contract_files: dict            # filename -> source code
    documentation: str              # README, whitepaper, comments
    dependencies: list              # External contracts/protocols
    recon_done: bool

    # ── Logic Mapper Output ────────────────────────────────
    protocol_model: ProtocolModel   # Structured protocol understanding
    invariants: list                # List of invariants to test
    logic_mapper_done: bool

    # ── Knowledge RAG Output ───────────────────────────────
    relevant_patterns: list         # Attack patterns found in RAG
    similar_vulnerabilities: list   # Similar bugs from past audits
    rag_done: bool

    # ── Attacker Output ────────────────────────────────────
    findings: list                  # List of Finding objects
    attack_log: list                # Log of all attack attempts
    attacker_done: bool

    # ── PoC Builder Output ─────────────────────────────────
    poc_results: list               # PoC execution results
    poc_done: bool

    # ── Reasoning Output ───────────────────────────────────
    scored_findings: list           # Findings with severity scored
    false_positives_removed: list   # Findings marked as false positives
    reasoning_done: bool

    # ── Reporter Output ────────────────────────────────────
    final_report: str               # Formatted audit report
    report_done: bool

    # ── System ─────────────────────────────────────────────
    current_agent: str              # Which agent is currently running
    turn_count: int                 # Total agent turns so far
    errors: list                    # Any errors encountered
    start_time: str                 # When the audit started
    status: str                     # running / completed / failed
