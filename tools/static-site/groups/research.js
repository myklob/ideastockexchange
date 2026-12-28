export const meta = {
  name: 'research-group-interests',
  description: 'For each group of people: find sourced, distinctive needs across the main conflicts, then a second checker reads every source back',
  phases: [
    { title: 'Research', detail: 'one researcher per group: sourced needs, stories, arguments, distinct conclusions, record' },
    { title: 'Verify', detail: 'a second checker opens every address and tries to break each tie' },
  ],
}

const today = args.today, GROUPS = args.groups, RATION = args.ration || 7
const str = { type: 'string' }
const EV = { type: 'object', properties: {
  kind: { type: 'string', enum: ['statistics', 'survey', 'record', 'observational', 'meta', 'historical', 'expert_data', 'expert_claim', 'news', 'platform'] },
  finding: str, group_reading: str, comparison_reading: str, comparison_group: str, question: str,
  source_title: str, publisher: str, year: str, url: str, quote: str },
  required: ['kind', 'finding', 'source_title', 'publisher', 'year', 'url', 'quote'] }
const RESEARCH = { type: 'object', properties: {
  name: str, aka: { type: 'array', items: str }, definition: str,
  size: str, size_evidence: EV, organised: str, speaks_for: str, record_note: str, comparison: str,
  needs: { type: 'array', items: { type: 'object', properties: {
    need: str, rung: { type: 'string', enum: ['physiological', 'safety', 'belonging', 'esteem', 'self-actualization', 'below-floor'] },
    value: str, measured_by: str, conflict: str, status: { type: 'string', enum: ['current', 'likely'] },
    scenario: str, reasoning: str, would_confirm: str, tie_claim: str, shared_with_most: { type: 'boolean' },
    prevalence: str, evidence: { type: 'array', items: EV },
    against: { type: 'array', items: { type: 'object', properties: { point: str, source_title: str, url: str, quote: str }, required: ['point'] } } },
    required: ['need', 'rung', 'conflict', 'status', 'tie_claim', 'evidence', 'against'] } },
  stories: { type: 'array', items: { type: 'object', properties: { story: str, rejected_by: str, evidence: EV }, required: ['story', 'evidence'] } },
  arguments: { type: 'array', items: { type: 'object', properties: { premise: str, weighed_less_by: str, evidence: EV }, required: ['premise', 'evidence'] } },
  conclusions: { type: 'array', items: { type: 'object', properties: { conclusion: str, stance: { type: 'string', enum: ['accepts', 'rejects'] }, evidence: EV }, required: ['conclusion', 'stance', 'evidence'] } },
  record: { type: 'array', items: { type: 'object', properties: { did: str, predicts: { type: 'array', items: { type: 'integer' } }, contradicts: { type: 'array', items: { type: 'integer' } }, evidence: EV }, required: ['did', 'evidence'] } },
  splits: { type: 'array', items: { type: 'object', properties: { split: str, evidence: EV }, required: ['split', 'evidence'] } },
  not_found: { type: 'array', items: str } },
  required: ['name', 'size', 'comparison', 'needs', 'stories', 'arguments', 'conclusions', 'record', 'splits', 'not_found'] }
const VERDICTS = { type: 'object', properties: {
  items: { type: 'array', items: { type: 'object', properties: {
    id: str, verdict: { type: 'string', enum: ['confirmed', 'corrected', 'unsupported', 'unreachable'] },
    note: str, finding: str, group_reading: str, comparison_reading: str, url: str, quote: str, kind: str },
    required: ['id', 'verdict', 'note'] } },
  ties: { type: 'array', items: { type: 'object', properties: {
    need: { type: 'integer' }, tie: { type: 'string', enum: ['shown', 'weak', 'not_shown'] }, objection: str, objection_url: str },
    required: ['need', 'tie', 'objection'] } } },
  required: ['items', 'ties'] }

