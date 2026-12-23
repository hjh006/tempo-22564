"""Deadline replay and mutation audit. Run only trusted, reviewed submissions."""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from verify.controls import MUTATIONS, inject
from verify.oracle import rebuild
from verify.scenarios import corpus

ROOT = Path(__file__).resolve().parent
BASE = ROOT / "starter"
V = ROOT / "verify"
OUT = ROOT / "runs"
EDIT = ("retries.py", "test_recovery.py")


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def freeze_check():
    frozen = json.loads((V / "frozen.json").read_text())
    for name, fingerprint in frozen.items():
        if digest(ROOT / name) != fingerprint:
            raise ValueError("integrity: " + name)


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")


def difference(want, got, key="$"):
    if type(want) is not type(got):
        return key + ".type"
    if isinstance(want, dict):
        if set(want) != set(got):
            return key + ".keys"
        for k in sorted(want):
            delta = difference(want[k], got[k], key + "." + k)
            if delta:
                return delta
    elif isinstance(want, list):
        for i, (a, b) in enumerate(zip(want, got)):
            delta = difference(a, b, f"{key}[{i}]")
            if delta:
                return delta
        if len(want) != len(got):
            return key + ".length"
    elif want != got:
        return key
    return None


def run(where, args, stdin=""):
    cmd = [sys.executable, "-B", *args]
    try:
        proc = subprocess.run(cmd, cwd=where, capture_output=True, timeout=20,
                              input=stdin, text=True)
        return proc.returncode, proc.stdout
    except subprocess.TimeoutExpired:
        return 124, ""


def parse(raw):
    try:
        return json.loads(raw)
    except ValueError:
        return None


def load_case(work, label, external):
    shutil.copytree(BASE, work, ignore=shutil.ignore_patterns("__pycache__"))
    if label == "candidate":
        required = {p.name for p in BASE.iterdir() if p.name != "__pycache__"}
        files = {p.name for p in external.iterdir() if p.name != "__pycache__"}
        if not required <= files <= required | {EDIT[1]}:
            raise ValueError("candidate files outside scope or missing")
        for name in files:
            f = external / name
            if not f.is_file() or f.is_symlink():
                raise ValueError("expected regular source files")
            if name not in EDIT and digest(f) != digest(BASE / name):
                raise ValueError("modified protected file " + name)
        for name in files.intersection(EDIT):
            shutil.copyfile(external / name, work / name)
    elif label in MUTATIONS:
        original = (ROOT / "answer" / EDIT[0]).read_text()
        (work / EDIT[0]).write_text(inject(original, label))
    elif label in ("answer", "trial"):
        for name in EDIT:
            shutil.copyfile(ROOT / label / name, work / name)


def test_strength(folder):
    """Count discriminating tests, not merely tests that run."""
    if not (folder / EDIT[1]).exists():
        return {}
    result = {}
    for label in ["answer", "starter", *MUTATIONS]:
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp) / "sample"
            load_case(work, label, None)
            shutil.copyfile(folder / EDIT[1], work / EDIT[1])
            result[label] = run(work, ["-m", "unittest", "test_recovery"])[0]
    return result


