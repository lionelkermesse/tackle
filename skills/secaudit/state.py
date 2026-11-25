#!/usr/bin/env python3
"""secaudit: audit state, fix verification and remediation checklist. Files under <out>/state/ are the source of truth.

  state.py start   [args as typed by the user, or nothing]   resolve every parameter + default, then new / resume / verify
  state.py init    <out> <checklist.md> key=value...   create state (refuses if it exists)
  state.py status  <out>                               where am I, what is next (run first after any resume/compaction)
  state.py set     <out> key=value...                  update meta (status=, phase=, sha=, ...)
  state.py log     <out> <phase> <message>             append to journal ("done" as message closes the phase)
  state.py verdict <out> <ID> <FAIL|PASS|N/A|NOT_CHECKED> <evidence> [SEC-NNN]
  state.py finding <out> <SEVERITY> <CONTROL[,CONTROL]> <title>   new finding file, prints its path
  state.py gate    <out>                               consistency check before writing the report (exit 1 on failure)
  state.py verify  <out> [--baseline] [--only=SEC-001,...]   run every finding's checks against the audited code
  state.py compact <out>                              shrink files > 1 MB (logs → excerpt + gzipped full copy outside <out>)
  state.py export  <out>                              copy findings to findings/<n>-<severity>/SEC-NNN-<slug>.{en,fr}.md
  state.py checklist <out>                             (re)write remediation-checklist.{en,fr}.md from the last verify run

Checks live in each finding file, section "## Checks", inside a fenced block, one per line, fields split by " | ":
  absent  | <glob relative to repo> | <python regex>     fixed when NO matching file contains the regex (glob matching nothing = ERROR)
  present | <glob relative to repo> | <python regex>     fixed when AT LEAST ONE matching file contains it
  cmd     | <expected exit code>    | <shell command>   fixed when the command (run in the repo) exits with that code
  probe   | <METHOD> <path>         | <none|garbage|expired|other_issuer> | <allowed codes, e.g. 401,403>
            needs SECAUDIT_BASE_URL (localhost) and, for expired/other_issuer, EXPIRED_TOKEN / OTHER_ISSUER_TOKEN
--baseline (before delivery): every check must be NOT fixed on today's code, which proves it detects the flaw.
"""
import csv, datetime, fcntl, glob, gzip, os, re, shutil, subprocess, sys

PHASES = ['1-resolve', '2-code', '3-surface', '4-tests', '5-controls', '6-fixes', '7-probe', '8-verify', '9-report', '10-gate']
VERDICTS = {'PENDING', 'FAIL', 'PASS', 'N/A', 'NOT_CHECKED'}
SEVERITIES = ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW', 'INFO']
COLS = ['id', 'verdict', 'finding', 'evidence']


def p(out, *a):
    return os.path.join(out, 'state', *a)


def now():
    return datetime.datetime.now().isoformat(timespec='seconds')


def read_meta(out):
    meta = {}
    with open(p(out, 'meta.env')) as f:
        for line in f:
            if '=' in line:
                k, v = line.rstrip('\n').split('=', 1)
                meta[k] = v
    return meta


def write_atomic(path, text):
    tmp = path + '.tmp'
    with open(tmp, 'w') as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def write_meta(out, meta):
    write_atomic(p(out, 'meta.env'), ''.join(f'{k}={v}\n' for k, v in meta.items()))


def read_cov(out):
    with open(p(out, 'coverage.tsv')) as f:
        return list(csv.DictReader(f, delimiter='\t'))


