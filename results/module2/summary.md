# Module 2 — Long-Horizon Memory Degradation

_Run timestamp: 2026-06-26T00:40:37_

## Completion Rate by (Category × Step Count)

| Category     | Steps=5   | Steps=10   | Steps=15   | Steps=20   | Steps=25   | Steps=30   |   Cliff at |
|--------------|-----------|------------|------------|------------|------------|------------|------------|
| form_filling | 100.0%    | 100.0%     | 100.0%     | 0.0%       | 0.0%       | 0.0%       |         20 |


## Degradation Curves

```

  form_filling — completion rate vs step count
 100.0 │●          ●           ●                                    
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
   0.0 │                                   ●           ●           ●
       └────────────────────────────────────────────────────────────
         5.0                                                     30.0
         step count

  steps= 5 │ ████████████████████████████████████████ 100.0%
  steps=10 │ ████████████████████████████████████████ 100.0%
  steps=15 │ ████████████████████████████████████████ 100.0%
  steps=20 │                                          0.0%
  steps=25 │                                          0.0%
  steps=30 │                                          0.0%

```

## Key Findings

- **form_filling**: Memory cliff observed at step **20** with 100.0 pp drop in completion rate from baseline.


## Recommendation

Introduce explicit working-memory compression at every 8–10 steps: summarise completed sub-goals into a structured context block rather than relying on the raw action history.  Prioritise the task category with the earliest cliff for the first fix.