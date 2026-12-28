"""The page for people who build other tools for mapping arguments (builders.html).

The Collaborative Reasoning Tech community, which grew out of the Canonical Debate Lab, keeps a table of its members'
projects, and the table asks the same questions of every tool: what it is, how its information is structured, how it
scores, how it resists bad-faith users, how it differs from Kialo. It also keeps a list of shared terms. A builder
who reads this site meets none of those questions answered in one place and several of those terms used for something
else ("Confidence", "Topic", "Strength"), so this page answers the community's questions in the community's order and
lines its terms up with the site's.

Everything here is a fact about the site with a link to the longer account, or a pointer to where a question is
argued. Whether this site's way of working is better than another tool's is never said here: that is a belief like any
other, argued under the foundations topic (render_site.FOUNDATION). No answer holds a count of the site's pages, because
a count typed here goes stale at the next build.

QUESTIONS  (the community's question in its own table's words, this page's heading for it, the answer, links)
TERMS      (their term, this site's name for it, Same / Close / Differs, the difference in one sentence, link)
WORDS      (a project, a word it uses, this site's name for it, Same / Close / Differs, the difference in one sentence, link);
           the project is a name on the list of similar efforts (similar.csv), whose address its link opens. Words for
           one thing here stand together, so a word several projects share shows as one.
PROJECTS   (a project on the same list, what works between it and this site today, what comes next)
FILES      (an address under the site, what it holds); '{key}' is the last part of a page's address
INTERESTS  (their heading, the interest as that community lists it, whether it is built here: Yes / In part / No, one sentence, link);
           the list is the options of that community's interests sheet, where each member marks how much each
           one matters to them. Who marked what is theirs and is never shown here.
NAMES      (a page, the heading it opens with): what the link beside an interest says
"""
TITLE = 'For builders of argument tools'
PAGE = 'builders.html'
SOURCE = 'https://www.notion.so/Collaborative-Reasoning-Projects-34a26167779d8064b6cbf543a765722b'
SOURCE_NAME = 'Collaborative Reasoning Projects'
READ = '2026-12-23'

QUESTIONS = [
    ('App Description', 'What it is',
     'A public site where each belief has one page that lists every reason for it and against it, with the evidence under each '
     'reason. Every reason is a claim with a page of its own, argued the same way, and each page&rsquo;s score is worked out from '
     'what is filed on it.',
     [('about.html', 'What this site is')]),
    ('Currently Usable', 'Whether it can be used today',
     'Yes. Every page can be read with no account. A thumb takes one click and stays in the reader&rsquo;s browser. Adding a reason or a finding, or having a vote counted for everyone, takes a free GitHub account: a vote counts '
     'at once, and anything else waits in a pull request until the maintainer merges it.',
     [('reading.html#take-part', 'How to take part'), ('outline.html', 'Reason Outline')]),
    ('Paper / Git / Info URL', 'Where the code and the rule are',
     'The code and the tables are in one public repository under the MIT License. There is no paper: the rule is stated in full on '
     'the Method page, with test numbers another program can be held to.',
     [('{repo}', 'The repository'), ('method.html', 'Method')]),
    ('Info Structure', 'How the information is structured',
     'One claim to a page, and one entry for each time a claim is listed on another page, in a section (reasons, evidence, '
     'predictions, costs and benefits, interests and others) and on a side. A claim has one page however many pages list it. Each '
     'listing can have three pages of its own that argue it: whether the reason bears on this conclusion (linkage), how much it '
     'matters here (importance) and whether it repeats another reason (uniqueness).',
     [('types.html#row', 'What is asked of a listing'), ('grouping.html', 'How claims are grouped and placed'),
      ('method.html#data', 'The tables behind every page')]),
    ('Scoring Strategy', 'How it scores',
     'From the arguments and the evidence, never from votes. A page leads with its Score, a signed sum with no ceiling: everything '
     'filed for the claim less everything filed against it, a reason weighing (Truth + its own Score) x Linkage x Importance x '
     'Uniqueness. Its truth score, 0 to 1, is what it passes up to the pages that list it, and counts a reason only once an '
     'argument or a named source stands behind it.',
     [('method.html#score', 'Which rule scores which kind of page'), ('method.html#tally', 'The Score'),
      ('method.html#formula', 'The truth score')]),
    ('How does it resist bad-faith users?', 'How it resists bad-faith users',
     'A post is checked against every claim already on the site, so a repeat becomes a vote and not a second page. Reasons on one '
     'side that read alike share the worth of one in a Score. A claim nobody has argued or sourced adds nothing to a truth score. '
     'Votes never move a score, and nothing but a vote reaches a page until the maintainer merges it.',
     [('grouping.html', 'How repeats are found'), ('method.html#tally', 'What a repeated reason counts for')]),
    ('How is this better than Kialo?', 'How it differs from Kialo',
     'Kialo lays a debate out as a tree of pros and cons. Here each pro or con is a page with a score worked out from what is filed '
     'beneath it, the link between a reason and its conclusion is argued on a page of its own, and evidence is filed apart from '
     'reasons with its kind of source. Whether that is better is argued as beliefs, not said here.',
     [('{foundations}', 'The beliefs about how this site works'), ('similar.html', 'Similar efforts and inspirations')]),
    ('How hard is it to learn to use?', 'How hard it is to learn',
     'Reading takes nothing but the page. Posting one entry is a form under each table. Posting many at once takes the Reason '
     'Outline, a plain-text format built on Argdown.',
     [('reading.html', 'How to read a belief page'), ('outline.html', 'Reason Outline')]),
    ('End Goal / What does complete success look like?', 'What it is for',
     'What the site should be used for is argued on the site: whether a political party should tie each position to the strength of '
     'the evidence, and whether the strength of a conclusion should follow the strength of the evidence for it.',
     [('{uses}', 'Uses of the Idea Stock Exchange'), ('{foundations}', 'The beliefs about how this site works')]),
    ('Contact', 'Who to reach',
     'The maintainer&rsquo;s page lists where to reach him, and every contributor has a page.',
     [('{maintainer}', 'The maintainer'), ('contributors.html', 'Contributors')]),
]

