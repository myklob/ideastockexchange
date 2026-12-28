"""Which assertions in the test suite never run?

A test suite reports how many tests passed, which is not the same as how much was checked. An assertion inside
a loop over a collection that turns out to be empty, or in a branch the corpus never reaches, reads in the file
exactly like one that can fail, counts as a passing test, and checks nothing at all. The suite goes green and
the property is unverified.

This is not hypothetical here and it is the same failure the SQL port and the duplicate detector had in a
different costume: a check that can only pass. Two were found the first time this ran. The sensitivity suite
asserted that no input is reported as flipping a page unless its range straddles the line, and every belief in
the published corpus sits on the neutral line with nothing decisive beneath it, so no row carried a flip value
and the assertion never executed. The range readout asserted that the structural check stays silent when every
priced row states a range, and no row in the corpus states one. Both now run against a corpus built to reach
them, and each ends by asserting it reached them.

Runs the whole suite through run_tests.py, and each process it starts writes down every call a test file makes, once
(RECORDER, on sys.monitoring, so Python 3.12 or later). What is counted is the call and not its line, so an assertion
on the line of its own `if` or `for` is named too when it is skipped. A line tracer, as this was until December 2026,
could not tell and took an hour or more on CI; this costs what the suite costs. That is still why it is a script with
a workflow of its own rather than a test or a publish step.

    python3 check_assertions.py          exits non-zero and names every assertion that did not run
"""
import ast, os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = 'ISE_ASSERTIONS'

# sitecustomize.py of a folder put first on PYTHONPATH, so every Python process a run starts loads it, forks included
RECORDER = '''
import os, sys
M, TOOL = sys.monitoring, 1
OUT = os.open(os.environ['ISE_ASSERTIONS'], os.O_WRONLY | os.O_APPEND | os.O_CREAT)
at = {}
def start(code, _):
    name = os.path.basename(code.co_filename)
    if name.startswith('test_') and name.endswith('.py'): M.set_local_events(TOOL, code, M.events.CALL)
    return M.DISABLE
def call(code, offset, *_):
    if code not in at: at[code] = list(code.co_positions())
    line, _, col, _ = at[code][offset // 2]
    os.write(OUT, f'{code.co_filename}:{line}:{col}\\n'.encode())
    return M.DISABLE
M.use_tool_id(TOOL, 'check_assertions')
M.register_callback(TOOL, M.events.PY_START, start)
M.register_callback(TOOL, M.events.CALL, call)
M.set_events(TOOL, M.events.PY_START)
'''


def assertions_in(directory):
    """Every assertion call inside a test method: where it starts, and where its name does, since a call broken over lines
    is recorded at its name."""
    out = {}
    for fn in sorted(f for f in os.listdir(directory) if f.startswith('test_') and f.endswith('.py')):
        path = os.path.abspath(os.path.join(directory, fn))
        with open(path, encoding='utf-8') as fh: tree = ast.parse(fh.read())
        for fdef in [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name.startswith('test_')]:
            for n in ast.walk(fdef):
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr.startswith('assert'):
                    name = (n.func.end_lineno, n.func.end_col_offset - len(n.func.attr.encode()))
                    out[path, n.lineno, n.col_offset] = (name, fdef.name, n.func.attr)
    return out


def run(directory=HERE):
    """(the suite's exit code, what it printed, how many assertions there are, those that never ran)."""
    targets = assertions_in(directory)
    with tempfile.TemporaryDirectory(prefix='ise-assertions-') as d:
        with open(os.path.join(d, 'sitecustomize.py'), 'w') as fh: fh.write(RECORDER)
        ran = os.path.join(d, 'ran')
        env = dict(os.environ, PYTHONPATH=os.pathsep.join(x for x in (d, os.environ.get('PYTHONPATH')) if x), **{OUT: ran})
        cmd = [os.path.join(HERE, 'run_tests.py')] if directory == HERE else ['-m', 'unittest', 'discover', '-s', directory, '-p', 'test_*.py']
        proc = subprocess.run([sys.executable, *cmd], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        with open(ran, encoding='utf-8') as fh: hit = set(fh.read().split('\n'))
    never = [(path, line, test, kind) for (path, line, col), (name, test, kind) in targets.items()
             if f'{path}:{line}:{col}' not in hit and '%s:%d:%d' % (path, *name) not in hit]
    return proc.returncode, proc.stdout, len(targets), sorted(never)


if __name__ == '__main__':
    if sys.version_info < (3, 12): sys.exit('this needs Python 3.12 or later, which can tell a call from the line it stands on')
    code, said, total, never = run(os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else HERE)
    if code:
        print(said + '\nfix the suite before asking what it checked')
        sys.exit(1)
    if never:
        print(f'{len(never)} of {total} assertions never ran, though every test passed. Each of these reads as a check and is not one:')
        for path, line, test, kind in never: print(f'  {os.path.basename(path)}:{line}  {kind} in {test}')
        sys.exit(1)
    print(f'all {total} assertions ran. ' + (re.findall(r'^\d+ tests in .*|^Ran .*', said, re.M) or [''])[-1])
