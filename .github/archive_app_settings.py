#!/usr/bin/env python3
"""Uploads a folder's app_*.json to the archive.org item when its copy there is another one: archive_app_settings.py FOLDER
Run by GitHub Actions in sho-foro-mushafs after pull_app_settings.py (the user, 2026-12-14: no Mac needed). The account's keys
come from the repository's encrypted secrets (IA_ACCESS, IA_SECRET); they are never printed."""
import glob, hashlib, json, os, sys, urllib.request
ITEM = 'sho-foro-mushafs'
with urllib.request.urlopen(f'https://archive.org/metadata/{ITEM}/files', timeout=60) as r: there = {f['name']: f.get('md5') for f in json.load(r)['result']}
bad = 0
for f in sorted(glob.glob(os.path.join(sys.argv[1], 'app_*.json'))):
    name, data = os.path.basename(f), open(f, 'rb').read()
    if there.get(name) == hashlib.md5(data).hexdigest(): continue
    q = urllib.request.Request(f'https://s3.us.archive.org/{ITEM}/{name}', data=data, method='PUT', headers={
        'Authorization': f"LOW {os.environ['IA_ACCESS']}:{os.environ['IA_SECRET']}", 'Content-Type': 'application/json', 'x-archive-queue-derive': '0', 'x-archive-keep-old-version': '0'})
    try: urllib.request.urlopen(q, timeout=180).read(); print('archive.org:', name)
    except Exception as e: print('archive.org FAILED:', name, type(e).__name__, getattr(e, 'code', '')); bad = 1
sys.exit(bad)