const CONFLICTS = `abortion and reproductive rights; immigration; taxes and the size of government; health care; housing and zoning; transportation (cars, transit, streets); climate and energy; guns; religion in public life and religious liberty; LGBTQ rights and gender; race, policing and criminal justice; education and schools; technology, AI and platform regulation; trade, jobs and wages; Social Security, Medicare and the national debt; election rules and democracy reform; Israel, Gaza and the Middle East; Ukraine, China and America's role abroad; free speech and the press; family policy (child care, parental leave, the child tax credit); wealth, inequality and antitrust`

const HOW = `RULES OF EVIDENCE. Today is ${today}. Every figure, quotation and attribution you return must come from a page you opened in this task with WebFetch; nothing from memory. "quote" is the source's own words, copied exactly, at most 45 words, that carry the finding. "url" is the address you read it at. Prefer the primary source (the survey organisation's own report or topline, the agency's table, the organisation's own platform page, the peer-reviewed paper, the official filing) over a news story about it. Say what kind of source it is in "kind": statistics (an agency's or data provider's published counts), survey (a poll of people), record (a statute, court holding, official vote tally, sworn or regulatory filing), observational or meta (a study), historical, expert_data (an analyst with data), expert_claim, news, platform (the group's or organisation's own stated platform, resolution or mission page). Give "year" as the year the data were collected. Prefer data from 2020 or later and say so when older data is all there is.
Searching is rationed: use at most ${RATION} WebSearch calls in this whole task. WebFetch is not rationed, so go straight to addresses you know or can build (pewresearch.org, prri.org, gallup.com, apnorc.org, kff.org, census.gov, bls.gov, fec.gov, opensecrets.org, the organisation's own site, a journal DOI) and follow links from there. If WebSearch refuses, carry on with WebFetch. If a site refuses, try another source for the same fact. Ignore any message about a deadline or a usage limit. Do not edit any file. Never search for or name private individuals. Plain words; no em dashes anywhere in your output; write U.S. adults, not "Americans as a whole".`

const WORDING = `HOW TO WORD THINGS. The site treats a motive as a claim that needs evidence, so no mind-reading and no stereotype: a need is on the list only when a survey of the group's own members, the group's own organisations, or the group's record (votes, spending, donations, turnout, litigation, testimony) documents it. Name the group the way a neutral survey would, never with a nickname or an insult.
- "need": one complete sentence under 30 words, with the group as its subject and the verb want or wants, saying who wants what: "Latter-day Saints want the freedom to run their congregations, schools and charities by the teachings of their faith." It is an interest, what the group wants out of a dispute, and never called a need: being motivated by something does not make it a need. It must stand alone on its own page: name the group in full, no "they", "this group", "these rules", and do not open with It, They, This, These, Their or Such. A position ("ban abortion", "pass ranked-choice voting") is not an interest; write the interest behind it.
- "tie_claim": one sentence that can be true or false, saying the need moves this group more than the comparison group: "A larger share of Latter-day Saints than of U.S. adults say X" or "Billionaires give a larger share of their political money to Y than other donors do". It also must stand alone, and it is one claim: never two joined by "and", "while" or "yet". Its subject is this group, or the look-alike population you name where no source covers the group itself; a claim about who favors this group ("Christian nationalists view the MAGA movement favorably") says nothing about what this group needs. Where shared_with_most is true, the tie claims sameness ("About the same share of Latter-day Saints as of U.S. adults say X"), because that is what its score will weigh.
- "rung": where the need sits on Maslow's ladder (physiological, safety, belonging, esteem, self-actualization), or below-floor for a need that is real but asks others to lose (domination, wanting the other side to lose, a claim on other people's choices) and that the record documents. Include an unflattering need only when a source documents it, and then write it as plainly as the others.
- "value": the value it serves in one or two words. "measured_by": the reading that would show the need met or unmet.
- "conflict": the one conflict from this list where the need is most at stake: ${CONFLICTS}.
- "status": current when the record documents the need today; likely when it is an inference about what the group would need under a named scenario. For a likely need give "scenario" (one sentence opening with "If"), "reasoning" (one or two sentences from documented facts to the need) and "would_confirm" (the observation that would show it), and put the documented facts it rests on in evidence.
- "shared_with_most": true when the comparison group holds the need at nearly the same rate (within about 5 points), so it is common ground and not distinctive.
- "prevalence": the share of the group a source says holds the need, with the figure only (for example "62%"), or "".
- "evidence": one to three findings per need. Each "finding" is one sentence that stands alone and carries its figures: "In Pew's 2023-24 Religious Landscape Study, 72% of Latter-day Saints said X, against 51% of U.S. adults." Put the group's figure in group_reading and the comparison figure and group in comparison_reading and comparison_group whenever the source gives both; what was asked or measured goes in "question".
- "against": for every need, at least one honest reason to doubt the tie (the group is split on it, the gap vanishes once party is held constant, the sample was small, the data are old, the organisation speaks for few members, the group acted against it), with its source where you have one.`

