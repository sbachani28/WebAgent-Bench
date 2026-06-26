# Module 3 — Temporal Coupling Failure Rate

_Run timestamp: 2026-06-25T23:13:35_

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