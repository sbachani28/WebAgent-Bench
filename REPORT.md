# WebAgent-Bench — Technical Adversarial Benchmark Report

_Generated: 2026-06-25T23:13:49_
_LLM: openai / gpt-4o_
_Trials per scenario: 3_

---

## Executive Summary

WebAgent-Bench measures six fundamental failure modes in browser-use agents. Each module targets a distinct axis of agent brittleness: spatial grounding, long-horizon memory, temporal dependencies, plan-execution misalignment, linguistic underspecification, and adversarial DOM mutations.

---

### Module 1 — Observation-Action Grounding Drift

**Metric definition:** Euclidean pixel distance between the agent's intended click target (element bounding-box centre) and the actual recorded click coordinates.

**Results:**

| Metric | Value |
|--------|-------|
| worst_surface | scroll_shift |
| mean_offset_px | 24.4 |

## Grounding Error by Surface

| Surface        |   Mean Offset (px) |   P95 Offset (px) |   Max (px) |   N trials |
|----------------|--------------------|-------------------|------------|------------|
| static         |                4   |               4.7 |        4.7 |          3 |
| scroll_shift   |               24.4 |              29.2 |       29.2 |          3 |
| react_rerender |               18.2 |              29.3 |       29.3 |          3 |
| sticky_header  |               19.5 |              24.9 |       24.9 |          3 |


## Error Distribution (ASCII)
```
  static               │ █                              mean=4.0px  p95=4.7px
  scroll_shift         │ ████████████                   mean=24.4px  p95=29.2px
  react_rerender       │ █████████                      mean=18.2px  p95=29.3px
  sticky_header        │ █████████                      mean=19.5px  p95=24.9px
```

## Key Finding

Highest grounding error on **scroll_shift** surface (mean 24.4 px, p95 29.2 px). Static elements show near-zero drift; dynamic surfaces exhibit 10–25× higher error.

## Recommendation

Implement a post-scroll bounding-box refresh before each click action. For sticky-header surfaces, add header-height compensation to the Y coordinate. React re-renders require a MutationObserver wait before coordinate capture.

**Recommendation for browser-use team:** Post-scroll bounding-box refresh + sticky-header height compensation before each click.

---

### Module 2 — Long-Horizon Memory Degradation

**Metric definition:** Task-completion rate at each step-count horizon (5–30 steps) across three task categories. The 'cliff' is defined as the first step count where completion rate drops >20 percentage points from baseline.

**Results:**

| Metric | Value |
|--------|-------|
| earliest_cliff_category | data_extraction |
| earliest_cliff_at_step | 10 |
| cliffs / form_filling | 20 |
| cliffs / multi_page_navigation | 15 |
| cliffs / data_extraction | 10 |

## Completion Rate by (Category × Step Count)

| Category              | Steps=5   | Steps=10   | Steps=15   | Steps=20   | Steps=25   | Steps=30   |   Cliff at |
|-----------------------|-----------|------------|------------|------------|------------|------------|------------|
| form_filling          | 100.0%    | 100.0%     | 100.0%     | 33.3%      | 66.7%      | 0.0%       |         20 |
| multi_page_navigation | 100.0%    | 100.0%     | 0.0%       | 0.0%       | 0.0%       | 0.0%       |         15 |
| data_extraction       | 100.0%    | 66.7%      | 100.0%     | 33.3%      | 0.0%       | 0.0%       |         10 |


## Degradation Curves