SAME, CLOSE, DIFFERS = 'Same', 'Close', 'Differs'
TERMS = [
    ('Claim', 'A claim, on a page of its own', SAME,
     'A belief is a claim filed under a topic as a question in its own right. A claim and its denial are two pages.', 'types.html'),
    ('Argument', 'A reason to agree or disagree', CLOSE,
     'The base claim is the listed claim&rsquo;s own page, and the argument is the listing of it under another claim.', 'types.html#row'),
    ('Agreement Score', 'Truth score', DIFFERS,
     'No reader sets a score. The truth score is worked out, and the Agree and Disagree votes are shown beside it and never read by it.',
     'method.html#formula'),
    ('Relevance Score', 'Linkage', CLOSE,
     'Whether a reason bears on a conclusion (Linkage), how much it matters there (Importance) and whether it repeats another reason '
     '(Uniqueness) are three numbers, each argued on a page of its own.', 'reading.html#linkage-page'),
    ('Effectiveness Score', 'Total score', CLOSE,
     'A reason&rsquo;s Total score is (Truth + Argument score) x Linkage x Importance x Uniqueness, so it can pass 1 or fall below 0. '
     'Strength here names how strong a finding&rsquo;s evidence is.', 'method.html#tally'),
    ('Canonical', 'One page for each claim', CLOSE,
     'A claim already here is named and not typed again, and a repeat becomes a vote. The check compares wording, so whether two '
     'wordings are one claim is argued on an equivalence page.', 'grouping.html'),
    ('Claim Unique Key', 'Key', DIFFERS,
     'The key is the last part of a page&rsquo;s address, made from the claim&rsquo;s first words. It is an address and says nothing '
     'about what the claim means.', 'outline.html'),
    ('Definition', 'Definitions', DIFFERS,
     'A definition is a line at the foot of a belief page. A disputed definition is argued as a claim of its own.', 'types.html'),
    ('Node', 'Page', SAME,
     'The pages that argue a listing (linkage, importance, uniqueness) are pages too.', 'method.html#score'),
    ('Edge', 'Entry', SAME,
     'An entry carries a section, a side and the addresses of its own linkage, importance and uniqueness pages.', 'method.html#data'),
    ('Support and counter nodes', 'Reasons to agree and reasons to disagree', SAME,
     'An objection can also be filed against the link and not the claim, on the linkage page.', 'reading.html#reasons'),
    ('Confidence score', 'Truth score', DIFFERS,
     'Confidence here is how much of the work behind a page has been done, 0 to 1. It says nothing about how sure anyone is.',
     'method.html#confidence'),
    ('Model, Formula', 'The rule a page&rsquo;s Score is counted by', CLOSE,
     'A reader cannot pick a rule. Two are shown side by side on every belief, and the tables are free to run another against.',
     'method.html#score'),
    ('Map', 'A belief page with everything beneath it', SAME,
     'It is shown as tables and as plain text, not as a drawing.', 'outline.html'),
    ('Topic', 'Belief', DIFFERS,
     'The claim at the top of a map is a belief here. A topic here is a shelf that beliefs are filed under, with sub-topics.',
     'grouping.html'),
]

