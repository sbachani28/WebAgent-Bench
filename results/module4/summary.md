# Module 4 — Planner-Executor Misalignment Rate

_Run timestamp: 2026-06-25T23:13:35_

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