# 337 - cartelle dei preferiti e delle playlist gialle

_VER = 3
A_CALDO = True
_EMOJI = ('\U0001F4C1', '\U0001F4C2')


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
        return str(Database.get_config('patch_337', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _tema():
    try:
        from moduli.theme import Theme
        t = Theme.get()
        if t.high_contrast:
            return t
    except Exception:
        pass
    return None


def _icona(tr):
    import tkinter as tk
    import tkinter.ttk as ttk
    try:
        riga = int(float(str(ttk.Style(tr).lookup(tr.cget('style') or 'Treeview', 'rowheight') or 0)))
    except Exception:
        riga = 0
    if riga < 16:
        riga = 28
    h = max(12, int(riga * 0.62))
    w = int(h * 1.25)
    larg = w + max(4, h // 4)
    im = tk.PhotoImage(master=tr, width=larg, height=h)
    dietro, davanti, luce, ombra = '#e0a100', '#ffca28', '#ffe082', '#f0b400'
    t = _tema()
    if t is not None:
        dietro = davanti = luce = ombra = t.win_fg
    linguetta = max(3, int(h * 0.2))
    wl = int(w * 0.42)
    im.put(dietro, to=(1, 0, wl, linguetta))
    im.put(dietro, to=(0, 1, wl + 1, linguetta))
    im.put(dietro, to=(0, linguetta - 1, w, h - 1))
    y0 = linguetta + max(1, h // 10)
    im.put(davanti, to=(0, y0, w, h))
    im.put(luce, to=(1, y0, w - 1, y0 + max(1, h // 12)))
    im.put(ombra, to=(1, h - max(1, h // 12), w - 1, h))
    for x, y in ((0, y0), (w - 1, y0), (0, h - 1), (w - 1, h - 1), (w - 1, linguetta - 1)):
        try:
            im.transparency_set(x, y, True)
        except Exception:
            pass
    return im


def _pulito(testo):
    if isinstance(testo, str) and testo[:1] in _EMOJI:
        return ' ' + testo[1:].lstrip()
    return None


def _ripassa(tr):
    import tkinter.ttk as ttk
    im = tr._i337
    n = [0]

    def giro(padre):
        for i in ttk.Treeview.get_children(tr, padre):
            n[0] += 1
            if n[0] > 20000:
                return
            t = _pulito(ttk.Treeview.item(tr, i, 'text'))
            if t is not None:
                ttk.Treeview.item(tr, i, text=t, image=im)
            giro(i)
    giro('')


def _aggancia(tr):
    import tkinter.ttk as ttk
    if tr is None:
        return
    if getattr(tr, '_v337', None) != _VER or getattr(tr, '_i337', None) is None:
        tr._i337 = _icona(tr)
        tr._v337 = _VER
    mio = tr.__dict__.get('insert')
    if not getattr(mio, '_p337', False):
        sotto = mio if mio is not None else (lambda *a, **k: ttk.Treeview.insert(tr, *a, **k))

        def insert(parent, index, iid=None, **kw):
            try:
                t = _pulito(kw.get('text'))
                if t is not None and not kw.get('image'):
                    kw['text'] = t
                    kw['image'] = tr._i337
            except Exception:
                pass
            return sotto(parent, index, iid, **kw)
        insert._p337 = True
        tr.insert = insert
    _ripassa(tr)
    if not getattr(tr, '_g337', False):
        tr._g337 = True

        def guardia():
            try:
                if not tr.winfo_exists():
                    return
                if getattr(tr, '_v337', None) is None:
                    return
                if not getattr(tr.__dict__.get('insert'), '_p337', False):
                    _aggancia(tr)
                tr.after(2000, guardia)
            except Exception:
                pass
        tr.after(2000, guardia)

        def aperta(_e=None):
            def fai():
                try:
                    if getattr(tr, '_v337', None) is not None:
                        _aggancia(tr)
                except Exception:
                    pass
            try:
                tr.after_idle(fai)
            except Exception:
                pass
        tr.bind('<<TreeviewOpen>>', aperta, add='+')
        tr.bind('<Map>', aperta, add='+')


def _togli(tr):
    import tkinter.ttk as ttk
    try:
        tr._v337 = None
        im = str(getattr(tr, '_i337', '') or '')

        def giro(padre):
            for i in ttk.Treeview.get_children(tr, padre):
                if im and str(ttk.Treeview.item(tr, i, 'image') and ttk.Treeview.item(tr, i, 'image')[0]) == im:
                    ttk.Treeview.item(tr, i, image='', text=_EMOJI[0] + ' ' + str(ttk.Treeview.item(tr, i, 'text')).lstrip())
                giro(i)
        giro('')
    except Exception as e:
        print('[337] %s' % e)


def _playlist(self):
    pl = getattr(self, 'playlist_listbox', None)
    try:
        if pl is not None and pl.winfo_class() == 'Treeview':
            return pl
    except Exception:
        pass
    return None


def _aperte(C):
    import gc
    n = 0
    for o in gc.get_objects():
        try:
            if isinstance(o, C) and getattr(o, 'tree', None) is not None:
                n += 1
                _aggancia(o.tree)
                _aggancia(_playlist(o))
        except Exception as e:
            print('[337] %s' % e)
    print('[337] cartelle gialle in preferiti e playlist: librerie trovate %d (v%d)' % (n, _VER))


def apply():
    if _spenta() or not _versione_5312():
        return False
    try:
        import moduli.libreria as L
    except Exception:
        return False
    C = getattr(L, 'LibreriaSlider', None)
    if C is None or not hasattr(C, 'popola_albero'):
        return False
    if getattr(C, '_ver337', None) == _VER:
        return True
    if '_o337_popola' not in C.__dict__:
        C._o337_popola = C.popola_albero

    def popola_albero(self, *a, **k):
        try:
            _aggancia(getattr(self, 'tree', None))
        except Exception as e:
            print('[337] %s' % e)
        return C._o337_popola(self, *a, **k)

    popola_albero._p337 = True
    if getattr(C.popola_albero, '_p337', False) or not getattr(C, '_g337p', False):
        C.popola_albero = popola_albero
        C._g337p = True
    if hasattr(C, '_aggiorna_listbox_playlist'):
        if '_o337_pl' not in C.__dict__:
            C._o337_pl = C._aggiorna_listbox_playlist

        def _aggiorna_listbox_playlist(self, *a, **k):
            try:
                _aggancia(_playlist(self))
            except Exception as e:
                print('[337] %s' % e)
            return C._o337_pl(self, *a, **k)

        _aggiorna_listbox_playlist._p337 = True
        if getattr(C._aggiorna_listbox_playlist, '_p337', False) or not getattr(C, '_g337l', False):
            C._aggiorna_listbox_playlist = _aggiorna_listbox_playlist
            C._g337l = True
    try:
        _aperte(C)
    except Exception as e:
        print('[337] %s' % e)
    C._ver337 = _VER
    return True
