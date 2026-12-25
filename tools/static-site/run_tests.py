"""Runs the test suite in parallel, so it costs about as long as its slowest piece rather than the sum.

One process per test module, and one per test class for the three modules that take most of the time
(test_similarity, test_render and test_kialo), started longest first across every core. The classes of test_render
read one build of the site between them (SHARED).

Every piece runs exactly as the old command ran the whole suite (`unittest discover` from the repository
root), so nothing a test assumes about its working directory changes. A split module is checked twice over:
the tests its classes ran must add up to the tests the module holds, so a class-name filter can never drop a
test silently.

    python3 tools/static-site/run_tests.py              every module; exits non-zero if anything fails
    python3 tools/static-site/run_tests.py test_views   only the named modules
"""
import ast, concurrent.futures, json, os, re, subprocess, sys, tempfile, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SPLIT = ('test_similarity', 'test_render', 'test_kialo')
# The class of a split module whose build of the whole site the module's other classes borrow. It is built once and
# each class then runs in a copy (a fork) of the process that built it; each class building its own cost about thirty
# builds of the site a run.
SHARED = {'test_render': 'TestTheRenderedSite'}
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


def share(module, at_once):
    """In a process of its own: builds the site once, then runs each class of the module in a fork of this process,
    `at_once` at a time, printing one line of JSON a class. A fork reads the build and cannot change what another
    class holds in memory."""
    import gc, unittest
    sys.path.insert(0, HERE)
    import test_render
    mod = {'test_render': test_render}[module]
    base = getattr(mod, SHARED[module])
    base.setUpClass()
    base.setUpClass = classmethod(lambda cls: None)
    gc.collect(); gc.freeze()
    waiting, running = classes(module), {}
    while waiting or running:
        while waiting and len(running) < at_once:
            cls, log = waiting.pop(0), tempfile.TemporaryFile('w+')
            sys.stdout.flush()
            pid = os.fork()
            if pid == 0:
                code = 1
                try:
                    os.dup2(log.fileno(), 1); os.dup2(log.fileno(), 2)
                    suite = unittest.defaultTestLoader.loadTestsFromTestCase(getattr(mod, cls))
                    code = 0 if unittest.TextTestRunner(stream=sys.stderr).run(suite).wasSuccessful() else 1
                    sys.stdout.flush(); sys.stderr.flush()
                except BaseException:
                    import traceback
                    traceback.print_exc(); sys.stderr.flush()
                finally:
                    os._exit(code)  # no exit handlers: one of them deletes the build the other classes are reading
            running[pid] = (cls, log, time.time())
        pid, status = os.wait()
        cls, log, began = running.pop(pid)
        log.seek(0); out = log.read(); log.close()
        ran = RAN.findall(out)
        print(json.dumps([cls, status == 0 and bool(ran), int(ran[-1]) if ran else 0, time.time() - began, out]), flush=True)


def shared(module, at_once, report):
    """Runs share() and reports each class as it finishes. A class it never got to is a failure, not a gap."""
    left = classes(module)
    with tempfile.TemporaryFile('w+') as err:
        proc = subprocess.Popen([sys.executable, os.path.abspath(__file__), '--share', module, str(at_once)], cwd=ROOT,
                                stdout=subprocess.PIPE, stderr=err, text=True)
        for line in proc.stdout:
            try: cls, ok, count, took, out = json.loads(line)
            except ValueError: continue
            left.remove(cls)
            report((module, cls), ok, count, took, out)
        code = proc.wait()
        err.seek(0); said = err.read()
    for cls in left: report((module, cls), False, 0, 0.0, f'never ran: the process building the shared site ended with {code}\n{said}')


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
    together = [m for m in wanted if m in SHARED and hasattr(os, 'fork')]
    pieces = ([(m, c) for m in wanted if m in SPLIT and m not in together for c in classes(m)]
              + [(m, None) for m in wanted if m not in SPLIT])
    rank = {m: i for i, m in enumerate(SLOWEST_FIRST)}
    pieces.sort(key=lambda p: rank.get(p[0], len(rank)))
    cores = os.cpu_count() or 2
    # half the cores go to the module that shares a build while it runs beside the rest, all of them when it runs alone
    half = max(1, cores // 2) if pieces else cores
    started = time.time()
    results, counts, lock = [], {}, threading.Lock()

    def report(piece, ok, count, took, out):
        module, cls = piece
        name = f'{module}.{cls}' if cls else module
        with lock:
            print(f'{"ok  " if ok else "FAIL"} {took:7.1f}s  {count:4d} tests  {name}', flush=True)
            results.append((name, ok, out))
            counts[module] = counts.get(module, 0) + count

    helpers = [threading.Thread(target=shared, args=(m, half, report)) for m in together]
    for t in helpers: t.start()
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, cores - half) if together else cores) as pool:
        totals = {m: pool.submit(expected, m) for m in wanted if m in SPLIT}
        for f in concurrent.futures.as_completed([pool.submit(run, p) for p in pieces]): report(*f.result())
        for t in helpers: t.join()
        failed = [(n, out) for n, ok, out in results if not ok]
        for module, future in totals.items():
            want = future.result()
            if want is None or want != counts[module]:
                failed.append((module, f'its classes ran {counts[module]} tests, but the module holds {want}\n'))
    for name, out in failed:
        print(f'\n======== {name} ========\n{out}')
    print(f'\n{sum(counts.values())} tests in {len(results)} pieces, {time.time() - started:.0f}s; '
          f'{"FAILED: " + ", ".join(n for n, _ in failed) if failed else "all passed"}')
    return 1 if failed else 0


if __name__ == '__main__':
    if sys.argv[1:2] == ['--share']: sys.exit(share(sys.argv[2], int(sys.argv[3])))
    sys.exit(main(sys.argv[1:]))