# The owner, December 2026, of the projects below: "Track what words I should be using instead". Each word was read in that
# project's own pages or code on READ_WORDS: reasontracker.com and its repository; Debate Map's source; the Canonical
# Debate paper; Ameliorate's source and docs; LokiTalk's help page; Alex Weissenfels's articles on the three steps and on
# the vocabulary behind them.
READ_WORDS = '2026-12-24'
PAPER, MAP, TRACKER = 'The Canonical Debate', 'Debate Map', 'Reason Tracker'
AMELIORATE, LOKI, VALUES = 'Ameliorate', 'LokiTalk', 'Visionary Vocabularies'
WORDS = [
    (LOKI, 'Argument post', 'A claim, on a page of its own', SAME,
     'It is a statement that can be answered True or False and has to make sense on its own, so it can be reused under other claims.', 'types.html'),
    (AMELIORATE, 'Node', 'A claim, on a page of its own', CLOSE,
     'A node is a clause of at most 200 characters, and a claim here is a full sentence.', 'types.html'),
    (PAPER, 'Argument', 'An argument', SAME,
     'It is one claim listed for or against another, and the same claim can be listed under many.', 'types.html#row'),
    (MAP, 'Argument', 'An argument', CLOSE,
     'It can hold several premises, of which all, any or any two have to hold. Here each premise is a claim of its own.', 'types.html#row'),
    (TRACKER, 'Confidence connector', 'An argument', SAME,
     'It joins one claim to another as a pro or a con.', 'types.html#row'),
    (AMELIORATE, 'Support and critique', 'Reasons to agree and reasons to disagree', SAME,
     'Both can be filed on a link between two things as well as on a thing.', 'reading.html#reasons'),
    (LOKI, 'Arguments for and against', 'Reasons to agree and reasons to disagree', SAME,
     'General comments go in a third list there, and have no place here.', 'reading.html#reasons'),
    (PAPER, 'Relevance', 'Linkage', CLOSE,
     'The paper counts whether a reason bears on the claim and how much it matters as one score. Here they are Linkage and Importance.',
     'reading.html#linkage-page'),
    (MAP, 'Relevance', 'Linkage', CLOSE,
     'Readers rate it from Not Relevant to Extremely Relevant. Here it is worked out from the reasons filed on the linkage page.',
     'reading.html#linkage-page'),
    (TRACKER, 'Relevance', 'Linkage', CLOSE,
     'It starts at 1, has no upper limit and also says how much a reason matters. Linkage never passes 1.', 'reading.html#linkage-page'),
    (LOKI, 'Useful or misplaced', 'Linkage', CLOSE,
     'Readers vote on it, apart from their vote on whether the reply is true. Here that vote is shown and moves no score.',
     'reading.html#linkage-page'),
    (LOKI, 'Adjust', 'The sentence that joins a reason to its claim', SAME,
     'A few words added when an argument is reused, to say what it has to do with this one.', 'reading.html#linkage-page'),
    (PAPER, 'Truth score', 'Truth score', CLOSE,
     'The paper asks for several ways to work it out, some from opinion. Here there is one, and it reads no opinion.', 'method.html#formula'),
    (TRACKER, 'Score', 'Truth score', DIFFERS,
     'It is an average, and a claim nobody has challenged scores 1. Here a claim nobody has argued or sourced reads 0.50.',
     'method.html#formula'),
    (MAP, 'Agreement', 'The Agree and Disagree votes', SAME,
     'It is what readers say, and Debate Map stores it as the claim&rsquo;s truth rating.', 'lists.html#votes'),
    (LOKI, 'Percent true', 'The Agree and Disagree votes', SAME,
     'It is the share of True among the votes, for everybody or only for the people a reader trusts.', 'lists.html#votes'),
    (AMELIORATE, 'Score', 'The votes on Importance and on Linkage', CLOSE,
     'It is one reader&rsquo;s number from 1 to 9 for how much a node matters or how far a link holds.', 'lists.html#votes'),
    (PAPER, 'Strength', 'Total score', CLOSE,
     'It is truth and relevance together. Strength here names how strong a finding&rsquo;s evidence is.', 'method.html#tally'),
    (MAP, 'Impact', 'Total score', CLOSE,
     'It is worked out from the ratings readers give an argument&rsquo;s truth and its relevance.', 'method.html#tally'),
    (AMELIORATE, 'Fact and source', 'A finding, with its source', SAME,
     'A fact is usually a statistic, and its source is a node beside it.', 'reading.html#evidence'),
    (AMELIORATE, 'Detriment', 'A cost', CLOSE,
     'A cost here carries a size, a likelihood and a unit.', 'reading.html#costs'),
    (VALUES, 'Contingency planning', 'Testable Predictions', DIFFERS,
     'It is a plan that holds up whichever forecast is right, so the forecast need not be settled first. A prediction here has a day '
     'on which it is settled.', 'reading.html#predictions'),
    (VALUES, 'Values and goals', 'Interests', CLOSE,
     'Steps one and two of the method ask what each side cares about and keep it apart from the means it has chosen.',
     'reading.html#interests'),
    (VALUES, 'Motivations', 'Interests', CLOSE,
     'They are eight general kinds of want, such as curiosity, control and relaxation. An interest here says who wants what.',
     'reading.html#interests'),
    (VALUES, 'Tradeoffs', 'Core Values Conflict', CLOSE,
     'They come in pairs, such as wastefulness and austerity, that each side fears in the other.', 'reading.html#interests'),
    (VALUES, 'Frame the problem constructively', 'Best Compromise Solutions', CLOSE,
     'Step three looks for a solution that meets what both sides want, and not a midpoint between their positions.',
     'reading.html#interests'),
    (AMELIORATE, 'Mitigation', 'Best Compromise Solutions', DIFFERS,
     'It answers one downside of a solution. A compromise here is a deal both sides could live with.', 'reading.html#interests'),
    (PAPER, 'Context', 'A claim that stands on its own words', DIFFERS,
     'The paper attaches a meaning to each name in a claim. Here the sentence itself has to name what it is about.', 'method.html#standalone'),
]

