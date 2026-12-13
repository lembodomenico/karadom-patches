# 319 - dj legge i deck

import importlib
import importlib.util
import os
import sys

_VER = 1
A_CALDO = True
_NOMI = ('persist', 'typeinfo', 'automation', 'stream')


def _cartelle():
    base = os.path.dirname(os.path.abspath(sys.executable))
    c = [p for p in sys.path if isinstance(p, str)]
    c += [os.path.join(base, 'karadom_dj_motore', 'py'), os.path.join(base, 'dipendenze', 'karadom_dj', 'py')]
    for p in c:
        d = os.path.join(p, 'comtypes')
        if os.path.isfile(os.path.join(d, 'stream.py')):
            yield d


def _carica(comtypes, nome):
    pieno = 'comtypes.' + nome
    try:
        importlib.import_module(pieno)
        return 'presente'
    except ImportError:
        pass
    for d in _cartelle():
        f = os.path.join(d, nome + '.py')
        if not os.path.isfile(f):
            continue
        try:
            spec = importlib.util.spec_from_file_location(pieno, f)
            m = importlib.util.module_from_spec(spec)
            sys.modules[pieno] = m
            spec.loader.exec_module(m)
            setattr(comtypes, nome, m)
            return 'caricato da ' + d
        except Exception as e:
            sys.modules.pop(pieno, None)
            print('[319] %s da %s: %s' % (pieno, d, e))
    return None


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


def apply():
    if not _versione_5312():
        return True
    if getattr(sys, '_dj319', 0) >= _VER:
        return True
    try:
        import comtypes
    except Exception as e:
        print('[319] comtypes assente: %s' % e)
        return False
    ok = True
    for nome in _NOMI:
        esito = _carica(comtypes, nome)
        print('[319] comtypes.%s: %s' % (nome, esito))
        ok = ok and esito is not None
    if ok:
        sys._dj319 = _VER
    return ok
