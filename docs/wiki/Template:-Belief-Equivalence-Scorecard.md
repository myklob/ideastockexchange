# Template: Belief Equivalence Scorecard

> Generated from [`templates/belief-equivalence-scorecard-template.html`](https://github.com/myklob/ideastockexchange/blob/master/templates/belief-equivalence-scorecard-template.html) by `tools/wiki_templates.py`. The HTML file is the template; edit it, not this page. CI regenerates this page and refuses a copy that has drifted.

**Kind:** Special analysis  
**Purpose:** Two wordings of what may be one claim: the equivalence arguments, the check table, hidden assumptions and bias risks, definitions. The page whose truth score decides whether two pages merge.  
**Rendered by:** tools/static-site/similarity.py (the computed duplicate detector that proposes pairs); render_site.py equivalents and EQUIV_MERGE  

**Currency rules.** `tools/check_templates.py` refuses a template that uses the retired column names Argument Score or Evidence Score (the current names are Truth, Importance and Linkage), an em dash, an empty anchor, or an address that looks like an email; a topic template must carry the four magnitude bands Modest, Moderate, Strong and Total and treat engagement as a section, not a continuum. CI runs it on every change under `templates/`, and `tools/wiki_templates.py --check` refuses a wiki copy that differs from the HTML.

Square-bracketed text is a placeholder for the author to fill; a token with underscores, such as [Truth_Score], is a slot the software fills. A score cell is blank until a real page stands behind it. Each table on the built site carries a form that files a row in it; a form cannot be submitted from a wiki page, so the forms are left out here.

---
> **Builder notes**
>
> ===== ISE BELIEF EQUIVALENCE PAGE TEMPLATE (October 2026: brought to the page the static site builds) =====
> Whether two beliefs make the same claim is itself a claim, so it gets a page and is argued like any other:
> reasons to agree that X and Y are the same claim, reasons to disagree, and a score computed from them by the
> same row rule as every page (sign x (2 x Truth - 1) x Confidence x Linkage x Importance x Uniqueness), starting
> at 0.50. Reasons here are about whether the two claims have the same truth conditions, never about whether
> either is true. The verdict reads four bands (decided 2026-12-05): 0.90 or more, merge candidate; 0.75 to 0.90,
> merge with a note naming the difference; 0.50 to 0.75, overlapping, both pages stay and each names the difference;
> below 0.50, distinct claims, cross-linked.
>
> SECTION ORDER (built site):
>   Header (the question as the title, the equivalence score on the heading line; the line under it reads only
>      "Votes never move a score.", and the pages that read the score are listed under Where This Page Is Used)
>   The two beliefs (Belief X and Belief Y, each label linked to its page, with its truth score; their words are
>      in the title, so the card does not repeat them)
>   1. Equivalence Arguments (two stacked tables, # / Reason (pattern), its Truth / Confidence / Linkage /
>      Importance / Uniqueness / Score on a line under it; a totals line; a Pattern note under it)
>   2. Check Table (exact X, exact Y, what separates them (typed), the computed score, the verdict on the four
>      bands, the scorecard rule printed for comparison and not used, how alike the two wordings read by spelling
>      with the reversed-word and swapped-word flags (moves no score), the wording that stands in for each at 0.90
>      or more, the bottom line (typed))
>   3. Hidden assumptions and bias risks (when either has rows: required for the two to be the same / to
>      differ; biases toward merging / splitting). With no row in any of the four, the part is named under
>      Not filled in yet with the forms for its first rows, never dropped.
>   4. Where the Two Sit Among the Other Pages (Layer / Belief X / Belief Y / Shared for the pages that read
>      each, the pages each reads and the findings each cites; then Shared / Only on X / Only on Y for their
>      reasons and findings). Counted from the tables; moves no score.
>   5. Definitions, Where This Page Is Used, Scoring Engine, Contribute
> The per-page JSON carries x, y (the two page keys), verdict, and scorecard_rule (its value, null while any
> input is missing, and the inputs not filled in) beside the score.
>
> The seventeen-step weighted scorecard further down is a SOFTWARE DESIGN, kept for reference. Its verdict bands
> (90 / 75 / 50) are the site's bands. Its final rule, 0.40 x synonym + 0.40 x overlap + 0.20 x argument balance
> minus penalties, is printed in the check table beside the argued score so the two can be compared on real pages,
> and nothing reads it (the owner's direction: publish a rule beside the current one, never replace it unseen). It
> is computed only from inputs the tables hold: the balance is the page's agree share of argued weight, and
> synonym agreement, overlap (0.25 / 0.35 / 0.20 / 0.20 over subject, predicate, context and mechanism) and the
> penalties have no input yet, so the row reads "inputs not filled in". The network readout is not used as the
> overlap: it counts shared pages, which is the scorecard's Steps 11 and 14, not its overlap of meaning.

The belief: [X] makes the same claim as: [Y] [Equivalence_Score]

| Belief X (the label links to X’s own page) | Truth [X_Truth] |
|---|---|
| Belief Y (the label links to Y’s own page) | Truth [Y_Truth] |

# ⚖️ Equivalence Arguments

One page per belief. Reasons here are about whether the two claims have the same truth conditions, never about whether either is true. Each reason is a claim with its own page, scored by the same row rule as every page, so a reason nobody has argued reads exactly 0. The rows below are starter patterns; rows enter and rank by their own scores. Each reason’s factors sit on a line under it, in the order the row rule multiplies them, with its Score at the end; each is blank until computed.

### ✅ Reasons to agree that X and Y are the same claim

| # | Reason (pattern) |
|---|---|
| 1 | Same truth conditions: in any world where X holds, Y holds, and the other way round: [show it].<br>Truth · Confidence · Linkage · Importance · Uniqueness · Score |
| 2 | Same evidence settles both: no finding could support one and weaken the other: [name the evidence both turn on].<br>Truth · Confidence · Linkage · Importance · Uniqueness · Score |
| 3 | Interchangeable in arguments: swapping one for the other changes no argument tree: [show an argument that reads the same with either].<br>Truth · Confidence · Linkage · Importance · Uniqueness · Score |
| 4 | Same scope: same people, place and time: [show the match].<br>Truth · Confidence · Linkage · Importance · Uniqueness · Score |

### ❌ Reasons to disagree (X and Y differ)

| # | Reason (pattern) |
|---|---|
| 1 | Different scope: X and Y cover different people, places, times or assets: [name the difference].<br>Truth · Confidence · Linkage · Importance · Uniqueness · Score |
| 2 | Different mechanism: X and Y claim the same result by different routes, so different evidence settles each: [name the routes].<br>Truth · Confidence · Linkage · Importance · Uniqueness · Score |
| 3 | One-way implication: X implies Y but Y does not imply X: [show the case that separates them].<br>Truth · Confidence · Linkage · Importance · Uniqueness · Score |
| 4 | Different magnitude: X and Y differ in how much they claim, so an objection that sinks one leaves the other standing: [name it].<br>Truth · Confidence · Linkage · Importance · Uniqueness · Score |
| 5 | Different evidence: a finding would settle one and leave the other open: [name the finding].<br>Truth · Confidence · Linkage · Importance · Uniqueness · Score |
| 6 | Different assumptions: one rests on a premise the other does not need: [name the premise].<br>Truth · Confidence · Linkage · Importance · Uniqueness · Score |
| 7 | Different policy implication: holding one calls for a different action than holding the other: [name the two actions].<br>Truth · Confidence · Linkage · Importance · Uniqueness · Score |

Total agree [Agree_Total] · total disagree [Disagree_Total] · equivalence score [Equivalence_Score]. The score is this page’s truth: the agree share of the scored weight, shrunk toward the 0.50 starting point by weight k. Pattern: Same truth conditions: any world where one holds, the other holds. Same evidence settles both: no finding could split them. Interchangeable in arguments: swapping them changes no argument tree. Same scope: same people, place, time. Different scope, mechanism or magnitude: a nameable difference. One-way implication: X implies Y but not back. Different evidence: a finding would settle one and leave the other open. Different assumptions: one rests on a premise the other does not need. Different policy implication: holding one calls for a different action than holding the other.

# ✅ Check Table

| Step | Question | Answer for this pair |
|---|---|---|
| 1 | Exact wording of X, read from its page | [Verbatim. No paraphrase.] |
| 2 | Exact wording of Y, read from its page | [Verbatim. No paraphrase.] |
| 3 | What separates them, in one sentence (typed) | [The single difference that would make a reader keep both pages, or "nothing".] |
| 4 | Computed equivalence score | [Score], read from the two tables above, never typed |
| 5 | Verdict | [Merge candidate: the arguments should live on one page (0.90 or more) / Merge with a note naming the difference (0.75 to 0.90) / Overlapping: keep both pages and name the difference on each (0.50 to 0.75) / Distinct claims: keep both and cross-link (below 0.50)] |
| 6 | Scorecard rule, printed for comparison and not used: 0.40 x synonym + 0.40 x overlap + 0.20 x balance, minus penalties | [The rule's value when every input is in the tables; until then "inputs not filled in", naming the missing inputs and the argument balance when anything is argued here] |
| 7 | How alike the two wordings read (spelling, not meaning) | [0.00 to 1.00, the measure the possible-duplicate list uses, with a flag when one says the opposite of the other or swaps one word for another. Moves no score.] |
| 8 | Wording that stands in (0.90 or more) | [For X and for Y, the shortest wording whose equivalence scores 0.90 or more, or its own wording when none does.] |
| 9 | Bottom line, typed by the author after the tables above | [Optional. One sentence. Where every row on the page scores 0, the page says so beside it.] |

The merge line is 0.90. At or above it the two pages are one claim: the shorter wording may stand in for the other where space is short, and the pages are merge candidates. From 0.75 to 0.90 they may merge with a note naming the difference. From 0.50 to 0.75 both pages stay and each names the difference. Below 0.50 they are distinct claims, cross-linked. A verdict is advice; nothing is merged or deleted. Only the one-sentence bridge and the bottom line are typed; everything else is read from the pages it names.

## Hidden Assumptions and Bias Risks

| Required for the two claims to be the same | Score | Required for them to differ | Score |
|---|---|---|---|
|   |   |   |   |

| Biases toward merging | Score | Biases toward splitting | Score |
|---|---|---|---|
|   |   |   |   |

## Where the Two Sit Among the Other Pages

Counted from the tables: two claims that are read by the same pages, read the same pages and cite the same findings behave as one claim. Shown, not counted: none of it moves a score.

| Layer | Belief X | Belief Y | Shared |
|---|---|---|---|
| Pages that read it | [N] | [N] | [XX%, or "nothing listed"] |
| Pages it reads | [N] | [N] | [XX%, or "nothing listed"] |
| Findings it cites | [N] | [N] | [XX%, or "nothing listed"] |

| Shared | Only on X | Only on Y |
|---|---|---|
| [Reasons and findings both pages carry, each linked] | [Only on X] | [Only on Y] |

## Definitions

Equivalence score: this page’s truth score. The Similar Beliefs table on X’s page shows it as Equivalence. Near 1 marks a merge candidate, not a new page.

---

Software design: the seventeen-step equivalence scorecard

A proposed procedure for comparing two beliefs to decide whether they should be merged, linked, or kept separate. It is a design for the ISE software and is not run by the built site: none of the weights, bands or verdicts below feeds a published number. The argued page above is what the site builds.

Index

!

# ⚖️ Step 1: Raw Beliefs Under Comparison

| Label | Raw Belief Statement | Source Page |
|---|---|---|
| Belief X |   |   |
| Belief Y |   |   |

# ⚡ Step 2: Fast Path Collapse Test

*If both beliefs are word-for-word identical after lowercasing and punctuation stripping, skip to Verdict = MERGE.*

| Check | Result | Auto-Merge? |
|---|---|---|
| Exact match after normalization (lowercase, strip punctuation) |   |   |
| Fast path passed? |   |   |

# 📝 Step 3: Normalized Core Claims

*Strip hedging, filler, and scope qualifiers. Extract the minimal logical core.*

| Label | Normalized Statement | Normalization Notes |
|---|---|---|
| Belief X |   |   |
| Belief Y |   |   |

Normalization Argument Battle:

| ✅ Normalization is correct because… | ❌ Normalization is wrong because… | Score |
|---|---|---|
|   |   |   |

# 🗺️ Step 4: Semantic Transformation Map

*Map each element of Belief X to the corresponding element of Belief Y.*

| Belief X Element | Belief Y Element | Relationship | Notes |
|---|---|---|---|
|   |   | identical / synonym / antonym / different |   |
|   |   |   |   |
|   |   |   |   |

# 🔤 Step 5: Synonym Convergence Score

*Formula: average agreement rate across all synonym claims.*

| Term X | Term Y | Merriam-Webster | Oxford | WordNet | Embedding Model | Agreement Rate |
|---|---|---|---|---|---|---|
|   |   | ✓ / ✗ | ✓ / ✗ | ✓ / ✗ | ✓ / ✗ | / 4 |
|   |   |   |   |   |   | / 4 |

| Synonym Convergence Score | % |
|---|---|

# 💪 Step 6: Strength Delta

*Measures how much the two beliefs differ in certainty, scope, and causal force.*

| Dimension | Belief X | Belief Y | Delta (0–1) |
|---|---|---|---|
| Certainty (absolute vs. probable) |   |   |   |
| Scope (universal vs. local) |   |   |   |
| Causal Force (necessary vs. contributing) |   |   |   |
| Overall Strength Delta: |   |   |   |

# 🏗️ Step 7: Structural Relationship Classification

| Classification | Description |
|---|---|
| ☐ Same claim | Identical or synonym-level semantic content |
| ☐ Same topic, different claim | Same subject domain but distinct logical assertions |
| ☐ Subset / superset | One belief is a narrower or broader version of the other |
| ☐ Different topic | No meaningful semantic overlap |

Selected Classification:

Structural Argument Battle:

| ✅ Classification is correct because… | ❌ Classification is wrong because… | Score |
|---|---|---|
|   |   |   |

# 📊 Step 8: Overlap Score

*Formula: (Subject × 0.25) + (Predicate × 0.35) + (Context × 0.20) + (Mechanism × 0.20)*

| Dimension | Belief X | Belief Y | Overlap (0–1) |
|---|---|---|---|
| Subject (who or what) × 0.25 |   |   |   |
| Predicate (what is claimed) × 0.35 |   |   |   |
| Context (conditions) × 0.20 |   |   |   |
| Mechanism (causal path) × 0.20 |   |   |   |
| Weighted Overlap Score: |   |   | % |

# 🚫 Step 9: Non-Equivalence Triggers

*Any checked trigger applies a penalty to the final score.*

| Trigger | Present? (✓/✗) | Penalty Applied |
|---|---|---|
| Different causal chains (same conclusion, opposite mechanisms) |   |   |
| Different supporting evidence (no shared citations) |   |   |
| Different foundational assumptions |   |   |
| Different policy implications |   |   |
| Total Penalty: |   |   |

Trigger Argument Battle:

| ✅ Triggers correctly identified because… | ❌ Triggers incorrectly flagged because… | Score |
|---|---|---|
|   |   |   |

# ⚔️ Step 10: Argument Battle: Is This Equivalence Real?

| ✅ Pro-Equivalence Arguments | Truth | Linkage | Importance | Contribution |
|---|---|---|---|---|
|   |   |   |   |   |
|   |   |   |   |   |
| Pro-Equivalence Score: |   |   |   |   |

| ❌ Anti-Equivalence Arguments | Truth | Linkage | Importance | Contribution |
|---|---|---|---|---|
|   |   |   |   |   |
|   |   |   |   |   |
| Anti-Equivalence Score: |   |   |   |   |

| Argument Balance (Pro / (Pro + Anti)): | % |
|---|---|

# 📋 Step 11: Shared vs. Distinct Evidence and Arguments

| Shared Evidence / Arguments | Unique to Belief X | Unique to Belief Y |
|---|---|---|
| 1.<br>2.<br>3. | 1.<br>2. | 1.<br>2. |

| Evidence / Argument Overlap Rate: | % |
|---|---|

# 🧮 Step 12: Final Equivalence Score

*Equivalence = (0.40 × Synonym Score) + (0.40 × Overlap Score) + (0.20 × Argument Balance) − Penalties*

| Component | Weight | Score (0–1) | Weighted |
|---|---|---|---|
| Synonym Convergence Score (Step 5) | 0.40 |   |   |
| Overlap Score (Step 8) | 0.40 |   |   |
| Argument Balance (Step 10) | 0.20 |   |   |
| Network Position Adjustment (Step 14) | ± |   |   |
| Non-Equivalence Penalties (Step 9) | − |   |   |
| Final Equivalence Score: |   |   | % |

# 🏁 Step 13: Verdict and Action

| Score Range | Verdict | Action |
|---|---|---|
| 90–100% | 🔴 MERGE | Redirect one page to the other; combine all arguments |
| 75–89% | 🟠 MERGE with note | Merge with a footnote explaining the phrasing difference |
| 50–74% | 🟡 LINK only | Add a "similar belief" link; keep both pages separate |
| < 50% | 🟢 SEPARATE | No action needed; beliefs are distinct |

| Final Verdict: |   | Canonical Page (if merge): |   | Linkage Score: |
|---|---|---|---|---|

Verdict Argument Battle:

| ✅ Verdict is correct because… | ❌ Verdict is wrong because… | Score |
|---|---|---|
|   |   |   |

# 🕸️ Step 14: Network Position Adjustment

*Beliefs that share the same upstream beliefs, downstream beliefs, or evidence cluster are more likely equivalent.*

| Network Layer | Belief X Items | Belief Y Items | Overlap % | Same Cluster? |
|---|---|---|---|---|
| Upstream (parent beliefs) |   |   |   |   |
| Downstream (child beliefs) |   |   |   |   |
| Evidence (shared citations) |   |   |   |   |
| Network Position Adjustment: |   |   | % |   |

# 📜 Step 15: Audit Trail

| Analyst Type: | human / ai / hybrid | Analyst ID: |   |
|---|---|---|---|
| Confidence: | high / medium / low | Review Date: |   |
| Reviewed By: |   | Trigger Reason: |   |
| Revised From: |   | Revision Notes: |   |

# 🔗 Step 16: Related Pages

| Page Type | Link / Title |
|---|---|
| Belief X Source Page |   |
| Belief Y Source Page |   |
| Canonical Page (if merged) |   |
| Related Equivalence Analyses |   |

# 💻 Step 17: Machine-Readable Output

*JSON schema for programmatic import/export of this equivalence analysis.*

{ "schema_version": "1.0", "analysis_type": "belief_equivalence", "slug": "", "beliefs": { "x": { "raw": "", "normalized": "", "source": "" }, "y": { "raw": "", "normalized": "", "source": "" } }, "fast_path": { "passed": false, "auto_merge": false }, "synonym_convergence_score": 0, "strength_delta": { "certainty": { "x": "", "y": "", "delta": 0 }, "scope": { "x": "", "y": "", "delta": 0 }, "force": { "x": "", "y": "", "delta": 0 }, "overall": 0 }, "structural_relationship": "same_topic_different_claim", "overlap_score": { "subject": 0, "predicate": 0, "context": 0, "mechanism": 0, "weighted": 0 }, "non_equivalence_penalties": { "different_causal": 0, "different_evidence": 0, "different_assumptions": 0, "different_policy": 0, "total": 0 }, "argument_battle": { "pro_score": 0, "anti_score": 0, "balance": 0 }, "evidence_argument_overlap_rate": 0, "network_adjustment": 0, "final_equivalence_score": 0, "verdict": "separate", "canonical_page": null, "linkage_score": 0, "audit": { "analyst_type": "human", "analyst_id": null, "confidence": "medium", "reviewed_by": null, "review_date": null, "trigger_reason": null } }

[View the full codebase and technical documentation on GitHub](https://github.com/myklob/ideastockexchange).
