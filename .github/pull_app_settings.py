#!/usr/bin/env python3
"""Keeps a folder's copies of the apps' signed settings files as the portal has them: pull_app_settings.py FOLDER
Runs without the Mac (the user, 2026-12-14): by cron on albara2 (apps/quran/sets) and by GitHub Actions in the repository
sho-foro-mushafs (.github/workflows/app-settings.yml). It needs no key or password: the files are public and carry the portal's
signature, checked here against the public keys before a copy is replaced. The portal down, or an answer that is not ours or is
older: the copy stays as it is. Prints the names of the files it changed."""
import base64, json, os, subprocess, sys, tempfile, urllib.request
PORTAL = 'https://albara.ramli.net/apps/quran/portal/app.php?platform={}&app={}'
APPS = ['net.ramli.albara.sho.n', 'net.ramli.albara.jam.p', 'net.ramli.albara.kharaz.p']
KEYS = ['MFkwEwYHKoZIzj0CAQYIKoZIzj0DAQcDQgAEdOKXQgvMORTgH792pvUbm2Ggqtxjg5H6hrx+K2DV5Yxhdivdmtn5KLvrjnL3/jTCMCyk6MEeavu9nGU6J7lbCQ==',
        'MFkwEwYHKoZIzj0CAQYIKoZIzj0DAQcDQgAE8jfOtYY4jVbirev0onM8jbTeC4Xw79Rd8dNx/gtSQ2pKGmiVUf56wIGcXLRBoPDcfjsDJqqzuIgv5AOnVErUGw==']


def made(data, platform, app):          # the file's time when it is ours, whole and for this app, else 0
    try:
        j = json.loads(data); body = j['body'].encode(); b = json.loads(body)
        if b['app'] != app or b['platform'] != platform: return 0
        with tempfile.TemporaryDirectory() as t:
            open(f'{t}/s', 'wb').write(base64.b64decode(j['sig'])); open(f'{t}/b', 'wb').write(body)
            for k in KEYS:
                open(f'{t}/k', 'w').write(f'-----BEGIN PUBLIC KEY-----\n{k[:64]}\n{k[64:]}\n-----END PUBLIC KEY-----\n')
                if subprocess.run(['openssl', 'dgst', '-sha256', '-verify', f'{t}/k', '-signature', f'{t}/s', f'{t}/b'], capture_output=True).returncode == 0: return int(b['made'])
    except Exception: pass
    return 0


folder = sys.argv[1]; failed = 0
for p in ('ios', 'android'):
    for a in APPS:
        f = os.path.join(folder, f'app_{p}_{a}.json')
        try:
            with urllib.request.urlopen(urllib.request.Request(PORTAL.format(p, a), headers={'User-Agent': 'settings-copy'}), timeout=30) as r: new = r.read()
        except Exception as e: print('no answer:', p, a, type(e).__name__, file=sys.stderr); failed += 1; continue
        old = open(f, 'rb').read() if os.path.exists(f) else b''
        if new == old: continue
        m = made(new, p, a)
        if not m: print('not our file:', p, a, file=sys.stderr); failed += 1; continue
        if old and made(old, p, a) > m: continue
        with open(f + '.new', 'wb') as o: o.write(new)
        os.chmod(f + '.new', 0o644); os.replace(f + '.new', f); print(os.path.basename(f))
sys.exit(1 if failed == 6 else 0)