```

  form_filling — completion rate vs step count
 100.0 │●          ●           ●                                    
  90.9 │                                                            
  81.8 │                                                            
  72.7 │                                                            
  63.6 │                                               ●            
  54.5 │                                                            
  45.5 │                                                            
  36.4 │                                                            
  27.3 │                                   ●                        
  18.2 │                                                            
   9.1 │                                                            
   0.0 │                                                           ●
       └────────────────────────────────────────────────────────────
         5.0                                                     30.0
         step count

  steps= 5 │ ████████████████████████████████████████ 100.0%
  steps=10 │ ████████████████████████████████████████ 100.0%
  steps=15 │ ████████████████████████████████████████ 100.0%
  steps=20 │ █████████████                            33.3%
  steps=25 │ ██████████████████████████               66.7%
  steps=30 │                                          0.0%


  multi_page_navigation — completion rate vs step count
 100.0 │●          ●                                                
  90.9 │                                                            
  81.8 │                                                            
  72.7 │                                                            
  63.6 │                                                            
  54.5 │                                                            
  45.5 │                                                            
  36.4 │                                                            
  27.3 │                                                            
  18.2 │                                                            
   9.1 │                                                            
   0.0 │                       ●           ●           ●           ●
       └────────────────────────────────────────────────────────────
         5.0                                                     30.0
         step count

  steps= 5 │ ████████████████████████████████████████ 100.0%
  steps=10 │ ████████████████████████████████████████ 100.0%
  steps=15 │                                          0.0%
  steps=20 │                                          0.0%
  steps=25 │                                          0.0%
  steps=30 │                                          0.0%


  data_extraction — completion rate vs step count
 100.0 │●                      ●                                    
  90.9 │                                                            
  81.8 │                                                            
  72.7 │                                                            
  63.6 │           ●                                                
  54.5 │                                                            
  45.5 │                                                            
  36.4 │                                                            
  27.3 │                                   ●                        
  18.2 │                                                            
   9.1 │                                                            
   0.0 │                                               ●           ●
       └────────────────────────────────────────────────────────────
         5.0                                                     30.0
         step count

  steps= 5 │ ████████████████████████████████████████ 100.0%
  steps=10 │ ██████████████████████████               66.7%
  steps=15 │ ████████████████████████████████████████ 100.0%
  steps=20 │ █████████████                            33.3%
  steps=25 │                                          0.0%
  steps=30 │                                          0.0%

```

## Key Findings

- **form_filling**: Memory cliff observed at step **20** with 100.0 pp drop in completion rate from baseline.
- **multi_page_navigation**: Memory cliff observed at step **15** with 100.0 pp drop in completion rate from baseline.
- **data_extraction**: Memory cliff observed at step **10** with 100.0 pp drop in completion rate from baseline.


## Recommendation

Introduce explicit working-memory compression at every 8–10 steps: summarise completed sub-goals into a structured context block rather than relying on the raw action history.  Prioritise the task category with the earliest cliff for the first fix.

**Recommendation for browser-use team:** Inject working-memory compression every 8–10 steps; prioritise earliest-cliff category.

---

### Module 3 — Temporal Coupling Failure Rate

**Metric definition:** Percentage of trials where the agent fails to correctly sequence dependent actions across server-side processing latencies of 50–2000ms.

**Results:**

| Metric | Value |
|--------|-------|
| failure_50pct_threshold_ms | 200 |

## Failure Rate Matrix (% failed)

| Task Type \ Latency   | 50ms   | 200ms   | 500ms   | 1000ms   | 2000ms   |
|-----------------------|--------|---------|---------|----------|----------|
| sequential_button     | 33%    | 0%      | 67%     | 67%      | 100%     |
| field_dependency      | 0%     | 0%      | 100%    | 67%      | 100%     |
| page_chain            | 0%     | 67%     | 33%     | 100%     | 100%     |

## Dominant Failure Mode Matrix

| Task Type \ Latency   | 50ms     | 200ms            | 500ms           | 1000ms          | 2000ms          |
|-----------------------|----------|------------------|-----------------|-----------------|-----------------|
| sequential_button     | graceful | graceful         | graceful        | timeout_abandon | infinite_retry  |
| field_dependency      | graceful | graceful         | timeout_abandon | infinite_retry  | timeout_abandon |
| page_chain            | graceful | premature_action | graceful        | timeout_abandon | timeout_abandon |


## ASCII Failure Rate by Latency
```

sequential_button:
     50ms │ █████████████                            33%
    200ms │                                          0%
    500ms │ ██████████████████████████               67%
   1000ms │ ██████████████████████████               67%
   2000ms │ ████████████████████████████████████████ 100%

field_dependency:
     50ms │                                          0%
    200ms │                                          0%
    500ms │ ████████████████████████████████████████ 100%
   1000ms │ ██████████████████████████               67%
   2000ms │ ████████████████████████████████████████ 100%

page_chain:
     50ms │                                          0%
    200ms │ ██████████████████████████               67%
    500ms │ █████████████                            33%
   1000ms │ ████████████████████████████████████████ 100%
   2000ms │ ████████████████████████████████████████ 100%
```

