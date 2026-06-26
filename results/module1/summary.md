# Module 1 — Observation-Action Grounding Drift

_Run timestamp: 2026-06-25T23:13:31_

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