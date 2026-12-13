# 339 - Carica basi attivo solo con il KDM

_VER = 1
A_CALDO = True
_VOCE = 'Carica basi...'


def _chi_si():
    import os
    if (os.environ.get('COMPUTERNAME', '') or '').upper() == 'LAPTOP-G5440392':
        return True
    try:
        from moduli.licensing import load_license
        d = load_license() or {}
        return (str(d.get('nome', '')).strip().lower(),
                str(d.get('cognome', '')).strip().lower()) in (('domenico', 'lembo'), ('marco', 'corradini'))
    except Exception:
        return False


def _versione_5312():
    return _versione_vera() and _chi_si()


def _versione_vera():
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
        return str(Database.get_config('patch_339', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _kdm():
    try:
        from moduli import licensing
        return bool(licensing.kdm_abilitato())
    except Exception:
        return False


def _nomi():
    n = {_VOCE}
    try:
        from moduli.i18n import _ as tr
        n.add(str(tr(_VOCE)))
    except Exception:
        pass
    return n


def _sistema(menu):
    try:
        ultimo = menu.index('end')
        if ultimo is None:
            return
        nomi = None
        for i in range(ultimo + 1):
            if menu.type(i) != 'command':
                continue
            if nomi is None:
                nomi = _nomi()
            if str(menu.entrycget(i, 'label')) in nomi:
                stato = 'normal' if _kdm() else 'disabled'
                if str(menu.entrycget(i, 'state')) != stato:
                    menu.entryconfig(i, state=stato)
                return
    except Exception as e:
        print('[339] %s' % e)


def apply():
    if _spenta() or not _versione_5312():
        return False
    import tkinter as tk
    M = tk.Menu
    if getattr(M, '_ver339', None) == _VER:
        return True
    if '_o339_popup' not in M.__dict__:
        M._o339_popup = M.tk_popup

    def tk_popup(self, x, y, entry=''):
        if getattr(M, '_ver339', None) is not None:
            _sistema(self)
        return M._o339_popup(self, x, y, entry)

    tk_popup._p339 = True
    if getattr(M.tk_popup, '_p339', False) or not getattr(M, '_g339', False):
        M.tk_popup = tk_popup
        M._g339 = True
    M._ver339 = _VER
    print('[339] Carica basi attivo solo con il KDM (v%d, KDM %s)' % (_VER, 'si' if _kdm() else 'no'))
    return True
