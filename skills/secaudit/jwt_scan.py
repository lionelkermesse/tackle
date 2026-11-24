#!/usr/bin/env python3
"""Find JWTs in a repo (working tree + full git history) and report expiry. Never prints signatures."""
import base64, hashlib, json, re, subprocess, sys, time

JWT = re.compile(rb'eyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]*')


def claims(tok):
    try:
        p = tok.split(b'.')[1]
        return json.loads(base64.urlsafe_b64decode(p + b'=' * (-len(p) % 4)))
    except Exception:
        return None


def run(repo, *args):
    return subprocess.run(['git', '-C', repo, *args], capture_output=True).stdout


def main(repo):
    seen = {}
    for f in run(repo, 'ls-files', '-co', '--exclude-standard').decode().splitlines():
        try:
            data = open(f'{repo}/{f}', 'rb').read()
        except OSError:
            continue
        for m in JWT.finditer(data):
            seen.setdefault(m.group(), f'HEAD:{f}:{data[:m.start()].count(b"\n") + 1}')
    commit = '?'
    for line in run(repo, 'log', '-p', '--all', '--format=commit %h').splitlines():
        if line.startswith(b'commit '):
            commit = line[7:].decode()
        elif line.startswith(b'+'):
            for m in JWT.finditer(line):
                seen.setdefault(m.group(), f'history:{commit}')
    now = time.time()
    print('location\tfingerprint\ttyp\tiss\tazp\texp\tstatus')
    for tok, where in seen.items():
        c = claims(tok)
        fp = hashlib.sha256(tok).hexdigest()[:12]
        if c is None:
            print(f'{where}\t{fp}\t?\t?\t?\t?\tUNDECODABLE')
            continue
        exp = c.get('exp')
        status = 'NO-EXP (never expires!)' if exp is None else ('EXPIRED' if exp < now else 'VALID')
        exps = time.strftime('%Y-%m-%d %H:%M', time.gmtime(exp)) if exp else '-'
        print(f"{where}\t{fp}\t{c.get('typ', '-')}\t{c.get('iss', '-')}\t{c.get('azp', '-')}\t{exps}\t{status}")
    print(f'# {len(seen)} distinct token(s)', file=sys.stderr)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '.')
