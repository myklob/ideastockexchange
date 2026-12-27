"""The site as files a game or any other program reads: every belief's Score, and every war of ideas.

The owner's request (December 2026): "an API that would let people have a 'war of ideas' that allows them to start
from scratch with today's belief score (about god or anything else) and if the score goes up their game's player's
strength score would go up." And from an early note of his: "maybe once a day, your game would download the strengths
for your character from our database."

The site has no server, so the API is files, written again at every build under api/v1/ and served to any origin.
A game reads a war's file, or the list of every war (once a day is enough), and takes each side's Player strength
from it (wars.py is the rule). A game that would rather keep its own starting line for each player reads
history.json and keeps the belief's steady_score on the day a player started. Its Change is steady_score now less that
one: every change in how Scores are counted is already left out of both (recount.py), as a war leaves them out.

v1 is a promise: an address or a field under api/v1/ is never removed or renamed and never changes what it means.
A field may be added. A change that would break a program that reads v1 goes under api/v2/ instead. ADDRESSES and
the field lists below are what api.html shows, and test_wars.py holds them to the files, so the page cannot describe
a field a file does not carry or miss one it does.

A war's `change`, and the formula that says it, took their present meaning in the last days of December 2026, when what a change
in how Scores are counted did was first left out. No war had been started by then, so no file had ever carried the field. From the
first war on the promise holds for it as for the rest. It holds for the address of a war too: a war goes on having its file when the
page it is over is folded into another or gone.

Nothing here is read by any scorer, and this module computes no number: it is handed every one."""
import wars as WARS

VERSION = 'v1'
DIR = f'api/{VERSION}/'
NAME = 'Idea Stock Exchange API'

# every address under api/v1/: (address, what it holds). {war} is a war's number and {key} a page's key.
ADDRESSES = [
    ('index.json', 'Where everything is: every address here, the rule for Player strength with its numbers, and the form that starts a war.'),
    ('beliefs.json', 'Every belief with its Score.'),
    ('history.json', 'Every belief with its Score on each day it changed, back to the first day of the site&rsquo;s tables, and its steady_score: the '
                     'number for a game to keep, which a change in how Scores are counted does not move.'),
    ('wars.json', 'Every war of ideas with its numbers, running wars first.'),
    ('wars/{war}.json', 'One war of ideas.'),
]
EVERY_FILE = [
    ('built_from', 'The revision of the site&rsquo;s tables the file was worked out from.'),
    ('built_on', 'The day of that revision, as YYYY-MM-DD. The numbers are as of that day.'),
]
# what the list of wars and a war's own file carry beside the war, and what its own file alone carries
WITH_A_WAR = [('strength_rule', 'The rule for Player strength, as index.json gives it.')]
ITS_OWN_FILE = [
    ('added', 'What was filed on the belief, or on a page beneath it, while the war ran: what was filed on the belief itself first, then a step '
              'beneath it and so on, the heaviest first at each step. Each has key (its own page, or null), '
              'statement, kind (reason, finding, prediction or interest), side (the side of the war it was filed for: for, against, or both when '
              'reasons on each side rest on the page it was filed on), '
              'listed_on (the key of the page it was filed on), total_score (what it counts for on that page, or null), and added_by and '
              'added (the GitHub account that filed it and the day, each null where the tables hold none). Empty once the page the war is over is gone or folded into another. '
              'In the war&rsquo;s own file only.'),
]
INDEX_FIELDS = [
    ('name', 'What this is.'), ('version', 'v1.'), ('site', 'The address every page sits under.'),
    ('explained', 'The page that explains these files.'),
    ('beliefs', 'The address of every belief with its Score.'),
    ('history', 'The address of every belief with its Score on each day it changed and its steady_score.'), ('wars', 'The address of every war of ideas.'),
    ('war', 'The address of one war, with {war} where its number goes.'),
    ('page', 'The address of everything worked out for one page, with {key} where the page&rsquo;s key goes. It serves a claim as well as a belief.'),
    ('strength_rule', 'The rule for Player strength: base, per_point, floor and the formula in words.'),
    ('start_a_war', 'The form that starts a war, with {key} where the page&rsquo;s key goes.'),
]
BELIEF_FIELDS = [
    ('key', 'The belief&rsquo;s key: the last part of its page&rsquo;s address.'),
    ('statement', 'The belief in words.'),
    ('score', 'Its Score, to the two decimals its page shows: everything filed for it less everything filed against it.'),
    ('truth', 'Its truth score, from 0 to 1.'),
    ('topic', 'The topic it is filed under, or null.'),
    ('complete', 'false for a draft, which still lacks a part a complete page has.'),
    ('page', 'Its page.'), ('data', 'Everything worked out for its page, as data.'),
    ('start_a_war', 'The form that starts a war of ideas over it, filled in.'),
]
# what the file of every belief's past Scores carries beside them
WITH_THE_HISTORY = [('first_day', 'The first day recorded, as YYYY-MM-DD.'), ('last_day', 'The last day recorded. A Score that did not change after its last day here still held at the end of this one.')]
HISTORY_FIELDS = [
    ('key', 'The belief&rsquo;s key.'),
    ('scores', 'Each day its Score came out different from the day before, oldest first, as day and score: the Score at the end of that day, in UTC, '
               'to two decimals. It holds until the next day listed. score is null from a day the page was gone, and the list is empty until '
               'the day after a belief was filed.'),
    ('steady_score', 'The Score at the end of last_day with every change in how Scores are counted since December 2026 left out, so it moves only with '
                     'what is filed on the belief or beneath it. It is for a game that keeps a belief&rsquo;s number from the day a character was made and reads it again later: '
                     'compare it only with itself. null until the day after a belief was filed. A belief that is gone is no longer in the file.'),
]
WAR_FIELDS = [
    ('war', 'The war&rsquo;s number.'),
    ('state', 'running, or ended once the Score for its last day has been written down.'),
    ('started', 'The day it started, as YYYY-MM-DD.'),
    ('ends', 'Its last day, or null for a war with none.'),
    ('belief', 'What the war is over: key, statement, kind (belief or claim), page and data. key never changes. When that page is folded into another that '
               'says the same, the other four are that one&rsquo;s, and when it is gone they are null.'),
    ('score_at_start', 'The page&rsquo;s Score on the day the war started.'),
    ('score', 'The Score the war is compared with: the page&rsquo;s Score as of built_on while the war runs, and its Score on the last day once the war has ended. null when the page was gone on that day, and while the war runs once the page is gone or folded into another.'),
    ('change', 'How far the Score has moved: score less score_at_start, both at two decimals, less what each of rule_changes did to it (its to less its from). What was '
               'filed before such a change stays as it was counted then, so this can differ from the distance between two days of history.json. null when score is.'),
    ('rule_changes', 'What each change in how Scores are counted did to the page&rsquo;s Score while the war ran, oldest first: day (the day the change was put there), and '
                     'from and to (the Score of the same tables as it was counted before the change and as it is counted since). Empty until one has moved the Score.'),
    ('player_strength', 'for and against: each side&rsquo;s Player strength, a whole number. null when score is.'),
    ('started_by', 'The GitHub account that started it, or null.'),
    ('page', 'The war&rsquo;s page.'), ('data', 'The address of this war as data.'),
]


