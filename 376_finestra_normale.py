# 376 - finestra normale

A_CALDO = True
_VER = 1


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_376', '1')).strip() in ('0', 'no', 'off')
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
    for dove, come in (('moduli.versione', 'APP_VERSION'), ('moduli.ui', 'APP_VERSION'),
                       ('moduli.updater', 'CURRENT_VERSION')):
        try:
            v = str(getattr(__import__(dove, fromlist=[come]), come) or '')
            if v:
                return tuple(int(x) for x in v.split('.')[:3]) >= (5, 3, 12)
        except Exception:
            continue
    return False


def _api():
    import ctypes
    from ctypes import wintypes as w
    u = ctypes.WinDLL('user32', use_last_error=True)
    u.GetWindowLongW.argtypes = [w.HWND, ctypes.c_int]
    u.GetWindow.argtypes, u.GetWindow.restype = [w.HWND, ctypes.c_uint], w.HWND
    u.SetWindowPos.argtypes = [w.HWND, w.HWND] + [ctypes.c_int] * 4 + [ctypes.c_uint]
    return u, w, ctypes


def _davanti_di(u, w, ctypes, h):
    """Gli avvisi legati alla maschera che adesso stanno davanti a tutto."""
    out = []
    P = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)

    def cb(x, _l):
        if x != h and u.IsWindowVisible(w.HWND(x)) and u.GetWindowLongW(x, -20) & 8:
            m, n = u.GetWindow(x, 4), 0
            while m and n < 6:
                if m == h:
                    out.append(x)
                    break
                m, n = u.GetWindow(m, 4), n + 1
        return True
    u.EnumThreadWindows(ctypes.windll.kernel32.GetCurrentThreadId(), P(cb), 0)
    return out


def _avvisi(root):
    """Avvisi ed errori disegnati da KaraDom: davanti a tutto."""
    import re
    import tkinter as tk
    from tkinter import simpledialog
    pila = list(root.winfo_children())
    while pila:
        t = pila.pop()
        if not isinstance(t, tk.Toplevel):
            continue
        pila.extend(c for c in t.winfo_children() if isinstance(c, tk.Toplevel))
        if getattr(t, '_a376', False) or t.state() != 'normal' or t.wm_overrideredirect():
            continue
        if isinstance(t, simpledialog.Dialog) or re.search(
                r'avvis|errore|attenzion|conferma|warning|error|confirm|aggiornament|update', str(t.title()), re.I):
            t._a376 = True
            t.wm_attributes('-topmost', True)


def _guarda(root):
    if getattr(root, '_g376', None) != _VER or _spenta():
        return
    try:
        u, w, ctypes = _api()
        h = int(root.wm_frame(), 16)
        if u.GetWindowLongW(h, -20) & 0x8:
            su = _davanti_di(u, w, ctypes, h)
            # senza spostarla e senza prendere il fuoco
            root.tk.call('wm', 'attributes', root, '-topmost', 0)
            if u.GetWindowLongW(h, -20) & 0x8:
                u.SetWindowPos(h, w.HWND(-2), 0, 0, 0, 0, 0x1 | 0x2 | 0x10 | 0x200)
            # abbassando la maschera Windows abbassa anche i suoi avvisi: quelli restano davanti
            for x in su:
                u.SetWindowPos(x, w.HWND(-1), 0, 0, 0, 0, 0x1 | 0x2 | 0x10)
        _avvisi(root)
    except Exception as e:
        print('[376] %s' % e)
    try:
        root.after(400, lambda: _guarda(root))
    except Exception:
        pass


def _maschera(root):
    """Un avviso non trascina piu' la maschera principale davanti agli altri programmi."""
    def attributi(*a, **k):
        if len(a) >= 2 and str(a[0]) == '-topmost' and str(a[1]).lower() in ('1', 'true', 'yes', 'on'):
            return ''
        if k.get('topmost'):
            k.pop('topmost')
            if not a and not k:
                return ''
        return type(root).wm_attributes(root, *a, **k)

    def su(*a, **k):
        if getattr(root, '_m376', 0):
            return None
        return type(root).tkraise(root, *a, **k)
    root.attributes = root.wm_attributes = attributi
    root.lift = root.tkraise = su
    from tkinter import messagebox as mb
    for n in ('showinfo', 'showwarning', 'showerror', 'askyesno', 'askokcancel', 'askquestion', 'askretrycancel',
              'askyesnocancel'):
        o = getattr(mb, n)
        o = getattr(o, '_o376', o)

        def chiama(*a, _o=o, **k):
            root._m376 = getattr(root, '_m376', 0) + 1
            try:
                return _o(*a, **k)
            finally:
                root._m376 -= 1
        chiama._o376 = o
        setattr(mb, n, chiama)


def _parti(prove=0):
    import tkinter as tk
    r = getattr(tk, '_default_root', None)
    if r is None:
        return False
    if getattr(r, '_g376', None) != _VER:
        r._g376 = _VER
        # dopo l'avvio, quando KaraDom ha gia' sistemato i suoi messaggi
        r.after(400, lambda: _maschera(r))
        r.after(500, lambda: _guarda(r))
    return True


def apply():
    import os
    if os.name != 'nt' or _spenta() or not _versione_5312():
        return False
    if not _parti():
        # all'avvio la finestra nasce dopo
        import tkinter as tk
        if not getattr(tk.Tk, '_o376', None):
            tk.Tk._o376 = tk.Tk.__init__

            def __init__(self, *a, **k):
                tk.Tk._o376(self, *a, **k)
                try:
                    _parti()
                except Exception as e:
                    print('[376] %s' % e)
            tk.Tk.__init__ = __init__
    print('[376] finestra normale')
    return True
