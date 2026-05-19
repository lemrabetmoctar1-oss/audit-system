#!/usr/bin/env python3
"""
Agent Hub — CLI Controller
A beautiful terminal UI to manage and monitor all audit agents.

Usage:
    python hub.py              # Start the interactive hub
    python hub.py status       # Show agent status
    python hub.py audit <url>  # Start an audit
    python hub.py stop         # Stop current audit
    python hub.py report       # Show last report
    python hub.py agents       # List all agents
    python hub.py rag          # Show RAG database stats
"""

import os
import sys
import json
import time
import subprocess
import signal
from datetime import datetime

# ─── ANSI Colors ───────────────────────────────────────────
class C:
    RESET   = "\033[0m"
    BOLD    = "\033[1m"
    DIM     = "\033[2m"
    RED     = "\033[91m"
    GREEN   = "\033[92m"
    YELLOW  = "\033[93m"
    BLUE    = "\033[94m"
    MAGENTA = "\033[95m"
    CYAN    = "\033[96m"
    WHITE   = "\033[97m"
    BG_RED    = "\033[41m"
    BG_GREEN  = "\033[42m"
    BG_YELLOW = "\033[43m"
    BG_BLUE   = "\033[44m"
    BG_CYAN   = "\033[46m"

# ─── Agent Definitions ────────────────────────────────────
AGENTS = [
    {
        "id": "recon",
        "name": "RECON",
        "emoji": "🔍",
        "color": C.CYAN,
        "model": "gemini-2.0-flash",
        "description": "Fetch repo, map structure, find dependencies",
        "status": "idle",
        "progress": 0,
    },
    {
        "id": "logic_mapper",
        "name": "LOGIC MAPPER",
        "emoji": "🧠",
        "color": C.MAGENTA,
        "model": "gemini-2.0-flash",
        "description": "Understand protocol, map invariants, find logic gaps",
        "status": "idle",
        "progress": 0,
    },
    {
        "id": "knowledge_rag",
        "name": "KNOWLEDGE RAG",
        "emoji": "📚",
        "color": C.BLUE,
        "model": "gemini-2.0-flash",
        "description": "Search 2000+ audit reports for patterns",
        "status": "idle",
        "progress": 0,
    },
    {
        "id": "attacker",
        "name": "ATTACKER",
        "emoji": "⚔️",
        "color": C.RED,
        "model": "deepseek-chat",
        "description": "Multi-pass vulnerability finding (5 attack angles)",
        "status": "idle",
        "progress": 0,
    },
    {
        "id": "poc_builder",
        "name": "PoC BUILDER",
        "emoji": "💣",
        "color": C.YELLOW,
        "model": "qwen-2.5-coder-32b",
        "description": "Generate & execute exploits on mainnet fork",
        "status": "idle",
        "progress": 0,
    },
    {
        "id": "reasoning",
        "name": "REASONING",
        "emoji": "🎯",
        "color": C.GREEN,
        "model": "deepseek-chat",
        "description": "Score severity, kill false positives",
        "status": "idle",
        "progress": 0,
    },
    {
        "id": "reporter",
        "name": "REPORTER",
        "emoji": "📝",
        "color": C.WHITE,
        "model": "gemini-2.0-flash",
        "description": "Format final professional audit report",
        "status": "idle",
        "progress": 0,
    },
]

# ─── UI Functions ──────────────────────────────────────────
def clear():
    os.system("clear" if os.name != "nt" else "cls")

def print_banner():
    print(f"""
{C.CYAN}{C.BOLD}╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║   ⚡  A G E N T   H U B  —  Audit System Controller         ║
║                                                              ║
║   7 AI Agents · LangGraph · RAG · Foundry · $0              ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝{C.RESET}
""")