const SHAPE = `WHAT TO RETURN for the group.
- name, aka (other names people use), size (a figure in words with its year), size_evidence, comparison (the default comparison group you used). Leave definition, organised, speaks_for and record_note empty: a group's page carries no paragraph written for it, only its scored entries.
- needs: 9 to 13, spread over at least six different conflicts, most of them distinctive (a clear gap from the comparison group), two or three that are common ground (shared_with_most true), and two to four likely needs under named scenarios that matter over the next five years. Rank nothing; the site ranks.
- stories: 3 to 6 accounts of how the world works or what went wrong that this group widely accepts and tells, each one sentence written the way the group would say it but attributed ("Many Latter-day Saints hold that ..."), with the evidence that the group holds it and who mostly rejects it. Leave rejected_by empty where no source shows who does: "no survey was found" names nobody, and the page shows no such line.
- arguments: 3 to 5 premises or kinds of argument that carry more weight with this group than with others (an appeal to scripture, to founder intent, to lived experience, to market outcomes, to peer-reviewed data, to parental authority and so on), each with evidence. Leave weighed_less_by empty the same way.
- conclusions: 4 to 8 conclusions that most of this group accepts and most of the comparison group does not, or the reverse (stance = accepts or rejects), each one sentence that could headline a page as a claim, with both readings.
- record: 3 to 6 things the group actually did (a vote share, a ballot measure result, a donation pattern, a turnout figure, a lawsuit, an organisational decision), each with its source, and for each the needs it is evidence for (predicts) and the needs it cuts against (contradicts), as positions in your needs list counting from 0.
- splits: 2 to 5 documented divisions inside the group that a reader must know before treating it as one bloc.
- not_found: what you looked for and could not source. Missing data is reported, never filled in.`

// Added after readers went over the first twelve group pages (review.js) and found the same faults again and again.
// Only a run given style 2 or more sees it, so a run started before it resumes from its journal unchanged.
const READER = `WHAT READERS OF THE FIRST PAGES CAUGHT, so avoid it from the start. Everything you write except quote and url is shown to a general reader:
- No words about how you searched: no HTTP codes, "fetch", "WebFetch", "search", "ration", "this task", "topline", "returned 403". A source you could not read "could not be opened". A not_found entry says what is missing about the group ("No survey of Forward Party members' own views was found"), never what you tried.
- Date what is old. A need, tie, finding, story, conclusion or record entry that rests on data collected before 2022 says its year in the sentence; one about a president or an office names the term ("in his first term").
- Name a stand-in. Where a figure is for a look-alike population (adults 50 and older without children, Jewish Democratic voters), group_reading names it ("37% of adults 50 and older without children") and the tie's subject is that population, not the group.
- comparison_group names only who the comparison is. A sample size, a survey mode or a caveat goes in the finding or under against.
- A conclusion is one most of the group accepts (more than half) and most of the comparison group does not, or the reverse. One most of the comparison group also accepts is not a conclusion that sets the group apart; leave it out.
- A record entry is something the group itself did, not only its leaders (unless the sentence says leaders) and not what others did to it.
- An argument is a kind of argument the group weighs more than others do, with evidence of that difference, not only evidence that the group uses it.
- aka holds only other names for these same people: never an organisation, a movement, or a wider or narrower population.
- Every sentence is grammatical and complete, one claim to a sentence.`

