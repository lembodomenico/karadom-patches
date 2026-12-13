# 334 - riga sotto la scaletta

import sys

_VER = 6
A_CALDO = True
_COLORE = '#c8c8c8'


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
        return str(Database.get_config('patch_334', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _colore():
    try:
        from moduli.theme import Theme
        t = Theme.get()
        if t.high_contrast:
            return t.win_fg
    except Exception:
        pass
    return _COLORE


def _metti(self):
    box = getattr(self, 'slider_frame', None)
    if box is None:
        return False
    import tkinter as tk
    vecchia = getattr(self, '_sc_334_riga', None)
    try:
        if vecchia is not None and vecchia.winfo_exists() and vecchia.master is not box:
            vecchia.destroy()
            vecchia = None
    except Exception:
        vecchia = None
    r = vecchia
    try:
        if r is None or not r.winfo_exists():
            r = tk.Frame(box, bg=_colore(), height=2, bd=0, highlightthickness=0)
            self._sc_334_riga = r
            box.bind('<Configure>', lambda e, s=self: s.parent.after_idle(lambda: _posa(s)), add='+')
        r.config(bg=_colore())
        _posa(self)
    except Exception as e:
        print('[334] %s' % e)
        return False
    return True


def _sotto(self):
    box = self.slider_frame
    box.update_idletasks()
    su = box.winfo_rooty()
    fondo = su + box.winfo_height()
    meta = box.winfo_width() * 0.5
    cima = fondo
    for c in box.master.winfo_children():
        try:
            if c is box or not c.winfo_ismapped() or c.winfo_width() < meta:
                continue
            y0 = c.winfo_rooty()
            if su < y0 < cima and y0 + c.winfo_height() >= fondo - 2:
                cima = y0
        except Exception:
            pass
    return cima - su


def _posa(self):
    r = getattr(self, '_sc_334_riga', None)
    box = getattr(self, 'slider_frame', None)
    if r is None or box is None:
        return
    try:
        if not getattr(self, 'slider_visible', False) or not box.winfo_ismapped():
            return
        y = _sotto(self)
        r.place(x=0, y=max(0, y - 2), relwidth=1.0, height=2, anchor='nw')
        r.lift()
    except Exception as e:
        print('[334] %s' % e)


def _aperte(C):
    import gc
    n = 0
    for o in gc.get_objects():
        try:
            if isinstance(o, C):
                n += 1
                _metti(o)
        except Exception as e:
            print('[334] %s' % e)
    if not n:
        try:
            import sys
            for m in list(sys.modules.values()):
                for nome in ('libreria', 'slider', '_libreria'):
                    o = getattr(m, nome, None)
                    if isinstance(o, C):
                        n += 1
                        _metti(o)
        except Exception as e:
            print('[334] %s' % e)


def apply():
    if _spenta() or not _versione_5312():
        return False
    try:
        import moduli.libreria as L
    except Exception:
        return False
    C = getattr(L, 'LibreriaSlider', None)
    if C is None or not hasattr(C, 'create_slider'):
        return False
    if getattr(C, '_ver334', None) == _VER:
        return True
    if '_o334_create' not in C.__dict__:
        C._o334_create = C.create_slider

    def create_slider(self, *a, **k):
        r = C._o334_create(self, *a, **k)
        try:
            _metti(self)
        except Exception as e:
            print('[334] %s' % e)
        return r

    create_slider._p334 = True
    if getattr(C.create_slider, '_p334', False) or not getattr(C, '_g334c', False):
        C.create_slider = create_slider
        C._g334c = True
    if hasattr(C, 'toggle_slider'):
        if '_o334_toggle' not in C.__dict__:
            C._o334_toggle = C.toggle_slider

        def toggle_slider(self, *a, **k):
            r = C._o334_toggle(self, *a, **k)
            try:
                if getattr(self, 'slider_visible', False):
                    _metti(self)
                    self.parent.after(300, lambda: _posa(self))
            except Exception:
                pass
            return r
        toggle_slider._p334 = True
        if getattr(C.toggle_slider, '_p334', False) or not getattr(C, '_g334t', False):
            C.toggle_slider = toggle_slider
            C._g334t = True
    try:
        _aperte(C)
    except Exception as e:
        print('[334] %s' % e)
    C._ver334 = _VER
    return True