def print_agent_card(agent, width=62):
    """Print a single agent card."""
    status = agent["status"]
    emoji = agent["emoji"]
    name = agent["name"]
    color = agent["color"]
    model = agent["model"]
    desc = agent["description"]
    progress = agent["progress"]

    # Status indicator
    if status == "running":
        status_icon = f"{C.GREEN}● RUNNING{C.RESET}"
        border = f"{C.GREEN}┌{'─' * width}┐{C.RESET}"
        border_end = f"{C.GREEN}└{'─' * width}┘{C.RESET}"
    elif status == "done":
        status_icon = f"{C.BLUE}✓ DONE{C.RESET}"
        border = f"{C.BLUE}┌{'─' * width}┐{C.RESET}"
        border_end = f"{C.BLUE}└{'─' * width}┘{C.RESET}"
    elif status == "error":
        status_icon = f"{C.RED}✗ ERROR{C.RESET}"
        border = f"{C.RED}┌{'─' * width}┐{C.RESET}"
        border_end = f"{C.RED}└{'─' * width}┘{C.RESET}"
    else:
        status_icon = f"{C.DIM}○ IDLE{C.RESET}"
        border = f"{C.DIM}┌{'─' * width}┐{C.RESET}"
        border_end = f"{C.DIM}└{'─' * width}┘{C.RESET}"

    # Progress bar
    bar_width = 20
    filled = int(bar_width * progress / 100)
    bar = "█" * filled + "░" * (bar_width - filled)
    if status == "running":
        progress_bar = f"{C.GREEN}{bar}{C.RESET} {progress}%"
    elif status == "done":
        progress_bar = f"{C.BLUE}{bar}{C.RESET} 100%"
    else:
        progress_bar = f"{C.DIM}{bar}{C.RESET} 0%"

    print(f"  {border}")
    print(f"  {C.DIM}│{C.RESET} {color}{C.BOLD}{emoji} {name:<20}{C.RESET}  {status_icon}")
    print(f"  {C.DIM}│{C.RESET} {C.DIM}Model:{C.RESET} {model}")
    print(f"  {C.DIM}│{C.RESET} {C.DIM}{desc}{C.RESET}")
    print(f"  {C.DIM}│{C.RESET} {progress_bar}")
    print(f"  {border_end}")

def print_all_agents():
    """Print all agent cards."""
    print(f"\n{C.BOLD}  AGENTS{C.RESET}\n")
    for agent in AGENTS:
        print_agent_card(agent)
        print()

def print_menu():
    """Print the main menu."""
    print(f"""
{C.BOLD}  COMMANDS:{C.RESET}
  {C.GREEN}1{C.RESET}  Start Audit        {C.DIM}— Run full audit on a target{C.RESET}
  {C.GREEN}2{C.RESET}  Agent Status       {C.DIM}— View detailed agent status{C.RESET}
  {C.GREEN}3{C.RESET}  RAG Database       {C.DIM}— View RAG stats & ingest reports{C.RESET}
  {C.GREEN}4{C.RESET}  Last Report        {C.DIM}— View the last audit report{C.RESET}
  {C.GREEN}5{C.RESET}  Stop Audit         {C.DIM}— Stop the current audit{C.RESET}
  {C.GREEN}6{C.RESET}  Settings           {C.DIM}— View/change configuration{C.RESET}
  {C.GREEN}7{C.RESET}  Tools Status       {C.DIM}— Check Slither/Aderyn/Echidna{C.RESET}
  {C.GREEN}8{C.RESET}  Dashboard          {C.DIM}— Start web dashboard{C.RESET}
  {C.GREEN}9{C.RESET}  Push to GitHub     {C.DIM}— Commit & push changes{C.RESET}
  {C.RED}q{C.RESET}  Quit               {C.DIM}— Exit the hub{C.RESET}
""")

def print_tools_status():
    """Check and print tool availability."""
    tools = [
        ("Slither", "slither --version"),
        ("Aderyn", "aderyn --version"),
        ("Echidna", "echidna --version"),
        ("Forge", "forge --version"),
        ("Anvil", "anvil --version"),
        ("Ollama", "ollama --version"),
    ]

    print(f"\n{C.BOLD}  TOOLS STATUS{C.RESET}\n")
    for name, cmd in tools:
        try:
            result = subprocess.run(cmd.split(), capture_output=True, text=True, timeout=5)
            version = result.stdout.strip().split("\n")[0] if result.stdout else "installed"
            print(f"  {C.GREEN}✓{C.RESET} {name:<15} {C.DIM}{version}{C.RESET}")
        except:
            print(f"  {C.RED}✗{C.RESET} {name:<15} {C.DIM}not found{C.RESET}")
    print()

