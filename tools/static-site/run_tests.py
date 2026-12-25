"""Runs the test suite in parallel, so it costs about as long as its slowest piece rather than the sum.

One process per test module, and one per test class for the three modules that take most of the time
(test_similarity, test_render and test_kialo), started longest first across every core. Run serially the suite takes
about 28 minutes here and 14 to 20 on CI; this is what lets a publish finish before the next merge lands.

Every piece runs exactly as the old command ran the whole suite (`unittest discover` from the repository
root), so nothing a test assumes about its working directory changes. A split module is checked twice over:
the tests its classes ran must add up to the tests the module holds, so a class-name filter can never drop a
test silently.

    python3 tools/static-site/run_tests.py              every module; exits non-zero if anything fails
    python3 tools/static-site/run_tests.py test_views   only the named modules
"""
import ast, concurrent.futures, os, re, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SPLIT = ('test_similarity', 'test_render', 'test_kialo')
SLOWEST_FIRST = ('test_similarity', 'test_render', 'test_kialo', 'test_outline_file', 'test_gates', 'test_engines',
                 'test_intake', 'test_scoring', 'test_contribute', 'test_integrity', 'test_invariants')
RAN = re.compile(r'^Ran (\d+) tests? in', re.M)


def modules():
    return sorted(f[:-3] for f in os.listdir(HERE) if f.startswith('test_') and f.endswith('.py'))


def classes(module):
    with open(os.path.join(HERE, module + '.py')) as f:
        tree = ast.parse(f.read())
    return [n.name for n in tree.body if isinstance(n, ast.ClassDef)]


def discover(module, pattern=None):
    cmd = [sys.executable, '-m', 'unittest', 'discover', '-s', HERE, '-p', module + '.py']
    if pattern:
        cmd += ['-k', pattern]
    return cmd


def run(piece):
    module, cls = piece
    started = time.time()
    proc = subprocess.run(discover(module, f'.{cls}.' if cls else None), cwd=ROOT, capture_output=True, text=True)
    out = proc.stdout + proc.stderr
    ran = RAN.findall(out)
    count = int(ran[-1]) if ran else 0
    # unittest exits 5 when a filter matches nothing: a helper class with no tests of its own.
    ok = proc.returncode == 0 or (cls is not None and proc.returncode == 5 and count == 0)
    return piece, ok, count, time.time() - started, out


def expected(module):
    code = ('import sys, unittest; sys.path.insert(0, sys.argv[1]); '
            'print(unittest.defaultTestLoader.discover(sys.argv[1], pattern=sys.argv[2]).countTestCases())')
    proc = subprocess.run([sys.executable, '-c', code, HERE, module + '.py'], cwd=ROOT, capture_output=True, text=True)
    return int(proc.stdout.strip()) if proc.returncode == 0 and proc.stdout.strip().isdigit() else None


def main(argv):
    wanted = argv or modules()
    unknown = [m for m in wanted if m not in modules()]
    if unknown:
        sys.exit(f'no such test module: {", ".join(unknown)}')
    pieces = [(m, c) for m in wanted if m in SPLIT for c in classes(m)] + [(m, None) for m in wanted if m not in SPLIT]
    rank = {m: i for i, m in enumerate(SLOWEST_FIRST)}
    pieces.sort(key=lambda p: rank.get(p[0], len(rank)))
    started = time.time()
    results, counts = [], {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=os.cpu_count() or 2) as pool:
        totals = {m: pool.submit(expected, m) for m in wanted if m in SPLIT}
        for piece, ok, count, took, out in pool.map(run, pieces):
            module, cls = piece
            name = f'{module}.{cls}' if cls else module
            print(f'{"ok  " if ok else "FAIL"} {took:7.1f}s  {count:4d} tests  {name}', flush=True)
            results.append((name, ok, out))
            counts[module] = counts.get(module, 0) + count
        failed = [(n, out) for n, ok, out in results if not ok]
        for module, future in totals.items():
            want = future.result()
            if want is None or want != counts[module]:
                failed.append((module, f'its classes ran {counts[module]} tests, but the module holds {want}\n'))
    for name, out in failed:
        print(f'\n======== {name} ========\n{out}')
    print(f'\n{sum(counts.values())} tests in {len(pieces)} pieces, {time.time() - started:.0f}s; '
          f'{"FAILED: " + ", ".join(n for n, _ in failed) if failed else "all passed"}')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
