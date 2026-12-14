#!/usr/bin/env python3
"""Keeps a folder's copies of the apps' signed settings files as the portal has them: pull_app_settings.py FOLDER albara2|github
Runs without the Mac (the user, 2026-12-14): by cron on albara2 (apps/quran/sets) and by GitHub Actions in the repository
sho-foro-mushafs (.github/workflows/app-settings.yml). It needs no key or password: the files are public and carry the portal's
signature, checked here against the public keys before a copy is replaced. The portal down, or an answer that is not ours or is
older: the copy stays as it is. Whether and how often it copies is chosen in the portal («تحديث النسخ», copies_ask.php). Prints the
names of the files it changed."""
import base64, hashlib, json, os, subprocess, sys, tempfile, time, urllib.request
PORTAL = 'https://albara.ramli.net/apps/quran/portal/app.php?platform={}&app={}'
ASK = 'https://albara.ramli.net/apps/quran/portal/copies_ask.php?site={}'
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


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'settings-copy'}), timeout=30) as r: return r.read()


def ask(site):          # what the portal wants of this place's task; None: no answer, so nothing is copied
    try: return json.loads(get(ASK.format(site)))
    except Exception as e: print('the portal does not answer:', type(e).__name__, file=sys.stderr)


def due(want, new_made, last):          # may the copy be replaced now? new_made: the portal's file; last: when the copy was last replaced
    return new_made <= want['now'] or (want['on'] and time.time() - last >= want['every'] * 60)


def names():
    for p in ('ios', 'android'):
        for a in APPS: yield f'app_{p}_{a}.json', p, a


if __name__ == '__main__':
    folder, want = sys.argv[1], ask(sys.argv[2])
    for name, p, a in names() if want else ():
        f, there = os.path.join(folder, name), want['files'].get(name)
        old = open(f, 'rb').read() if os.path.exists(f) else b''
        if not there or hashlib.md5(old).hexdigest() == there['md5']: continue
        last = made(old, p, a) if old else 0
        if not due(want, there['made'], last): continue
        try: new = get(PORTAL.format(p, a))
        except Exception as e: print('no answer:', name, type(e).__name__, file=sys.stderr); continue
        m = made(new, p, a)
        if not m: print('not our file:', name, file=sys.stderr); continue
        if last > m: continue
        with open(f + '.new', 'wb') as o: o.write(new)
        os.chmod(f + '.new', 0o644); os.replace(f + '.new', f); print(name)
