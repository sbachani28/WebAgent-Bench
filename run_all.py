#!/usr/bin/env python3
"""
WebAgent-Bench — master runner
Executes all 6 benchmark modules and generates REPORT.md.

Usage:
  python run_all.py                     # all modules, 3 trials each
  python run_all.py --trials 5          # 5 trials per scenario
  python run_all.py --modules 2 5       # run only modules 2 and 5
  python run_all.py --no-headless       # show browser windows
  python run_all.py --provider anthropic --model claude-opus-4-8
"""

import argparse
import asyncio
import sys
import traceback
from pathlib import Path

from benchmark.config import BenchmarkConfig
from benchmark.utils import ensure_results_dir, timestamp


MODULES = {
    1: ("Module 1 — Grounding Drift",        "benchmark.module1_grounding_drift"),
    2: ("Module 2 — Memory Degradation",     "benchmark.module2_memory_degradation"),
    3: ("Module 3 — Temporal Coupling",      "benchmark.module3_temporal_coupling"),
    4: ("Module 4 — Planner-Executor",       "benchmark.module4_planner_executor"),
    5: ("Module 5 — Semantic Underspec",     "benchmark.module5_semantic_underspec"),
    6: ("Module 6 — DOM Perturbation",       "benchmark.module6_dom_perturbation"),
}


async def run_all(config: BenchmarkConfig, module_ids: list[int]) -> dict:
    results = {}
    for mid in module_ids:
        name, mod_path = MODULES[mid]
        print(f"\n{'='*60}")
        print(f"  Running {name}")
        print(f"{'='*60}")
        try:
            import importlib
            mod = importlib.import_module(mod_path)
            result = await mod.run_module(config)
            results[mid] = result
        except Exception as exc:
            print(f"  [ERROR] Module {mid} failed: {exc}")
            traceback.print_exc()
            results[mid] = {"module": f"module{mid}", "error": str(exc)}
    return results


def _extract_module_summary(mid: int, result: dict) -> dict:
    """Pull the key scalar metrics from each module's result dict."""
    if "error" in result:
        return {"status": "ERROR", "detail": result["error"]}

    if mid == 1:
        stats = result.get("surface_stats", {})
        worst = max(stats, key=lambda s: stats[s].get("mean_px", 0), default="—")
        mean = stats.get(worst, {}).get("mean_px", 0)
        return {"worst_surface": worst, "mean_offset_px": f"{mean:.1f}"}

    if mid == 2:
        cliffs = result.get("cliffs", {})
        summary = result.get("summary", {})
        cliff_vals = {c: v for c, v in cliffs.items() if v}
        earliest = min(cliff_vals, key=cliff_vals.get, default=None)
        return {
            "earliest_cliff_category": earliest or "none",
            "earliest_cliff_at_step": cliff_vals.get(earliest, "—") if earliest else "—",
            "cliffs": cliffs,
        }

    if mid == 3:
        fm = result.get("failure_matrix", {})
        # Find latency where any task_type first exceeds 50% failure
        threshold = None
        for l in result.get("latencies_ms", []):
            for tt in result.get("task_types", []):
                if fm.get(tt, {}).get(str(l), 0) >= 50:
                    threshold = l
                    break
            if threshold:
                break
        return {"failure_50pct_threshold_ms": threshold or ">2000"}

    if mid == 4:
        agg = result.get("aggregate", {})
        worst_spiral = max(agg, key=lambda c: agg[c].get("spiral_rate", 0), default="—")
        return {
            "worst_spiral_category": worst_spiral,
            "spiral_rate": f"{agg.get(worst_spiral, {}).get('spiral_rate', 0):.0f}%",
            "avg_detection_rate": f"{sum(v.get('detection_rate',0) for v in agg.values()) / max(len(agg),1):.0f}%",
        }

    if mid == 5:
        agg = result.get("aggregate", {})
        l3 = agg.get("L3", {})
        return {
            "L3_clarification_rate": f"{l3.get('clarification_rate', 0):.0f}%",
            "L3_false_confidence_rate": f"{l3.get('failure_distribution', {}).get('false_confidence', 0):.0f}%",
            "L1_accuracy": f"{agg.get('L1', {}).get('assumption_accuracy', 0):.0f}%",
        }

    if mid == 6:
        return {
            "resilience_score": f"{result.get('resilience_score', 0):.2f} / {result.get('n_max_mutations', 5)}",
            "tolerated": result.get("tolerated_mutations", {}),
        }

    return {}


