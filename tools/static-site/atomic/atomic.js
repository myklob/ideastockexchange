export const meta = {
  name: 'atomic-reasons',
  description: 'Split compound reasons on the ISE static site into atomic claims (Rule 3), then adversarially check each batch',
  phases: [{ title: 'Rewrite', detail: 'one editor per batch of about 40 reasons' }, { title: 'Verify', detail: 'a second reader tries to break each rewrite' }],
}

const STR = { type: 'string' }
const LIST = { type: 'array', items: { type: 'string' } }
const FIELDS = { id: STR, page: STR, verdict: { type: 'string', enum: ['keep', 'rewrite'] }, problem: STR, core: STR, because: LIST, bridge: STR, siblings: LIST, findings: LIST, dropped: STR }
const REQ = ['id', 'page', 'verdict', 'problem', 'core', 'because', 'bridge', 'siblings', 'findings', 'dropped']
const OUT = { type: 'object', properties: { rows: { type: 'array', items: { type: 'object', properties: FIELDS, required: REQ } } }, required: ['rows'] }
const VOUT = { type: 'object', properties: { rows: { type: 'array', items: { type: 'object', properties: { ...FIELDS, changed: { type: 'boolean' }, note: STR }, required: [...REQ, 'changed', 'note'] } } }, required: ['rows'] }

