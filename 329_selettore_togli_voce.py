# 329 - al posto del tasto "Devocalizza" un selettore con di fianco la scritta TOGLI VOCE (righe e barra in alto)

import sys

_VER = 7
A_CALDO = True


_GRIGIO = '#8e44ad'
_SPENTA = '#b794f4'
_ACCESA = 'white'
_POMELLO = 'white'
_ACCESO = None
_SFONDO_ALTO = '#1a1a1a'
_BORDO = ''


def _imposta_contrasto():
    """[12-12-2026] Utente: "mantieni la compatibilita' con il contrasto elevato per persone ipovedenti".
    In CONTRASTO ELEVATO di Windows (stesso rilevamento di moduli/theme.py) il selettore usa i COLORI DI SISTEMA:
    spento = binario nel colore del testo disattivato, acceso = colore di evidenziazione, pomello col bordo,
    scritta nel colore del testo. Si distingue acceso/spento anche dalla posizione del pomello, non solo dal colore."""
    global _GRIGIO, _SPENTA, _ACCESA, _POMELLO, _ACCESO, _SFONDO_ALTO, _BORDO
    try:
        from moduli.theme import Theme
        t = Theme.get()
        if not t.high_contrast:
            return False
    except Exception:
        return False
    _GRIGIO, _SPENTA, _ACCESA = t.win_fg_dim, t.win_fg, t.win_fg
    _POMELLO, _ACCESO, _SFONDO_ALTO, _BORDO = t.win_bg, t.select_bg, t.win_bg, t.win_fg
    return True
_MISURE = {}


def _misure(self, larg):
    """Selettore + scritta CENTRATI nella colonna del vecchio tasto (larga `larg` px). Ritorna (scarto sinistro,
    larghezza pista, altezza pista, spazio). Il testo piu' largo che puo' comparire decide la misura."""
    S = self._S
    chiave = (int(larg), S(100))
    if chiave in _MISURE:
        return _MISURE[chiave]
    import tkinter.font as tkf
    try:
        f = tkf.Font(font=self._F('Segoe UI', 8, 'bold'))
        testo = max(f.measure(t) for t in (_scritta(), 'PRONTA ♪', 'VAI 100%'))
    except Exception:
        testo = S(70)
    tw, th, gap = S(30), S(16), S(5)
    tot = tw + gap + testo
    if tot > larg - S(4):
        tw = max(S(24), tw - (tot - (larg - S(4))))
        tot = tw + gap + testo
    r = (max(0, int((larg - tot) / 2)), tw, th, gap)
    _MISURE[chiave] = r
    return r


_SP = [0.0, False]


