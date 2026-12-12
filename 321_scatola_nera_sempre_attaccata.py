# 321 - scatola nera sempre attaccata

import sys
import time
import threading

_VER = 1
A_CALDO = True


def _versione_5312():
    for dove, come in (('moduli.versione', 'APP_VERSION'), ('moduli.ui', 'APP_VERSION'),
                       ('moduli.updater', 'CURRENT_VERSION')):
        try:
            v = str(getattr(__import__(dove, fromlist=[come]), come) or '')
            if v:
                return tuple(int(x) for x in v.strip().split('.')[:3] if x.isdigit()) >= (5, 3, 12)
        except Exception:
            continue
    return False


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_321', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _catena(o):
    fuori = []
    while o is not None and len(fuori) < 12:
        fuori.append(o)
        try:
            o = vars(o).get('_vero')
        except TypeError:
            break
    return fuori


def _ha_nera(o):
    return any(getattr(type(x), '_nera282', False) for x in _catena(o))


def _fondo(o):
    c = _catena(o)
    for x in reversed(c):
        try:
            if '_vero' in vars(x):
                return x
        except TypeError:
            continue
    return None


def _classe_nera():
    try:
        st = getattr(sys, '_stato282', None) or {}
        if st.get('fd') is None:
            return None
        th = st.get('th')
        N = th._target.__globals__.get('_Nera') if th is not None else None
        return N if getattr(N, '_nera282', False) else None
    except Exception:
        return None


def _guardia():
    cima = {'stdout': None, 'stderr': None}
    while True:
        for nome in ('stdout', 'stderr'):
            try:
                ora = getattr(sys, nome)
                if _ha_nera(ora):
                    cima[nome] = ora
                    continue
                t = cima[nome]
                f = _fondo(t) if t is not None else None
                if f is None:
                    N = _classe_nera()
                    if N is None:
                        continue
                    t = N(ora, err=(nome == 'stderr'))
                    cima[nome] = t
                else:
                    f._vero = ora
                setattr(sys, nome, t)
                print('[321] %s staccato da %s.%s: riattaccato' % (nome, type(ora).__module__, type(ora).__name__))
            except Exception:
                pass
        time.sleep(1.0)


def apply():
    if not _versione_5312() or _spenta():
        return False
    if getattr(sys, '_kd321', None) == _VER:
        return True
    sys._kd321 = _VER
    threading.Thread(target=_guardia, name='scatola_321', daemon=True).start()
    return True


def revert():
    return False


try:
    apply()
except Exception as _e:
    print('patch 321: %s' % _e)
