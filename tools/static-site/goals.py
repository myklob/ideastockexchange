"""The goals of the Idea Stock Exchange, each one a part that can be built on its own (goals.html).

The owner, December 2026: "Idea Stock Exchange has these goals", nine of them, then "These efforts could be developed
independently but eventually work together as parts of the larger Collaborative Reasoning Tech project", and a
channel of that community's Discord to integrate with. So this page is the map a builder from that community needs to
pick up one part and leave the rest: for each goal, the goal in the owner's words, whether it is built, what is built
in a sentence or two of fact, where it is on the site, the files a program reads to use that part alone, the code that
holds its rule, where the case for it is argued, which other parts it depends on, and what is left (the lines of
tasks.csv that LEFT ties to the goal).

Everything here is a fact about the site with a link to the longer account. Whether a goal is worth having is never
said here: that is argued as beliefs under the foundations topic, like every other reason for the site's design. No
sentence holds a count of the site's pages, because a count typed here goes stale at the next build.

GOALS      one dict a goal, in the owner's order:
           key       the goal's place on the page (goals.html#key) and its name in LEFT
           name      the heading
           goal      the goal as the owner wrote it
           standing  BUILT, PART or NOT
           built     what is built, and what is not, as facts
           where     (address, the heading of what it opens): where it is on the site
           reads     (address under the site, what it holds): what a program reads to use this part alone
           code      paths in the repository that hold the rule
           argued    addresses where the case for it is argued: '{topic:<key>}' a topic, 'p/<key>' a belief
           uses      keys of the goals this one takes its numbers from, or will once it is built
LEFT       (a task's opening words, the keys of the goals it serves). It is here and not a column of tasks.csv because
           several sessions add to that list at once, and a new column changes every line of it, so each of them
           would have had to be merged by hand
CHANNEL    the channel of the community's Discord the owner named; Discord shows it only to a signed-in member, so
           nothing in it was read and the page says nothing about what it holds
"""
TITLE = 'Goals'
PAGE = 'goals.html'
COMMUNITY = 'Collaborative Reasoning Tech'
CHANNEL = 'https://discord.com/channels/1259248615961137292/1585698609528184842'
INVITE = 'https://discord.gg/s2DPpscXFy'

BUILT, PART, NOT = 'Yes', 'In part', 'No'

