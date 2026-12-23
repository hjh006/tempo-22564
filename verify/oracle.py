"""Reference by independent absolute due records. No heap or production imports."""
from collections import defaultdict


def rebuild(schedule):
    rules = schedule["jobs"]
    phases = dict.fromkeys(rules, "running")
    counts = dict.fromkeys(rules, 1)
    pending = {}
    locks = set()
    launches = [[0, name, 1, 0] for name in sorted(rules)]
    failed = []
    buckets = defaultdict(list)
    for when, *control in schedule["actions"]:
        if when > schedule["until"]:
            break
        buckets[when].append(control)
    buckets[schedule["until"]]

    def flush(t, at_boundary):
        if locks:
            return
        for due, name in sorted((d, k) for k, d in pending.items()):
            if due > t or (not at_boundary and due == t):
                continue
            del pending[name]
            phases[name] = "running"
            counts[name] += 1
            launches.append([t if at_boundary else due, name, counts[name], due])

    for tick in sorted(buckets):
        flush(tick, False)
        for record in buckets[tick]:
            cmd = record[0]
            if cmd == "reload":
                continue  # Reload is the identity on the mathematical state.
            name = record[1]
            if cmd == "pause":
                locks.add(name)
            elif cmd == "resume":
                locks.discard(name)
            elif phases[name] in {"running", "waiting"}:
                if cmd == "cancel":
                    pending.pop(name, None)
                    phases[name] = "cancelled"
                elif name not in pending and counts[name] == record[2]:
                    if cmd == "succeed":
                        phases[name] = "succeeded"
                    else:
                        delay, bound, maximum = rules[name]
                        if record[2] == maximum:
                            phases[name] = "exhausted"
                        else:
                            for _ in range(1, counts[name]):
                                delay = min(bound, delay * 2)
                            pending[name] = tick + min(delay, bound)
                            phases[name] = "waiting"
                        failed.append([tick, name, counts[name], pending.get(name)])
        flush(tick, True)
    statuses = {k: [phases[k], counts[k], pending.get(k)] for k in rules}
    return dict(starts=launches, failures=failed, holds=sorted(locks), state=statuses)
