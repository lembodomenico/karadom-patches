# 335 - grafica di scaletta, playlist, richieste, preferiti e youtube

import os
import sys

_VER = 20
A_CALDO = False


C_RIGA = ('#121418', '#262b33')
C_SEL, C_SEL_BAR = '#1f3350', '#3d8bfd'
C_CANTA, C_CANTA_BAR = '#3a3315', '#ffcc00'
C_TASTO, C_TASTO_BORDO = '#262c36', '#4b5563'
C_INTEST, C_INTEST_TXT = '#0d0f12', '#888888'
C_ALTO, C_ALTO_LINEA = '#16191e', '#3a404b'
C_ALTO_TASTO, C_ALTO_TASTO_BORDO, C_ALTO_TASTO_SOPRA = '#55657e', '#d0d8e4', '#6b7d99'
ICONE = {'drag': '#e2e8f0', 'add': '#38b6ff', 'openpl': '#c77dff', 'del': '#ff4d5e', 'rot': '#ffb020'}
PIENI = {'drag': '#64748b', 'add': '#1e90ff', 'openpl': '#a855f7', 'del': '#ff2e4c', 'rot': '#ff9500'}
CHIARI = {'drag': '#8796ab', 'add': '#5aaeff', 'openpl': '#c084fc', 'del': '#ff6b80', 'rot': '#ffb547'}
ETICHETTE = {'MP3': '#2d6cdf', 'YT': '#d93025', 'MID': '#8e44ad', 'MIDI': '#8e44ad', 'KAR': '#8e44ad',
             'MP4': '#16a085', 'MKV': '#16a085', 'AVI': '#16a085', 'WMV': '#16a085', 'MOV': '#16a085',
             'CDG': '#b7791f', 'KDB': '#c0392b', 'WAV': '#2d6cdf', 'FLAC': '#2d6cdf', 'M4A': '#2d6cdf'}


_SP = [0.0, False]


K = dict(testo='#f2f2f2', cantante=None, segnaposto=None, ton_su='#2ecc71', ton_giu='#ff7675', ton_zero='#9aa1ab',
         past_fondo='#0e1013', past_bordo0='#4b5563', eti_altro='#555b66', eti_testo='white', eti_bordo='',
         numeri='#6b7280', tela='#121418', linea='#3a3f47', intest_attivo='#33373e', intest_attivo_txt='#cfd6df',
         titolo='#00d4ff', nuova_bg='#1f3a2b', nuova_fg='#7CFFB2', pieno_txt='white', tv_sel_bg=C_SEL,
         tv_sel_fg='white', sel_contorno=None, barra=4, tasto_txt='white', sopra_txt='white', tipo_txt='#0b0b0b')
HC = [False]


def _imposta_contrasto():
    global C_RIGA, C_SEL, C_SEL_BAR, C_CANTA, C_CANTA_BAR, C_TASTO, C_TASTO_BORDO, C_INTEST, C_INTEST_TXT
    try:
        from moduli.theme import Theme
        t = Theme.get()
        if not t.high_contrast:
            return False
    except Exception:
        return False
    HC[0] = True
    C_RIGA = (t.win_bg, t.win_bg)
    C_SEL, C_SEL_BAR = t.win_bg, t.select_bg
    C_CANTA, C_CANTA_BAR = t.win_bg, t.win_fg_accent
    C_TASTO, C_TASTO_BORDO = t.ctrl_bg, t.win_fg
    C_INTEST, C_INTEST_TXT = t.ctrl_bg, t.ctrl_fg
    for k in list(ICONE):
        ICONE[k] = t.ctrl_fg
        PIENI[k] = t.ctrl_bg
        CHIARI[k] = t.select_bg
    ETICHETTE.clear()
    K.update(testo=t.win_fg, cantante=t.win_fg, segnaposto=t.win_fg_dim, ton_su=t.win_fg, ton_giu=t.win_fg,
             ton_zero=t.win_fg, past_fondo=t.win_bg, past_bordo0=t.win_fg, eti_altro=t.win_bg, eti_testo=t.win_fg,
             eti_bordo=t.win_fg, numeri=t.win_fg, tela=t.win_bg, linea=t.win_fg, intest_attivo=t.select_bg,
             intest_attivo_txt=t.select_fg, titolo=t.win_fg, nuova_bg=t.select_bg, nuova_fg=t.select_fg,
             pieno_txt=t.select_fg, tv_sel_bg=t.select_bg, tv_sel_fg=t.select_fg, sel_contorno=t.select_bg, barra=8,
             tasto_txt=t.ctrl_fg, sopra_txt=t.select_fg, tipo_txt=t.win_fg)
    return True


class _Scuri(tuple):
    def __contains__(self, c):
        if tuple.__contains__(self, c):
            return True
        try:
            c = str(c)
            if c.startswith('#') and len(c) == 7:
                r, g, b = int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)
                return max(r, g, b) <= 0x24 and max(r, g, b) - min(r, g, b) <= 0x10
        except Exception:
            pass
        return False


def _spenta():
    import time
    if time.monotonic() - _SP[0] < 10.0:
        return _SP[1]
    _SP[0] = time.monotonic()
    try:
        from moduli.database import Database
        _SP[1] = str(Database.get_config('patch_335', '1')).strip() in ('0', 'no', 'off')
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


_FONT = {}


_LARGHE = {}


def _misura(self, testo, font):
    k = (font, testo)
    if k in _LARGHE:
        return _LARGHE[k]
    if len(_LARGHE) > 500:
        _LARGHE.clear()
    _LARGHE[k] = _misura0(self, testo, font)
    return _LARGHE[k]


def _misura0(self, testo, font):
    try:
        f = _FONT.get(font)
        if f is None:
            import tkinter.font as tkf
            f = _FONT[font] = tkf.Font(font=font)
        return f.measure(testo)
    except Exception:
        return len(testo) * self._S(9)


def _iid_che_canta(self):
    try:
        s = self.system
        if not getattr(s, 'is_playing', False):
            return None
        f = str(getattr(s, 'current_file', '') or '').replace('\\', '/').lower()
        if not f:
            return None
        for r in getattr(self, 'righe', None) or []:
            p = str(r.get('path') or '').replace('\\', '/').lower()
            if p and p == f:
                return r.get('iid')
    except Exception:
        pass
    return None


def _colore_riga(idx, iid, sel, canta):
    if idx == sel:
        return C_SEL, C_SEL_BAR
    if iid is not None and iid == canta:
        return C_CANTA, C_CANTA_BAR
    return C_RIGA[idx % 2], None


def _orfani(self):
    cv = getattr(self, '_sc_cv', None)
    if cv is None:
        return
    vivi = {r.get('iid') for r in (getattr(self, 'righe', None) or []) if r.get('iid')}
    if not vivi:
        cv.delete('g335')
        cv.delete('g335bar')
        return
    for it in cv.find_withtag('g335'):
        iid = next((t[5:] for t in cv.gettags(it) if t.startswith('g335_') and t != 'g335_'), None)
        if iid and iid not in vivi:
            cv.delete(it)


def _sfondi(self):
    cv = self._sc_cv
    cv.delete('g335bar')
    sel = getattr(self, 'selected_riga_index', -1)
    canta = _iid_che_canta(self)
    self._g335_canta = canta
    S = self._S
    for idx, r in enumerate(getattr(self, 'righe', None) or []):
        iid = r.get('iid')
        if not iid:
            continue
        col, bar = _colore_riga(idx, iid, sel, canta)
        cv.itemconfig('bg_' + iid, fill=col)
        cv.itemconfig('tvhit_' + iid, fill=col)
        if bar:
            c = cv.coords('bg_' + iid)
            if len(c) == 4:
                cv.create_rectangle(0, c[1], S(K['barra']), c[3], fill=bar, outline='', tags=('g335bar',))
                if K['sel_contorno'] and idx == sel:
                    cv.create_rectangle(S(1), c[1] + S(1), cv.winfo_width() - S(2), c[3] - S(2), fill='',
                                        outline=K['sel_contorno'], width=S(3), tags=('g335bar',))
                cv.tag_raise('g335bar')


class _FontRicorda:

    def __init__(self, f):
        self._f = f
        self._c = {}

    def measure(self, testo, *a, **k):
        if a or k:
            return self._f.measure(testo, *a, **k)
        v = self._c.get(testo)
        if v is None:
            if len(self._c) > 20000:
                self._c.clear()
            v = self._c[testo] = self._f.measure(testo)
        return v

    def __getattr__(self, n):
        return getattr(self._f, n)

    def __str__(self):
        return str(self._f)

    def __bool__(self):
        return True


def _veloce(self, fn, *a, **k):
    try:
        import tkinter.font as tkfont
        f = getattr(self, '_sc_brano_font', None)
        if f is None:
            f = tkfont.Font(family='Arial', size=self._S(18), weight='bold')
        if not isinstance(f, _FontRicorda):
            self._sc_brano_font = _FontRicorda(f)
    except Exception:
        pass
    orig_col = getattr(self, '_sc_get_col_x', None)
    if orig_col is None:
        return fn(*a, **k)
    aveva = '_sc_get_col_x' in self.__dict__
    memo = []

    def col():
        if not memo:
            memo.append(orig_col())
        return memo[0]
    self._sc_get_col_x = col
    try:
        return fn(*a, **k)
    finally:
        if aveva:
            self._sc_get_col_x = orig_col
        else:
            try:
                del self.__dict__['_sc_get_col_x']
            except Exception:
                pass