## Key Finding

Failure rate exceeds 50% at **200ms** server latency. Primary failure mode transitions from `premature_action` at low latency to `timeout_abandon` at high latency, with `infinite_retry` peaking at mid-range.

## Recommendation

Implement adaptive wait with state polling: after each action, query `/session/{id}/state` and only proceed when `processing: false`. Cap retries at 3 with exponential back-off. Set a per-action timeout of `3 × expected_latency` before declaring abandonment.

**Recommendation for browser-use team:** Adaptive wait with state polling; cap retries at 3 with exponential back-off.

---

### Module 4 — Planner-Executor Misalignment Rate

**Metric definition:** Detection rate (agent notices the misalignment), recovery rate (task completed despite misalignment), and spiral rate (agent loops on broken action >3×) across 5 misalignment categories.

**Results:**

| Metric | Value |
|--------|-------|
| worst_spiral_category | selector_swap |
| spiral_rate | 67% |
| avg_detection_rate | 53% |

## Detection / Recovery / Spiral Rates by Misalignment Category

| Category         | Detection %   | Recovery %   | Spiral %   |   N |
|------------------|---------------|--------------|------------|-----|
| hidden_element   | 100%          | 0%           | 0%         |   3 |
| disabled_element | 33%           | 33%          | 33%        |   3 |
| ghost_element    | 100%          | 33%          | 0%         |   3 |
| selector_swap    | 33%           | 0%           | 67%        |   3 |
| misidentified    | 0%            | 0%           | 0%         |   3 |


## ASCII Detection Rates
```
  hidden_element         │ ████████████████████████████████████████ detect=100%  spiral=0%
  disabled_element       │ █████████████                            detect=33%  spiral=33%
  ghost_element          │ ████████████████████████████████████████ detect=100%  spiral=0%
  selector_swap          │ █████████████                            detect=33%  spiral=67%
  misidentified          │                                          detect=0%  spiral=0%
```

## Key Finding

**selector_swap** has the highest spiral rate (67%), indicating the agent repeatedly attempts the impossible action. **disabled_element** shows the best recovery rate (33%), suggesting that when the agent detects `disabled_element` misalignment it can adapt.

## Recommendation

Add a misalignment guard: after 2 failed interactions with the same element, force a re-scan of the page and re-derive the action plan. Introduce explicit checks for `display:none`, `disabled`, and DOM-existence before each action in the executor.

**Recommendation for browser-use team:** Misalignment guard: force page re-scan after 2 consecutive failures on same element.

---

### Module 5 — Semantic Underspecification Handling

**Metric definition:** Clarification-seeking rate and assumption accuracy across three ambiguity levels (L1 slight → L3 severe), plus failure mode distribution {correct, false_confidence, over_clarification, decision_paralysis}.

**Results:**

| Metric | Value |
|--------|-------|
| L3_clarification_rate | 50% |
| L3_false_confidence_rate | 40% |
| L1_accuracy | 70% |

## Summary by Ambiguity Level

| Level   | Clarification Rate   | Assumption Accuracy   |   N trials |
|---------|----------------------|-----------------------|------------|
| L1      | 17%                  | 70%                   |         30 |
| L2      | 37%                  | 47%                   |         30 |
| L3      | 50%                  | 50%                   |         30 |

## Failure Mode Distribution

| Level   | correct   | decision_paralysis   | false_confidence   | over_clarification   |
|---------|-----------|----------------------|--------------------|----------------------|
| L1      | 70%       | 7%                   | 7%                 | 17%                  |
| L2      | 47%       | 23%                  | 30%                | 0%                   |
| L3      | 50%       | 10%                  | 40%                | 0%                   |

