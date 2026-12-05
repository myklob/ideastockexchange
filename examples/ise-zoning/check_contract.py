"""Holds the three implementations of the page/edge rules to the same numbers.

The rules live in three places: this directory's `score_reference.py`, the
TypeScript engine in `src/lib/ise-pages/`, and the workbook the example came
from. `tests/unit/lib/ise-pages.test.ts` pins every page of the zoning example,
which catches the TypeScript drifting from those pinned numbers -- but the test
only reads them, so nothing noticed if the reference itself moved.

This runs the reference and compares it with what the test pins, in both
directions: a page the reference scores differently, a page it no longer has,
and a page pinned that the reference does not produce. Changing a rule means
changing the engine, the reference and the pinned numbers together, and this
fails until all three agree.

    python3 examples/ise-zoning/check_contract.py
"""
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent.parent
DATASET = HERE / "ise-zoning.json"
PINNED_IN = REPO / "tests" / "unit" / "lib" / "ise-pages.test.ts"
# Both sides carry ten decimal places, so comparing at that precision enforces
# every digit a page is pinned to, down to a typo in the last one, while float
# representation noise rounds away.
PLACES = 10

sys.path.insert(0, str(HERE))
from score_reference import Model  # noqa: E402  (needs the path above)


def reference_scores():
    """Every page of the example, as the Python reference scores it."""
    data = json.loads(DATASET.read_text())
    model = Model(data, {c["name"]: c["value"] for c in data.get("constants", [])})
    scores = {}
    for page_id in sorted(model.pages):
        result = model.evaluate(page_id)
        row = [round(result["truth"], 10), round(result["belief"], 10)]
        if result["impact"] is not None:
            row.append(round(result["impact"], 10))
        scores[int(page_id)] = row
    return scores


def pinned_scores():
    """The EXPECTED table the TypeScript test holds the engine to."""
    source = PINNED_IN.read_text()
    start = source.index("const EXPECTED")
    end = source.index("};", start)
    rows = {}
    for match in re.finditer(r"^\s*(\d+):\s*\[([^\]]+)\],", source[start:end], re.M):
        rows[int(match.group(1))] = [float(v) for v in match.group(2).split(",")]
    if not rows:
        raise SystemExit(
            f"found no pinned pages in {PINNED_IN.relative_to(REPO)} -- has the "
            "EXPECTED table been renamed or reformatted?"
        )
    return rows


def differences(reference, pinned):
    faults = []
    for page_id, expected in sorted(reference.items()):
        if page_id not in pinned:
            faults.append(f"page {page_id}: the reference scores it, the test pins nothing")
            continue
        actual = pinned[page_id]
        if len(actual) != len(expected):
            faults.append(
                f"page {page_id}: the reference gives {len(expected)} numbers, the test pins {len(actual)}"
            )
            continue
        for name, want, got in zip(("truth", "belief", "impact"), expected, actual):
            if round(want, PLACES) != round(got, PLACES):
                faults.append(f"page {page_id} {name}: reference {want:.10f}, pinned {got:.10f}")
    for page_id in sorted(set(pinned) - set(reference)):
        faults.append(f"page {page_id}: the test pins it, the reference does not produce it")
    return faults


def main():
    reference = reference_scores()
    pinned = pinned_scores()
    faults = differences(reference, pinned)
    if faults:
        print(f"the implementations disagree on {len(faults)} point(s):")
        for fault in faults:
            print(f"  {fault}")
        print(
            "\nRe-run score_reference.py and re-transcribe the EXPECTED table, or fix the\n"
            "rule that moved. The engine, the reference and the pinned numbers change together."
        )
        return 1
    print(f"the reference and the pinned numbers agree on all {len(reference)} pages")
    return 0


if __name__ == "__main__":
    sys.exit(main())
