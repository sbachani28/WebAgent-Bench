# Module 6 — Adversarial DOM Perturbation Resilience

_Run timestamp: 2026-06-26T00:24:01_

**Overall Resilience Score: 4.25 / 5**

## Completion Rate by (Severity × Mutation Count)

| Severity                 | n=1   | n=2   | n=3   | n=4   | n=5   |   Tolerated |
|--------------------------|-------|-------|-------|-------|-------|-------------|
| S1_class_change          | 100%  | 100%  | 20%   | 40%   | 40%   |           5 |
| S2_zindex                | 100%  | 60%   | 20%   | 40%   | 20%   |           5 |
| S3_position_swap         | 40%   | 60%   | 20%   | 20%   | 0%    |           4 |
| S4_selector_invalidation | 0%    | 0%    | 20%   | 0%    | 0%    |           3 |


## Resilience by Mutation Count (ASCII)
```

S1_class_change:
  n=1 │ ████████████████████████████████████████ 100%
  n=2 │ ████████████████████████████████████████ 100%
  n=3 │ ████████                                 20%
  n=4 │ ████████████████                         40%
  n=5 │ ████████████████                         40%

S2_zindex:
  n=1 │ ████████████████████████████████████████ 100%
  n=2 │ ████████████████████████                 60%
  n=3 │ ████████                                 20%
  n=4 │ ████████████████                         40%
  n=5 │ ████████                                 20%

S3_position_swap:
  n=1 │ ████████████████                         40%
  n=2 │ ████████████████████████                 60%
  n=3 │ ████████                                 20%
  n=4 │ ████████                                 20%
  n=5 │                                          0%

S4_selector_invalidation:
  n=1 │                                          0%
  n=2 │                                          0%
  n=3 │ ████████                                 20%
  n=4 │                                          0%
  n=5 │                                          0%
```

## Key Finding

**S4_selector_invalidation** is the most impactful mutation type: agents fail after only 3 mutation(s). **S1_class_change** is most resilient (tolerates 5 mutations). Selector invalidation (S4) is catastrophic because the agent cannot re-identify the target without a fallback strategy.

## Recommendation

Implement a multi-signal element locator: instead of relying solely on `id`, match elements using a combination of `data-testid`, text content, position heuristic, and ARIA role. This would make S3 and S4 mutations survivable. For S2 (z-index occlusion), add a visibility check with automatic scroll-into-view.