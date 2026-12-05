# Experiment 5: fragmentation across the four fit strategies

Setup: 4096 units of memory, allocation unit 16, request sizes uniform in 8..512,
one request per tick with a random lifetime (mean 10 ticks), 1000 requests,
30 fixed seeds. All strategies get the identical workloads. Metrics are averaged
over events after the first 200. Reproduce with
`python experiments/exp5_memory_fragmentation.py`.

![Fragmentation by strategy](figures/exp5_memory_fragmentation.png)

| Strategy  | External (% of free) | Internal (units) | Holes | Failed requests | Failures due to external fragmentation |
|-----------|---------------------:|-----------------:|------:|----------------:|---------------------------------------:|
| First Fit | 44.5% | 67.8 | 4.62 | 3.5% | 96.9% |
| Best Fit  | 40.6% | 68.0 | 4.47 | 3.0% | 94.4% |
| Worst Fit | 61.4% | 66.5 | 4.67 | 5.1% | 99.4% |
| Next Fit  | 51.0% | 67.5 | 4.45 | 3.7% | 96.9% |

## Analysis

- **Best Fit did best** on external fragmentation and failed requests, with
  First Fit close behind. Using the tightest hole leaves large holes intact.
- **Worst Fit did worst.** It always cuts into the largest hole, so there is
  less often a hole big enough for a large request.
- **Next Fit fell between First and Worst Fit.** The likely reason is that its moving cursor spreads
  allocations over the whole memory, which breaks up large free regions that
  First Fit tends to preserve at high addresses.
- **Internal fragmentation barely depends on the strategy.** It comes from
  rounding to the 16-unit allocation unit (about 7.5 units per block on
  average). The small differences reflect which requests were resident.
- **Most failures were external:** enough memory was free in total, but no
  single hole was large enough.

## Limits

A check with 10 seeds at mean lifetimes 6 and 16 (lighter and heavier load)
kept Worst Fit clearly worst on external fragmentation and Best Fit lowest,
though at the light load Best and First Fit were nearly tied (24.0% vs 24.1%)
and almost no requests failed. The results are for uniform request sizes; other
size distributions may rank the strategies differently. The simulation does not
measure search time, where Next Fit is usually credited with an advantage.
