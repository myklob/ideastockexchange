"""A practice copy of what reader accounts run on, for the tests and for trying the sign-in by hand.

The published site keeps accounts in a Supabase project: its sign-in service (the open-source GoTrue), its data API
(PostgREST) and a PostgreSQL database holding signin.sql. None of that can be reached from a test, so this starts
the same three parts on the machine it runs on:

  Postgres   a throwaway PostgreSQL with the roles a Supabase project has, and signin.sql loaded into it
  Api        the data API's one door the site uses, POST /rest/v1/rpc/<function>, answered the way PostgREST answers
             it: the caller's token is checked, the database role is switched to the one the token names, the
             token's claims are set for the transaction and the function is called with the JSON body as its
             named arguments
  sign-in    with no sign-in service, auth.users and auth.uid() are stood in for and a test mints its own tokens
             (mint); with the service's binary (--auth), the real one runs behind /auth/v1 and its emails are kept
             in memory, so a browser can sign in with a code

    python3 signin_rig.py --site <built site> [--auth <path to the GoTrue binary>]

serves a built site with accounts switched on against the practice copy, and says where to open it.

Nothing here is used by the build or read by any score.
"""
import base64, glob, hashlib, hmac, http.server, json, os, pwd, re, shutil, socket, socketserver, subprocess, sys, tempfile, threading, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
SQL = os.path.join(HERE, 'signin.sql')
SECRET = 'practice-secret-practice-secret-practice-32'
KEY = 'practice-publishable-key'

# the roles of a Supabase project, and its habit of opening every new table and function in public to the API roles
ROLES = """
create role anon nologin noinherit;
create role authenticated nologin noinherit;
create role service_role nologin noinherit bypassrls;
create role authenticator login noinherit;
grant anon, authenticated, service_role to authenticator;
create role supabase_auth_admin noinherit createrole login;
create schema if not exists auth authorization supabase_auth_admin;
grant create on database postgres to supabase_auth_admin;
alter role supabase_auth_admin set search_path = 'auth';
grant usage on schema public to anon, authenticated, service_role;
grant usage on schema auth to anon, authenticated, service_role;
alter default privileges in schema public grant all on tables to anon, authenticated, service_role;
alter default privileges in schema public grant all on functions to anon, authenticated, service_role;
alter default privileges in schema public grant all on sequences to anon, authenticated, service_role;
"""

# what signin.sql needs of the sign-in service when the service itself is not running: its table of users and the
# function that says who is asking, word for word as the service defines it
STAND_IN = """
create table auth.users (id uuid primary key, email text);
create or replace function auth.uid() returns uuid language sql stable as $$
  select coalesce(nullif(current_setting('request.jwt.claim.sub', true), ''),
                  (nullif(current_setting('request.jwt.claims', true), '')::jsonb ->> 'sub'))::uuid
$$;
"""

MAIL = '<p>Your code is <b id="code">{{ .Token }}</b></p><p><a id="link" href="{{ .ConfirmationURL }}">Sign in</a></p>'


def bindir():
    """Where PostgreSQL's own programs are, or None when the machine has none."""
    at = shutil.which('initdb')
    if at: return os.path.dirname(at)
    found = sorted(glob.glob('/usr/lib/postgresql/*/bin/initdb'), key=lambda p: [int(n) for n in re.findall(r'\d+', p)])
    return os.path.dirname(found[-1]) if found else None


def free_port():
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


def b64(raw):
    return base64.urlsafe_b64encode(raw).rstrip(b'=').decode()


def unb64(text):
    return base64.urlsafe_b64decode(text + '=' * (-len(text) % 4))


def mint(sub, secret=SECRET, role='authenticated', life=3600, email=None):
    """A token as the sign-in service signs one, for a test that needs a signed-in reader without the service."""
    head = b64(json.dumps({'alg': 'HS256', 'typ': 'JWT'}).encode())
    body = b64(json.dumps({'sub': sub, 'role': role, 'aud': 'authenticated', 'exp': int(time.time()) + life, 'email': email or sub[:8] + '@practice.test'}).encode())
    return f'{head}.{body}.' + b64(hmac.new(secret.encode(), f'{head}.{body}'.encode(), hashlib.sha256).digest())