def print_rag_stats():
    """Print RAG database statistics."""
    print(f"\n{C.BOLD}  RAG DATABASE{C.RESET}\n")
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from rag.database import get_rag_stats
        stats = get_rag_stats()
        print(f"  Documents:    {C.CYAN}{stats['total_documents']}{C.RESET}")
        print(f"  Collection:   {stats['collection_name']}")
        print(f"  Embeddings:   {stats['embedding_model']}")
    except Exception as e:
        print(f"  {C.YELLOW}Not initialized yet{C.RESET}")
        print(f"  {C.DIM}Run: ollama pull nomic-embed-text{C.RESET}")
        print(f"  {C.DIM}Then: python rag/ingest.py ./audit_reports/{C.RESET}")
    print()

def start_audit_interactive():
    """Start an audit with user input."""
    print(f"\n{C.BOLD}  START AUDIT{C.RESET}\n")
    target = input(f"  {C.CYAN}Target repo URL or path:{C.RESET} ").strip()
    if not target:
        print(f"  {C.YELLOW}Cancelled{C.RESET}")
        return

    chain = input(f"  {C.CYAN}Chain (ethereum/polygon/arbitrum) [ethereum]:{C.RESET} ").strip()
    if not chain:
        chain = "ethereum"

    print(f"\n  {C.GREEN}Starting audit...{C.RESET}")
    print(f"  Target: {target}")
    print(f"  Chain:  {chain}")
    print()

    # Run the audit
    try:
        result = subprocess.run(
            [sys.executable, "main.py", target, chain],
            cwd=os.path.dirname(os.path.abspath(__file__)),
        )
        if result.returncode == 0:
            print(f"\n  {C.GREEN}✓ Audit complete!{C.RESET}")
        else:
            print(f"\n  {C.RED}✗ Audit failed (exit code {result.returncode}){C.RESET}")
    except KeyboardInterrupt:
        print(f"\n  {C.YELLOW}Audit interrupted{C.RESET}")
    except Exception as e:
        print(f"\n  {C.RED}Error: {e}{C.RESET}")

def view_last_report():
    """View the last audit report."""
    print(f"\n{C.BOLD}  LAST REPORT{C.RESET}\n")

    # Find the latest report file
    report_files = []
    for f in os.listdir(os.path.dirname(os.path.abspath(__file__))):
        if f.startswith("audit_report_") and f.endswith(".md"):
            report_files.append(f)

    if not report_files:
        print(f"  {C.YELLOW}No reports found. Run an audit first.{C.RESET}")
        return

    latest = sorted(report_files)[-1]
    print(f"  File: {C.CYAN}{latest}{C.RESET}\n")

    with open(latest, "r") as f:
        content = f.read()
        # Print first 100 lines
        lines = content.split("\n")
        for line in lines[:100]:
            print(f"  {line}")
        if len(lines) > 100:
            print(f"\n  {C.DIM}... ({len(lines) - 100} more lines){C.RESET}")
    print()

def start_dashboard():
    """Start the web dashboard."""
    print(f"\n  {C.CYAN}Starting dashboard on http://localhost:3000{C.RESET}")
    try:
        subprocess.Popen(
            ["node", "server.js"],
            cwd=os.path.join(os.path.dirname(os.path.abspath(__file__)), "dashboard", "api"),
        )
        print(f"  {C.GREEN}✓ Dashboard started{C.RESET}")
    except Exception as e:
        print(f"  {C.RED}Error: {e}{C.RESET}")
    print()

def push_to_github():
    """Commit and push changes to GitHub."""
    print(f"\n{C.BOLD}  PUSH TO GITHUB{C.RESET}\n")
    msg = input(f"  {C.CYAN}Commit message:{C.RESET} ").strip()
    if not msg:
        msg = f"Update audit system — {datetime.now().strftime('%Y-%m-%d %H:%M')}"

    try:
        subprocess.run(["git", "add", "-A"], check=True)
        subprocess.run(["git", "commit", "-m", msg], check=True)
        subprocess.run(["git", "push"], check=True)
        print(f"  {C.GREEN}✓ Pushed to GitHub{C.RESET}")
    except subprocess.CalledProcessError as e:
        print(f"  {C.RED}Git error: {e}{C.RESET}")
    except Exception as e:
        print(f"  {C.RED}Error: {e}{C.RESET}")
    print()

