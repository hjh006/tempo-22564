"""Read one scenario from standard input."""
import json
import sys
from retries import simulate


if __name__ == "__main__":
    print(json.dumps(simulate(json.load(sys.stdin)), sort_keys=True))
