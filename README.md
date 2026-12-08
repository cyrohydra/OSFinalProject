# OS Algorithms Lab Suite

A Python simulator for the classic operating systems algorithms: page replacement, contiguous memory allocation, disk scheduling, Banker's algorithm, synchronization and CPU scheduling. Final project for Operating Systems at WCSU.

Each algorithm can be run from one command line entry point (`cli.py`), and four of the modules also have interactive pages in a Streamlit app.

## Status

| Module | Algorithms | CLI | Streamlit | Tests | Experiment |
|---|---|---|---|---|---|
| Page replacement | FIFO, LRU, OPT | yes | yes | yes | exp3 |
| Memory allocation | First, Best, Worst, Next Fit | yes | yes | yes | exp5 |
| Disk scheduling | FCFS, SSTF, SCAN, C-SCAN, LOOK, C-LOOK | yes | yes | yes | exp4 |
| Banker's algorithm | safety check, request granting | yes | yes | yes | exp6 |
| Synchronization | Dining Philosophers (Producer-Consumer not started) | standalone script only | no | Dining Philosophers only | none |
| CPU scheduling | not started (FCFS, SJF, Priority, RR, MLFQ planned) | no | no | no | exp1, exp2 planned |

All 99 current tests pass.

## Setup

Tested with Python 3.13.

```
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt  # pytest, matplotlib, streamlit
```

## Running

```
python cli.py --help             # list the subcommands
python cli.py <module> --help    # options for one module
streamlit run oslab/ui/app.py    # Streamlit app with paging, memory, disk and Banker's tabs
python -m pytest                 # run the tests
```

Each module's Streamlit page can also run by itself, for example `streamlit run oslab/disk/ui.py`.

### Page replacement

```
python cli.py paging --data data/paging/textbook.json --algo all
python cli.py paging --pages 7 0 1 2 0 3 0 4 --frames 3 --table
python cli.py paging --pages 7 0 1 2 0 3 0 4 --frames 2 3 4 5
```

`--table` prints the frame contents after every reference. Passing several frame counts compares the fault counts across them. OPT looks ahead in the reference string, so it gives the lowest possible fault count to compare FIFO and LRU against.

### Memory allocation

```
python cli.py memory --data data/memory/textbook.json
python cli.py memory --data data/memory/workload.json --algo best
python cli.py memory --data data/memory/workload.json --unit 64 --summary
```

A data file holds a list of `events` (`alloc` with an id and size, or `free` with an id) and either `size` for one empty memory or `holes` for a list of preset hole sizes. Preset holes are kept apart by 1-unit reserved blocks so they never merge. An optional `unit` rounds every request up to a multiple of it, and the rounding waste is counted as internal fragmentation.

Freed blocks merge with adjacent holes. External fragmentation is the free space outside the largest hole, and the simulator also counts requests that fail even though enough total memory was free. The definitions are in `oslab/memory/fragmentation.py`.

### Disk scheduling

```
python cli.py disk --requests 98 183 37 122 14 124 65 67 --head 53
python cli.py disk --data data/disk/textbook.json --algo scan --direction down
python cli.py disk --data data/disk/worst_case.json --track
python cli.py disk --data data/disk/starvation.json
python cli.py disk --requests 98 183 37 122 14 124 65 67 --head 53 --plot disk.png
```

With a fixed request queue (`--requests`, or `requests` in a data file) the output is total and average head movement plus each request's wait, measured as head movement before it is served. `--no-jump-cost` leaves the C-SCAN and C-LOOK return jump out of the total.

A data file with `arrivals` (pairs of arrival tick and cylinder) runs the time-based simulation in `oslab/disk/dynamic.py` instead, where the head moves one cylinder per tick. `starvation.json` uses it to show SSTF leaving a far request unserved while new requests keep arriving near the head.

### Banker's algorithm

```
python cli.py banker --data data/banker/safe_request.json
python cli.py banker --data data/banker/unsafe_request.json
python cli.py banker --data data/banker/safe_request.json --process 4 --request 3 3 0
```

A data file holds `available`, `allocation` and `max`, and optionally a request. The program prints the need matrix, whether the state is safe, and a safe sequence if one exists. For a request it checks, in order, that the request does not exceed the process's remaining need, that the units are free now, and that granting it leaves the system in a safe state. The output explains which check decided the result.

### Synchronization

Dining Philosophers runs as its own script for now, because `python cli.py sync` is not connected yet.

```
python -m oslab.sync.dining_philosophers --strategy unsafe
python -m oslab.sync.dining_philosophers --strategy ordered --meals 50
python -m oslab.sync.dining_philosophers --strategy fair --timeline
```

Each philosopher is a thread and each fork is a lock.

- `unsafe` has everyone pick up the left fork first. A barrier makes the deadlock happen on every run, and a timeout detects it.
- `ordered` has everyone pick up the lower-numbered fork first, which removes the circular wait.
- `fair` uses a monitor that hands out both forks together and makes a philosopher wait for any neighbour who has been hungry longer, which prevents starvation.

A shared meal counter, protected by a mutex, is updated by every thread.

## Experiments

The scripts in `experiments/` print their results and save figures to `experiments/figures/`:

```
python experiments/exp3_page_faults_vs_frames.py
python experiments/exp4_disk_compare.py
python experiments/exp5_memory_fragmentation.py
python experiments/exp6_banker_safety.py
```

Experiment 5's results are discussed in `experiments/exp5_analysis.md`. Experiments 1 (scheduling comparison) and 2 (Round Robin quantum) are placeholders until the scheduling module exists.

## Layout

```
cli.py              entry point; each module adds its own subcommand
oslab/
  paging/           fifo.py, lru.py, opt.py, cli.py, ui.py
  memory/           allocator.py, strategies.py, fragmentation.py, cli.py, ui.py
  disk/             algorithms.py (fixed queue), dynamic.py (arrivals over time), plot.py, cli.py, ui.py
  banker/           banker.py, cli.py, ui.py
  sync/             dining_philosophers.py; producer_consumer.py and cli.py are stubs
  scheduling/       stubs only
  common/           stubs; each module currently returns its own result dict
  ui/app.py         shared Streamlit app
data/               sample inputs, one folder per module (data/scheduling is empty)
tests/              pytest, one file per module
experiments/        scripts that produce the figures
```

The algorithm code returns plain dicts and never prints. Each result includes the algorithm name, its metrics and a step-by-step trace, so the CLI, plots and Streamlit pages all read from the same output.

## Adding a module's CLI

Edit `oslab/<module>/cli.py`: add arguments in `register(sub)` and do the work in `run(args)`. `oslab/disk/cli.py` is a complete example.
