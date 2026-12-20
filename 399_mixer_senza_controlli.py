A_CALDO = True
_VER = 5

import sys

_STATO = {'richieste': None}


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_399', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _versione_5312():
    for dove, come in (('moduli.versione', 'APP_VERSION'), ('moduli.ui', 'APP_VERSION'),
                       ('moduli.updater', 'CURRENT_VERSION')):
        try:
            v = str(getattr(__import__(dove, fromlist=[come]), come) or '')
            if v:
                return tuple(int(x) for x in v.split('.')[:3]) >= (5, 3, 12)
        except Exception:
            continue
    return False


def _richieste(func, root, prima):
    try:
        celle = [c.cell_contents for c in (func.__closure__ or ())]
        fv = dict(zip(func.__code__.co_freevars, celle))
    except Exception:
        return False
    conf = fv.get('db_remoto_configurato')
    start = fv.get('start_remote_blink')
    stop = fv.get('stop_remote_blink')
    if not (callable(start) and callable(stop)):
        return False
    try:
        if callable(conf) and not conf():
            return True
    except Exception:
        pass

    def _al_avviso(dati):
        try:
            n = int((dati or {}).get('n') or 0)
        except Exception:
            n = 1
        try:
            root.after(0, start if n > 0 else stop)
        except Exception:
            pass
    sys._kd_richiesta = _al_avviso
    _STATO['richieste'] = True
    return True

def apply():
    if _spenta() or not _versione_5312():
        return False
    import tkinter
    M = tkinter.Misc
    if getattr(M, '_v399', None) == _VER:
        return True
    prima = getattr(M, '_o399_after', None) or M.after
    M._o399_after = prima

    def after(self, ms, func=None, *args):
        if func is not None and getattr(func, '__name__', '') == '_sync_poll_mixer':
            return 'after#399'
        if func is not None and getattr(func, '__name__', '') == 'check_remote_requests' and getattr(sys, '_v284', 0) >= 2:
            if _STATO['richieste'] is not None:
                return 'after#399'
            try:
                if _richieste(func, self, prima):
                    return 'after#399'
            except Exception as e:
                print("[399] richieste remote: %s" % e)
        return prima(self, ms, func, *args)

    M.after = after
    M._v399 = _VER
    return True