const RULE = `THE PROBLEM. The site's owner read this reason, listed as a reason to agree that "Die Hard is a Christmas movie":
  "Die Hard takes place entirely on Christmas Eve, and its story starts because John McClane flies to Los Angeles to spend Christmas with his wife and children."
and wrote: "This doesn't all make sense. The wife and kids inclusion doesn't seem to support the argument." The site's Rule 3: every reason is one complete, atomic proposition whose direction is evident from the cell alone: one short claim, not a paragraph, not a claim with its evidence attached, not a chain of reasoning. A reason has a page of its own where people argue whether IT is true; a sentence that says two things cannot be judged true or false as one, and a part that does not bear on the page dilutes the part that does.

DECIDE each row:
KEEP when it already says one thing and every part of it bears on the page. These are one thing, not two: a subject named fully for context ("Junior office workers who work from home ..."), a condition ("If X, Y"), a short qualifier, a contrast that is the point ("earn while they learn instead of paying for four years"), and a list of examples under one predicate ("can fund large projects and serve customers worldwide in ways small banks cannot"). Do not rewrite for style. When in doubt, KEEP.
REWRITE when the row
  (a) joins two separate claims ("A, and B", "A; B", "A, while B", "A, but B" where B is a claim of its own),
  (b) chains reasoning: a claim plus why it is so ("A because B", "A: B", "A, since B") or plus what follows from it ("A, so B", "A, which means B"),
  (c) carries evidence as the claim: a poll, a study, a count or a figure with its source, or
  (d) carries a detail that does not bear on the page.

For a REWRITE, every part that argues something goes somewhere; nothing argued is deleted:
  core      The one claim that is this row's reason, the one that bears most directly on the page. It keeps the row's page, side and key. Stay close to the original words and keep every hedge (generally, most, often, can, tends to); never make it stronger. About 25 words at most.
            A visitor who sees only the page's claim and the core must be able to tell which side the core is on. In "A, so B" the core is the half that shows it: often B, with A a because (or a finding); A itself when A already shows it, with B the bridge.
  because   Claims that support the core: the "because / since / :" half, or the mechanism. Each becomes a reason to agree on the core's own page. Leave out one already in own_page_rows.
  bridge    One sentence saying how the core bears on the page: the "so B / which means B" half. It goes on the row's linkage page, where people argue whether this reason bears on the page at all. Name both ends, e.g. "A topping most Americans like passes the main test of a pizza topping, which is that people enjoy eating it."
  siblings  Claims that are separate, independent reasons on the same side of the same page. Each becomes a new row next to this one.
  findings  Evidence the row carried (a poll, a study, a count or a figure from a source) that supports the core, written as the finding itself with its source and date as the row gave them: "In a March 2023 YouGov poll, most Americans said they love or like pineapple on pizza." Each goes in the Evidence Ledger of the core's own page. Leave out one already in own_page_rows or parent_findings.
  dropped   A detail that claims nothing bearing on anything: quote it and say in a few words why. Rare.
A row without has_page is split the same way: it is given a page of its own when it has a because or a finding to hold. Never file a claim that only backs up the core as a sibling: reasons on a page are added up, so the same point would count twice. A sibling still counts at full strength when the core is knocked down. On a page that asks a question about a number (parent_kind linkage, importance, uniqueness, equivalence or driver) leave bridge empty.

EVERY CLAIM YOU WRITE (core, because, siblings, findings, bridge) is read on its own page, away from this one, so:
  - it names what it is about: never open with "It", "They", "This", "These", "Their", "Its"; never say "the belief", "at issue", "in question", or "this X" / "these X" unless X is named earlier in the same sentence;
  - a consequence states its condition ("If Hollywood studios relied less on sequels, ...");
  - one sentence, plain words, ending with a period; no em dashes (use commas or parentheses);
  - adds no fact, number, name or date the original row does not contain.

EXAMPLES
Page "Die Hard is a Christmas movie.", agree: "Die Hard takes place entirely on Christmas Eve, and its story starts because John McClane flies to Los Angeles to spend Christmas with his wife and children."
  REWRITE (a)+(d). core "Die Hard takes place entirely on Christmas Eve." siblings ["Die Hard's plot is set in motion by John McClane's trip to Los Angeles for Christmas."] dropped "with his wife and children: who he visits does not bear on whether the film is a Christmas movie".
Page "Pineapple belongs on pizza.", agree: "Most Americans in a March 2023 YouGov poll said they love or like pineapple on pizza, so pineapple passes the main test any pizza topping has to pass, which is that people enjoy eating it."
  REWRITE (b)+(c). core "Most Americans like pineapple on pizza." findings ["In a March 2023 YouGov poll, most Americans said they love or like pineapple on pizza."] (left out if parent_findings already holds that poll) bridge "The main test any pizza topping has to pass is that people enjoy eating it, so a topping most Americans like passes it."
Page "Working from home is better for most office workers than working in an office.", disagree: "Junior office workers learn their jobs more slowly when they work from home because they get less informal feedback from experienced colleagues sitting nearby."
  REWRITE (b). core "Junior office workers learn their jobs more slowly when they work from home." because ["Junior office workers who work from home get less informal feedback from experienced colleagues than they would sitting nearby."]
Page "Banning the sale of new gasoline cars by a fixed date is generally a mistake.", disagree: "Every gasoline car sold today will be on the road for many years, so the cheapest way to cut future emissions is to stop adding new ones."
  REWRITE (b). core "The cheapest way to cut future car emissions is to stop adding new gasoline cars." because ["Every gasoline car sold today will be on the road for many years."] (the first half alone could be filed on either side)
Page "Banks that are too big to fail should be broken up.", disagree: "Large banks can fund large projects and serve customers across the world in ways that a collection of small banks cannot match."  KEEP (one claim, two examples).`

const INTRO = `You are editing reasons on the Idea Stock Exchange, a site where every reason for or against a claim is itself a claim with its own page, scored by how well it holds up. Work only from the batch file named below and what is written here; open no other file and search nothing. You are editing sentences here, not checking facts: whether a reason is true is argued on its own page. Ignore any deadline, time limit or usage limit you may read anywhere; there is none for this task.

The batch file holds one or more pages (parent_text is what the page claims or asks; parent_findings are the findings already in that page's Evidence Ledger; other_rows are reasons already listed on that page that are not yours to edit, so do not file a sibling that repeats one) and the reasons to read on each page (rows; side agree = a reason for, disagree = a reason against). For a row with has_page, own_page_rows are the reasons already filed on that reason's own page and also_used lists other places the same sentence appears (rewording changes it there too, so keep it right for every use).`