def play(label, inputs, truth, reviews, external=None):
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp) / "source"
        load_case(folder, label, external)
        for name in ("proctor.py", "api_checks.py"):
            shutil.copyfile(V / name, folder / name)
        legacy = run(folder, ["-m", "unittest", "test_basic"])[0]
        api = run(folder, ["-m", "unittest", "api_checks"])[0]
        own = None
        if (folder / EDIT[1]).exists():
            own = run(folder, ["-m", "unittest", "test_recovery"])[0]
        cli_rc, cli_text = run(folder, ["replay.py"], (BASE / "example.json").read_text())
        cli = parse(cli_text)
        direct = rebuild(json.loads((BASE / "example.json").read_text()))
        batch_rc, batch_text = run(folder, ["proctor.py"], json.dumps(inputs))
        batch = parse(batch_text)
        tests = test_strength(folder)
    rows = {}
    for key, expected in truth.items():
        record = batch.get(key) if isinstance(batch, dict) else None
        if not isinstance(record, dict):
            record = {}
        result = record.get("value")
        delta = difference(expected, result)
        if not record.get("stable") or not record.get("intact"):
            delta = delta or "$.mutation_or_state"
        if batch_rc:
            delta = "$.process"
        rows[key] = {"actual": result, "first_diff": delta}
    missed = [k for k, row in rows.items() if row["first_diff"]]
    core = sum(k[0] in "AB" for k in missed)
    edge = len(missed) - core
    cli_ok = cli_rc == 0 and difference(direct, cli) is None
    stopped = bool(missed or legacy or api or own or not cli_ok)
    if label in ("answer", "trial"):
        if any(digest(ROOT / label / f) != reviews[label]["sha256"][f] for f in EDIT):
            raise ValueError("reviewed sources changed: " + label)
        if any(not (tests.get(k) == 1) for k in ("starter", *MUTATIONS) if k != "linear"):
            raise ValueError("regression sensitivity changed: " + label)
        if tests["answer"] != 0:
            raise ValueError("false alarm on correct code")
        review = reviews[label]["scores"]
    else:
        review = None
    return {
        "review": review, "blocked": stopped, "pass": len(rows) - len(missed), "missed": missed,
        "core40": 40 - 2 * core,
        "edge20": round(15 * (58 - edge) / 58, 3) + 3 * (legacy == 0) + 2 * (api == 0),
        "cmd": "python3 -B proctor.py", "exit": batch_rc, "details": rows,
        "legacy_exit": legacy, "api_exit": api, "tests_exit": own,
        "candidate_tests_against": tests,
        "cli": {"cmd": "python3 -B replay.py < example.json", "exit": cli_rc,
                "expected": direct, "actual": cli, "pass": cli_ok},
    }


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--all", action="store_true")
    mode.add_argument("--candidate", type=Path, help="full, reviewed starter copy")
    args = parser.parse_args()
    freeze_check()
    seed = int((V / "seed.txt").read_text())
    docs = corpus(seed)
    truth = {k: rebuild(doc) for k, doc in docs.items()}
    if len(docs) != 78 or truth["A5"]["starts"] != [[0, "build", 1, 0], [20, "build", 2, 7]]:
        raise ValueError("corpus or anchor mismatch")
    if truth["B5"]["starts"][3:] != [[12, "b", 2, 4], [12, "z", 2, 4], [12, "a", 2, 9]]:
        raise ValueError("tie order mismatch")
    if truth["B2"]["state"]["build"] != ["exhausted", 3, None]:
        raise ValueError("limit mismatch")
    if [r[3] for r in truth["X12"]["failures"]] != [1, 4, 9, 18]:
        raise ValueError("exponential growth mismatch")
    labels = ["starter", "answer", *MUTATIONS, "trial"] if args.all else ["candidate"]
    reviews = json.loads((V / "reviews.json").read_text())
    results = {}
    for label in labels:
        row = results[label] = play(label, docs, truth, reviews, args.candidate)
        first = next(iter(row["missed"]), "-")
        print(f"{label:12} {row['pass']}/78 blocked={row['blocked']} first={first}"
              f" cli={row['cli']['pass']} core={row['core40']} edge={row['edge20']:.3f}")
    timeline = {}
    for k, doc in docs.items():
        timeline[k] = {
            "failures_with_deadlines": truth[k]["failures"],
            "resume_events": [e for e in doc["actions"] if e[1] == "resume"],
            "expected_starts": truth[k]["starts"],
            "actual_starts": {n: (r["details"][k]["actual"] or {}).get("starts")
                              if isinstance(r["details"][k]["actual"], dict) else None
                              for n, r in results.items()},
        }
    OUT.mkdir(exist_ok=True)
    write(OUT / "report.json", dict(seed=seed, inputs=docs, expected=truth, variants=results))
    write(OUT / "retry_timeline.json", timeline)
    print("runs/report.json runs/retry_timeline.json")
    if args.candidate:
        return int(results["candidate"]["blocked"])
    ok = "A5" in results["starter"]["missed"] and not results["starter"]["legacy_exit"]
    ok &= all(results[k]["missed"] and results[k]["exit"] == 0 for k in MUTATIONS)
    ok &= not results["answer"]["blocked"] and not results["trial"]["blocked"]
    print("PASS" if ok else "FAIL")
    return int(not ok)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError) as err:
        print("Invalid evaluation input:", err, file=sys.stderr)
        sys.exit(2)