GOALS = [
    dict(key='conflict', name='Automated conflict resolution',
         goal='Automating conflict resolution.',
         standing=PART,
         built='A belief page can list who wants what on each side, the interests both sides share, the compromises proposed, '
               'what each side would do if nothing is agreed, and the obstacles. From those the site works out the kind of dispute, the primary interest on each side and '
               'how easy a settlement looks. A prediction can show which interest each side has at stake in how it comes out. The site '
               'works out no compromise itself: each one is written in, as a claim to argue.',
         where=[('resolve.html', 'Conflict resolution'), ('motives.html', 'Interests'), ('gain.html', 'Mutual gain'),
                ('hardest.html', 'Hardest to resolve'), ('groups.html', 'Groups'), ('conflicts.html', 'Conflicts'),
                ('method.html#dispute', 'Kind of dispute')],
         reads=[('data/ise.json', 'Every interest, shared interest, compromise, fallback if no deal is made and obstacle, as an entry of the belief it is listed on.')],
         code=['tools/static-site/render_site.py', 'tools/static-site/views.py', 'tools/static-site/groups/'],
         argued=['{topic:interests-not-positions}'],
         uses=['truth']),
    dict(key='costs', name='Automated cost-benefit analysis',
         goal='Automating cost-benefit analysis.',
         standing=PART,
         built='Every cost and benefit is a claim with a page of its own. Its likelihood is that page&rsquo;s truth score, and its '
               'predicted value is the typed estimate times that likelihood. Predicted values add only inside one unit, so dollars are '
               'never added to lives. Most beliefs price their costs in one unit and their benefits in another, or price one side only, so '
               'the site can seldom say which outweighs the other, and nearly every estimate is one figure with no range. A decision worked out in Ameliorate comes in '
               'with its costs and benefits, as an outline to edit and post.',
         where=[('costs.html', 'Costs and benefits'), ('reading.html#costs', 'Cost-Benefit Analysis'), ('outline.html#ameliorate', 'Ameliorate'),
                ('method.html#categories', 'Categories of cost and benefit')],
         reads=[('data/ise.json', 'Every cost and benefit with its typed estimate and unit, as an entry of the belief it is listed on.'),
                ('p/{key}.json', 'The truth score of a cost or a benefit, which is its likelihood.'),
                ('ameliorate/{key}.json', 'A belief&rsquo;s costs and benefits as a topic file that Ameliorate opens, with no estimates in it.')],
         code=['tools/static-site/views.py', 'tools/static-site/ameliorate.py', 'tools/static-site/bring.js'],
         argued=[],
         uses=['truth']),
    dict(key='party', name='Evidence-based voting',
         goal='Evidence-based voting: Starting a political party where I tie my vote to the results of a process that automates '
              'conflict resolution and cost-benefit analysis.',
         standing=NOT,
         built='No page says how a party that followed the two analyses would vote, because few beliefs can yet be read both ways: most '
               'price their costs and benefits in different units and list no compromise. Whether a party should tie each position to the '
               'strength of the evidence, and whether a new party that promises to could win seats, are argued as beliefs with '
               'reasons both ways.',
         where=[('{topic:uses-idea-stock-exchange}', 'Uses of the Idea Stock Exchange')],
         reads=[('api/v1/beliefs.json', 'Every belief with its Score.')],
         code=[],
         argued=['p/political-party-tie-strength-each', 'p/new-political-party-promises-tie'],
         uses=['conflict', 'costs']),
    dict(key='game', name='A game played with belief scores',
         goal='A video game where your character&rsquo;s strength, speed, recovery rate, and other abilities depend on the '
              'performance scores of different beliefs in an argument analysis system.',
         standing=PART,
         built='Anyone can start a war of ideas over a belief. Both sides start level, each side&rsquo;s Player strength rises or '
               'falls with the belief&rsquo;s Score from that day on, and the war&rsquo;s page lists what has been added on each side and by whom. Every belief&rsquo;s Score, its Score on each day it changed, and every war '
               'are files a game can read, and once a day is enough. By the same rule a game can give strength, speed, recovery and any other ability a belief of its '
               'own. A change in how Scores are counted is left out of a war and of such an ability, so a player gains and loses only by what is filed. The site keeps no characters. The project&rsquo;s app, which is not published, has a prototype in which two beliefs '
               'fight, their attack and defense worked out mostly from the reasons and evidence filed on each and their speed partly from how '
               'many people vote on it. No game built here reads the site&rsquo;s files yet.',
         where=[('api.html', 'API'), ('api.html#character', 'A character with several abilities'), ('reading.html#war-page', 'A page for a war of ideas'),
                ('method.html#wars', 'The rules of a war of ideas')],
         reads=[('api/v1/index.json', 'Every address a game reads, and the rule for Player strength with its numbers.'),
                ('api/v1/beliefs.json', 'Every belief with its Score.'),
                ('api/v1/history.json', 'Every belief with its Score on each day it changed, and the number a game keeps for it.'),
                ('api/v1/wars.json', 'Every war of ideas with each side&rsquo;s Player strength.')],
         code=['tools/static-site/wars.py', 'tools/static-site/site_api.py', 'src/lib/battlefield.ts'],
         argued=[],
         uses=['rank']),
    dict(key='markets', name='Betting on belief scores',
         goal='Integrating with Kalshi and Polymarket to let users bet on whether belief scores will increase or decrease.',
         standing=PART,
         built='Every belief and claim page takes play-money bets on whether its Score will end the month higher or lower than it began it: bets from the 1st to the 15th, '
               'paid on the last day, with whatever was filed in the last week counted by the days it has stood. Whoever bets can also argue, and win by it. How Scores are counted changes only on the 1st, '
               'and from the 15th a page shows its Score under the change proposed for next month. A change in how Scores are counted decides none of those bets. The page also shows each day its Score has moved and what moved it. Each dated prediction that is still open is worded as a question Kalshi or Polymarket could list, and '
               'a market that already asks a page&rsquo;s question is linked from the page, with a button for its price where it is a single market on Polymarket. Both exchanges decide for themselves what they '
               'list. The pages that argue what should happen on the issues with the most money bet on them word a question about their own Score for an exchange once enough people have argued them for the Score to be steady, '
               'which none has yet, so every bet on a Score is play money for now.',
         where=[('should.html', 'What should happen'), ('bets.html', 'Betting'), ('invest.html', 'Investing'), ('predictions.html', 'Predictions'), ('reading.html#history', 'Score History'),
                ('moved.html', 'Scores that moved most'), ('reading.html#market-question', 'Market Question'), ('method.html#market', 'Play money: shares and bets')],
         reads=[('data/market_questions.csv', 'Every open dated prediction worded as a market question, with its settlement source and close date.'),
                ('data/issues.csv', 'The issues with the most money bet on them, each with its markets and the page here that argues what should happen.'),
                ('data/markets.csv', 'Every market on Kalshi or Polymarket that a page links.'),
                ('data/accounts.json', 'Every play-money account, with what it holds and what it has bet.')],
         code=['tools/static-site/market.py', 'tools/static-site/exchanges.py', 'tools/static-site/issues.py', 'tools/static-site/marks.py', 'tools/static-site/history.py'],
         argued=[],
         uses=['rank', 'truth']),
    dict(key='rank', name='Scoring an argument by the arguments beneath it',
         goal='Developing a PageRank-style scoring algorithm for arguments. Similar to how Google ranks webpages based in part on '
              'the quality of incoming links, arguments would gain or lose strength depending on the performance of their '
              'supporting and opposing subarguments. For example, an argument supported by strong arguments should carry more '
              'weight than one undermined by strong counterarguments.',
         standing=BUILT,
         built='A reason is a claim with a page of its own, and what it adds to the page above is (its Truth + its own Score) x '
               'Linkage x Importance x Uniqueness. So a reason with strong reasons under it weighs more and one with strong '
               'objections under it weighs less, all the way down. A second number, ReasonRank, follows the links between pages '
               'the way PageRank does and says how much of the site rests on each claim.',
         where=[('all.html', 'Scores'), ('relied.html', 'Most relied on'),
                ('method.html#tally', 'Counting every reason until it is argued down'),
                ('method.html#reasonrank', 'ReasonRank: how much depends on a claim'),
                ('compare.html', 'Where counting every reason and the truth score disagree')],
         reads=[('p/{key}.json', 'A page&rsquo;s Score and truth score, and each reason listed on it with the figures on its line, by the '
                                 'reason&rsquo;s own address.'),
                ('data/ise.json', 'Every page and every entry, with no score stored, for a program that runs its own rule.'),
                ('data/conformance_corpus.json', 'A small set of pages with the numbers the rule gives for them in '
                                                 'data/conformance_expected.json, which a rewrite in any language can be held to.')],
         code=['tools/static-site/tally.py', 'tools/static-site/score_reference.py', 'tools/static-site/reasonrank.py',
               'tools/static-site/conformance.py'],
         argued=['p/strength-conclusion-scored-proportion-strength', 'p/score-built-reasons-measures-strength'],
         uses=['truth', 'linkage', 'grouping']),
    dict(key='grouping', name='Grouping arguments that say the same thing',
         goal='Grouping arguments that express the same basic idea to prevent duplication and double counting when evaluating '
              'arguments for and against a belief.',
         standing=PART,
         built='A post is compared with every claim already on the site as it is typed, and a repeat becomes a vote for the claim '
               'already there. In a Score, reasons on one side whose wording is nearly the same share the worth of one. Whether two '
               'reasons make the same point, and whether two wordings are one claim, are each argued on a page of their own. A click on '
               'Uniqueness under a reason lists the other ways of saying it, broader ones apart from narrower ones. The comparison reads '
               'wording and not meaning, so the same point in different words is missed until a person says so.',
         where=[('grouping.html', 'How claims are grouped and placed'), ('reading.html#uniqueness-page', 'A uniqueness page'),
                ('reading.html#equivalence-page', 'An equivalence page'),
                ('method.html#equivalency', 'Computed equivalency, and what it gets wrong')],
         reads=[('data/claims_index.json', 'Every claim&rsquo;s words, which is what a new post is compared with.'),
                ('p/{key}.json', 'Each reason&rsquo;s Uniqueness on the page it is listed on, the address of its uniqueness page, and the claims that say much the same thing (sayings).')],
         code=['tools/static-site/similarity.py'],
         argued=['p/repeating-claim-adds-nothing-evidence', 'p/same-bad-argument-remade-thousands'],
         uses=['truth']),
    dict(key='truth', name='Truth scores in two parts',
         goal='Developing truth scores that distinguish logical validity from empirical verification. Both would be evaluated '
              'through supporting and opposing subarguments. Both would be integrated differently into a &ldquo;truth&rdquo; score.',
         standing=BUILT,
         built='A truth score is the average of two parts. Logical validity is worked out from the reasons filed for and against a '
               'claim, and verification from the findings and predictions. Each part is weighted by how much stands behind it, so '
               'the total always lies between the two. In a Score each part has a weight of its own for each kind of question, and '
               'every one of those weights is 1 today.',
         where=[('method.html#parts', 'The two parts of a truth score'), ('method.html#starts', 'Where a page starts, and why it has to start somewhere'),
                ('reading.html#numbers', 'What the numbers are made of')],
         reads=[('p/{key}.json', 'A page&rsquo;s logical validity, its verification, the weight of each and the total.')],
         code=['tools/static-site/score_reference.py', 'tools/static-site/evidence.py'],
         argued=[],
         uses=['linkage', 'grouping']),
    dict(key='linkage', name='Linkage between an argument and its conclusion',
         goal='Developing linkage or relevance scores between arguments and their conclusions. Essentially, ask: &ldquo;If X were '
              'true, would it strengthen or weaken Y?&rdquo; These scores would also be evaluated based on supporting and opposing '
              'subarguments.',
         standing=BUILT,
         built='Each time a reason is listed under a claim, that listing has a Linkage: whether the reason, if true, would strengthen '
               'or weaken this claim. It starts at 1 and has a page of its own, where reasons for and against the link are filed and '
               'two more questions are asked: is the reason about the same subject, and does it answer the claim as stated. One '
               'unanswered objection halves it. A reason can also list the necessary helping arguments it cannot bear on the claim '
               'without, and its Linkage reads no higher than the weakest of them holds up. Most links have not been questioned yet, '
               'and most reasons do not list what they need yet.',
         where=[('reading.html#linkage-page', 'A linkage page'), ('reading.html#linkage-counted', 'How a Linkage Is Counted'),
                ('reading.html#helping', 'Necessary Helping Arguments'),
                ('types.html#linkage', 'Linkage: Does it bear on the claim above it?')],
         reads=[('p/{key}.json', 'Each reason&rsquo;s Linkage on the page it is listed on, and the address of its linkage page.'),
                ('aif/{key}.json', 'A belief as an argument map, with the reasons filed on each linkage page pointing at the step they question.'),
                ('argdown/{key}.argdown', 'The same map as plain text, for Argdown&rsquo;s tools.')],
         code=['tools/static-site/tally.py', 'tools/static-site/aif.py', 'tools/static-site/argdown.py'],
         argued=[],
         uses=['rank']),
]