# The owner, the same day: "search these projects for ways we could integrate our efforts, merge, share resources, share code,
# get our APIs to do stuff together". What works today is held by a test where it is a file or an address of this site's.
PROJECTS = [
    (AMELIORATE, 'Each belief is written as a topic file, <code>ameliorate/{key}.json</code>, which Ameliorate&rsquo;s playground opens under '
                 'More, Topic, Upload, with no account. A topic downloaded there comes in as <a href="outline.html#ameliorate">an outline to edit and '
                 'post</a>, and from a belief that went out only what was added or changed comes back. A page here can also name the same claim there.',
     'The file is carried by hand each way. A topic somebody else wrote can be brought in once Ameliorate says what license its '
     'readers&rsquo; words carry.'),
    (MAP, 'Its public maps can be read by any program with no account. The claims in them were compared with the claims here on December 26, 2026, '
          'and a page whose claim is there too links it.',
     'The claims rarely meet, because its longest maps are about how to govern AI. Only its administrators can load a file into it, so a '
     'belief goes over when its maintainer agrees to load one.'),
    (LOKI, 'Every argument there has an address of its own and stands on its own words, so a page here can name the same claim there.',
     'LokiTalk has no published way for a program to read or post, so anything more takes an agreement with its maker.'),
    (TRACKER, 'It publishes its scoring rule, whose simplified form is run over the beliefs here beside this site&rsquo;s own: '
              '<a href="compare.html">Where counting every reason and the truth score disagree</a>.',
     'It gives a claim no address and states no license for its code or its maps, so nothing of it can be linked claim by claim or copied yet.'),
    (PAPER, 'The paper asks for one page for each claim, reused wherever it is needed, with a reason&rsquo;s relevance argued apart from its truth, '
            'and this site works that way.',
     'It also asks for several scoring rules side by side and a way for any program to add to a debate. Here a post goes in through a form.'),
    (VALUES, 'Its three steps match three parts of a belief page: what each side wants, the interests they share, and the compromises that would meet both.',
     'Someone who has run a workshop could file what each side said it wanted as interests, and each solution they reached as a compromise.'),
]

