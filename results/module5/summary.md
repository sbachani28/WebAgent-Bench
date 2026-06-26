# Module 5 — Semantic Underspecification Handling

_Run timestamp: 2026-06-25T23:13:35_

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