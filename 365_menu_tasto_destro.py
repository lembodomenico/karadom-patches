# 365 - menu tasto destro e in alto

A_CALDO = True
_VER = 2
_BLU = {'fondo': '#070a2b', 'bordo': '#2f3c8f', 'carta': '#11144d', 'riga': ('#11144d', '#191f62'), 'linea': '#2f3c8f',
        'testo': '#ffffff', 'spento': '#9aa6dc', 'binario': '#060825', 'tit': '#7df4ff', 'oro': '#ffd24a', 'verde': '#3dff7c'}
_PIL = {}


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


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_365', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _lingua(it, en):
    try:
        from moduli import i18n
        if str(getattr(i18n, '_current_language', 'it')).lower().startswith('en'):
            return en
    except Exception:
        pass
    return it


def _contrasto():
    try:
        from moduli.theme import Theme
        th = Theme.get()
        if th.high_contrast:
            return dict(getattr(th, '_sys_colors', {}) or {})
    except Exception:
        pass
    return None


def _rgb(c):
    c = str(c).lstrip('#')
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def _misto(a, b, t):
    a, b = _rgb(a), _rgb(b)
    return '#%02x%02x%02x' % tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def _glifo(nome, lato, colore):
    """Il disegno, centrato in un quadrato trasparente."""
    import base64
    import io
    from PIL import Image
    m = _PIL.get(nome)
    if m is None:
        m = _PIL[nome] = Image.open(io.BytesIO(base64.b64decode(_GLIFI[nome]))).convert('L')
    lato = max(4, int(round(lato)))
    k = lato / float(max(m.size))
    m = m.resize((max(1, round(m.width * k)), max(1, round(m.height * k))), Image.LANCZOS)
    im = Image.new('RGBA', (lato, lato), _rgb(colore) + (0,))
    pieno = Image.new('RGBA', m.size, _rgb(colore) + (255,))
    pieno.putalpha(m)
    im.paste(pieno, ((lato - m.width) // 2, (lato - m.height) // 2))
    return im


def _sfuma(w, h, a, b, piano=False):
    """Sfumatura: da sinistra a destra, o dall'alto in basso."""
    from PIL import Image
    n = max(2, w if piano else h)
    im = Image.new('RGB', (n, 1) if piano else (1, n))
    a, b = _rgb(a), _rgb(b)
    im.putdata([tuple(int(a[j] + (b[j] - a[j]) * i / (n - 1.0)) for j in range(3)) for i in range(n)])
    return im.resize((max(1, w), max(1, h)))


def _tondo(w, h, r, riempi, bordo=None, spesso=1.0, piano=False):
    """Rettangolo arrotondato liscio; riempi = colore, o due colori per la sfumatura."""
    from PIL import Image, ImageDraw
    k = 4
    w, h = max(2, int(round(w))), max(2, int(round(h)))
    r = min(r, w / 2.0, h / 2.0)

    def forma(d):
        m = Image.new('L', (w * k, h * k), 0)
        ImageDraw.Draw(m).rounded_rectangle((d * k, d * k, (w - d) * k - 1, (h - d) * k - 1), max(0, (r - d) * k), fill=255)
        return m.resize((w, h), Image.LANCZOS)
    due = riempi if isinstance(riempi, tuple) else (riempi, riempi)
    dentro = _sfuma(w, h, due[0], due[1], piano).convert('RGBA')
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    if bordo:
        fuori = Image.new('RGBA', (w, h), _rgb(bordo) + (255,))
        fuori.putalpha(forma(0))
        im.alpha_composite(fuori)
        dentro.putalpha(forma(spesso))
    else:
        dentro.putalpha(forma(0))
    im.alpha_composite(dentro)
    return im


_APERTA = {}
_FATTI = {}


def _una_volta(f):
    """Gli stessi pezzi non si ridisegnano: passando col mouse la finestra resta pronta."""
    def g(*a):
        chi = (f.__name__,) + a
        if chi not in _FATTI:
            if len(_FATTI) > 300:
                _FATTI.clear()
            _FATTI[chi] = f(*a)
        return _FATTI[chi].copy()
    return g


_glifo, _tondo = _una_volta(_glifo), _una_volta(_tondo)


_PER_STATO = {'#00ff00': '#3dff7c', '#2ecc71': '#3dff7c', '#00cc00': '#3dff7c', '#ffc107': '#ffd24a', '#e67e22': '#ffd24a', '#17a2b8': '#7df4ff',
              '#ff0000': '#ff7a7a', '#ff5555': '#ff7a7a', '#e74c3c': '#ff7a7a'}


def _pulita(s):
    """La scritta senza le faccine davanti (al loro posto ci sono i disegni)."""
    s = str(s or '')
    while s and not (s[0].isalnum() or s[0] in '(-—'):
        s = s[1:]
    return s


def _pezzo(v):
    """Il nome senza il numero davanti e senza faccine."""
    v = str(v)
    a, due, b = v.partition(': ')
    return (b if due and a.isdigit() else v).replace('\U0001f39b️', '').strip()


class _Finto(object):
    """Quello che il programma crede un'etichetta, un bottone o un elenco: qui e' un pezzo della tela."""

    def __init__(self, fin, fai=None, **k):
        self.fin, self.fai, self.o = fin, fai, k

    def config(self, **k):
        if any(self.o.get(n) != v for n, v in k.items()):
            self.o.update(k)
            self.fin.cambiato(self)
    configure = config

    def cget(self, n):
        return self.o.get(n, '')
    __getitem__ = cget

    def __setitem__(self, n, v):
        self.config(**{n: v})

    def get(self):
        return self.o.get('valore', '')

    def set(self, v):
        self.config(valore=v)

    def pack(self, **k):
        self.config(visto=True)

    def pack_forget(self):
        self.config(visto=False)

    def bind(self, *a, **k):
        pass

    def invoke(self):
        fai = self.o.get('command') or self.fai
        if self.o.get('state') != 'disabled' and fai:
            fai()

    def winfo_toplevel(self):
        return self.fin.win

    def _zona(self):
        return next((z for z in self.fin.zone if z[4] == getattr(self, 'dove', None)), (0, 0, 0, 0))

    def winfo_rootx(self):
        return self.fin.cv.winfo_rootx() + self.fin.x(self._zona()[0])

    def winfo_rooty(self):
        return self.fin.cv.winfo_rooty() + self.fin.x(self._zona()[1])

    def winfo_height(self):
        z = self._zona()
        return self.fin.x(z[3] - z[1])

    def winfo_exists(self):
        return self.fin.viva()


class _Base(object):
    """La finestra: tela unica, zone che si premono, elenchi e levette."""
    L, ALTO = 640, 800

    def __init__(self, rec, titolo, parent=None, win=None):
        import os
        import tkinter as tk
        from moduli.ui_scale import S
        self.rec, self.parent = rec, parent if parent is not None else rec.parent
        alto = self.parent.winfo_toplevel().winfo_screenheight()
        self.u = min(S(1000) / 1000.0, (alto - 110) / float(self.ALTO))
        self.foto, self.zone, self.su, self.lista, self.tira, self.alta, self.attesa = {}, [], None, None, None, 0, None
        self.hc = hc = _contrasto()
        self.k = dict(_BLU)
        if hc is not None:
            f, t = hc.get('window_bg', '#000000'), hc.get('window_text', '#ffffff')
            b = hc.get('button_text', t)
            self.k = dict(fondo=f, carta=f, linea=t, testo=t, spento=t, binario=f, tit=b, oro=b, verde=b)
        w = self.win = win if win is not None else tk.Toplevel(self.parent)
        if rec is not None and win is None:
            rec.window = w
        w.withdraw()
        w.title(titolo)
        try:
            if os.path.exists('img/icona.ico'):
                w.iconbitmap('img/icona.ico')
        except Exception:
            pass
        w.configure(bg=self.k['fondo'])
        w.resizable(False, False)
        self.cv = tk.Canvas(w, width=self.x(self.L), height=10, bg=self.k['fondo'], highlightthickness=0, bd=0)
        self.cv.pack()
        self.com = dict(bg=self.k['binario'], fg=self.k['testo'], insertbackground=self.k['testo'], relief='flat', bd=0, highlightthickness=0,
                        selectbackground='#1f6fe0' if hc is None else hc.get('highlight_bg', '#1aebff'),
                        selectforeground='#ffffff' if hc is None else hc.get('highlight_text', '#000000'))
        self.cv.bind('<Motion>', self.muovi)
        self.cv.bind('<Leave>', lambda e: self.passa(None))
        self.cv.bind('<Button-1>', self.giu)
        self.cv.bind('<B1-Motion>', self.trascina)
        self.cv.bind('<ButtonRelease-1>', self.lascia)
        w.bind('<Escape>', lambda e: self.chiudi())
        w.protocol('WM_DELETE_WINDOW', self.chiudi)

    def viva(self):
        try:
            return bool(self.win.winfo_exists())
        except Exception:
            return False

    def campo(self, testo='', var=None):
        import tkinter as tk
        e = tk.Entry(self.cv, font=self.car(15), **dict(self.com, **({'textvariable': var} if var is not None else {})))
        if var is None:
            e.insert(0, testo)
        return e

    def cambiato(self, chi):
        self.presto()

    def presto(self):
        """Piu' cambiamenti insieme = un disegno solo."""
        if self.attesa is None and self.viva():
            def ora():
                self.attesa = None
                if self.viva():
                    self.disegna()
            self.attesa = self.win.after_idle(ora)

    def finito(self, y):
        """Altezza giusta per quello che si vede adesso, senza uscire sotto."""
        a = self.x(y)
        if a != self.alta:
            self.alta = a
            self.cv.configure(height=a)
            if self.win.winfo_viewable():
                self.win.geometry('')
                x, t = self.win.winfo_x(), self.win.winfo_y()
                fondo = self.schermo(x + 50, max(t, 0) + 50)[3]
                if t + a + 40 > fondo:
                    self.win.geometry('+%d+%d' % (x, max(0, fondo - a - 40)))

    def x(self, v):
        return int(round(v * self.u))

    def car(self, px):
        return ('Segoe UI Semibold', -max(10, int(round(px * self.u))))

    def misura(self, s, px):
        from tkinter import font as tf
        return tf.Font(root=self.cv, font=self.car(px)).measure(s) / self.u

    def scritta(self, x, y, s, colore, px, anc='w'):
        self.cv.create_text(self.x(x), self.x(y), text=s, fill=colore, font=self.car(px), anchor=anc)

    def metti(self, x, y, im):
        from PIL import ImageTk
        f = ImageTk.PhotoImage(im, master=self.cv)
        self.foto[len(self.foto)] = f
        self.cv.create_image(self.x(x), self.x(y), image=f, anchor='nw')

    def tasto(self, x, y, w, h, nome, testo, glifo, tinta, fai, acceso=False, px=13.5):
        """Bottone scuro col bordo luminoso; acceso = pieno."""
        k, X, su = self.k, self.x, self.su == nome
        if self.hc is not None:
            hi, sh = self.hc.get('highlight_bg', '#1aebff'), self.hc.get('highlight_text', '#000000')
            fondo, bordo, t, s = (hi, hi, sh, sh) if acceso else (k['fondo'], hi if su else k['oro'], k['testo'], k['oro'])
        else:
            q = .62 if acceso else (.46 if su else .30)
            fondo = (_misto('#0a0e24', tinta, q), _misto('#0a0e24', tinta, q * .55))
            bordo, t, s = _misto(tinta, '#ffffff', .35 if su else 0), '#ffffff', _misto(tinta, '#ffffff', .45)
        im = _tondo(X(w), X(h), X(8), fondo, bordo, X(1.6))
        lato = X(min(h * .56, 27 if px > 17 else 20))
        largo = self.x(self.misura(testo, px)) if testo else 0
        ix = (im.width - lato - (largo + X(7) if testo else 0)) // 2
        im.alpha_composite(_glifo(glifo, lato, s), (max(0, ix), (im.height - lato) // 2))
        self.metti(x, y, im)
        if testo:
            self.cv.create_text(X(x) + ix + lato + X(7), X(y + h / 2.0), text=testo, fill=t, font=self.car(px), anchor='w')
        self.zone.append((x, y, x + w, y + h, nome, fai))

    def scheda(self, y, h, glifo, tinta, titolo):
        k, X, hc = self.k, self.x, self.hc is not None
        self.metti(14, y, _tondo(X(self.L - 28), X(h), X(11), k['fondo'] if hc else ('#141858', '#0f1247'), k['linea'], X(1.2)))
        self.metti(26, y + 9, _glifo(glifo, X(20), k['oro'] if hc else tinta))
        self.scritta(54, y + 19, titolo, k['testo'], 16)

    def casella(self, x, y, w, h, campo, px=10):
        """Il posto di un campo dove si scrive."""
        X = self.x
        self.metti(x, y, _tondo(X(w), X(h), X(7), self.k['binario'], self.k['linea'], X(1.2)))
        self.cv.create_window(X(x + px), X(y + 4), window=campo, anchor='nw', width=X(w - 2 * px), height=X(h - 8))

    def accorcia(self, s, px, largo):
        if self.misura(s, px) <= largo:
            return s
        while s and self.misura(s + '…', px) > largo:
            s = s[:-1]
        return s.rstrip() + '…'

    def testata(self, glifo, due, bordo, titolo, sotto):
        k, hc, cv, X, L = self.k, self.hc is not None, self.cv, self.x, self.L
        cv.delete('all')
        self.foto.clear()
        self.zone = []
        if hc:
            cv.create_line(0, X(55), X(L), X(55), fill=k['testo'], width=X(2))
        else:
            self.metti(0, 0, _sfuma(X(L), X(54), '#1b2478', '#0f1450'))
            self.metti(0, 54, _sfuma(X(L), max(2, X(2)), '#00e5ff', '#7c4dff', True))
        im = _tondo(X(34), X(34), X(9), k['fondo'] if hc else due, k['testo'] if hc else bordo, X(1.5))
        im.alpha_composite(_glifo(glifo, X(22), k['oro'] if hc else '#ffffff'), (X(6), X(6)))
        self.metti(14, 10, im)
        self.scritta(60, 18, titolo, k['testo'], 18)
        self.scritta(60, 39, sotto, k['tit'], 13)

    def scelte(self, x, y, nome, voci, ora, fai, largo=58):
        """Bottoncini affiancati, uno acceso."""
        for v, s in voci:
            w = max(largo, self.misura(s, 14) + 22)
            self.pillola(x, y, w, 32, '%s:%s' % (nome, v), s, str(v) == str(ora), lambda v=v: fai(v))
            x += w + 6
        return x

    def pillola(self, x, y, w, h, nome, s, acceso, fai):
        k, X, hc, su = self.k, self.x, self.hc, self.su == nome
        if hc is not None:
            hi, t = hc.get('highlight_bg', '#1aebff'), hc.get('highlight_text', '#000000')
            fondo, bordo, t = (hi, hi, t) if acceso else (k['fondo'], hi if su else k['testo'], k['testo'])
        elif acceso:
            fondo, bordo, t = ('#1b66c9', '#124a9c'), '#8fd0ff', '#ffffff'
        else:
            fondo, bordo, t = '#1a2068' if su else k['binario'], '#5566cc' if su else k['linea'], '#d5dcff'
        self.metti(x, y, _tondo(X(w), X(h), X(8), fondo, bordo, X(1.4)))
        self.scritta(x + w / 2.0, y + h / 2.0, s, t, 14, 'center')
        self.zone.append((x, y, x + w, y + h, nome, fai))

    def levetta(self, x, y, nome, s, acceso, fai):
        k, X, hc, su = self.k, self.x, self.hc, self.su == nome
        if hc is not None:
            hi = hc.get('highlight_bg', '#1aebff')
            fondo, bordo, pallo = (hi, hi, hc.get('highlight_text', '#000000')) if acceso else (k['fondo'], hi if su else k['testo'], k['testo'])
        else:
            fondo, bordo, pallo = ('#1f9d4d', '#7dffab', '#ffffff') if acceso else (k['binario'], '#9aa6dc' if su else '#6f7cc4', '#c3cbf5')
        im = _tondo(X(44), X(24), X(12), fondo, bordo, X(1.5))
        im.alpha_composite(_tondo(X(16), X(16), X(8), pallo), (X(24) if acceso else X(4), X(4)))
        self.metti(x, y, im)
        self.scritta(x + 53, y + 12, s, k['testo'], 14.5)
        fine = x + 53 + self.misura(s, 14.5)
        self.zone.append((x, y - 4, fine, y + 28, nome, fai))
        return fine

    def tendina(self, x, y, w, nome, c, prendi):
        """Un elenco chiuso; premuto apre la lista sotto."""
        k, X, su = self.k, self.x, self.su == nome
        hi = self.hc.get('highlight_bg', '#1aebff') if self.hc is not None else '#5fb8ff'
        im = _tondo(X(w), X(36), X(8), k['binario'], hi if su else k['linea'], X(1.4))
        im.alpha_composite(_glifo('giu', X(15), k['tit']), (X(w - 28), X(11)))
        self.metti(x, y, im)
        self.scritta(x + 12, y + 18, self.accorcia(_pezzo(c.get()), 14.5, w - 70), k['testo'], 14.5)
        self.zone.append((x, y, x + w, y + 36, nome, lambda: self.apri_lista(x, y + 38, w, c, prendi)))

    def apri_lista(self, x, y, w, c, prendi):
        import tkinter as tk
        if self.lista is not None and self.lista.winfo_exists():
            self.lista.destroy()
            self.lista = None
            return
        voci = list(c['values'] or ())
        if not voci:
            return
        t = self.lista = tk.Toplevel(self.win)
        t.withdraw()
        t.overrideredirect(True)
        t.configure(bg=self.k['tit'])
        q = tk.Listbox(t, font=self.car(15), activestyle='none', exportselection=False, height=min(10, len(voci)),
                       **dict((n, v) for n, v in self.com.items() if n != 'insertbackground'))
        q.configure(bg=self.k['fondo'])
        for v in voci:
            q.insert('end', ' ' + _pezzo(v))
        if c.get() in voci:
            q.selection_set(voci.index(c.get()))
            q.activate(voci.index(c.get()))
            q.see(voci.index(c.get()))
        q.pack(fill='both', expand=True, padx=self.x(1.5), pady=self.x(1.5))

        def via(e=None):
            if t.winfo_exists():
                t.destroy()

        def scelto(e=None):
            s = q.curselection()
            via()
            if s:
                c.set(voci[s[0]])
                prendi()

        def sotto(e):
            i = q.nearest(e.y)
            q.selection_clear(0, 'end')
            q.selection_set(i)
            q.activate(i)

        def esce(e):
            via()
            return 'break'
        q.bind('<Motion>', sotto)
        q.bind('<ButtonRelease-1>', scelto)
        q.bind('<Return>', scelto)
        q.bind('<Escape>', esce)
        q.bind('<FocusOut>', via)
        t.update_idletasks()
        a, b, alt = self.cv.winfo_rootx() + self.x(x), self.cv.winfo_rooty() + self.x(y), q.winfo_reqheight() + self.x(3)
        if b + alt > self.schermo(a, b)[3]:
            b -= alt + self.x(40)
        t.geometry('%dx%d+%d+%d' % (self.x(w), alt, a, b))
        t.deiconify()
        t.attributes('-topmost', True)
        t.lift()
        q.focus_force()

    def riga_stato(self, x, y, largo, lab, px=14.5):
        """Pallino del colore giusto e scritta."""
        k, X = self.k, self.x
        s, c = _pulita(lab.cget('text')), _PER_STATO.get(str(lab.cget('fg')).lower())
        hc = self.hc is not None
        self.metti(x, y - 6, _tondo(X(12), X(12), X(6), k['testo'] if hc else (c or '#c3cbf5')))
        self.scritta(x + 20, y, self.accorcia(s, px, largo - 20), k['testo'] if hc else (c or k['testo']), px)

    # ------------------------------------------------------------ gesti
    def sotto(self, e):
        for z in self.zone:
            if z[0] <= e.x / self.u <= z[2] and z[1] <= e.y / self.u <= z[3]:
                return z
        return None

    def passa(self, nome):
        if nome != self.su:
            self.su = nome
            self.cv.configure(cursor='hand2' if nome else '')
            self.disegna()

    def muovi(self, e):
        z = self.sotto(e)
        self.passa(z[4] if z else None)

    def clic(self, e):
        z = self.sotto(e)
        if z:
            z[5]()
            if self.win.winfo_exists():
                self.disegna()

    def centra(self):
        """Al centro della finestra di KaraDom, senza uscire dallo schermo."""
        w = self.win
        w.update_idletasks()
        r = self.parent.winfo_toplevel()
        l, a = w.winfo_reqwidth(), w.winfo_reqheight()
        if r.winfo_viewable() and r.winfo_width() > 300:
            x, y = r.winfo_rootx() + (r.winfo_width() - l) // 2, r.winfo_rooty() + (r.winfo_height() - a - 30) // 2
            x0, y0, x1, y1 = self.schermo(r.winfo_rootx() + r.winfo_width() // 2, r.winfo_rooty() + r.winfo_height() // 2)
        else:
            x0, y0, x1, y1 = self.schermo(1, 1)
            x, y = (x0 + x1 - l) // 2, (y0 + y1 - a - 30) // 2
        w.geometry('+%d+%d' % (max(x0, min(x, x1 - l - 8)), max(y0, min(y, y1 - a - 40))))
        w.deiconify()
        w.attributes('-topmost', True)
        w.lift()
        w.focus_force()

    def schermo(self, x, y):
        """L'area libera del monitor che contiene quel punto."""
        try:
            import ctypes
            from ctypes import wintypes as t

            class Info(ctypes.Structure):
                _fields_ = [('n', t.DWORD), ('m', t.RECT), ('l', t.RECT), ('f', t.DWORD)]
            u = ctypes.WinDLL('user32')
            u.MonitorFromPoint.argtypes, u.MonitorFromPoint.restype = [t.POINT, t.DWORD], ctypes.c_void_p
            u.GetMonitorInfoW.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
            i = Info(n=ctypes.sizeof(Info))
            if u.GetMonitorInfoW(u.MonitorFromPoint(t.POINT(x, y), 2), ctypes.byref(i)):
                return i.l.left, i.l.top, i.l.right, i.l.bottom
        except Exception:
            pass
        return 0, 0, self.win.winfo_screenwidth(), self.win.winfo_screenheight()

    def giu(self, e):
        z = self.sotto(e)
        if z and z[4].startswith('tira:'):
            self.tira = z[5]
            self.trascina(e)

    def trascina(self, e):
        if self.tira:
            self.tira(e.x / self.u)

    def lascia(self, e):
        if self.tira:
            self.tira = None
        else:
            self.clic(e)

    def chiudi(self):
        self.win.destroy()


import time
_ORA = {'menu': None, 'vecchio': None, 'chiuso': (None, 0)}

# tasto rapido -> disegno
_PER_TASTO = {'O': 'play', 'Q': 'sfuma', 'Z': 'stop', 'F': 'avanti', 'R': 'indietro', '+': 'su', '-': 'sotto', 'T': 'torna', 'PgUp': 'veloce', 'PgDown': 'lento',
              'Home': 'scaletta', 'P': 'playlist', 'S': 'jingle', 'Ctrl+K': 'schermo', 'W': 'lettere', 'M': 'note', 'Shift+\u2191': 'forte', 'Shift+\u2193': 'piano'}
# parola nella voce -> disegno, per quelle senza tasto rapido
_PER_NOME = (('paus', 'pausa'), ('remot', 'remote'), ('catalog', 'cerca'), ('registr', 'rec'), ('record', 'rec'), ('cliente', 'persona'), ('customer', 'persona'), ('client', 'persona'))
# tasto scritto nel menu -> tasto funzione di adesso; e voci che un tasto ce l'hanno ma non era scritto
_FUNZIONE = {'Home': 'SCA', 'S': 'SMP', 'Ctrl+K': 'KMN'}
_FUNZIONE_NOME = (('assistenza', 'ASR'), ('assistance', 'ASR'), ('remote support', 'ASR'), ('syncro', 'SYT'), ('timestamp', 'EDT'), ('remot', 'PRE'))
_SCRITTI = {'PgUp': ('Pag\u2191', 'PgUp'), 'PgDown': ('Pag\u2193', 'PgDn'), 'Shift+\u2191': ('Maiusc+\u2191', 'Shift+\u2191'), 'Shift+\u2193': ('Maiusc+\u2193', 'Shift+\u2193')}
_PRONTI = {}


def _funzioni():
    """I tasti funzione accesi in questo momento."""
    try:
        import moduli.tasti_rapidi as T
        g = T.TastiRapidiWindow._create_widgets.__globals__
        return dict((s, t) for s, t in g['_RAPIDI'].items() if s in g['_VIVI'])
    except Exception:
        return {}


def _tasto_ora(s, acc, accesi):
    """Il tasto da scrivere accanto alla voce."""
    b = s.lower()
    q = _FUNZIONE.get(acc) if acc else next((q for p, q in _FUNZIONE_NOME if p in b), None)
    if q in accesi:
        return accesi[q]
    if acc:
        return _lingua(*_SCRITTI[acc]) if acc in _SCRITTI else acc
    if b.startswith('paus'):
        return _lingua('Spazio', 'Space')
    if b.endswith((': on', ': off')):
        return 'N'
    return ''


def _gia(fai, *a):
    """Un disegno gia' fatto non si rifa'."""
    k = (fai.__name__,) + a
    if k not in _PRONTI:
        _PRONTI[k] = fai(*a)
    return _PRONTI[k]


def _scalda(root):
    """Prepara i disegni quando il programma e' fermo, cosi' il menu compare subito anche la prima volta."""
    try:
        import tkinter as tk
        m = tk.Menu(root, tearoff=0)
        for n, g in enumerate(_ESEMPIO):
            if n:
                m.add_separator()
            for s, a in g:
                m.add_command(label=s, accelerator=a)
        f = _Menu(m, _voci(m), 0, 0, False)
        f.win.update_idletasks()
        f.win.destroy()
        m.destroy()
    except Exception as e:
        print('[365] %s' % e)


_ESEMPIO = ((('Apri File', ''),), (('Play', 'O'), ('Pausa', ''), ('Fade Out', 'Q'), ('Stop', 'Z')), (('Avanti', 'F'), ('Indietro', 'R')),
            (('Pitch +', '+'), ('Pitch -', '-'), ('Reset Pitch', 'T'), ('+', 'PgUp'), ('-', 'PgDown')),
            (('Scaletta', 'Home'), ('Playlist', 'P'), ('Sampler', 'S'), ('Remote', ''), ('catalogo', ''), ('registrazioni', ''), ('cliente', '')),
            (('Monitor', 'Ctrl+K'), ('Font', 'W'), ('Melody', 'M')), (('+', 'Shift+\u2191'), ('-', 'Shift+\u2193'), ('N: ON', ''), ('N', '')), (('Impostazioni', ''), ('Chiudi', '')))


def _voci(menu):
    """Le voci divise come nel menu (a ogni riga di separazione un gruppo nuovo)."""
    gruppi, n = [[]], menu.index('end')
    for i in range(-1 if n is None else n + 1):
        tipo = menu.type(i)
        if tipo == 'separator':
            gruppi.append([])
        elif tipo == 'command':
            v = dict((c, str(menu.entrycget(i, c) or '')) for c in ('label', 'accelerator', 'state'))
            gruppi[-1].append((i, v['label'], v['accelerator'], v['state'] != 'disabled'))
        else:
            return None
    return gruppi


def _del_tasto_destro(menu):
    """I gruppi, se e' il menu del tasto destro della schermata; altrimenti niente."""
    try:
        g = _voci(menu)
        if g and len(g) == 8 and all(g) and any(v[2] == 'Ctrl+K' for v in g[5]) and any(v[2] == 'O' for v in g[1]):
            return g
    except Exception:
        pass
    return None


class _Menu(_Base):
    """Il menu del tasto destro: un riquadro per argomento."""
    COL, RIGA, ALTO = 262, 33, 640
    L = 3 * 262 + 4 * 10

    def __init__(self, menu, gruppi, px, py, vedi=True):
        root = menu.master.winfo_toplevel()
        _Base.__init__(self, None, 'KaraDom', root)
        self.menu, self.root, self.gruppi, self.punto = menu, root, gruppi, (px, py)
        self.accesi = _funzioni()
        self.prima = root.focus_get()
        self.scelta, self.righe, self.viste = None, [], {}
        w, cv = self.win, self.cv
        if vedi:
            w.overrideredirect(True)
        w.configure(bg=self.k['testo'] if self.hc is not None else '#5f7cf0')
        cv.pack_configure(padx=self.x(1.6), pady=self.x(1.6))
        cv.configure(cursor='hand2')
        for e in ('<Button-1>', '<B1-Motion>', '<ButtonRelease-1>'):
            cv.unbind(e)
        cv.bind('<ButtonRelease-1>', lambda e: self.fai(self.trova(e)))
        cv.bind('<Motion>', lambda e: self.segna(self.trova(e)))
        cv.bind('<Leave>', lambda e: self.segna(None))
        for t, f in (('<Down>', lambda e: self.passo(1)), ('<Up>', lambda e: self.passo(-1)), ('<Right>', lambda e: self.lato(1)), ('<Left>', lambda e: self.lato(-1)),
                     ('<Return>', lambda e: self.fai(self.scelta)), ('<space>', lambda e: self.fai(self.scelta))):
            w.bind(t, f)
        self.disegna()
        if vedi:
            self.mostra()

    def mostra(self):
        w = self.win
        w.update_idletasks()
        px, py = self.punto
        a, b, c, d = self.schermo(px, py)
        l, h = w.winfo_reqwidth(), w.winfo_reqheight()
        w.geometry('+%d+%d' % (max(a, min(px, c - l - 4)), max(b, min(py, d - h - 4))))
        w.deiconify()
        w.attributes('-topmost', True)
        w.lift()
        w.focus_force()
        self.premuto = self.tasto_giu()
        w.after(60, self.guardia)

    def colonne(self):
        I, g = _lingua, self.gruppi
        return (((I('Brano', 'Song'), 'brano', '#2ee6a0', g[0] + g[1] + g[2]), (I('Monitor', 'Monitor'), 'schermo', '#c99bff', g[5])),
                ((I('Tono e velocit\xe0', 'Key and speed'), 'cursori', '#ffd24a', g[3]), (I('Volume', 'Volume'), 'forte', '#ffb340', g[6])),
                ((I('Pannelli', 'Panels'), 'finestre', '#38b6ff', g[4]), (I('Programma', 'Program'), 'ruota', '#8fb0ff', g[7])))

    def disegna(self):
        self.cv.delete('all')
        self.foto.clear()
        self.righe = []
        fine = 0
        for n, col in enumerate(self.colonne()):
            y, x = 10, 10 + n * (self.COL + 10)
            for titolo, glifo, tinta, voci in col:
                y = self.riquadro(x, y, titolo, glifo, tinta, voci, n) + 10
            fine = max(fine, y)
        self.finito(fine)

    def riquadro(self, x, y, titolo, glifo, tinta, voci, n):
        k, X, cv, hc, C = self.k, self.x, self.cv, self.hc is not None, self.COL
        h = 40 + self.RIGA * len(voci) + 7
        self.metti(x, y, _gia(_tondo, X(C), X(h), X(11), k['fondo'] if hc else ('#171c63', '#0f1247'), k['linea'], X(1.2)))
        self.metti(x + 12, y + 9, _gia(_glifo, glifo, X(20), k['oro'] if hc else tinta))
        self.scritta(x + 40, y + 19, titolo, k['tit'] if hc else _misto(tinta, '#ffffff', .25), 14.5)
        cv.create_line(X(x + 10), X(y + 36), X(x + C - 10), X(y + 36), fill=k['linea'], width=X(1.2))
        y += 40
        for i, s, acc, viva in voci:
            m = y + self.RIGA / 2.0
            vero = s
            g, c, s = self.aspetto(s, acc, tinta)
            acc = _tasto_ora(vero, acc, self.accesi)
            t = k['testo'] if viva else k['spento']
            luce = _gia(_tondo, X(C - 10), X(self.RIGA - 2), X(8), self.hc.get('highlight_bg', '#1aebff') if hc else (_misto('#0f1247', tinta, .42), _misto('#0f1247', tinta, .28)), None if hc else tinta, X(1.3))
            sopra = self.immagine(luce, x + 5, y + 1)
            cv.itemconfigure(sopra, state='hidden')
            nero = self.hc.get('highlight_text', '#000000') if hc else '#ffffff'
            d1 = self.immagine(_gia(_glifo, g, X(19), k['oro'] if hc else c), x + 14, m - 9.5)
            d2 = self.immagine(_gia(_glifo, g, X(19), nero), x + 14, m - 9.5)
            cv.itemconfigure(d2, state='hidden')
            largo = self.misura(acc, 12) + 14 if acc else 0
            a = cv.create_text(X(x + 42), X(m), text=self.accorcia(s, 14.5, C - 54 - largo), fill=t, font=self.car(14.5), anchor='w')
            b = None
            if acc:
                if not hc:
                    self.metti(x + C - 10 - largo, m - 10, _gia(_tondo, X(largo), X(20), X(6), '#060825', '#4655b8', X(1)))
                b = cv.create_text(X(x + C - 10 - largo / 2.0), X(m), text=acc, fill=k['oro'], font=self.car(12), anchor='center')
            self.righe.append(dict(i=i, viva=viva, zona=(x + 4, y, x + C - 4, y + self.RIGA), col=n, luce=sopra, d=(d1, d2), testo=a, acc=b, t=t, nero=nero, s=s))
            y += self.RIGA
        return y + 7

    def immagine(self, im, x, y):
        self.metti(x, y, im)
        return self.cv.find_all()[-1]

    def aspetto(self, s, acc, tinta):
        """Disegno, colore e scritta di una voce."""
        g, b, s = None, s.lower(), _pulita(s)
        pezzi = self.gruppi
        if acc in _PER_TASTO:
            g = _PER_TASTO[acc]
        elif any(v[1].lower() == b for v in pezzi[0]):
            g = 'apri'
        elif any(v[1].lower() == b for v in pezzi[6]):
            g = 'onda' if b.endswith((': on', ': off')) else 'cursori'
        elif any(v[1].lower() == b for v in pezzi[7]):
            g = 'via' if pezzi[7][-1][1].lower() == b else 'ruota'
        else:
            g = next((d for p, d in _PER_NOME if p in b), 'punto')
        if g == 'jingle':
            s = 'Jingle'
        if g == 'ruota':
            s = _lingua('Impostazioni', 'Settings')
        c = {'stop': '#ff8080', 'rec': '#ff8080', 'via': '#ff8080'}.get(g, _misto(tinta, '#ffffff', .2))
        return g, c, s

    def trova(self, e):
        x, y = e.x / self.u, e.y / self.u
        return next((n for n, r in enumerate(self.righe) if r['viva'] and r['zona'][0] <= x < r['zona'][2] and r['zona'][1] <= y < r['zona'][3]), None)

    def segna(self, n):
        if n == self.scelta:
            return
        cv = self.cv
        for r, su in ((self.scelta, False), (n, True)):
            if r is not None:
                r = self.righe[r]
                cv.itemconfigure(r['luce'], state='normal' if su else 'hidden')
                cv.itemconfigure(r['d'][0], state='hidden' if su else 'normal')
                cv.itemconfigure(r['d'][1], state='normal' if su else 'hidden')
                cv.itemconfigure(r['testo'], fill=r['nero'] if su else r['t'])
                if r['acc'] and self.hc is not None:
                    cv.itemconfigure(r['acc'], fill=r['nero'] if su else self.k['oro'])
        self.scelta = n

    def passo(self, d):
        n = (-1 if d > 0 else 0) if self.scelta is None else self.scelta
        for _ in self.righe:
            n = (n + d) % len(self.righe)
            if self.righe[n]['viva']:
                return self.segna(n)

    def lato(self, d):
        if self.scelta is None:
            return self.passo(1)
        r = self.righe[self.scelta]
        c = (r['col'] + d) % 3
        self.segna(min((n for n, q in enumerate(self.righe) if q['col'] == c and q['viva']), key=lambda n: abs(self.righe[n]['zona'][1] - r['zona'][1]), default=self.scelta))

    def fai(self, n):
        if n is None:
            return
        r, menu = self.righe[n], self.menu
        i = r['i']
        if isinstance(i, tuple):
            menu, i = i
        self.chiudi()

        def ora():
            try:
                menu.invoke(i)
            except Exception as e:
                print('[365] %s: %s' % (r['s'], e))
        self.root.after(15, ora)

    def tasto_giu(self):
        try:
            import ctypes
            u = ctypes.windll.user32
            return bool((u.GetAsyncKeyState(1) | u.GetAsyncKeyState(2)) & 0x8000)
        except Exception:
            return False

    def guardia(self):
        """Premendo fuori, anche sul video o in un altro programma, si chiude."""
        if not self.viva():
            return
        w = self.win
        giu = self.tasto_giu()
        if giu and not self.premuto:
            x, y = w.winfo_pointerxy()
            if not (w.winfo_rootx() <= x < w.winfo_rootx() + w.winfo_width() and w.winfo_rooty() <= y < w.winfo_rooty() + w.winfo_height()):
                _ORA['chiuso'] = (self.menu, time.time())
                return self.chiudi(False)
        self.premuto = giu
        w.after(40, self.guardia)

    def chiudi(self, fuoco=True):
        if not self.viva():
            return
        # una finestra senza bordo distrutta prima d'essere disegnata fa crollare Tk
        self.win.update_idletasks()
        self.win.destroy()
        if _ORA['menu'] is self:
            _ORA['menu'] = None
        if fuoco:
            try:
                (self.prima or self.root).focus_force()
            except Exception:
                pass


# voce dei menu in alto -> (riquadro, disegno)
_IN_ALTO = (('syncro', 'testi', 'sottotitoli'), ('timestamp', 'testi', 'orologio'), ('salva brano', 'testi', 'salva'), ('save song', 'testi', 'salva'),
            ('registratore audio', 'registra', 'microfono'), ('audio recorder', 'registra', 'microfono'), ('registratore schermo', 'registra', 'schermo'), ('screen recorder', 'registra', 'schermo'),
            ('midi', 'converti', 'note'), ('cdg', 'converti', 'disco'), ('maiuscolo', 'converti', 'lettere'), ('uppercase', 'converti', 'lettere'), ('convert', 'converti', 'video'),
            ('controlla aggiorn', 'nuovo', 'cerca'), ('cerca aggiorn', 'nuovo', 'cerca'), ('check for', 'nuovo', 'cerca'), ('forza', 'nuovo', 'fulmine'), ('force', 'nuovo', 'fulmine'), ('patch', 'nuovo', 'lista'),
            ('aggiorna', 'nuovo', 'giro'), ('update', 'nuovo', 'giro'), ('tutorial', 'aiuto', 'guida'), ('guid', 'aiuto', 'guida'), ('tasti', 'aiuto', 'tastiera'), ('shortcut', 'aiuto', 'tastiera'), ('hotkey', 'aiuto', 'tastiera'),
            ('assist', 'aiuto', 'salvagente'), ('support', 'aiuto', 'manda'), ('karaokecreator', 'rete', 'bacchetta'), ('stem', 'rete', 'strati'),
            ('brani eseguiti', 'basi', 'lista'), ('played', 'basi', 'lista'), ('performed', 'basi', 'lista'), ('carica basi', 'basi', 'nuvola'), ('load', 'basi', 'nuvola'), ('upload', 'basi', 'nuvola'), ('dischi', 'basi', 'disco'), ('drives', 'basi', 'disco'),
            ('opzioni', 'programma', 'ruota'), ('options', 'programma', 'ruota'), ('impostazioni', 'programma', 'ruota'), ('settings', 'programma', 'ruota'), ('offset', 'programma', 'schermo'), ('debug', 'programma', 'insetto'),
            ('spegni', 'programma', 'spento'), ('shut', 'programma', 'spento'), ('riavvia', 'programma', 'giro'), ('restart', 'programma', 'giro'), ('info', 'informa', 'info'))
_QUADRI = {'testi': ('Testi', 'Lyrics', 'sottotitoli', '#2ee6a0', 0), 'programma': ('Programma', 'Program', 'ruota', '#8fb0ff', 0), 'registra': ('Registratori', 'Recorders', 'rec', '#ff8080', 1),
           'converti': ('Convertitori', 'Converters', 'giro', '#ffb340', 1), 'aiuto': ('Guida e assistenza', 'Help and support', 'salvagente', '#38b6ff', 0), 'rete': ('Servizi online', 'Online services', 'mondo', '#ffd24a', 0),
           'nuovo': ('Aggiornamenti', 'Updates', 'sotto2', '#2ee6a0', 1), 'basi': ('Archivio', 'Archive', 'lista', '#c99bff', 1), 'informa': ('Informazioni', 'About', 'info', '#38b6ff', 0), 'altro': ('Altro', 'Other', 'punto', '#8fb0ff', 1)}


def _tutte(menu, dentro=False):
    """Tutte le voci, comprese quelle dei sottomenu."""
    r, n = [], menu.index('end')
    for i in range(-1 if n is None else n + 1):
        tipo = menu.type(i)
        if tipo == 'cascade':
            if str(menu.entrycget(i, 'state')) != 'disabled':
                sotto = menu.nametowidget(menu.entrycget(i, 'menu'))
                r += [v[:4] + (v[4] or str(menu.entrycget(i, 'label')),) for v in _tutte(sotto, True)]
        elif tipo not in ('separator', 'tearoff'):
            s = str(menu.entrycget(i, 'label'))
            if tipo in ('checkbutton', 'radiobutton'):
                su = str(menu.getvar(str(menu.entrycget(i, 'variable')))) == str(menu.entrycget(i, 'onvalue' if tipo == 'checkbutton' else 'value'))
                s = ('\u2713 ' if su else '') + s
            r.append(((menu, i), s, str(menu.entrycget(i, 'accelerator') or ''), str(menu.entrycget(i, 'state')) != 'disabled', ''))
    return r


class _Tendina(_Menu):
    """Strumenti, Extra e About: riquadri aperti, niente menu dentro i menu."""

    def __init__(self, menu, x, y, vedi=True):
        self.fatte = self.dividi(_tutte(menu))
        self.L = len(self.fatte) * (self.COL + 10) + 10
        _Menu.__init__(self, menu, None, int(x), int(y) + 2, vedi)

    def dividi(self, voci):
        q = {}
        for i, s, acc, viva, da in voci:
            q.setdefault(self.dove(s)[0], []).append((i, s, acc, viva))
        col = [[], []]
        for nome, (it, en, glifo, tinta, n) in _QUADRI.items():
            if nome in q:
                col[n].append((_lingua(it, en), glifo, tinta, q[nome]))
        return [c for c in col if c]

    def dove(self, s):
        b = s.lower()
        return next(((q, g) for p, q, g in _IN_ALTO if p in b), ('altro', 'punto'))

    def colonne(self):
        return self.fatte

    def aspetto(self, s, acc, tinta):
        g = self.dove(s)[1]
        return g, {'spento': '#ff8080'}.get(g, _misto(tinta, '#ffffff', .2)), s if s.startswith('\u2713') else _pulita(s)


def _in_alto(menu, x, y, padre=None, sinistra=None):
    """Prende il posto del pannello di prima."""
    m, quando = _ORA['chiuso']
    _ORA['chiuso'] = (None, 0)
    if m is menu and time.time() - quando < .5:
        return          # lo stesso tasto che lo apre lo chiude
    c = _ORA['menu']
    if c is not None:
        c.chiudi()
    _ORA['menu'] = _Tendina(menu, x, y)


def _aggancia():
    """Il menu in alto passa dalla 338: le si cambia solo il pannello."""
    import tkinter as tk
    fatto = False
    for f in list(vars(tk.Menu).values()):
        g = getattr(f, '__globals__', None)
        if getattr(f, '_p338', False) and g is not None and '_Pannello' in g:
            g['_Pannello'] = _in_alto
            fatto = True
    return fatto


def _apri(menu, gruppi, x, y):
    c = _ORA['menu']
    if c is not None:
        c.chiudi()
    # il menu di prima non serve piu': ne nasce uno nuovo ogni volta
    v, _ORA['vecchio'] = _ORA['vecchio'], menu
    if v is not None and v is not menu:
        try:
            v.destroy()
        except Exception:
            pass
    _ORA['menu'] = _Menu(menu, gruppi, int(x), int(y))


def apply():
    if _spenta() or not _versione_5312():
        return False
    import tkinter as tk
    M = tk.Menu
    if getattr(M, '_ver365', None) == _VER:
        return True
    if not getattr(M.tk_popup, '_p365', False):
        M._o365_popup = M.tk_popup
    vera = M._o365_popup

    def tk_popup(self, x, y, entry=''):
        g = _del_tasto_destro(self)
        if g:
            try:
                return _apri(self, g, x, y)
            except Exception as e:
                print('[365] %s' % e)
        return vera(self, x, y, entry)
    tk_popup._p365 = True
    M.tk_popup = tk_popup
    if not _aggancia():
        print('[365] menu in alto non trovati')
    M._ver365 = _VER
    r = getattr(tk, '_default_root', None)
    if r is not None:
        try:
            r.after(4000, lambda: _scalda(r))
        except Exception:
            pass
    print('[365] menu del tasto destro')
    return True


def revert():
    pass


_GLIFI = {
    'play': 'iVBORw0KGgoAAAANSUhEUgAAAFEAAABgCAAAAABAwsHiAAACvklEQVR42s2Zv0tWcRjFn/feN8pAyIKgaGgoKCiwQaihCISCCCKHGlpqCSIICWpJo6UaamhyaWlpSSiHClwaWhwqMYiQkBoEhUAQNDTv8/1+Gnyt/PH63vfeM3j+gMPzwLn3e55zzFJr6x2e9YmXZ8yqFSuP1Dq+sog37WapgPLwNFmAGCK/H7ZakpQlbBkhq83oMHq+/Oo3cJYQM+jfV3b1TzHwDyEwfXuTpWXGnGU5HD52lhqTlYgOT3dZJZExQohMXrXCq7MWHN51FF19TUaikz3aVkyc1IHD2IVC4qzHSMzg1YECq1MfITBzZ7OliYwRHEZOm1V1jMQMnu1pbnUaIAR+Xm9KnDSEw/tjTYzZmJHo+JPtucVJHjj8uJRXnJCX8/WhfKvnZCQ4v+615BEnueHw5WwOceZnJDo839twdZpBCEx1Jw3ESXNwGDq+/upNMhKd2LdzPXHSNEJk/PI64qQAHAbrO5oijERn/n49R0MxrONoCjISM3ixpqOhMOo5GkrA4UPnKnGWYVx0NLtXOBrKIUQmVjgaymKVoynNSHQW/nc0COAwdvGvOBWMxAwGDtZWR4PgzPRssVTHuOhoTlkiZCRm0GupkBHcuWYVTIhoc+1aRgtpn5gR+y5mNFtITI2qibceF88YK4N69UhnDCS3xsRf4V3lV+jwWfmnCM5MT4vubyb/46pfhegsPG4Tvlzq11XtAOQupZYNVTeq24sZ9O8XOlKH0S6ha47O/AOls3cYPCK8PkJk/IrwQooO0ivOYeiE8NIMganuVHcNyy/2pVShUaDSVPKxVZh8qNMZdYIkT7nUSVwtLaxWNmqiqU5dg2uT4ZjBgDK9Vifs8hZA3VSo25TSjY++lRqWN2c35e1e6+iyBrJLUL4encNrLemCpCVN7OS32oxvRU1uajt6h2d9cuCcpm3+A/j3MTVOYas1AAAAAElFTkSuQmCC',
    'sfuma': 'iVBORw0KGgoAAAANSUhEUgAAAFkAAABgCAAAAABTFYEWAAADxklEQVR42rWaT2hcVRTGv3PunXRkcGEstNRZRGvVbKQYBcWKuKliS6RYs1BE7KYgBREUuxCp+AfUlWCRuoiItRCKWDRICeJGRRf+w6IFNTWFIEYxtEoak3n3fC6exZl0Oolvzn2bB2/x482557xzzvcNUPmKGHr7zMLkMBSulyjuPE2Sp68Q8QQHYD9ZkEt8CcERHHHZUVoiWdiHjmQJuPE7towkC37kR1bg4XNskd7kgIGDZKI7OeKqj1kYvcmi2Dl3PhKe5AA8TRZ0J0esf5cp0ZssATf/0B4JL7ICexdXgj3IEfVD/yWbIznims/bks2NrIpdv18QCQdyAJ7tTDYncsTGSSajN1kCbp3uGok+yQHYt9Q9Ev2RIxrjXZJtdXJcLRLF8FsjSbVSYfUCoxj7dKQIUunHAsDK7kuWj6kv7EeKFcMIqCSufFkCEDQmdiQNVVMVIaHerLc/tJMUApru2NGqVS+CkLY8dlezE3B89zkhBA2Tfgr3gTMrEskStyEAEfddtEDWkHXp3sMotOMIJWHAof80D9HiBW2UDlPJo5eb51jWRt5JyQJGHPKdUUUFZXXEuu9UzQRAbfUv0v8G1++5bubYWTVnsrJ5bASY3nVCzXnH4Ksjy0Vr83sbqK5ksU3brRZrraFxiriSccmAAqgVdz9UqVlcPBYye4oEoHzuUnMl69IBIQC15v10PcEUjhwMCQC4R31zw/SJaTUgyA1bnbNOF18WAkhxu/POnOTofCAAbHMmU+Y/gwGCq9X7qyzfgoBiozcZnCvvDXfyGqevKiW+obwveJON10MAw6/eSg0Hb4ECxE/O5MDdg0kA4BNfsti6xykAQjHlS1Z7ZospkPjVN67kkMaeTAoAMm6+3Wrd8xABTGeP+HYrNq+EADB56i/fboXFZQPQih+8GZy71S9T2ipatZk9Qjpn3b4vB2JtenROzHdGMpm9bTTL9AXK4sT5iVH/dkaHGMUAQGdoruhUFOUqopNCZLn0lT805SHP7pVQWOd70xw2DA3vPHg2qnRmvC47kFM4fNNrP7c6t5jjX/97vtaPDJfCj4903+iJhT7PoIvOIKXq0ZjsJv6tbe9WAJZEO68yE4mF0ReDZEkdEYzN99YLqmpfEjH8Rc+I9IxGr2It4snb3wiwHBHJpgRmVC8zKq45VeKMyjaAiGuzqPGlg/B6Fgcho+uR0anJ6C7ldMRKF++3HC4egIjNWZzHnG5pRoe3dKW/z+FKdzrpacqV3O7+H/CWQMt/LBhPDIq3zhwxNPHn8vub0B38D2ZGY6TDZfbcAAAAAElFTkSuQmCC',
    'stop': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAAAAADH8yjkAAAA50lEQVR42u3arQ0CQRAF4Dc7FkEASQVgaARyIaEALA7qoIfrAAGFoCAnTuL4yRWwu4MAQQE7ijcFvC87I/cJoGm0nk/7ASUnd5dT/dAEQLFszWXaJRRQbM1iyqXTc4pmWyhQWUw+L0jRKsjwPLay6/85hNxmulm55UOsf9f9GOIFwNCT58AcAXlJclvQ9wwG3wkgQIAAAQIECBAgQIAAAQIECBAgQIAAAQIECBAgQIAAgX8Esm9+Dh0cP3wNXWjME7AmHMRzQ3Jwrz24Fzeg2PlVT3afcotreUY+9Z/FpHj953qsH5rwBqswT8CzBa5zAAAAAElFTkSuQmCC',
    'avanti': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAAA+CAAAAADxd0FjAAAC8UlEQVR42rWYTYiOURTHz/M8b0I+kixMiRVSipAVCyQhiYWdKRRCiNmxkY8VNRFm5SsLk83MyEIWktmwMTNsLMyIyUwZGWVknnPvz+I1887H83Gv6f7X5/R7z/ucc++5f5FY1t3/pEMd52ZLEkmxYokPvxo0fa3bRCripkQafgPAu50iSWFsJHXPq7H2zkKJYzfCGVALVuFeXWFWFM/tIDVgjaXvgGMRa1I11V9lDL31RVmJ3OBPNRaFtuUSORTxCIVaVsvS3KxI6n4ZOxJrlcEzcflnk692NAes8uNULJXMrIrswdRiUXi1vuyziYxNqWa9WJOdVZFjNh0ba1OGL80sK4IJssqfCzOysipygnTSz+ncWlIEk6TwdlNGVgYAm8LtBZLEPgBsCtfnSRyVA8AYevYV9R5ZMpaPeydmZQNAoXlJfseSrRQeLho/dnkAjOHbUcnpvTwAxtB3cFwRuQBQeLYy52OTK4WnKyRKHABYZejctMyOzQdglZ8NtbErAoDC6w1ZRVAkhfbRYS0GYFPM1TmTiygEYJX0yqxqVgkAjOXDrkkdS4kUuqrDWgqAFO5OPPLLANgUmhZIHDsAMIbe/eOLoFz/hnW6AwAUWpeNHTtclMKjxRKddABglR+no9rYOQEwysAxOeQCAIWXa0c7FkcpPG4cc/uVFDF8ceSicAVgFXcpdGypFuGTZd1jbQo350viBfCTsXRvlyRCgkkrsrslJEBMMrA6KEBM0hgWgHSHBYgMxxJYFQn7F30JW4GN2gK36fdVISvQRA58DgewVHp2tCTBDjuFW36HXejjOvCFY5SB4wGvzBSaA176gdcW78Wr3m/xCrw6hl5+fdf3a37ru+8D5M1GvwdI4CeUMfSHfAQGfsYGfoiHthIU3m72MEOa/MwQXzunq8zOmaIhdbnUkJqSpdbuYKkFNwX/39Z84mZrylkfY7Zz1JjtdzVma9byey9ruc7ZWo5l3YNPOtR5fk5hO4+Y40fa/czxv3/fTmshjugVAAAAAElFTkSuQmCC',
    'indietro': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAAA+CAAAAADxd0FjAAADJUlEQVR42r2YS0hWQRiG35k5SEkZKS4UpNpUFLWoxCJqUSERUUSLloEFXUxKxJ1totsqKBflqrKCkhal0SJaVGgbF6kVgWAlGSkUaJSh5/K2OKf8L3Muo55/1jPnec783/nnmxdINCxgd+eoO9F9TELGzBUKi1v6J53h9urYucGQEhU3PZIkn1dCRE5WwN53/tw/zVAJ9etG6bke6drsXyJFpEvlbdLxSM8hm5LoC6zuIh1filNsjdCygMNf6br+XNexNyB+Q2XTBJ1gg0jP/VURtklSYOXjGRfS4f2Y5yugpjtzCenyACytiwV5ZjzDhfS8b3H6xRemaWcsIW2vXgtQwMYX2S4k3Rj92oG8JTYbNAChsPDcVJa+PyJ+XIXyG8zRDwMoYEdfnkskwAIOff5fD9EAIbG0VeMSAZACyzu0RhqABRz8SM8lkwKEBZz4rtPXAKRE1T3SJhMDFLDumV4/H2ABR0ZDXPQAoVDUMqmpBx1ACax5GuqiBShgW2/UkgyAsCCbf4a7aABCoeSKq6+HPIACanoi9fMAFrBvMKwecgBCYdElO1o/ByAlKm+F10M2QAG1b+P0swHZf7XRAClR3sbIrcwFSIFVnQmMaLMBC8I+81CAsCAax2M31AecFlj2IHYrswAK2PQqiT5Jm0dR/4OOy8QAoVB8fjqRPkmHVx8mdAkACtjVb7CETOriAxTKrieqh5mD0MQFCns+xXxacxoC+x/BsZDaEFVvylyV3vMhm9J9PsTQiphec66AqSKkOiRSHnIkqjeaD0CX8FIFiKq+0nTL9EsdlJMiQKkPvVtLydRKVVEN3i2pFq5IjqBnVnvp/l0rgEINtWOLlfAlXHltZK1wjV/C6Mg8ZXZkzubQ7zA79NNvWwrQeBWgdZxF83vZrPmdRfu++bVZ++6v2p7iBaQAVyj/JdYbXQLHjC6BwTX2ZIrX2PQv4gWIEoIwpM0gDNlpGIYg7GOdtzgnuJlcNAmkXpoFUvq7dmSk1mgWqelDwd/zGQoGseaT9GLNf8HsWHrBbLDKKFp+bxYtZ4TjPcfjw3GpUHJ2YNIZvlMNib/W8aK9A9ut5gAAAABJRU5ErkJggg==',
    'su': 'iVBORw0KGgoAAAANSUhEUgAAAFAAAABgCAAAAACvAKrcAAABmElEQVR42u3WPU7DMBQH8PecVB0q0UMAVZmArqgniHolJm7CFapeAKTODNygYoIhKP1ImuTPQFG/EtuJ34Lk/+TB+un52bJNZE5Io1mSzEYUkkhCimIAiCMZsUOTDDmQI5tQR8RLywIACqQC4t6TEQ89CfHYcxdPPVfx3HMTqzwXsdprL9Z5bcV6r52o89qIeq+5aPKaimavmWjjNRHtPHvR1rMV7T07sYlnIzbzzGJTzyQ29/RiG08ntvPqxbZendjeqxZdvCrRzTsXXb1T0d07FiW8QzEU8XZiKOftxUjIAwqkEfH9S69UMp9xKtVyHDwPi0DIIy66l7zuMskFqSLZcDC+yozo3xpgmpgHr3TzAcF83jFdPz30DAVe/JaIb0OJ6/njO6uSetqXkNF/64MJHN/GrCXzhFRYKlqaOrNT8JUYZioqQypJf24Y+2uJ9RVSSRSaNw84GBk3WvocetCDHvSgBz3oQQ960IMe9KAH/weYbUBEhE0mAiJYzXlLtOX5KoDIIniwAIDFgJVUW4bTJJkOrRr+A4qVbVaAANzOAAAAAElFTkSuQmCC',
    'sotto': 'iVBORw0KGgoAAAANSUhEUgAAAFAAAABgCAAAAACvAKrcAAABm0lEQVR42u3Yz07CQBAG8G/KggQSNfEVlMBNw9H4BA1v5NFH8cyFhBcQn8IryhlDY0rpjgdE+dN2d7uTeNnvtEmbX6bTzaZTwJwI/clqNekjgkgi6s2Zmec9khEbGHPKnPIYDQmP0Flozaz1ogOy6I85rTYBALVbVg0XTgADGMAABjCAAQxgAAMYwAAG8N9BBRhGTPq7TmSYRhlQiKANN2W7ZcZsel6tIo1us7JCvvipi64UVYpZgohw83TfNYzg51uRPw0FJq+Pbxh8sGDeB43n23Vk/kvw2/PqZJfX9HVGgpuGU/mNPaNcTstpRncvXS1Vpo6SByBOdS7zinOdxoDCSEjMdTqCkhN3npSY63SE5u7E8Rf3PQnx0PMXjz1f8dTzE4s8H7HYqy+WeXXFcq+eWOXVEas9d9HkuYpmz0208VxEO89etPVsRXvPTnTxbEQ3zyy6eibR3asW63hVYj2vXKzrlYn1vWLRxysS/bxT0dc7Fv29Q1HC2xdlPEBhtOYN84bXIh6gEC+ZmZfx9ntSQhxOk2Q6tPK+ATw6YLFpgCX5AAAAAElFTkSuQmCC',
    'torna': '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',
    'veloce': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAAAAADH8yjkAAADOUlEQVR42rWYy04UQRSGzzndMwNGE1bujIatL+DGmEx4DhfGhRJGfQIT1/oKyGW43wYEwkoS4o43YENcGlewQAinp38XM2GA6UtVV1Wth++v8/1VSVNE5iui5uHFxWGTIgqyYppUANBJisPwW0gTIEnRCpEQUwtJCgBpEiIhpha6KQAAadd/QkxT/f33Z5jym3CX7z9h4P9WgkdLt/3fJHjs4b4f35ay+f4Shv377SHLv88e8vz4slTMd0/I9++nhyL/Pnoo8+NqyYxfPaHcv1sPJv5dejD1U9WSHd8+wdx/tR5s/FfpwdaPraVqfPMEe/92PVTxb9NDVT+mltz45QnV/Zv14OLfpAdXP2WW/PDzE9z9F/fgw39RD7785Fnyyx9O8Oc/uwef/rN68O3nvqUw/EFCTB+C8Ac9vA/EB9IE74hfHRJzmMcNAqgZtZ+lEohPnEbjfNkItX8iIlwJKOySY9ZwdOVjfvHzQRfl3xpZKyntIPrXJJo4QbB1MkEs6ejLx8UWgS/juH8UwKefhdPCv/z761KIDA7pN+0O766rXw0qJiZiKTqozN3vr5H1C/D8mwhF/SEtP6MsNI3rbMPXmCZxvEUsNAPN61Ax45jAQrP5fEAx65QgJfx+glTfP88V8wHFXOUZWHi+jA8o5rlagjAtlPMBRZtYqvjntgkfULTZvgcWWTDjA9doi60lYVk05QOKRbGzJMxLefc3e4YltkkQliXz/fdmWLKYgTlatuMDiuXI9OtEOFqx5QOKlchsBmFZtecDilUjS8JRJT6gWDWYQTheq8YHFGtxWQ/C8UZVPqBYj4tnEI4c+IBivdCScLxhc7+ybtxGwQzCtU2X/fdm2KzlJQjXtlz5gGIrJ0HIBz8/QajecfM/6KFTH/6cE6pv+9h/b4btoQTh+g9ffECxU79rScgnv5dwewahhlc+oNhpDBKEGrt++YBi9yZBqLHvmw8o9voJQo09//xBgtDIfgg+oNgfISEePQjDBxQHo0xxJxQfUHTi6NNHrQX7J1yfn/PpUwr2VkEp/WaNKeRK5CwN+FqB9EzWJAmWgERWaewIAdfRWHS19ejJwzBPRvgz9/b8Pzb+m4o9oe8lAAAAAElFTkSuQmCC',
    'lento': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAAAAADH8yjkAAADP0lEQVR42rWaPU8UURSG33Pu7C6YSIiNPb/CRBMSYmGsbbWwgwC/whIbeuT7MwtLFgiVRAorLWhNLAwmNCRWhsQ9M3MsQFnY+bh35t6pl/e593lnlnsmC4zMX6Qa5Eov5keA0VMNeJ2OmvevhAlhLo3HHtLlIwqVD6j+IokQ8or5Z5qGi0/Tc2NexCbc+qN3iPZVQt1Dop0INHwciiB6PExgDB2FIYgeDYEBRuswBEH0sAUGAEYrwB5Ej27yAUbrwDdB9OB/PsBodf0SRLt9+QCj6ZUg2m325wNMPgmi3Sbx3WeO0fT2xInu31v/DaGjPR/5Pe1k5AOMRsfHHkT3Gln5AFNjrz5BdK9BnP3dx2js1iWI7ubmA0yNdr0eetqO8vMBJtOuswfRtinKB5iiGgQpWf8NYacqQXSnNB9gMtvVCKLbpjwfYOJKBNFttskHmMyWO0F0y9jlA0Rm05UgumnsT3BMvOFGEN1g2/VfE8iJ0NMNcskHmHjdniC6zm75ABGv2RJE19j9BM1Mq3YE0VVidj9XMsFqD6JrIK5yciWmlXKC6ApVnWCIabmMILpM1SckZiwVE0SXwFz9fE8lBNEl1JvwiLGYTxBdRN0JkhgLef9Fe7pQnk9AcUlEyYc3mvUJpZW3RrVoyEwVgEVFc5IMrj+RufK/NIg4HX72uPhe0rPzsYE9KP84e03FE+rl598MPP8W7k3C95egJx8flE/K2cN6XHqHmD9P6dO4NALOyad0NRTuVQWgCYeMB9DjL5SEi0/oK42fINj7HFVMAJMah3qlFuskEGE2ECGNdRYREGEmCCGNdfr6AYowHYBwm39tKfFMSBOduf0C8G8pjfvz/RP6/fwj+OxhMN9vD3f9+7d0379vQpYfnz3k5/vpIdu/P0t5/n0Rivz46KE8v14Pxf7rWyrzX5dg46dOD/b51Xqw81/dkq3/qgQXP1V6cM9368HNv7slV/+uhCp+XHqonm/XQzX/9paq+rcl1PFj00P9/OIe6vkvt1TXfxnBh5+iHvzlZ/fgx3++JV/+8wg+/WT14D//bg9+/Q9a8u2/n5DGqnEaJh+IMCWqqjKFQL8mMZg4ubo6mYDLLz3+An+t8PGmIewZAAAAAElFTkSuQmCC',
    'scaletta': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAAAAADH8yjkAAAEiElEQVR42u1aQWgcVRj+/vcmu202XVOtJMVcpDQpuXlQaKIeNCkIFUkEWy149hq8eLA9WG+F3LR6EOl6SMT2IAhSLAjVWlLUW6lZLATaQxVx2birZGfe/3uYze7M7Ox23HkPPOTdlp1537z//773vv+fAQhYWNvyxfJoba0tAAQQypfE0bhUBkEduCkmYPuzc2Dk5gEFVGTH1Qp2pAJ68ZrRcDWMXtAXZkU5AxA1SvemhNwB0H3yPbgcPgncjn7xF1vA6QEypMCwkvy0EBlFaGAMrJyEyIimb16dmTldVWyFSfERsMjVRQDAxCab/GqOAxgWuXoCIE1UxJIElgHM7vQAQDTZFLYKYGTjhd3pAcJ4zQKAFyXPnRN1Rcb0TVc2XvbXAb1bL7T63phVF4nrugCimzfI73+fQtPPMP9IKa4fL0UU2qTNXz33fTMDQOnZ96ZjCBEJyEsoEmlKSbLhzYmsyorrJwrAtx4BADxf6gEIZBlFyjSKWI7qJ0pTltunDh9euvbPwdBudAFYGpOU8VwimmxE6B1jEc+uNzCGGrs6DxTz2Jgxvc9KpjQnhWwhKshcyVDfzY6ZpTaeDFGOJHs9OkzVq+Lp62dvZKLp/PkYTbMe+YqnP88vtMEIKOXbKh5OBxnmjPwvrohs2hbnvmgPYA/gfw5Q2EcAQPsKTgDIjB6XAlFBjo8aGmBj+1m5weY3svcnzK/J6IQT16XVB6yq577Dc3H7MawvSq3RWPUUIDZ8UWKZsaVa8UWJszlel1jxRfGzn2OOyYov6kSNodvFmhOhGdLa3972tUfGvi8SCWT70+WZxw4dW/qkLiZ3kpM0FVFrZ++2fzx5/gy3Q8+qOpwvSgAI67dXoSECIhisrBpFuYSGZHxW4HX+Vx5WOpQbcqtAYv7LGIkkiEaw1iU1ZxqD6mTm5hFSbTaHa6CpOueqZVWcoF/fDRsUSkQDAOv7V8hY1MG34ZMTF/e3p6UvQRYBQoVoWbx95zUoACy/+FpsdVt8uYyCIk8X7on8tj8sQw7VczUU4labXznZYgnM+1Mtbra7kWKzX8T89zszjz5TkcCX09AAFI62cq0gITQWadVE2JcPoQFA08l8XaOeIjAQkSCQH4vhXq3xkfg2AUSYhU19OlyAosk/8wnNS6tjjPdW1QsAQAUXDnaa50P1i9KOTF8+aJdWHs7k3exSbIvRP80HLAC0OXarRGTZF4k0nq5qA4DUyA9PtQNk0Rf58nonQB/vMsiiL4om4M0OQ+35oq4CFGb/CoxtXyS0/caOFgAk5S/GYKEH3y8Bilabf9QaEjoXWyEKOgkA6PHy+PgTpzbF2PNFRv88Fyogcvn1o6Js+SKjX/6q2zQlACjsLF8x2pLQhJpHfk/sOISJX0tCNlrLjvpFKt5bnE966KhXzsaiQTRN40reFy3xza6HK0lO5H7NleRKj1fO/R4tyZXcW0XKeZC/EfiwN4F7/aI4QOB2/kA9gMMsCB6oDbA7AMaGuug2RBeBz9x+uOH+0xNCueJqBZVyWIVhcd3+5z/+1voiQPgXWoM3oCEpJBMAAAAASUVORK5CYII=',
    'playlist': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABLCAAAAACqmN0RAAAE40lEQVR42u1ZW4hVZRT+/suMl7xNGTopDpEQNt1MzBRNZSZGKdAHLeehHoxuoPQQWS9RDz0ZZUj1EBSEFWSEUkhkYw6pIfigBk6RqagxaMd0FGfU2f+/vh5m732Oc66z5z8PQevhcPbm7LX2Wutba33rPzBYve+qMJhIbnsrNArkNYaW3PJCC6soPqh6iZibrlSi32y7QwxCitLRxNwBK/Glvl+F1Q9AcwGYXgRXDwANBdZOiYRWT9WDfA70SpfPSBDxWl7MpTFS5vN1IENmANj4gfH5pJs3/woKU390LQoSqxQx6e4xAT3oO0Z9U1rDw/QmhQqA0kExFDSj/8t/QUJ1Ca0BSv3wE0PfWF0fD7TMWjH70sFDVwGtJXwhGGzoI8kz2zpnAIA1KrD+58goijzJy7tfeUCXDtYocDL1knck6Z0jKb9u6ZgCQIWyYbGGLuUULiLJ3u3r7wSgFSygTJakKJ9/qjmfVmVAim5eu/baod27jkABmf3QqQcbGQ0nR86RdF82wWqZ/vQjt4wQrkT/wW3ndHm6oAwoNJ2zVgBtvdlGY2977EMpD2IZ5Nv23h0ToyxRkuad83/XVSiPlWews5z1ajLIL4Y6RKEH4oYRdaeXMeNMtlw81qui2CtxBW5xQE/MTLvUhLFFuf/76/PaargYw079ZHO3Z7RAXugv4oznn2xa2NHWagFPBWnofwMfcjBbDm7wHdibc+DZYwCYua92XSFJXuiAmvrzHJ+pks0fiy6CAKzbuNVZABDd06q0cgBmLG6fc+2XT85ooGVPNg/2tBTVgeexoRUkbXMaVp9uWzZ//IgreeBQN8pVASnQCoQWgRUt3d0Zx1ilOkw+LASZ5g+91NjMAV9P2qJRZ7Gj2VcVQAUrdTGglY9D6+rhgdIeEx58aPZtjdd6T3RJPTJ3z9bTSckNnKUUFloIIjT5/eukREOS3/8CGTCY10NG6RmKSFgDBu1XGJU6YgpjQGNRf55ohTegVXNvGf0lDYy4khU/anZmZJVcrdkVbi7Gr1jt0uIRqfq0haqh2eXPNojXmWr0RgPwFf2xinh4XoWBQyUnu/uS3q/lviX5owJzcn9u5tLpUjnOzd9VnY5n1iW5stiUkCzxftM4ALe+R18JRU2H6aPK4sjkhMZgRwIhzxcAYw2wOX+rhIEtNdAWJ+emKAVAQR+N39dxLxoUAG0ajsf3SsL0KaneUI1MezRmmOOmxukivlIkAFHRtyjfT+00XROLa0l+PzbdzM4me406XUA3ijzor4V1KdWXID8/XibpBHqT03s3iuCo9ylXAw1yB+IoXO+L35J4TGJlbE/DdrEY73MHOOgqSzTId2MUaXTFkBE/MBeNxphGrE5wGvHjEiPy8X+q08RPbRwOi80SJZg8NQ8A0HE5GQiOzxcZUMa3rF8wvlI/kRPf7Mr3jLaupHCprn/2Y27mE51Imgdd6/FivqdrSnL6Zcyfki/cuKbTctlTrM2A2kBVFF3wVjbCSq+Tzu0JYWqdesNxzVH/OzDutzLzJuIPIYiiwZKiVXIoYNJ3V5ATWIOXS41877kKJhCdfYsyPEqOfHY0RHe4D76AFpH0jpfXBNMPGCw9QorzQlK8I7m3FSEP2Q3GvHS4wIH9nSinP+Oabzwal3csbGlqvJE7deD7/VCqzEj4F973PkKoWH7DAAAAAElFTkSuQmCC',
    'jingle': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAAAAADH8yjkAAAC50lEQVR42u1aQUsbQRT+5m0VWi9iFtpD0+itBcUWWkgPVWivKja/oNFfoOJPUc96VGgPCp4sGA8KLbSeaq0Sq5H2EhFRipudeT2sW60xOy+BeJp3eoT55puZzLx5b/YD4MGfLJQ117Tz4vwgQLhiBAzOF89rY3S5MOnDAwAPuR222mJX1DoyD12LdsyPHDzAwxhzqE1SS6M1H3RfzoHQXWJtw4TMY/CAYQ61fTQB76ZIRf0r8nc5sGN0yMNAat8I+mcOeCZeJA8zkv6ZtdnvwASL+mejT9PRIhHSp8nLc8nAE5RjiExx2+uY4E0bKxmK3955LGwK5t7Y7WXpqNQTaoeUQaVir0MMQTsRxEZVjgBTR9vGzBE4AkfgCByBI3AEjsARXBBU5G2DKsduFfoNlma/pdgriSH4RZ/YCOeq1qOxMNaVcGUNf8YAh7JawhTbokRc4V5RVhVxyAOgZVk5FHD+soTKSzHLBJU55Iq1INIBz11N3+c4sM7BVPgwo0Do2WYOK4mmmWdb6F/ZoahlllknY0Lm7R4QQPCnT2yj2RrF1UpIAaNbNszJtA+CAsigs+9ZR+2NERxsrP5R/21nBb7bn0231t4/R18Ke6BohyrPvuE86w83YBTieZNKLuvYVB8tRRaM9IA5a7bdyp/c7G1KBpn+p6mEg7a/UbjhoPVlHyUctPLX1Z/RQSP4U/ZQMXI9VIzYQ8WUH4Wi5gW77z0gqEypeeG6lFF1XDjvGrtwmn1lUl6YIRB3vorf7Po6WXjrc55eyDOEbDyDl/JM5Dndl7/ZpWPvofzN7gG1ysNKa5UjwLjs2hE4AkfgCByBI3AEjuC2COoox02VI8DQsfzNrhx7R/I3u2Pakn/d3ozdTSX94s7f6L20rTr7GK2NwcqZko7qQx2yh+nGZA9y4YbfmHDDw7hIelJqRHoyHolbJOKZpevimSU7ZieHC3mOP7mWJP8J9haGquU/Qwt7QZL8Zy2S//wFGpO6da0Nc9gAAAAASUVORK5CYII=',
    'schermo': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABZCAAAAADkhn6BAAAB2UlEQVR42u2Zv0odQRTGv3Pmmmxl0GjIPyNWpkkgjSK3ThGfINzCF7HyAexthQTiE6QIQmpRUlgYwdtcULlCEr02YXfvfBZLEtLswjqnkfOVs8P32zNn5swwIwA04sX7dy8fTiCVih/fP38aQCMAQJFtDJlcw40MWvkv7JHlOKZ0j+OS3FuAAor5PvOYPoKYsz8PhWb7zGminPuZBq73inTZ/U+heF5+lWeHD6pcGCji6pX2psz8oZjq6SphKK7K+WOKnb+cSz5hGQEKMR0hwC7BDnCAAxzgAAc4wAEOcIADHOAABzjAAQ5wwB0FjG39S/0Fw2tB4lJPaAngie5aXmxSdmXxWwYxG6Hfb/R4W0qzDMv2MXRmwNLmgaLkYEYRsDxiYeFfcLSEAAR0TxmL1I9EReRpFwEAAuZ2qtZkIknuzFX+gALdraPrlBFcH211qzokFSEiPJ3spJs+o7MxFPFfSwipp+gfx79rTCRxkcBdUdPAiNb3YKT1hqe3iUDj5NtHdV148WWk8Rb/v9JvWlL9lfoYpPbb9OGTplreOXv9s+2u28Fa81NzzjV0WqdoNjYuP4mzrecAcaBN0RN60P5covKxuXB+kPaHN5H7m8PajSgON+/VV7EbtdzvmjN/hUAAAAAASUVORK5CYII=',
    'lettere': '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',
    'note': 'iVBORw0KGgoAAAANSUhEUgAAAFkAAABgCAAAAABTFYEWAAAE80lEQVR42u2ZzW9UVRjGn/ecW5Tw1ZQifoLETAcEEk21MyhtE2NM2Ljxg5UbF8Zo4sIQl/4L7vwKuDBRMJHEhcTERUFmasAILQWEEDGo4aPW0A8o6NxzzuNi2plpmXvuvXOnK7mbWcw5v3nue8553/c5A7TpERUEABBse+PAJXNuN6QtVFG0AFS+sLOYWwYAfFXaRQ3yxf5CjwLgqMTqS9IOqu4pDBZ6NABLJQIAbD0aNermwkAxpxqpcwOyUDt6Cv2LtGYg17TmiwOFvDSnpibXtOYLg305BcCgKTUVuU7tGyjkdLTWVOT6au3oL+YknpqIXNe6o7+v2R5oiVzfA8WBvp4U1BiyEgsg2FIY7MuJf7XSkZXDsnwxXQQS/uT2z847kjShdUz/RCrGM9Mkw9aoJBn1iqKP9VaCLBGQqCA/ePGebMlbRX3RoTOuWCSZWbeAwlI9d8mNCxS0l+pY21Lt00xrKDqQKddOzXTUooGJkfIPt4+3izxPHR8plU9PApukHWQ6KqWB8dFyeew6ABXYjswrWIvAidLw6DQApeiccdn2xjz12khp+PTkPNUtGBO0HtfRUnksgpqeXKOeLJfGpqOp6ci1CJwsD49N+anJyfWddTQRNRl5nnp1pDQcF4FUZFap5cRaE5Nl/ERp+NRMOmo8mVJ5qTSdnppEc3jkppbU1CRZVFaJM5ZLUVMc71bY/yk5aFMbL4JF3XjQjpsN2Ln+JWiAB9m51gL337dcZq9NGCjdLrJy9t4XXiw83Alw8tej3/zoYhd2Q4WOjrPrvZ2/Rsc7F0iSrupnfnr5Met1QAnJGk//TNrQOkc6Z0NHjlXaQA7w2i2GttFRWRvj2hKRA7xFmsVuzWYna+ymsZF+sPUzqOyWfU7UUpxu9ekKn7CWyYF7ZafRS5GRrNpDWYpcp9n7FHQKskhCEy/YBZs0iypFRwCiY+YAgEMxxvAHDXc7DljeIZXbJj5RiQs2JSOLstjwfH/+gZVy48qZoaEJfwwBrFyb6JJCAcX9M/XzM7F3a6f3DArWzdDF3/ZorPnQkSY01jlrQkP+8+Ut0kfunvKT/62Ct52mMw0DXTj3GU1e8aeP7PiXArQtHt4WSuMdjAS0MU3q7DU4n62/oqDs1m+7TccdN1RxK3OGno6PHFWC1V+vNUH6PuCI9yJXvofGxwyjwxWVnwXrZ1xkoJ0b7wJ6nWF6MjT2RisK+QGAA9EDfGQludsmQrSzNzcINt7w7B5ftdJ4n5Xm0yrcA423adkSWbQeav66FR4SDRz0hNlfYZV0n22musKTnSLAuVY1AwqPjDBcFEsb8vh6KACTvsMf08kodB3kglbGhuT+1dV6EmYgQwFvXiYZhsYYE4Yk/3h9vlDFkKe7vWlYBOveG61POPFuF1R1gkx2ehPP1c0z4nWE2kI9UXx84yre+P3ssVFAz+cy7wpanlJxpUMW5JygNlr94ktZDhecjjGxNKKCQCulg0CJqY1WQ/42oJSg2tGZajEyC6y073Q7V8ll6PwO+FLWoSwtpSeLGu6M7Q58VuOTKNEhP88AhqjV55qjDX/rUpLJeW/9uxnacPrJjLZcozhxZzYMOTmYJRZz6O2LOxljeb63DaZcY81HJK21VcNoSe7ryqx4LhsWvrhe1zz11bOZrz6k3uU+uuu5LQ+txOzl84e/uwjtMv5z9R+EW1dhoTwQHAAAAABJRU5ErkJggg==',
    'forte': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABWCAAAAAAV0MxUAAAFdElEQVR42rVabWiWVRi+7vucfYmljU36UDHZNOtHRjndzHJE/ijaIioC0SLIt/BP0YIwWZr9KJSSiHQiZZN+lJBt2A+NkPxOUxJLrRmRWgu3Roayj/ec++7H+7gP5+bzvDvP/XO83Nc593Wd++sZkNwMsOJ8794qMFIxi7LtqqLtkykNBLKoPqNOtFffgA3vn4FMt2ZVNSsb4gAkvKSV4qaNxWIBgCReQBP5d5Vb53qOTkUxrxw/POzqDsx1hhLGNLY6RVa1lHmbVHPxw1O+uU5gkA4AsaturnA2H9nF+pn6zO58/McEsFLctLFIbF7vPp46P63uV2fwGzC7+gPVCdWZAMCIrPoqsTrjh8i6ss31QgbpABC7ec2Vzo4pO46uzmW7K5OGh8wgvuzo4Sn6YBkkYXhYPMASA8C6iq3zEquTxMwxR3v4+smc8NgFzepIltWPrnU8xh1HVE9WDU5abHkosbm/mkZVpwkBiIpPaNbphekD9JoR5PWsOtGkAAbz1alm9VgJU84P+8ol1ZP64VQvr9rFAmCWSD7qLwAB1t2zPmN8DvKVy1ed7TgIsFgzCgGjhGj87+pVNav1MADYN7w3znkZMOcLoLFL7tWmdGlpnyrA+uFEJYCr3vFiDQ8yo2Ppa8TsfckIwH7ySmGAXzPDXjONBQDefrzFeMDI8gph8AIN0/9x/7E8v3yWBSTFK5TA5URB3IteSUDKFxtIAaPP3O6Zg5yfRKeUe40QnNm2z3iQL8kgjH/Wu3aePL2xaIC91SCAsXicCwFAetOOReNLM80aEeH52yPswTK5NsgMYfTJaX2qfU83eL5ypU0AIFofaEgpEyYq8GtmSM6foPWiUTA9WBgCQLGHCSAtfiviWcyFPfBgTL8zBIDn/Z/kntYTM6MgEe0CALFVQUKkvPxnFpAULI5irnoYBlDcHQaAuhsIAONR8hEJZ7pIQZgVhmTPO39kD8KsKbnMo+j6EwrCrYEGUdYWKEhKKqPHxmiHAigNBKA4CgYUUyIAwr9QEG4INkr/DQIUN/an/G4AQGFK24C85+SR7WYoQPivP2YlAIC+QACEeyEA4VyunkMxEQTFpUAAQvUgKHe3RQCCW0AAusIAGHl4thgoTp3LLRgIpbeBoGgPU9DUvgsFBF+riaitKFWC4nSgirl+tjdQzn4GiZJdFTxAOB6k4Mj85d4Anr/8xUiU7BYBAPsfgpRMLBAFlHoaKUcx+0kPwEDwx09hSP6HRTVrGn+Nxg5G3QRPEN3fHaTg0PbzhUSFX6yNAgShZTkmWoO8ZKXOR7673NW0lEQjUh6aIwZqOr8Js9YTOrFwancHqL9tfhMKeLvtorES5A6sZ2Gi88O6p+73BmC3AeAO1RB3UCavV17FhHVKgOcdJ4znvfGWhzEgBp7F+qnCUJI1AHithwwrT2N6du7557wBhJuPGQ8+/LrhISOU+DH18+wXbPAMKHWtIAWsWeffHje0BGVzctD88t745kIhwNtX240HrOf3dyypKR8yxuYACkTzucB904QBZz/fYjwACzFtjcMYA4BTrJpHtLJQwNmTLwxsK9JYJXTOvH6SINTlvwyZG2eDa1FxcOR9xQgAINh584vjJTmLoiZVnwwg55pj9UWOezOZHvZJU58xA+mBr/fbTbVtxiVMfd5r3M5OvT1U02JF02sdnel8fDWTR3rGjPqO4XodkeTEza+Ibak5ZL2m110721a7yeRXOOIVTMc9mRd72aU3HwiZptoz1qU3gKi3B2tarUh6E44zHfWrmVPWa92AXsPJdLBeW2u+T6jXZG2Xs20LE+o1YV83WK9KqRAx6IN1QxofrPs/uXv9LcxG9Nr/NLDyL79vRqz4/g/HsW+Wc9sHcwAAAABJRU5ErkJggg==',
    'piano': 'iVBORw0KGgoAAAANSUhEUgAAAFkAAABgCAAAAABTFYEWAAADxklEQVR42rWaT2hcVRTGv3PunXRkcGEstNRZRGvVbKQYBcWKuKliS6RYs1BE7KYgBREUuxCp+AfUlWCRuoiItRCKWDRICeJGRRf+w6IFNTWFIEYxtEoak3n3fC6exZl0Oolvzn2bB2/x482557xzzvcNUPmKGHr7zMLkMBSulyjuPE2Sp68Q8QQHYD9ZkEt8CcERHHHZUVoiWdiHjmQJuPE7towkC37kR1bg4XNskd7kgIGDZKI7OeKqj1kYvcmi2Dl3PhKe5AA8TRZ0J0esf5cp0ZssATf/0B4JL7ICexdXgj3IEfVD/yWbIznims/bks2NrIpdv18QCQdyAJ7tTDYncsTGSSajN1kCbp3uGok+yQHYt9Q9Ev2RIxrjXZJtdXJcLRLF8FsjSbVSYfUCoxj7dKQIUunHAsDK7kuWj6kv7EeKFcMIqCSufFkCEDQmdiQNVVMVIaHerLc/tJMUApru2NGqVS+CkLY8dlezE3B89zkhBA2Tfgr3gTMrEskStyEAEfddtEDWkHXp3sMotOMIJWHAof80D9HiBW2UDlPJo5eb51jWRt5JyQJGHPKdUUUFZXXEuu9UzQRAbfUv0v8G1++5bubYWTVnsrJ5bASY3nVCzXnH4Ksjy0Vr83sbqK5ksU3brRZrraFxiriSccmAAqgVdz9UqVlcPBYye4oEoHzuUnMl69IBIQC15v10PcEUjhwMCQC4R31zw/SJaTUgyA1bnbNOF18WAkhxu/POnOTofCAAbHMmU+Y/gwGCq9X7qyzfgoBiozcZnCvvDXfyGqevKiW+obwveJON10MAw6/eSg0Hb4ECxE/O5MDdg0kA4BNfsti6xykAQjHlS1Z7ZospkPjVN67kkMaeTAoAMm6+3Wrd8xABTGeP+HYrNq+EADB56i/fboXFZQPQih+8GZy71S9T2ipatZk9Qjpn3b4vB2JtenROzHdGMpm9bTTL9AXK4sT5iVH/dkaHGMUAQGdoruhUFOUqopNCZLn0lT805SHP7pVQWOd70xw2DA3vPHg2qnRmvC47kFM4fNNrP7c6t5jjX/97vtaPDJfCj4903+iJhT7PoIvOIKXq0ZjsJv6tbe9WAJZEO68yE4mF0ReDZEkdEYzN99YLqmpfEjH8Rc+I9IxGr2It4snb3wiwHBHJpgRmVC8zKq45VeKMyjaAiGuzqPGlg/B6Fgcho+uR0anJ6C7ldMRKF++3HC4egIjNWZzHnG5pRoe3dKW/z+FKdzrpacqV3O7+H/CWQMt/LBhPDIq3zhwxNPHn8vub0B38D2ZGY6TDZfbcAAAAAElFTkSuQmCC',
    'pausa': 'iVBORw0KGgoAAAANSUhEUgAAAFgAAABgCAAAAAC81+ooAAABNklEQVR42u3aMY7CMBAF0G8nFVJSIm5DsclFqHaPRRAKJwEh0dJHolk4ABLY8VBskwTLjlabav90sfyfFdndDKCAom6MeOrZ1AWg8FYKKOvm6cuYpi4BBSjkawnUOn+XR2V0dpDWOv8OZ1vZZ3ogK53tw5lDpoFKHqHTH7KF7sMa21imAj7ESrCMLJF03QRLMeGMlUJ/IVayGq6sJBr6xEVc+PRWzmn3/hTSs7ThjJOLXvieU/8JzGf9ldk8nlnoNPpXSIeX94vM3xVhwoQJEyZMmDBhwoQJEyZMmDBhwoQJEyZMmDBhwv8ItvE91vW/3YiM0d+INEAFt3t/5X6LZ676CBfe5ORkkw4kiT1JLIPjZO1jYDNRw3uyFr1CXoVOr/xDBSMyCih3/jEI0+x+RhrgGYOIZF4fAs+bd4vMzgAAAABJRU5ErkJggg==',
    'remote': 'iVBORw0KGgoAAAANSUhEUgAAAD4AAABgCAAAAABgLp4fAAABb0lEQVR42u3YsUrcQRDH8e/uXA6LQ/CUFHmZxDat+gbay+Vx8gJC0GdIOitTi0VSiYbDSjjRnfml+J9J7P7LIml2yoUPMztb7Q/AsL2Tq5VG1+rqZM8wADB2z1Vd57uDNxaSe9TYcJcW2KC91HcvrgWWeP/VcwIkxlZKgMI+fGN6oSIpqgYoIanoYpr2v0QG4NdydPedtwBEPuAsihT+eDwfrZkfP3pIJU75qZCKFlTVJxUp9IOVpNBy02w8NttcKiSt8gYg7u49xvPw+zsEbEyGg2wpVTyc8rBu1tyf6u7u/g9PzD7WcWakYQ5aavI8TaWz5y00dc903nnnnXfeeeedd95555133nnnr87/7/d/AqB0fVTpPr9TApAk12Vt20u5JK3vbm+iLvaxF6sLr+NaR1T5AUjMZ1bxhNlmcxLwkG8RybcP3Wsip6NtT4ibv3Hf1ni+9Sfuaw0bp9+bos7GoLUt5m0NmVsj7qaA/TeIZLArawxr+wAAAABJRU5ErkJggg==',
    'cerca': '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',
    'rec': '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',
    'persona': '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',
    'apri': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABICAAAAAAsDK+/AAADKUlEQVR42rWYvWsUURTFz3tv1hAQVCxiYSMpRKImfmBnIyJWib2VRjDY2BjFNFY2/gWKqKCFWOWjs7ERPyoxWROwCAEhEtRKCRrnvXssdmZndrPOzs6+d6qFnbm/ueedd+cD0Dj17ItlZ/16OxUhQj8yuPmbRXozBqP6IUyTVv5b3lluXgFM9fonYusKO7Dk45192PScliRdZ5GkWH48Xt2mdZGiyxeSjLl5tapNyhoA2Frt+O/AMEQDEI0n139FtgqBJB2XO/9Zm3ENB8Vy6WQ1mwoBwJk1xnmbihWpHgEqwr4FimscxKe7Smyr9hIEIHpl5H8nONy+q5wBQDGrn7UUmPHj/dzGtgO6WAStcTa1ybKbvl/b1kM3ABBhaD61yRYrJu9A9wqAAdI0dZOLeb6thxIAaJ2lqYusvFO6ZwAQYd9CmQ4o/DvcYpIut1us2Ri/tV5mMkjtAFTLpZWT07x3f3/hSrmZi86A2NHWe0kJzM+V4kO+gZ3MLS2nCkdRZGudV6+XsVXYorAkoOKdpdmfUslPdgQYuGqAGMkUskzuG5HINoBSDgODlQCRTc7btds4APxpYVwbQJHnLp/YW9GkQUSAwaNGA/br6wd141p2stI7HtKj/lyHyQOUVi8YWycVlU6LRC4WTrXMIoNJbonHDpyzJ/OzSKIb0t9TYvsUppnOAQyPHVQG8Eo4rfMb7IJyXutDqaEMoJwZLzu9y2tL59oZG6FngGBVh3QIxMsM4MyEd4eMe6GzDI0GcGjpg845pH07JFhwOqhDnM9q8uhh7w6p5aXmQ1IYh+acSQHUE1C+HZJZpK5oHD1C492hReWagIkwDqWL7FSIDM1B0qqbI6P+M1RfVEwBv0M4NO9ME7AngEMyByYvgUCsIt8N6PoxYfP9oOa7fpIh+L+F5TPEgABR9UUlIQGNDIUDJBkKBmjMoZCAJEPBAGmGQgGaGQoGSDMUCtDMUCBAlqFQgGaGAgGyDIUB5DIUCJBlKAwgl6EggHyGwgByGQoCyGcI0PTfwKcsQ4DegOcHIqtmswwBuET6/HpA4dpQ67e3yTXxSJA/rw61LOw/IxJ/yJuTUD4AAAAASUVORK5CYII=',
    'onda': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABRCAAAAAAI1fzsAAADhUlEQVR42u2ZXYhVVRTH/2utcyutRmcgglKmiUhIY4LoRRiGRvCioJaVj0EoGkEPpdyH7LECB0EQisigJ18Uiwq0fCiCoIcYaqKYCTLHT5DAwJnRyXv2+vcwY+n9OOfcj/1298t92Xf9OGutvfb6rw0Y+vdPzDm7vHxuYn8/DDCMTjHSmhqFASMLTEMM8yHljRHIwMQjaYI4K01mnra920Ms+9AwMCuTT1JjAeDyi8zdi5hrXoi4K9c9ZFQAg4h7RIAYF1Q9FoAM7w0//vykduKmzLPIlwFg5aS3f9SRaf87lFTuxja2D8hykeNHobMqk6F9J2UHOXAxlTqIcot1KBBiEQFuAFyjAajfnsTmZyldStMqDyABFKtv0kkGVgCg0jynvLUsqvW/fjFuSWLjX2povMGFoeVid9u34rhqmqoeAxsHSFMxbx8guOYE6NfQKAiuX5fXbPistnDVB9kp2hRx+w8A+n97g514Efjzm493Bsv6Arpa4eoZxJS+lGDX96EkJalcNWYBRGe+v6BFT8XfP/wmi1WEcu6cVFmVq7/DmwPoC7vXjjzxZuoFao/rR+vWD5fPL926YfHukzQryK6vH7muc4feLuCloJ/uuax+etuNmlzLALid/cTU1T74y5hfJg9KyVn6+ZSEotWUuBjo8DB7BXkASnqJAaD8kblXO7kLG/qke4Au9UU9QA/QA/QAPUAP0AN0CBCp6VTzAYJVJgq1+x/M+x+EycNigPCxzL165wBp6JXg6uG1B0KuTHLsY1Wl+tQmWmEXqR/etdzve+OdAkLPfPuHD7lu/HxZoxa/iT4QWXbkrUuDq4uFz/fsmFqxFkua0AQEwCRbgJBDQ0WFqob+9ViSecLBwZlSmqQDa2rcXqcPPBQWwsZwS+KILz+IKqscH7gzfPW21LS5DKzpRuX/veYvfLXx0bETO93aFeJEnwog2tew4VUvl9Okzr0tqcyX3JPEfUfjxNfgCYO2f5LNt1ZCmobKFm+c+Kasn5S0MqtQHiifwqax5uMB6XAYIj42FnXaAo09L0JrxvODbFKT7d29DxTPUFRKHDYXRJybrog1N6V7+u66Vc/9xA6ekHLH+/znnhYTs/bmyzbvBu+oM8j/AggQE9Bx2zIf1/68nqHHM+88o8djOolyLPpLYPS3TBhGp2O9xk6Pwox29ujsyr67up8/v77/6rSFfwG/irHhZL7zDAAAAABJRU5ErkJggg==',
    'cursori': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABMCAAAAAC3ne2pAAADDElEQVR42u1ZTU8TQRh+3pluiwG/jl6AKEIgIVIimmi4QGLrQUPDGQ8kxqRy9MiRo3+CxF/ACUnggEG+oikBQ9QYFaLeCJTU0u7OvB5QCtvd0m1n46XPZfew837NzvvxDMEfQiOaeNzffhkHX9/NzNkQGiYhYaU3+QQbTwWkWfnxVWbtKM2slaOZF3tMaohgJMu2KnmgbN5LImLO/pRih8/A4ULSlA8SvTmtmN0a9rsMaRDWutt+Zmabl6QILo3KYGGcbWYvDWOwqGocG+tlEm2WB4iZWelMoEAIkNBottw7oO68ZvJcwvRgXaoq5ds5CMKNqcFmt/3c1OS76uiIuEoFuaXJz+jc5RDxo1tO3y56boKvWRxgD+wrHZS7QAgPXBAS4UIm2mwRJELBQhSZp4GFlhDt/zVMuPfyVtRtv7aYDP2mJDTaWlwrhH132vegJdYCHTTAM3nRJ79UsUnBUsXxw40o0n7JbjxwsvN0QMQyXuna4TVLmKkHiOfLg6R0rtdcSRv1KJkqZa7sR5A6dBf9bMpc0Qck4ivMynaU1sqxFfNK3HRjZE1slzzYnrBqkU+VW8fYULKv9SIOdzKzC4WaWseKx4aEAtAURfEIgNQMwwoAEqQYAEmuSfy5Cv59wmiggQYaaOB/gsyI4AqFtz7hUjIDoAiF4UE1JbUeBUIjMvQw3noJ2Z2N2fmieT5JPPtQd1tTSX7P4tnGbDlulk9K7pW1liMm+aRkIczmWKJrv3yAMNjeC7nkNQI5vO41oFBgWBirasTy54vORaaqIdGPLzp3B9TAXDVj7jFfdHPqfnPQFFGJTyrkTwb13JvJL+j+GSZftNspX/UVhdE0fzrj2VevUz4WKl+UFwgXUg52GA7R6Rg5cpm656+F6MDhsPHflMk+8a648eJtjQetAnH7ZM3Sf19z3yFqTBX+1PNHOkuq1JrsfMnzNKIl3sk4/e9wJiYovAsMpX/HYehkeV/BqFGjfFI2dD7JdQ22ap5Per5V8mAr7dl41dk6xhKP+tsv4+Db+5k5bz7pD55K3V8G1eKAAAAAAElFTkSuQmCC',
    'via': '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',
    'ruota': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABZCAAAAADkhn6BAAAFEUlEQVR42u1aW4iVVRT+9t7/abzMhY4iNXkhGxpS0izoMchxOiUYRERFGFHB6Js9SKJRZCTVS0RCQTJRpBB0sQQhDDVFaxISlRp1bDQvQTpEzng78++9vx7OGc91r/8cjvMis54OZ+1/f2uvfVnf2msDIVERgAfeO+mOvAQYXa7WGnpFvxvYcB+ASKFeUQZoeX5HliS5ewlgVLk6s48kefWHZ6eUq5PFANNePUnSenpHfrWg2EwVAYu+JZ2ntyQHVrUCpj7zp7xyhrTWkzmUax+0X+/DADM3ZukcSdJbS57oieoYhAEeP0LaXAc5CPKf1VOgDGAUpq65QNqC1lmyr6vWQSiD274gY89i8THZ/xxgDLD8aIXaWfLjNKIa+tcKT54bG34JhCV/Wgx07SGtr1A7zxMZqEQ3aaTeJ2NWE2fJzVtKfVckMfkmkICgcPvOUAc5M+nDWsfv0jKC0q0HOUpBrJW0o9zbpCWECKuZZQMyyhfKZrr0CCAe9BoNiPL3V0xq5SpqRHTiHzdaJgAmACYAbj4AZdhwj2Wxv+RsjawYt+mZjxrCgaicN66UQVz/SZ9+45lbAmGVDnpMlHeBVgodqd+yxY5QhWPa6ZfXzQ4Z5gzw96FjZ4bROqtzYXvuj+py7K3NMPSVRPSRn0vITlksHu7tbh1r3drdOxKKzd6Sux4qp6sRMO/LqmxkjHZt6gCgoyiKokgD6NgUtsaSn3UUe98A09+9HKYLlqcygCksD2UMkDkVQqD1HF7fBmXyawKm53TQHtJyfzuisg2jI7Tvl77h4IsKRgEKyPSFvUNa7m6uxgkjNO8OI3hL7lsCKOjJn0vd0/FwW/XdYdB2mC78oSU/naSBjxiHW9G7i52h3WfQedGFTaOLuRGYmxXMJy1XIBVa8SmsoMT0vL0yC09R7v+ACicWyqgDMgKf0PeW77myrb+BKngAUnGDSHY9Fuq7xQZ6cLtyYb1T2we1ZCDu0XMkEzy2ZaUTnCa7DV5ywBw9TQLQ2Jl0/O+SYpZCWrdJAUDHf0D0gMfvsZaCVJtuFkZADJ2HGOOI80NCC4VmnRIdMHIpyUWXRkR1SsuZp/VJI/BW7CDSSfqEpA5JFupY1Lc0J7mouUVUx/qyOEfTZySNYMZ0cZVc0hfFlC41T6ZmGvNTXjLhP/2vNIsei5Nc9LC0UYghfVoC0FjW5ESW1bRMGiLxl+4XPeDnLqVA9gyXzhUTaw7oQ6KTibWK4XhAtVbcJ1odweyrCRGtp5GIdu3O8Y/J484qauBFuxriRePO7Arc1I0TN82z6/kyu/7krgbYdT4/yCTlB9fPzZbu3uFa84N6Mpxzh4+dHkHL7M4Fd0gZzvH1VTKc/FSk3xn2ATf54t3i4lArP7Suudj55SsPXwtb09k4juM4Dl97MuaHZd2XLHAb0TWatNOUBsmyW0fX2JUgADhOXIZMAEwA3PQAarwBrvnGrgUrPi+7dcSPuiEA6j6R6indtLeBKpQf5Y6UTqijpb8P04ukOprnN23JlTqslyqBW8RK4Os1rBKt8dhgqJa5pwtYEqxlDnTXVsOKMG1TZTXWkkeXF6qxtko19taaqrE5evHowVIIS15YM1WqJ/+6uI6iuDKYtOpswdnOMbtxJm5YRTxPV187W6jpb11UUdPfWqjpH1/Vgrpq+vlnB+meX3Ij2JcRXiVc2f705PpfJeTN1F29g65/pYau+q5iZb/78+2F8ruK/wHe1a/fkFHNAAAAAABJRU5ErkJggg==',
    'punto': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAAAAADH8yjkAAAEQUlEQVR42rVaz2tcVRg997uTyQ8Ck1qkXSQ2AR1SW0olgohWslEaSJouAooiaoLporv0j9CldqeCK0skxI0LXRVCo4itQ6A0SZkIjU6UFgrNlElMMvd+x0U6+TXJzJuZd8/2wTnzffd7b9473zGoDBFVAN29Z9I9JzpSzUlsbeZXHz3Izt9f3r1cAabiVUsFut7sfzXdXnatkP1j5pccIMajPhgLoOfqzQJJ0jnvVUlS1XvnSJKFm1d7AFhTL/3FqQJJV/TKMqgvOpKFqYsAbM38FmgZvUPSuUPId0ScI/n7h021Sogg+ekC6SuxlzQ8OfdBbX1KAIMZ0nlGgnfkbH/0Iozg1GR0+pLEV89HLMICnzymr4GeJJ3yr2FAorSn4zvSsWYUyS+aqrcpgfPzLCrrgPe81Y1ENf5LeRZZJ4r85/XKCglc0Xras3MSXLtcSSGBiZpP90Cb6N8/WiGBCTplQ/DKIxUSGG+Yn/TeDx+uYDEUAz/pdf21w6ZVcO6pesYAz3+7yu84I6nFRuZn/7T+mix7aiQwWf/8lyt8ebBJFh/Hx08tcnC/gpiuVa+xCdDrynMipWcnANFvX1FBbDCaOv6jcE+DBuI64N3H9xt7miTJu/FM6N6n0m9WdgsYi7sA0vG9UgnGtC1p/AI63ywGEMDy3RfVImZYfXnkGauxc/EXQDrNbN/OCbxDzwDwfBsJCIhxEAGwTWxEX1hsowkhYNZ7cyKC4TYfgh/Gt12GiGIEwTACNejKtgTpEECzkc4J3moJ0yHA+JYLEPSHmaHtOeqH2D5IKAFBn5XOl2BCCRikO+V0O8MJsL1XzkLDjanirKQRFGnpDncEANAjJ0PSG5yUjpAVGHRIKuwZpKQ5bAVJ4yVoBRqWHoAUw/JvyWa4hylAbEk+bAV5WQ1bwao8DPn7iYeyHLIC4IFkw55BVu4h4K0guCeLBRPuT98U7svKUsi3iuyK+Ey4/0xFxgtmQr5VzEBwa8MG6hHtxixEcrdD9UhxOycimA43ptOQ8B8gav/+OUyPFD/lrAoMvg4zRwbfbBMH+4yds88+xP31MBVc97ZkJfwZwkpYajXbFVDWPwtQgvn8vx3HKICd4/VuUoIaUhzY69pZ/BCvguP0PlcwblNQ/ZNOI+FsTRb50UHjNGZjdrLMH4/TWnZcSIkJaI7r03OHvapYDGkc9r66g75yvAsKdRw/egVyrWEFdZyovMRpcEnkK/HHsebSK9UWaY0t6vKXqq8C6141apHz56vxAwkcu1HXstSRNzqq8wMWGK193es9H49G3FkbQff3tS+sJ09BTPSV+1CNK/fMIKK0Z29oYHwxemhgYTwJkVpjD61jEWMPd8ZaI3a/LLgxMLVWLbixNjXQUDakFD3Rg9ETjRg9iRKeudDfd2h4JjMzWz08YyLGf06fSXefOJZqbkJxM//k0XJ2fnE5Uvznf8uQvC3ZaIcWAAAAAElFTkSuQmCC',
    'brano': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAAAAADH8yjkAAAFZUlEQVR42rVaS2yUVRT+7rl/B9qQtFYNLBzaJtjwCiGKEQxgXYg08qiJUcEYUoglgqu6RHca3RgfCxM2uJHU1JogC+OGWAQRhbEJoQVbErCoKQmGTmlpnLn3fi7awrQz87/mn7OdzDn/Ofc8v3MU/EnEOQDNK9e0tixtqF9Ug/x/2fFb14cHr9548LMPKd9fNR2Q3ty2oXVJ0W+Twxf7z94ERFnEI6UBtBw+NUmSNMZa50jSOWuNIUlOnjrcAkCruOy3906SNHnrWETO5g3Jyd7tAHRk/hpYvP8CSWNKML8vxBiSv75RE1WECFJvDpHWj/ucDEsOvB7NTh6wI0May1BkDXmmLbwSStDUE579nIijj4ZUQgOdt2kjsCdJ4/jnbkDCmKfhK9IwMuXJT2uCzeRh/SDzjjHIWv7UDC+I/64s84xJef69yV+Ch4MujnnuvwSnOvwkeOiO/LoLzES7t7wED900jhWRdSwrwUNXxfxJa+3u0hI0dibAn7Tu3tOlvFWwbsJZJkCW/6SLI05J/VAl/jPfW39OFWUNDz3x/b9YwmcLjaSxLzn+dHnumC9BVPqOdYkJoHV/NYrM5U4A4o494QSJkXL1jSeFBQZqT+qBH6TvZwqMJKlLyXhoYVb6RcsDBQ4EKmBN1ArEV+dUUKp2xJmg4CGjKWnc4CJRgACar61wAZVI/jiZURKlhdNu9cuzXJUe8FfA2fzbKeDFa4ziysZlZsLZwzbaAHO+B9EKjcciFWvL5+EB0Ojz/5vjxFKtAQ3sGYuQcA2/gQYEy6fo/L9kNAU1064uPxFeCcepNEQEu+tsUMM0E5O03mjHoQltGC6cbV0HBILTAd9kOVozN0eIYE0/aUPa6DQESE/7W2ieAMCDHMmFy7yO02kIti62UeYHI/xg64AXNDnN2GjxFgjawEiZ0tE7v/kTCRN1RBugfw+y6HwTzeb4F0ZCOKxlRqPpbsATlBAA5eHhL4Md1vFuk6xawugjHI3+t3PvLW39rau4ZKWshYtTs6zSPU+d0AEjrMNaeTxmVaT1br50+G5Q1LVKC1RMEUbki42nPeVrgRZZFr+0O+cNPfduzsdhFZZhNMiJSnlRQb+DTQPl/dxxFNmKBAAe6r4vK8ExK6nYbzD7Et69/eOK5UyUklSlTZbRY7+Vf+iaRNo5Pz+SXKXcPduwgWW/My+5iMm0iL+pPfpIuWxD5CRbEXtRZtO5V3z65qyMV6KB53Ckf72V8gVhXMYq+Hwxq398P+XTFRJjcj22Bp5zh84/a+jriNe9kbgzhpj05x2wAeDHsFxGrFDQtHsudFj6N82Cy1UvmVUv+mIzkWumZ+s+/mGFDUboHDJW0B8xnYoyG892OxcCY1ToR9Vbx6o3vyLoixRbb50Liq0C6oNUfQCp/ggVcQjMRxkCt81ga1UbYwdmI8VDZ7Bdr353MSLgbNg5Cw4qVXutGlDCSK2agRIo0x8GBbM461S0tKs+mr6PGFUBzrHuUkqqCkixvRC10/g2WQmGffNQwcRBQXvnsflPliysyTz3LQROEwZme4rwcSX1V5J6BsOhelFVBMfdxLpSrYrGTpcEvO/MQlw52QWFM+wqvwJ5p2IJzrDbf4lT4ZLI+vFPYs3lDgYt0ipb1GV3Ba8CY68aXZ6D64P4Ax4ajsdalhryeEMw/7jrXmt5uzPkzloJmr+OvrDuaYKo8Cv3nRFX7pkdCGOewqOBrivhjwaGulIQiXr2UHsg5NnDhQO1MS4rlAbQ3jsVdLgx1dte0W3I3OmJW3h64kKenoQ5ntnS9mTJ45lM/5ng4xkV8vxn1ZrW5qUP1adSyOWyd27dGB68Eu78538XMZ2fl6G7WwAAAABJRU5ErkJggg==',
    'finestre': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABRCAAAAAAI1fzsAAACtUlEQVR42u2ZO2sUURTH//dhdJGAu6TRYBCRiIIIGkm1m8rkE4iNVTSVEEQUjOn9AtEvYBnbNGJhaxMLLbLgI0s0ihDFNdHd7M65x2LuPmZndiF774jFnCrMhP/vnjmPe/dcoMcUJlc26uxsZm99OQ+FuP7Cd/ZlGzMxgsIic2C8yFPAtWJMf4oC8uZBkzcLURckPz5v4t9tWJNU2BXdDwSPvTvGAgCxs7gEYMQbHSWeCvXhyQuJMzr6JIcQ8PCzcPJBmtItUgCO9sS4yGGIJ5wXf52bzMysk1/nv0jjIq+D0dZfyf9AgRsAgWmHIWULPZDCxqDFU0qKA2ux6QOQsG8Iu/ZxlWiY5SpKAijC+Olc+P4CwoXPVg4eg+an9yTACcVQWqt6aT21VzdgF6gx30pTRQ8eCRgLFjYIZogyE0emp2dvUsyH20ye+rMJGvw0zJOOBzj3h/z1Z27wNegIQN7JsQQAZ23b7++KaHboq6E+hJ/2KS6e3IokoB4XQ0c1th0CgnMntiJr1SMAEOilVUUu6oInnwMAi0NJrQL4WnF1YGRQLwJGpA7cdpjDgwFsjFt/7hfEf9SuAaW1W34aPRhQDQLHpe4M3HAwf8VtjxQ8NhgwN5dyDNyPcn3OD7qrzlOx1NM0A2SADJABMkAGyAAZwO/By58JKRmyPerwD9g3BmigkRpg4ps0UHS8fSr2DbA/dexQoqFTTRvGtn+AHYYIADDqhf9P1P21sH8pxTpggrxf9v+JOqMnxUtPFDg1+7VWgvReByzuvQ2nHrWP21DkvQ6MvPy6k7AmjUoeVXZuE45RUwgygbIN5/8C/Pa8n6HWA/jAxmud/awgIiifeS01wssdFRUsbNoZsJ/bRZqKzVWKdfZ0u2gC5sWE69GZsjcPfiwkXvDml9f3PKjXyytn4/p/AW0HnTrv39t7AAAAAElFTkSuQmCC',
    'giu': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAAA0CAAAAABQ7GIFAAACHUlEQVR42rWYy05UQRCG/6pu1oRH8FlYuvM5WCiZEEIIjgbRcAkhE4KGoATIZDQ8AxuehA0rE3dsqqnfxRwj4lzOpbsf4PvqP93p6lPA4uDeWWT5/WARWLplwXW7FA5fmQrKLKYXi/JzSUrxAfKXWETJZXrnXg7vfhf8ZQrFBCm+hQ5ppc6QcajQhetSBuP1gkIk/ihjMH6PIoBKGJUwGEdBFABUtIDBONIxH1DNv9PGoar+OU0iepXXYLzSpzeEqlzmNBgv5W/94wy4yGcwXuD5DSqK81wG4zn+v6FF8S2PwfgVkzqAKM5yGIxnmNxh8him8wFRnHY1GE8xvUOK4ks3g/EzZnVgUZx0MRhPMLvDdzPM5wMScNzWYDxGmPuCkIBBO4NxUIMPSMBRG4PxqBa/raE+H5CAw6YG42FtPiABB80MxoMGfEAC9psYjPuN+JUh1XzWe+JeQz4gAbt1Mxh3G/MBCfhEq5HBjR9b8AEJ2KmTwbjTil8Z5u2DJ35oyQckYnteBuM2Yus/GAl4P3Mf3Piudf1Vhv6Mr+SJ/Q71VxmmGzyx36n+KsPWFIMnbnWsvzJsTjR44mYGPiARGxMMnriRhT/FkJEPSMT6M4MnrmfjA4hY+8fgiWvI+QcvEb0nBk/s5ax/nKHHx8rgj+wh+wQiYrXK4ImrKDDhiHhDT2RyvkaRCUrEipGkraDQhCZg+ebh4WYZTaYnvwGmH2RojfGLRgAAAABJRU5ErkJggg==',
    'sottotitoli': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABFCAAAAACQkrxhAAACo0lEQVR42u2Zv2sUQRTHv+/NbYzEnGASkEMQPFS0uuYEQSSKRQgoaGlhKdiGRBD8D8TOxnTmQCuJaKGFEW1ExIiIGsQqEC6BYJGgBryd+Vrkfu1e7tyFTHPsq5bZ3ffZN+/Nd34soCjPLYfcdQuX58pQwGB6i55saxoGmCJD58O9C8kpSOm9isKPObpT5m6JxpN/CHPDslKA+AKAqEro7fsBAFYIv6bIABkgA2SADJABMkAGyAAAkIuvV10T3WLbFKsz1fj6NOpfd7hmqsWr0x4AysrT9e3L/MSJ5qML78Kk7scuHYp9T2TXw4XR5o3BB7Qkae31NAGMLjCyH2uPgNg8WR2oJ0FqA0tHnMKayrVcihT8LXzLRzYE0QDQWswHmGWNDHlZUwBgEA1BYzUlnRWWS1WWEns+2kVbpR8BG12UXypQYM38FU0+WqR29NPebl1Ey8Viqx6e1ZPM22k2QcXF7dd2SjJA2Xz5EwQg+84drJcp5fOHhENNMHIhHy3TJAPN6a4NNICu0WBkB/34fwwqPaWiD9TUplA2tnrRtsrEJFbTJAjp1FunPSJw+urhetKsBGduDFIAkPr4ySYBQMauno8Romp6P1UAZ385R9LyVlvjbFRN2wGO1SEEJrHtwR3WSMuPMLl6W4ChKl0XQMjnSKMKxlxkSNZ4r01vDV70UNMRSIrp0dgREADGXPMtERxA1xzYcBwioklMRIG3tKRzG0WoiKqKCMZrtlsOaLk6GSSP4PCjht5+Pd0IIZhc7a2m+L6RuIeODTf1Fl/+bDfuP46easpU52vWdA6uuIcOsXPJ1a9NOMnGRKjoNzXtA4D169/qGj2mmVzTN+L8AZy89n/6vvZ7Qqz4OB+nM3pzHgYz/v6AzMAAinLFzz+cShmKf5x+fk3D5rorAAAAAElFTkSuQmCC',
    'orologio': 'iVBORw0KGgoAAAANSUhEUgAAAFIAAABgCAAAAACr9XrhAAAFhklEQVR42s1ZTWyURRh+Zubb/iliIMG2gaYKBhW1HkAPmBiBBH8OejAmBIISg1oQCp4g0RgtB03g4AkODREupBoIIFiCTSQogSKJtQG1CSJFCKR0TaGmpf1m3sfDdttud7/d+Xb34Hvcme/Z5533eWfmfQeINI2m06PCLJPR003QKMK0arjBHIik8MY8pfNQiRxhc/2YyjWixuqbWQwkMN9FjGo3P597eca6jZOc5kx3MUsJpWZdYoRdmqVU9Id5MPnQx0sT2RMYnvmsX7E4nkUNFcA0uX83RSP+f0x5zRmPLwmWDKm0ojDfD/EglYYDgOoHZz9QlUB4725ycAQADPKhRkMaOGDGosXPLGyYXZ1KMhlJXuvt/vm3ofHR+PKpXdt+Pb35OGtdelu63r62NraUDIBl+wZIShhaJ+NgIs6GoZAc2LdsfJrvTgmz6gxJa12uDHfWkvxplYHS3j6/eYEUK4w0sUJeeNPPew0sOUnm5pfJlTy5BIWPjAAVO0Y9AMdBR3dUICgUl6Yu0tLTLNnVlDdKymD1EEOht0nIodV5FlRptMagOEG0FVpFaUftpRXGNLHcq3KrSWnTzpBFWMh2k4unMjjAMRZlYzyQaz0D7C4WkRzj7mwtBdhWPCI5xm3TMQ1eiSWeHGJ6OVOfWs29LY4lmJPbczPCbnAirh6z9XliKk2Dd2PLx1prp0lp/SSmVvX/uJhuZ6+7c8l6rSdItsUkKY6HV7/xFUUyaLalaRo0TZ4rvjm4AQDW02X8j03vShoH45EUx/cQBEECnRlBDXkwtSEbNFkXk+P7CAAE5tNMLimaGkCLkRinJ8U07wksALjazCExLSm36+6KxOLYnMo9gzn9mV+K3KmFRoCtcVQulhtSiBrVnXTT9d6CAEqdjwE5FbEyO+Msz0IDT8TYyMVyIxIpxKqObJ2IhAsBbPZXkFh+MMGxI9d3ITcCOOLtt1huGkdUVcdzMrE8BMy4RomNiIrvcvvmePU+POv8OW5Oc6w8FrladjHeofNFbJngGI3ouE4/BXrmzJYvAwtAs+LgqzbqIkQ8iWNeLMVyS5pj4ts8GnE8im4fSLHcml7HiqP5VOf4C3wCLpYfphETR/IezsI+3PGAtPzEE5HCQYx6HKj8XWsFQKvgcMELxD0dFI624EdqAprBN6+FiQKzE9pLQvdTAYbm69cLIoIY8Yi3DNTBGASHfK5NI0h6hMfx7OPAo8c99izhgPrzERYuXajudfG5amc8Zl4JBnwglVS9AHgggmpA93nluKZz9CkZib6gt7TOSbb16ovFNfmi68WLume0rB0aNdqjL1+BlA9RcOWyDs+XF7Ir1DgJVc4e0fcA6oZYQikxPXeG6qDNzVMsm+fCUzeNVthfTsf3Q0Ghpq+0kmdq8dNXA6UZDLepMnkuqm04IKBV7aCUJUAig7VKQ0P0rT3KlYOkU3tuaUkde3OSrgw0xSXnKA0YgOZf+5IrffNw5qPOdCGhdGVPqVUpaflr5WTrwOB5sSW6LlaWTi11A3xRXKdk6pX684y+gTKJc6W5bnkukdkx0WgcYAk55DjQOP14MFhui1eSOLs8u/UW4C0WGyKxXJurQRhgU5GYk6VGLsxi9iQnUYhAgHVh/Lhbhm9Ht0UDrOyPq8+Q/SvzNVoDLDjHOM0Y53h2Qf7WrUHlTnq3yiQkd1YWaq9rYEW3H6iEZPcKj5a1MqjZniwMKiGZ3F6DQPm9JjTsGiRttErFWnJwV4P3m4IyQGPrtdSLguRIPkvyWmtjrJcPZYCZazqGU80fN/7uIeJcqqU03LFmZiSginz6cMDDL65Y3Di9KgmvXuj84S/ARF1S8jx6GhGgcuHTix6bN3tmTQLh8J3k339c6ukdBbR2kffx/wDZkU09nnFCSAAAAABJRU5ErkJggg==',
    'salva': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAAAAADH8yjkAAACyklEQVR42u2aS2sUQRDH/9UzHsy6kxcEBC9eFg+Cl7iXCBGSHPIdzCXfQw/6SdwkmIMBLyqIqIcsIRH8AJ4CETYQNg9hIct0d3nIzrqT7Xn1zN66bvugflM1/66Zqm6AgNV3xyGXMn32ZYPgwWCE4C1XYt8ewTcARP2AldRlvWsl+axpJLS4X00EIXdNhBWWXJFJI+H9AKDLWTLhhHUVV59IoPDmM/9lWBvxNGkBAMo7Xz/yZew3AGC6enJF1gjBjz/MKc9MGAR4cQ+lrNkd3MuxLEWAWRJkb34yIQLMgMpEkEyoCJBMyACkZyYPIRUgRIZ8RCYhkunlw8txmQqN2p0U/2EPQo8QZPPzmFrTAEI3Xj+rpQB6+69+ZxKSUySocZpVIU4blJWlZICHPb5OL3HXvBd/jN0meCkAQq2jMwqh1p0aUrWUJZPCJv2j9XNPAYCn5j42dMUpiscQ8r5f7U0ez9KLDJm+WUqVaftlTKajatUCgBLfq1xoo4RP81oATN0KS0UsS0v9GwVqP9WBziixOuF7JX71ZhkAyM+QneVjVN+NrqzqdTAW26QAcAAHcAAHcAAHcICCvVty/17ADRcHeFAFAMn/TgAQKXi1vPnTPQXBXABAzM83nt73cwJk5+fWDyTMOkzvpoRgu+g8ZzuIOZi5GEx4TAAS9TbLUOUfR6lQcrsuKCdAYKf4HK/PO/81nw7wsMyhzUxwedhOjQCMQtm0eqfmzXwrmZS/SBYLXNCiryhXqZhasBntEBamctYi4VuWHeHKtQM4gAM4gAM4gAM4QHYLNdwVI/sdO5OPISCMWiBGaAsw+YgANO8PWiDiacsQjD5MG9YU2BFMPiSdPGCa2B1m+iMOB4Py0WbF2t9tHxqHtPJVeROLQHmrwFZVBzdMjWGrsqMnhl1CqfigLkAIWpOKoBWAAALWdsse/zF0tce7awDhH6H2x1GtbTFyAAAAAElFTkSuQmCC',
    'microfono': 'iVBORw0KGgoAAAANSUhEUgAAAEIAAABgCAAAAACMW/sJAAAFZklEQVR42u2YTYhf1RnGf+85JxkzaYaYTjqZjCYZCImWJmipA5aWoN2Im3ahuAhR0baL1pUuBGs3LUqwCJIIbrooLlrbgGToh3ahUDVU0YkyM0qRDI0JUSbUODF2xs75eLq4d5L/jP+P2+mmhTmbe7kfv/Oc99x73vM+RtvmLLPl2we+sWNwAwv/OPPWX169gFehefNww9Nn1NLOPH0D+MYA84w+m6WScpGkklOR8rOjeGtIcNz7sRRLq4oSpY/vxTVimNlRKeoLLUpHzayJhnBshYIWJcdCbx3meU6L6tAW9VzveHh+0ZkgLeqJXvPi+V43grSo73ZnmNvyYcndELl8uKVrODxPtJuL5fPSdSjG9k9L6Y4o5dPtLJPhlos4tCn3CLjlTYe6yDB3snskqmic7BwMx96oBi3uXSZ++flYyL2/3xzGOiJgH+qNEPvoFE6xiyZ/EbuW9bQcsbXZcjDYEQEbmiE2dBlIw0XJdVGxqraGWEOsIdYQ/3cIs9W/bgYOL7lVanFO8jjL9JeyKiFWSj/ZnO575/3je7UKHU57j7//zn3ix5J0btgcGG8o9U7sSW9g4Gz4nCT9iPM5ls/1COE/RQQe0ecl5tkwaA6v0aV81qgJEzAqb4GtLgFYqFL2v5oh6seCAUQ3jzAGKgEXmiEuVFIGMMSCmwNgiAKOs822KGdxUBgCYM7NIoyR9TLg3WYq3gVM60cwxKybQRjDIxiFN9Wg8PF6k4JxzTCGOOUmAct9+zDE9Iz1rL+KzUwjjK/1ZQOm3AQOxAEMhcVxeiMYXwzCOIDA8RaD51WUNeXNcHw19t66xutxmPlpZRWdH4Q/KUmljJkHz296b+N/jQdvY6VISX8EHlCUop7Bg7Pd86nrPr6k+d3mwPNM9d4DwM4FFZUyt80MPA/2KmkexIPZtrlSVLSwExx/KFGKOowH84x3L6zG8Qaew4pSLL/HEbhdSSr50i5zYG7gZOdwRE0MOANnuy7lIiXdTgALb5ckJT1PABzbJjvpWNTkNhwQeF5JSuXtYIDnDiVJSQdrxtaXldvMbc56eWtNOFi/ckdV3Tj3ejWUuT14wLH+KSmtgOQkPbUeB3j2XKyG8dd64fZ8syRJWVObcVViuG1CUrxS9kdJE7dR3948pSwplZuXSizPUUVJSS9dha9K5nV3n1gq56rjibvXVYWy56qXlCRFHblcpJnb+F598cWNhNrA4KZHXzj9mSR9dvqFR2+qLxLY+GLd4XsbrxRpjhvnc5EUdWKkWs/MA/Tt2D82tn9HH1BJsMA1JxQllTx/Y2s6DRys3IKo07cuuSUuXH5i6dTDdz6oCLGewBbGwxUjqTzWj9X2gDnnvavlmjf6HytKFeHh5QQI/FypSMpF03cCfrnJYN4Dd06rZEkl6WcrCVjgp9VtJem1u/oBF4L3znkfggP673pNVarKRT+pU8AKxg9j9XfkLM08ectA6+2BW56cUf3RRi1+v4XQggrp1l9dm50BBQcfTU2eOvfJAhuuHtm9f99wfZUif/qeV0JquyoGth9fcpLySjunVEtiidJvh74Qh1ZH7P6PLttRJcWYSyklx1gvZSVKfz/Y1SMzx/CReSm1W/1KStLc41/uZW55uO7IeUkppituSMkpZklnH9/ZwKYzD0M/+POl6lW1HC6MH7qaNp6UtXcZufbmb319dGipwzh7auLV12chlIZuo1W/xOY9h5WkrId2b6r+FGs/ke3Sf8KZ5Ytzf0MgJk9hXqWDgtAxc8K6XFsE/c6ltKoNtJa6LUVrxcQa4n8NUe1CZatGiLMOhJ1rWmW0Kf/6XlGRjjn3X4zyK7/758Vffql7GfpvkOercDajxZ0AAAAASUVORK5CYII=',
    'disco': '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',
    'video': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABRCAAAAAAI1fzsAAACl0lEQVR42u2ZP0xUQRDGv3nzcgkQRKDEglDRaCE0JuI1Bgs7E0NFh9HSaCcNNJbGxsKE1kKvttCSxsYzaEy4hkihpQU5/hhu543FvnfunA9jwZIYd6vN773db2dnssU3AGN8tb1f6CmPYr+9Og4GGM1tjTS2m2Bg4Yc6ibG9OD1aAE20p12OOMPlu3P88JbE2h+ZTHTp40XNABSF+cQEnEhV7DbZibSgT7Q/gpjjgBQAhDc2s/C0jy8oQfj1y4CS3r8sDOEPT/0qf9Ji6aYwlL4+Cs9fXFsR9pGpqvZ0yQpvqaj2dN3SlvZUe9qydF17qqJbli5pT1VVqwSP5rkLPpd4OKQsDT9p5PzrvnM3XE7CWsndqN0JhUMooDVUpaTqwoS6oqKmQqurzRB5VBFkzBpgqqFcUWIOSleziqKG9gUOxJRxGe5RSAXHfnJs6VG5JNxAcGAECPPfOfxhDAQQZhcDyjLl6ZSls56OLYYRyHwZL+kZ5aCwQuV9qn0qMvoDhX0qqEpN7Aiil2kSSAJJIAkkgSSQBJJAEkgCSSAJJIEkkASSwH8l8O/7RT4C4SdvjGf3fFoJwq0N486tXRGG8Ls1Q1duC0Np967x7G488NZyXvqw798a3T0oQdGx9A4UUHyz9CoUUNqzdLI0d6scjHCdtTzEtdYyG2t5qJywsZZHBpMsJDXWsqF9a1mChJIU+L1/0KdnaC0b87xvLYeUqbKW87IV4jeo6tG47xi0lrvO1VjLhyF1fWvZ0sNy4sz67oC1fL1hOiCT3i6eWzYdkBlPZ5ZNB2TO08ll2wGprOXYPZx8J24XaidvXSqCvwafwlpK+d9SzV5F7wRG72WC0ezE6sZ2mmBW/vKie/5c4/Tr5/Ozex2Wn7g6073XDDGiAAAAAElFTkSuQmCC',
    'fulmine': 'iVBORw0KGgoAAAANSUhEUgAAAEYAAABgCAAAAACFsFtzAAAElElEQVR42qWZXWiWZRjH//dHWyKukSwTRi7DYmtQKQztJCJNBgUlCtGHY1jQ6cSTiBLFTjoIWTvTA82jGkwRca6auBIk0XCVlZKMVVqbo4PNA9/3/vh3sL3v3o/7ed/nft77+OHHdf2f63/d133fQPql0XUxd2cAEo0shfVT9GQfVAMUibU3aWj8NSEaobRepSUdb0lk5kix4gINScuJACWlXALyyxesBkBcy6yNUDhBQ5I07IPOSNEYWqLQ+41Z/7jGoSKF/7ZkVFhjX4GSoHA6yrs0fgljOJhNGo1dtAVKZoU1tuedK1DomUlhjS33WEqZyaKwRvdcCYWWE8Fgageo7OOjq13JN8RkPEa5NaPtTpWZ4scMpm65UiyYQg1vinWUEM3nKymcjVVYSHmqgkLL7yJ/t1A4znw5hYafxxWf0BisotCyPw6jcbCaQu83RSWlsbdSlwwKa+wpsWOZwlGUnT5AiVRYY1vOBSg0MQprbF7wLkChZ3qFFbrvMoEy+1BabRQ6pmlDFFp+n0SpjFG6R84+5sLuIyaTfFmBkb7lTKdL9PBkOndL2TweKLtiDW+A0DIsRZmpMdxrk38pH174y1Iq1jP1seRYFtcv+58GoJSoZerDdSjWkfmv+9sAaJlYdgfqxUI6Q3Lm6EsakMGQNAbqU0h6a0n+/HFnMDmN/uWduh7JeDI31re6KjmNHaHWUDu5f468KMuS09iac44xazG5nz58CihYRKNnnnGURZIn74++3VQcv2czUIrJXWpfrOR1SaZOFVKeowAk2q5np5CksxLSrzrTZRs5BhDzUqLpZI/VDVDg5GeQYiRV8SavPI8AOBrYHWOW4YiQ+KjBWAy/bZIS/znfGOWHVZCAc41QLK+3QQI4x7z12SnT6xb7cPslkiajEzjbVdiNm94Zy5EuQ0iO8z0FigDQuf9XkjaS5Fxu6/JkIJQE9PYv5iKT85Y7yucLqQE8+v6Ej0jOh6YUoRSAjZ/eSh2S4UBw1hFaACtfG15Yatn1KAcSJyapAXQMXCZpbR3KYegaO6eSAJ4ful0vlmNQtQcmqQG0vnmuhtcMT0pVf+xSCtjgfTJlvFmmmgEfULsTG4jl5Zaq8SqhvbpnElum+u2VeelTnsjGE+fI6Y60JzOBlbfD+5/j3e7U5zuJ7nApO7+wOWZQfyOYk3e5bUFK0n97DoE5kV689Y22EWfesUA03nJPzOFO4ME/Awob7o06Ikp0Wvrq3fFg3EFTYWd1TnkO1jJ18Ed9UmWFPI9DichbhbOV0RiekjLyPgBNUxUKG55vjr3DlHjSlCtseKUl+hJJ4fXynCx/X1PbSDKY1LNlNezU370zysVfDJ8ujcZxrjvD7ZpA0x8lCjve25Lljk7iifyyws7lX85006fw6nIw3nJXCooMK+yLPVm9NxzRGsqiGSkqbLgv6+0w9I1CUoaHslIkOu4vKWw4FGnq0px6l4IxPBFr6tIu8cFilzA8raTI/rjxFQ1JwwsrROZ3EgF5g460vNrayGuLEJPe0PDm2obebBR2k45T6xt6sQEkBu7kL3ZFFcz/ySt8worxmp8AAAAASUVORK5CYII=',
    'lista': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABNCAAAAAB8wT4MAAADS0lEQVR42u1Zz2sdVRT+zrkvsU2LNQF/9Ke+ShTFUF0JpoVUKFS76b60dNEuK6KI4B+gVQNu3AhG3OlKNCJmobRItdBuGqIJDW0JVmwTbaxgwnszc8/XxcybN2/TRe7cjbxvNXcW586595zvfHMOoJCTP/zl166c3Q2HLrSBUDgFRG3vpwfz9a03vnS+tG/YPCIh5nl3DWpA83dm3kifkaehHftofnKjlYagtTQ1CoeBn5gwh/fpC8UpKV66zXDcmQBOMCvXKb/NXVDZfpttb2HwCVeaOGe+3MBsfRcUQAPvl36FIOWUjkn3JoWbxyCAeD1Mh3A4vtIYQSVUTIYhALjpEanBPgSPaqvnhbTzh2wdrGMHrOsSrerSdRhAl85WX28Yxln9Trqf6m1xvlh+LAjfwUwm8fhqN4wSni7z4F0yS8OQkZMAjtOnRpI+4bSodDL59ZXwPHsbKs6/9pHCU1QwfWytvFvhwxN7NeiAls4vCwGH/TNtkrx6BtWQrSUPAAGcx+jYSHvxShtSjc3yuDZMp1aY6xhyiAApthAYiT766KOP+1CFiDAiU0hRxWKRnfMYbD6Y3FxFV/r2sOzG6bog6cc+WEzI5a8nqvWmtoLj/KHPdwAUAO+94zo1Amp4dmdYyfzzN6gB+1tMvJGWZZws5bvDoV9C1Wl66QgcHrrGtKN9U75aypYTRmZhIHkKeKsi3zO7mF+s4rnEcjET5IKlL+JyVb4zfQoKwGGq9CsEGaf1aenepFjjmVy+u3FqHVHE8cbWnouXLXmoDm6TetJsWP/rTa1C2iX/1sMcvKtXKzqd6hdAgM7/LHXIdy8X7hdFrCWKoucBDsTN5JhcdOtXqAEO2ws2PRiFTct68McdqMWoB/ErWvya3Ecfffw/5HvkP/3YvYq829JanI3UbXEYn2lF7BfF73hVe3bf1N+zi991/LAqvPzCoAgAh5eZ+mAPfMqjmLeqIXu+kO9fWR3y3dsFfaIi3+HlSSggfmCfaC0Ztk839UQuH8gfGkOoR78P6Wq1za7yDwhA2iu1EAe5rHMVS5TWXC7fbUZ8LfL9+/gznOhTKDRvRpujfTYK1zMJfPOLnkng0HAtk0CFnPzxb1ubPbsnxizzHhizYJVzcproAAAAAElFTkSuQmCC',
    'giro': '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',
    'guida': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABSCAAAAACOQY5CAAACSElEQVR42u2ZMWsUQRTH/29m7yR4hSBBOJTYGK5QSJNCTRFIa5P7CAk2wuEnyCdIExu/wUEgoMXVsdGQ4kgdo8HEJkIqISaQzcz7W2wOc5LczspNI/OK3eN4//m9NzvzX5gFlg9UeWOcH/fXFgAj+CvEAAtr/ePzm7WqB8vAEjli/CI+tQEzPL4B2ltlOiWX8INudJJ3JDcmYa+ObzG5QdL50cU5HqG0fJLecffRVYLF9C6dD5AqGBQ5D6f+zJLB1HfmYcpAAC+4M2Evn7TYiR1ecLwA5lwdTJLFamj9FQDq81YxSQat3GuoziAwRGsdCAAIOjWVYB1DM9UcTZ8KIbz9panBhQUnwrA5AwMYzDRZQRacCY/HEEDwBB4xAMCD4na/iqYSoDF0iwAw/66JFwmQAAmQAAmQAAmQAAmQAAmQAAkQB1ArjhKyKpqsSi3PyAzKp5XKYnh4rgDACn0FUfhhCAA1vfey+EKrNFAJAMrgEgkAT4hFREDaaAnwfwLOfMSdQH+WdV8GEMx1jaqWb2PbRWM9yBRd6R/XxnpDgNmHJeXfaT2fhYoMmbxBf+vzz5ImDvuABHnjXG/oU4+SvbkgqxMBrISY6Ks3FoNEwr9+G2KrDD6DthZt5y57UOcWYe2YV1wdncGr0rOD+tiXtGT4UCwdx01kMv5NY2W+aMFzXmyEXSmS7dGTnnuZSAQvonHbUECx7QxjmJ1gv/jxFRLJTU8UAPRXJLsm9ovvaN8Qx4DF1DdJ5cdbRhDp5XS3e3L67l6lef0NZNLJgyY1pREAAAAASUVORK5CYII=',
    'tastiera': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABFCAAAAACQkrxhAAAC+UlEQVR42u1ZQWtTQRD+ZveZQCEEpLQqYqkgrfRS0Hio/QH+j+KhFEFDK4geetBjVRB68dbeK/0HCrVQW49SRZAWik1BtLRIEvJ2xkOTt+81Ly+H7opg5hTy5s3s7sz3zcw+QKG0tBuKcwl3l0pQgMZsVTxJdRYaKIuE7MM8hyJl0PgHRQp+hIVv6YVx0Z7sgyQo0N4lkC8HEHyn0Nv6AQCGBH5Foeeg5+CfdxDEcWfIBahFNMXpwj5wRxkxU0Hsz+OXa+HZgU3B5P1CzEPE3nxYcrWB0iFHFSbagQkWN/Ohm7huLj4Kg9NHRFjXoXGzA71uS4Cy1D1oHDG3NoOQthgY2VJuSg9BbYpp2Y0ciJHVETcORlatfYnhgFX9G7sgh6t5VmlAg6sYJAwlSqa4qZ8JwvFek4NTbYabNOrggB2Rd8JOkk3rTrIon86mrLafbDXOfEqEczefXo/laYQz3hlwFdjBHW5HckPKyJMTyaMsjTa6JnzWoZssCvWXVDYdNYGbHQRmJI1NHcZgIBYDm6asth9/dJJFN57Fssg7DuJc5BvJfrjo77JpVA/ijJ5ZJFIVO9aDWCGKfgpnlzmjKOPtpANbk+VCv9XY/5lh//xFm4M/KpRSkxNdxWhrNf3zJ30Bc226mLWB4nTtpEs0Mt9aFI3Gu4rUvoiA5xKKSCgz3YI401RcgH07tS9qyBRyUW+mh+vCYmS/T2diQ+m+fTHCUh/W0cHnMGXZ1EIaBzpqTZmPagCAX1XOBDdz9RAAUDuyikYfpLLphAl0U3IyVmACydCQ5HSG5GToihCIC2NWMTATKWyanA+KG82jXenCHmqlqbhRTJ8PbJoKHb94HwoAwrV7Yyd8JbT2eq8z0ujy3cmW4qdXXyEAKLj9IDbhdJrRWpnM3fgvVbEDm9opU+wlmMns6QXaXm9RlymzN+n3HPy/Doxf+0ZVxCPURCrqHbE/B0xv/d++V37fITdXaW3nw1o9fAONOX9fQOagAYXSsp9vOMslKPwBLea3dNkstyoAAAAASUVORK5CYII=',
    'salvagente': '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',
    'manda': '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',
    'bacchetta': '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',
    'strati': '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',
    'nuvola': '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',
    'insetto': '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',
    'spento': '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',
    'info': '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',
    'mondo': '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',
    'sotto2': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAAAAADH8yjkAAACSklEQVR42u2awU7bQBCG/1kHhAiiSH0GTLjAC/QRyCv10KcBIXKBC1fEoX2FHhFuuCGVWLFleaaHxCG2iXfWjtsedqRIsbL6vuyu17szCaAPg9HtbHY7gkEvYSh8FhF5DqkfQ4CJpCKpTBD0wSfsT5lFmKf7IIdx1cfuHgEA7e06TVzP4QVe4AVe4AVe4AVe4AVeoIxB43m6fLW6JqqcrqWNwIArkKx4m4k0t9UIDGO4U+qBfFp+b/o8oJIhi2FYNQzr/PDbl2Gl7eGitfyudCB+/Ppzo2FjPvYiDvHimrcFuJGEq1Hgah8kcuOWtxGG03eePZinww2j/Y8WmgTxD8r1lJy+x4G4zcHZXHLtCOUyP3PNnQ3GKSsNOacX7mMdqA05p+PGR87GNa4z5JyOsdPuOagxtOfrDF34GkM3vt3QlW8zdOc3G7bBbzLo+URtDHb+kmvM4uVosPILrgEODpof2x8Z7PwV9/gqii5DR4OCH15G0dUxcPpLsadWDXb+ck+PTnEvKXNiq4WWDfb5DTCRhDmVe8xZNLXQdYPi/lnWWIXnWGza8npkKba+GxT3P+HoVRaHBrUAA4xTyZgzsa+vVgIMMI5FROIL6/ptJ8AA59dRdH1u3x9bCjSLsiZw2qzZYNZ0VHdNQD4wgNzwcD5uCHyW6QVe4AVe4AX/dc2OiLDFX8+pJqjV4brEWn2vENTqcN16sKrvoaDW6nBdFYdUFvQ/ybL1f0n8pR6YpFeDJOaBsv74GT1g9CQ9xtMIOLl7437o/HZ3gj8bN0oFitkQhQAAAABJRU5ErkJggg==',
}


try:
    apply()
except Exception as _e:
    print('patch 365: %s' % _e)