FILES = [
    ('p/{key}.html', 'One page. Inside it, as JSON-LD, the claim and each entry listed on it, with each kind of post&rsquo;s name in '
                     'the Argument Interchange Format.'),
    ('p/{key}.json', 'Everything worked out for one page: its Score, its truth score and what each is made of. On a belief or a '
                     'claim it lists each reason, finding and prediction by its own address, with the figures on its line, so a '
                     'program can walk a belief&rsquo;s tree from file to file, each day its Score changed with what moved it, and the '
                     'claims that say much the same thing, broader and narrower ones apart (sayings). A prediction also names the interests at stake in it.'),
    ('p/{key}.txt', 'The page as a Reason Outline, the plain-text format a post is sent in. It is built on Argdown and adds labels of its own.'),
    ('aif/{key}.json', 'A belief with everything beneath it as an argument map, in the JSON that AIFdb stores and the mapping tool '
                       'OVA opens (the Argument Interchange Format). It holds reasons and findings, and the reasons and necessary '
                       'helping arguments filed on each linkage page.'),
    ('argdown/{key}.argdown', 'The same argument as plain text in <a href="https://argdown.org/">Argdown</a>, which Argdown&rsquo;s own '
                              'editor and tools open and draw as a map. A claim&rsquo;s title there is the last part of its page&rsquo;s address.'),
    ('ameliorate/{key}.json', 'A belief with its costs, its benefits and its reasons as a topic file that Ameliorate opens in its playground. '
                              'It holds no score, because a score there is one reader&rsquo;s opinion.'),
    ('data/ise.json', 'Every page and every entry, with no score stored. The same tables are data/ise.xml, data/ise.sqlite, and '
                      'data/schema.sql with data/ise_data.sql.'),
    ('data/vocab.json', 'Every kind of post, with its names in the Argument Interchange Format, ASPIC+, Walton&rsquo;s schemes and '
                        'schema.org.'),
    ('data/ise-context.jsonld', 'The JSON-LD context the pages use.'),
    ('data/outline-spec.json', 'The Reason Outline&rsquo;s grammar, for a program that writes one.'),
    ('data/claim_types.json', 'The kinds of claim and the questions each has to answer.'),
    ('data/elsewhere.json', 'Every link from a page here to the same claim on another argument site: the page, the site, the '
                           'address there, and whether the words were brought in from there.'),
    ('mine/{key}.json', 'What a reader&rsquo;s own conclusion about a belief is worked out from: every claim beneath it with the figures on its '
                       'line, its costs and benefits with the value each counts toward, and the conclusions it leads to with the linkage of each.'),
    ('api/v1/beliefs.json', 'Every belief with its Score. Addresses under api/v1/ are never renamed.'),
    ('api/v1/history.json', 'Every belief with its Score on each day it changed, and its steady_score: the number for a game to keep, which a change in how Scores are counted does not move.'),
    ('data/history.csv', 'The same for every belief and claim page, with what moved the Score each day.'),
    ('data/wording.csv', 'How many of the site&rsquo;s claims held each word and each run of four letters on the day that was counted. It weighs how alike two claims read.'),
    ('data/recounts.csv', 'What each change in how Scores are counted did to a belief, a war of ideas or an open bet on a Score: its Score on the same tables before the change and after it.'),
]