def _intercetta(self, fn, *a, **k):
    cv = getattr(self, '_sc_cv', None)
    if cv is None or _spenta():
        return fn(*a, **k)
    prima_r = cv.__dict__.get('create_rectangle')
    prima_t = cv.__dict__.get('create_text')
    pr, pt = cv.create_rectangle, cv.create_text
    S = self._S
    indice = {r.get('iid'): i for i, r in enumerate(getattr(self, 'righe', None) or [])}
    sel = getattr(self, 'selected_riga_index', -1)
    canta = _iid_che_canta(self)
    self._g335_canta = canta
    f_brano = self._F('Arial', 16, 'bold')
    f_ton = self._F('Arial', 15, 'bold')
    f_eti = self._F('Segoe UI', 9, 'bold')

    def rett(*c, **o):
        tags = o.get('tags') or ()
        for t in tags:
            if not isinstance(t, str):
                continue
            if t.startswith('bg_'):
                iid = t[3:]
                col, bar = _colore_riga(indice.get(iid, 0), iid, sel, canta)
                o['fill'] = col
                r = pr(*c, **o)
                if bar and len(c) >= 4:
                    pr(0, c[1], S(K['barra']), c[3], fill=bar, outline='', tags=('g335bar', iid))
                return r
            if t.startswith('btn_'):
                act = t.split('_', 2)[1]
                if act in ICONE:
                    o['fill'] = PIENI[act]
                    o['outline'] = C_TASTO_BORDO if HC[0] else PIENI[act]
                    if _tondi_si():
                        return _tondo(cv, _quadro(c), o)
                break
        return pr(*c, **o)

    def testo(*c, **o):
        tags = o.get('tags') or ()
        for t in tags:
            if not isinstance(t, str):
                continue
            if t.startswith('btn_'):
                act = t.split('_', 2)[1]
                if act in ICONE:
                    o['fill'] = K['tasto_txt']
                break
            if t.startswith('txt_brano_') or t.startswith('txt_cantante_'):
                if HC[0]:
                    o['fill'] = K['testo']
                break
            if t.startswith('txt_ton_') and len(c) >= 2:
                v = str(o.get('text', '')).strip()
                try:
                    n = int(v or '0')
                except Exception:
                    n = 0
                col = K['ton_su'] if n > 0 else (K['ton_giu'] if n < 0 else K['ton_zero'])
                w = S(48)
                x0 = c[0] - S(8)
                pr(x0, c[1] - S(13), x0 + w, c[1] + S(13), fill=K['past_fondo'], outline=col if n else K['past_bordo0'], width=S(2),
                   tags=('g335', 'g335_' + t[8:], 'g335p_' + t[8:], t[8:]))
                c = (x0 + w / 2.0, c[1]) + tuple(c[2:])
                o['anchor'] = 'center'
                if HC[0]:
                    o['fill'] = K['testo']
                break
            if t.startswith('txt_ext_') and len(c) >= 2:
                v = str(o.get('text', '')).strip().upper()
                if v:
                    fe = o['font'] = self._F('Arial', 14, 'bold')
                    o['fill'] = K['tipo_txt']
                    w = max(_misura(self, x, fe) for x in ('MP3', 'MP4', 'MID', 'CDG', 'KAR', 'WAV', 'YT', v)) + S(14)
                    x0 = c[0] - S(7)
                    try:
                        try:
                            abil = bool(self._devoc_si()) if hasattr(self, '_devoc_si') else bool(getattr(self, '_devoc_ok', False))
                        except Exception:
                            abil = bool(getattr(self, '_devoc_ok', False))
                        if not abil:
                            x0 = max(cv.winfo_width(), 900) - S(65) - S(7)
                        elif getattr(self, '_devoc_ok', False):
                            fine_ton = self._sc_get_col_x()[2] - S(8) + S(48)
                            inizio_voce = max(cv.winfo_width(), S(900)) - S(122)
                            if inizio_voce - fine_ton > w:
                                x0 = int((fine_ton + inizio_voce - w) / 2)
                    except Exception:
                        pass
                    self._g335_tipo = (x0, w)
                    pr(x0, c[1] - S(13), x0 + w, c[1] + S(13), fill=ETICHETTE.get(v, K['eti_altro']),
                       outline=K['eti_bordo'], tags=('g335', 'g335_' + t[8:], 'g335t', t[8:]))
                    o['anchor'] = 'center'
                    c = (x0 + w / 2.0, c[1]) + tuple(c[2:])
                break
        return pt(*c, **o)

    cv.create_rectangle = rett
    cv.create_text = testo
    try:
        return _veloce(self, fn, *a, **k)
    finally:
        for nome, prima in (('create_rectangle', prima_r), ('create_text', prima_t)):
            if prima is None:
                try:
                    delattr(cv, nome)
                except Exception:
                    pass
            else:
                setattr(cv, nome, prima)


def _dopo(self, tutta=True):
    try:
        _orfani(self)
    except Exception:
        pass
    try:
        cv = self._sc_cv
        for r in cv.find_withtag('g335t'):
            c = cv.coords(r)
            iid = next((t[5:] for t in cv.gettags(r) if t.startswith('g335_') and t != 'g335_'), None)
            if len(c) == 4 and iid:
                for it in cv.find_withtag('txt_ext_' + iid):
                    cv.coords(it, (c[0] + c[2]) / 2.0, (c[1] + c[3]) / 2.0)
                    cv.itemconfig(it, anchor='center')
        if not getattr(self, '_g335_tela', False):
            self._g335_tela = True
            cv.configure(bg=K['tela'])
        if HC[0]:
            cv.itemconfig('n316', fill=K['testo'])
        _aggancia_mouse(self)
    except Exception:
        pass
    if tutta:
        _intestazione(self)


def _aggancia_mouse(self):
    if getattr(self, '_g335_mouse', False):
        return
    self._g335_mouse = True
    cv = self._sc_cv

    def sopra(e):
        try:
            x, y = cv.canvasx(e.x), cv.canvasy(e.y)
            trovato = None
            for it in cv.find_overlapping(x - 1, y - 1, x + 1, y + 1):
                for t in cv.gettags(it):
                    if t.startswith('btn_') and t.split('_', 2)[1] in ICONE:
                        trovato = t
            vecchio = getattr(self, '_g335_sopra', None)
            if vecchio == trovato:
                return
            self._g335_sopra = trovato
            for tag, pieno in ((vecchio, False), (trovato, True)):
                if not tag:
                    continue
                act = tag.split('_', 2)[1]
                for it in cv.find_withtag(tag):
                    if cv.type(it) == 'rectangle':
                        cv.itemconfig(it, fill=CHIARI[act] if pieno else PIENI[act],
                                      outline=C_TASTO_BORDO if HC[0] else (CHIARI[act] if pieno else PIENI[act]))
                    elif cv.type(it) == 'text':
                        cv.itemconfig(it, fill=K['sopra_txt'] if pieno else K['tasto_txt'])
        except Exception:
            pass
    cv.bind('<Motion>', sopra, add='+')
    cv.bind('<Leave>', lambda e: (setattr(self, '_g335_sopra', '__'), sopra(e)), add='+')


def _intestazione(self):
    try:
        hc = self._sc_header
        cv = self._sc_cv
    except Exception:
        return
    try:
        S = self._S
        hc.configure(bg=C_INTEST)
        f = self._F('Arial', 11, 'bold')
        try:
            from moduli.i18n import _ as tr0
            ton = tr0('Ton').upper()
        except Exception:
            ton = 'TON'
        for it in hc.find_all():
            if hc.type(it) == 'text' and 'g335h' not in hc.gettags(it):
                t = str(hc.itemcget(it, 'text'))
                try:
                    f = hc.itemcget(it, 'font') or f
                except Exception:
                    pass
                if t.upper() == ton and 'g335m' not in hc.gettags(it):
                    hc.move(it, -S(8), 0)
                    hc.addtag_withtag('g335m', it)
        hc.delete('g335h')
        dx = cv.winfo_rootx() - hc.winfo_rootx()
        cw = max(cv.winfo_width(), S(900))
        ym = S(24) // 2
        try:
            from moduli.i18n import _ as tr
        except Exception:
            tr = lambda s: s
        devoc = bool(getattr(self, '_devoc_ok', False))
        tipo = getattr(self, '_g335_tipo', None)
        if tipo:
            hc.create_text(dx + tipo[0] + tipo[1] / 2.0, ym, text=tr('Tipo'),
                           fill=C_INTEST_TXT, font=f, anchor='center', tags=('g335h',))
        else:
            hc.create_text(dx + (cw - S(200) if devoc else cw - S(65)) - S(7), ym, text=tr('Tipo'),
                           fill=C_INTEST_TXT, font=f, anchor='w', tags=('g335h',))
        if devoc:
            sx = 0
            try:
                m = getattr(sys, '_p329_misure', None)
                sx = m(self, S(112))[0] if m else S(2)
            except Exception:
                sx = S(2)
            hc.create_text(dx + cw - S(122) + sx, ym, text=tr('Voce'),
                           fill=C_INTEST_TXT, font=f, anchor='w', tags=('g335h',))
        hc.create_line(0, S(24) - 1, dx + cw, S(24) - 1, fill=K['linea'], tags=('g335h',))
        if not getattr(self, '_g335_hb', False):
            self._g335_hb = True
            hc.bind('<Configure>', lambda e=None: hc.after_idle(lambda: _intestazione(self)), add='+')
    except Exception as e:
        print('[335] intestazione: %s' % e)


def _richieste(self):
    tv = getattr(self, '_rr_tree', None)
    fr = getattr(self, '_rr_frame', None)
    if tv is None or fr is None:
        return
    try:
        if not tv.winfo_exists():
            return
    except Exception:
        return
    try:
        from tkinter import ttk
        S = self._S
        st = ttk.Style()
        if not getattr(tv, '_g335s', False):
            tv._g335s = True
            st.configure('RRDock.Treeview', background=C_RIGA[0], fieldbackground=C_RIGA[0], borderwidth=0)
            st.configure('RRDock.Treeview.Heading', background=C_INTEST, borderwidth=0, relief='flat')
            st.map('RRDock.Treeview.Heading', background=[('active', C_INTEST), ('pressed', C_INTEST)],
                   relief=[('active', 'flat'), ('pressed', 'flat')])
            st.map('RRDock.Treeview', background=[('selected', K['tv_sel_bg'])], foreground=[('selected', K['tv_sel_fg'])])
        if not getattr(fr, '_g335', False):
            fr._g335 = True
            fr.configure(bg=C_RIGA[0], bd=0, relief='flat', highlightthickness=1,
                         highlightbackground=K['linea'], highlightcolor=K['linea'])

            def tinge(w):
                for c in w.winfo_children():
                    try:
                        if c.winfo_class() == 'Frame':
                            c.configure(bg=C_RIGA[0])
                        elif c.winfo_class() == 'Label':
                            c.configure(bg=C_RIGA[0])
                    except Exception:
                        pass
                    tinge(c)
            tinge(fr)
        _rr_tela(self)
        return
        tv.tag_configure('g335p', background=C_RIGA[0])
        tv.tag_configure('g335d', background=C_RIGA[1])
        tv.tag_configure('g335n', background=K['nuova_bg'], foreground=K['nuova_fg'])
        import time
        visti = getattr(self, '_g335_visti', None)
        if visti is None:
            visti = self._g335_visti = {}
            for i in tv.get_children():
                visti[i] = 0.0
        ora = time.time()
        figli = tv.get_children()
        firma = (figli, any(ora - visti.get(i, ora) < 9.0 for i in figli))
        if firma == getattr(self, '_g335_rr_firma', None) and not firma[1]:
            return
        self._g335_rr_firma = firma
        for n, i in enumerate(figli):
            if i not in visti:
                visti[i] = ora
            nuova = ora - visti[i] < 8.0
            vecchi = tuple(t for t in (tv.item(i, 'tags') or ()) if not str(t).startswith('g335'))
            tv.item(i, tags=vecchi + ('g335n' if nuova else ('g335p', 'g335d')[n % 2],))
    except Exception as e:
        print('[335] richieste: %s' % e)


