"""Heap-driven retry scheduling for a single workflow."""
import json
from heapq import heapify, heappop, heappush
from itertools import groupby
from operator import itemgetter


def simulate(document):
    rules = document["jobs"]
    state = {k: ["running", 1, None] for k in rules}
    starts = [[0, k, 1, 0] for k in sorted(rules)]
    failures = []
    holds = set()
    heap = []

    def drain(horizon, catch_up=False):
        while not holds and heap and heap[0][0] <= horizon:
            due, key = heappop(heap)
            record = state[key]
            if record[0] != "waiting" or record[2] != due:
                continue
            record[:] = ["running", record[1] + 1, None]
            starts.append([horizon if catch_up else due, key, record[1], due])

    for now, batch in groupby(document["actions"], key=itemgetter(0)):
        if now > document["until"]:
            break
        # Actions at this tick take precedence over new launches at this tick.
        drain(now - 1)
        for _, op, *args in batch:
            if op == "pause":
                # Holding a gate only inhibits dispatch. Deadlines stay absolute.
                holds.add(args[0])
            elif op == "resume":
                holds.discard(args[0])
            elif op == "reload":
                data = [state, starts, failures, sorted(holds)]
                state, starts, failures, flags = json.loads(json.dumps(data))
                holds = set(flags)
                # Replace the derived index, keeping one timer per waiting job.
                heap = [(due, key) for key, (kind, _, due) in state.items()
                        if kind == "waiting"]
                heapify(heap)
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