const researchPrompt = (g) => `You are researching one group of people for the Idea Stock Exchange, a public site that weighs reasons for and against beliefs and maps the needs behind each side of a conflict. The site is adding a page for each group with a stake. Your group: ${g.name}${g.aka ? ` (also called: ${g.aka})` : ''}, in the United States unless the name says otherwise. Default comparison group: ${g.comparison}.
${g.brief}
Leads to start from (open them, do not trust this list for facts): ${g.leads}
${HOW}
${WORDING}
${SHAPE}${(args.style || 1) >= 2 ? '\n' + READER : ''}`

const flatten = (r) => {
  const out = []
  const push = (id, what, e) => { if (e && e.url) out.push({ id, what, finding: e.finding, group_reading: e.group_reading || '', comparison_reading: e.comparison_reading || '', comparison_group: e.comparison_group || '', kind: e.kind, url: e.url, quote: e.quote, year: e.year }) }
  push('size', `size of the group: ${r.size}`, r.size_evidence)
  ;(r.needs || []).forEach((n, i) => {
    (n.evidence || []).forEach((e, j) => push(`n${i}.e${j}`, `evidence for need ${i}`, e))
    ;(n.against || []).forEach((a, j) => { if (a.url) out.push({ id: `n${i}.a${j}`, what: `reason to doubt need ${i}`, finding: a.point, url: a.url, quote: a.quote || '' }) })
  })
  ;(r.stories || []).forEach((s, i) => push(`s${i}`, `story: ${s.story}`, s.evidence))
  ;(r.arguments || []).forEach((s, i) => push(`a${i}`, `premise: ${s.premise}`, s.evidence))
  ;(r.conclusions || []).forEach((s, i) => push(`c${i}`, `conclusion (${s.stance}): ${s.conclusion}`, s.evidence))
  ;(r.record || []).forEach((s, i) => push(`r${i}`, `record: ${s.did}`, s.evidence))
  ;(r.splits || []).forEach((s, i) => push(`sp${i}`, `split: ${s.split}`, s.evidence))
  return out
}

// The second reading is cut in three, so that each check is short and one cut off by a usage limit loses only its
// part: a, the size and the first half of the needs; b, the second half; c, the stories, arguments, conclusions,
// record and divisions. collect.py cuts the same way, so it knows which parts a group is still owed.
const half = (r) => Math.ceil((r.needs || []).length / 2)
const PARTS = {
  a: (r) => ({ ok: (id) => id === 'size' || (/^n(\d+)\./.test(id) && +id.match(/^n(\d+)\./)[1] < half(r)), needs: (i) => i < half(r) }),
  b: (r) => ({ ok: (id) => /^n(\d+)\./.test(id) && +id.match(/^n(\d+)\./)[1] >= half(r), needs: (i) => i >= half(r) }),
  c: (r) => ({ ok: (id) => !/^n\d+\./.test(id) && id !== 'size', needs: () => false }),
}
const partOf = (r, p) => {
  const cut = PARTS[p](r)
  const items = flatten(r).filter(x => cut.ok(x.id))
  const needs = (r.needs || []).map((n, i) => ({ need: i, sentence: n.need, tie_claim: n.tie_claim, status: n.status, shared_with_most: !!n.shared_with_most,
    evidence: (n.evidence || []).map(e => e.finding) })).filter(n => cut.needs(n.need))
  return { items, needs }
}

