"""
Reader for ISE Belief Page XML v0.1 (src/core/schemas/ise-belief-page.schema.xsd).

Takes one page or a directory of pages and rebuilds the argument tree: each
page is a node, and each reason on it makes the reason's own page a child,
on the side it was filed. A reason whose page is not in the set becomes a
node carrying its label as its statement. The tree holds one parent per
node, so a page used as a reason on several pages keeps the first parent
read (files in name order) and the others are reported in ``extra_parents``.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd

from pipeline.parsers.base import BaseParser

SIDES = (("reasons-to-agree", "reason-to-agree", "supporting"),
         ("reasons-to-disagree", "reason-to-disagree", "weakening"))


def _number(value: str | None) -> float | None:
    try:
        return float(value) if value not in (None, "") else None
    except ValueError:
        return None


class BeliefPageParser(BaseParser):
    def __init__(self):
        self.extra_parents: list[tuple[str, str]] = []

    def read_raw(self, source: str, **kwargs) -> pd.DataFrame:
        path = Path(source)
        files = sorted(path.glob("*.xml")) if path.is_dir() else [path]
        pages = []
        for f in files:
            root = ET.parse(f).getroot()
            if root.tag != "belief":
                raise ValueError(f"{f}: root element is <{root.tag}>, not <belief>")
            pages.append(root)

        rows: dict[str, dict] = {}
        for page in pages:
            rows[page.get("id")] = {
                "belief_id": page.get("id"),
                "statement": page.get("statement", ""),
                "category": page.get("topic-category", ""),
                "subcategory": page.get("topic-subcategory", ""),
                "parent_id": None,
                "side": "supporting",
            }

        for page in pages:
            pid = page.get("id")
            reason_page: dict[str, str] = {}
            for wrapper, tag, side in SIDES:
                for r in page.findall(f"argument-trees/{wrapper}/{tag}"):
                    child_id = r.get("page") or r.get("id")
                    reason_page[r.get("id")] = child_id
                    row = rows.setdefault(child_id, {
                        "belief_id": child_id,
                        "statement": r.get("label", ""),
                        "category": "",
                        "subcategory": "",
                        "parent_id": None,
                        "side": side,
                    })
                    if row["parent_id"] is not None:
                        self.extra_parents.append((child_id, pid))
                        continue
                    row.update(parent_id=pid, side=side,
                               linkage_score=_number(r.get("linkage")),
                               importance_score=_number(r.get("importance")))

            for e in page.findall("evidence-ledger/evidence"):
                child_id = reason_page.get(e.get("bears-on"))
                if child_id and not rows[child_id].get("source_url"):
                    rows[child_id].update(source_url=e.get("source", ""), evidence_type=e.get("tier", "T3"))

        return pd.DataFrame(list(rows.values()))