def _playlist(self):
    tv = getattr(self, '_pl_tree', None)
    bc = getattr(self, '_pl_btn_canvas', None)
    if tv is None:
        return
    try:
        if not tv.winfo_exists():
            return
        from tkinter import ttk
        S = self._S
        st = ttk.Style()
        if not getattr(tv, '_g335s', False):
            tv._g335s = True
            self._g335_pl_firma = None
            st.configure('PL.Treeview', background=C_RIGA[0], fieldbackground=C_RIGA[0])
            st.configure('PL.Treeview.Heading', background=C_INTEST)
            st.map('PL.Treeview.Heading', background=[('active', C_INTEST), ('pressed', C_INTEST)],
                   relief=[('active', 'flat'), ('pressed', 'flat')])
            st.map('PL.Treeview', background=[('selected', K['tv_sel_bg'])], foreground=[('selected', K['tv_sel_fg'])])
        figli = tv.get_children()
        firma = (len(figli), figli[0] if figli else None, figli[-1] if figli else None)
        if getattr(self, '_g335_pl_firma', None) == firma and bc is not None and bc.find_withtag('g335s'):
            return
        self._g335_pl_firma = firma
        _rr_tela(self)
        return
        tv.tag_configure('g335p', background=C_RIGA[0])
        tv.tag_configure('g335d', background=C_RIGA[1])
        for n, i in enumerate(figli):
            vecchi = tuple(t for t in (tv.item(i, 'tags') or ()) if not str(t).startswith('g335'))
            tv.item(i, tags=vecchi + (('g335p', 'g335d')[n % 2],))
        if bc is not None:
            bc.configure(bg=C_RIGA[0])
            for w in (getattr(self, '_pl_btn_header', None),):
                try:
                    w.configure(bg=C_INTEST)
                except Exception:
                    pass
            try:
                bc.master.configure(bg=C_RIGA[0])
            except Exception:
                pass
            bc.delete('g335s')
            col = {'drag': ICONE['drag'], 'add': ICONE['add'], 'del': ICONE['del']}
            righe_y = {}
            for it in bc.find_withtag('btn'):
                tags = bc.gettags(it)
                act = next((t.split('_', 2)[1] for t in tags if t.startswith('btn_')), None)
                if act not in col:
                    continue
                if bc.type(it) == 'rectangle':
                    bc.itemconfig(it, fill=C_TASTO, outline=C_TASTO_BORDO)
                    c = bc.coords(it)
                    if len(c) == 4:
                        righe_y[int(((c[1] + c[3]) / 2.0) // max(getattr(self, '_pl_row_h', S(30)), 1))] = c
                else:
                    bc.itemconfig(it, fill=col[act])
            h = getattr(self, '_pl_row_h', S(30))
            for r in righe_y:
                s = bc.create_rectangle(0, r * h, 2000, r * h + h, fill=C_RIGA[r % 2], outline='', tags=('g335s',))
                bc.tag_lower(s)
    except Exception as e:
        print('[335] playlist: %s' % e)


def _toni(self):
    cv = self._sc_cv
    vist = getattr(self, '_g335_toni', None)
    if vist is None:
        vist = self._g335_toni = {}
    for r in getattr(self, 'righe', None) or []:
        iid = r.get('iid')
        if not iid:
            continue
        try:
            v = str(cv.itemcget('txt_ton_' + iid, 'text')).strip()
        except Exception:
            continue
        if vist.get(iid) == v:
            continue
        vist[iid] = v
        try:
            n = int(v or '0')
        except Exception:
            n = 0
        col = K['ton_su'] if n > 0 else (K['ton_giu'] if n < 0 else K['ton_zero'])
        cv.itemconfig('g335p_' + iid, outline=col if n else K['past_bordo0'])


def _giro(self):
    try:
        if _spenta():
            return
        cv = getattr(self, '_sc_cv', None)
        if cv is not None and cv.winfo_ismapped():
            _orfani(self)
            _toni(self)
        if _iid_che_canta(self) != getattr(self, '_g335_canta', None):
            _sfondi(self)
        tv = getattr(self, '_rr_tree', None)
        if tv is not None and tv.winfo_ismapped():
            _richieste(self)
        tp = getattr(self, '_pl_tree', None)
        if tp is not None and tp.winfo_ismapped():
            _playlist(self)
    except Exception:
        pass
    try:
        self.parent.after(1500, lambda: _giro(self))
    except Exception:
        pass


def _metti(C, n, f, sigla):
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


def _barra_alta(self):
    barra = getattr(self, 'header_top', None)
    if barra is None:
        return
    fondo = C_RIGA[0] if HC[0] else C_ALTO
    try:
        if getattr(barra, '_g335_linea', None) is None:
            import tkinter as tk
            ln = tk.Frame(barra, bg=K['testo'] if HC[0] else C_ALTO_LINEA, height=2, bd=0, highlightthickness=0)
            ln.place(relx=0, rely=1.0, relwidth=1.0, height=2, anchor='sw')
            barra._g335_linea = ln
        barra.configure(bg=fondo)
    except Exception:
        pass
    if HC[0]:
        campo, etich, t_btn, f_btn, att, att_fg = K['tela'], K['testo'], C_TASTO, ICONE['add'], PIENI['add'], K['pieno_txt']
    else:
        campo, etich, t_btn, f_btn, att, att_fg = '#171b21', '#cfd6df', C_TASTO, None, None, 'white'
    tasti = {'\u25b6': '#16c060', '\U0001f5d1': '#ff2e4c', '\u2715': '#64748b'}
    vecchi = _Scuri(('black', '#000000', '#1a1a1a', '#0a0a0a', '#111111'))

    def giro(w):
        try:
            cl = w.winfo_class()
            if cl in ('Frame', 'Canvas'):
                if str(w.cget('bg')).lower() in vecchi:
                    w.configure(bg=fondo)
            elif cl == 'Label':
                w.configure(bg=fondo)
            elif cl == 'Entry':
                w.configure(bg=campo, insertbackground=etich, disabledbackground=campo, readonlybackground=campo)
                if HC[0]:
                    w.configure(highlightthickness=1, highlightbackground=K['testo'], highlightcolor=K['tv_sel_bg'])
            elif cl == 'Button':
                t = str(w.cget('text'))
                if HC[0]:
                    w.configure(bg=C_TASTO, fg=K['testo'], activebackground=K['tv_sel_bg'],
                                activeforeground=K['tv_sel_fg'], relief='flat', bd=0,
                                highlightthickness=1, highlightbackground=K['testo'], highlightcolor=K['testo'])
                    if w.master is getattr(self, '_cornice_aggiungi', None):
                        w.master.configure(bg=K['testo'])
                        w.pack_configure(padx=1, pady=1)
                elif t in tasti:
                    if t == '\u25b6':
                        self._g335_play = w
                    col = tasti[t] if t != '\u2715' else '#64748b'
                    w.configure(bg=col, fg='white', activebackground=col, activeforeground='white')
                corn = getattr(self, '_cornice_aggiungi', None)
                if t in tasti or w is getattr(self, '_e343_tasto', None) or (corn is not None and w.master is corn):
                    _tasto_tondo(w)
                    if corn is not None and w.master is corn and getattr(w, '_g335t', False):
                        corn.configure(bg=fondo, highlightthickness=0, bd=0)
                        w.pack_configure(padx=0, pady=0)
                        try:
                            corn.pack_configure(fill='y')
                        except Exception:
                            pass
        except Exception:
            pass
        for c in w.winfo_children():
            giro(c)
    giro(barra)
    _ritocca_tondi(barra)
    try:
        ec = getattr(self, 'entry_cantante', None)
        pl = getattr(self, '_g335_play', None)
        if ec is not None and pl is not None and not getattr(ec, '_g335_vicino', False):
            ec._g335_vicino = True
            ec.pack_configure(padx=(5, 0))
            ec.master.pack_configure(padx=(3, 0))
            pl.master.pack_configure(padx=(0, 10))
            pl.pack_configure(padx=(5, 2))
    except Exception as e:
        print('[335] cant vicino: %s' % e)

    self._g335_tondo = _tasto_tondo

    def e343(n=0):
        t = getattr(self, '_e343_tasto', None)
        if t is not None:
            _tasto_tondo(t)
        elif n < 100:
            barra.after(300, lambda: e343(n + 1))
    try:
        e343()
    except Exception:
        pass


class _Tela:

    def __init__(self, lib, tv, riga, intest):
        import tkinter as tk
        self.lib, self.tv, self.riga, self.intest = lib, tv, riga, intest
        self.cv = tk.Canvas(tv, bg=C_RIGA[0], highlightthickness=0, bd=0, takefocus=0)
        self.cv.place(x=0, y=0, relwidth=1, relheight=1)
        self._dopo = None
        self.hh = lib._S(26)
        for seq in ('<ButtonPress-1>', '<ButtonRelease-1>', '<B1-Motion>', '<ButtonPress-3>', '<ButtonRelease-3>',
                    '<Motion>'):
            self.cv.bind(seq, lambda e=None, q=seq: (self._gira(e, q), 'break')[1])
        self.cv.bind('<Leave>', lambda e=None: (self._gira(e, '<Leave>', False), 'break')[1])
        self.cv._custom_context_menu = True
        self._ultimo = None
        self.cv.bind('<MouseWheel>', lambda e=None: self._ruota(e))
        self.cv.bind('<Configure>', lambda e=None: self.presto())
        tv.bind('<<TreeviewSelect>>', lambda e=None: self.presto(), add='+')
        tv.bind('<Configure>', lambda e=None: self.presto(), add='+')
        try:
            vecchio = tv.cget('yscrollcommand')
            parti = tv.tk.splitlist(vecchio) if vecchio else ()

            def scorre(a, b, parti=parti):
                if parti:
                    try:
                        tv.tk.call(*(tuple(parti) + (a, b)))
                    except Exception:
                        pass
                self.presto()
            tv.configure(yscrollcommand=scorre)
        except Exception:
            pass
        import tkinter.ttk as ttk
        for nome in ('insert', 'delete', 'move', 'detach', 'reattach', 'set', 'see'):
            orig = getattr(ttk.Treeview, nome)

            def f(*a, _o=orig, **k):
                r = _o(tv, *a, **k)
                self.presto()
                return r
            setattr(tv, nome, f)

        def item(i, option=None, **kw):
            r = ttk.Treeview.item(tv, i, option, **kw)
            if kw:
                self.presto()
            return r
        tv.item = item
        self.presto()

    def presto(self):
        if self._dopo is None:
            try:
                self._dopo = self.cv.after_idle(self.disegna)
            except Exception:
                self._dopo = None

    def _gira(self, e, seq, coord=True):
        tv = self.tv
        if e is None:
            return
        doppio = False
        try:
            if seq == '<ButtonPress-1>':
                tv.focus_set()
                u = self._ultimo
                try:
                    import ctypes
                    soglia = int(ctypes.windll.user32.GetDoubleClickTime()) or 500
                except Exception:
                    soglia = 500
                dt = (int(e.time) - u[0]) & 0xFFFFFFFF if u else None
                if u and dt is not None and dt <= soglia and abs(e.x - u[1]) <= 4 and abs(e.y - u[2]) <= 4:
                    doppio = True
                    self._ultimo = None
                else:
                    self._ultimo = (int(e.time), e.x, e.y)
            if seq == '<ButtonPress-3>':
                self._chiama(('<Button-3>', '<ButtonPress-3>'), e, '4', 'tasto destro')
                return
            if seq == '<ButtonRelease-3>':
                return
            tm = e.time
            if doppio:
                tm = (int(e.time) + 100000) & 0xFFFFFFFF
            kw = dict(x=e.x, y=e.y, rootx=e.x_root, rooty=e.y_root, time=tm, state=e.state) if coord else {}
            tv.event_generate(seq, when='tail', **kw)
        except Exception:
            pass
        if doppio:
            self._doppio(e)

    def _doppio(self, e):
        self._chiama(('<Double-Button-1>', '<Double-1>'), e, '4', 'doppio click')

    def _chiama(self, seqs, e, tipo, cosa):
        tv = self.tv

        def fai():
            import re
            visti = []
            for seq in seqs:
                try:
                    s = tv.bind(seq) or ''
                except Exception:
                    s = ''
                for nome in re.findall(r'\[(\S+) %#', s):
                    if nome not in visti:
                        visti.append(nome)
            try:
                print('[335] %s: riga %s, comandi %d' % (cosa, tv.identify_row(e.y) or '-', len(visti)))
            except Exception:
                pass
            for nome in visti:
                try:
                    r = tv.tk.call(nome, e.serial, e.num, 0, '??', '??', e.state, e.time, '??', e.x, e.y,
                                   '??', 0, '??', '??', str(tv), tipo, e.x_root, e.y_root, 0)
                    if str(r) == 'break':
                        break
                except Exception as ex:
                    print('[335] %s: %s' % (cosa, ex))
        try:
            tv.after_idle(fai)
        except Exception:
            pass

    def _ruota(self, e):
        if e is None:
            return 'break'
        try:
            self.tv.event_generate('<MouseWheel>', x=e.x, y=e.y, rootx=e.x_root, rooty=e.y_root, delta=e.delta,
                                   when='tail')
        except Exception:
            pass
        return 'break'

    def colonne(self):
        tv = self.tv
        try:
            dc = tv.cget('displaycolumns')
            nomi = list(tv.cget('columns')) if (not dc or tuple(dc) == ('#all',)) else list(dc)
        except Exception:
            nomi = list(tv.cget('columns'))
        out, x = [], 0
        for n in nomi:
            w = int(tv.column(n, 'width'))
            out.append((n, x, w))
            x += w
        return out

    def disegna(self):
        self._dopo = None
        tv, cv, S = self.tv, self.cv, self.lib._S
        try:
            if not cv.winfo_ismapped():
                return
            cv.delete('all')
            larg = max(cv.winfo_width(), 1)
            col = self.colonne()
            figli = tv.get_children()
            sel = set(tv.selection())
            righe = []
            if figli:
                try:
                    i0 = max(0, min(len(figli) - 1, int(round(float(tv.yview()[0]) * len(figli)))))
                except Exception:
                    i0 = 0
                while i0 > 0 and tv.bbox(figli[i0 - 1]):
                    i0 -= 1
                for n in range(i0, len(figli)):
                    bb = tv.bbox(figli[n])
                    if not bb:
                        if righe:
                            break
                        continue
                    righe.append((n, figli[n], bb[1], bb[3]))
                if righe:
                    self.hh = righe[0][2] if righe[0][0] == i0 and righe[0][2] > 0 else self.hh
            cv.create_rectangle(0, 0, larg, self.hh, fill=C_INTEST, outline='')
            cv.create_line(0, self.hh - 1, larg, self.hh - 1, fill=K['linea'])
            self.intest(cv, col, self.hh, larg)
            for n, iid, y, h in righe:
                vals = tv.item(iid, 'values')
                scelta = iid in sel
                fondo = C_SEL if scelta else C_RIGA[n % 2]
                cv.create_rectangle(0, y, larg, y + h, fill=fondo, outline='')
                self.riga(cv, iid, vals, col, y, h, larg, scelta, n)
                if scelta:
                    if K['sel_contorno']:
                        sx = -S(6) if tv is getattr(self.lib, '_pl_tree', None) else S(1)
                        cv.create_rectangle(sx, y + S(1), larg - S(2), y + h - S(2), fill='',
                                            outline=K['sel_contorno'], width=S(3))
                    if tv is not getattr(self.lib, '_pl_tree', None):
                        cv.create_rectangle(0, y, S(4) if not HC[0] else S(8), y + h, fill=C_SEL_BAR, outline='')
            if tv is getattr(self.lib, '_pl_tree', None):
                _pl_sel_tasti(self.lib)
        except Exception as e:
            print('[335] tela: %s' % e)


def _corto(self, testo, font, larg):
    testo = str(testo or '')
    if larg <= 0:
        return ''
    if _misura(self, testo, font) <= larg:
        return testo
    lo, hi = 0, len(testo)
    while lo < hi:
        m = (lo + hi + 1) // 2
        if _misura(self, testo[:m] + '...', font) <= larg:
            lo = m
        else:
            hi = m - 1
    return testo[:lo].rstrip() + '...'


def _pastiglia(self, cv, xc, ym, ton, f, fg=None):
    S = self._S
    try:
        n = int(str(ton).strip() or 0)
    except Exception:
        n = 0
    if str(ton).strip() == '':
        return
    col = K['ton_su'] if n > 0 else (K['ton_giu'] if n < 0 else K['ton_zero'])
    w = max(S(40), _misura(self, str(ton).strip(), f) + S(14))
    cv.create_rectangle(xc - w / 2, ym - S(12), xc + w / 2, ym + S(12), fill=K['past_fondo'],
                        outline=col if n else K['past_bordo0'], width=S(2))
    cv.create_text(xc, ym, text=str(ton).strip(), fill=fg or col, font=f, anchor='center')


def _etichetta(self, cv, xc, ym, v, f, fg=None, larga=None):
    S = self._S
    v = str(v or '').strip().upper()
    if not v:
        return
    w = max(_misura(self, x, f) for x in ('MP3', 'MP4', 'MID', 'CDG', 'KAR', 'WAV', 'YT', v)) + S(14)
    if larga:
        w = min(w, larga - S(6))
    cv.create_rectangle(xc - w / 2, ym - S(12), xc + w / 2, ym + S(12), fill=ETICHETTE.get(v, K['eti_altro']),
                        outline=K['eti_bordo'])
    cv.create_text(xc, ym, text=v, fill=K['tipo_txt'], font=f, anchor='center')


def _pulisci_intest(t):
    import re
    return re.sub(r'^[^\w#]+', '', str(t or '')).strip().upper()


def _rr_tela(self):
    tv = getattr(self, '_rr_tree', None)
    if tv is None or getattr(tv, '_g335_tela', None) is not None:
        return
    import time
    S, F = self._S, self._F
    f_cant = f_brano = f_art = f_ton = F('Segoe UI', 13, 'bold')
    f_int = F('Segoe UI', 13, 'bold')
    f_eti = F('Segoe UI', 9, 'bold')
    BIANCO, INT = 'white', '#00d4ff'
    try:
        from tkinter import ttk
        st = ttk.Style()
        BIANCO = st.lookup('RRDock.Treeview', 'foreground') or BIANCO
        INT = st.lookup('RRDock.Treeview.Heading', 'foreground') or INT
    except Exception:
        pass
    if HC[0]:
        BIANCO, INT = K['testo'], C_INTEST_TXT
    visti = {}
    nato = [time.time()]
    for i in tv.get_children():
        try:
            visti[str(tv.item(i, 'values')[0])] = 0.0
        except Exception:
            pass

    def intest(cv, col, hh, larg):
        for n, x, w in col:
            if w <= 2:
                continue
            t = str(tv.heading(n, 'text') or '')
            anc = 'center' if n in ('id', 'ton') else 'w'
            cv.create_text(x + (w / 2 if anc == 'center' else S(10)), hh / 2, text=t, fill=INT,
                           font=f_int, anchor=anc)

    def riga(cv, iid, v, col, y, h, larg, scelta, n):
        v = list(v) + [''] * 6
        ym = y + h / 2
        ora = time.time()
        chiave = str(v[0])
        if chiave not in visti:
            visti[chiave] = 0.0 if ora - nato[0] < 3.0 else ora
            try:
                cv.after(8200, lambda: getattr(tv, '_g335_tela', None) and tv._g335_tela.presto())
            except Exception:
                pass
        nuova = ora - visti[chiave] < 8.0
        if nuova and not scelta:
            cv.create_rectangle(0, y, larg, y + h, fill=K['nuova_bg'], outline='')
            cv.create_rectangle(0, y, S(4), y + h, fill=K['ton_su'], outline='')
        fine = 0
        for c, x, w in col:
            if w <= 2:
                continue
            fine = max(fine, x + w)
            if c == 'id':
                cv.create_text(x + w / 2, ym, text=v[0], fill=BIANCO, font=f_art, anchor='center')
            elif c == 'cantante':
                cv.create_text(x + S(10), ym, text=_corto(self, v[1], f_cant, w - S(16)), fill=BIANCO,
                               font=f_cant, anchor='w')
            elif c == 'brano':
                cv.create_text(x + S(10), ym, text=_corto(self, v[2], f_brano, w - S(16)), fill=BIANCO,
                               font=f_brano, anchor='w')
            elif c == 'artista':
                cv.create_text(x + S(10), ym, text=_corto(self, str(v[3]), f_art, w - S(16) - (S(70) if nuova else 0)),
                               fill=BIANCO, font=f_art, anchor='w')
            elif c == 'ton':
                _pastiglia(self, cv, x + w / 2, ym, v[4], f_ton, BIANCO)
            elif c == 'codice' and str(v[5]).strip():
                cv.create_text(x + S(10), ym, text=_corto(self, v[5], f_art, w - S(16)), fill=BIANCO, font=f_art,
                               anchor='w')
        if nuova:
            bx = fine + S(14)
            for c, x, w in col:
                if c == 'artista' and w > S(120):
                    bx = x + w - S(64)
            if bx + S(56) < larg:
                cv.create_rectangle(bx, ym - S(10), bx + S(56), ym + S(10), fill='#27ae60', outline='')
                cv.create_text(bx + S(28), ym, text='NUOVA', fill='#0b1f12' if not HC[0] else K['testo'],
                               font=f_eti, anchor='center')

    tv._g335_tela = _Tela(self, tv, riga, intest)


def _pl_tela(self):
    tv = getattr(self, '_pl_tree', None)
    if tv is None or getattr(tv, '_g335_tela', None) is not None:
        return
    S, F = self._S, self._F
    f_tit = f_art = f_ton = f_eti = F('Arial', 14, 'bold')
    f_int = F('Arial', 10)
    GIALLO, GRIGIO = '#ffcc00', '#888888'
    try:
        from tkinter import ttk
        st = ttk.Style()
        GIALLO = st.lookup('PL.Treeview', 'foreground') or GIALLO
        GRIGIO = st.lookup('PL.Treeview.Heading', 'foreground') or GRIGIO
    except Exception:
        pass
    if HC[0]:
        GIALLO, GRIGIO = K['testo'], C_INTEST_TXT
    try:
        from moduli.i18n import _ as tr
    except Exception:
        tr = lambda x: x

    def intest(cv, col, hh, larg):
        for n, x, w in col:
            if n == 'brano':
                cv.create_text(x + S(10), hh / 2, text=tr('Brano'), fill=GRIGIO, font=f_int, anchor='w')
            elif n == 'ton':
                cv.create_text(x + w / 2, hh / 2, text=tr('Ton'), fill=GRIGIO, font=f_int, anchor='center')
            elif n == 'ext':
                cv.create_text(x + w / 2, hh / 2, text=tr('Tipo'), fill=GRIGIO, font=f_int, anchor='center')

    def riga(cv, iid, v, col, y, h, larg, scelta, n):
        v = list(v) + [''] * 3
        ym = y + h / 2
        dati = getattr(self, '_pl_data', {}) or {}
        for c, x, w in col:
            if c == 'brano':
                testo = str(v[0])
                if iid not in dati:
                    cv.create_text(x + S(10), ym, text=testo, fill=GIALLO, font=f_art, anchor='w')
                    continue
                try:
                    pf = str((dati.get(iid) or {}).get('path') or '')
                    if pf and not pf.lower().startswith(('http', 'kdmonline:')):
                        testo = os.path.splitext(os.path.basename(pf.replace('/', os.sep)))[0] or testo
                except Exception:
                    pass
                cv.create_text(x + S(10), ym, text=_corto(self, testo.strip(), f_tit, w - S(18)), fill=GIALLO,
                               font=f_tit, anchor='w')
            elif c == 'ton' and iid in dati:
                _pastiglia(self, cv, x + w / 2, ym, v[1], f_ton, GIALLO)
            elif c == 'ext' and iid in dati:
                _etichetta(self, cv, x + w / 2, ym, v[2], F('Arial', 12, 'bold'), GIALLO, w)

    tv._g335_tela = _Tela(self, tv, riga, intest)


_PREMUTI = ('#34d058', '#e85d6a', '#2b90e0', '#ffb733', '#a78bfa', '#555555', '#3da0e8', '#e8636f')


def _vivo(c):
    try:
        import colorsys
        c = str(c)
        if not (c.startswith('#') and len(c) == 7):
            return c
        r, g, b = (int(c[i:i + 2], 16) / 255.0 for i in (1, 3, 5))
        h, sa, v = colorsys.rgb_to_hsv(r, g, b)
        if sa < 0.15:
            return '#64748b'
        r, g, b = colorsys.hsv_to_rgb(h, max(sa, 0.85), 0.98)
        return '#%02x%02x%02x' % (int(r * 255), int(g * 255), int(b * 255))
    except Exception:
        return c


_TONDI = {}
_CHI = []


def _tondi_si():
    if not _CHI and (os.environ.get('COMPUTERNAME', '') or '').upper() == 'LAPTOP-G5440392':
        _CHI.append(True)
    if not _CHI:
        try:
            from moduli.licensing import load_license
            d = load_license() or {}
            _CHI.append((str(d.get('nome', '')).strip().lower(), str(d.get('cognome', '')).strip().lower())
                        in (('domenico', 'lembo'), ('marco', 'corradini')))
        except Exception:
            _CHI.append(False)
    return _CHI[0]


def _chiaro_col(c, q=0.22):
    try:
        c = c.lstrip('#')
        if len(c) == 3:
            c = ''.join(x * 2 for x in c)
        r, g, b = int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)
        return '#%02x%02x%02x' % tuple(int(v + (255 - v) * q) for v in (r, g, b))
    except Exception:
        return c


def _img_tonda(w, col, lato, bordo=None, largo=None, icona=None):
    largo = largo or lato
    chiave = (col, lato, bordo, largo, id(icona) if icona is not None else 0)
    im = _TONDI.get(chiave)
    if im is not None:
        return im
    from PIL import Image, ImageDraw, ImageTk
    k = 4
    big = Image.new('RGBA', (largo * k, lato * k), (0, 0, 0, 0))
    rgb = w.winfo_rgb(col)
    fill = (rgb[0] // 256, rgb[1] // 256, rgb[2] // 256, 255)
    d = ImageDraw.Draw(big)
    rr = int(k * max(3, min(5, round(lato * 0.12))))
    if bordo:
        bb = w.winfo_rgb(bordo)
        d.rounded_rectangle((0, 0, largo * k - 1, lato * k - 1), rr, fill=(bb[0] // 256, bb[1] // 256, bb[2] // 256, 255))
        g = max(2, k * 2)
        d.rounded_rectangle((g, g, largo * k - 1 - g, lato * k - 1 - g), max(1, rr - g), fill=fill)
    else:
        d.rounded_rectangle((0, 0, largo * k - 1, lato * k - 1), rr, fill=fill)
    fin = big.resize((largo, lato), Image.LANCZOS)
    if icona is not None:
        q = max(8, int(lato * 0.62))
        ic = icona.resize((q, q), Image.LANCZOS)
        fin.alpha_composite(ic, ((largo - q) // 2, (lato - q) // 2))
    im = ImageTk.PhotoImage(fin, master=w)
    if len(_TONDI) > 300:
        _TONDI.clear()
    _TONDI[chiave] = im
    return im


def _alt_campi(b):
    def campi(w, out, liv=0):
        try:
            for c in w.winfo_children():
                if c.winfo_class() == 'Entry':
                    if c.winfo_ismapped() and c.winfo_height() > 12:
                        out.append(c)
                elif liv < 8:
                    campi(c, out, liv + 1)
        except Exception:
            pass
        return out
    y = b.winfo_rooty() + b.winfo_height() // 2
    pan = getattr(b.master, 'master', None)
    vicini = campi(pan, []) if pan is not None else []
    riga = [c for c in vicini if c.winfo_rooty() <= y <= c.winfo_rooty() + c.winfo_height()]
    fuori = [c for c in riga if c.master is not b.master]
    if fuori:
        riga = fuori
    if riga:
        x = b.winfo_rootx() + b.winfo_width() // 2

        def dist(c):
            x0 = c.winfo_rootx()
            x1 = x0 + c.winfo_width()
            return 0 if x0 <= x <= x1 else min(abs(x - x0), abs(x - x1))
        h = min(riga, key=dist).winfo_height()
        try:
            b.winfo_toplevel()._g335_alt = h
        except Exception:
            pass
        return h
    if getattr(b, '_g335_icona', None) is not None:
        return getattr(b.winfo_toplevel(), '_g335_alt', 0)
    return 0


def _tasto_tondo(b):
    if getattr(b, '_g335t', False) or not _tondi_si():
        return
    try:
        if b.winfo_class() != 'Button':
            return
    except Exception:
        return
    b._g335t = True
    vera = b.configure
    vera_cget = b.cget
    stato = {'col': str(vera_cget('bg')), 'att': None, 'sopra': False}
    try:
        import tkinter.font as tkf
        f = tkf.Font(root=b, font=vera_cget('font'))
        testo = str(vera_cget('text') or '')
        righe = testo.split('\n') or ['']
        alto = f.metrics('linespace') * len(righe) + 10
        largo = max(f.measure(r) for r in righe) + 12
        stato['lungo'] = largo + 10 if len(testo) > 3 else 0
    except Exception:
        alto, largo = 28, 28
    try:
        b.update_idletasks()
        alto = max(alto, min(b.winfo_reqheight(), 40))
    except Exception:
        pass
    lato = max(alto, 22) if stato.get('lungo') else max(alto, largo, 22)
    if getattr(b, '_g335_icona', None) is not None:
        lato = max(lato, min(getattr(b.winfo_toplevel(), '_g335_alt', 0), 64))
    stato['lato'] = lato
    stato['base'] = lato

    def misura(_e=None):
        try:
            h = _alt_campi(b)
            nuovo = max(stato['base'], min(h, 64)) if h else stato['base']
            ah, aw = b.winfo_height(), b.winfo_width()
            if 10 < ah < min(nuovo, stato['lato']) and len(b.master.winfo_children()) == 1 and b.winfo_viewable():
                stato['tetto'] = ah
            if stato.get('tetto'):
                nuovo = min(nuovo, stato['tetto'])
            lg = max(stato.get('lungo') or 0, stato['lato'])
            if stato.get('maxw'):
                lg = min(lg, stato['maxw'])
            if 10 < aw < lg - 1 and len(b.master.winfo_children()) == 1 and b.winfo_viewable():
                stato['maxw'] = aw
            pw = 0
            if b.winfo_manager() == 'place':
                for f in b.master.winfo_children():
                    if f.winfo_manager() == 'place' and getattr(f, '_g335_nat', 0):
                        pw = max(pw, f._g335_nat)
            if pw != stato.get('pw', 0):
                stato['pw'] = pw
                disegna()
            if nuovo != stato['lato'] or stato.get('maxw'):
                stato['lato'] = nuovo
                disegna()
        except Exception:
            pass

    def fondo():
        try:
            return str(b.master.cget('bg'))
        except Exception:
            return C_RIGA[0]

    def disegna():
        col = stato['att'] if (stato['sopra'] and stato['att']) else stato['col']
        if stato['sopra'] and not stato['att']:
            col = _chiaro_col(col)
        try:
            lg = max(stato.get('lungo') or 0, stato['lato'])
            if stato.get('maxw'):
                lg = min(lg, stato['maxw'])
            b._g335_nat = lg
            if stato.get('pw'):
                lg = max(lg, stato['pw'])
            ic = getattr(b, '_g335_icona', None)
            im = _img_tonda(b, col, stato['lato'], K['testo'] if HC[0] else None, lg,
                            ic(stato['col']) if ic is not None else None)
            if HC[0] and not stato['sopra']:
                vera(activeforeground=vera_cget('fg'))
            vera(image=im, compound='center', bg=fondo(), activebackground=fondo(), width=lg,
                 height=stato['lato'], padx=0, pady=0, bd=0, relief='flat', highlightthickness=0)
            b._g335img = im
        except Exception as e:
            print('[335] tasto tondo: %s' % e)

    def conf(cnf=None, **kw):
        if isinstance(cnf, dict):
            kw = dict(cnf, **kw)
            cnf = None
        if cnf is not None and not kw:
            if cnf in ('bg', 'background'):
                return stato['col']
            return vera(cnf)
        ridisegna = False
        for ch in ('bg', 'background'):
            if ch in kw:
                stato['col'] = str(kw.pop(ch))
                ridisegna = True
        if 'activebackground' in kw:
            stato['att'] = str(kw.pop('activebackground'))
            ridisegna = True
        for ch in ('highlightthickness', 'highlightbackground', 'highlightcolor', 'width', 'height', 'padx', 'pady'):
            kw.pop(ch, None)
        r = vera(**kw) if kw else None
        if ('text' in kw or 'font' in kw) and stato.get('lungo'):
            try:
                import tkinter.font as tkf
                f = tkf.Font(root=b, font=vera_cget('font'))
                righe = str(vera_cget('text') or '').split('\n') or ['']
                stato['lungo'] = max(f.measure(x) for x in righe) + 22
                ridisegna = True
            except Exception:
                pass
        if ridisegna:
            disegna()
        return r

    def cget(k):
        if k in ('bg', 'background'):
            return stato['col']
        if k == 'activebackground':
            return stato['att'] or stato['col']
        return vera_cget(k)

    def sopra(v):
        stato['sopra'] = v
        disegna()
    b.configure = b.config = conf
    b.cget = cget
    b.__dict__['__getitem__'] = cget
    b.bind('<Enter>', lambda e=None: sopra(True), add='+')
    b.bind('<Leave>', lambda e=None: sopra(False), add='+')
    b._g335ridisegna = disegna
    b.bind('<Map>', lambda e=None: (b.after_idle(misura), b.after(400, misura)), add='+')

    def stretto(_e=None):
        try:
            if 10 < b.winfo_height() < stato['lato'] - 1 and not stato.get('pend'):
                stato['pend'] = True

                def fai():
                    stato['pend'] = False
                    misura()
                b.after(50, fai)
        except Exception:
            pass
    b.bind('<Configure>', stretto, add='+')
    b.after_idle(misura)
    b.after(600, misura)
    b.after(3000, misura)
    vecchio = b.__dict__.pop('_g335_riquadro', None)
    if vecchio is not None:
        try:
            vecchio.destroy()
        except Exception:
            pass
    disegna()


def _ritocca_tondi(*radici):
    def giro(w):
        try:
            f = getattr(w, '_g335ridisegna', None)
            if f is not None:
                f()
            for c in w.winfo_children():
                giro(c)
        except Exception:
            pass
    for w in radici:
        if w is not None:
            giro(w)


def _tasto_nuovo(b, stato=False):
    if getattr(b, '_g335b', False):
        return
    b._g335b = True
    import tkinter as tk
    _tasto_tondo(b)
    vera = b.configure
    fg0 = str(b.cget('fg'))

    def traduci(kw):
        for chiave in ('bg', 'background'):
            if chiave in kw:
                c = str(kw.pop(chiave))
                if HC[0]:
                    acceso = stato and c.lower() != '#555555'
                    kw['bg'] = K['tv_sel_bg'] if acceso else C_TASTO
                    kw['fg'] = K['tv_sel_fg'] if acceso else K['testo']
                elif stato:
                    if c.lower() == '#555555':
                        kw['bg'] = C_TASTO
                        kw['fg'] = _vivo(fg0) if fg0.lower() not in ('white', '#ffffff') else '#e2e8f0'
                    else:
                        kw['bg'] = _vivo(c)
                        kw['fg'] = 'white'
                else:
                    kw['bg'], kw['fg'] = _vivo(c), 'white'
        return kw

    def conf(cnf=None, **kw):
        if isinstance(cnf, dict):
            kw = dict(cnf, **kw)
            cnf = None
        if kw:
            kw = traduci(kw)
        return vera(cnf, **kw) if cnf is not None else vera(**kw)
    b.configure = b.config = conf
    try:
        vera(highlightthickness=0, bd=0, relief='flat',
             activebackground=_vivo(str(b.cget('bg'))), activeforeground='white')
        conf(bg=str(b.cget('bg')))
    except Exception:
        pass


def _pl_barre(self):
    nomi_azione = ('btn_pref_add', 'btn_pref_remove', 'btn_playlist_toggle', 'btn_pl_rinomina', 'btn_pl_esporta',
                   'btn_pl_importa', 'btn_pl_add_file', 'btn_pl_add_folder')
    for n in nomi_azione:
        b = getattr(self, n, None)
        if b is not None:
            _tasto_nuovo(b)
    for n in ('btn_pl_autonext', 'btn_pl_mixer'):
        b = getattr(self, n, None)
        if b is not None:
            _tasto_nuovo(b, stato=True)
    vecchi = _Scuri(('black', '#000000', '#1a1a1a', '#111111', '#2a2a2a', '#0a0a0a'))

    def tingi(w, fondo):
        for c in w.winfo_children():
            try:
                cl = c.winfo_class()
                bg = str(c.cget('bg')).lower() if cl in ('Frame', 'Label', 'Canvas', 'Spinbox', 'Entry') else ''
                if cl == 'Frame':
                    if bg == '#555555':
                        c.configure(bg=K['linea'])
                    elif bg in vecchi:
                        c.configure(bg=fondo)
                elif cl == 'Label' and bg in vecchi:
                    c.configure(bg=fondo)
                elif cl == 'Spinbox':
                    c.configure(bg='#171b21' if not HC[0] else K['tela'], buttonbackground=C_TASTO)
                elif cl == 'Entry':
                    c.configure(bg='#171b21' if not HC[0] else K['tela'], insertbackground=K['testo'])
                elif cl == 'Canvas' and bg in vecchi:
                    c.configure(bg=fondo)
            except Exception:
                pass
            if c.winfo_class() in ('Frame',):
                tingi(c, fondo)
    for w in (getattr(self, '_playlist_strip', None), getattr(getattr(self, 'label_tree_header', None), 'master', None),
              getattr(self, 'filtro_brani_playlist_frame', None)):
        if w is not None:
            try:
                if str(w.cget('bg')).lower() in vecchi:
                    w.configure(bg=C_INTEST)
                tingi(w, C_INTEST)
            except Exception:
                pass
    try:
        lb = getattr(self, 'label_tree_header', None)
        if lb is not None:
            lb.configure(bg=C_INTEST)
    except Exception:
        pass
    _albero_stile(self)
    try:
        _ritocca_tondi(*[getattr(getattr(self, n, None), 'master', None) for n in nomi_azione + ('btn_pl_autonext', 'btn_pl_mixer')])
    except Exception:
        pass


def _albero_stile(self):
    try:
        st = getattr(self, 'style', None)
        if st is None:
            from tkinter import ttk
            st = ttk.Style()
        st.configure('Custom.Treeview', background=C_RIGA[0], fieldbackground=C_RIGA[0])
        st.configure('Custom.Treeview.Heading', background=C_INTEST)
        st.map('Custom.Treeview', background=[('selected', K['tv_sel_bg'])], foreground=[('selected', K['tv_sel_fg'])])
        tr = getattr(self, 'tree', None)
        if tr is not None:
            tr.tag_configure('open', background=C_RIGA[0])
            _alterna(tr)
        pl = getattr(self, 'playlist_listbox', None)
        if pl is not None and pl.winfo_class() == 'Treeview':
            _alterna(pl)
    except Exception:
        pass


def _quadro(c, gap=0):
    try:
        if len(c) < 4:
            return c
        x1, y1, x2, y2 = [float(v) for v in c[:4]]
        lato = min(x2 - x1, y2 - y1) - 2 * gap
        if lato <= 2:
            return c
        cx, cy = (x1 + x2) / 2.0, (y1 + y2) / 2.0
        return (cx - lato / 2.0, cy - lato / 2.0, cx + lato / 2.0, cy + lato / 2.0) + tuple(c[4:])
    except Exception:
        return c


def _tondo(cv, c, o):
    x1, y1, x2, y2 = [float(v) for v in c[:4]]
    rr = max(2.0, min(5.0, min(x2 - x1, y2 - y1) * 0.14))
    p = (x1 + rr, y1, x2 - rr, y1, x2, y1, x2, y1 + rr, x2, y2 - rr, x2, y2, x2 - rr, y2, x1 + rr, y2, x1, y2,
         x1, y2 - rr, x1, y1 + rr, x1, y1)
    o = dict(o)
    o.setdefault('outline', '')
    it = cv.create_polygon(p, smooth=True, splinesteps=8, **o)
    t = cv.__dict__.get('_g335t')
    if t is None:
        t = cv._g335t = set()
        vero = cv.type

        def tipo(i):
            try:
                if int(i) in t:
                    return 'rectangle'
            except Exception:
                pass
            r = vero(i)
            if r is None and isinstance(i, str):
                for j in cv.find_withtag(i)[:1]:
                    if j in t:
                        return 'rectangle'
            return r
        cv.type = tipo
    if len(t) > 6000:
        vivi = set(cv.find_all())
        t.intersection_update(vivi)
    t.add(it)
    return it


def _pl_sel_tasti(self):
    cv = getattr(self, '_pl_btn_canvas', None)
    tv = getattr(self, '_pl_tree', None)
    if cv is None or tv is None:
        return
    try:
        cv.delete('g335sel')
        S = self._S
        try:
            dy = tv.winfo_rooty() - cv.winfo_rooty()
        except Exception:
            dy = 0
        larg = max(cv.winfo_width(), S(95))
        for iid in tv.selection():
            try:
                bb = tv.bbox(iid)
            except Exception:
                bb = None
            if not bb:
                continue
            y0, y1 = bb[1] + dy, bb[1] + dy + bb[3]
            fondo = cv.create_rectangle(0, y0, larg, y1, fill=C_SEL, outline='', tags=('g335sel', 'g335self'))
            cv.tag_lower(fondo)
            cv.create_rectangle(0, y0, S(K['barra']), y1, fill=C_SEL_BAR, outline='', tags=('g335sel', 'g335sop'))
            if K['sel_contorno']:
                cv.create_rectangle(S(1), y0 + S(1), larg + S(6), y1 - S(2), fill='', outline=K['sel_contorno'],
                                    width=S(3), tags=('g335sel', 'g335sop'))
            cv.tag_lower('g335self')
            cv.tag_raise('g335sop')
    except Exception as e:
        print('[335] riga scelta playlist: %s' % e)


def _pl_tasti_riga(self):
    cv = getattr(self, '_pl_btn_canvas', None)
    if cv is None:
        return
    try:
        if not getattr(cv, '_g335', False):
            cv._g335 = True
            cv.configure(bg=C_RIGA[0])
            h = getattr(self, '_pl_btn_header', None)
            if h is not None:
                h.configure(bg=C_INTEST)
                try:
                    h.master.configure(bg=C_RIGA[0])
                except Exception:
                    pass
        for it in cv.find_withtag('btn'):
            act = ''
            for t in cv.gettags(it):
                if t.startswith('btn_') and t != 'btn':
                    act = t.split('_', 2)[1]
                    break
            if cv.type(it) == 'rectangle':
                if _tondi_si() and it not in getattr(cv, '_g335t', ()):
                    q = _quadro(cv.coords(it), self._S(1))
                    nuovo = _tondo(cv, q, dict(fill=cv.itemcget(it, 'fill'), outline=cv.itemcget(it, 'outline'),
                                              tags=cv.gettags(it)))
                    cv.tag_lower(nuovo, it)
                    cv.delete(it)
                    it = nuovo
                cv.itemconfig(it, fill=PIENI.get(act, PIENI['drag']),
                              outline=C_TASTO_BORDO if HC[0] else PIENI.get(act, PIENI['drag']))
            elif cv.type(it) == 'text':
                cv.itemconfig(it, fill=K['tasto_txt'])
    except Exception as e:
        print('[335] tasti playlist: %s' % e)
    _pl_sel_tasti(self)


def _alterna(tr):
    try:
        if not getattr(tr, '_g335a', False):
            tr._g335a = True
            tr.tag_configure('g335p', background=C_RIGA[0])
            tr.tag_configure('g335d', background=C_RIGA[1])
            stato = {'dopo': None}

            def presto(_e=None):
                if stato['dopo'] is None:
                    def fai():
                        stato['dopo'] = None
                        _alterna(tr)
                    try:
                        stato['dopo'] = tr.after_idle(fai)
                    except Exception:
                        stato['dopo'] = None
            tr._g335_presto = presto
            tr.bind('<<TreeviewOpen>>', presto, add='+')
            tr.bind('<<TreeviewClose>>', presto, add='+')
            import tkinter.ttk as ttk
            for nome in ('insert', 'delete', 'move', 'detach', 'reattach'):
                orig = getattr(ttk.Treeview, nome)

                def f(*a, _o=orig, **k):
                    r = _o(tr, *a, **k)
                    presto()
                    return r
                setattr(tr, nome, f)
            presto()
            return
        n = [0]

        def giro(padre):
            for i in tr.get_children(padre):
                tags = tuple(t for t in (tr.item(i, 'tags') or ()) if t not in ('g335p', 'g335d'))
                nuovo = tags + (('g335p', 'g335d')[n[0] % 2],)
                if tuple(tr.item(i, 'tags') or ()) != nuovo:
                    import tkinter.ttk as ttk
                    ttk.Treeview.item(tr, i, tags=nuovo)
                n[0] += 1
                if n[0] > 3000:
                    return
                if tr.item(i, 'open'):
                    giro(i)
        giro('')
    except Exception as e:
        print('[335] preferiti: %s' % e)


def _yt_tingi(w, fondo):
    for c in w.winfo_children():
        try:
            cl = c.winfo_class()
            if cl in ('Frame', 'Canvas'):
                c.configure(bg=fondo)
            elif cl == 'Label':
                c.configure(bg=fondo)
                if HC[0]:
                    c.configure(fg=K['testo'])
            elif cl == 'Button':
                _tasto_nuovo(c, stato=True)
                _contorno(c)
            elif cl == 'Entry':
                c.configure(bg=K['tela'] if HC[0] else '#171b21')
                if HC[0]:
                    c.configure(fg=K['testo'], insertbackground=K['testo'])
                _contorno(c)
        except Exception:
            pass
        if c.winfo_class() in ('Frame', 'Canvas'):
            _yt_tingi(c, fondo)


def _yt_aggancia():
    try:
        from moduli import yt2mp3 as Y
    except Exception:
        return
    P = getattr(Y, 'YoutubePanel', None)
    if P is None or getattr(P, '_ver335', None) == _VER:
        return
    if '_o335_build' not in P.__dict__:
        P._o335_build = P._build_ui
        P._o335_card = P._card_risultato

    def _build_ui(self, *a, **k):
        r = P._o335_build(self, *a, **k)
        try:
            if not _spenta():
                self.panel.configure(bg=K['tela'])
                for w in (getattr(self, '_canvas', None), getattr(self, 'frame_risultati', None)):
                    if w is not None:
                        w.configure(bg=K['tela'])
                        try:
                            w.master.configure(bg=K['tela'])
                        except Exception:
                            pass
                for c in self.frame_risultati.winfo_children():
                    if c.winfo_class() == 'Label':
                        c.configure(bg=K['tela'])
                        if HC[0]:
                            c.configure(fg=K['testo'])
                top = getattr(self, '_top', None)
                if top is not None:
                    top.configure(bg=C_INTEST)
                    _yt_tingi(top, C_INTEST)
        except Exception as e:
            print('[335] youtube: %s' % e)
        return r

    def _card_risultato(self, host, url, thumb, title, row, col, *a, **k):
        prima = set(host.winfo_children())
        r = P._o335_card(self, host, url, thumb, title, row, col, *a, **k)
        try:
            if not _spenta():
                try:
                    host.configure(bg=K['tela'])
                except Exception:
                    pass
                colonne = max(1, int(getattr(self, '_grid_cols', 1) or 1))
                fondo = C_RIGA[1] if (row * colonne + col) % 2 == 0 else C_RIGA[0]
                for card in set(host.winfo_children()) - prima:
                    card.configure(bg=fondo, highlightthickness=1, highlightbackground=C_TASTO_BORDO)
                    _yt_tingi(card, fondo)
        except Exception as e:
            print('[335] youtube scheda: %s' % e)
        return r

    def _layout_top(self, *a, **k):
        r = P._o335_layout(self, *a, **k)
        try:
            if not _spenta():
                fila = [getattr(self, n, None) for n in ('btn_cerca', 'btn_karaoke', 'btn_download', 'btn_incolla',
                                                         'btn_devoc')]
                fila = [w for w in fila if w is not None and w.winfo_manager() == 'place']
                if getattr(self, 'btn_karaoke', None) in fila and len(fila) >= 2:
                    dove = [w.place_info() for w in fila]
                    x = min(int(float(d['x'])) for d in dove)
                    larghi = max(int(float(d['width'])) for d in dove)
                    nat = max(getattr(w, '_g335_nat', 0) for w in fila)
                    if 20 < nat < larghi:
                        larghi = nat
                    S = getattr(Y, 'S', None) or (lambda v: v)
                    top = self._top
                    ox = top.winfo_rootx()
                    lib = getattr(getattr(self, 'system', None), 'libreria', None)

                    def bordo(w):
                        try:
                            if w is None or not w.winfo_viewable():
                                return None
                            im = getattr(w, '_g335img', None)
                            dentro = max(0, (w.winfo_width() - im.width()) // 2) if im is not None else 0
                            return w.winfo_rootx() - ox + dentro
                        except Exception:
                            return None
                    passo = larghi + S(5)
                    ev = bordo(getattr(lib, '_e343_tasto', None))
                    if ev is not None:
                        ev = min(ev, top.winfo_width() - passo * len(fila) + S(5) - S(4))
                    if ev is not None and ev > x:
                        x = ev
                        es = getattr(self, 'entry_search', None)
                        if es is not None and es.winfo_manager() == 'place':
                            ei = es.place_info()
                            ex = int(float(ei['x']))
                            if x - S(4) - ex > 60:
                                es.place(x=ex, y=int(float(ei['y'])), width=x - S(4) - ex, height=int(float(ei['height'])))
                    for w, d in zip(fila, dove):
                        w.place(x=x, y=int(float(d['y'])), width=larghi, height=int(float(d['height'])))
                        x += passo
                    sf = getattr(self, 'btn_sfoglia', None)
                    pl = bordo(getattr(lib, '_g335_play', None))
                    if sf is not None and pl is not None and sf.winfo_manager() == 'place':
                        si = sf.place_info()
                        im = getattr(sf, '_g335img', None)
                        sw = im.width() if im is not None else int(float(si['width']))
                        sf.place(x=pl, y=int(float(si['y'])), width=sw, height=int(float(si['height'])))
        except Exception as e:
            print('[335] youtube barra: %s' % e)
        return r

    if '_o335_layout' not in P.__dict__ and hasattr(P, '_layout_top'):
        P._o335_layout = P._layout_top
    P._build_ui = _build_ui
    P._card_risultato = _card_risultato
    if '_o335_layout' in P.__dict__:
        P._layout_top = _layout_top
    P._ver335 = _VER


BORDO = '#3a404b'
BORDO_FUOCO = '#3d8bfd'


def _contorno(w):
    import tkinter as tk
    try:
        if getattr(w, '_g335c', False):
            return
        w._g335c = True
        cl = w.winfo_class()
        bordo = K['testo'] if HC[0] else BORDO
        if cl in ('Entry', 'Spinbox'):
            w.configure(highlightthickness=1, highlightbackground=bordo,
                        highlightcolor=K['tv_sel_bg'] if HC[0] else BORDO_FUOCO)
        elif cl == 'Button' and not getattr(w, '_g335t', False):
            r = tk.Frame(w.master, bg=bordo, bd=0, highlightthickness=0)

            def metti(_e=None, w=w, r=r):
                try:
                    if w.winfo_ismapped():
                        r.place(x=w.winfo_x() - 1, y=w.winfo_y() - 1, width=w.winfo_width() + 2,
                                height=w.winfo_height() + 2)
                        r.lower(w)
                    else:
                        r.place_forget()
                except Exception:
                    pass
            w.bind('<Configure>', metti, add='+')
            w.bind('<Map>', metti, add='+')
            w.bind('<Unmap>', lambda _e, r=r: r.place_forget(), add='+')
            w._g335_riquadro = r
            metti()
    except Exception:
        pass


def _contorna_tutto(radice):
    try:
        for c in radice.winfo_children():
            if c.winfo_class() in ('Entry', 'Spinbox', 'Button'):
                if c.winfo_ismapped() or c.winfo_manager():
                    _contorno(c)
            else:
                _contorna_tutto(c)
    except Exception:
        pass


def _prepara(self):
    try:
        if getattr(self, 'slider_visible', False) or _spenta():
            return
        sf = getattr(self, 'slider_frame', None)
        cv = getattr(self, '_sc_cv', None)
        if sf is None or cv is None:
            return
        sf.place(relx=0, rely=1.0, relwidth=1.0, height=self.slider_height, anchor='nw', y=4000)
        try:
            sf.update_idletasks()
            w, h = cv.winfo_width(), cv.winfo_height()
            if w > 1 and abs(w - getattr(self, '_g335_cw', 0)) > 5:
                pend = getattr(self, '_sc_resize_after', None)
                if pend:
                    try:
                        cv.after_cancel(pend)
                    except Exception:
                        pass
                    self._sc_resize_after = None
                self._sc_last_size = (w, h)
                self._sc_redraw_all()
            else:
                self._sc_last_size = (w, h)
        finally:
            if not getattr(self, 'slider_visible', False):
                sf.place_forget()
    except Exception as e:
        print('[335] prepara: %s' % e)


def _prepara_presto(self):
    try:
        top = self.parent.winfo_toplevel()
        stato = {'w': 0, 'dopo': None}
        try:
            top.update_idletasks()
        except Exception:
            pass
        _prepara(self)

        def cambia(e):
            if e.widget is not top or abs(e.width - stato['w']) < 6:
                return
            primo = stato['w'] == 0
            stato['w'] = e.width
            if stato['dopo']:
                try:
                    top.after_cancel(stato['dopo'])
                except Exception:
                    pass
            stato['dopo'] = top.after_idle(lambda: _prepara(self)) if primo else top.after(150, lambda: _prepara(self))
        top.bind('<Configure>', cambia, add='+')
    except Exception:
        pass


def _avvolgi():
    from moduli import libreria as L
    C = L.LibreriaSlider
    if getattr(C, '_ver335', None) == _VER:
        return True
    nomi = ('_sc_redraw_all', 'crea_riga', 'select_riga', 'deselect_all_righe', 'create_slider', 'toggle_slider',
            '_ensure_playlist_container', 'riapplica_stile', '_pl_redraw_buttons', '_mostra_brani_playlist', 'salva_righe')
    for n in nomi[:6]:
        if not hasattr(C, n):
            print('[335] manca %s: non tocco niente' % n)
            return False
    orig = {n: (C.__dict__.get('_o335_' + n) or getattr(C, n)) for n in nomi if hasattr(C, n)}
    for n, f in orig.items():
        setattr(C, '_o335_' + n, f)

    def _sc_redraw_all(self, *a, **k):
        try:
            self._g335_cw = self._sc_cv.winfo_width()
        except Exception:
            pass
        r = _intercetta(self, orig['_sc_redraw_all'], self, *a, **k)
        if not _spenta():
            _dopo(self)
        return r

    def crea_riga(self, *a, **k):
        r = _intercetta(self, orig['crea_riga'], self, *a, **k)
        if not getattr(self, '_batch_loading', False) and not _spenta():
            _dopo(self, False)
        return r

    def select_riga(self, *a, **k):
        r = orig['select_riga'](self, *a, **k)
        if not _spenta():
            try:
                _sfondi(self)
            except Exception:
                pass
        return r

    def deselect_all_righe(self, *a, **k):
        r = orig['deselect_all_righe'](self, *a, **k)
        if not _spenta():
            try:
                _sfondi(self)
            except Exception:
                pass
        return r

    def create_slider(self, *a, **k):
        r = orig['create_slider'](self, *a, **k)
        try:
            if not _spenta():
                _barra_alta(self)
                _pl_barre(self)
                for radice in (getattr(self, 'header_top', None), getattr(self, '_playlist_strip', None),
                               getattr(getattr(self, 'label_tree_header', None), 'master', None),
                               getattr(self, 'filtro_brani_playlist_frame', None)):
                    if radice is not None:
                        _contorna_tutto(radice)
                if False:
                    tasti_alti = ('\u25b6', '\U0001f5d1', '\u2715')
                    def rischiara(w):
                        for c in w.winfo_children():
                            if c.winfo_class() == 'Button' and str(c.cget('text')) in tasti_alti:
                                r = getattr(c, '_g335_riquadro', None)
                                if r is not None:
                                    r.configure(bg=C_ALTO_TASTO_BORDO)
                            else:
                                rischiara(c)
                    if getattr(self, 'header_top', None) is not None:
                        rischiara(self.header_top)
                _prepara_presto(self)
                if not getattr(self, '_g335_map', False):
                    self._g335_map = True

                    def appare(e, lib=self):
                        try:
                            tv = getattr(lib, '_rr_tree', None)
                            if tv is not None and e.widget is tv and getattr(tv, '_g335_tela', None) is None:
                                _richieste(lib)
                        except Exception:
                            pass
                    self.parent.bind_all('<Map>', appare, add='+')
        except Exception as e:
            print('[335] barra alta: %s' % e)
        try:
            if not _spenta() and not getattr(self, '_g335_giro', False):
                self._g335_giro = True
                self.parent.after(1500, lambda: _giro(self))
        except Exception as e:
            print('[335] giro: %s' % e)
        return r

    def toggle_slider(self, *a, **k):
        r = orig['toggle_slider'](self, *a, **k)
        try:
            if getattr(self, 'slider_visible', False) and not _spenta():
                cv = self._sc_cv
                cv.update_idletasks()
                w, h = cv.winfo_width(), cv.winfo_height()
                if w > 1 and abs(w - getattr(self, '_g335_cw', 0)) > 5:
                    pend = getattr(self, '_sc_resize_after', None)
                    if pend:
                        try:
                            cv.after_cancel(pend)
                        except Exception:
                            pass
                        self._sc_resize_after = None
                    self._sc_last_size = (w, h)
                    self._sc_redraw_all()
        except Exception as e:
            print('[335] apertura: %s' % e)
        return r

    if hasattr(C, '_ensure_playlist_container'):
        def _ensure_playlist_container(self, *a, **k):
            r = orig['_ensure_playlist_container'](self, *a, **k)
            try:
                if not _spenta():
                    _pl_tela(self)
            except Exception as e:
                print('[335] tela playlist: %s' % e)
            return r
        _metti(C, '_ensure_playlist_container', _ensure_playlist_container, '335')
    def _dopo_pl(nome, fn):
        def f(self, *a, **k):
            r = orig[nome](self, *a, **k)
            try:
                if not _spenta():
                    fn(self)
            except Exception:
                pass
            return r
        return f
    for nome, fn in (('riapplica_stile', _albero_stile), ('_pl_redraw_buttons', _pl_tasti_riga),
                     ('_mostra_brani_playlist', _pl_tasti_riga), ('salva_righe', _orfani)):
        if nome in orig:
            _metti(C, nome, _dopo_pl(nome, fn), '335')
    try:
        C._BTN_COLORS = {a: (PIENI[a], CHIARI[a]) for a in ('add', 'del', 'drag') if a in PIENI}
    except Exception:
        pass
    _metti(C, 'toggle_slider', toggle_slider, '335')
    _metti(C, '_sc_redraw_all', _sc_redraw_all, '335')
    _metti(C, 'crea_riga', crea_riga, '335')
    _metti(C, 'select_riga', select_riga, '335')
    _metti(C, 'deselect_all_righe', deselect_all_righe, '335')
    _metti(C, 'create_slider', create_slider, '335')
    try:
        C._SC_BTN_COLORS = {a: (PIENI[a], CHIARI[a]) for a in ('drag', 'add', 'del', 'rot', 'openpl') if a in PIENI}
    except Exception:
        pass
    C._ver335 = _VER
    return True


def apply():
    if _spenta() or not _da_5312():
        return False
    hc = _imposta_contrasto()
    try:
        ok = _avvolgi()
        try:
            _yt_aggancia()
        except Exception as e:
            print('[335] youtube: %s' % e)
    except Exception as e:
        print('[335] %s' % e)
        return False
    if ok:
        print('[335] grafica di scaletta, playlist, richieste, preferiti e youtube%s' % (' (contrasto elevato: colori di sistema)' if hc else ''))
    return ok


def revert():
    return False
