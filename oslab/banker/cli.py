"""CLI hook for the banker module (called from the top-level cli.py)."""

import json

from .banker import is_safe, need_matrix, request_resources, validate_request, validate_state

def register(subparsers):
    parser = subparsers.add_parser(
        "banker", help="Banker's algorithm: safe-state check and request granting")
    parser.add_argument("--data", required=True,
                        help="JSON with available, allocation, max (and optionally a request)")
    parser.add_argument("--process", type=int,
                        help="index of the process making a request (overrides the file)")
    parser.add_argument("--request", type=int, nargs="+",
                        help="resource request vector (overrides the file)")
    parser.set_defaults(func=run)
def _print_table(title, matrix, resource_labels):
    print(title)
    print("     " + " ".join(f"{label:>3}" for label in resource_labels))
    for process_index, row in enumerate(matrix):
        print(f"P{process_index:<3} " + " ".join(f"{units:>3}" for units in row))


def load(args):
    """Read and validate the data file and the request; raise ValueError if bad."""
    if (args.process is None) != (args.request is None):
        raise ValueError("--process and --request must be given together")
    with open(args.data) as data_file:
        system_state = json.load(data_file)
    try:
        available_resources = system_state["available"]
        allocation = system_state["allocation"]
        maximum_demand = system_state["max"]
        validate_state(available_resources, allocation, maximum_demand)
        if args.process is not None:
            request = (args.process, args.request)
        elif system_state.get("request") is not None:
            request = (system_state["request"]["process"], system_state["request"]["amount"])
        else:
            request = None
    except (KeyError, TypeError) as error:
        raise ValueError(f"data file is missing or has a malformed field: {error}") from error
    if request:
        validate_request(*request, len(allocation), len(available_resources))
    return available_resources, allocation, maximum_demand, request


def run(args):
    try:
        available_resources, allocation, maximum_demand, request = load(args)
    except (OSError, ValueError) as error:
        raise SystemExit(f"error: {error}")
    resource_labels = [chr(ord("A") + index) for index in range(len(available_resources))]

    _print_table("Allocation", allocation, resource_labels)
    print()
    _print_table("Max", maximum_demand, resource_labels)
    print()
    _print_table("Need (max - allocation)", need_matrix(maximum_demand, allocation), resource_labels)
    print("\nAvailable:", dict(zip(resource_labels, available_resources)))

    safety_check = is_safe(available_resources, allocation, maximum_demand)
    print("\nCurrent state is", "SAFE" if safety_check["safe"] else "UNSAFE")
    for line in safety_check["trace"]:
        print("  " + line)
    if safety_check["safe"]:
        print("  Safe sequence:", " -> ".join(f"P{index}" for index in safety_check["sequence"]))

    if request:
        process_id, requested = request
        print(f"\nRequest: P{process_id} asks for {requested}")
        decision = request_resources(process_id, requested, available_resources,
                                     allocation, maximum_demand)
        print(decision["explanation"])