def claims_of(token, secret=SECRET):
    """The claims of a token this secret signed and that has not run out, or None."""
    try:
        head, body, sig = token.split('.')
        if not hmac.compare_digest(unb64(sig), hmac.new(secret.encode(), f'{head}.{body}'.encode(), hashlib.sha256).digest()): return None
        claims = json.loads(unb64(body))
        return claims if claims.get('exp', 0) > time.time() else None
    except Exception:
        return None


class Refused(Exception):
    """The database refused a statement: `code` is its SQLSTATE and the message is the database's own."""
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


class Postgres:
    """A PostgreSQL started for one run and thrown away after it."""

    def __init__(self, auth=False):
        self.bin = bindir()
        if not self.bin: raise RuntimeError('no PostgreSQL on this machine')
        self.root = os.geteuid() == 0
        self.base = tempfile.mkdtemp(prefix='ise-acct-')
        os.chmod(self.base, 0o711)
        self.data = os.path.join(self.base, 'data')
        os.mkdir(self.data, 0o700)
        if self.root: shutil.chown(self.data, 'postgres', 'postgres')
        self.port = free_port()
        self._own([os.path.join(self.bin, 'initdb'), '-D', self.data, '-U', 'postgres', '-A', 'trust', '--locale=C', '-E', 'UTF8'])
        self._own([os.path.join(self.bin, 'pg_ctl'), '-D', self.data, '-w', '-l', os.path.join(self.data, 'log'), '-o',
                   f'-p {self.port} -c listen_addresses=127.0.0.1 -c unix_socket_directories={self.data} -c fsync=off', 'start'])
        self.run(ROLES)
        if not auth:
            self.run(STAND_IN)
            self.load()

    def _own(self, cmd):
        """PostgreSQL will not run as root, so on a machine where the tests do, it runs as the postgres user."""
        if self.root: cmd = ['runuser', '-u', 'postgres', '--'] + cmd
        r = subprocess.run(cmd, capture_output=True, text=True, cwd=self.base)
        if r.returncode: raise RuntimeError(' '.join(cmd) + '\n' + r.stdout + r.stderr)

    def load(self):
        with open(SQL, encoding='utf-8') as fh: self.run(fh.read())

    def run(self, sql, user='postgres', variables=None):
        """Run statements and return the rows the last one gave, each a list of text. A refusal raises Refused."""
        cmd = ['psql', '-h', '127.0.0.1', '-p', str(self.port), '-U', user, '-d', 'postgres', '-X', '-q', '-A', '-t', '-F', '\x1f',
               '-v', 'ON_ERROR_STOP=1', '-v', 'VERBOSITY=verbose']
        for k, v in (variables or {}).items(): cmd += ['-v', f'{k}={v}']
        r = subprocess.run([os.path.join(self.bin, 'psql')] + cmd[1:], input=sql, capture_output=True, text=True)
        if r.returncode:
            m = re.search(r'ERROR:\s+(\w{5}):\s+(.*)', r.stderr)
            raise Refused(m.group(1) if m else '', m.group(2) if m else r.stderr.strip())
        return [line.split('\x1f') for line in r.stdout.split('\n') if line != '']      # not splitlines: a name may hold a line separator

    def ask(self, sql, sub=None, role=None, claims=None):
        """One statement as the data API would run it for a caller: as the API's own login, switched to the caller's
        role, with the caller's claims set for the transaction. `sub` alone is a signed-in reader; neither is a visitor."""
        role = role or ('authenticated' if sub else 'anon')
        claims = claims if claims is not None else ({'sub': sub, 'role': role} if sub else {'role': role})
        rows = self.run("begin;\nset local role :\"role\";\nselect set_config('request.jwt.claims', :'claims', true) \\gset skip_\n"
                        + sql.rstrip().rstrip(';') + ';\ncommit;', user='authenticator',
                        variables={'role': role, 'claims': json.dumps(claims)})
        return rows

    def user(self, sub, email=None):
        """A row in the sign-in service's table of users, as a sign-in would leave one."""
        self.run("insert into auth.users (id, email) values (:'sub', :'email') on conflict do nothing", variables={'sub': sub, 'email': email or sub[:8] + '@practice.test'})

    def stop(self):
        try: self._own([os.path.join(self.bin, 'pg_ctl'), '-D', self.data, '-m', 'immediate', 'stop'])
        except Exception: pass
        shutil.rmtree(self.base, ignore_errors=True)


