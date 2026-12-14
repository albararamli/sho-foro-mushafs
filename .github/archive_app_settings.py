#!/usr/bin/env python3
"""Uploads the apps' signed settings files to the archive.org item when its copies are other ones: archive_app_settings.py
Run by GitHub Actions in sho-foro-mushafs beside pull_app_settings.py (the user, 2026-12-14: no Mac needed). Takes each file from the
portal and checks its signature first. Whether and how often is chosen in the portal («تحديث النسخ»). The account's keys come from the
repository's encrypted secrets (IA_ACCESS, IA_SECRET); they are never printed."""
import hashlib, json, os, sys, urllib.request
from pull_app_settings import PORTAL, ask, due, get, made, names
ITEM = 'sho-foro-mushafs'
want = ask('archive')
if not want: sys.exit(0)
there = {f['name']: f for f in json.loads(get(f'https://archive.org/metadata/{ITEM}/files'))['result']}
bad = 0
for name, p, a in names():
    mine, old = want['files'].get(name), there.get(name, {})
    if not mine or old.get('md5') == mine['md5'] or not due(want, mine['made'], int(old.get('mtime', 0))): continue
    data = get(PORTAL.format(p, a))
    if not made(data, p, a): print('not our file:', name); bad = 1; continue
    if old.get('md5') == hashlib.md5(data).hexdigest(): continue
    q = urllib.request.Request(f'https://s3.us.archive.org/{ITEM}/{name}', data=data, method='PUT', headers={
        'Authorization': f"LOW {os.environ['IA_ACCESS']}:{os.environ['IA_SECRET']}", 'Content-Type': 'application/json', 'x-archive-queue-derive': '0', 'x-archive-keep-old-version': '0'})
    try: urllib.request.urlopen(q, timeout=180).read(); print('archive.org:', name)
    except Exception as e: print('archive.org FAILED:', name, type(e).__name__, getattr(e, 'code', '')); bad = 1
sys.exit(bad)