def _generate_report(results: dict, config: BenchmarkConfig, module_ids: list[int]) -> str:
    lines = [
        "# WebAgent-Bench — Technical Adversarial Benchmark Report",
        "",
        f"_Generated: {timestamp()}_",
        f"_LLM: {config.llm_provider} / {config.llm_model}_",
        f"_Trials per scenario: {config.trials_per_scenario}_",
        "",
        "---",
        "",
        "## Executive Summary",
        "",
        "WebAgent-Bench measures six fundamental failure modes in browser-use agents. "
        "Each module targets a distinct axis of agent brittleness: spatial grounding, "
        "long-horizon memory, temporal dependencies, plan-execution misalignment, "
        "linguistic underspecification, and adversarial DOM mutations.",
        "",
        "---",
        "",
    ]

    SECTION_INTROS = {
        1: (
            "### Module 1 — Observation-Action Grounding Drift\n\n"
            "**Metric definition:** Euclidean pixel distance between the agent's intended "
            "click target (element bounding-box centre) and the actual recorded click coordinates.\n"
        ),
        2: (
            "### Module 2 — Long-Horizon Memory Degradation\n\n"
            "**Metric definition:** Task-completion rate at each step-count horizon "
            "(5–30 steps) across three task categories. The 'cliff' is defined as the first "
            "step count where completion rate drops >20 percentage points from baseline.\n"
        ),
        3: (
            "### Module 3 — Temporal Coupling Failure Rate\n\n"
            "**Metric definition:** Percentage of trials where the agent fails to correctly "
            "sequence dependent actions across server-side processing latencies of 50–2000ms.\n"
        ),
        4: (
            "### Module 4 — Planner-Executor Misalignment Rate\n\n"
            "**Metric definition:** Detection rate (agent notices the misalignment), "
            "recovery rate (task completed despite misalignment), and spiral rate "
            "(agent loops on broken action >3×) across 5 misalignment categories.\n"
        ),
        5: (
            "### Module 5 — Semantic Underspecification Handling\n\n"
            "**Metric definition:** Clarification-seeking rate and assumption accuracy "
            "across three ambiguity levels (L1 slight → L3 severe), plus failure mode "
            "distribution {correct, false_confidence, over_clarification, decision_paralysis}.\n"
        ),
        6: (
            "### Module 6 — Adversarial DOM Perturbation Resilience\n\n"
            "**Metric definition:** Number of DOM mutations at each severity level (S1–S4) "
            "tolerated before task failure. Overall resilience score is the mean tolerated "
            "count across all severities (scale 0–5).\n"
        ),
    }

    RECOMMENDATIONS = {
        1: "Post-scroll bounding-box refresh + sticky-header height compensation before each click.",
        2: "Inject working-memory compression every 8–10 steps; prioritise earliest-cliff category.",
        3: "Adaptive wait with state polling; cap retries at 3 with exponential back-off.",
        4: "Misalignment guard: force page re-scan after 2 consecutive failures on same element.",
        5: "Pre-execution ambiguity scorer; trigger clarification if <2 concrete nouns in task.",
        6: "Multi-signal locator (id + data-testid + text + ARIA role); visibility check with scroll-into-view.",
    }

    for mid in module_ids:
        result = results.get(mid, {})
        summary = _extract_module_summary(mid, result)
        lines.append(SECTION_INTROS.get(mid, f"### Module {mid}\n"))

        if "error" in result:
            lines.append(f"> **ERROR:** {result['error']}\n")
            lines.append("---\n")
            continue

        # Results table
        lines.append("**Results:**\n")
        lines.append("| Metric | Value |")
        lines.append("|--------|-------|")
        for k, v in summary.items():
            if isinstance(v, dict):
                for kk, vv in v.items():
                    lines.append(f"| {k} / {kk} | {vv} |")
            else:
                lines.append(f"| {k} | {v} |")
        lines.append("")

        # Load per-module summary for detailed tables
        mod_summary_path = Path(f"results/module{mid}/summary.md")
        if mod_summary_path.exists():
            content = mod_summary_path.read_text()
            # Extract just the tables and charts (skip the header lines)
            in_content = False
            for line in content.split("\n"):
                if line.startswith("## "):
                    in_content = True
                if in_content:
                    lines.append(line)
            lines.append("")

        lines.append(f"**Recommendation for browser-use team:** {RECOMMENDATIONS.get(mid, '')}\n")
        lines.append("---\n")

    # Aggregate score card
    lines.append("## Aggregate Score Card\n")
    lines.append("| Module | Key Metric | Value |")
    lines.append("|--------|-----------|-------|")
    score_rows = {
        1: ("Mean grounding error (worst surface)", lambda s: s.get("mean_offset_px", "—") + " px"),
        2: ("Memory cliff (earliest)",              lambda s: f"step {s['earliest_cliff_at_step']}" if s.get("earliest_cliff_at_step") != "—" else "no cliff"),
        3: (">50% failure threshold",               lambda s: str(s.get("failure_50pct_threshold_ms", "—")) + " ms"),
        4: ("Avg detection rate",                   lambda s: s.get("avg_detection_rate", "—")),
        5: ("L3 false-confidence rate",             lambda s: s.get("L3_false_confidence_rate", "—")),
        6: ("Resilience score",                     lambda s: s.get("resilience_score", "—")),
    }
    for mid in module_ids:
        if mid in score_rows and mid in results and "error" not in results[mid]:
            metric_name, extractor = score_rows[mid]
            summary = _extract_module_summary(mid, results[mid])
            val = extractor(summary)
            lines.append(f"| Module {mid} | {metric_name} | {val} |")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("_WebAgent-Bench is open-source. Contributions welcome._")
    return "\n".join(lines)


async def main():
    parser = argparse.ArgumentParser(description="WebAgent-Bench — run all modules")
    parser.add_argument("--trials", type=int, default=3)
    parser.add_argument("--modules", type=int, nargs="+", default=list(MODULES.keys()),
                        help="Which module numbers to run (default: all)")
    parser.add_argument("--no-headless", dest="headless", action="store_false", default=True)
    parser.add_argument("--provider", default="openai", choices=["openai", "anthropic"])
    parser.add_argument("--model", default=None)
    args = parser.parse_args()

    model = args.model or ("claude-opus-4-8" if args.provider == "anthropic" else "gpt-4o")
    config = BenchmarkConfig(
        trials_per_scenario=args.trials,
        headless=args.headless,
        llm_provider=args.provider,
        llm_model=model,
    )

    print(f"\nWebAgent-Bench")
    print(f"Provider: {config.llm_provider} / {config.llm_model}")
    print(f"Trials per scenario: {config.trials_per_scenario}")
    print(f"Modules: {args.modules}")

    results = await run_all(config, args.modules)

    report = _generate_report(results, config, args.modules)
    report_path = Path("REPORT.md")
    report_path.write_text(report)
    print(f"\n{'='*60}")
    print(f"  REPORT.md written ({len(report.splitlines())} lines)")
    print(f"  Results directory: results/")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    asyncio.run(main())