KEYS = [g['key'] for g in GOALS]
NAME = {g['key']: g['name'] for g in GOALS}

LEFT = [
    ('Decide whether Linkage should be', 'linkage'),
    ('Have readers judge every listed', 'linkage'),
    ('Argue which conclusions each belief', 'linkage'),
    ('Price a cost and a', 'costs party'),
    ('Give each cost and benefit', 'costs party'),
    ('Show how a political party', 'party'),
    ('Bring the list of issues', 'markets'),
    ('Search Kalshi and Polymarket again for', 'markets'),
    ('Ask Kalshi whether what its', 'markets'),
    ('Fix the outcome of a', 'markets'),
    ('Let the price of a share follow', 'markets'),
    ('Let a player save a', 'game'),
    ('Let a player join a', 'game'),
    ('Let a war of ideas', 'game'),
    ('Put a card for wars', 'game'),
    ('Draft a belief page on', 'game'),
    ('Give every other kind of', 'grouping linkage'),
    ('Argue how valid each group', 'conflict'),
    ('Propose compromises from the interests', 'conflict'),
    ('List the necessary helping arguments', 'linkage'),
    ('Argue how much each reason', 'rank'),
    ('Let the reasons that an argument', 'rank'),
    ('Decide how much logic and', 'truth'),
    ('Count a reason that two', 'grouping'),
    ('Flag reasons that may make', 'grouping'),
    ('Find out whether each study', 'truth'),
    ('Fact-check the published entries that', 'truth'),
    ('Finish the draft beliefs.', 'conflict costs'),
    ("Choose between the app's two", 'rank'),
    ('Argue the reasons under the', 'party'),
]


def of(task):
    """The goals a task serves, in the order the page lists them, looked up by the task's opening words. An entry of LEFT
    whose task is no longer on the list names nothing and is passed over, so finishing a task never stops a build."""
    named = {k for words, keys in LEFT if task.startswith(words) for k in keys.split()}
    return [k for k in KEYS if k in named]
