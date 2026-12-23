"""Heap-driven retry scheduling for a single workflow."""
import json
from heapq import heappop, heappush
from itertools import groupby
from operator import itemgetter


def simulate(document):
    rules = document["jobs"]
    state = {k: ["running", 1, None] for k in rules}
    starts = [[0, k, 1, 0] for k in sorted(rules)]
    failures = []
    holds = set()
    heap = []
    remaining = {}

    def drain(horizon, catch_up=False):
        while not holds and heap and heap[0][0] <= horizon:
            due, key = heappop(heap)
            record = state[key]
            if record[0] == "cancelled":
                continue
            record[:] = ["running", record[1] + 1, None]
            starts.append([horizon if catch_up else due, key, record[1], due])

    for now, batch in groupby(document["actions"], key=itemgetter(0)):
        drain(now - 1)
        for _, op, *args in batch:
            if op == "pause":
                if not holds:
                    remaining = {k: d - now for d, k in heap}
                holds.add(args[0])
            elif op == "resume":
                holds.discard(args[0])
                if not holds:
                    for key, delay in remaining.items():
                        due = now + delay
                        state[key][2] = due
                        heappush(heap, (due, key))
            elif op == "reload":
                data = [state, starts, failures, sorted(holds)]
                state, starts, failures, flags = json.loads(json.dumps(data))
                holds = set(flags)
                for key, (kind, _, due) in state.items():
                    if kind == "waiting":
                        heappush(heap, (due, key))
            else:
                key = args[0]
                rec = state[key]
                mode, n, _ = rec
                if op == "cancel" and mode in ("waiting", "running"):
                    rec[:] = ["cancelled", n, None]
                elif mode == "running" and op in ("fail", "succeed") and args[1] == n:
                    if op == "succeed":
                        rec[0] = "succeeded"
                        continue
                    base, cap, limit = rules[key]
                    due = now + min(cap, base << (n - 1)) if n < limit else None
                    failures.append([now, key, n, due])
                    rec[:] = ["waiting" if due is not None else "exhausted", n, due]
                    if due is not None:
                        heappush(heap, (due, key))
        drain(now, catch_up=True)
    drain(document["until"])
    return {"starts": starts, "failures": failures, "state": state, "holds": sorted(holds)}
