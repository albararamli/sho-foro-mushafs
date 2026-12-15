#!/usr/bin/env python3
"""GitHub Actions in sho-foro-mushafs (.github/workflows/sets-mirror.yml): does what albara2's sync_mirrors.py asks in
.github/mirror_todo.json, so no key lives on albara2 (the user, 2026-12-14: the two copies follow albara2's sets folder).
For each file to put: fetched once from albara2, its SHA-256 checked against the list, then sent to this repository's release
(gh, the workflow's own token) and/or to the archive.org folder (IA_ACCESS / IA_SECRET, passed to curl on standard input).
For each file to delete: removed from the release and/or the archive.org folder. A file that fails is left for the next list;
the run ends with an error so it shows in the Actions page. Nothing here writes to albara2."""
import hashlib, json, os, subprocess, sys, time, urllib.parse
T = json.load(open('.github/mirror_todo.json')); BASE, TAG, ITEM, FOLDER = T['base'], T['tag'], T['item'], T['folder'].strip('/') + '/'
IA = f"Authorization: LOW {os.environ.get('IA_ACCESS', '')}:{os.environ.get('IA_SECRET', '')}\n"; START = time.time(); bad = 0


def curl(args, stdin=None): return subprocess.run(['curl', '-s', '-o', '/dev/null', '-w', '%{http_code}'] + args, input=stdin, capture_output=True, text=True).stdout.strip()


# what each host holds now: a file it already has with the same fingerprint is not sent again (lists can overlap)
try: HAVE_G = {x['name']: (x.get('digest') or '').replace('sha256:', '') for x in json.loads(subprocess.run(['gh', 'release', 'view', TAG, '--json', 'assets'], capture_output=True, text=True, check=True).stdout)['assets']}
except Exception: HAVE_G = {}
try: HAVE_A = {x['name'][len(FOLDER):]: x.get('md5') for x in json.loads(subprocess.run(['curl', '-s', '-m', '120', f'https://archive.org/metadata/{ITEM}/files'], capture_output=True, text=True).stdout)['result'] if x['name'].startswith(FOLDER)}
except Exception: HAVE_A = {}
want = {}          # name -> (sha256, [hosts])
for host in ('github', 'archive'):
    for f in T.get('put', {}).get(host, []):
        if (HAVE_G.get(f['name']) == f['sha256']) if host == 'github' else (HAVE_A.get(f['name']) == f['md5']): print(host, f['name'], 'already there'); continue
        want.setdefault(f['name'], [f['sha256'], []])[1].append(host)
for name, (sha, hosts) in sorted(want.items(), key=lambda x: (not x[0].startswith('app_'), next(f['bytes'] for h in T['put'] for f in T['put'][h] if f['name'] == x[0]))):
    if time.time() - START > 300 * 60: print('time is up: the rest waits for the next list'); break
    if '/' in name or name.startswith('.'): continue
    r = subprocess.run(['curl', '-s', '-f', '-L', '-m', '3000', '-o', name, BASE + urllib.parse.quote(name)])
    h = hashlib.sha256()
    if not r.returncode:
        with open(name, 'rb') as f:
            for c in iter(lambda: f.read(1 << 20), b''): h.update(c)
    if r.returncode or h.hexdigest() != sha:
        print(name, 'NOT the listed file on albara2 (changed since the list, or not served): skipped'); bad += 1
    else:
        if 'github' in hosts:
            g = subprocess.run(['gh', 'release', 'upload', TAG, name, '--clobber']).returncode; print('github', name, 'ok' if not g else 'FAILED', flush=True); bad += g != 0
        if 'archive' in hosts:
            for k in range(4):
                c = curl(['-X', 'PUT', '-m', '3000', '-H', '@-', '-H', 'x-archive-queue-derive:0', '-H', 'x-archive-keep-old-version:0', '-T', name, f'https://s3.us.archive.org/{ITEM}/{FOLDER}{urllib.parse.quote(name)}'], IA)
                if c == '200': break
                time.sleep(60 * (k + 1))          # (503: archive.org asks to slow down)
            print('archive', name, 'ok' if c == '200' else 'FAILED ' + c, flush=True); bad += c != '200'
    if os.path.exists(name): os.remove(name)
for name in T.get('delete', {}).get('github', []):
    g = subprocess.run(['gh', 'release', 'delete-asset', TAG, name, '-y']).returncode; print('github delete', name, 'ok' if not g else 'FAILED'); bad += g != 0
for name in T.get('delete', {}).get('archive', []):
    c = curl(['-X', 'DELETE', '-m', '120', '-H', '@-', '-H', 'x-archive-cascade-delete:1', '-H', 'x-archive-keep-old-version:0', f'https://s3.us.archive.org/{ITEM}/{FOLDER}{urllib.parse.quote(name)}'], IA)
    print('archive delete', name, 'ok' if c in ('200', '204', '404') else 'FAILED ' + c); bad += c not in ('200', '204', '404')
sys.exit(1 if bad else 0)
