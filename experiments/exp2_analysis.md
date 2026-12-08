# Experiment 2: Round Robin time quantum

Setup: Round Robin with quantum 1, 2, 3, 4, 5, 6, 8, 10, 12, 16, 20, 25 and 30.
It uses the same 30 random 20-job workloads as experiment 1: 70% short jobs
(2-6 units) and 30% long jobs (15-30 units). Every quantum is run twice, once
with free context switches and once with a switch cost of 0.5 time units, and
compared with FCFS. Reproduce with `python experiments/exp2_rr_quantum.py`.

![Quantum sweep](figures/exp2_rr_quantum.png)

| Quantum | Avg turnaround (free) | Avg response (free) | Avg turnaround (cost 0.5) | CPU busy (cost 0.5) | Context switches |
|--------:|----------------------:|--------------------:|--------------------------:|--------------------:|-----------------:|
| 1       | 59.96 |  4.88 | 102.88 | 67% | 173 |
| 2       | 59.54 |  9.58 |  81.43 | 79% |  91 |
| 4       | 60.27 | 17.57 |  72.31 | 87% |  51 |
| 6       | 56.91 | 24.15 |  64.96 | 90% |  36 |
| 10      | 60.36 | 32.59 |  66.94 | 92% |  28 |
| 20      | 67.20 | 47.44 |  72.52 | 93% |  22 |
| 30      | 62.97 | 53.87 |  67.29 | 94% |  19 |
| FCFS    | 62.97 | 53.87 |  67.29 | 94% |  19 |

## Analysis

- **A smaller quantum gives faster response.** Average response time rises
  almost linearly with the quantum, from 4.9 at q=1 to 53.9 at q=30. With n jobs
  ready, a new job waits for at most (n-1) quanta before it first runs.
- **A huge quantum turns RR into FCFS.** At q=30 every job finishes within one
  quantum (the longest burst is 30), and the results match FCFS exactly.
- **Switch overhead punishes small quanta.** A quantum of 1 causes 173 switches
  per workload. At 0.5 units each, the CPU is busy with real work only 67% of
  the time, and average turnaround rises from 60 to 103. The overhead shrinks
  quickly as the quantum grows: 87% busy at q=4 and 90% at q=6.
- **The best quantum is just above the typical short burst.** With or without
  switch cost, q=6 gave the lowest average turnaround (56.9 free, 65.0 with
  cost). That is exactly the length of the longest short job, so every
  interactive job finishes in one turn while long jobs are still time-sliced.
  This matches the textbook rule that about 80% of CPU bursts should be shorter
  than the quantum.
- **Some quanta are worse than FCFS.** Between q=12 and q=25, turnaround with
  free switches (63-67) is worse than FCFS (63.0). Long jobs are 15-30 units
  long, so a quantum just below their length splits each one into two pieces.
  The final piece waits behind everything else without any short job gaining
  much.

## Limits

Jobs are single CPU bursts. The switch cost is a fixed 0.5 units regardless of
cache effects. The ideal quantum depends on the burst-length distribution, so
a different workload mix would move the optimum.
