# 286 - server YouTube sempre aggiornato, come Karaoke 5: all'avvio confronta yt-dlp con l'ultimo e lo aggiorna

import sys
import json
import time
import threading

_VER = 1
A_CALDO = True

# [28-11-2026] Biccio: YouTube con la tonalita' "molto lento ad avviare la base" (prima partiva subito).
# Causa misurata: il server YouTube interno (dipendenze\ytdlp_local_server.py, porta 9877) usa la SUA copia di yt-dlp
# (pyserver) ferma al 19-08-2026: l'aggiornamento automatico rinnova solo yt-dlp.exe. Con YouTube cambiato il server
# FALLISCE ("nessun formato utilizzabile") dopo 12-15 s su ogni video, il pre-scarico va in errore 500 e KaraDom
# ripiega sulla strada lenta (scarica tutto il video per estrarre l'audio della tonalita').
# Misura 28-11 sugli stessi 3 video: prima 14,5/12,1/13,9 s ed errore; aggiornato 3,2/3,2/2,9 s e OK.
# Il server sa gia' aggiornarsi (/update) ma nessuno lo chiamava. Qui lo stesso principio di Karaoke 5
# (ytdlp_startup.py): versione del server contro l'ultima su PyPI; se diverse -> /update (il server si aggiorna col
# suo python e si riavvia da solo; se l'aggiornamento fallisce resta la versione di prima). Si fa all'avvio e poi
# una volta al giorno, MAI mentre suona un brano (il server resta giu' circa 20 s). Spegnibile: patch_286=0.

PORTA = 9877


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_286', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _log(m):
    try:
        print('[286] %s' % m)
    except Exception:
        pass


def _norma(v):
    try:
        return '.'.join(str(int(p)) for p in str(v).split('.'))
    except Exception:
        return str(v or '')


def _versione_server():
    import urllib.request
    for _ in range(3):
        try:
            with urllib.request.urlopen('http://127.0.0.1:%d/version' % PORTA, timeout=5) as r:
                return json.loads(r.read().decode('utf-8')).get('yt_dlp_version')
        except Exception:
            time.sleep(2)
    return None


def _ultima():
    import urllib.request
    try:
        req = urllib.request.Request('https://pypi.org/pypi/yt-dlp/json', headers={'User-Agent': 'KaraDom/1.0'})
        with urllib.request.urlopen(req, timeout=10) as r:
            return json.loads(r.read().decode('utf-8'))['info']['version']
    except Exception as e:
        _log('ultima versione non letta (%s)' % e)
        return None


def _suona():
    try:
        m = sys.modules.get('moduli.brani_utente')
        s = m._SISTEMA[0] if m is not None else None
        return bool(s is not None and getattr(s, 'is_playing', False))
    except Exception:
        return False


def controlla():
    """Torna 'aggiornato', 'gia ultima', o il motivo per cui non ha fatto niente."""
    import urllib.request
    ora = _versione_server()
    if not ora:
        return 'server YouTube non acceso'
    ult = _ultima()
    if not ult:
        return 'ultima versione non disponibile'
    if _norma(ora) == _norma(ult):
        return 'gia ultima (%s)' % ora
    if _suona():
        return 'brano in corso: riprovo dopo'
    _log('server YouTube con yt-dlp %s, ultimo %s: lo aggiorno (come Karaoke 5)' % (ora, ult))
    try:
        with urllib.request.urlopen('http://127.0.0.1:%d/update' % PORTA, timeout=15) as r:
            json.loads(r.read().decode('utf-8'))
    except Exception as e:
        return 'update non partito (%s)' % e
    for _ in range(60):                                     # di solito ~20 s
        time.sleep(5)
        v = _versione_server()
        if v and _norma(v) == _norma(ult):
            _log('server YouTube aggiornato a %s' % v)
            return 'aggiornato'
    v = _versione_server()
    _log('aggiornamento non riuscito: il server resta con %s' % (v or '?'))
    return 'non riuscito'


def _gira():
    time.sleep(40)                                          # dopo l'avvio: il server YouTube parte con KaraDom
    while True:
        try:
            if not _spenta():
                esito = controlla()
                if esito.startswith('brano in corso'):
                    time.sleep(120)
                    continue
                _log('controllo yt-dlp del server: %s' % esito)
        except Exception as e:
            _log('errore: %s' % e)
        time.sleep(24 * 3600)


def apply():
    if _spenta():
        return False
    if getattr(sys, '_v286', None) == _VER:
        return True
    sys._v286 = _VER
    threading.Thread(target=_gira, daemon=True, name='yt_server_aggiorna_286').start()
    _log('il server YouTube si tiene aggiornato da solo (come Karaoke 5)')
    return True


def revert():
    return False


try:
    apply()
except Exception as _e:
    print('patch 286: %s' % _e)
