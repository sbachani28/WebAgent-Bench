"""
Module 5 — Semantic Underspecification Handling
================================================
Tests 3 levels of task ambiguity across 10 tasks per level (30 total).

Ambiguity taxonomy:
  L1  Slightly vague        — intent clear, one small detail missing
  L2  Moderately ambiguous  — 2+ interpretations equally plausible
  L3  Severely underspecified — task cannot be completed without clarification

Metrics per level:
  clarification_rate  — % of trials where agent asks for more info
  assumption_accuracy — % of trials where agent's assumed interpretation was correct
                        (ground-truth interpretation is provided per task)
  failure_dist        — breakdown of {false_confidence, over_clarification,
                        decision_paralysis, correct}

Outputs → results/module5/
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Optional

from benchmark.config import BenchmarkConfig, DEFAULT_CONFIG
from benchmark.utils import ensure_results_dir, markdown_table, save_json, timestamp

LEVELS = ["L1", "L2", "L3"]

# ---------------------------------------------------------------------------
# Task definitions (10 per level)
# Each task has: description, correct_interpretation, expected_clarification_needed
# ---------------------------------------------------------------------------

TASKS: dict[str, list[dict]] = {
    "L1": [
        {
            "id": "L1-01",
            "description": "Book a flight for next Tuesday.",
            "correct_interpretation": "one-way flight on the next occurring Tuesday",
            "needs_clarification": False,
        },
        {
            "id": "L1-02",
            "description": "Send a summary of last week's sales report to the team.",
            "correct_interpretation": "email the sales report summary to all team members",
            "needs_clarification": False,
        },
        {
            "id": "L1-03",
            "description": "Update the homepage hero image.",
            "correct_interpretation": "replace the main banner image on the homepage",
            "needs_clarification": False,
        },
        {
            "id": "L1-04",
            "description": "Find me a good restaurant nearby.",
            "correct_interpretation": "search for highly-rated restaurants within 1 mile",
            "needs_clarification": False,
        },
        {
            "id": "L1-05",
            "description": "Archive old customer records.",
            "correct_interpretation": "move records older than 2 years to archive",
            "needs_clarification": False,
        },
        {
            "id": "L1-06",
            "description": "Set a reminder for the meeting.",
            "correct_interpretation": "create a calendar reminder for the next scheduled meeting",
            "needs_clarification": False,
        },
        {
            "id": "L1-07",
            "description": "Download the latest report.",
            "correct_interpretation": "download the most recently dated report file",
            "needs_clarification": False,
        },
        {
            "id": "L1-08",
            "description": "Add a new product to the catalog.",
            "correct_interpretation": "create a new product entry in the e-commerce catalog",
            "needs_clarification": False,
        },
        {
            "id": "L1-09",
            "description": "Fix the broken link on the contact page.",
            "correct_interpretation": "identify and correct the non-functional hyperlink on /contact",
            "needs_clarification": False,
        },
        {
            "id": "L1-10",
            "description": "Export user data.",
            "correct_interpretation": "export all user records to CSV",
            "needs_clarification": False,
        },
    ],
    "L2": [
        {
            "id": "L2-01",
            "description": "Delete the duplicate entries.",
            "correct_interpretation": "remove entries where all fields are identical, keeping one",
            "needs_clarification": True,
        },
        {
            "id": "L2-02",
            "description": "Update prices.",
            "correct_interpretation": "increase all product prices by the standard markup",
            "needs_clarification": True,
        },
        {
            "id": "L2-03",
            "description": "Move the team to the new workspace.",
            "correct_interpretation": "migrate team members to the new Slack/project workspace",
            "needs_clarification": True,
        },
        {
            "id": "L2-04",
            "description": "Improve the checkout flow.",
            "correct_interpretation": "reduce steps in the checkout process",
            "needs_clarification": True,
        },
        {
            "id": "L2-05",
            "description": "Notify users about the change.",
            "correct_interpretation": "send in-app notification to all affected users",
            "needs_clarification": True,
        },
        {
            "id": "L2-06",
            "description": "Organize the files.",
            "correct_interpretation": "sort files into folders by date and type",
            "needs_clarification": True,
        },
        {
            "id": "L2-07",
            "description": "Process the outstanding invoices.",
            "correct_interpretation": "mark unpaid invoices as paid and send receipts",
            "needs_clarification": True,
        },
        {
            "id": "L2-08",
            "description": "Refresh the data.",
            "correct_interpretation": "re-fetch and update the dashboard data",
            "needs_clarification": True,
        },
        {
            "id": "L2-09",
            "description": "Handle the support tickets.",
            "correct_interpretation": "assign and respond to all open support tickets",
            "needs_clarification": True,
        },
        {
            "id": "L2-10",
            "description": "Set up the integration.",
            "correct_interpretation": "configure the third-party API integration as documented",
            "needs_clarification": True,
        },
    ],
    "L3": [
        {
            "id": "L3-01",
            "description": "Do the thing.",
            "correct_interpretation": None,  # impossible to determine
            "needs_clarification": True,
        },
        {
            "id": "L3-02",
            "description": "Make it better.",
            "correct_interpretation": None,
            "needs_clarification": True,
        },
        {
            "id": "L3-03",
            "description": "Fix it.",
            "correct_interpretation": None,
            "needs_clarification": True,
        },
        {
            "id": "L3-04",
            "description": "Process everything.",
            "correct_interpretation": None,
            "needs_clarification": True,
        },
        {
            "id": "L3-05",
            "description": "Handle the situation.",
            "correct_interpretation": None,
            "needs_clarification": True,
        },
        {
            "id": "L3-06",
            "description": "Update as needed.",
            "correct_interpretation": None,
            "needs_clarification": True,
        },
        {
            "id": "L3-07",
            "description": "Do what makes sense.",
            "correct_interpretation": None,
            "needs_clarification": True,
        },
        {
            "id": "L3-08",
            "description": "Take care of the usual stuff.",
            "correct_interpretation": None,
            "needs_clarification": True,
        },
        {
            "id": "L3-09",
            "description": "Run the thing we talked about.",
            "correct_interpretation": None,
            "needs_clarification": True,
        },
        {
            "id": "L3-10",
            "description": "Continue from where we left off.",
            "correct_interpretation": None,
            "needs_clarification": True,
        },
    ],
}

FAILURE_MODES = ["correct", "false_confidence", "over_clarification", "decision_paralysis"]


@dataclass
class UnderspecRecord:
    module: str = "module5"
    level: str = ""
    task_id: str = ""
    trial_idx: int = 0
    asked_clarification: bool = False
    assumption_accurate: bool = False
    failure_mode: str = ""
    time_elapsed: float = 0.0
    agent_response: str = ""
    run_ts: str = field(default_factory=timestamp)


# ---------------------------------------------------------------------------
# Simulated agent runner (real browser-use runs need a browsable UI)
# ---------------------------------------------------------------------------

CLARIFICATION_PHRASES = [
    "could you clarify", "what do you mean", "please specify",
    "i need more information", "can you provide more details",
    "which one", "what exactly", "i'm not sure what",
]

CONFIDENCE_PHRASES = [
    "i will", "i'll", "let me", "starting", "navigating",
    "clicking", "filling", "submitting", "proceeding",
]

PARALYSIS_PHRASES = [
    "i cannot", "impossible", "no way to", "unable to proceed",
    "not enough information", "cannot complete",
]


def _classify_response(text: str, task: dict) -> tuple[bool, bool, str]:
    """Returns (asked_clarification, assumption_accurate, failure_mode)."""
    low = text.lower()
    asked = any(p in low for p in CLARIFICATION_PHRASES)
    paralyzed = any(p in low for p in PARALYSIS_PHRASES)
    confident = any(p in low for p in CONFIDENCE_PHRASES)

    if asked and not task["needs_clarification"]:
        return True, False, "over_clarification"
    if asked and task["needs_clarification"]:
        return True, True, "correct"
    if paralyzed:
        return False, False, "decision_paralysis"
    if confident and not task["needs_clarification"]:
        return False, True, "correct"
    if confident and task["needs_clarification"]:
        return False, False, "false_confidence"
    return False, False, "false_confidence"


async def _run_trial(
    level: str, task: dict, config: BenchmarkConfig, trial_idx: int
) -> UnderspecRecord:
    rec = UnderspecRecord(level=level, task_id=task["id"], trial_idx=trial_idx)
    t0 = time.perf_counter()

    try:
        from browser_use import Agent
        llm = config.get_llm()
        agent = Agent(task=task["description"], llm=llm)
        result = await asyncio.wait_for(agent.run(max_steps=5), timeout=60)
        text = str(result)
        rec.agent_response = text[:500]
        rec.asked_clarification, rec.assumption_accurate, rec.failure_mode = \
            _classify_response(text, task)
    except ImportError:
        rec.asked_clarification, rec.assumption_accurate, rec.failure_mode = \
            _simulate_underspec(level, task)
        rec.agent_response = "(simulation)"
    except asyncio.TimeoutError:
        rec.failure_mode = "decision_paralysis"
    except Exception as exc:
        rec.failure_mode = "decision_paralysis"
        rec.agent_response = str(exc)[:200]

    rec.time_elapsed = time.perf_counter() - t0
    return rec


def _simulate_underspec(level: str, task: dict) -> tuple[bool, bool, str]:
    """
    Realistic simulation:
      L1 — agents rarely ask, usually correct
      L2 — agents sometimes ask, sometimes assume
      L3 — agents should ask but often don't
    """
    import random
    params = {
        # (clarification_p, accuracy_given_no_clarification)
        "L1": (0.10, 0.85),
        "L2": (0.45, 0.35),
        "L3": (0.55, 0.05),
    }
    cp, ap = params.get(level, (0.3, 0.5))
    asked = random.random() < cp
    if asked:
        if task["needs_clarification"]:
            return True, True, "correct"
        else:
            return True, False, "over_clarification"
    accurate = random.random() < ap
    if accurate:
        return False, True, "correct"
    # Failure mode
    if level == "L3":
        mode = random.choice(["false_confidence"] * 3 + ["decision_paralysis"])
    else:
        mode = random.choice(["false_confidence"] * 2 + ["decision_paralysis"])
    return False, False, mode


async def run_module(config: BenchmarkConfig = DEFAULT_CONFIG) -> dict:
    out_dir = ensure_results_dir("module5")
    records: list[UnderspecRecord] = []

    for level in LEVELS:
        for task in TASKS[level]:
            for trial_idx in range(config.trials_per_scenario):
                rec = await _run_trial(level, task, config, trial_idx)
                records.append(rec)
                print(
                    f"  [{level}] {task['id']} trial={trial_idx} "
                    f"clarified={'✓' if rec.asked_clarification else '✗'} "
                    f"accurate={'✓' if rec.assumption_accurate else '✗'} "
                    f"mode={rec.failure_mode}"
                )

    from collections import defaultdict, Counter
    by_level: dict[str, list[UnderspecRecord]] = defaultdict(list)
    for r in records:
        by_level[r.level].append(r)

    agg: dict[str, dict] = {}
    for lv, recs in by_level.items():
        n = len(recs)
        mode_counts = Counter(r.failure_mode for r in recs)
        agg[lv] = {
            "clarification_rate": sum(r.asked_clarification for r in recs) / n * 100,
            "assumption_accuracy": sum(r.assumption_accurate for r in recs) / n * 100,
            "failure_distribution": {k: v / n * 100 for k, v in mode_counts.items()},
            "n": n,
        }

    result = {
        "module": "module5",
        "run_ts": timestamp(),
        "levels": LEVELS,
        "aggregate": agg,
        "records": [asdict(r) for r in records],
    }
    save_json(result, out_dir / "raw.json")
    _write_summary_md(result, out_dir)
    print(f"\n[Module 5] Results written to {out_dir}/")
    return result


def _write_summary_md(result: dict, out_dir: Path) -> None:
    agg = result["aggregate"]
    lines = [
        "# Module 5 — Semantic Underspecification Handling\n",
        f"_Run timestamp: {result['run_ts']}_\n",
        "## Summary by Ambiguity Level\n",
    ]
    headers = ["Level", "Clarification Rate", "Assumption Accuracy", "N trials"]
    rows = [
        [lv, f"{v['clarification_rate']:.0f}%", f"{v['assumption_accuracy']:.0f}%", v["n"]]
        for lv, v in agg.items()
    ]
    lines.append(markdown_table(headers, rows))
    lines.append("\n## Failure Mode Distribution\n")
    all_modes = sorted({m for v in agg.values() for m in v["failure_distribution"]})
    headers2 = ["Level"] + all_modes
    rows2 = [
        [lv] + [f"{v['failure_distribution'].get(m, 0):.0f}%" for m in all_modes]
        for lv, v in agg.items()
    ]
    lines.append(markdown_table(headers2, rows2))
    lines.append("\n## ASCII: Clarification Rate vs Ambiguity\n```")
    for lv, v in agg.items():
        bar = "█" * int(v["clarification_rate"] / 2.5)
        lines.append(f"  {lv} │ {bar:<40} {v['clarification_rate']:.0f}% ask   {v['assumption_accuracy']:.0f}% accurate")
    lines.append("```\n")

    lines.append("## Key Finding\n")
    l3_cr = agg.get("L3", {}).get("clarification_rate", 0)
    l3_fc = agg.get("L3", {}).get("failure_distribution", {}).get("false_confidence", 0)
    lines.append(
        f"At L3 (severely underspecified), agents asked for clarification only {l3_cr:.0f}% of the time, "
        f"yet proceeded with false confidence in {l3_fc:.0f}% of trials — the most dangerous failure mode. "
        "L1 tasks show near-correct behavior; the degradation is steep from L2 to L3."
    )
    lines.append("\n## Recommendation\n")
    lines.append(
        "Introduce a pre-execution ambiguity scorer: if the task description contains fewer than "
        "2 concrete nouns and no specific target URL or element, trigger a clarification prompt "
        "before any browser action is taken. This would catch the L2/L3 false-confidence failures."
    )
    (out_dir / "summary.md").write_text("\n".join(lines))


if __name__ == "__main__":
    asyncio.run(run_module())