def _spenta():
    """Interruttore patch_329=0, letto al massimo ogni 10 s (non a ogni riga disegnata)."""
    import time
    if time.monotonic() - _SP[0] < 10.0:
        return _SP[1]
    _SP[0] = time.monotonic()
    try:
        from moduli.database import Database
        _SP[1] = str(Database.get_config('patch_329', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        _SP[1] = False
    return _SP[1]


def _da_5312():
    for dove, come in (('moduli.versione', 'APP_VERSION'), ('moduli.ui', 'APP_VERSION'),
                       ('moduli.updater', 'CURRENT_VERSION')):
        try:
            v = str(getattr(__import__(dove, fromlist=[come]), come) or '')
            if v:
                return tuple(int(x) for x in v.split('.')[:3]) >= (5, 3, 12)
        except Exception:
            continue
    return False


def _scritta():
    try:
        from moduli.i18n import _
        return _('TOGLI VOCE')
    except Exception:
        return 'TOGLI VOCE'


def _selettore(cv, x, ym, S, tags, extra, tw, th, colore=None, acceso=False):
    """Selettore = pista (UNA linea spessa con le punte tonde) + pallino. x = bordo sinistro, ym = centro."""
    r = th // 2
    cv.create_line(x + r, ym, x + tw - r, ym, width=th, capstyle='round', fill=colore or _GRIGIO,
                   tags=tags + ('tv_tr_' + extra,))
    m = S(3)
    kx = (x + tw - th) if acceso else x
    cv.create_oval(kx + m, ym - r + m, kx + th - m, ym - r + th - m, outline=_BORDO, fill=_POMELLO,
                   tags=tags + ('tv_kn_' + extra,))
    return tw


def _metti_stato(cv, extra, acceso, colore, x, S, tw, th):
    m = S(3)
    for it in cv.find_withtag('tv_tr_' + extra):
        cv.itemconfig(it, fill=(_ACCESO or colore) if acceso else _GRIGIO)
    for it in cv.find_withtag('tv_kn_' + extra):
        c = cv.coords(it)
        if len(c) == 4:
            nx = (x + tw - th + m) if acceso else (x + m)
            cv.move(it, nx - c[0], 0)


def _riga_testi(self, iid):
    """Sopra sempre TOGLI VOCE; sotto lo stato: percentuale / VAI nn% mentre lavora, PRONTA (+ nota) a fine."""
    stato = self._voce_stato_riga(iid)
    segno = ''
    try:
        segno = self._voce_segno_testo(iid)
    except Exception:
        pass
    sotto = ''
    if stato == 1:
        try:
            sotto = self._voce_scritta_stato(iid).replace(' ♪', '')
        except Exception:
            sotto = '···'
        sotto += segno
    elif stato == 2:
        sotto = 'PRONTA' + segno
    return stato, _scritta(), sotto


def _riga_aggiorna(self, iid):
    cv = self._sc_cv
    info = getattr(self, '_tv329', {}).get(iid)
    if not info:
        return
    x, ym, tw, th = info
    S = self._S
    stato, sopra, sotto = _riga_testi(self, iid)
    try:
        col = self._voce_colore_riga(iid)
    except Exception:
        col = '#27ae60'
    _metti_stato(cv, iid, stato > 0, col, x, S, tw, th)
    for it in cv.find_withtag('tv_lb_' + iid):
        cv.itemconfig(it, text=sopra + ('\n' + sotto if sotto else ''),
                      fill=_ACCESA if stato > 0 else _SPENTA)


def _riga_converti(self, cv, rett):
    tags = cv.gettags(rett)
    iid = None
    for t in tags:
        if t.startswith('btn_voce_'):
            iid = t[len('btn_voce_'):]
    if not iid:
        return
    c = cv.coords(rett)
    if len(c) != 4:
        return
    x0, y0, x1, y1 = c
    bg = '#0a0a0a'
    for it in cv.find_withtag('bg_' + iid):
        try:
            bg = cv.itemcget(it, 'fill') or bg
        except Exception:
            pass
    cv.delete('btn_voce_' + iid)
    S = self._S
    base = (iid, 'btn_voce_' + iid, 'btn')
    cv.create_polygon(x0, y0, x1, y0, x1, y1, x0, y1, fill=bg, outline='', tags=base)
    ym = (y0 + y1) / 2.0
    sx, tw, th, gap = _misure(self, x1 - x0)
    x = x0 + sx
    _selettore(cv, x, ym, S, base, iid, tw, th)
    cv.create_text(x + tw + gap, ym, text=_scritta(), anchor='w', justify='left', fill=_SPENTA,
                   font=self._F('Segoe UI', 8, 'bold'), tags=base + ('tv_lb_' + iid,))
    if not hasattr(self, '_tv329'):
        self._tv329 = {}
    self._tv329[iid] = (x, ym, tw, th)
    _riga_aggiorna(self, iid)


_SCRITTA = []


def _scritta_c():
    if not _SCRITTA:
        _SCRITTA.append(_scritta())
    return _SCRITTA[0]


def _intercetta(self, fn, *a, **k):
    """Esegue fn (il disegno di sempre) con create_rectangle/create_text della scaletta intercettati:
    il vecchio tasto DEVOCALIZZA nasce direttamente come selettore. Fuori da fn la tela torna com'era."""
    cv = getattr(self, '_sc_cv', None)
    if cv is None or not self._devoc_si() or _spenta():
        return fn(*a, **k)
    prima_r = cv.__dict__.get('create_rectangle')
    prima_t = cv.__dict__.get('create_text')
    pr, pt = cv.create_rectangle, cv.create_text
    S = self._S
    if not hasattr(self, '_tv329'):
        self._tv329 = {}

    def rett(*c, **o):
        tags = o.get('tags') or ()
        v = next((t for t in tags if isinstance(t, str) and t.startswith('btn_voce_')), None) if tags else None
        if v is None or len(c) < 4:
            return pr(*c, **o)
        iid = v[9:]
        x0, y0, x1, y1 = c[:4]
        try:
            bg = cv.itemcget('bg_' + iid, 'fill') or '#0a0a0a'
        except Exception:
            bg = '#0a0a0a'
        base = (iid, v, 'btn')
        p = cv.create_polygon(x0, y0, x1, y0, x1, y1, x0, y1, fill=bg, outline='', tags=base + ('tvhit_' + iid,))
        ym = (y0 + y1) / 2.0
        sx, tw, th, gap = _misure(self, x1 - x0)
        x = x0 + sx
        stato, sopra, sotto = _riga_testi(self, iid)
        try:
            col = (_ACCESO or self._voce_colore_riga(iid)) if stato > 0 else _GRIGIO
        except Exception:
            col = _GRIGIO
        _selettore(cv, x, ym, S, base, iid, tw, th, col, stato > 0)
        pt(x + tw + gap, ym, text=sopra + ('\n' + sotto if sotto else ''), anchor='w', justify='left',
           fill=_ACCESA if stato > 0 else _SPENTA, font=self._F('Segoe UI', 8, 'bold'), tags=base + ('tv_lb_' + iid,))
        self._tv329[iid] = (x, ym, tw, th)
        return p

    def testo(*c, **o):
        tags = o.get('tags') or ()
        if tags and any(isinstance(t, str) and t.startswith('btn_voce_') for t in tags):
            return 0
        return pt(*c, **o)

    cv.create_rectangle = rett
    cv.create_text = testo
    try:
        return fn(*a, **k)
    finally:
        for nome, prima in (('create_rectangle', prima_r), ('create_text', prima_t)):
            if prima is None:
                try:
                    delattr(cv, nome)
                except Exception:
                    pass
            else:
                setattr(cv, nome, prima)


def _aggiorna_tutte(self):
    try:
        if _spenta() or not self._devoc_si():
            return
        cv = self._sc_cv
        for iid in list(getattr(self, '_tv329', {}).keys()):
            if cv.find_withtag('tv_lb_' + iid):
                _riga_aggiorna(self, iid)
            else:
                self._tv329.pop(iid, None)
    except Exception:
        pass


def _alto_testi(self):
    acceso = bool(getattr(self, '_voce_giu_attiva', False))
    b = self.btn_voce
    t = str(b.cget('text') or '').replace('\n', ' ').strip()
    col = str(b.cget('bg') or '#27ae60')
    sotto = ''
    if acceso:
        low = t.lower()
        if 'pronta' in low:
            sotto = 'PRONTA'
        elif low.startswith('vai'):
            sotto = t.upper()
        elif 'prepar' in low:
            sotto = t.split(' ', 1)[1] if ' ' in t else '···'
            if sotto in ('…', '...'):
                sotto = '···'
    return acceso, col, sotto


def _alto_crea(self):
    import tkinter as tk
    corn = getattr(self, '_cornice_voce', None)
    b = getattr(self, 'btn_voce', None)
    if corn is None or b is None or getattr(self, '_tv329_alto', None) is not None:
        return
    S = self._S
    cv = tk.Canvas(corn, bg=_SFONDO_ALTO, highlightthickness=0, bd=0, cursor='hand2')
    try:
        b.pack_forget()
    except Exception:
        pass
    cv.pack(fill='both', expand=True)
    self._tv329_alto = cv

    def clic(_e=None):
        try:
            b.invoke()
        except Exception as e:
            print('[329] clic: %s' % e)
        _alto_disegna(self)
    cv.bind('<Button-1>', clic)
    cv.bind('<Configure>', lambda _e: _alto_disegna(self, True))
    try:
        from moduli.libreria_widgets import add_tooltip
    except Exception:
        add_tooltip = None
    if add_tooltip:
        try:
            add_tooltip(cv, "Toglie la voce del brano. Si puo' accendere anche prima di far partire la base. "
                            "A brano finito si spegne da solo.")
        except Exception:
            pass
    _alto_giro(self)


def _alto_x(self, cv, totale):
    """Dove disegnare il selettore in alto perche' stia in colonna con quelli delle righe (misura sullo schermo).
    [12-12-2026] Utente: "la scritta Aggiungi l'hai modificata, come puoi pensare che rimpicciolendola ci possa
    stare la scritta?". Prima, se mancava spazio a sinistra, stringeva il tasto Aggiungi e la scritta si tagliava.
    TOLTO: Aggiungi non si tocca MAI; se manca spazio il selettore parte dal bordo della sua cornice."""
    S = self._S
    sx = _misure(self, S(112))[0]
    try:
        sc = self._sc_cv
        voluto = sc.winfo_rootx() + max(sc.winfo_width(), 900) - S(122) + sx
        x = voluto - cv.winfo_rootx()
        return int(max(0, min(x, cv.winfo_width() - totale)))
    except Exception:
        return sx


def _alto_disegna(self, rifai=False):
    cv = getattr(self, '_tv329_alto', None)
    if cv is None:
        return
    S = self._S
    try:
        h = max(cv.winfo_height(), S(30))
        _sx, tw, th, gap = _misure(self, S(112))
        try:
            import tkinter.font as tkf
            testo = tkf.Font(font=self._F('Segoe UI', 8, 'bold')).measure(_scritta())
        except Exception:
            testo = S(70)
        x = _alto_x(self, cv, tw + gap + testo)
        geo = (x, int(h), cv.winfo_width())
        if rifai or geo != getattr(self, '_tv329_geo', None) or not cv.find_withtag('tv_lb_alto'):
            self._tv329_geo = geo
            self._tv329_stato = None
            cv.delete('all')
            ym = h / 2.0
            _selettore(cv, x, ym, S, (), 'alto', tw, th)
            self._tv329_alto_m = (tw, th)
            self._tv329_alto_x = x
            cv.create_text(x + tw + gap, ym, text=_scritta(), anchor='w', justify='left', fill=_SPENTA,
                           font=self._F('Segoe UI', 8, 'bold'), tags=('tv_lb_alto',))
        stato = _alto_testi(self)
        if stato == getattr(self, '_tv329_stato', None):
            return
        self._tv329_stato = stato
        acceso, col, sotto = stato
        _metti_stato(cv, 'alto', acceso, col, self._tv329_alto_x, S, *self._tv329_alto_m)
        for it in cv.find_withtag('tv_lb_alto'):
            cv.itemconfig(it, text=_scritta() + ('\n' + sotto if sotto else ''),
                          fill=_ACCESA if acceso else _SPENTA)
    except Exception:
        pass


def _alto_giro(self):
    cv = getattr(self, '_tv329_alto', None)
    if cv is None:
        return
    try:
        if not cv.winfo_exists():
            self._tv329_alto = None
            return
    except Exception:
        return
    try:
        if cv.winfo_ismapped():
            _alto_disegna(self)
    except Exception:
        pass
    try:
        cv.after(400, lambda: _alto_giro(self))
    except Exception:
        pass


def _metti(C, n, f, sigla):
    """[12-12-2026] Aggancio sicuro, anche a caldo. Crollo vero sul PC del titolare alle 17:59 (RecursionError
    a ogni ridisegno della scaletta): la 316 riapplicata a caldo trovo' in cima la 330 e la prese per
    "l'originale" -> 316 -> 330 -> 329 -> 316 all'infinito. Regola: si rimette in cima SOLO se in cima ci siamo
    gia' noi (o se e' il primo aggancio); se sopra c'e' un'altra patch non si tocca niente (la versione nuova
    vale dal prossimo avvio) e l'originale resta SEMPRE quello salvato al primo aggancio."""
    marca = '_p' + sigla
    ora = getattr(C, n)
    if getattr(ora, marca, None) is None and getattr(C, '_g' + sigla + '_' + n, False):
        print('[%s] %s: sopra c\'e\' un\'altra patch, la versione nuova vale dal prossimo avvio' % (sigla, n))
        return False
    try:
        setattr(f, marca, True)
    except Exception:
        pass
    try:
        f._p316 = 2
        f._estranea316 = True
    except Exception:
        pass
    setattr(C, n, f)
    setattr(C, '_g' + sigla + '_' + n, True)
    return True


def _avvolgi():
    from moduli import libreria as L
    C = L.LibreriaSlider
    if getattr(C, '_ver329', None) == _VER:
        return True
    for nome in ('_sc_redraw_all', 'crea_riga', '_voce_coda_guarda', 'create_slider'):
        if not hasattr(C, nome):
            print('[329] manca %s: non tocco niente' % nome)
            return False
    orig = {n: (C.__dict__.get('_o329_' + n) or getattr(C, n)) for n in
            ('_sc_redraw_all', 'crea_riga', '_voce_coda_guarda', 'create_slider')}
    for n, f in orig.items():
        setattr(C, '_o329_' + n, f)

    def _sc_redraw_all(self, *a, **k):
        self._tv329 = {}
        return _intercetta(self, orig['_sc_redraw_all'], self, *a, **k)

    def crea_riga(self, *a, **k):
        return _intercetta(self, orig['crea_riga'], self, *a, **k)

    def _voce_coda_guarda(self, *a, **k):
        r = orig['_voce_coda_guarda'](self, *a, **k)
        _aggiorna_tutte(self)
        return r

    def create_slider(self, *a, **k):
        r = orig['create_slider'](self, *a, **k)
        try:
            self._tv329_alto = None
            if not _spenta() and getattr(self, '_devoc_ok', False):
                _alto_crea(self)
        except Exception as e:
            print('[329] barra: %s' % e)
        return r

    _metti(C, '_sc_redraw_all', _sc_redraw_all, '329')
    _metti(C, 'crea_riga', crea_riga, '329')
    _metti(C, '_voce_coda_guarda', _voce_coda_guarda, '329')
    _metti(C, 'create_slider', create_slider, '329')
    C._ver329 = _VER
    try:
        import gc
        for o in gc.get_objects():
            if isinstance(o, C):
                if getattr(o, '_devoc_ok', False) and getattr(o, '_cornice_voce', None) is not None:
                    def _subito(o=o):
                        try:
                            if o._cornice_voce.winfo_exists():
                                _alto_crea(o)
                                o._sc_redraw_all()
                        except Exception:
                            pass
                    try:
                        o.parent.after(0, _subito)
                    except Exception:
                        pass
    except Exception:
        pass
    return True


def _pubblica_misure():
    sys._p329_misure = _misure


def apply():
    if _spenta() or not _da_5312():
        return False
    _pubblica_misure()
    _imposta_contrasto()
    try:
        ok = _avvolgi()
    except Exception as e:
        print('[329] %s' % e)
        return False
    if ok:
        print('[329] selettore TOGLI VOCE')
    return ok


def revert():
    return False