def start_a_war(new_issue, key='{key}'):
    """The address of the form that starts a war over a page, with the page filled in."""
    return f'{new_issue}?template=war.yml&labels=war&page={key}'


def files(site, new_issue, built_from, built_on, beliefs, wars, days=(), added=None):
    """Every file under api/v1/, as {path under the site: data}. `beliefs` is one dict a belief with key, statement,
    score, truth, topic, complete, history, its [(day, Score)], and steady, the last of those with every change in how Scores
    are counted left out; `wars` is every war as wars.as_json gives it, in the order the list shows them; `days` is every day
    the record of past Scores was worked out for; `added` is what was filed while each war ran, {war: [entry]}."""
    stamp = {'built_from': built_from, 'built_on': built_on}
    at = site + DIR
    out = {
        DIR + 'index.json': dict(
            name=NAME, version=VERSION, **stamp, site=site, explained=site + 'api.html', beliefs=at + 'beliefs.json', history=at + 'history.json',
            wars=at + 'wars.json', war=at + 'wars/{war}.json', page=site + 'p/{key}.json',
            strength_rule=WARS.rule_json(), start_a_war=start_a_war(new_issue)),
        DIR + 'beliefs.json': dict(stamp, beliefs=[
            dict(key=b['key'], statement=b['statement'], score=b['score'], truth=b['truth'], topic=b['topic'], complete=b['complete'],
                 page=f'{site}p/{b["key"]}.html', data=f'{site}p/{b["key"]}.json', start_a_war=start_a_war(new_issue, b['key']))
            for b in beliefs]),
        DIR + 'history.json': dict(stamp, first_day=days[0] if days else None, last_day=days[-1] if days else None, beliefs=[
            dict(key=b['key'], scores=[dict(day=d, score=v) for d, v in b['history']], steady_score=b['steady']) for b in beliefs]),
        DIR + 'wars.json': dict(stamp, strength_rule=WARS.rule_json(), wars=list(wars)),
    }
    for w in wars:
        out[f'{DIR}wars/{w["war"]}.json'] = dict(stamp, strength_rule=WARS.rule_json(), **w, added=(added or {}).get(w['war'], []))
    return out
