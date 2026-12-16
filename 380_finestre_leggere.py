# 380 - finestre leggere

A_CALDO = True
_VER = 1
_ICONA = {}
_DI_CHI = {}


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_380', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _chi_si():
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
    for dove, come in (('moduli.versione', 'APP_VERSION'), ('moduli.ui', 'APP_VERSION'), ('moduli.updater', 'CURRENT_VERSION')):
        try:
            v = str(getattr(__import__(dove, fromlist=[come]), come) or '')
            if v:
                return tuple(int(x) for x in v.strip().split('.')[:3] if x.isdigit()) >= (5, 3, 12)
        except Exception:
            continue
    return False


def _impronta(p):
    import hashlib
    import os
    p = os.path.abspath(str(p))
    k = (p, os.path.getmtime(p))
    if k not in _ICONA:
        with open(p, 'rb') as f:
            _ICONA[k] = hashlib.md5(f.read()).hexdigest()
    return _ICONA[k]


def _icone(tk):
    """Tk non libera mai le icone date a una finestra: si da' una volta sola, uguale per tutte."""
    W = tk.Wm
    o = W.__dict__.get('_o380_icona')
    if o is None:
        o = W._o380_icona = W.wm_iconbitmap

    def wm_iconbitmap(self, bitmap=None, default=None):
        p = default or bitmap
        try:
            if p and str(p).lower().endswith('.ico'):
                r = self._root()
                h = _impronta(p)
                messa = r.__dict__.get('_icona380')
                if messa == h:
                    return ''
                if messa is None or default:
                    x = o(self, default=p)
                    r._icona380 = h
                    return x
        except Exception:
            pass
        return o(self, bitmap, default)
    W.wm_iconbitmap = W.iconbitmap = wm_iconbitmap


def _immagini(tk):
    """Le maschere chiuse lasciano andare i loro disegni."""
    import sys
    import weakref
    from PIL import ImageTk
    P = ImageTk.PhotoImage
    o = P.__dict__.get('_o380_init')
    if o is None:
        o = P._o380_init = P.__init__

    def chiusa(e):
        for r in _DI_CHI.pop(str(e.widget), {}).values():
            try:
                r().foto.clear()
            except Exception:
                pass

    def __init__(self, image=None, size=None, **kw):
        m = kw.get('master')
        o(self, image, size, **kw)
        try:
            chi = sys._getframe(1).f_locals.get('self')
            if m is None or chi is None or type(getattr(chi, '__dict__', {}).get('foto')) is not dict:
                return
            t = m.winfo_toplevel()
            if not isinstance(t, tk.Toplevel):
                return
            n = str(t)
            if not t.__dict__.get('_leggera380'):
                t._leggera380 = True
                t.bind('<Destroy>', lambda e: chiusa(e) if str(e.widget) == n else None, add='+')
            _DI_CHI.setdefault(n, {}).setdefault(id(chi), weakref.ref(chi))
        except Exception:
            pass
    P.__init__ = __init__


def apply():
    if _spenta() or not _versione_5312():
        return False
    import tkinter as tk
    if getattr(tk.Wm, '_ver380', None) == _VER:
        return True
    _icone(tk)
    _immagini(tk)
    tk.Wm._ver380 = _VER
    print('[380] finestre leggere')
    return True


def revert():
    pass


try:
    apply()
except Exception as _e:
    print('patch 380: %s' % _e)