# how PostgREST answers what the database refuses (its documentation, Errors: "PostgreSQL error codes")
def status_of(code, signed_in):
    if code == '42501': return 403 if signed_in else 401
    if code in ('23503', '23505'): return 409
    if code == '42883': return 404
    if code.startswith('P0') or code.startswith('22') or code.startswith('23'): return 400
    return 500


class Api:
    """The data API and, with `auth` the address of a running sign-in service, that service behind /auth/v1."""

    def __init__(self, db, auth=None, secret=SECRET, key=KEY):
        self.db, self.auth, self.secret, self.key, self.mail, self.calls = db, auth, secret, key, [], []
        self.port = free_port()
        api = self

        class Handler(http.server.BaseHTTPRequestHandler):
            protocol_version = 'HTTP/1.1'

            def log_message(self, *a): pass

            def answer(self, status, body=None, headers=()):
                raw = b'' if body is None else (body if isinstance(body, bytes) else json.dumps(body).encode())
                self.send_response(status)
                sent = {k.lower() for k, _ in headers}
                for k, v in headers: self.send_header(k, v)
                if 'access-control-allow-origin' not in sent:
                    self.send_header('Access-Control-Allow-Origin', '*')
                    self.send_header('Access-Control-Allow-Headers', 'apikey, authorization, content-type, x-client-info, x-supabase-api-version')
                    self.send_header('Access-Control-Allow-Methods', 'GET, POST, PUT, PATCH, DELETE, OPTIONS')
                if 'content-type' not in sent and body is not None: self.send_header('Content-Type', 'application/json; charset=utf-8')
                self.send_header('Content-Length', str(len(raw)))
                self.end_headers()
                try: self.wfile.write(raw)
                except (BrokenPipeError, ConnectionResetError): pass          # a browser that left the page before the answer

            def do_OPTIONS(self): self.answer(204)
            def do_GET(self): self.route()
            def do_POST(self): self.route()
            def do_PUT(self): self.route()
            def do_DELETE(self): self.route()

            def route(self):
                body = self.rfile.read(int(self.headers.get('Content-Length') or 0))
                path = self.path.split('?')[0]
                if path == '/_mail':
                    return self.answer(200, api.mail)
                # a link in an email and a return from another sign-in service are opened by a browser, which sends no
                # key: the hosted service leaves these three addresses open for that reason
                opened = self.command == 'GET' and path.split('?')[0] in ('/auth/v1/verify', '/auth/v1/callback', '/auth/v1/authorize')
                if not opened and self.headers.get('apikey') != api.key:
                    return self.answer(401, {'message': 'No API key found in request'})
                if path.startswith('/auth/v1/') and api.auth:
                    return self.forward(body)
                m = re.fullmatch(r'/rest/v1/rpc/(\w+)', path)
                if not m or self.command != 'POST': return self.answer(404, {'message': 'not found'})
                status, out = api.call(m.group(1), body, self.headers.get('Authorization', ''))
                self.answer(status, b'null' if out is None and status == 200 else out)        # as the data API words no answer

            def forward(self, body):
                req = urllib.request.Request(api.auth + self.path[len('/auth/v1'):], data=body or None, method=self.command)
                for k in ('Authorization', 'Content-Type', 'apikey', 'X-Client-Info'):
                    if self.headers.get(k): req.add_header(k, self.headers[k])
                opener = urllib.request.build_opener(NoRedirect)
                try: r = opener.open(req, timeout=30)
                except urllib.error.HTTPError as e: r = e
                keep = [(k, v) for k, v in r.headers.items() if k.lower() in ('content-type', 'location')]
                self.answer(r.status if hasattr(r, 'status') else r.code, r.read(), keep)

        class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
            daemon_threads = True
            allow_reuse_address = True

        self.server = Server(('127.0.0.1', self.port), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f'http://127.0.0.1:{self.port}'

    def call(self, name, body, authorization):
        """POST /rest/v1/rpc/<name>: (status, JSON). The body's keys are the function's named arguments."""
        token = authorization[7:] if authorization.lower().startswith('bearer ') else ''
        claims = None if not token or token == self.key else claims_of(token, self.secret)
        if token and token != self.key and claims is None: return 401, {'code': 'PGRST301', 'message': 'JWT expired'}
        claims = claims or {'role': 'anon'}
        try: given = json.loads(body or b'{}')
        except ValueError: return 400, {'code': 'PGRST102', 'message': 'Error in $: not enough input'}
        if not isinstance(given, dict): return 400, {'code': 'PGRST102', 'message': 'the body is not an object'}
        self.calls.append((name, given, claims.get('sub')))
        types = self.db.run("select a.name, a.type from pg_proc p, unnest(p.proargnames, p.proargtypes::regtype[]::text[]) as a(name, type) "
                            "where p.pronamespace = 'public'::regnamespace and p.proname = :'fn'", variables={'fn': name})
        known = dict(types)
        if not self.db.run("select 1 from pg_proc where pronamespace = 'public'::regnamespace and proname = :'fn'", variables={'fn': name}) or set(given) - set(known):
            return 404, {'code': 'PGRST202', 'message': f'Could not find the function public.{name} in the schema cache'}
        args = ', '.join(f'"{k}" => x."{k}"' for k in given)
        record = ', '.join(f'"{k}" {known[k]}' for k in given)
        sql = f'select public."{name}"({args})::text' + (f" from json_to_record(:'body'::json) as x({record})" if given else '')
        try:
            rows = self.db.run("begin;\nset local role :\"role\";\nselect set_config('request.jwt.claims', :'claims', true) \\gset skip_\n" + sql + ';\ncommit;',
                               user='authenticator', variables={'role': claims.get('role', 'anon'), 'claims': json.dumps(claims), 'body': json.dumps(given)})
        except Refused as e:
            return status_of(e.code, 'sub' in claims), {'code': e.code, 'message': str(e), 'details': None, 'hint': None}
        text = rows[-1][0] if rows and rows[-1] else ''
        try: return 200, json.loads(text) if text else None
        except ValueError: return 200, text                     # a function that answers in plain text

    def stop(self):
        self.server.shutdown()
        self.server.server_close()


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k): return None


