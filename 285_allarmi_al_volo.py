# 285 - allarmi al volo: le SOLE righe di un problema vanno subito al server (Claude le legge in serata)

import os
import re
import sys
import json
import time
import glob
import threading

_VER = 1

# [28-11-2026] Utente: "procedi tu" (Claude in ascolto in serata da un altro PC) + "KaraDom non deve inviare nulla
# perche' si appesantisce". Quindi NIENTE registro intero: dalla scatola nera (282) si mandano solo le righe di un
# problema (errori, eccezioni, finestra ferma, [CRESCITA], crollo nativo), raggruppate, al massimo ogni 2 s, a
# karadom.it:8443/impulso/allarme. In una serata normale: poche o nessuna. Alla riapertura dopo un CROLLO NATIVO
# (riga 'Fatal'/'exception' in crash_nativo.log, patch 267) si mandano la traccia e le ultime 150 righe della scatola
# nera prima del crollo: quello che il diario (025) perdeva. Spegnibile: patch_285=0.

_URL = os.environ.get('KD_ALLARME_URL', 'https://karadom.it:8443/impulso/allarme')
ALLARME = re.compile(r'!! |ECCEZIONE|Traceback|Error\b|ERRORE|errore in applicazione|FIRMA NON VALIDA|'
                     r'FERMO iniziato|finestra ferma|\[CRESCITA\] dopo|non applicata a caldo|MemoryError|'
                     r'access violation|Fatal Python|segmentation', re.I)
IGNORA = re.compile(r"voto: non parte|basi_online\] cerca errore: HTTP Error 503|YT-SRV\] /get_url ko|"
                    r"\[diario\]|DirettaFB\]|\[285\]", re.I)


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_285', '1')).strip() in ('0', 'no', 'off')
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
    nome = os.environ.get('COMPUTERNAME', '') or '?'
    try:
        from moduli.versione import APP_VERSION as V
    except Exception:
        V = '?'
    return '%s-%s' % (nome, pc), V


def _manda(pc, v, tipo, righe):
    import urllib.request
    try:
        dati = json.dumps({'pc': pc, 'v': v, 'tipo': tipo, 'righe': righe[-300:]}).encode('utf-8')
        req = urllib.request.Request(_URL, data=dati, headers={'Content-Type': 'application/json',
                                                                'User-Agent': 'KaraDom allarmi'})
        urllib.request.urlopen(req, timeout=10).read()
        return True
    except Exception:
        return False


def _crollo_precedente(pc, v):
    """Se la sessione PRIMA di questa e' finita con un crollo nativo: traccia + ultime righe della scatola nera."""
    try:
        cand = [os.path.join(os.path.dirname(os.path.abspath(sys.executable)), 'log', 'crash_nativo.log'),
                os.path.join(os.environ.get('LOCALAPPDATA') or '', 'KaraDom', 'log', 'crash_nativo.log')]
        testo = ''
        for c in cand:
            if os.path.exists(c):
                with open(c, 'r', encoding='utf-8', errors='replace') as f:
                    testo = f.read()[-200000:]
                break
        blocchi = testo.split('===== avvio ')
        if len(blocchi) < 3:
            return
        prima = blocchi[-2]                                    # [-1] = questa sessione
        if not re.search(r'Fatal|exception', prima):
            return
        traccia = ['CRASH_NATIVO avvio ' + r for r in prima.strip().splitlines()][:120]
        st = getattr(sys, '_stato282', None) or {}
        coda = []
        d = os.path.dirname(st.get('percorso') or '')
        if d and os.path.isdir(d):
            files = sorted(glob.glob(os.path.join(d, '*.log')), key=os.path.getmtime)
            righe = []
            for f in files[-2:]:
                with open(f, 'r', encoding='utf-8', errors='replace') as h:
                    righe += h.read()[-400000:].splitlines()
            idx = [i for i, r in enumerate(righe) if '===== AVVIO KaraDom' in r]
            if len(idx) >= 2:
                coda = righe[max(idx[-2], idx[-1] - 150):idx[-1]]
        _manda(pc, v, 'CROLLO_PRECEDENTE', traccia + ['--- ultime righe prima del crollo ---'] + coda)
    except Exception:
        pass


def _gira():
    pc, v = _chi()
    _crollo_precedente(pc, v)
    file_ora, pos = None, 0
    visti = {}
    da_mandare = []
    ultimo_invio = 0.0
    while True:
        try:
            if _spenta():
                time.sleep(30)
                continue
            st = getattr(sys, '_stato282', None) or {}
            p = st.get('percorso')
            if p and p != file_ora:
                file_ora = p
                pos = 0 if file_ora else 0
                try:
                    if pos == 0 and os.path.getsize(p) > 0:
                        # si parte dalla riga di questo avvio, non dalle sessioni di prima dello stesso giorno
                        with open(p, 'rb') as f:
                            dati = f.read()
                        i = dati.rfind(b'===== AVVIO KaraDom')
                        pos = i if i >= 0 else len(dati)
                except Exception:
                    pass
            if file_ora:
                with open(file_ora, 'rb') as f:
                    f.seek(pos)
                    dati = f.read()
                    pos = f.tell()
                for r in dati.decode('utf-8', 'replace').splitlines():
                    if ALLARME.search(r) and not IGNORA.search(r):
                        k = re.sub(r'\d+', '#', r.split('] ', 1)[-1])[:120]
                        if time.time() - visti.get(k, 0) > 300 or 'Traceback' in r or '!! ' in r:
                            visti[k] = time.time()
                            da_mandare.append(r)
            if da_mandare and time.time() - ultimo_invio >= 2.0:
                if _manda(pc, v, 'allarme', da_mandare):
                    da_mandare = []
                elif len(da_mandare) > 500:
                    da_mandare = da_mandare[-300:]
                ultimo_invio = time.time()
        except Exception:
            pass
        time.sleep(1.0)


def apply():
    if _spenta():
        return False
    if getattr(sys, '_v285', None) == _VER:
        return True
    if getattr(sys, '_stato282', None) is None:
        print('[285] senza scatola nera (282) non c\'e\' niente da leggere: spenta')
        return False
    sys._v285 = _VER
    threading.Thread(target=_gira, daemon=True, name='allarmi_285').start()
    print('[285] allarmi al volo: le sole righe di un problema vanno al server')
    return True


def revert():
    return False


try:
    apply()
except Exception as _e:
    print('patch 285: %s' % _e)