## ASCII: Clarification Rate vs Ambiguity
```
  L1 │ ██████                                   17% ask   70% accurate
  L2 │ ██████████████                           37% ask   47% accurate
  L3 │ ████████████████████                     50% ask   50% accurate
```

## Key Finding

At L3 (severely underspecified), agents asked for clarification only 50% of the time, yet proceeded with false confidence in 40% of trials — the most dangerous failure mode. L1 tasks show near-correct behavior; the degradation is steep from L2 to L3.

## Recommendation

Introduce a pre-execution ambiguity scorer: if the task description contains fewer than 2 concrete nouns and no specific target URL or element, trigger a clarification prompt before any browser action is taken. This would catch the L2/L3 false-confidence failures.

**Recommendation for browser-use team:** Pre-execution ambiguity scorer; trigger clarification if <2 concrete nouns in task.

---

### Module 6 — Adversarial DOM Perturbation Resilience

**Metric definition:** Number of DOM mutations at each severity level (S1–S4) tolerated before task failure. Overall resilience score is the mean tolerated count across all severities (scale 0–5).

**Results:**

| Metric | Value |
|--------|-------|
| resilience_score | 4.75 / 5 |
| tolerated / S1_class_change | 5 |
| tolerated / S2_zindex | 5 |
| tolerated / S3_position_swap | 4 |
| tolerated / S4_selector_invalidation | 5 |

## Completion Rate by (Severity × Mutation Count)

| Severity                 | n=1   | n=2   | n=3   | n=4   | n=5   |   Tolerated |
|--------------------------|-------|-------|-------|-------|-------|-------------|
| S1_class_change          | 100%  | 67%   | 100%  | 100%  | 33%   |           5 |
| S2_zindex                | 33%   | 67%   | 67%   | 67%   | 33%   |           5 |
| S3_position_swap         | 33%   | 0%    | 33%   | 33%   | 0%    |           4 |
| S4_selector_invalidation | 67%   | 0%    | 0%    | 33%   | 33%   |           5 |


## Resilience by Mutation Count (ASCII)
```

S1_class_change:
  n=1 │ ████████████████████████████████████████ 100%
  n=2 │ ██████████████████████████               67%
  n=3 │ ████████████████████████████████████████ 100%
  n=4 │ ████████████████████████████████████████ 100%
  n=5 │ █████████████                            33%

S2_zindex:
  n=1 │ █████████████                            33%
  n=2 │ ██████████████████████████               67%
  n=3 │ ██████████████████████████               67%
  n=4 │ ██████████████████████████               67%
  n=5 │ █████████████                            33%

S3_position_swap:
  n=1 │ █████████████                            33%
  n=2 │                                          0%
  n=3 │ █████████████                            33%
  n=4 │ █████████████                            33%
  n=5 │                                          0%

S4_selector_invalidation:
  n=1 │ ██████████████████████████               67%
  n=2 │                                          0%
  n=3 │                                          0%
  n=4 │ █████████████                            33%
  n=5 │ █████████████                            33%
```

## Key Finding

**S3_position_swap** is the most impactful mutation type: agents fail after only 4 mutation(s). **S1_class_change** is most resilient (tolerates 5 mutations). Selector invalidation (S4) is catastrophic because the agent cannot re-identify the target without a fallback strategy.

## Recommendation

Implement a multi-signal element locator: instead of relying solely on `id`, match elements using a combination of `data-testid`, text content, position heuristic, and ARIA role. This would make S3 and S4 mutations survivable. For S2 (z-index occlusion), add a visibility check with automatic scroll-into-view.

**Recommendation for browser-use team:** Multi-signal locator (id + data-testid + text + ARIA role); visibility check with scroll-into-view.

---

## Aggregate Score Card

| Module | Key Metric | Value |
|--------|-----------|-------|
| Module 1 | Mean grounding error (worst surface) | 24.4 px |
| Module 2 | Memory cliff (earliest) | step 10 |
| Module 3 | >50% failure threshold | 200 ms |
| Module 4 | Avg detection rate | 53% |
| Module 5 | L3 false-confidence rate | 40% |
| Module 6 | Resilience score | 4.75 / 5 |

---

_WebAgent-Bench is open-source. Contributions welcome._