class Mailbox:
    """An SMTP server that keeps what it is sent, so the sign-in service's emails can be read in place of an inbox."""

    def __init__(self, into):
        self.port = free_port()
        box = into

        class Handler(socketserver.StreamRequestHandler):
            def handle(self):
                say = lambda line: self.wfile.write((line + '\r\n').encode())
                say('220 practice ESMTP')
                to, data = [], None
                while True:
                    line = self.rfile.readline()
                    if not line: return
                    word = line.decode('utf-8', 'replace').strip()
                    up = word.upper()
                    if data is not None:
                        if word == '.':
                            box.append({'to': to, 'body': _decoded('\n'.join(data))})
                            to, data = [], None
                            say('250 kept')
                        else: data.append(word[1:] if word.startswith('..') else word)
                    elif up.startswith('EHLO') or up.startswith('HELO'): say('250-practice'); say('250 AUTH PLAIN LOGIN')
                    elif up.startswith('AUTH PLAIN'): say('235 ok')
                    elif up.startswith('AUTH LOGIN'): say('334 VXNlcm5hbWU6'); self.rfile.readline(); say('334 UGFzc3dvcmQ6'); self.rfile.readline(); say('235 ok')
                    elif up.startswith('RCPT TO'): to.append(re.sub(r'.*<(.*)>.*', r'\1', word)); say('250 ok')
                    elif up.startswith('DATA'): data = []; say('354 go on')
                    elif up.startswith('QUIT'): say('221 bye'); return
                    else: say('250 ok')

        class Server(socketserver.ThreadingMixIn, socketserver.TCPServer):
            daemon_threads = True
            allow_reuse_address = True

        self.server = Server(('127.0.0.1', self.port), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def stop(self):
        self.server.shutdown()
        self.server.server_close()


def _decoded(message):
    """The text of an email whose body was sent as quoted-printable or base64."""
    import email
    msg = email.message_from_string(message)
    parts = [p for p in msg.walk() if not p.is_multipart()]
    return '\n'.join((p.get_payload(decode=True) or b'').decode('utf-8', 'replace') for p in parts)


class SignIn:
    """The real sign-in service, run from its binary against the practice database, with its emails kept in `mail`."""

    def __init__(self, binary, db, api_port, site, mail_port, template):
        self.port = free_port()
        db.run("alter role supabase_auth_admin password 'practice'")
        env = dict(os.environ, **{
            'GOTRUE_JWT_SECRET': SECRET, 'GOTRUE_JWT_EXP': '3600', 'GOTRUE_JWT_AUD': 'authenticated', 'GOTRUE_JWT_DEFAULT_GROUP_NAME': 'authenticated',
            'GOTRUE_JWT_ADMIN_ROLES': 'supabase_admin,service_role', 'GOTRUE_DB_DRIVER': 'postgres', 'DB_NAMESPACE': 'auth',
            'DATABASE_URL': f'postgres://supabase_auth_admin:practice@127.0.0.1:{db.port}/postgres',
            'API_EXTERNAL_URL': f'http://127.0.0.1:{api_port}/auth/v1', 'GOTRUE_API_HOST': '127.0.0.1', 'PORT': str(self.port),
            'GOTRUE_SITE_URL': site, 'GOTRUE_URI_ALLOW_LIST': site + '**', 'GOTRUE_DISABLE_SIGNUP': 'false',
            'GOTRUE_EXTERNAL_EMAIL_ENABLED': 'true', 'GOTRUE_EXTERNAL_PHONE_ENABLED': 'false', 'GOTRUE_MAILER_AUTOCONFIRM': 'false',
            'GOTRUE_MAILER_OTP_LENGTH': '6', 'GOTRUE_MAILER_OTP_EXP': '3600', 'GOTRUE_SMTP_HOST': '127.0.0.1', 'GOTRUE_SMTP_PORT': str(mail_port),
            'GOTRUE_SMTP_USER': 'practice', 'GOTRUE_SMTP_PASS': 'practice', 'GOTRUE_SMTP_ADMIN_EMAIL': 'signin@practice.test',
            'GOTRUE_SMTP_MAX_FREQUENCY': '1s', 'GOTRUE_RATE_LIMIT_EMAIL_SENT': '100000', 'GOTRUE_RATE_LIMIT_OTP': '100000',
            'GOTRUE_RATE_LIMIT_VERIFY': '100000', 'GOTRUE_RATE_LIMIT_TOKEN_REFRESH': '100000',
            'GOTRUE_MAILER_URLPATHS_CONFIRMATION': '/auth/v1/verify', 'GOTRUE_MAILER_URLPATHS_INVITE': '/auth/v1/verify',
            'GOTRUE_MAILER_URLPATHS_RECOVERY': '/auth/v1/verify', 'GOTRUE_MAILER_URLPATHS_EMAIL_CHANGE': '/auth/v1/verify',
            'GOTRUE_MAILER_TEMPLATES_MAGIC_LINK': template, 'GOTRUE_MAILER_TEMPLATES_CONFIRMATION': template, 'GOTRUE_LOG_LEVEL': 'warn'})
        r = subprocess.run([binary, 'migrate'], env=env, capture_output=True, text=True)
        if r.returncode: raise RuntimeError('the sign-in service could not set up its tables\n' + r.stdout[-2000:] + r.stderr[-2000:])
        db.run('grant usage on schema auth to postgres; grant all on all tables in schema auth to postgres')
        db.load()
        self.log = open(os.path.join(db.base, 'auth.log'), 'w')
        self.proc = subprocess.Popen([binary, 'serve'], env=env, stdout=self.log, stderr=subprocess.STDOUT)
        self.url = f'http://127.0.0.1:{self.port}'
        for _ in range(100):
            try:
                urllib.request.urlopen(self.url + '/health', timeout=1)
                return
            except Exception: time.sleep(0.1)
        raise RuntimeError('the sign-in service did not start')

    def stop(self):
        self.proc.terminate()
        try: self.proc.wait(5)
        except Exception: self.proc.kill()
        self.log.close()


class Site:
    """A folder of built pages served over HTTP, with the practice email template beside them."""

    def __init__(self, folder):
        self.port = free_port()

        class Handler(http.server.SimpleHTTPRequestHandler):
            def __init__(self, *a, **k): super().__init__(*a, directory=folder, **k)
            def log_message(self, *a): pass
            def do_GET(self):
                if self.path == '/_mail.html':
                    raw = MAIL.encode()
                    self.send_response(200); self.send_header('Content-Type', 'text/html'); self.send_header('Content-Length', str(len(raw))); self.end_headers()
                    return self.wfile.write(raw)
                return super().do_GET()

        class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
            daemon_threads = True
            allow_reuse_address = True

        self.server = Server(('127.0.0.1', self.port), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f'http://127.0.0.1:{self.port}/'

    def stop(self):
        self.server.shutdown()
        self.server.server_close()


class Practice:
    """Everything at once: the database, the data API and, with the sign-in service's binary, real sign-in by email
    for the pages in `folder`. `config` is what the pages are told (data/signin.json)."""

    def __init__(self, folder=None, auth_bin=None):
        self.parts = []
        self.db = self._keep(Postgres(auth=bool(auth_bin)))
        self.site = self._keep(Site(folder)) if folder else None
        self.api = Api(self.db)
        self.parts.append(self.api)
        self.signin = None
        if auth_bin:
            self.box = self._keep(Mailbox(self.api.mail))
            self.signin = self._keep(SignIn(auth_bin, self.db, self.api.port, self.site.url if self.site else 'http://127.0.0.1/', self.box.port,
                                            (self.site.url if self.site else 'http://127.0.0.1/') + '_mail.html'))
            self.api.auth = self.signin.url
        self.config = {'project': self.api.url, 'key': KEY, 'signin': ['email'], 'age': 18}

    def _keep(self, part):
        self.parts.append(part)
        return part

    def code_for(self, address, wait=10):
        """The sign-in code in the latest email to an address, and the link beside it."""
        end = time.time() + wait
        while time.time() < end:
            for m in reversed(self.api.mail):
                if address in m['to']:
                    code = re.search(r'id="code">(\w+)<', m['body'])
                    link = re.search(r'id="link" href="([^"]+)"', m['body'])
                    return (code.group(1) if code else None), (link.group(1).replace('&amp;', '&') if link else None)
            time.sleep(0.1)
        raise RuntimeError('no email arrived for ' + address)

    def stop(self):
        for part in reversed(self.parts):
            try: part.stop()
            except Exception: pass


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--site', required=True, help='a folder of built pages')
    ap.add_argument('--auth', help='the GoTrue binary, for real sign-in by email')
    a = ap.parse_args(argv)
    p = Practice(os.path.abspath(a.site), a.auth)
    with open(os.path.join(a.site, 'data', 'signin.json'), 'w', encoding='utf-8') as fh: json.dump(p.config, fh)
    print('pages   ', p.site.url)
    print('data API', p.api.url, '(emails it was asked to send: /_mail)')
    print('Ctrl-C stops it and throws the database away.')
    try:
        while True: time.sleep(3600)
    except KeyboardInterrupt:
        p.stop()


if __name__ == '__main__':
    main(sys.argv[1:])
