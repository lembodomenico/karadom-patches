# 338 - menu in alto moderni

import sys

_VER = 6
A_CALDO = True

FONDO = '#1b1f27'
BORDO = '#3a4250'
TESTO = '#eef1f6'
SPENTO = '#6b7482'
SOPRA = '#2c3648'
ACCENTO = '#3d8bfd'
ICONA = '#8fb8ff'
ROSSO = '#ff6b78'
LINEA = '#303745'
TASTO = '#9aa4b2'

_ICONE = (
    (('opzioni', 'options', 'impostazioni', 'settings'), '\uE713', None),
    (('diretta', 'live'), '\uE93E', None),
    (('registratore audio',), '\uE720', None),
    (('registratore schermo',), '\uE714', None),
    (('registra', 'recorder'), '\uE7C8', None),
    (('convertitor', 'converti testo', 'converter'), '\uE8AB', None),
    (('midi', 'expander', 'soundfont', 'mixer'), '\uE8D6', None),
    (('cdg',), '\uE958', None),
    (('syncro', 'timestamp', 'editor'), '\uE70F', None),
    (('salva',), '\uE74E', None),
    (('sottofondo',), '\uE768', None),
    (('offset', 'monitor', 'schermo'), '\uE7F4', None),
    (('spegni',), '\uE7E8', ROSSO),
    (('riavvia con debug', 'debug'), '\uEBE8', None),
    (('riavvia',), '\uE777', ROSSO),
    (('tutorial', 'guida'), '\uE897', None),
    (('karaokecreator', 'creator'), '\uE8D6', None),
    (('stem',), '\uE9E9', None),
    (('tasti',), '\uE92E', None),
    (('assistenza',), '\uE8AF', None),
    (('controlla aggiornamenti',), '\uE896', None),
    (('forza',), '\uE895', None),
    (('aggiorna',), '\uE72C', None),
    (('patch',), '\uE90F', None),
    (('lista', 'brani eseguiti', 'siae'), '\uE8FD', None),
    (('carica basi', 'basi'), '\uE753', None),
    (('dischi',), '\uEDA2', None),
    (('invia', 'log'), '\uE724', None),
    (('info',), '\uE946', None),
    (('licenza', 'registrazione', 'cliente'), '\uE77B', None),
    (('importa',), '\uE8B5', None),
    (('dj',), '\uE8D6', None),
    (('console', 'xr18'), '\uE9E9', None),
    (('giochi', 'gioco'), '\uE7FC', None),
)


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
        return str(Database.get_config('patch_338', '1')).strip() in ('0', 'no', 'off')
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


def _colori():
    t = _tema()
    if t is None:
        return dict(fondo=FONDO, bordo=BORDO, testo=TESTO, spento=SPENTO, sopra=SOPRA, accento=ACCENTO, icona=None,
                    linea=LINEA, tasto=TASTO, scelto=None, spesso=1)
    return dict(fondo=t.win_bg, bordo=t.win_fg, testo=t.win_fg, spento=t.win_fg_dim, sopra=t.select_bg,
                accento=t.select_fg, icona=t.win_fg, linea=t.win_fg, tasto=t.win_fg, scelto=t.select_fg, spesso=3)


def _menubar(root):
    b = getattr(getattr(root, '_karadom_system', None), '_menubar_frame', None)
    if b is not None:
        return b
    try:
        for f in root.winfo_children():
            for c in f.winfo_children():
                try:
                    if str(c.cget('text')) in ('Strumenti', 'Tools', 'Extra'):
                        return f
                except Exception:
                    continue
    except Exception:
        pass
    return None


def _finestra(menu):
    w = menu
    for _ in range(8):
        try:
            if w.winfo_class() != 'Menu':
                break
        except Exception:
            break
        w = w.master
    return w.winfo_toplevel()


def _dalla_barra(menu, x, y):
    try:
        root = _finestra(menu)
        barra = _menubar(root)
        if barra is None or not barra.winfo_ismapped():
            return False
        px, py = int(x) + 4, int(y) - 4
        for c in barra.winfo_children():
            try:
                if not c.winfo_ismapped():
                    continue
                x0, y0 = c.winfo_rootx(), c.winfo_rooty()
                if x0 <= px < x0 + c.winfo_width() and y0 <= py < y0 + c.winfo_height():
                    return True
            except Exception:
                continue
    except Exception:
        pass
    return False


