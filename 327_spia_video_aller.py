# 327 - spia video sul PC di Aller (LAPTOP-G5440392): ogni brano aperto va al server con VLC si/no ed esito

import os
import re
import sys
import json
import time
import threading

_VER = 1
A_CALDO = True

# [12-12-2026] Utente: "metti una spia nel caso lo apra". Il PC di Aller (5.3.11) dava "Impossibile estrarre testo
# dal file" sui video perche' mancava dipendenze\vlc; l'11-12 21:53 gli e' arrivata la 323 che scarica VLC. Questa
# spia dice se i video adesso partono: SOLO su LAPTOP-G5440392, non tocca niente, guarda e basta.
# Manda (tipo SPIA327, il medico del server la ignora): stato VLC e coda del diario della 323 all'avvio e dopo 2 e
# 10 minuti; per ogni brano aperto nome, estensione, video si/no, VLC si/no, esito ed errore; le finestre di errore
# mostrate all'utente. Spegnibile: patch_327=0.

_PC = 'LAPTOP-G5440392'
_URL = os.environ.get('KD_ALLARME_URL', 'https://karadom.it:8443/impulso/allarme')
_coda = []
_lock = threading.Lock()


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_327', '1')).strip() in ('0', 'no', 'off')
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
    return '%s-%s' % (os.environ.get('COMPUTERNAME', '') or '?', pc), V


def _manda(righe):
    import urllib.request
    pc, v = _chi()
    try:
        dati = json.dumps({'pc': pc, 'v': v, 'tipo': 'SPIA327', 'righe': righe[-200:]}).encode('utf-8')
        req = urllib.request.Request(_URL, data=dati, headers={'Content-Type': 'application/json',
                                                                'User-Agent': 'KaraDom allarmi'})
        urllib.request.urlopen(req, timeout=10).read()
        return True
    except Exception:
        return False


def _metti(riga):
    with _lock:
        _coda.append(time.strftime('%H:%M:%S ') + riga)


def _sistema():
    try:
        import tkinter
        r = getattr(tkinter, '_default_root', None)
        return getattr(r, '_karadom_system', None) if r is not None else None
    except Exception:
        return None


def _stato_vlc():
    app = os.path.dirname(os.path.abspath(sys.executable))
    loc = os.path.join(os.environ.get('LOCALAPPDATA') or '', 'KaraDom')
    parti = []
    for base in (os.path.join(app, 'dipendenze', 'vlc'), os.path.join(loc, 'dipendenze', 'vlc')):
        dll = os.path.join(base, 'libvlc.dll')
        n = 0
        try:
            n = len(os.listdir(os.path.join(base, 'plugins'))) if os.path.isdir(os.path.join(base, 'plugins')) else 0
        except Exception:
            pass
        parti.append('%s: libvlc %s, cartelle plugin %d' % (base, 'SI' if os.path.exists(dll) else 'NO', n))
    s = _sistema()
    eng = getattr(s, 'engine', None) if s is not None else None
    parti.append('engine.vlc_available=%s' % (getattr(eng, 'vlc_available', '?') if eng is not None else 'motore non pronto'))
    parti.append('PYTHON_VLC_LIB_PATH=%s' % os.environ.get('PYTHON_VLC_LIB_PATH', '-'))
    diario = []
    try:
        with open(os.path.join(loc, 'dipendenze_log.txt'), 'r', encoding='utf-8', errors='replace') as f:
            diario = [r.rstrip() for r in f.read()[-6000:].splitlines()[-15:]]
    except Exception as e:
        diario = ['diario 323 non leggibile: %s' % e]
    return parti, diario


def _rapporto(quando):
    parti, diario = _stato_vlc()
    _metti('STATO VLC (%s) | %s' % (quando, ' | '.join(parti)))
    for r in diario:
        _metti('diario 323: ' + r)


