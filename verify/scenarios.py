"""Deterministic public audit corpus. Cases only encode workflow inputs."""
from random import Random


def corpus(seed):
    cases = {}

    def put(label, events, horizon=27, rules=None):
        assert label not in cases
        assert events == sorted(events, key=lambda event: event[0])
        cases[label] = dict(jobs=rules or {"build": [5, 9, 3]}, until=horizon, actions=events)

    f = [2, "fail", "build", 1]
    p = [4, "pause", "gate"]
    for i, when in enumerate((4, 6, 7, 8, 20)):
        put(f"A{i}", [f, p, [when, "resume", "gate"]])
    put("A5", [f, p, [9, "reload"], [20, "resume", "gate"], [20, "resume", "gate"]])
    put("A6", [f, [7, "pause", "gate"], [17, "resume", "gate"]])
    put("A7", [f, p, [7, "pause", "audit"], [8, "resume", "gate"],
               [9, "resume", "gate"], [10, "resume", "audit"]])
    put("A8", [f, p, [9, "resume", "gate"], [9, "pause", "other"],
               [9, "succeed", "build", 2], [11, "resume", "other"]])
    put("A9", [f, p, [6, "resume", "gate"], [7, "cancel", "build"]])
    put("B0", [f, [3, "reload"], [3, "reload"], [4, "reload"], [7, "reload"]])
    put("B1", [[0, "pause", "gate"], f, [5, "reload"], [9, "resume", "gate"]])
    put("B2", [f, [8, "fail", "build", 2], [15, "pause", "t"],
               [18, "resume", "t"], [21, "fail", "build", 3], [22, "reload"]])
    put("B3", [f, [2, "fail", "build", 1], [7, "fail", "build", 2],
               [8, "fail", "build", 1], [10, "succeed", "build", 2]])
    put("B4", [f, p, [8, "cancel", "build"], [10, "reload"], [12, "resume", "gate"]])
    put("B5", [[1, "pause", "m"], [1, "fail", "a", 1], [2, "fail", "z", 1],
               [3, "fail", "b", 1], [8, "reload"], [12, "resume", "m"]],
        rules={"z": [2, 4, 3], "a": [8, 8, 4], "b": [1, 2, 3]})
    put("B6", [f, [7, "pause", "s"], [7, "reload"], [7, "resume", "s"]], 7)
    put("B7", [f, [7, "reload"], [8, "fail", "build", 2], [9, "reload"]], 17)
    put("B8", [f, p, [12, "reload"]])
    put("B9", [f, [9, "reload"], [11, "cancel", "build"], [11, "reload"]])
    put("X0", [], 0)
    put("X1", [f], 6)
    put("X2", [f], 7)
    put("X3", [f], 3, {"build": [9, 1, 2]})
    put("X4", [f, [4, "reload"]], 5, {"build": [2, 8, 1]})
    put("X5", [f, p, [10**12, "resume", "gate"]], 10**12)
    put("X6", [f, [10**12, "fail", "build", 2]], 10**12)
    put("X7", [[1, "pause", "y"], [1, "pause", "a"], f, [2, "reload"]], 2)
    put("X8", [[0, "pause", "y"], [0, "cancel", "build"], f])
    put("X9", [f, [3, "pause", "a"], [3, "pause", "a"], [7, "resume", "a"]])
    put("X10", [f, [8, "fail", "build", 2]], 7)
    lots = {f"q{i:02d}": [1 + i % 7, 20, 3] for i in range(64)}
    many = [[0, "pause", "gate"]] + [[1, "fail", k, 1] for k in lots]
    many.extend([[2, "reload"] for _ in range(6)])
    many.extend([[3, "resume", "absent"] for _ in range(928)])
    many.append([10**12, "resume", "gate"])
    put("X11", many, 10**12, lots)
    put("X12", [[0, "fail", "x", 1], [2, "fail", "x", 2],
                [5, "fail", "x", 3], [10, "fail", "x", 4]], 18, {"x": [1, 20, 5]})
    rng = Random(seed)
    for i in range(45):
        jobs = {j: [rng.randint(1, 9), rng.randint(2, 13), rng.randint(1, 5)]
                for j in ("build", "deploy", "archive")}
        events = [[0, "fail", name, 1] for name in jobs]
        t = 0
        for _ in range(25):
            t += rng.choice([0, 1, 2, 4])
            op = rng.choices(["reload", "pause", "resume", "cancel", "fail", "succeed"],
                             weights=[5, 4, 6, 1, 6, 1])[0]
            row = [t, op]
            if op in {"pause", "resume"}:
                row.append(rng.choice(["gate", "audit"]))
            elif op != "reload":
                row.append(rng.choice(list(jobs)))
                if op != "cancel":
                    row.append(rng.randint(1, 4))
            events.append(row)
        put(f"G{i:02d}", events, t + rng.choice([0, 3, 27]), jobs)
    return cases
