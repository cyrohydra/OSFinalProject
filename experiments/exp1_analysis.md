# Experiment 1: CPU scheduling algorithms on the same workloads

Setup: all seven algorithms (FCFS, SJF-NP, SJF-P/SRTF, PRIO-NP, PRIO-P, RR with
quantum 4, MLFQ with quanta 4, 8, FCFS) run on identical input with no
context-switch cost. Three workloads:

- **Textbook:** `data/scheduling/textbook.json`, 4 jobs arriving one tick apart.
- **Convoy:** `data/scheduling/convoy.json`, a 20-unit job arriving first, then short jobs.
- **Random mix:** 20 jobs from `oslab/scheduling/workloads.py`. Gaps between
  arrivals are exponential with a mean of 4. 70% of jobs are short (2-6 units)
  and 30% are long (15-30). Priorities are random from 1 to 5. Results are
  averaged over seeds 0-29.

Reproduce with `python experiments/exp1_scheduling_compare.py`.

![Average times](figures/exp1_scheduling_compare.png)

Random mix, mean of 30 seeds:

| Algorithm | Avg waiting | Avg turnaround | Avg response | Max waiting | Context switches |
|-----------|------------:|---------------:|-------------:|------------:|-----------------:|
| FCFS      | 53.87 | 62.97 | 53.87 | 110.50 | 19.0 |
| SJF-NP    | 27.74 | 36.84 | 27.74 | 117.87 | 19.0 |
| SJF-P     | 22.91 | 32.01 | 19.31 | 119.43 | 23.3 |
| PRIO-NP   | 53.35 | 62.45 | 53.35 | 132.27 | 19.0 |
| PRIO-P    | 52.12 | 61.22 | 47.29 | 132.87 | 22.7 |
| RR (q=4)  | 51.18 | 60.27 | 17.57 | 119.47 | 51.3 |
| MLFQ      | 48.94 | 58.04 |  5.94 | 112.77 | 37.2 |

Throughput was 0.11 jobs per time unit for every algorithm.

## Analysis

- **SJF gives the lowest average waiting time.** SJF-P had the lowest average
  waiting time on all three workloads: 6.5 on the textbook set, 2.67 on convoy
  and 22.9 on the random mix. On the random mix that is less than half of FCFS
  (53.9). Running short jobs first is provably optimal for average waiting time,
  and the preemptive version also handles jobs that arrive later. The catch is
  that it needs burst lengths in advance, which a real OS can only estimate.
- **The convoy effect needs preemption to fix.** On the convoy workload FCFS
  averages a 16.5 wait because every short job sits behind P1. Non-preemptive SJF
  and Priority barely help (15.83 and 16.17), since P1 starts at t=0 before
  anything else arrives and can't be interrupted. Every preemptive policy cuts
  the wait by two-thirds or more: SJF-P 2.67, PRIO-P 4.83, MLFQ 5.17, RR 5.83.
- **Response time and turnaround measure different things.** RR and MLFQ have
  the worst average waiting time on the textbook set (11.75), yet the best
  response time after SJF-P (4.5 vs 8.75 for FCFS). On the random mix, MLFQ's
  average response is 5.9 against 53.9 for FCFS, because every new job starts in
  the top queue and runs within a few ticks. Those are the properties an
  interactive system wants, and MLFQ gets them without knowing burst lengths.
- **Priority is only as good as its priorities.** In the random mix the
  priorities are unrelated to job length, so PRIO-NP and PRIO-P perform about
  like FCFS on averages (53.4 and 52.1 wait).
- **Favouring some jobs delays the rest.** In the worst-case-wait chart below,
  FCFS has the smallest worst-case wait (110.5) and MLFQ is close behind
  (112.8). SJF (118-119) pushes the longest jobs back. Priority is worst
  (about 132), because a low-priority job keeps losing to newer high-priority
  ones. This is the start of starvation. `tests/test_scheduling.py` shows the
  extreme case: under a steady stream of short jobs, an MLFQ job at the bottom
  queue gets only 3 ticks of CPU in 200 without a priority boost, and 20 or more
  with one.
- **Throughput does not separate the algorithms here.** Every algorithm keeps
  the CPU busy whenever a job is ready, and context switches are free, so all
  of them finish the same jobs by the same final time and throughput is
  identical. What changes is the order of completion, which is why the waiting,
  turnaround and response times differ. Experiment 2 adds switch cost, which
  does change throughput.
- **Context switches are the price of preemption.** RR made 51 switches per
  workload and MLFQ 37, compared with 19 for non-preemptive policies (one per
  job). Experiment 2 measures what that costs.

![Worst-case wait](figures/exp1_max_wait.png)

![Gantt charts, convoy workload](figures/exp1_gantt_convoy.png)

## Limits

Each job is a single CPU burst with no I/O, so I/O-bound jobs are not modelled.
In a real system those are where MLFQ helps most, because they give up the CPU
before their quantum ends and stay in high queues. The 20-job runs are short, so
the starvation differences in worst-case wait are modest. A continuous stream of
arrivals would widen them. SJF is given exact burst lengths.
