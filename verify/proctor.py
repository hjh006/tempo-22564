"""Run one variant with inputs only. All comparisons live in the parent."""
import copy
import json
import sys

from retries import simulate


def exercise(data):
    before = copy.deepcopy(data)
    value = simulate(data)
    snapshot = copy.deepcopy(value)
    replay = simulate(copy.deepcopy(before))
    return {"value": snapshot, "stable": value == snapshot == replay, "intact": before == data}


if __name__ == "__main__":
    print(json.dumps({k: exercise(v) for k, v in json.load(sys.stdin).items()}))