BUILT, PART, NOT = 'Yes', 'In part', 'No'
INTERESTS = [
    ('Audience', 'Size: individual', PART,
     'One person can write a whole belief page as a Reason Outline. There are no private pages.', 'outline.html'),
    ('Audience', 'Size: small and medium groups', NOT,
     'There are no private or group spaces. Every page is public.', 'about.html'),
    ('Audience', 'Size: large', BUILT,
     'One public page for each belief, open to anyone with a free GitHub account.', 'reading.html#take-part'),
    ('Audience', 'Rigor for editors: simple', PART,
     'Adding one entry is a short form under a table. It takes a GitHub account.', 'reading.html#take-part'),
    ('Audience', 'Rigor for editors: complex', BUILT,
     'A post can name its kind, its pattern of reasoning and the kind of source it rests on.', 'vocab.html'),
    ('Audience', 'Rigor for viewers: simple', PART,
     'Reasons are plain sentences, for on the left and against on the right. A complete belief page is long.', 'reading.html'),
    ('Audience', 'Rigor for viewers: complex', BUILT,
     'Every number opens its own working, and the rule is stated in full.', 'method.html'),
    ('Interaction types', 'Timing: synchronous', NOT,
     'A post appears after the maintainer merges it and the site is built again.', 'reading.html#take-part'),
    ('Interaction types', 'Timing: asynchronous', BUILT,
     'All taking part is through forms that open an issue on GitHub.', 'reading.html#take-part'),
    ('Interaction types', 'Faith: good faith', BUILT,
     'A reason counts in a page&rsquo;s Score from the day it is posted and is argued down from there.', 'method.html#tally'),
    ('Interaction types', 'Faith: bad faith', PART,
     'A repeat becomes a vote, votes never move a score, and the maintainer merges every post. Nothing can tell when two accounts act '
     'together.', 'grouping.html#duplicates'),
    ('Interaction types', 'Platform: desktop and mobile', BUILT,
     'The two sides of a page sit beside each other on a wide screen and stack on a phone.', 'reading.html'),
    ('Goals', 'Social good', BUILT,
     'The site is free to read, and its code and tables are open.', 'about.html'),
    ('Goals', 'Profit', PART,
     'A place for one advertisement is built and nothing runs in it. Whether advertising should pay for the site is argued as a '
     'belief.', 'privacy.html'),
    ('Modeling', 'Formal logic', PART,
     'A belief can name the premises it cannot stand without, and they hold its argument-based score down. There is no logic engine.',
     'method.html#premises'),
    ('Modeling', 'Concepts: cause and effect', PART,
     'A causal claim is one kind of claim, with its own questions. No diagram of causes is drawn.', 'types.html#causal'),
    ('Modeling', 'Concepts: beyond cause and effect', BUILT,
     'Kinds of claim, interests, values, groups of people and conflicts each have pages of their own.', 'types.html'),
    ('Modeling', 'Context variables', NOT,
     'A claim is scored once. It cannot be scored again for another place, time or audience.', 'grouping.html'),
    ('Modeling', 'Formula variables', PART,
     'A cost or a benefit carries a size, a likelihood and a unit, and each factor of a Score has a weight for each kind of question. '
     'A reader cannot change them on the page.', 'method.html#tally'),
    ('Argument topics', 'Canonicality', BUILT,
     'One page for each claim, named by its address wherever it is used, and a check for a repeat as a post is typed.', 'grouping.html'),
    ('Argument topics', 'Scoring: calculated from popularity', NOT,
     'Votes are shown beside a score and never read by it.', 'lists.html#votes'),
    ('Argument topics', 'Scoring: calculated from arguments', BUILT,
     'Every score is worked out from the reasons and the evidence filed on a page.', 'method.html#score'),
    ('Argument topics', 'Scoring: user opinion', NOT,
     'Nobody types a score. How much a reason bears on a claim and how much it matters are each argued on a page of their own.',
     'reading.html#linkage-page'),
    ('Argument topics', 'Scoring: probability', NOT,
     'A truth score is not a probability. The nearest thing is a play-money pool on a dated prediction.', 'method.html#limits'),
    ('Argument topics', 'Disambiguation: unintended ambiguity', PART,
     'Every claim has to stand on its own words, and a linkage page asks whether a reason is about the same subject as the claim.',
     'method.html#standalone'),
    ('Argument topics', 'Disambiguation: converge and diverge', PART,
     'An equivalence page argues whether two wordings are one claim, and a stronger and a milder wording are kept apart.',
     'grouping.html#wordings'),
    ('Argument topics', 'Evidence', BUILT,
     'Findings are filed apart from reasons, each with its kind of source, and a finding weighs more the stronger its source.',
     'method.html#starts'),
    ('Argument topics', 'Perspective visualization', PART,
     'Each side&rsquo;s interests and values, and each group&rsquo;s, are shown as tables. Nothing is drawn as a diagram.', 'groups.html'),
    ('Argument topics', 'Progressive formalization', PART,
     'A belief is published as a draft and filled in, and a reason starts as one sentence and can gain pages that argue its linkage, '
     'its importance and its uniqueness.', 'about.html#faq'),
    ('Argument topics', 'Improving non-tool practices', PART,
     'How the site could be used outside it, such as a party tying its platform to the evidence, is argued as beliefs.', '{uses}'),
    ('Other topics', 'General ecosystem and community', PART,
     'Open code and tables, the names other formats use for each kind of post, and this page.', 'vocab.html#programs'),
    ('Other topics', 'Credibility systems', PART,
     'Sources are ranked by kind, and a work by whether what it backs holds up. Who added something never changes its score.',
     'method.html#starts'),
    ('Other topics', 'Combating disinformation', PART,
     'Sources are ranked by kind, and a published finding found wrong is answered with a sourced reason to disagree, never edited '
     'away.', 'method.html#starts'),
    ('Other topics', 'Refactoring tools', NOT,
     'A visitor cannot move, split or merge claims.', 'grouping.html'),
    ('Other topics', 'Engagement: gamification', BUILT,
     'Play-money shares, bets on predictions and on Scores, and wars of ideas that feed a game.', 'invest.html'),
    ('Other topics', 'Engagement: emotional', NOT,
     'No part of a page records how a reader feels.', 'reading.html'),
    ('Other topics', 'Sourcing: curated', BUILT,
     'The maintainer merges every post.', 'reading.html#take-part'),
    ('Other topics', 'Sourcing: crowdsourced', PART,
     'Anyone with a GitHub account can post. So far nearly everything was added by the maintainer.', 'contributors.html'),
    ('Other topics', 'Sourcing: democratic', NOT,
     'Votes are shown and decide nothing.', 'lists.html#votes'),
    ('Other topics', 'Sourcing: AI generated', BUILT,
     'Most pages were drafted with AI tools under the maintainer&rsquo;s direction and checked against the sources they cite.',
     'about.html#faq'),
    ('Other topics', 'AI: general interest', BUILT,
     'A brief lets any AI assistant draft a post in the format the site takes.', 'outline.html#ai'),
    ('Other topics', 'AI: questions and answers', NOT,
     'No page answers a typed question.', 'about.html#faq'),
    ('Other topics', 'AI: analysis of meaning and of sentiment', NOT,
     'The check for a repeat compares wording and uses no language model.', 'method.html#limits'),
    ('Other topics', 'Problem solving', PART,
     'A belief about a policy carries its costs and benefits, the interests on each side, compromises and obstacles. Nothing follows '
     'a solution once it is chosen.', 'resolve.html'),
    ('Other topics', 'User identity and uniqueness', PART,
     'An account is a GitHub login, and only its latest vote counts. Nothing checks that one person holds one account.',
     'method.html#limits'),
]

NAMES = {'outline.html': 'Reason Outline', 'about.html': 'What this site is', 'reading.html': 'How to read a belief page',
         'vocab.html': 'What a post can be', 'method.html': 'Method', 'grouping.html': 'How claims are grouped and placed',
         'privacy.html': 'Privacy and advertising', 'types.html': 'What each kind of claim has to show',
         'lists.html': 'What the lists mean', 'contributors.html': 'Contributors', 'invest.html': 'Investing',
         'resolve.html': 'Conflict resolution', 'groups.html': 'Groups', '{uses}': 'Uses of the Idea Stock Exchange'}
