"""
ISE Belief Page XML v0.1 writer.

One document per belief (src/core/schemas/ise-belief-page.schema.xsd). Every
node in the tree gets its own page, so each reason's ``page`` link resolves
to a file in the same set. The sheet carries no values, interests,
assumptions, criteria, costs, biases, mappings or definitions, so those
sections are written as empty wrappers rather than filled with placeholders.

``score`` is left blank: the pipeline's ReasonRank is not on the belief
page's scale, and a blank score is the schema's way of saying "not computed
here". ``linkage`` and ``importance`` are the sheet's own inputs.
"""

from __future__ import annotations

import re
from xml.sax.saxutils import quoteattr

from pipeline.models.belief_node import ArgumentTree, BeliefNode

LABEL_MAX = 60
SLUG_WORDS = 8
SLUG_MAX = 60
TIERS = {"T1", "T2", "T3", "T4"}

EMPTY_SECTIONS = """\
  <values-analysis>
    <value-rankings />
    <shared-values />
    <advertised-vs-actual>
      <supporters>
        <advertised />
        <actual />
      </supporters>
      <opponents>
        <advertised />
        <actual />
      </opponents>
    </advertised-vs-actual>
  </values-analysis>
  <interests-analysis>
    <interest-rankings />
    <shared-interests />
    <conflicting-interests />
    <interest-value-linkage />
  </interests-analysis>
  <assumptions>
    <to-accept />
    <to-reject />
  </assumptions>
  <objective-criteria />
  <cost-benefit>
    <benefits />
    <costs />
  </cost-benefit>
  <resolution>
    <compromises />
    <obstacles />
  </resolution>
  <biases>
    <affecting-supporters />
    <affecting-opponents />
  </biases>
  <belief-mapping>
    <upstream />
    <downstream />
    <similar />
  </belief-mapping>
  <definitions />"""


def slugify(text: str) -> str:
    slug = ""
    for word in re.findall(r"[a-z0-9]+", text.lower())[:SLUG_WORDS]:
        if slug and len(slug) + 1 + len(word) > SLUG_MAX:
            break
        slug = f"{slug}-{word}" if slug else word[:SLUG_MAX]
    return slug or "belief"


def short_label(statement: str) -> str:
    """The reason's label. The full claim is the statement on its own page."""
    text = " ".join(statement.split())
    if len(text) <= LABEL_MAX:
        return text
    cut = text[: LABEL_MAX - 1].rsplit(" ", 1)[0]
    return f"{cut}…"


def page_ids(tree: ArgumentTree) -> dict[str, str]:
    """belief_id -> unique bel-<slug> page id, stable in tree order."""
    taken: set[str] = set()
    ids: dict[str, str] = {}
    for node in tree.nodes.values():
        base = f"bel-{slugify(node.statement)}"
        pid, n = base, 2
        while pid in taken:
            pid, n = f"{base}-{n}", n + 1
        taken.add(pid)
        ids[node.belief_id] = pid
    return ids


def _attrs(pairs: list[tuple[str, str]]) -> str:
    return "".join(f" {k}={quoteattr(v, {chr(10): '&#10;'})}" for k, v in pairs)


def _num(value: float) -> str:
    return f"{value:.4f}".rstrip("0").rstrip(".")


def render_page(node: BeliefNode, tree: ArgumentTree, ids: dict[str, str]) -> str:
    pid = ids[node.belief_id]
    slug = pid[len("bel-"):]
    children = tree.get_sorted_children(node.belief_id)

    agree: list[str] = []
    disagree: list[str] = []
    evidence: list[str] = []
    for child in children:
        prefix, bucket, tag = (
            ("rta", agree, "reason-to-agree")
            if child.side != "weakening"
            else ("rtd", disagree, "reason-to-disagree")
        )
        rid = f"{prefix}-{slug}-{len(bucket) + 1:03d}"
        bucket.append(
            f"      <{tag}"
            + _attrs([
                ("id", rid),
                ("label", short_label(child.statement)),
                ("page", ids[child.belief_id]),
                ("score", ""),
                ("linkage", _num(child.linkage_score)),
                ("importance", _num(child.importance_score)),
            ])
            + " />"
        )
        if child.source_url and child.evidence_type in TIERS:
            evidence.append(
                "    <evidence"
                + _attrs([
                    ("id", f"ev-{slug}-{len(evidence) + 1:03d}"),
                    ("tier", child.evidence_type),
                    ("source", child.source_url),
                    ("stance", "supports"),
                    ("bears-on", rid),
                    ("linkage", ""),
                    ("format", ""),
                    ("description", ""),
                ])
                + " />"
            )

    def wrap(tag: str, rows: list[str], pad: str) -> str:
        if not rows:
            return f"{pad}<{tag} />"
        return "\n".join([f"{pad}<{tag}>", *rows, f"{pad}</{tag}>"])

    root = _attrs([
        ("id", pid),
        ("statement", node.statement),
        ("topic-category", node.category or ""),
        ("topic-subcategory", node.subcategory or ""),
        ("score", ""),
    ])
    return "\n".join([
        '<?xml version="1.0" encoding="UTF-8"?>',
        f"<belief{root}>",
        "  <argument-trees>",
        wrap("reasons-to-agree", agree, "    "),
        wrap("reasons-to-disagree", disagree, "    "),
        "  </argument-trees>",
        wrap("evidence-ledger", evidence, "  "),
        EMPTY_SECTIONS,
        "</belief>",
        "",
    ])


def generate_belief_pages(tree: ArgumentTree) -> dict[str, str]:
    """Every node as its own belief page: '<page-id>.xml' -> document."""
    ids = page_ids(tree)
    return {f"{ids[n.belief_id]}.xml": render_page(n, tree, ids) for n in tree.nodes.values()}

