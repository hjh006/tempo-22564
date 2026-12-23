"""Reintroduce a single semantic error or a coupled duplicate-index defect."""
MUTATIONS = {
    "early": [("drain(now - 1)", "drain(now)")],
    "shift": [("holds.discard(args[0])",
               """holds.discard(args[0])
                for name, rec in state.items():
                    if rec[0] == "waiting":
                        rec[2] = now + rules[name][0]
                        heappush(heap, (rec[2], name))""")],
    "forget": [("if kind == \"waiting\":", "if False:")],
    "excess": [("n < limit", "n <= limit")],
    "repeat": [("heap.clear()", "pass"),
               ('record[0] != "waiting" or record[2] != due', 'record[0] == "cancelled"')],
    "release_all": [("holds.discard(args[0])", "holds.clear()")],
    "linear": [("base << (n - 1)", "base * n")],
    "uncapped": [("min(cap, base << (n - 1))", "(base << (n - 1))")],
}


def inject(code, variant):
    for before, after in MUTATIONS[variant]:
        if code.count(before) != 1:
            raise ValueError(variant)
        code = code.replace(before, after)
    return code
