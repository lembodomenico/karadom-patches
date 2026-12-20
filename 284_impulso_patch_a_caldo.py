# 284 - impulso: le patch pubblicate arrivano a TUTTI i KaraDom accesi nel momento in cui si manda l'impulso

import os
import sys
import json
import time
import random
import threading

A_CALDO = True
_VER = 4

# [28-11-2026] Utente: "deve andar bene per tutti quanti", "devi mandare tu un impulso a tutti i computer collegati",
# "KaraDom non deve inviare nulla perche' si appesantisce". Le patch pubblicate si scaricavano solo all'avvio.
# Qui KaraDom apre UNA linea verso karadom.it:8443 (/impulso/ascolta) e la tiene aperta senza mandare niente: dal
# server arriva solo una riga di vita ogni 50 s. Quando, dopo una pubblicazione, il server manda l'impulso
# ("event: patch" con il commit), KaraDom scarica SUBITO le patch pubblicate (updater.scarica_patch_adesso, stessa
# firma controllata dell'avvio, direttamente da quel commit: niente attesa della cache di GitHub) e la 283 le applica
# fra un brano e l'altro (le nuove, e quelle cambiate con 'A_CALDO = True'). Se la linea cade si riapre da sola
# (attesa crescente fino a 5 minuti, mai a raffica). Spegnibile: patch_284=0.

_URL = os.environ.get('KD_IMPULSO_URL', 'https://karadom.it:8443/impulso/ascolta')


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_284', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _chi():
    pc = '?'
    try:
        from moduli import licensing as L
        c, m = L.get_hardware_id()
        pc = L.generate_serial(c, m)
    except Exception:
        pass
    try:
        from moduli.versione import APP_VERSION as V
    except Exception:
        V = '?'
    return pc, V


def _scarica(sha):
    import moduli.updater as up
    prima = getattr(up, '_base_patches', None)
    try:
        if sha and len(sha) >= 7 and hasattr(up, 'PATCHES_RAW'):
            base = '%s/%s' % (up.PATCHES_RAW, sha)
            up._base_patches = lambda: base               # direttamente dal commit dell'impulso
        nuove = up.scarica_patch_adesso() or []
        print('[284] impulso ricevuto: patch controllate%s'
              % ((', nuove: ' + ', '.join(os.path.basename(n) for n in nuove)) if nuove else ' (la 283 applica quelle cambiate)'))
    except Exception as e:
        print('[284] scarico dopo impulso: %s' % e)
    finally:
        if prima is not None:
            up._base_patches = prima


def _ascolta():
    import urllib.request
    import urllib.parse
    pc, V = _chi()
    url = _URL + '?' + urllib.parse.urlencode({'pc': pc, 'v': V, 'l': _VER})
    attesa = 5.0
    fatti = set()
    while True:
        if _spenta():
            time.sleep(60)
            continue
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'KaraDom impulso', 'Accept': 'text/event-stream'})
            with urllib.request.urlopen(req, timeout=130) as r:      # il server scrive almeno ogni 50 s
                attesa = 5.0
                evento, dati = None, ''
                for grezza in r:
                    riga = grezza.decode('utf-8', 'replace').rstrip('\r\n')
                    if riga.startswith('event:'):
                        evento = riga[6:].strip()
                    elif riga.startswith('data:'):
                        dati += riga[5:].strip()
                    elif riga == '':
                        if evento and evento != 'patch':
                            try:
                                d = json.loads(dati or '{}')
                            except Exception:
                                d = {}
                            f = getattr(sys, '_kd_' + evento, None)
                            if f is not None:
                                try:
                                    f(d)
                                except Exception as e:
                                    print('[284] avviso %s: %s' % (evento, e))
                        if evento == 'patch':
                            try:
                                d = json.loads(dati or '{}')
                            except Exception:
                                d = {}
                            if d.get('id') not in fatti:
                                fatti.add(d.get('id'))
                                threading.Thread(target=_scarica, args=(str(d.get('sha') or ''),), daemon=True,
                                                 name='impulso_scarica_284').start()
                        evento, dati = None, ''
        except Exception:
            pass
        time.sleep(attesa + random.uniform(0, attesa))              # mai tutti insieme dopo un riavvio del server
        attesa = min(attesa * 2, 300.0)


def apply():
    if _spenta():
        return False
    if getattr(sys, '_v284', None) == _VER:
        return True
    try:
        import moduli.updater as up
        if not hasattr(up, 'scarica_patch_adesso'):
            return False
    except Exception:
        return False
    sys._v284 = _VER
    threading.Thread(target=_ascolta, daemon=True, name='impulso_284').start()
    print('[284] linea dell\'impulso aperta: le patch pubblicate arrivano anche a KaraDom acceso')
    return True


def revert():
    return False


try:
    apply()
except Exception as _e:
    print('patch 284: %s' % _e)
