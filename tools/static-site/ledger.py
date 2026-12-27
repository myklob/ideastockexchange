"""The lines of the tables that intake and the nightly job write: stakes.csv, marks.csv, wars.csv and recounts.csv.

Nobody types these tables, but a person can edit one, and a spreadsheet writes a day its own way when it saves one. A line that has
become something neither program could have written counts for nothing on the site, because a build should not fail on an edit it can
simply decline to count. It is somebody's bet or war all the same, so it is never lost and never passed over where a result hangs on it:

    a reader      leaves it out
    a writer      puts it back as it stands when it writes the table out again (unread)
    the check     on a pull request fails and names it (history.py --lines)
    the nightly   job settles nothing while there is one and ends in an error every night until it has been put right (marks.py): it may be the
                  Score of a day already written down, or a war or a bet that settles by the same Score as another. From then the war or the bet
                  is counted as if nothing had been wrong with it. The record of past Scores stops too while the line is in marks.csv or
                  recounts.csv, which say what each war and bet has met (history.update)

Each table's own module says what its lines are. This one reads them, knows no rule and works out no number."""
import csv, os, re


def lines(path, reads):
    """Every line of a table as (its number in the file, the line as it stands, what `reads` makes of its cells, None for nothing)."""
    if not os.path.exists(path): return []
    with open(path, newline='', encoding='utf-8') as fh: stands = re.split(r'(?<=\n)', fh.read())
    table, out = csv.DictReader(stands), []; table.fieldnames; at = table.line_num
    for d in table:
        out.append((table.line_num, ''.join(stands[at:table.line_num]), reads(d))); at = table.line_num
    return out


def read(path, reads):
    """What `reads` makes of the lines of a table, in order, without the ones it makes nothing of."""
    return [r for _, _, r in lines(path, reads) if r is not None]


def unread(path, reads):
    """The lines of a table that its reader leaves out, as they stand."""
    return ''.join(text if text.endswith('\n') else text + '\n' for _, text, r in lines(path, reads) if r is None)