def _icona(testo):
    t = testo.lower()
    for chiavi, segno, colore in _ICONE:
        for k in chiavi:
            if k in t:
                return segno, colore or ICONA
    return '\uE76C', '#5d6877'


def _leggi(menu):
    voci = []
    try:
        ultimo = menu.index('end')
    except Exception:
        ultimo = None
    if ultimo is None:
        return voci
    for i in range(ultimo + 1):
        try:
            tipo = menu.type(i)
        except Exception:
            continue
        if tipo in ('separator', 'tearoff'):
            if voci and voci[-1] is not None:
                voci.append(None)
            continue
        v = {'i': i, 'tipo': tipo, 'testo': '', 'acc': '', 'attiva': True, 'spunta': None, 'colore': ''}
        try:
            v['testo'] = str(menu.entrycget(i, 'label'))
            v['attiva'] = str(menu.entrycget(i, 'state')) != 'disabled'
            v['acc'] = str(menu.entrycget(i, 'accelerator') or '')
            v['colore'] = str(menu.entrycget(i, 'foreground') or '')
        except Exception:
            pass
        if tipo in ('checkbutton', 'radiobutton'):
            try:
                var = menu.entrycget(i, 'variable')
                val = menu.getvar(str(var))
                if tipo == 'checkbutton':
                    v['spunta'] = str(val) == str(menu.entrycget(i, 'onvalue'))
                else:
                    v['spunta'] = str(val) == str(menu.entrycget(i, 'value'))
            except Exception:
                v['spunta'] = False
        voci.append(v)
    while voci and voci[-1] is None:
        voci.pop()
    return voci


def _tondo(cv, x0, y0, x1, y1, r, **k):
    p = (x0 + r, y0, x1 - r, y0, x1, y0, x1, y0 + r, x1, y1 - r, x1, y1, x1 - r, y1, x0 + r, y1,
         x0, y1, x0, y1 - r, x0, y0 + r, x0, y0)
    return cv.create_polygon(p, smooth=True, **k)


_APERTO = [None]


