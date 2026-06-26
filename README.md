# WebAgent-Bench

A benchmark for finding where browser-use agents break. Each module gives you a number, not just pass/fail, so you can track regressions and compare models.

**Grounding drift.** After a page reflows, the coordinates an agent locked onto from a screenshot are stale. Module 1 measures how far off your clicks actually land across four reflow conditions.

**Memory degradation.** Agents forget early sub-goals as context piles up. Module 2 runs tasks at step counts from 5 to 30 to find where things fall apart. On Opus 4.8, form-filling is perfect through 15 steps and hits 0% at step 20.

**Temporal coupling.** Some clicks only work after the server finishes the previous request. Module 3 sweeps delays from 50ms to 2s and labels each failure: premature action, timeout, or infinite retry.

**Planner-executor misalignment.** The plan is fine but the page isn't. Element hidden, button disabled, node missing from the DOM entirely. Module 4 checks whether the agent notices and recovers, or just loops.

**Underspecification.** Vague instructions. Module 5 runs 30 tasks across three ambiguity levels and scores whether the agent asks, guesses right, or confidently does the wrong thing.

**DOM perturbation.** The page changes between when the agent looks and when it acts. Module 6 injects mutations of increasing severity and finds your tolerance limit. Removing an element's ID breaks things immediately. Changing a CSS class does nothing.

---

## What we ran

We ran two modules end to end against real models using browser-use, the Python library that handles the agent loop, browser control, and LLM response parsing.

**Module 2, memory degradation on Claude Opus 4.8.** Completion rate is 100% through step 15 and drops to 0% at step 20. The agent holds working memory across about 15 browser actions before context buildup causes complete task failure.

**Module 6, DOM perturbation using the built-in simulator.** S1 is tolerated all the way through. S2 degrades around n=3. S3 starts at 40% at n=1 and hits 0% by n=5. S4 fails at n=1 and never recovers. Overall resilience score: 4.25 out of 5.

The other four modules are implemented and runnable but we have not collected live model data for them yet.

---

## Model compatibility

We tested Claude Haiku 4.5 alongside Opus 4.8. Haiku does not work. It outputs a thinking block without an action field, which fails response parsing on every step. This is an incompatibility between Haiku's extended thinking format and how browser-use parses LLM responses, not a benchmark issue. Use Opus if you are on the Anthropic provider.

---

## Usage

```bash
pip install -r requirements.txt
playwright install chromium

export ANTHROPIC_API_KEY=sk-ant-...
python run_all.py --provider anthropic --model claude-opus-4-8

# single module
python -m benchmark.module2_memory_degradation --provider anthropic --trials 3
```

No browser-use installed? Every module falls back to a built-in simulator so you can still run everything and validate the infrastructure.

---

## Output

Each module writes to results/moduleN/. You get a summary.md with tables, charts, and a key finding, and a raw.json with every trial. Running run_all.py also produces REPORT.md combining all six modules into one document with an aggregate scorecard.

---

## Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| LLM_PROVIDER | openai | openai or anthropic |
| LLM_MODEL | gpt-4o | model name |
| ANTHROPIC_API_KEY | | |
| OPENAI_API_KEY | | |
| TRIALS | 3 | per scenario, use 10+ for reliable results |
| HEADLESS | true | |

---

## License

MIT