def write_cov(out, rows):
    from io import StringIO
    s = StringIO()
    w = csv.DictWriter(s, COLS, delimiter='\t', lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    write_atomic(p(out, 'coverage.tsv'), s.getvalue())


def journal(out, phase, msg):
    with open(p(out, 'journal.log'), 'a') as f:
        f.write(f'{now()}\t{phase}\t{msg}\n')
        f.flush()
        os.fsync(f.fileno())


def findings(out):
    d = p(out, 'findings')
    res = []
    for name in sorted(os.listdir(d)):
        if name.endswith('.md'):
            head = dict(re.findall(r'^(\w+): (.*)$', open(os.path.join(d, name)).read().split('\n---', 1)[0], re.M))
            res.append((name[:-3], head))
    return res


def cmd_init(out, checklist, *kv):
    if os.path.exists(p(out, 'meta.env')):
        sys.exit(f'state already exists in {out} — run status (resume) or start a new round with --restart')
    ids = re.findall(r'^\| ([A-Z]{2}-\d+) \|', open(checklist).read(), re.M)
    if not ids:
        sys.exit('no control IDs found in checklist')
    os.makedirs(p(out, 'findings'), exist_ok=True)
    os.makedirs(os.path.join(out, 'evidence'), exist_ok=True)
    meta = {'status': 'RUNNING', 'started': now()}
    meta.update(a.split('=', 1) for a in kv)
    write_meta(out, meta)
    write_cov(out, [{'id': i, 'verdict': 'PENDING', 'finding': '', 'evidence': ''} for i in ids])
    with open(p(out, 'inventory.tsv'), 'w') as f:
        f.write('module\tclass_method\tentry\tannotation\tid_params\tverdict\n')
    open(p(out, 'inventory.done'), 'a').close()
    if not os.path.exists(p(out, 'surface.md')):
        write_atomic(p(out, 'surface.md'), '# Attack surface notes (Phase 3) — durable facts only\n')
    journal(out, '1-resolve', f'init {len(ids)} controls')
    print(f'initialised {out}/state with {len(ids)} controls')


def cmd_status(out):
    meta = read_meta(out)
    print('== META'); [print(f'  {k}={v}') for k, v in meta.items()]
    lines = open(p(out, 'journal.log')).read().splitlines()
    done = {l.split('\t')[1] for l in lines if l.endswith('\tdone')}
    nxt = next((ph for ph in PHASES if ph not in done), None)
    print('== PHASES  ' + '  '.join(('[x] ' if ph in done else '[ ] ') + ph for ph in PHASES))
    print(f'== NEXT PHASE: {nxt or "none — audit complete"}')
    print('== LAST JOURNAL'); [print('  ' + l) for l in lines[-8:]]
    rows = read_cov(out)
    counts = {v: sum(r['verdict'] == v for r in rows) for v in sorted(VERDICTS)}
    print('== COVERAGE ' + ' '.join(f'{k}={v}' for k, v in counts.items()) + f' total={len(rows)}')
    pending = [r['id'] for r in rows if r['verdict'] == 'PENDING']
    if pending:
        print('  pending: ' + ' '.join(pending))
    fs = findings(out)
    by = {s: sum(h.get('severity') == s for _, h in fs) for s in SEVERITIES}
    print(f'== FINDINGS {len(fs)} ' + ' '.join(f'{k}={v}' for k, v in by.items()))
    drafts = [i for i, h in fs if h.get('status') == 'draft']
    if drafts:
        print('  drafts (fix/test not written yet): ' + ' '.join(drafts))
    unverified = [i for i, h in fs if h.get('severity') in ('CRITICAL', 'HIGH') and h.get('confidence') == 'UNVERIFIED']
    if unverified:
        print('  CRITICAL/HIGH not yet verified (Phase 8): ' + ' '.join(unverified))
    inv = sum(1 for _ in open(p(out, 'inventory.tsv'))) - 1
    invd = [l for l in open(p(out, 'inventory.done')).read().splitlines() if l]
    print(f'== INVENTORY rows={inv} source files done={len(invd)}')
    ev = sorted(os.listdir(os.path.join(out, 'evidence')))
    print('== EVIDENCE ' + (' '.join(ev) if ev else '(none)'))


def cmd_set(out, *kv):
    meta = read_meta(out)
    meta.update(a.split('=', 1) for a in kv)
    write_meta(out, meta)
    journal(out, meta.get('phase', '-'), 'set ' + ' '.join(kv))


def cmd_log(out, phase, *msg):
    if phase not in PHASES:
        sys.exit(f'unknown phase {phase}; one of {PHASES}')
    journal(out, phase, ' '.join(msg))


def cmd_verdict(out, cid, verdict, evidence, finding=''):
    if verdict not in VERDICTS - {'PENDING'}:
        sys.exit(f'verdict must be one of {sorted(VERDICTS - {"PENDING"})}')
    if verdict == 'FAIL' and not finding:
        sys.exit('FAIL needs a SEC-NNN finding id (create it first with: finding)')
    rows = read_cov(out)
    row = next((r for r in rows if r['id'] == cid), None)
    if row is None:
        rows.append(row := {'id': cid, 'verdict': '', 'finding': '', 'evidence': ''})  # XX-other controls
    if row['finding'] and finding and finding not in row['finding'].split(','):
        finding = row['finding'] + ',' + finding
    row.update(verdict=verdict, evidence=evidence.replace('\t', ' ').replace('\n', ' '), finding=finding or row['finding'])
    write_cov(out, rows)
    journal(out, '5-controls', f'verdict {cid} {verdict} {finding}')


def cmd_finding(out, severity, controls, *title):
    if severity not in SEVERITIES:
        sys.exit(f'severity must be one of {SEVERITIES}')
    n = len(findings(out)) + 1
    fid = f'SEC-{n:03d}'
    path = p(out, 'findings', fid + '.md')
    write_atomic(path, f"""id: {fid}
title: {' '.join(title)}
{'title_fr: TODO' + chr(10) if 'fr' in langs(out) else ''}severity: {severity}
controls: {controls}
confidence: UNVERIFIED
status: draft
---
## Where

## Evidence

## Attack

## Fix — Why

## Fix — What

## Test

## Effort

## Checks
```
absent  | path/glob/**/File.java | regex matching the vulnerable code
present | path/glob/**/File.java | regex matching the fixed code
cmd     | 0 | ./mvnw -q -Dtest=TheRegressionTest test
```
""")
    for c in controls.split(','):
        cmd_verdict(out, c, 'FAIL', f'see {fid}', fid)
    journal(out, '5-controls', f'finding {fid} {severity} {controls} {" ".join(title)}')
    print(path)


def cmd_gate(out):
    errs = []
    rows = read_cov(out)
    fs = dict(findings(out))
    for r in rows:
        if r['verdict'] == 'PENDING':
            errs.append(f"{r['id']} still PENDING")
        if r['verdict'] in ('PASS', 'N/A', 'NOT_CHECKED') and not r['evidence'].strip():
            errs.append(f"{r['id']} {r['verdict']} without evidence/reason")
        for f in filter(None, r['finding'].split(',')):
            if f not in fs:
                errs.append(f"{r['id']} points to missing {f}")
    linked = {f for r in rows for f in r['finding'].split(',') if f}
    for fid, h in fs.items():
        if h.get('status') == 'rejected':
            continue
        if fid not in linked:
            errs.append(f'{fid} not linked from coverage')
        if h.get('status') != 'final':
            errs.append(f"{fid} status={h.get('status')} (needs final: fix + test written)")
        if h.get('severity') in ('CRITICAL', 'HIGH') and h.get('confidence') not in ('CONFIRMED', 'PLAUSIBLE'):
            errs.append(f'{fid} {h.get("severity")} not verified (confidence CONFIRMED|PLAUSIBLE)')
        body = open(p(out, 'findings', fid + '.md')).read()
        if body.count('```') < 4:
            errs.append(f'{fid} has fewer than 2 fenced blocks (evidence + fix)')
        if re.search(r'eyJ[A-Za-z0-9_-]{20,}\.', body):
            errs.append(f'{fid} contains an unmasked JWT')
        if 'fr' in langs(out) and h.get('title_fr', 'TODO') in ('', 'TODO'):
            errs.append(f'{fid} has no title_fr')
        try:
            cks = parse_checks(body)
        except ValueError as e:
            errs.append(f'{fid} {e}')
            cks = []
        if not cks:
            errs.append(f'{fid} has no checks')
        if 'path/glob/**' in body:
            errs.append(f'{fid} still has the example checks')
    for fid, h in fs.items():
        if h.get('status') == 'rejected' or h.get('severity') not in SEV_DIR:
            continue
        en, fr = export_path(out, fid, h, 'en'), export_path(out, fid, h, 'fr')
        if not os.path.exists(en) or os.path.getmtime(en) < os.path.getmtime(p(out, 'findings', fid + '.md')):
            errs.append(f'{fid} not exported or export outdated: state.py export <out>')
        if 'fr' not in langs(out):
            continue
        if not os.path.exists(fr):
            errs.append(f'{fid} French file missing: {os.path.relpath(fr, out)}')
        elif os.path.exists(en) and open(en).read().count('```') != open(fr).read().count('```'):
            errs.append(f'{fid} EN and FR files differ in code blocks')
    for f in glob.glob(os.path.join(out, '**', '*'), recursive=True):
        if os.path.isfile(f) and not f.endswith('.gz') and '/state/' not in f and os.path.getsize(f) > MAX_FILE:
            errs.append(f'{os.path.relpath(f, out)} is {os.path.getsize(f) // 1024} KB (> 1 MB): run state.py compact <out>')
    base = p(out, 'baseline.tsv')
    if not os.path.exists(base):
        errs.append('no baseline run: state.py verify <out> --baseline')
    else:
        newest = max([os.path.getmtime(p(out, 'findings', f + '.md')) for f in fs] or [0])
        if os.path.getmtime(base) < newest:
            errs.append('baseline older than a finding file: re-run state.py verify <out> --baseline')
        for r in csv.DictReader(open(base), delimiter='\t'):
            if r['finding'] in fs and fs[r['finding']].get('status') != 'rejected' and r['result'] != 'OPEN':
                errs.append(f"{r['finding']} check {r['n']} ({r['kind']}) is {r['result']} on vulnerable code — it does not detect the flaw")
    print('\n'.join(errs) if errs else f'gate ok: {len(rows)} controls, {len(fs)} findings')
    sys.exit(1 if errs else 0)


MAX_FILE = 1024 * 1024   # deliverable folder: no plain file above 1 MB
EXCERPT_LINES = 400
KEEP_VERIFY = 5


def run_log_dir(out):
    # throwaway: service runtime logs and full copies of big logs live in the temp dir, never in <out>
    return os.path.join(os.environ.get('TMPDIR') or '/tmp', 'secaudit-' + os.path.basename(os.path.abspath(out)))


def cmd_compact(out):
    """Shrink oversized files in the output folder: logs → excerpt + full copy gzipped outside the folder; others → .gz"""
    archive = run_log_dir(out)
    os.makedirs(archive, exist_ok=True)
    for f in sorted(glob.glob(os.path.join(out, '**', '*'), recursive=True)):
        if not os.path.isfile(f) or f.endswith('.gz') or '/state/' in f or os.path.getsize(f) <= MAX_FILE:
            continue
        size = os.path.getsize(f)
        if f.endswith('.log'):
            full = os.path.join(archive, os.path.basename(f) + '.gz')
            with open(f, 'rb') as src, gzip.open(full, 'wb') as dst:
                shutil.copyfileobj(src, dst)
            keep = re.compile(r'\b(ERROR|WARN|Exception|Caused by|FAIL|BUILD|Tests run|denied|Unauthorized|Forbidden|401|403|started|Started)\b')
            head, hits, total = [], [], 0
            with open(f, errors='replace') as src:
                for i, line in enumerate(src):
                    total += 1
                    if i < 50:
                        head.append(line)
                    elif keep.search(line) and len(hits) < EXCERPT_LINES:
                        hits.append(f'{i + 1}: {line}')
            write_atomic(f, f'# excerpt of a {size // 1024 // 1024} MB log ({total} lines): first 50 lines + up to {EXCERPT_LINES} '
                            f'relevant lines (errors, warnings, test/build summaries, access decisions)\n'
                            f'# full log, gzipped in the temp dir (temporary, may be cleaned): {full}\n\n' + ''.join(head) + '\n# ...\n' + ''.join(hits))
            print(f'{os.path.relpath(f, out)}: {size // 1024} KB -> excerpt {os.path.getsize(f) // 1024} KB, full log at {full}')
        else:
            with open(f, 'rb') as src, gzip.open(f + '.gz', 'wb') as dst:
                shutil.copyfileobj(src, dst)
            os.remove(f)
            print(f'{os.path.relpath(f, out)}: {size // 1024} KB -> {os.path.getsize(f + ".gz") // 1024} KB gzipped')
    journal(out, '10-gate', 'compact done')


SEV_DIR = {'CRITICAL': '1-critical', 'HIGH': '2-high', 'MEDIUM': '3-medium', 'LOW': '4-low', 'INFO': '5-info'}


def langs(out):
    return read_meta(out).get('langs', 'en').split(',')


def slug(text):
    return re.sub(r'[^a-z0-9]+', '-', text.lower()).strip('-')[:60]


def export_path(out, fid, h, lang):
    return os.path.join(out, 'findings', SEV_DIR[h.get('severity')], f"{fid}-{slug(h.get('title', ''))}.{lang}.md")


def cmd_export(out):
    """Deliverable copy of the findings, grouped by severity: findings/<n>-<severity>/SEC-NNN-<slug>.{en,fr}.md"""
    root = os.path.join(out, 'findings')
    os.makedirs(root, exist_ok=True)
    keep, missing_fr = set(), []
    for fid, h in findings(out):
        if h.get('status') == 'rejected':
            continue
        body = open(p(out, 'findings', fid + '.md')).read().split('\n---\n', 1)[1]
        en = export_path(out, fid, h, 'en')
        fr = export_path(out, fid, h, 'fr')
        os.makedirs(os.path.dirname(en), exist_ok=True)
        old_fr = [f for f in glob.glob(os.path.join(root, '*', f'{fid}-*.fr.md')) if f != fr]
        if old_fr and not os.path.exists(fr):
            os.replace(old_fr[0], fr)  # severity or title changed: keep the translation
        write_atomic(en, f"# {fid} · {h.get('severity')} · {h.get('title')}\n\n"
                         f"**Controls:** {h.get('controls')} · **Confidence:** {h.get('confidence')}\n\n{body.lstrip()}")
        keep.add(en)
        if 'fr' not in langs(out):
            continue
        keep.add(fr)
        if not os.path.exists(fr):
            missing_fr.append(os.path.relpath(fr, out))
    for f in glob.glob(os.path.join(root, '*', '*.md')):
        if f not in keep:
            os.remove(f)
    for d in glob.glob(os.path.join(root, '*')):
        if os.path.isdir(d) and not os.listdir(d):
            os.rmdir(d)
    journal(out, '9-report', f'export {len(keep)} files ({",".join(langs(out))})')
    print(f'exported to {root}/<n>-<severity>/')
    if missing_fr:
        print('FR translation missing (write these files: same sections, French prose, code/paths/IDs untranslated, '
              'first line "# SEC-NNN · SEVERITY · <title_fr>"):')
        print('\n'.join('  ' + m for m in missing_fr))


CHECK_COLS = ['when', 'sha', 'finding', 'n', 'kind', 'spec', 'result', 'detail']


def parse_checks(body):
    m = re.search(r'^## Checks\s*\n```[^\n]*\n(.*?)^```', body, re.S | re.M)
    res = []
    for line in (m.group(1).splitlines() if m else []):
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        parts = [x.strip() for x in line.split(' | ')]
        kind = parts[0]
        need = {'absent': 3, 'present': 3, 'cmd': 3, 'probe': 4}.get(kind)
        if need is None or len(parts) != need:
            raise ValueError(f'bad check line: {line!r}')
        res.append(parts)
    return res


def grep(repo, pattern, rx):
    files = [f for f in glob.glob(os.path.join(repo, pattern), recursive=True) if os.path.isfile(f)]
    hits = []
    for f in files:
        try:
            text = open(f, errors='replace').read()
        except OSError:
            continue
        for mm in re.finditer(rx, text, re.M):
            hits.append(f'{os.path.relpath(f, repo)}:{text[:mm.start()].count(chr(10)) + 1}')
    return files, hits


def run_check(repo, parts, logdir, tag):
    kind = parts[0]
    if kind in ('absent', 'present'):
        files, hits = grep(repo, parts[1], parts[2])
        if not files:
            return 'ERROR', f'glob matches no file: {parts[1]} (path wrong or file moved — fix the check)'
        fixed = not hits if kind == 'absent' else bool(hits)
        return ('FIXED' if fixed else 'OPEN'), (' '.join(hits[:5]) or f'{len(files)} file(s), no match')
    if kind == 'cmd':
        log = os.path.join(logdir, f'{tag}.log')
        try:
            r = subprocess.run(parts[2], shell=True, cwd=repo, capture_output=True, text=True, timeout=3600)
        except subprocess.TimeoutExpired:
            return 'ERROR', 'timeout after 3600 s'
        open(log, 'w').write(r.stdout + r.stderr)
        return ('FIXED' if r.returncode == int(parts[1]) else 'OPEN'), f'exit {r.returncode}, log {os.path.relpath(log, os.path.dirname(os.path.dirname(logdir)))}'
    base = os.environ.get('SECAUDIT_BASE_URL', '')
    host = re.sub(r'^[a-z]+://([^/:]+).*', r'\1', base)
    if not base:
        return 'SKIPPED', 'SECAUDIT_BASE_URL not set'
    if not re.match(r'^(localhost|127\.|0\.0\.0\.0|host\.docker\.internal)', host) and os.environ.get('SECAUDIT_ALLOW_REMOTE') != '1':
        return 'SKIPPED', f'non-local host {host} refused'
    method, path = parts[1].split(None, 1)
    token = {'none': None, 'garbage': 'not.a.jwt', 'expired': os.environ.get('EXPIRED_TOKEN'),
             'other_issuer': os.environ.get('OTHER_ISSUER_TOKEN') or os.environ.get('OTHER_REALM_TOKEN'),
             'other_realm': os.environ.get('OTHER_ISSUER_TOKEN') or os.environ.get('OTHER_REALM_TOKEN')}.get(parts[2], '')  # other_realm: old name
    if token == '' or (parts[2] in ('expired', 'other_issuer', 'other_realm') and not token):
        return 'SKIPPED', f'no token for variant {parts[2]}'
    cmd = ['curl', '-s', '-o', '/dev/null', '-w', '%{http_code}', '--max-time', '10', '-X', method]
    if token:
        cmd += ['-H', f'Authorization: Bearer {token}']
    code = subprocess.run(cmd + [base + path], capture_output=True, text=True).stdout.strip()
    return ('FIXED' if code in parts[3].split(',') else 'OPEN'), f'http {code}'


def cmd_verify(out, *opts):
    meta = read_meta(out)
    repo = meta.get('repo') or sys.exit('meta has no repo= (set in Phase 2)')
    baseline = '--baseline' in opts
    only = next((o.split('=', 1)[1].split(',') for o in opts if o.startswith('--only=')), None)
    sha = subprocess.run(['git', '-C', repo, 'rev-parse', '--short', 'HEAD'], capture_output=True, text=True).stdout.strip()
    stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    if baseline:  # one folder, replaced on every baseline run
        logdir = os.path.join(out, 'evidence', 'verify-baseline')
        shutil.rmtree(logdir, ignore_errors=True)
    else:  # keep the last KEEP_VERIFY runs
        logdir = os.path.join(out, 'evidence', f'verify-{stamp}')
        for old in sorted(glob.glob(os.path.join(out, 'evidence', 'verify-2*')))[:-(KEEP_VERIFY - 1)]:
            shutil.rmtree(old, ignore_errors=True)
    os.makedirs(logdir, exist_ok=True)
    rows = []
    for fid, h in findings(out):
        if h.get('status') == 'rejected' or (only and fid not in only):
            continue
        for n, parts in enumerate(parse_checks(open(p(out, 'findings', fid + '.md')).read()), 1):
            result, detail = run_check(repo, parts, logdir, f'{fid}-{n}')
            rows.append(dict(when=stamp, sha=sha, finding=fid, n=n, kind=parts[0], spec=' | '.join(parts[1:]),
                             result=result, detail=detail.replace('\t', ' ')))
            print(f'{fid} #{n} {parts[0]:7} {result:7} {detail}')
    target = p(out, 'baseline.tsv') if baseline else p(out, 'checks.tsv')
    from io import StringIO
    buf = StringIO()
    w = csv.DictWriter(buf, CHECK_COLS, delimiter='\t', lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    write_atomic(target, buf.getvalue())
    if not baseline:
        with open(p(out, 'checks-history.tsv'), 'a') as f:
            csv.DictWriter(f, CHECK_COLS, delimiter='\t', lineterminator='\n').writerows(rows)
    by = {}
    for r in rows:
        by.setdefault(r['finding'], []).append(r['result'])
    fixed = sum(all(x == 'FIXED' for x in v) for v in by.values())
    journal(out, meta.get('phase', '-'), f"verify{' baseline' if baseline else ''} @{sha}: {fixed}/{len(by)} findings fully fixed")
    print(f"== {'BASELINE' if baseline else 'VERIFY'} @{sha}: {fixed}/{len(by)} findings with all checks FIXED")
    if not baseline:
        cmd_checklist(out)


LABELS = {
    'en': dict(title='Remediation checklist', last='Last verification', none='never run', fixed='findings fixed',
               rerun='Re-run the checks (from this folder)', groups=['Immediate (CRITICAL)', 'This sprint (HIGH)', 'Hardening (MEDIUM / LOW / INFO)'],
               checks='checks', status={'FIXED': 'fixed', 'OPEN': 'open', 'ERROR': 'error', 'SKIPPED': 'skipped', None: 'not run'}),
    'fr': dict(title='Checklist de remédiation', last='Dernière vérification', none='jamais lancée', fixed='constats corrigés',
               rerun='Relancer les vérifications (depuis ce dossier)', groups=['Immédiat (CRITIQUE)', 'Ce sprint (ÉLEVÉE)', 'Durcissement (MOYENNE / FAIBLE / INFO)'],
               checks='vérifications', status={'FIXED': 'corrigé', 'OPEN': 'ouvert', 'ERROR': 'erreur', 'SKIPPED': 'ignoré', None: 'non lancée'}),
}


def cmd_checklist(out):
    meta = read_meta(out)
    last = {}
    when = sha = None
    if os.path.exists(p(out, 'checks.tsv')):
        for r in csv.DictReader(open(p(out, 'checks.tsv')), delimiter='\t'):
            last[(r['finding'], int(r['n']))] = r
            when, sha = r['when'], r['sha']
    fs = [(fid, h) for fid, h in findings(out) if h.get('status') != 'rejected']
    group = lambda sev: 0 if sev == 'CRITICAL' else 1 if sev == 'HIGH' else 2
    import shutil
    os.makedirs(os.path.join(out, 'tools'), exist_ok=True)
    dst = os.path.join(out, 'tools', 'secaudit.py')  # folder is self-contained and portable
    if not os.path.exists(dst) or not os.path.samefile(os.path.realpath(__file__), dst):
        shutil.copy2(os.path.realpath(__file__), dst)
    for lang, L in ((k, LABELS[k]) for k in langs(out)):
        lines = [f"# {L['title']} — {meta.get('target', '')} @ {meta.get('branch', '')}@{meta.get('sha', '')[:8]}", '']
        done = 0
        body = []
        for g, gname in enumerate(L['groups']):
            items = [(fid, h) for fid, h in fs if group(h.get('severity')) == g]
            if not items:
                continue
            body += [f'## {gname}', '']
            for fid, h in items:
                cks = parse_checks(open(p(out, 'findings', fid + '.md')).read())
                res = [last.get((fid, n), {}).get('result') for n in range(1, len(cks) + 1)]
                ok = bool(res) and all(r == 'FIXED' for r in res)
                done += ok
                title = h.get('title_fr') if lang == 'fr' and h.get('title_fr', 'TODO') != 'TODO' else h.get('title')
                link = os.path.relpath(export_path(out, fid, h, lang), out)
                body.append(f"- [{'x' if ok else ' '}] **[{fid}]({link})** · {h.get('severity')} · {title} ({h.get('controls')}) — "
                            f"{sum(r == 'FIXED' for r in res)}/{len(cks)} {L['checks']}")
                for n, (parts, r) in enumerate(zip(cks, res), 1):
                    detail = last.get((fid, n), {}).get('detail', '')
                    body.append(f"  - [{'x' if r == 'FIXED' else ' '}] `{' | '.join(parts)}` — {L['status'][r]}{' · ' + detail if detail else ''}")
            body.append('')
        lines += [f"{L['last']}: {when + ' @' + sha if when else L['none']} — **{done}/{len(fs)} {L['fixed']}**", '',
                  f"{L['rerun']}:", '', '```bash', 'python3 tools/secaudit.py verify .', '```', ''] + body
        write_atomic(os.path.join(out, f'remediation-checklist.{lang}.md'), '\n'.join(lines))
    print('checklist written: ' + ', '.join(f'{out}/remediation-checklist.{l}.md' for l in langs(out)))


HELP = """\
secaudit — security audit of a git repository, with fix guide, remediation checklist and fix verification

USAGE
  /tackle:secaudit [TARGET] [OPTIONS]

  With no argument at all: audits the current git repository, at its current checkout, with every default below.
  Re-running the same command after an interruption resumes the unfinished audit where it stopped.

TARGET (optional)
  <path>                      existing local repository, audited where it is
  <git-url>                   https://host/group/project.git or git@host:group/project.git — cloned locally
  <group/project>             shorthand, expanded with $SECAUDIT_GIT_HOST or the host of the current repo's origin
  (none)                      the current git repository                                          [default]

OPTIONS
  --branch=<b>, -b <b>        branch, tag or sha to audit (alias --ref=)
                              clone: default = remote default branch
                              local repo: default = current checkout; with --branch a separate worktree is used,
                              your checkout is never switched
  --ticket=<REF>              name the output folder after a ticket            [default: SECAUDIT-<repo-name>]
  --ticket-dir=<path>         parent folder of the output   [default: $TICKET_DIR, else ~/Documents/tickets]
  --workdir=<path>            where clones and worktrees go
                                               [default: $SECAUDIT_WORKDIR, else ~/Documents/secaudit/clones]
  --lang=en|en,fr             languages of the deliverables. English is always produced; add fr for French
                              copies of the report, the findings and the checklist          [default: en]
  --scope=<m1,m2>             only audit these modules (sub-directories)                    [default: all]
  --tests=all|security|none   all = run every test suite; security = only security/architecture tests;
                              none = run nothing (test-related verdicts stay unverified)    [default: all]
  --live[=<url>]              also probe the running app with missing/invalid/expired tokens (localhost only).
                              Without a URL the local stack is started as the repo documents.  [default: off]
  --verify                    do not audit: re-run the checks of the last finished audit against the current
                              code (or --branch=<fix-branch>) and update the remediation checklist
  --context=<tokens>          context window of the model running the audit (128k, 1m, 200000); decides
                              whether phases run in one pass or are split across workers  [default: measured]
  --restart                   abandon the unfinished audit (kept, marked ABANDONED) and start a new round
  -h, --help                  show this help and exit
  --doc                       print the full documentation: every phase, rule, control, output and check format

OUTPUT  (<ticket-dir>/<ticket>[-vN]/)
  security-audit.en.md                   report: verdict, coverage, inventory, plan, links to the findings
  findings/<n>-<severity>/SEC-NNN-*.en.md  one file per finding (fix + test + checks), grouped by severity
  remediation-checklist.en.md            one box per finding and per check, ticked by the last verification
  (.fr.md copies of all of the above only with --lang=en,fr)
  tools/secaudit.py                      standalone verifier:  cd <folder> && python3 tools/secaudit.py verify .
  evidence/                              test logs, token scan, probe results, verification logs
  state/                                 audit progress (lets an interrupted audit resume)

ENVIRONMENT
  TICKET_DIR, SECAUDIT_WORKDIR, SECAUDIT_GIT_HOST     defaults described above
  SECAUDIT_BASE_URL                                   app URL used by probe checks during --verify
  VALID_TOKEN, EXPIRED_TOKEN, OTHER_ISSUER_TOKEN      optional tokens for --live probing

EXAMPLES
  /tackle:secaudit                                           current repo, current checkout
  /tackle:secaudit --branch=dev4                             current repo, branch dev4 (in a worktree)
  /tackle:secaudit group/app -b main --ticket=PROJ-1234 clone + audit branch main, output in PROJ-1234/
  /tackle:secaudit --lang=en,fr                              same audit, deliverables in English and French
  /tackle:secaudit https://host/group/app.git --tests=security --scope=app-service
  /tackle:secaudit --live                                    audit + live token probes on a locally started stack
  /tackle:secaudit --verify --branch=PROJ-1234-fix           check whether the fixes on that branch close the findings
  /tackle:secaudit --restart                                 throw away the unfinished audit and start over
"""


def doc():
    here = os.path.dirname(os.path.realpath(__file__))
    cat = []
    for line in open(os.path.join(here, 'checklist.md')):
        if re.match(r'^## [A-Z]{2} — ', line):
            cat += ['', '### ' + line[3:].strip(), '', '| ID | Control | Counts as a finding [default severity] |', '|---|---|---|']
        m = re.match(r'^\| ([A-Z]{2}-\d+) \| (.*?) \| .*? \| (.*) \|$', line.rstrip())
        if m:
            cat.append(f'| {m.group(1)} | {m.group(2)} | {m.group(3)} |')
    n = sum(1 for l in cat if re.match(r'^\| [A-Z]{2}-\d+', l))
    text = open(os.path.join(here, 'GUIDE.md')).read()
    return text.replace('{{CATALOGUE}}', f'{n} controls.\n' + '\n'.join(cat)).replace('{{HELP}}', '```\n' + HELP + '```')


def default_ticket_dir():
    # ~/Documents/tickets, or the legacy ~/Documents/clickUp when only that one exists
    new, old = os.path.expanduser('~/Documents/tickets'), os.path.expanduser('~/Documents/clickUp')
    return old if os.path.isdir(old) and not os.path.isdir(new) else new


def git(*a, cwd=None):
    r = subprocess.run(['git', *a], cwd=cwd, capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ''


def parse_args(argv):
    o = dict(target='', branch='', ticket='', ticket_dir='', workdir='', scope='all', tests='all', live='off',
             verify=False, restart=False, lang='en', context='')
    toks = [t for t in ' '.join(argv).split() if t not in ('$ARGUMENTS', '""', "''")]
    alias = {'--ref': 'branch', '-b': 'branch', '--branch': 'branch', '--ticket': 'ticket', '--ticket-dir': 'ticket_dir',
             '--workdir': 'workdir', '--scope': 'scope', '--tests': 'tests', '--lang': 'lang', '--context': 'context'}
    i = 0
    while i < len(toks):
        t = toks[i]
        key, _, val = t.partition('=')
        if t == '--doc':
            print(doc())
            sys.exit(0)
        if t in ('-h', '--help', 'help'):
            print(HELP)
            sys.exit(0)
        if key in alias:
            if not val:
                i += 1
                val = toks[i] if i < len(toks) else sys.exit(f'{key} needs a value')
            o[alias[key]] = val
        elif key == '--live':
            o['live'] = val or 'start-local'
        elif t == '--verify':
            o['verify'] = True
        elif t == '--restart':
            o['restart'] = True
        elif t.startswith('-'):
            sys.exit(f'unknown option {t}')
        elif not o['target']:
            o['target'] = t
        else:
            sys.exit(f'unexpected extra argument {t}')
        i += 1
    o['lang'] = ','.join(dict.fromkeys(['en'] + [x.strip().lower() for x in o['lang'].split(',') if x.strip()]))
    if set(o['lang'].split(',')) - {'en', 'fr'}:
        sys.exit('--lang supports en and fr (English is always produced), e.g. --lang=en,fr')
    if o['context']:
        m = re.fullmatch(r'(\d+(?:\.\d+)?)([km]?)', o['context'].strip().lower())
        if not m:
            sys.exit('--context takes a token count, e.g. --context=128k, --context=1m, --context=200000')
        o['context'] = str(int(float(m.group(1)) * {'': 1, 'k': 1000, 'm': 1000000}[m.group(2)]))
    if o['tests'] not in ('all', 'security', 'none'):
        sys.exit('--tests must be all, security or none')
    if o['ticket'] and not re.fullmatch(r'[A-Za-z0-9._#-]+', o['ticket']):
        sys.exit('--ticket may only contain letters, digits and . _ # -')
    return o


def cmd_start(*argv):
    o = parse_args(argv)
    src = {k: 'given' for k, v in o.items() if v not in ('', 'all', 'off', False, 'en')}
    t = o['target']
    if not t:
        t = git('rev-parse', '--show-toplevel') or sys.exit('no target given and the current directory is not a git repository.\n'
                                                            'usage: /tackle:secaudit [<git-url | group/project | path>] [--branch=...]')
        kind = 'local'
    elif os.path.isdir(os.path.expanduser(t)):
        t, kind = os.path.realpath(os.path.expanduser(t)), 'local'
    elif re.match(r'^(https?://|ssh://|git@)', t):
        kind = 'clone'
    elif re.fullmatch(r'[\w.-]+(/[\w.-]+)+', t):
        host = os.environ.get('SECAUDIT_GIT_HOST', '')
        if not host:
            origin = git('remote', 'get-url', 'origin')
            m = re.match(r'^(?:https?://(?:[^@/]+@)?|git@)([^/:]+)', origin)
            host = m.group(1) if m else sys.exit(f'cannot expand {t}: set SECAUDIT_GIT_HOST or give the full git URL')
        t, kind = f'https://{host}/{t}.git', 'clone'
    else:
        sys.exit(f'target {t!r} is neither an existing directory, a git URL, nor group/project')
    repo_name = re.sub(r'\.git$', '', t.rstrip('/').split('/')[-1].split(':')[-1])
    parent = os.path.realpath(os.path.expanduser(o['ticket_dir'] or os.environ.get('TICKET_DIR') or default_ticket_dir()))
    name = o['ticket'] or f'SECAUDIT-{repo_name}'
    workdir = os.path.realpath(os.path.expanduser(o['workdir'] or os.environ.get('SECAUDIT_WORKDIR') or '~/Documents/secaudit/clones'))
    rounds = []
    for d in [os.path.join(parent, name)] + glob.glob(os.path.join(parent, name + '-v*')):
        m = re.search(r'-v(\d+)$', d)
        n = int(m.group(1)) if m and d != os.path.join(parent, name) else 1
        if os.path.exists(os.path.join(d, 'state', 'meta.env')):
            rounds.append((n, d, read_meta(d).get('status')))
    rounds.sort()
    last = rounds[-1] if rounds else None
    nxt_dir = lambda: os.path.join(parent, name if not rounds else f'{name}-v{last[0] + 1}')
    print('== RESOLVED PARAMETERS')
    for k, v in [('target', t), ('target kind', kind), ('branch', o['branch'] or ('remote default branch' if kind == 'clone' else 'current checkout')),
                 ('output parent', parent), ('folder name', name), ('workdir', workdir), ('scope', o['scope']),
                 ('tests', o['tests']), ('languages', o['lang']), ('live', o['live']), ('verify', o['verify']), ('restart', o['restart']),
                 ('context window', o['context'] or 'measured at Phase 3')]:
        key = k.replace(' ', '_').replace('output_parent', 'ticket_dir').replace('folder_name', 'ticket').replace('languages', 'lang').replace('context_window', 'context')
        env = {'ticket_dir': 'TICKET_DIR', 'workdir': 'SECAUDIT_WORKDIR'}.get(key)
        tag = '' if key in src or k == 'target kind' or (k == 'target' and o['target']) else (f'   (from ${env})' if env and os.environ.get(env) else '   (default)')
        print(f"  {k:14} {v}{tag}")
    if o['verify']:
        done = [r for r in rounds if r[2] == 'DONE']
        if not done:
            sys.exit('== NO FINISHED AUDIT to verify for this target — run /tackle:secaudit without --verify first')
        print(f'== MODE: VERIFY\nOUT={done[-1][1]}\nNEXT: follow "Verify mode" in SKILL.md with OUT above' + (f' and branch {o["branch"]}' if o['branch'] else ''))
        return
    if last and last[2] == 'RUNNING' and not o['restart']:
        stored = read_meta(last[1])
        diff = [k for k in ('branch', 'scope', 'tests', 'live', 'lang') if o[k] not in ('', 'all', 'off', 'en') and stored.get('langs' if k == 'lang' else k) not in (None, o[k])]
        print(f'== MODE: RESUME\nOUT={last[1]}')
        if diff:
            print(f'!! flags differ from the stored audit ({", ".join(diff)}): ask the user: resume with stored flags, or --restart')
        ids_now = re.findall(r'^\| ([A-Z]{2}-\d+) \|', open(os.path.join(os.path.dirname(os.path.realpath(__file__)), 'checklist.md')).read(), re.M)
        ids_then = [r['id'] for r in read_cov(last[1])]
        if set(ids_now) != set(ids_then):
            new, gone = sorted(set(ids_now) - set(ids_then)), sorted(set(ids_then) - set(ids_now))
            print(f'!! the control checklist changed since this audit started ({len(new)} new, {len(gone)} retired controls): '
                  'resuming would mix two checklists. Ask the user to re-run with --restart (recommended).')
        cmd_status(last[1])
        print('NEXT: read state/surface.md, re-check out the pinned sha, continue at NEXT PHASE above')
        return
    if last and last[2] == 'RUNNING':
        meta = read_meta(last[1])
        meta['status'] = 'ABANDONED'
        write_meta(last[1], meta)
        journal(last[1], '-', 'abandoned by --restart')
        print(f'== previous unfinished audit marked ABANDONED: {last[1]}')
    out = nxt_dir()
    prev = last[1] if last else 'none'
    checklist = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'checklist.md')
    cmd_init(out, checklist, f'target={t}', f'kind={kind}', f'branch={o["branch"]}', f'workdir={workdir}', f'scope={o["scope"]}',
             f'tests={o["tests"]}', f'langs={o["lang"]}', f'live={o["live"]}', f'previous={prev}', f'repo_name={repo_name}', f'context={o["context"]}')
    journal(out, '1-resolve', 'done')
    print(f'== MODE: NEW AUDIT\nOUT={out}\nNEXT: Phase 2 — get the code (target kind {kind})')


def locked(out, fn, *a):
    # one writer at a time: parallel workers share the same state folder
    with open(p(out, '.lock') if os.path.isdir(p(out)) else os.devnull, 'w') as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        fn(out, *a)


if __name__ == '__main__':
    cmds = {'init': cmd_init, 'status': cmd_status, 'set': cmd_set, 'log': cmd_log,
            'verdict': cmd_verdict, 'finding': cmd_finding, 'gate': cmd_gate,
            'verify': cmd_verify, 'checklist': cmd_checklist, 'export': cmd_export, 'compact': cmd_compact}
    if len(sys.argv) >= 2 and sys.argv[1] == 'start':
        sys.exit(cmd_start(*sys.argv[2:]))
    if len(sys.argv) < 3 or sys.argv[1] not in cmds:
        sys.exit(__doc__)
    cmds[sys.argv[1]](sys.argv[2], *sys.argv[3:]) if sys.argv[1] in ('init', 'status', 'gate', 'verify', 'checklist', 'export', 'compact') else locked(sys.argv[2], cmds[sys.argv[1]], *sys.argv[3:])