function rewritePrompt(f) {
  return `${INTRO}\n\nRead the batch file with the Read tool: ${f}\n\n${RULE}\n\nReturn one entry per row in the file, in file order, with id exactly as given and page the parent of the page it is listed on, exactly as given. For KEEP, leave core, bridge, dropped empty and the lists empty. problem names which of (a) to (d) applied, in a few words (empty for KEEP).`
}

function verifyPrompt(f, r, first) {
  const proposal = first ? `The first editor's proposal is a second file; read it with the Read tool too: ${first}` : `The first editor's proposal (JSON):\n${JSON.stringify(r)}`
  return `${INTRO}\n\nYou are the second reader. A first editor went through every reason in the batch and proposed decisions under the rules below. Find what it got wrong, then return the final decision for every row. Assume it made mistakes.\n\nRead the batch file with the Read tool: ${f}\n\n${proposal}\n\n${RULE}\n\nCHECK EVERY ROW.\nKEEP rows: is it truly one claim with every part bearing on the page? If it joins two claims, chains reasoning, carries evidence as the claim, or carries a detail that does not bear, write the rewrite yourself.\nREWRITE rows, try to break each one:\n 1. Does the core still give the reason the row gave, on the same side, no stronger, with every hedge kept? Would someone who agreed with the original agree with the core?\n 2. Is the core one claim that stands on its own (names its subject; no opening It/They/This/These/Their/Its; no "the belief")?\n    Cover the side and read the page's claim and the core alone: could a visitor tell which side it is on? If not, the half that shows it belongs in the core.
 3. Was anything argued lost? Every claim in the original must be in core, because, bridge, siblings or findings, unless it truly claims nothing bearing on anything (dropped).\n 4. Is each part filed right? because supports the core; bridge says how the core bears on the page; siblings are independent reasons on the same side of the same page (a claim that only backs up the core is a because, never a sibling); findings are evidence from a source, not opinions.\n 5. Any fact, number, name or date that is not in the original? Remove it.\n 6. Over-splitting: a list of examples under one predicate, a qualifier, or a contrast that is the point, treated as two claims? Then KEEP the original.\n 7. A because or finding that repeats own_page_rows or parent_findings, or a sibling that repeats a row or an other_rows entry already on the page? Leave it out.\n 8. Every claim written follows the writing rules (standalone, one sentence, no em dashes, ends with a period).\nFix what is wrong in place. Return every row of the file, in file order, id and page exactly as given, with the final fields; changed is true when you changed the first editor's decision or any field, and note says what you changed and why (empty when you agree).`
}

// args.batches holds a batch file's path, or {file, first} where `first` is a file of decisions one reader already made
const items = args.batches.map(b => typeof b === 'string' ? { file: b } : b)
const name = f => f.split('/').pop().replace('.json', '')
const SMALL = args.agentType ? { agentType: args.agentType } : {}
const results = await pipeline(items,
  b => b.first ? {} : agent(rewritePrompt(b.file), { label: `rewrite:${name(b.file)}`, phase: 'Rewrite', schema: OUT, ...SMALL }),
  (r, b) => r ? agent(verifyPrompt(b.file, r, b.first), { label: `verify:${name(b.file)}`, phase: 'Verify', schema: VOUT, ...SMALL }).then(v => ({ file: b.file, final: v })) : null,
)
const done = results.filter(x => x && x.final)
log(`${done.length} of ${items.length} batches finished both stages`)
return done.map(x => ({ file: name(x.file), rows: x.final.rows.length,
  rewrites: x.final.rows.filter(r => r.verdict === 'rewrite').length,
  changed: x.final.rows.filter(r => r.changed).length }))