def _avvolgi():
    try:
        from moduli import system as S
    except Exception:
        return False
    C = getattr(S, 'KaraokeMonitorSystem', None)
    if C is None:
        return False
    if getattr(C, '_ver327', None) == _VER:
        return True
    orig = C.__dict__.get('_o327_load') or C.load_file
    C._o327_load = orig

    def load_file(self, file_path, *a, _o=orig, **k):
        t = time.time()
        esito, err = None, None
        try:
            esito = _o(self, file_path, *a, **k)
            return esito
        except BaseException as e:
            err = repr(e)[:200]
            raise
        finally:
            try:
                eng = getattr(self, 'engine', None)
                nome = str(file_path).replace('\\', '/').split('/')[-1]
                _metti('BRANO %s | ext %s | video %s | vlc %s | esito %s | %.1f s | errore %s' % (
                    nome[:120], os.path.splitext(nome)[1].lower(), getattr(eng, 'is_video', '?'),
                    getattr(eng, 'vlc_available', '?'), esito, time.time() - t,
                    err or getattr(self, 'last_error', None) or '-'))
            except Exception:
                pass
    C.load_file = load_file
    C._ver327 = _VER
    return True


def _finestre_errore():
    try:
        from tkinter import messagebox as M
    except Exception:
        return
    if getattr(M, '_v327', None):
        return
    for nome in ('showerror', 'showwarning'):
        o = getattr(M, nome, None)
        if o is None:
            continue

        def f(*a, _o=o, _n=nome, **k):
            try:
                testo = ' / '.join(str(x) for x in list(a)[:2] + [k.get('title', ''), k.get('message', '')] if x)
                _metti('FINESTRA %s: %s' % (_n, testo[:300]))
            except Exception:
                pass
            return _o(*a, **k)
        setattr(M, nome, f)
    M._v327 = True


_RIGHE = re.compile(r'VLC|vlc|\.mp4|\.mkv|\.avi|\.wmv|\.mov|\.flv|\.mpe?g|\.webm|Impossibile|\[LOAD\]|\[323\]|'
                    r'WinError 193|libvlc', re.I)


def _gira():
    inizio = time.time()
    fatti = set()
    file_ora, pos = None, 0
    while True:
        time.sleep(2.0)
        try:
            if _spenta():
                continue
            _avvolgi()
            _finestre_errore()
            for quando, dopo in (('avvio', 25), ('dopo 2 min', 120), ('dopo 10 min', 600)):
                if quando not in fatti and time.time() - inizio >= dopo:
                    fatti.add(quando)
                    _rapporto(quando)
            # righe della scatola nera su VLC e video
            st = getattr(sys, '_stato282', None) or {}
            p = st.get('percorso')
            if p and p != file_ora:
                file_ora = p
                try:
                    with open(p, 'rb') as f:
                        d = f.read()
                    i = d.rfind(b'===== AVVIO KaraDom')
                    pos = i if i >= 0 else len(d)
                except Exception:
                    pos = 0
            if file_ora:
                with open(file_ora, 'rb') as f:
                    f.seek(pos)
                    d = f.read()
                    pos = f.tell()
                visti = 0
                for r in d.decode('utf-8', 'replace').splitlines():
                    if _RIGHE.search(r) and '[327]' not in r and visti < 40:
                        visti += 1
                        _metti('riga: ' + r[:300])
            with _lock:
                da = list(_coda)
            if da and _manda(da):
                with _lock:
                    del _coda[:len(da)]
            elif len(da) > 400:
                with _lock:
                    del _coda[:len(da) - 200]
        except Exception:
            pass


def apply():
    if (os.environ.get('COMPUTERNAME', '') or '').upper() != _PC:
        return False
    if _spenta():
        return False
    if getattr(sys, '_v327', None) == _VER:
        return True
    sys._v327 = _VER
    _avvolgi()
    threading.Thread(target=_gira, daemon=True, name='spia_video_327').start()
    print('[327] spia video accesa')
    return True


def revert():
    return False
