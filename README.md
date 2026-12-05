# OS Algorithms Lab Suite

Simulation suite for CPU scheduling, memory allocation, page replacement, disk scheduling,
synchronization, and Banker's algorithm. Course: Operating Systems (WCSU).

## Setup
```
python -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Run
```
python cli.py --help
python cli.py disk --requests 98 183 37 122 14 124 65 67 --head 53 --plot disk.png
streamlit run oslab/ui/app.py
python -m pytest
```

The shared Streamlit app includes the page-replacement, memory-allocation,
disk-scheduling and Banker's visualizations. The disk page can also be run on its own:
```
streamlit run oslab/disk/ui.py
```

## Memory allocation
```
python cli.py memory --data data/memory/textbook.json
python cli.py memory --data data/memory/workload.json --algo best
python cli.py memory --data data/memory/workload.json --unit 64 --summary
streamlit run oslab/memory/ui.py
python experiments/exp5_memory_fragmentation.py
```
A data file holds `events` (`alloc`/`free`) plus either `size` (one empty memory)
or `holes` (preset hole sizes, kept apart by 1-unit reserved blocks), and an
optional allocation `unit`. Fragmentation definitions are in
`oslab/memory/fragmentation.py`; results are discussed in
`experiments/exp5_analysis.md`.

## Disk scheduling experiment

Run the comparison experiment to print results for the textbook, worst-case,
and starvation workloads and generate four figures under `experiments/figures/`:
```
python experiments/exp4_disk_compare.py
```

## Banker's algorithm
```
python cli.py banker --data data/banker/safe_request.json
python cli.py banker --data data/banker/safe_request.json --process 4 --request 3 3 0
streamlit run oslab/banker/ui.py
python experiments/exp6_banker_safety.py
```

## Layout
```
cli.py                 single entry point; each module registers its own subcommand
oslab/
  common/              shared data classes and result format
  scheduling/ memory/ paging/ disk/ sync/ banker/
                       one package per area; cli.py = register(sub) hook, rest = algorithms (no printing in algorithms)
  ui/app.py            Streamlit visualizations
data/                  sample workloads (one folder per module)
tests/                 pytest, one file per module
experiments/           scripts that regenerate every report figure
report/                write-up
```

## Adding a module's CLI
Edit `oslab/<module>/cli.py`: add arguments in `register(sub)` and implement `run(args)`.
See `oslab/disk/cli.py` for a finished example.
