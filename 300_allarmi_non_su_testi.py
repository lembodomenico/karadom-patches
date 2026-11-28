# 300 - allarmi (285): le righe del testo del brano NON sono allarmi

import re
import sys
import threading

_VER = 1
A_CALDO = True

# [29-11-2026] Falsi allarmi in serata: KaraDom stampa le prime righe del testo del brano
# ("  ✅ Riga  6 [ 19524ms] TITOLO    : TU SEI STATO PER ME L'ECCEZIONE", engine.py:2368) e la 285 le mandava
# al server perche' contengono ERRORE / ECCEZIONE / Error. Qui si allarga solo IGNORA della 285 che sta girando:
# il suo filo legge IGNORA ad ogni giro, quindi vale subito, senza riavvio. Spegnibile: patch_300=0.

_TESTO = r"[✅❌] Riga +\d+ \[ *-?\d+ms\]"


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_300', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _globali_285():
    for t in threading.enumerate():
        if getattr(t, 'name', '') == 'allarmi_285':
            f = getattr(t, '_target', None)
            g = getattr(f, '__globals__', None)
            if isinstance(g, dict) and hasattr(g.get('IGNORA'), 'pattern'):
                return g
    return None


def apply():
    if getattr(sys, '_v300', None) == _VER:
        return True
    if _spenta():
        revert()
        return False
    g = _globali_285()
    if g is None:
        print('[300] filo della 285 non trovato: niente da fare')
        return False
    vecchio = g['IGNORA']
    salvato = getattr(sys, '_o300', None)
    if salvato and salvato[0] is g:
        vecchio = salvato[1]                      # riparto SEMPRE dall'originale salvato
    else:
        sys._o300 = (g, vecchio)
    g['IGNORA'] = re.compile(vecchio.pattern + '|' + _TESTO, vecchio.flags)
    sys._v300 = _VER
    print('[300] allarmi: le righe del testo del brano non sono piu\' allarmi')
    return True


def revert():
    s = getattr(sys, '_o300', None)
    if s:
        try:
            s[0]['IGNORA'] = s[1]
        except Exception:
            pass
    sys._v300 = None
    return True


try:
    apply()
except Exception as _e:
    print('patch 300: %s' % _e)
