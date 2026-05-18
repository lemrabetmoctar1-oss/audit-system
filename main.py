"""
Audit System — Main Entry Point.
Run audits from the command line or import as a module.

Usage:
    python main.py <repo_url_or_path> [chain]

Examples:
    python main.py https://github.com/uniswap/v3-core ethereum
    python main.py ./my-contracts polygon
"""

import sys
import os
from datetime import datetime

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from graph import run_audit
from rag.database import get_rag_stats


def print_banner():
    print("""
    ╔══════════════════════════════════════════╗
     █████╗ ██╗   ██╗██████╗ ██╗████████╗
    ██╔══██╗██║   ██║██╔══██╗██║╚══██╔══╝
    ███████║██║   ██║██║  ██║██║   ██║
    ██╔══██║██║   ██║██║  ██║██║   ██║
    ██║  ██║╚██████╔╝██████╔╝██║   ██║
    ╚═╝  ╚═╝ ╚═════╝ ╚═════╝ ╚═╝   ╚═╝
    Smart Contract Security Audit System
    ╚══════════════════════════════════════════╝
    """)


def main():
    print_banner()

    if len(sys.argv) < 2:
        print("Usage: python main.py <repo_url_or_path> [chain]")
        print("")
        print("Examples:")
        print("  python main.py https://github.com/uniswap/v3-core ethereum")
        print("  python main.py ./my-contracts polygon")
        print("")
        print("RAG Database Stats:")
        try:
            stats = get_rag_stats()
            print(f"  Documents: {stats['total_documents']}")
            print(f"  Model: {stats['embedding_model']}")
        except Exception as e:
            print(f"  Not initialized yet ({e})")
        sys.exit(1)

    target = sys.argv[1]
    chain = sys.argv[2] if len(sys.argv) > 2 else "ethereum"

    print(f"Target: {target}")
    print(f"Chain: {chain}")
    print(f"Time: {datetime.now().isoformat()}")
    print("")

    # Run the audit
    result = run_audit(target, chain)

    # Print summary
    print("\n--- AUDIT SUMMARY ---")
    findings = result.get("findings", [])
    if findings:
        print(f"Total findings: {len(findings)}")
        for i, f in enumerate(findings, 1):
            print(f"  {i}. [{f.get('severity', 'Unknown')}] {f.get('title', 'Untitled')}")
    else:
        print("No findings.")

    report = result.get("final_report", "")
    if report:
        print("\n--- FULL REPORT ---")
        print(report)


if __name__ == "__main__":
    main()
