# 308 - opzioni

_VER = 1

import sys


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


def _niente(self, *a, **k):
    return None


_SISTEMA = ('_voto_parti', '_voto_ferma', '_voto_mostra')


def _sistema():
    try:
        from moduli import system as S
    except Exception:
        return False
    C = getattr(S, 'KaraokeMonitorSystem', None)
    if C is None:
        return False
    for n in _SISTEMA:
        setattr(C, n, _niente)
    d = getattr(S, '_DELLA_034', None)
    if isinstance(d, dict):
        for n in _SISTEMA:
            if n in d:
                d[n] = _niente
    for n in _SISTEMA:
        if n in S.__dict__:
            S.__dict__[n] = _niente
    return True


def _opzioni():
    mo = sys.modules.get('moduli.opzioni')
    if mo is None:
        try:
            from moduli import opzioni as mo
        except Exception:
            return False
    fatto = False
    for nome in dir(mo):
        o = getattr(mo, nome, None)
        if isinstance(o, type) and hasattr(o, 'create_tab_voto'):
            o.create_tab_voto = _niente
            fatto = True
    d = getattr(mo, '_DELLA_034', None)
    if isinstance(d, dict) and 'create_tab_voto' in d:
        d['create_tab_voto'] = _niente
    if 'create_tab_voto' in mo.__dict__:
        mo.__dict__['create_tab_voto'] = _niente
    return fatto


def apply():
    if not _versione_5312():
        return False
    try:
        from moduli.database import Database
        Database.set_config('voto_acceso', '0')
    except Exception:
        pass
    a = _sistema()
    b = _opzioni()
    print('[308] sistema=%s opzioni=%s' % (a, b))
    return a or b