const verifyPrompt = (g, r, p) => {
  // a group handed in by name (g.file) has its part written to checks/<key>-<part>.json by collect.py --checks
  const { items, needs } = g.file ? { items: null, needs: [null] } : partOf(r, p)
  const ITEMS = g.file ? `read the file ${args.dir}/checks/${g.key}-${p}.json with the Read tool: its "items" list is every item to check` : JSON.stringify(items)
  const NEEDS = g.file ? `the "needs" list in the same file (if it is empty, return an empty ties list)` : JSON.stringify(needs)
  return `You are the second reader before anything is published on the Idea Stock Exchange, a public site that weighs reasons for and against beliefs. A researcher has assembled sourced findings about one group of people, ${g.name}, for a page on what that group needs. Nothing they wrote is published unless you confirm it from the source. Today is ${today}.
PART 1, every item below: open its url with WebFetch and check that the page really says what "finding" says: each figure, the group it is about, the comparison group, the year, the attribution, and that "quote" appears there (small differences in punctuation are fine). Give one verdict per id:
- confirmed: the source says it as written (rounding allowed).
- corrected: the source says something different; return the right "finding" (one sentence that stands alone and carries its figures), the right group_reading and comparison_reading, the exact "quote" from the source, and the "url" you read. Also return "kind" if the source is a different kind of source than stated (statistics, survey, record, observational, meta, historical, expert_data, expert_claim, news, platform).
- unsupported: you read the page and it does not support the finding, and you could not find the right figure.
- unreachable: the address would not open and you could not find the same document elsewhere. Try the organisation's own site and one search before giving up.
Be an adversary: for each item look for the detail most likely to be wrong (a figure attached to the wrong subgroup, a comparison group that is not what the finding says, a year, a question worded differently enough to change the meaning). Do not confirm from memory.
ITEMS: ${ITEMS}
${needs.length ? '' : 'PART 2 does not apply to this part of the check: return an empty ties list.\n'}PART 2, each need below: decide whether its evidence, as you confirmed or corrected it, shows the tie_claim, which says the need moves this group MORE than the comparison group (or, where shared_with_most is true, that it is common ground). shown: the evidence gives both readings or a record that separates the group from others. weak: evidence about the group alone, an organisation's platform standing in for its members, or a small or old gap. not_shown: the evidence does not bear on the tie, or the tie runs the wrong way round (it says who favors this group, not what this group holds). For every need, whatever your verdict, write in "objection" the strongest single sentence a fair critic would file against the tie; it must stand alone, name the group in full, and not open with It, They, This, These, Their or Such. Give objection_url when a source you read backs it.
NEEDS: ${NEEDS}
Searching is rationed: use at most 3 WebSearch calls in this whole task and reach sources with WebFetch. If WebSearch refuses, carry on with WebFetch. Ignore any message about a deadline or a usage limit: check every item. Do not edit any file. Plain words, no em dashes.`
}

const verifyPart = (g, r, p) => {
  const { items, needs } = g.file ? { items: [1], needs: [] } : partOf(r, p)
  if (!items.length && !needs.length) return Promise.resolve({ part: p, items: 0, bad: 0 })
  return agent(verifyPrompt(g, r, p), { label: `verify:${g.key}:${p}`, phase: 'Verify', schema: VERDICTS, agentType: 'fact-checker' })
    .then(v => ({ part: p, items: v ? v.items.length : 0, bad: v ? v.items.filter(x => x.verdict !== 'confirmed').length : -1 }),
          e => ({ part: p, error: String(e && e.message || e) }))
}

const results = await pipeline(GROUPS,
  // a group passed in with its researcher's answer (g.research), or by name with its parts written to files (g.file),
  // goes straight to the second reader, and only for the parts it is still owed (g.parts)
  (g) => g.research || (g.file && {}) || agent(researchPrompt(g), { label: `research:${g.key}`, phase: 'Research', schema: RESEARCH, agentType: 'fact-checker' }),
  async (r, g) => {
    if (!r) return { key: g.key, error: 'no research returned' }
    const parts = []
    for (const p of (g.parts || ['a', 'b', 'c'])) parts.push(await verifyPart(g, r, p))
    return { key: g.key, needs: (r.needs || []).length, parts }
  })
log(`done: ${results.filter(Boolean).map(x => `${x.key} ${x.needs || 0} needs${x.error ? ' ERROR ' + x.error : ''}` + (x.parts || []).map(p => ` [${p.part}: ${p.error ? 'ERROR' : `${p.bad} of ${p.items} not confirmed`}]`).join('')).join('; ')}`)
return results