class _Pannello(object):
    def __init__(self, menu, x, y, padre=None, sinistra=None):
        import tkinter as tk
        import tkinter.font as tkfont
        if _APERTO[0] is not None and _APERTO[0] is not padre:
            _APERTO[0].tutti()
        self.padre, self.figlio, self._conto = padre, None, None
        self.menu = menu
        self.root = root = _finestra(menu)
        self.voci = voci = _leggi(menu)
        self.K = K = _colori()
        self.scelta = -1
        self.vivo = True
        try:
            base = tkfont.Font(root=root, font=menu.cget('font')).actual('size')
        except Exception:
            base = 10
        px = base < 0
        g = max(abs(int(base)), 15 if px else 11)
        fam = tkfont.families(root)
        self.f = tkfont.Font(root=root, family='Segoe UI' if 'Segoe UI' in fam else 'Arial', size=-g if px else g)
        self.fa = tkfont.Font(root=root, family='Segoe UI' if 'Segoe UI' in fam else 'Arial',
                              size=-max(g - 3, 10) if px else max(g - 2, 8))
        ico = 'Segoe MDL2 Assets' if 'Segoe MDL2 Assets' in fam else ('Segoe Fluent Icons' if 'Segoe Fluent Icons' in fam else None)
        self.fi = tkfont.Font(root=root, family=ico, size=-g if px else g) if ico else None
        riga = int(self.f.metrics('linespace') * 1.75)
        sep = max(9, riga // 3)
        m = max(6, riga // 5)
        wi = riga if self.fi else m
        wt = max([self.f.measure(v['testo']) for v in voci if v] or [80])
        wa = max([self.fa.measure(v['acc']) for v in voci if v] or [0])
        col_w = m + wi + wt + (wa + 3 * m if wa else 0) + 3 * m
        col_w = max(col_w, int(riga * 6.5))
        sh, sw = root.winfo_screenheight(), root.winfo_screenwidth()
        alto_max = max(riga * 4, sh - int(y) - 60)
        gruppi, g_ = [], []
        for v in voci:
            if v is None:
                if g_:
                    gruppi.append(g_)
                g_ = []
            else:
                g_.append(v)
        if g_:
            gruppi.append(g_)
        colonne, cur, h = [], [], 0
        for gr in gruppi:
            hg = len(gr) * riga + (sep if cur else 0)
            if cur and h + hg > alto_max - 2 * m:
                colonne.append(cur)
                cur, h, hg = [], 0, len(gr) * riga
            if cur:
                cur.append(None)
            for v in gr:
                if h + riga > alto_max - 2 * m and cur:
                    colonne.append(cur)
                    cur, h = [], 0
                cur.append(v)
                h += riga
            h += sep if cur and cur[-1] is None else 0
        if cur:
            colonne.append(cur)
        if not colonne:
            colonne = [[]]

        def alt(c):
            return sum(sep if v is None else riga for v in c)
        H = max(alt(c) for c in colonne) + 2 * m
        W = col_w * len(colonne) + 2 * m + (len(colonne) - 1) * m
        self.top = top = tk.Toplevel(root)
        top.withdraw()
        top.overrideredirect(True)
        try:
            top.attributes('-topmost', True)
        except Exception:
            pass
        self.cv = cv = tk.Canvas(top, width=W, height=H, bg=K['fondo'], bd=0, highlightthickness=K['spesso'],
                                 highlightbackground=K['bordo'], highlightcolor=K['bordo'], cursor='hand2')
        cv.pack()
        self.sopra = _tondo(cv, 0, 0, 10, 10, max(4, riga // 5), fill=K['sopra'], outline='', state='hidden')
        self.barra = cv.create_rectangle(0, 0, 0, 0, fill=K['accento'], outline='', state='hidden')
        self.zone = []
        x0 = m
        for n, c in enumerate(colonne):
            if n:
                cv.create_line(x0 - m // 2, m * 2, x0 - m // 2, H - m * 2, fill=K['linea'])
            yy = m
            for v in c:
                if v is None:
                    cv.create_line(x0 + m, yy + sep // 2, x0 + col_w - m, yy + sep // 2, fill=K['linea'])
                    yy += sep
                    continue
                proprio = '' if K['scelto'] else v['colore']
                col = (proprio or K['testo']) if v['attiva'] else K['spento']
                cy = yy + riga // 2
                pezzi = []
                if self.fi:
                    if v['spunta'] is not None:
                        segno, ci = ('\uE73E' if v['spunta'] else ''), K['icona'] or ACCENTO
                    else:
                        segno, ci = _icona(v['testo'])
                        ci = proprio or K['icona'] or ci
                    if segno:
                        pezzi.append((cv.create_text(x0 + m + wi // 2, cy, text=segno, font=self.fi,
                                                     fill=ci if v['attiva'] else K['spento']), ci))
                pezzi.append((cv.create_text(x0 + m + wi + m // 2, cy, text=v['testo'], font=self.f, fill=col, anchor='w'), col))
                if v['acc']:
                    pezzi.append((cv.create_text(x0 + col_w - m * 2, cy, text=v['acc'], font=self.fa, fill=K['tasto'], anchor='e'), K['tasto']))
                if v['tipo'] == 'cascade' and self.fi:
                    pezzi.append((cv.create_text(x0 + col_w - m * 2, cy, text='\uE76C', font=self.fa, fill=K['tasto'], anchor='e'), K['tasto']))
                v['pezzi'] = pezzi
                self.zone.append((x0, yy, x0 + col_w, yy + riga, v, n))
                yy += riga
            x0 += col_w + m
        self.m = m
        if sinistra is not None and int(x) + W + 4 > sw:
            x = sinistra - W - 2
        X = min(max(0, int(x)), max(0, sw - W - 4))
        Y = int(y) + 2
        if Y + H > sh - 40:
            Y = max(0, sh - 40 - H)
        top.geometry('%dx%d+%d+%d' % (W + 2, H + 2, X, Y))
        top.deiconify()
        top.lift()
        self._arrotonda()
        cv.bind('<Motion>', self._muovi)
        cv.bind('<Leave>', lambda e: self._esci())
        cv.bind('<ButtonRelease-1>', self._clic)
        for tasto, f in (('<Escape>', lambda e: self.chiudi()), ('<Down>', lambda e: self._passo(1)),
                         ('<Up>', lambda e: self._passo(-1)), ('<Right>', lambda e: self._destra()),
                         ('<Left>', lambda e: self._indietro()), ('<Return>', lambda e: self._esegui(self.scelta)),
                         ('<space>', lambda e: self._esegui(self.scelta))):
            top.bind(tasto, f)
        top.bind('<FocusOut>', lambda e: top.after(60, self._fuoco))
        try:
            top.focus_force()
        except Exception:
            pass
        if padre is not None:
            padre.figlio = self
        _APERTO[0] = self
        self._premuto = self._tasto_giu()
        top.after(80, self._guardia)

    def _arrotonda(self):
        try:
            import ctypes
            self.top.update_idletasks()
            h = ctypes.windll.user32.GetAncestor(self.top.winfo_id(), 2) or self.top.winfo_id()
            v = ctypes.c_int(2)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(ctypes.c_void_p(h), 33, ctypes.byref(v), 4)
        except Exception:
            pass

    def _tasto_giu(self):
        try:
            import ctypes
            u = ctypes.windll.user32
            return bool((u.GetAsyncKeyState(1) | u.GetAsyncKeyState(2)) & 0x8000)
        except Exception:
            return False

    def _guardia(self):
        if not self.vivo:
            return
        try:
            giu = self._tasto_giu()
            if giu and not self._premuto:
                px, py = self.top.winfo_pointerxy()
                if not any(p._dentro(px, py) for p in self._catena()):
                    self.tutti()
                    return
            self._premuto = giu
            self.top.after(80, self._guardia)
        except Exception:
            self.chiudi()

    def _fuoco(self):
        if not self.vivo:
            return
        try:
            if self.top.focus_displayof() is None:
                self.tutti()
        except Exception:
            self.tutti()

    def _catena(self):
        p = self
        while p.padre is not None:
            p = p.padre
        r = []
        while p is not None:
            r.append(p)
            p = p.figlio
        return r

    def _dentro(self, px, py):
        x0, y0 = self.top.winfo_rootx(), self.top.winfo_rooty()
        return x0 <= px < x0 + self.top.winfo_width() and y0 <= py < y0 + self.top.winfo_height()

    def tutti(self):
        for p in reversed(self._catena()):
            p.chiudi()

    def _esci(self):
        self._ferma_conto()
        if self.figlio is None:
            self._segna(-1)

    def _ferma_conto(self):
        if self._conto is not None:
            try:
                self.top.after_cancel(self._conto)
            except Exception:
                pass
            self._conto = None

    def _a_tempo(self, n):
        # fermandosi sopra una voce col sottomenu si apre da solo; passando a un'altra si richiude
        self._conto = None
        if not self.vivo or n != self.scelta:
            return
        if self.figlio is not None:
            if self.figlio.da == n:
                return
            self.figlio.chiudi()
        if n >= 0 and self.zone[n][4]['tipo'] == 'cascade':
            self._apri(n)

    def _apri(self, n):
        if self.figlio is not None:
            if self.figlio.da == n:
                return self.figlio
            self.figlio.chiudi()
        z = self.zone[n]
        try:
            sub = self.menu.nametowidget(self.menu.entrycget(z[4]['i'], 'menu'))
            x0, y0 = self.top.winfo_rootx(), self.top.winfo_rooty()
            f = _Pannello(sub, x0 + z[2] + self.m + 2, y0 + z[1] - self.m - 2, self, x0)
            f.da = n
            self._segna(n)
            return f
        except Exception as ex:
            print('[338] %s' % ex)

    def _destra(self):
        if self.scelta >= 0 and self.zone[self.scelta][4]['tipo'] == 'cascade':
            f = self._apri(self.scelta)
            if f is not None:
                f._passo(1)
        else:
            self._lato(1)

    def _indietro(self):
        if self.padre is not None:
            self.chiudi()
        else:
            self._lato(-1)

    def _trova(self, x, y):
        for n, z in enumerate(self.zone):
            if z[0] <= x < z[2] and z[1] <= y < z[3]:
                return n
        return -1

    def _segna(self, n):
        if n >= 0 and not self.zone[n][4]['attiva']:
            n = -1
        cv = self.cv
        if self.K['scelto']:
            if 0 <= self.scelta < len(self.zone):
                for i, c in self.zone[self.scelta][4].get('pezzi', ()):
                    cv.itemconfigure(i, fill=c)
            if n >= 0:
                for i, c in self.zone[n][4].get('pezzi', ()):
                    cv.itemconfigure(i, fill=self.K['scelto'])
        self.scelta = n
        if n < 0:
            cv.itemconfigure(self.sopra, state='hidden')
            cv.itemconfigure(self.barra, state='hidden')
            return
        x0, y0, x1, y1 = self.zone[n][:4]
        r = max(4, (y1 - y0) // 5)
        a, b, c, d = x0 + 2, y0 + 2, x1 - 2, y1 - 2
        cv.coords(self.sopra, a + r, b, c - r, b, c, b, c, b + r, c, d - r, c, d, c - r, d, a + r, d,
                  a, d, a, d - r, a, b + r, a, b)
        q = (y1 - y0) // 4
        cv.coords(self.barra, a, y0 + q, a + 3, y1 - q)
        cv.itemconfigure(self.sopra, state='normal')
        cv.itemconfigure(self.barra, state='normal')

    def _muovi(self, e):
        n = self._trova(e.x, e.y)
        if n != self.scelta and not (n < 0 and self.figlio is not None):
            self._segna(n)
            self._ferma_conto()
            self._conto = self.top.after(180, lambda: self._a_tempo(n))

    def _passo(self, d):
        if not self.zone:
            return
        n = self.scelta
        for _ in range(len(self.zone)):
            n = (n + d) % len(self.zone)
            if self.zone[n][4]['attiva']:
                self._segna(n)
                return

    def _lato(self, d):
        if self.scelta < 0:
            return self._passo(1)
        z = self.zone[self.scelta]
        meglio, dist = -1, None
        for n, q in enumerate(self.zone):
            if q[5] == z[5] + d and q[4]['attiva']:
                s = abs(q[1] - z[1])
                if dist is None or s < dist:
                    meglio, dist = n, s
        if meglio >= 0:
            self._segna(meglio)

    def _clic(self, e):
        self._esegui(self._trova(e.x, e.y))

    def _esegui(self, n):
        if n is None or n < 0 or n >= len(self.zone):
            return
        z = self.zone[n]
        v = z[4]
        if not v['attiva']:
            return
        menu, i, root = self.menu, v['i'], self.root
        if v['tipo'] == 'cascade':
            self._apri(n)
            return
        self.tutti()

        def fai():
            try:
                menu.invoke(i)
            except Exception as ex:
                print('[338] voce %s: %s' % (v['testo'], ex))
        root.after(15, fai)

    def chiudi(self):
        if not self.vivo:
            return
        self.vivo = False
        if self.figlio is not None:
            self.figlio.chiudi()
        if self.padre is not None:
            self.padre.figlio = None
        if _APERTO[0] is self:
            _APERTO[0] = self.padre
            if self.padre is not None and self.padre.vivo:
                try:
                    self.padre.top.focus_force()
                except Exception:
                    pass
        try:
            self.top.destroy()
        except Exception:
            pass


def apply():
    if _spenta() or not _versione_5312():
        return False
    import tkinter as tk
    M = tk.Menu
    if getattr(M, '_ver338', None) == _VER:
        return True
    if '_o338_popup' not in M.__dict__:
        M._o338_popup = M.tk_popup

    def tk_popup(self, x, y, entry=''):
        try:
            if getattr(M, '_ver338', None) is not None and _dalla_barra(self, x, y):
                _Pannello(self, x, y)
                return None
        except Exception as e:
            print('[338] %s' % e)
            if _APERTO[0] is not None:
                _APERTO[0].tutti()
        return M._o338_popup(self, x, y, entry)

    tk_popup._p338 = True
    if getattr(M.tk_popup, '_p338', False) or not getattr(M, '_g338', False):
        M.tk_popup = tk_popup
        M._g338 = True
    mio = globals()
    for vecchio in list(vars(M).values()) + [M.tk_popup]:
        try:
            g = getattr(vecchio, '__globals__', None)
            if getattr(vecchio, '_p338', False) and g is not None and g is not mio:
                g.update(dict((k, v) for k, v in mio.items() if not k.startswith('__')))
        except Exception as e:
            print('[338] %s' % e)
    M._ver338 = _VER
    print('[338] menu in alto moderni (v%d)' % _VER)
    return True
