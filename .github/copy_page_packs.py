#!/usr/bin/env python3
"""GitHub Actions in sho-foro-mushafs (.github/workflows/page-packs.yml): copies the page packs that albara2 published from the
portal's choices (parts_publish.py) to this repository's release v1 and to archive.org, without the Mac (the user, 2026-12-14).
Only a pack albara2 itself published and the portal announces; the file is checked (SHA-256) before it is sent anywhere, and
nothing is done for a place that has it already."""
import hashlib, json, os, subprocess, sys, urllib.request
A2 = 'https://albara2.ramli.net/apps/quran'; PORTAL = 'https://albara.ramli.net/apps/quran/portal/downloads.php'; ITEM = 'sho-foro-mushafs'
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'page-packs'}), timeout=120).read()
ann = json.loads(get(PORTAL))['sha256']; state = json.loads(get(A2 + '/library/page.php?state=parts')); bad = 0
md5 = {s['pack']: s.get('md5') for s in state.values()}
mine = {s['pack']: s['sha'] for s in state.values() if s.get('from') and s.get('status') != 'announcing' and ann.get(s.get('pack')) == s['sha']}
if not mine: sys.exit(0)
gh = {a['name']: (a.get('digest') or '')[7:] for a in json.loads(subprocess.run(['gh', 'release', 'view', 'v1', '--json', 'assets'], capture_output=True, text=True, check=True).stdout)['assets']}
ia = {f['name']: f.get('md5') for f in json.loads(get(f'https://archive.org/metadata/{ITEM}/files'))['result']}
for n, sha in mine.items():
    f = n + '.zip'
    if gh.get(f) == sha and ia.get(f) == md5[n]: continue
    data = get(f'{A2}/sets/{f}')
    if hashlib.sha256(data).hexdigest() != sha: print(f, 'not the announced file'); bad = 1; continue
    if gh.get(f) != sha:
        open(f, 'wb').write(data); r = subprocess.run(['gh', 'release', 'upload', 'v1', '--clobber', f]); os.remove(f); print('github', f, 'ok' if not r.returncode else 'FAILED'); bad |= r.returncode != 0
    if ia.get(f) != hashlib.md5(data).hexdigest():
        q = urllib.request.Request(f'https://s3.us.archive.org/{ITEM}/{f}', data=data, method='PUT', headers={'Authorization': f"LOW {os.environ['IA_ACCESS']}:{os.environ['IA_SECRET']}", 'x-archive-queue-derive': '0', 'x-archive-keep-old-version': '0'})
        try: urllib.request.urlopen(q, timeout=1500).read(); print('archive.org', f, 'sent')
        except Exception as e: print('archive.org FAILED', f, type(e).__name__, getattr(e, 'code', '')); bad = 1
sys.exit(bad)
