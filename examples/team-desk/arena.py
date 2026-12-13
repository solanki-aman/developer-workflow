"""Benchmark two synthetic conflict-handling policies in an isolated temporary journal."""

import runpy
import time
from pathlib import Path
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parents[2]
api = runpy.run_path(str(root / "examples/conflict/canvas.py"))
desk = runpy.run_path(str(root / "plugins/pied-piper/skills/team-desk/scripts/desk.py"))


def edit(retry):
    row = api["initial"]()
    status, result = api["patch"](row, api["request"](7))
    if status == 412 and retry:
        api["patch"](row, api["request"](result["current_version"]))
    return row == api["initial"]()


def main():
    with TemporaryDirectory() as folder:
        log = desk["Journal"](Path(folder) / "experiment.sqlite")

        def event(kind, text, **extra):
            return log.add(dict(feature="LAB", kind=kind, text=text, **extra), "Demo")

        feature = event("feature", "Preserve a newer title")
        samples = {False: [], True: []}
        for i in range(101):
            for retry in [bool(i % 2), not bool(i % 2)]:
                started = time.perf_counter_ns()
                for _ in range(100):
                    edit(retry)
                elapsed = (time.perf_counter_ns() - started) / 1_000_000
                if i:
                    samples[retry].append(elapsed)
        for retry, label in [
            (False, "Pause on conflict"),
            (True, "Retry with the new version"),
        ]:
            branch = event("fork", label, ref=feature["id"])
            passed = edit(retry)
            assert passed != retry
            trial = event(
                "trial",
                label,
                ref=branch["id"],
                workload="100 batches of 100 simulated stale saves",
                samples=samples[retry],
                tests="Title preserved" if passed else "Title overwritten",
                complexity="2 calls" if retry else "1 call",
                reuse="Existing patch handler",
            )
            print(
                f'{label} · {trial["tests"]} · p95 {trial["p95"]:.3f} ms per 100 in-memory edits'
            )
        print(
            "This measures Python simulation time only. Choose after reviewing correctness and real workloads."
        )


if __name__ == "__main__":
    main()
