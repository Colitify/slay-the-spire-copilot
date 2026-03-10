#!/usr/bin/env python3
"""
Analyze local Slay the Spire run history.

Finds run files, analyzes winning patterns, and outputs:
1. Summary statistics (printed to console)
2. JSON knowledge files (saved to data/knowledge/)

Usage:
  python scripts/analyze_runs.py
  python scripts/analyze_runs.py --run-dir "D:/Steam/steamapps/common/SlayTheSpire/runs"
  python scripts/analyze_runs.py --character IRONCLAD --min-asc 15
"""

import os
import sys
import argparse

# Add project root to path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(project_root, "src"))

from data.run_parser import load_runs, find_run_directories
from data.analyzer import analyze_runs, save_analysis


def main():
    parser = argparse.ArgumentParser(description="Analyze STS run history")
    parser.add_argument("--run-dir", help="Path to runs directory")
    parser.add_argument("--character", help="Filter by character (IRONCLAD/THE_SILENT/DEFECT/WATCHER)")
    parser.add_argument("--min-asc", type=int, default=0, help="Minimum ascension level")
    parser.add_argument("--output-dir", default=os.path.join(project_root, "data/knowledge"),
                        help="Output directory for analysis JSON")
    args = parser.parse_args()

    # Find run directories
    if args.run_dir:
        print(f"Using specified directory: {args.run_dir}")
    else:
        dirs = find_run_directories()
        if dirs:
            print(f"Found run directories:")
            for d in dirs:
                print(f"  {d}")
        else:
            print("No run directories found automatically.")
            print("Specify one with: --run-dir <path>")
            print()
            print("Common locations:")
            print("  <Steam>/steamapps/common/SlayTheSpire/runs/")
            print("  %LOCALAPPDATA%/Slay the Spire/runs/")
            return

    # Load runs
    print(f"\nLoading runs (min ascension: {args.min_asc})...")
    runs = load_runs(args.run_dir, args.character, args.min_asc)
    print(f"Loaded {len(runs)} runs")

    if not runs:
        print("No runs found. Check your run directory path.")
        return

    # Analyze per character
    characters = set(r.character for r in runs)
    for char in sorted(characters):
        char_runs = [r for r in runs if r.character == char]
        if len(char_runs) < 5:
            print(f"\nSkipping {char} ({len(char_runs)} runs, need at least 5)")
            continue

        print(f"\n{'='*60}")
        result = analyze_runs(char_runs)
        print(result.summary())

        # Save to JSON
        output_file = os.path.join(args.output_dir, f"{char.lower()}_analysis.json")
        save_analysis(result, output_file)
        print(f"\nSaved analysis to: {output_file}")

    # Also run combined analysis
    if len(characters) > 1:
        print(f"\n{'='*60}")
        result = analyze_runs(runs)
        result.character = "ALL"
        print(result.summary())
        output_file = os.path.join(args.output_dir, "all_analysis.json")
        save_analysis(result, output_file)
        print(f"\nSaved combined analysis to: {output_file}")

    print(f"\nDone! Knowledge files saved to: {args.output_dir}")
    print("These will be loaded by the MCP server for data-driven advice.")


if __name__ == "__main__":
    main()