def print_settings():
    """Print current settings."""
    print(f"\n{C.BOLD}  SETTINGS{C.RESET}\n")

    config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if os.path.exists(config_path):
        with open(config_path, "r") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, val = line.split("=", 1)
                    # Mask API keys
                    if "KEY" in key or "TOKEN" in key:
                        val = val[:8] + "..." if len(val) > 8 else "***"
                    print(f"  {C.CYAN}{key:<25}{C.RESET} {val}")
    else:
        print(f"  {C.YELLOW}No .env file found{C.RESET}")
        print(f"  {C.DIM}Copy .env.example to .env and add your API key{C.RESET}")

    print(f"\n  {C.BOLD}Models:{C.RESET}")
    for agent in AGENTS:
        print(f"  {agent['emoji']} {agent['name']:<20} {C.DIM}{agent['model']}{C.RESET}")
    print()

# ─── Main Loop ─────────────────────────────────────────────
def main():
    """Main interactive loop."""
    # Handle command-line arguments
    if len(sys.argv) > 1:
        cmd = sys.argv[1].lower()
        if cmd == "status":
            clear()
            print_banner()
            print_all_agents()
            return
        elif cmd == "agents":
            clear()
            print_banner()
            print_all_agents()
            return
        elif cmd == "rag":
            clear()
            print_banner()
            print_rag_stats()
            return
        elif cmd == "report":
            clear()
            print_banner()
            view_last_report()
            return
        elif cmd == "tools":
            clear()
            print_banner()
            print_tools_status()
            return
        elif cmd == "audit" and len(sys.argv) > 2:
            clear()
            print_banner()
            # Run audit directly
            target = sys.argv[2]
            chain = sys.argv[3] if len(sys.argv) > 3 else "ethereum"
            print(f"  Starting audit: {target} ({chain})")
            subprocess.run([sys.executable, "main.py", target, chain])
            return
        elif cmd == "stop":
            print("Stop functionality — kill the audit process")
            return
        elif cmd == "help":
            print(__doc__)
            return

    # Interactive mode
    while True:
        clear()
        print_banner()
        print_all_agents()
        print_menu()

        try:
            choice = input(f"  {C.BOLD}Enter command:{C.RESET} ").strip().lower()
        except (KeyboardInterrupt, EOFError):
            print(f"\n  {C.DIM}Goodbye!{C.RESET}")
            break

        if choice == "1":
            start_audit_interactive()
            input(f"\n  {C.DIM}Press Enter to continue...{C.RESET}")
        elif choice == "2":
            clear()
            print_banner()
            print_all_agents()
            input(f"\n  {C.DIM}Press Enter to continue...{C.RESET}")
        elif choice == "3":
            clear()
            print_banner()
            print_rag_stats()
            input(f"\n  {C.DIM}Press Enter to continue...{C.RESET}")
        elif choice == "4":
            clear()
            print_banner()
            view_last_report()
            input(f"\n  {C.DIM}Press Enter to continue...{C.RESET}")
        elif choice == "5":
            print(f"\n  {C.YELLOW}Stop functionality — to be implemented{C.RESET}")
            input(f"\n  {C.DIM}Press Enter to continue...{C.RESET}")
        elif choice == "6":
            clear()
            print_banner()
            print_settings()
            input(f"\n  {C.DIM}Press Enter to continue...{C.RESET}")
        elif choice == "7":
            clear()
            print_banner()
            print_tools_status()
            input(f"\n  {C.DIM}Press Enter to continue...{C.RESET}")
        elif choice == "8":
            start_dashboard()
            input(f"\n  {C.DIM}Press Enter to continue...{C.RESET}")
        elif choice == "9":
            push_to_github()
            input(f"\n  {C.DIM}Press Enter to continue...{C.RESET}")
        elif choice in ("q", "quit", "exit"):
            print(f"\n  {C.DIM}Goodbye!{C.RESET}")
            break
        else:
            print(f"  {C.RED}Unknown command: {choice}{C.RESET}")
            time.sleep(1)

if __name__ == "__main__":
    main()
