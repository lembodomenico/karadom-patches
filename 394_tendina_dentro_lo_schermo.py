# 394 - tendina dei brani dentro la finestra

A_CALDO = True
_VER = 4

_RIGHE_MAX = 12
_MARGINE = 4


def _log(s):
    try:
        print('[394] ' + s)
    except Exception:
        pass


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


def _chi_si():
    try:
        from moduli.licensing import load_license
        d = load_license() or {}
        return (str(d.get('nome', '')).strip().lower(), str(d.get('cognome', '')).strip().lower()) == ('domenico', 'lembo')
    except Exception:
        return False


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_394', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def misura(pw, ph, ex, ey, eh, n, riga, larga=1200, sposta=200, extra=8):
    """Dove mettere la tendina: (x, y, w, h). Sotto la casella se ci sta, altrimenti dove c'e' piu' posto.
    Larghezza e altezza non escono mai dalla finestra, a qualunque risoluzione."""
    m = _MARGINE
    w = max(200, min(larga, pw - 2 * m))
    x = max(m, min(ex - sposta, pw - w - m))
    voluta = max(1, min(n, _RIGHE_MAX)) * riga + extra
    sotto = ph - (ey + eh) - m
    sopra = ey - m

    def intere(spazio):
        h = min(voluta, spazio)
        return max(riga + extra, extra + int((h - extra) // riga) * riga)
    if sotto >= voluta or sotto >= sopra:
        h = intere(sotto)
        y = ey + eh
    else:
        h = intere(sopra)
        y = ey - h
    return int(x), int(y), int(w), int(h)


def _bordi(c, lb):
    try:
        return (int(float(c.cget('bd'))) * 2
                + (int(float(lb.cget('bd'))) + int(float(lb.cget('highlightthickness')))) * 2)
    except Exception:
        return 8


def _piu_lunga(lb, minimo):
    try:
        import tkinter.font as tkf
        f = tkf.Font(font=lb.cget('font'))
        n = min(lb.size(), 200)
        lun = max((f.measure(lb.get(i)) for i in range(n)), default=0)
        return max(minimo, int(lun) + 40)
    except Exception:
        return minimo


def _riga(lb):
    try:
        if lb.size() > 1:
            b0, b1 = lb.bbox(0), lb.bbox(1)
            if b0 and b1 and b1[1] > b0[1]:
                return int(b1[1] - b0[1])
    except Exception:
        pass
    try:
        import tkinter.font as tkf
        f = tkf.Font(font=lb.cget('font'))
        return int(f.metrics('linespace')) + 2
    except Exception:
        return 22


def _sistema(self):
    c = self.container_suggerimenti
    if not c.winfo_ismapped() and not c.place_info():
        return
    p, e, lb = self.parent, self.entry_filtro, self.listbox_suggerimenti
    p.update_idletasks()
    ex = e.winfo_rootx() - p.winfo_rootx()
    ey = e.winfo_rooty() - p.winfo_rooty()
    x, y, w, h = misura(p.winfo_width(), p.winfo_height(), ex, ey, e.winfo_height(), lb.size(), _riga(lb),
                        _piu_lunga(lb, 1200), extra=_bordi(c, lb))
    c.place(x=x, y=y, width=w, height=h)
    c.lift()


def _sistema_cant(self):
    c = getattr(self, '_cant_sugg_frame', None)
    lb = getattr(self, '_cant_sugg_lb', None)
    if c is None or lb is None or not c.place_info():
        return
    p, e = self.parent, self.entry_cantante
    p.update_idletasks()
    ex = e.winfo_rootx() - p.winfo_rootx()
    ey = e.winfo_rooty() - p.winfo_rooty()
    larga = _piu_lunga(lb, max(e.winfo_width(), 250))
    x, y, w, h = misura(p.winfo_width(), p.winfo_height(), ex, ey, e.winfo_height(),
                        min(lb.size(), 10), _riga(lb), larga, 0, _bordi(c, lb))
    c.place(x=x, y=y, width=w, height=h)
    c.lift()


def _aggancia_cant(lib_obj):
    if getattr(lib_obj, '_p394_cant', False):
        return
    e = getattr(lib_obj, 'entry_cantante', None)
    if e is None:
        return

    def dopo(ev=None):
        try:
            lib_obj.parent.after(1, lambda: _sistema_cant(lib_obj))
        except Exception:
            pass
    e.bind('<KeyRelease>', dopo, add='+')
    lib_obj._p394_cant = True


def _cerca_lib():
    import gc
    try:
        from moduli.libreria import LibreriaSlider as L
    except Exception:
        return
    for o in gc.get_objects():
        try:
            if isinstance(o, L) and hasattr(o, 'entry_cantante'):
                _aggancia_cant(o)
        except Exception:
            continue


def apply():
    if _spenta() or not _versione_vera() or not _chi_si():
        return False
    import moduli.libreria as lib
    C = getattr(lib, 'LibreriaSlider', None)
    if C is None or not hasattr(C, '_mostra_risultati_filtro'):
        return False
    if getattr(C, '_p394', None) == _VER:
        return True
    try:
        _cerca_lib()
    except Exception as ex:
        _log('cantanti: %s' % ex)
    o = getattr(C, '_p394_o', None) or C._mostra_risultati_filtro
    C._p394_o = o

    def _mostra_risultati_filtro(self, finali):
        r = o(self, finali)
        try:
            if finali:
                _sistema(self)
            _aggancia_cant(self)
        except Exception as ex:
            _log('tendina: %s' % ex)
        return r

    C._mostra_risultati_filtro = _mostra_risultati_filtro
    C._p394 = _VER
    _log('tendine dei brani e dei cantanti sempre dentro la finestra')
    return True


def revert():
    return False


try:
    apply()
except Exception as _e:
    _log('non attiva: %s' % _e)
