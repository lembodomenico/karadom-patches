# 366 - convertitore video grafica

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
        return str(Database.get_config('patch_366', '1')).strip() in ('0', 'no', 'off')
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


class _Veste(object):
    """I pezzi di una finestra normale disegnati nello stile nuovo, senza cambiarne posto e comandi."""

    def __init__(self, win, S):
        self.win, self.S, self.hc, self.foto, self.font = win, S, _contrasto(), {}, {}
        k = self.k = dict(_BLU)
        if self.hc is not None:
            f, t = self.hc.get('window_bg', '#000000'), self.hc.get('window_text', '#ffffff')
            b = self.hc.get('button_text', t)
            self.k = dict(k, fondo=f, carta=f, linea=t, testo=t, spento=t, binario=f, tit=b, oro=b, verde=b)
            self.hi, self.sh = self.hc.get('highlight_bg', '#1aebff'), self.hc.get('highlight_text', '#000000')

    def car(self, n, peso='normal'):
        import tkinter.font as tf
        from moduli.ui_scale import F
        c = (n, peso)
        if c not in self.font:
            self.font[c] = tf.Font(root=self.win, family='Segoe UI', size=F('Segoe UI', n)[1], weight=peso)
        return self.font[c]

    def im(self, chiave, fai):
        """Ogni disegno si fa una volta sola."""
        from PIL import ImageTk
        if chiave not in self.foto:
            self.foto[chiave] = ImageTk.PhotoImage(fai(), master=self.win)
        return self.foto[chiave]

    # ------------------------------------------------------------ bottoni
    def tinte(self, tinta, pieno, su, vivo=True):
        """fondo, bordo, scritta, disegno"""
        k = self.k
        if self.hc is not None:
            if not vivo:
                return k['fondo'], k['spento'], k['spento'], k['spento']
            return (self.hi, self.hi, self.sh, self.sh) if pieno or su else (k['fondo'], k['oro'], k['testo'], k['oro'])
        if not vivo:
            return '#0c1038', '#262f70', '#8f9bd0', '#6b76b0'
        q = (.72 if su else .6) if pieno else (.46 if su else .30)
        return (_misto('#0a0e24', tinta, q), _misto('#0a0e24', tinta, q * .55)), _misto(tinta, '#ffffff', .35 if su else 0), '#ffffff', _misto(tinta, '#ffffff', .45)

    def bottone(self, w, testo, tinta, glifo=None, pieno=False, vivo=True, alto=34, font=None, fondo=None, piu=30, largo=0):
        """Un'etichetta o un bottone qualsiasi diventa un tasto arrotondato."""
        S = self.S
        f = font or self.car(10, 'bold')
        h = max(S(alto), f.metrics('linespace') + S(8))
        lato = int(h * .5) if glifo else 0
        gap = S(7) if glifo and testo else 0
        # la scritta sta al centro del disegno: gli spazi davanti lasciano il posto al disegnino
        sp = '\xa0' * int(round((lato + gap) / float(max(1, f.measure('\xa0'))))) if lato and testo else ''
        tw = f.measure(sp + testo)
        l = max(S(largo), tw + S(piu)) if testo else h

        def disegno(su):
            fo, bo, _t, gl = self.tinte(tinta, pieno, su, vivo)

            def fai():
                im = _tondo(l, h, S(8), fo, bo, max(1.2, S(16) / 10.0))
                if lato:
                    im.alpha_composite(_glifo(glifo, lato, gl), (((l - tw) // 2) if testo else (l - lato) // 2, (h - lato) // 2))
                return im
            return self.im(('b', l, h, tw, str(fo), bo, glifo, gl), fai)
        a, b = disegno(False), disegno(vivo)
        ta, tb = self.tinte(tinta, pieno, False, vivo)[2], self.tinte(tinta, pieno, True, vivo)[2]
        fondo = fondo or self.fondo_di(w)
        k = dict(image=a, text=sp + testo, compound='center', bg=fondo, fg=ta, font=f, padx=0, pady=0, bd=0, highlightthickness=0, relief='flat',
                 width=l, height=h, cursor='hand2' if vivo else 'arrow')
        if w.winfo_class() in ('Button', 'Menubutton'):
            k.update(activebackground=fondo, activeforeground=tb, disabledforeground=ta)
            if w.winfo_class() == 'Button':
                k.update(overrelief='flat')
        w.configure(**k)
        w._v = (a, b, ta, tb, fondo)
        if not getattr(w, '_vs', False):
            w._vs = True
            w.bind('<Enter>', lambda e: w.configure(image=w._v[1], fg=w._v[3], bg=w._v[4]), add='+')
            w.bind('<Leave>', lambda e: w.configure(image=w._v[0], fg=w._v[2], bg=w._v[4]), add='+')

    def fondo_di(self, w):
        try:
            return str(w.master.cget('bg'))
        except Exception:
            return self.k['fondo']

    # ------------------------------------------------------------ spunte
    def segno(self, acceso, tondo=False, vivo=True):
        """Levetta, o pallino delle scelte; con un po' di spazio prima della scritta."""
        S, k, hc = self.S, self.k, self.hc is not None
        h = S(22)
        l = h if tondo else S(40)
        if hc:
            fo, bo, pa = (self.hi, self.hi, self.sh) if acceso else (k['fondo'], k['testo'], k['testo'])
        elif tondo:
            fo, bo, pa = ('#1b66c9', '#8fd0ff', '#ffffff') if acceso else (k['binario'], '#6f7cc4', None)
        else:
            fo, bo, pa = ('#1f9d4d', '#7dffab', '#ffffff') if acceso else (k['binario'], '#6f7cc4', '#c3cbf5')
        if tondo and hc and not acceso:
            pa = None

        def fai():
            from PIL import Image
            q = Image.new('RGBA', (l + S(8), h), (0, 0, 0, 0))
            q.alpha_composite(_tondo(l, h, h / 2.0, fo, bo, max(1.3, S(15) / 10.0)), (0, 0))
            d = int(h * (.42 if tondo else .64))
            if pa:
                q.alpha_composite(_tondo(d, d, d / 2.0, pa), (((l - d) // 2) if tondo else (l - d - (h - d) // 2 if acceso else (h - d) // 2), (h - d) // 2))
            return q
        return self.im(('s', l, h, acceso, tondo), fai)

    def spunta(self, w):
        """Un Checkbutton o Radiobutton vero: cambia solo l'aspetto."""
        tondo, fondo = w.winfo_class() == 'Radiobutton', self.fondo_di(w)
        w.configure(indicatoron=False, image=self.segno(False, tondo), selectimage=self.segno(True, tondo), compound='left', bd=0, relief='flat', offrelief='flat', overrelief='flat',
                    highlightthickness=0, bg=fondo, selectcolor=fondo, activebackground=fondo, fg=self.k['testo'], activeforeground=self.k['testo'], cursor='hand2', anchor='w')

    # ------------------------------------------------------------ riquadri e campi
    def carta(self, w, fill=None, bordo=None, r=11, dietro=False, mx=7, my=5):
        """Il fondo arrotondato di un riquadro (dentro) o di un campo (dietro)."""
        import tkinter as tk
        c = getattr(w, '_carta', None)
        if c is None:
            c = w._carta = tk.Canvas(w.master if dietro else w, highlightthickness=0, bd=0, width=1, height=1)
            c._nostra = True
            if dietro:
                c.place(in_=w, x=-self.S(mx), y=-self.S(my), relwidth=1, width=2 * self.S(mx), relheight=1, height=2 * self.S(my))
                c.tk.call('lower', c._w, w._w)
            else:
                c.place(x=0, y=0, relwidth=1, relheight=1)
                c.tk.call('lower', c._w)
            c.bind('<Configure>', lambda e: self._carta(c))
        c._col = (self.fondo_di(w), fill or self.k['carta'], bordo or self.k['linea'], self.S(r))
        self._carta(c)
        return c

    def _carta(self, c):
        """Quattro angoli disegnati e il resto a linee: veloce a qualunque misura."""
        fuori, fill, bordo, r = c._col
        l, h = c.winfo_width(), c.winfo_height()
        c.delete('all')
        c.configure(bg=fuori)
        if l < 2 * r or h < 2 * r:
            return
        sp = 2 if self.hc is not None else 1
        c.create_rectangle(r, 0, l - r, h, fill=fill, width=0)
        c.create_rectangle(0, r, l, h - r, fill=fill, width=0)
        for a in (0, l - sp):
            c.create_rectangle(a, r, a + sp, h - r, fill=bordo, width=0)
        for a in (0, h - sp):
            c.create_rectangle(r, a, l - r, a + sp, fill=bordo, width=0)
        for n, (x, y) in enumerate(((0, 0), (l - r, 0), (0, h - r), (l - r, h - r))):
            def fai(n=n):
                q = (n % 2) * r, (n // 2) * r
                return _tondo(2 * r, 2 * r, r, fill, bordo, sp).crop((q[0], q[1], q[0] + r, q[1] + r))
            c.create_image(x, y, image=self.im(('a', n, r, fill, bordo), fai), anchor='nw')

    def campo(self, w):
        """Un campo dove si scrive."""
        k = self.k
        o = dict(bg=k['binario'], fg=k['testo'], insertbackground=k['testo'], relief='flat', bd=0, highlightthickness=0, disabledbackground=k['binario'], disabledforeground=k['spento'],
                 readonlybackground=k['binario'], selectbackground='#1f6fe0' if self.hc is None else self.hi, selectforeground='#ffffff' if self.hc is None else self.sh)
        if w.winfo_class() == 'Spinbox':
            o.update(buttonbackground='#1a2068' if self.hc is None else k['fondo'], buttonuprelief='flat', buttondownrelief='flat')
        w.configure(**o)
        if getattr(w, '_carta', None) is None:
            self.spazio(w)
        bordo = k['linea'] if self.hc is not None else '#4655b8'
        self.carta(w, k['binario'], bordo, 8, True)
        if not getattr(w, '_vf', False):
            w._vf = True
            w.bind('<FocusIn>', lambda e: self.carta(w, k['binario'], '#5fb8ff' if self.hc is None else self.hi, 8, True), add='+')
            w.bind('<FocusOut>', lambda e: self.carta(w, k['binario'], bordo, 8, True), add='+')

    def spazio(self, w, mx=8, my=6):
        """Il posto per il bordo arrotondato intorno al campo."""
        def due(v):
            v = v if isinstance(v, (tuple, list)) else [int(x) for x in str(v).split()]
            return int(v[0]), int(v[-1])
        S = self.S
        try:
            m = w.winfo_manager()
            i = w.pack_info() if m == 'pack' else (w.grid_info() if m == 'grid' else None)
            if i:
                (a, b), (c, d) = due(i.get('padx', 0)), due(i.get('pady', 0))
                q = dict(padx=(a + S(mx), b + S(mx)), pady=(max(c, S(my)), max(d, S(my))), ipady=0)
                (w.pack_configure if m == 'pack' else w.grid_configure)(**q)
        except Exception as e:
            print('[366] spazio: %s' % e)

    # ------------------------------------------------------------ elenchi
    def stile_elenco(self):
        """Lo stile degli elenchi a discesa di Windows, col campo arrotondato."""
        import tkinter as tk
        from tkinter import ttk
        n, k, S = 'KD%d%s' % (_NUM, 'h' if self.hc is not None else ''), self.k, self.S
        st = ttk.Style(self.win)
        r = S(8)
        bordo, hi = ('#4655b8', '#5fb8ff') if self.hc is None else (k['testo'], self.hi)
        a = self.im(('c', 0), lambda: _tondo(4 * r, 4 * r, r, k['binario'], bordo, 1.3))
        b = self.im(('c', 1), lambda: _tondo(4 * r, 4 * r, r, k['binario'], hi, 1.6))

        def freccia():
            from PIL import Image
            q = Image.new('RGBA', (S(24), S(16)), (0, 0, 0, 0))
            q.alpha_composite(_glifo('giu', S(14), k['tit']), (S(2), S(1)))
            return q
        g = self.im(('c', 2), freccia)
        # le immagini devono vivere quanto lo stile, non quanto la finestra
        radice = self.win._root()
        pronti = radice.__dict__.setdefault('_elenchi_kd', {})
        if n not in pronti:
            # rifatte a nome della radice: cosi' restano anche chiudendo questa finestra
            from PIL import ImageTk
            foto = [ImageTk.PhotoImage(x, master=radice) for x in (_tondo(4 * r, 4 * r, r, k['binario'], bordo, 1.3), _tondo(4 * r, 4 * r, r, k['binario'], hi, 1.6), freccia())]
            try:
                st.element_create(n + '.campo', 'image', foto[0], ('active', foto[1]), ('focus', foto[1]), border=r, sticky='nswe', padding=(S(10), S(5), S(4), S(5)))
                st.element_create(n + '.freccia', 'image', foto[2], sticky='')
            except tk.TclError as e:
                print('[%d] %s' % (_NUM, e))
            pronti[n] = foto
        st.layout(n + '.TCombobox', [(n + '.campo', {'sticky': 'nswe', 'children': [(n + '.freccia', {'side': 'right', 'sticky': ''}),
                                     ('Combobox.padding', {'expand': '1', 'sticky': 'nswe', 'children': [('Combobox.textarea', {'sticky': 'nswe'})]})]})])
        st.configure(n + '.TCombobox', foreground=k['testo'], background=k['binario'], fieldbackground=k['binario'], selectbackground=k['binario'], selectforeground=k['testo'], insertcolor=k['testo'])
        st.map(n + '.TCombobox', foreground=[('disabled', k['spento']), ('readonly', k['testo'])], selectbackground=[('readonly', k['binario'])], selectforeground=[('readonly', k['testo'])])
        return n + '.TCombobox'

    def elenco(self, w):
        k = self.k
        w.configure(style=self.stile_elenco(), font=self.car(10, 'bold'), cursor='hand2')

        def apre(e=None):
            # i colori della lista che si apre
            try:
                p = w.tk.call('ttk::combobox::PopdownWindow', w._w)
                w.tk.call('%s.f.l' % p, 'configure', '-background', k['fondo'], '-foreground', k['testo'], '-font', str(self.car(10, 'bold')), '-borderwidth', 0, '-highlightthickness', 0,
                          '-selectbackground', '#2463c4' if self.hc is None else self.hi, '-selectforeground', '#ffffff' if self.hc is None else self.sh, '-relief', 'flat', '-activestyle', 'none')
            except Exception:
                pass
        if not getattr(w, '_ve', False):
            w._ve = True
            w.bind('<Button-1>', apre, add='+')
            w.bind('<Down>', apre, add='+')
            # la rotella sulla pagina non deve cambiare la scelta
            w.bind('<MouseWheel>', lambda e: 'break')
        apre()

    def lista(self, w, voci, ora, scelto):
        """Un elenco che si apre sotto w; scelto(numero)."""
        import tkinter as tk
        k, S = self.k, self.S
        v = getattr(self, '_lista', None)
        if v is not None and v.winfo_exists():
            v.destroy()
            self._lista = None
            return None
        t = self._lista = tk.Toplevel(self.win)
        t.withdraw()
        t.overrideredirect(True)
        t.configure(bg=k['tit'])
        q = tk.Listbox(t, font=self.car(10, 'bold'), activestyle='none', exportselection=False, height=min(14, len(voci)), bg=k['fondo'], fg=k['testo'], relief='flat', bd=0, highlightthickness=0,
                       selectbackground='#2463c4' if self.hc is None else self.hi, selectforeground='#ffffff' if self.hc is None else self.sh)
        for x in voci:
            q.insert('end', '  ' + x)
        if ora in voci:
            q.selection_set(voci.index(ora))
            q.see(voci.index(ora))
        q.pack(fill='both', expand=True, padx=S(2), pady=S(2))

        def via(e=None):
            if t.winfo_exists():
                t.update_idletasks()
                t.destroy()

        def preso(e=None):
            s = q.curselection()
            via()
            if s:
                scelto(s[0])

        def sotto(e):
            q.selection_clear(0, 'end')
            q.selection_set(q.nearest(e.y))
            q.activate(q.nearest(e.y))
        q.bind('<Motion>', sotto)
        q.bind('<ButtonRelease-1>', preso)
        q.bind('<Return>', preso)
        q.bind('<Escape>', lambda e: (via(), 'break')[1])
        q.bind('<FocusOut>', via)
        t.update_idletasks()
        l, h = max(w.winfo_width() + 2 * S(7), q.winfo_reqwidth()), t.winfo_reqheight()
        x, y = w.winfo_rootx() - S(7), w.winfo_rooty() + w.winfo_height() + S(6)
        if y + h > w.winfo_screenheight() - S(40):
            y = w.winfo_rooty() - h - S(6)
        t.geometry('%dx%d+%d+%d' % (l, h, x, y))
        t.deiconify()
        t.attributes('-topmost', True)
        t.lift()
        q.focus_force()
        return q


def _cursore(v):
    """La classe del cursore nuovo: si usa come quello di Windows."""
    import tkinter as tk
    S, k, hc = v.S, v.k, v.hc is not None

    class Cursore(tk.Canvas):
        def __init__(self, padre, from_=0, to=100, resolution=1, command=None, length=200, **o):
            self._cv = False
            tk.Canvas.__init__(self, padre, width=length, height=S(24), bg=str(padre.cget('bg')), highlightthickness=0, bd=0, cursor='hand2')
            self.da, self.a, self.passo, self.fai, self.v, self.su = float(from_), float(to), float(resolution or 1), command, float(from_), False
            self._cv = True
            self.bind('<Configure>', lambda e: self.disegna())
            self.bind('<Button-1>', self._tira)
            self.bind('<B1-Motion>', self._tira)
            self.bind('<Enter>', lambda e: self._su(True))
            self.bind('<Leave>', lambda e: self._su(False))
            self.bind('<MouseWheel>', lambda e: self.set(self.v + (self.passo if e.delta > 0 else -self.passo)))

        def _su(self, s):
            self.su = s
            self.disegna()

        def get(self):
            return self.v

        def set(self, x):
            x = max(self.da, min(self.a, float(x)))
            x = max(self.da, min(self.a, self.da + round((x - self.da) / self.passo) * self.passo))
            if x != self.v:
                self.v = x
                self.disegna()
                if self.fai:
                    self.fai('%g' % x)

        def configure(self, cnf=None, **o):
            if self._cv:
                for n, c in (('command', 'fai'), ('to', 'a'), ('from_', 'da')):
                    if n in o:
                        setattr(self, c, o.pop(n) if n == 'command' else float(o.pop(n)))
                        self.disegna()
            if cnf or o:
                return tk.Canvas.configure(self, cnf, **o)
        config = configure

        def _tira(self, e):
            r = S(10)
            self.set(self.da + (self.a - self.da) * (e.x - r) / float(max(1, self.winfo_width() - 2 * r)))

        def disegna(self):
            l, h, r, b = self.winfo_width(), S(24), S(10), S(8)
            if l < 4 * r:
                return
            self.delete('all')
            f = (self.v - self.da) / float(max(1e-9, self.a - self.da))
            x = int(r + (l - 2 * r) * f)
            hi = v.hi if hc else '#38b6ff'
            self.im = [v.im(('r', l), lambda: _tondo(l, b, b / 2.0, k['binario'], k['testo'] if hc else '#4655b8', 1.2))]
            self.create_image(0, (h - b) // 2, image=self.im[0], anchor='nw')
            if x > b:
                from PIL import ImageTk
                self.im.append(ImageTk.PhotoImage(_tondo(x, b, b / 2.0, hi), master=self))
                self.create_image(0, (h - b) // 2, image=self.im[1], anchor='nw')
            self.create_image(x, h // 2, image=v.im(('p', self.su), lambda: _tondo(2 * r, 2 * r, r, '#ffffff' if self.su or hc else '#dfe6ff', hi, S(25) / 10.0)))
    return Cursore


_NUM = 366
_DISEGNI = {'': ('note', '#2ee6a0'), '': ('occhio', '#38b6ff'), '': ('salva', '#ffb340')}


class _Tk(object):
    """Il tk di sempre, col cursore nuovo."""

    def __init__(self, vero, cursore):
        self._vero, self.Scale = vero, cursore

    def __getattr__(self, n):
        return getattr(self._vero, n)


def _tavola():
    """I colori della finestra."""
    hc = _contrasto()
    if hc is not None:
        f, t = hc.get('window_bg', '#000000'), hc.get('window_text', '#ffffff')
        return dict(hc=True, bg=f, barra=f, card=f, bordo=t, bordo2=0, testo=t, dim=t, campo=f, campo_fg=t, sel=hc.get('highlight_bg', '#1aebff'), sel_fg=hc.get('highlight_text', '#000000'),
                    verde='#35e07a', rosso='#ff6b6b', blu='#38b6ff', viola='#c99bff', grigio='#8f9bd0', btn_fg=t, giallo=t)
    k = _BLU
    return dict(hc=False, bg=k['fondo'], barra='#151c5e', card=k['carta'], bordo=k['linea'], bordo2=0, testo=k['testo'], dim='#b4bdea', campo=k['binario'], campo_fg=k['testo'], sel='#1b66c9',
                sel_fg='#ffffff', verde='#3dff7c', rosso='#ff6b6b', blu='#38b6ff', viola='#c99bff', grigio='#8f9bd0', btn_fg='#ffffff', giallo=k['oro'])


def _bella(F):
    """La finestra di prima con gli stessi pezzi, ridisegnati."""

    class Bella(F):
        def _costruisci(self):
            import tkinter as tk
            v = self.v = _Veste(self.win, self.S)
            self.tk = _Tk(tk, _cursore(v))
            F._costruisci(self)
            self._testata()
            self._campi(self.win)
            # la colonna dell'anteprima prende sempre il suo posto: i nomi lunghi dei brani non la schiacciano
            sx, dx = self.win.winfo_children()[1].winfo_children()[:2]
            dx.pack_configure(side='right', before=sx)
            self.l_info.configure(width=1, height=2, anchor='nw')
            self.l_uscita.configure(width=1, height=2, anchor='nw')
            for e in (self.l_info, self.l_uscita):
                e.bind('<Configure>', lambda ev: ev.widget.configure(wraplength=max(100, ev.width - 4)))
            self.b_stop.master.winfo_children()[-1].pack_configure(padx=(self.S(10), 0))
            # larga quanto la scheda piu' larga, qualunque sia quella aperta
            self.win.update_idletasks()
            tk.Frame(sx, bg=self.C['bg'], width=max(p.winfo_reqwidth() for p in self.pagine.values()), height=0).pack(side='bottom')
            # la scheda piu' alta non deve far cambiare misura alla finestra
            self.win.update_idletasks()

        def _testata(self):
            import tkinter as tk
            S, v, k = self.S, self.v, self.v.k
            b = self.win.winfo_children()[0]
            for c in b.winfo_children():
                c.destroy()
            h = S(58)
            cv = tk.Canvas(b, height=h, bg=k['fondo'], highlightthickness=0, bd=0)
            cv.pack(fill='x')

            def disegna(e=None):
                l, hc = max(10, cv.winfo_width()), v.hc is not None
                cv.delete('all')
                if hc:
                    cv.create_line(0, h - 1, l, h - 1, fill=k['testo'], width=2)
                else:
                    cv.create_image(0, 0, image=v.im(('t', l), lambda: _sfuma(l, h - S(2), '#1b2478', '#0f1450')), anchor='nw')
                    cv.create_image(0, h - S(2), image=v.im(('l', l), lambda: _sfuma(l, max(2, S(2)), '#00e5ff', '#7c4dff', True)), anchor='nw')

                def icona():
                    q = S(38)
                    im = _tondo(q, q, S(10), k['fondo'] if hc else ('#9b5cff', '#5b2fb8'), k['testo'] if hc else '#d9c2ff', 1.5)
                    im.alpha_composite(_glifo('video', int(q * .64), k['oro'] if hc else '#ffffff'), (int(q * .18), int(q * .18)))
                    return im
                cv.create_image(S(16), S(9), image=v.im(('i',), icona), anchor='nw')
                cv.create_text(S(66), S(19), text=self.testo_di('Convertitore video karaoke'), fill=k['testo'], font=v.car(15, 'bold'), anchor='w')
                cv.create_text(S(66), S(42), text=self.testo_di('MP3 o MIDI con il testo  →  video MP4 per YouTube, social e monitor'), fill=k['tit'], font=v.car(10), anchor='w')
            cv.bind('<Configure>', disegna)

        def testo_di(self, s):
            return F._costruisci.__globals__['_t'](s)

        def _campi(self, w):
            for c in w.winfo_children():
                if c.winfo_class() == 'Entry':
                    self.v.campo(c)
                    c.configure(font=self.v.car(10))
                self._campi(c)

        # ------------------------------------------------------------ i pezzi
        def _btn(self, parent, testo, colore, cmd, grande=False):
            import tkinter as tk
            b = tk.Label(parent)
            s = testo.strip()
            b._dati = dict(testo='' if s == '…' else s, tinta=colore if not self.C['hc'] else '#ffffff', glifo=self._glifo(s), pieno=grande and colore == self.C['verde'], alto=48 if grande else 34,
                           font=self.v.car(13 if grande else 10, 'bold'), piu=44 if grande else 28)
            b._on = True
            b.bind('<Button-1>', lambda e: b._on and cmd())
            self.v.bottone(b, **b._dati)
            return b

        def _glifo(self, s):
            t = self.testo_di
            return {t('GENERA VIDEO'): 'video', t('Annulla'): 'via', t('Apri cartella'): 'cartella', '…': 'cartella'}.get(s, 'cartella')

        def _attivo(self, b, si):
            b._on = bool(si)
            self.v.bottone(b, vivo=b._on, **b._dati)

        def _card(self, parent, titolo=None, icona=None):
            import tkinter as tk
            C, S, v = self.C, self.S, self.v
            fr = tk.Frame(parent, bg=C['card'])
            if titolo:
                g, c = _DISEGNI.get(icona, ('punto', '#38b6ff'))
                t = tk.Frame(fr, bg=C['card'])
                t.pack(fill='x', padx=S(14), pady=(S(10), S(4)))
                c = v.k['oro'] if C['hc'] else c
                tk.Label(t, image=v.im(('g', g, c), lambda: _glifo(g, S(22), c)), bg=C['card'], bd=0).pack(side='left', padx=(0, S(8)))
                tk.Label(t, text=titolo, bg=C['card'], fg=C['testo'], font=v.car(12, 'bold')).pack(side='left')
            d = tk.Frame(fr, bg=C['card'])
            d.pack(fill='both', expand=True, padx=S(14), pady=(S(2) if titolo else S(10), S(12)))
            v.carta(fr)
            return fr, d

        def _riga(self, parent, etichetta, largh=13):
            r = F._riga(self, parent, etichetta, largh)
            for c in r.winfo_children():
                c.configure(font=self.v.car(10, 'bold'))
            return r

        def _menu(self, parent, k, voci, cmd=None, largh=26):
            import tkinter as tk
            mb = F._menu(self, parent, k, voci, cmd, largh)
            v = self.v
            mb.configure(bg=v.k['binario'], fg=v.k['testo'], activebackground=v.k['binario'], activeforeground=v.k['testo'], highlightthickness=0, bd=0, padx=0, pady=0, font=v.car(10, 'bold'),
                         width=max(largh, max(len(x) for _c, x in voci) + 5))

            def apri(e=None):
                m = mb.nametowidget(str(mb.cget('menu')))
                nomi = [str(m.entrycget(i, 'label')) for i in range((m.index('end') or 0) + 1)]
                v.lista(mb, nomi, str(mb.cget('text')).replace('▾', '').strip(), m.invoke)
                return 'break'
            mb.bind('<Button-1>', apri)
            mb.bind('<space>', apri)
            for e in ('<ButtonRelease-1>', '<B1-Motion>'):
                mb.bind(e, lambda ev: 'break')

            def posto():
                if isinstance(mb, tk.Misc) and mb.winfo_exists():
                    v.spazio(mb)
                    v.carta(mb, v.k['binario'], v.k['linea'] if v.hc is not None else '#4655b8', 8, True)
            mb.after_idle(posto)
            return mb

        def _spunta(self, parent, k, testo, cmd=None):
            import tkinter as tk
            C, v = self.C, self.v
            b = tk.Label(parent, text=testo, compound='left', bg=C['card'], fg=C['testo'], font=v.car(10), cursor='hand2', bd=0, anchor='w')

            def ridisegna():
                b.configure(image=v.segno(self.o[k] == '1'))

            def clic(e=None):
                self._cambia(k, '0' if self.o[k] == '1' else '1')
                ridisegna()
                if cmd:
                    cmd()
            b.bind('<Button-1>', clic)
            ridisegna()
            self.vars[k] = ('spunta', ridisegna)
            return b

        def _seg(self, parent, k, voci, cmd=None):
            import tkinter as tk
            C, S, v = self.C, self.S, self.v
            f = tk.Frame(parent, bg=C['card'])
            bt = {}

            def ridisegna():
                for x, (b, t) in bt.items():
                    v.bottone(b, t, '#38a0ff' if self.o[k] == x else '#6f7cc4', None, self.o[k] == x, alto=32, piu=22, largo=40)

            def clic(x):
                self._cambia(k, x)
                ridisegna()
                if cmd:
                    cmd()
            for x, t in voci:
                b = tk.Label(f)
                b.pack(side='left', padx=(0, S(4)))
                b.bind('<Button-1>', lambda e, x=x: clic(x))
                bt[x] = (b, t)
            ridisegna()
            self.vars[k] = ('seg', ridisegna)
            return f

        def _colore(self, parent, k, campioni):
            import tkinter as tk
            C, S, v = self.C, self.S, self.v
            f = tk.Frame(parent, bg=C['card'])
            q = S(28)

            def pallo(c, on, altro=False):
                def fai():
                    im = _tondo(q, q, q / 2.0, C['card'], C['testo'] if on else C['card'], S(2))
                    d = q - 2 * S(4)
                    im.alpha_composite(_tondo(d, d, d / 2.0, c, '#8f9bd0' if not C['hc'] else C['testo'], 1.2), ((q - d) // 2, (q - d) // 2))
                    if altro:
                        im.alpha_composite(_glifo('tavolozza', int(d * .7), '#ffffff' if sum(_rgb(c)) < 380 else '#000000'), (int(q / 2.0 - d * .35), int(q / 2.0 - d * .35)))
                    return im
                return v.im(('o', c, on, altro), fai)

            def ridisegna():
                ora, noti = self.o[k].upper(), [c.upper() for c in campioni]
                for c, w in zip(campioni, caselle):
                    w.configure(image=pallo(c, c.upper() == ora))
                mio = ora not in noti
                altro.configure(image=pallo(self.o[k] if mio else C['campo'], mio, True))

            def prendi(c):
                self._cambia(k, c)
                ridisegna()

            def scegli(e=None):
                from tkinter import colorchooser
                r = colorchooser.askcolor(color=self.o[k], parent=self.win)
                if r and r[1]:
                    prendi(r[1].upper())
            caselle = [tk.Label(f, bg=C['card'], bd=0, cursor='hand2') for _c in campioni]
            altro = tk.Label(f, bg=C['card'], bd=0, cursor='hand2')
            for c, w in zip(campioni, caselle):
                w.pack(side='left', padx=(0, S(3)))
                w.bind('<Button-1>', lambda e, c=c: prendi(c))
            altro.pack(side='left')
            altro.bind('<Button-1>', scegli)
            ridisegna()
            self.vars[k] = ('colore', ridisegna)
            return f

        # ------------------------------------------------------------ schede, stili, avanzamento
        def _pagina(self, c):
            F._pagina(self, c)
            ora = next((x for x, p in self.pagine.items() if p.winfo_manager()), c)
            for x, b in self.tasti_sch.items():
                if not hasattr(b, '_nome'):
                    b._nome = str(b.cget('text'))
                self.v.bottone(b, b._nome, '#9b5cff' if x == ora else '#6f7cc4', x, x == ora, alto=36, font=self.v.car(11, 'bold'), fondo=self.C['bg'], piu=24)
            self.contenitore.pack_configure(pady=(self.S(8), 0))

        def _disegna_stili(self):
            C, v = self.C, self.v
            F._disegna_stili(self)
            for cod, (t, l1, l2) in self.tess.items():
                on = cod == self.o['stile']
                bg = C['sel'] if on else C['campo']
                t.configure(highlightthickness=0)
                v.carta(t, bg, '#8fd0ff' if on and not C['hc'] else C['bordo'], 9)
                for x in (l1, l2):
                    x.lift()
                if not getattr(t, '_premi', False):
                    t._premi = True
                    t._carta.bind('<Button-1>', lambda e, c=cod: self._usa_stile(c))
                    t._carta.configure(cursor='hand2')

        def _barra(self, q):
            v, c, S = self.v, self.cv_bar, self.S
            c.configure(bg=self.C['card'], highlightthickness=0, height=S(14))
            l, h = c.winfo_width(), S(14)
            c.delete('all')
            if l < 3 * h:
                c.bind('<Configure>', lambda e: self._barra(getattr(self, '_q', 0)))
                self._q = q
                return
            self._q = q
            c.create_image(0, 0, image=v.im(('q', l), lambda: _tondo(l, h, h / 2.0, v.k['binario'], v.k['linea'], 1.2)), anchor='nw')
            w = int(l * min(1.0, q / 100.0))
            if w > h:
                from PIL import ImageTk
                self._fb = ImageTk.PhotoImage(_tondo(w, h, h / 2.0, v.hi if v.hc is not None else ('#35e07a', '#1f9d4d')), master=c)
                c.create_image(0, 0, image=self._fb, anchor='nw')
    return Bella


def apply():
    if _spenta() or not _versione_5312():
        return False
    import moduli.convertitore as mc
    C = mc.ConvertitoreKaraoke
    if getattr(C, '_ver366', None) == _VER:
        return True
    g = C.show.__globals__
    if '_Finestra' not in g or '_pal' not in g:
        print('[366] manca il convertitore video nuovo')
        return False
    if '_o366' not in g:
        g['_o366'] = g['_Finestra']
    g['_pal'], g['_Finestra'] = _tavola, _bella(g['_o366'])
    C._ver366 = _VER
    print('[366] convertitore video: grafica nuova')
    return True


def revert():
    pass


_GLIFI = {
    'note': 'iVBORw0KGgoAAAANSUhEUgAAAFkAAABgCAAAAABTFYEWAAAE80lEQVR42u2ZzW9UVRjGn/ecW5Tw1ZQifoLETAcEEk21MyhtE2NM2Ljxg5UbF8Zo4sIQl/4L7vwKuDBRMJHEhcTERUFmasAILQWEEDGo4aPW0A8o6NxzzuNi2plpmXvuvXOnK7mbWcw5v3nue8553/c5A7TpERUEABBse+PAJXNuN6QtVFG0AFS+sLOYWwYAfFXaRQ3yxf5CjwLgqMTqS9IOqu4pDBZ6NABLJQIAbD0aNermwkAxpxqpcwOyUDt6Cv2LtGYg17TmiwOFvDSnpibXtOYLg305BcCgKTUVuU7tGyjkdLTWVOT6au3oL+YknpqIXNe6o7+v2R5oiVzfA8WBvp4U1BiyEgsg2FIY7MuJf7XSkZXDsnwxXQQS/uT2z847kjShdUz/RCrGM9Mkw9aoJBn1iqKP9VaCLBGQqCA/ePGebMlbRX3RoTOuWCSZWbeAwlI9d8mNCxS0l+pY21Lt00xrKDqQKddOzXTUooGJkfIPt4+3izxPHR8plU9PApukHWQ6KqWB8dFyeew6ABXYjswrWIvAidLw6DQApeiccdn2xjz12khp+PTkPNUtGBO0HtfRUnksgpqeXKOeLJfGpqOp6ci1CJwsD49N+anJyfWddTQRNRl5nnp1pDQcF4FUZFap5cRaE5Nl/ERp+NRMOmo8mVJ5qTSdnppEc3jkppbU1CRZVFaJM5ZLUVMc71bY/yk5aFMbL4JF3XjQjpsN2Ln+JWiAB9m51gL337dcZq9NGCjdLrJy9t4XXiw83Alw8tej3/zoYhd2Q4WOjrPrvZ2/Rsc7F0iSrupnfnr5Met1QAnJGk//TNrQOkc6Z0NHjlXaQA7w2i2GttFRWRvj2hKRA7xFmsVuzWYna+ymsZF+sPUzqOyWfU7UUpxu9ekKn7CWyYF7ZafRS5GRrNpDWYpcp9n7FHQKskhCEy/YBZs0iypFRwCiY+YAgEMxxvAHDXc7DljeIZXbJj5RiQs2JSOLstjwfH/+gZVy48qZoaEJfwwBrFyb6JJCAcX9M/XzM7F3a6f3DArWzdDF3/ZorPnQkSY01jlrQkP+8+Ut0kfunvKT/62Ct52mMw0DXTj3GU1e8aeP7PiXArQtHt4WSuMdjAS0MU3q7DU4n62/oqDs1m+7TccdN1RxK3OGno6PHFWC1V+vNUH6PuCI9yJXvofGxwyjwxWVnwXrZ1xkoJ0b7wJ6nWF6MjT2RisK+QGAA9EDfGQludsmQrSzNzcINt7w7B5ftdJ4n5Xm0yrcA423adkSWbQeav66FR4SDRz0hNlfYZV0n22musKTnSLAuVY1AwqPjDBcFEsb8vh6KACTvsMf08kodB3kglbGhuT+1dV6EmYgQwFvXiYZhsYYE4Yk/3h9vlDFkKe7vWlYBOveG61POPFuF1R1gkx2ehPP1c0z4nWE2kI9UXx84yre+P3ssVFAz+cy7wpanlJxpUMW5JygNlr94ktZDhecjjGxNKKCQCulg0CJqY1WQ/42oJSg2tGZajEyC6y073Q7V8ll6PwO+FLWoSwtpSeLGu6M7Q58VuOTKNEhP88AhqjV55qjDX/rUpLJeW/9uxnacPrJjLZcozhxZzYMOTmYJRZz6O2LOxljeb63DaZcY81HJK21VcNoSe7ryqx4LhsWvrhe1zz11bOZrz6k3uU+uuu5LQ+txOzl84e/uwjtMv5z9R+EW1dhoTwQHAAAAABJRU5ErkJggg==',
    'occhio': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABACAAAAADAXy3SAAADt0lEQVR42r1Y32tURxT+ZuZuYt2lZKOFhMWIKMVQg1QEUzC0EKhPvuiDYkTwDwjqP+GLxTdBaF8EtU8+6GNAqFvBBsUojVit4q9EBStZym4kuTPn60OyxE32nr279npeZ+acOWfmnPOdz0AVYxEAfLH162+2bNlY/DLXhcX437l/nj178PjpBwAOQl2DtugQgMK3e/cMlbrXLC7M/jl5c6q6vKsDMc4APQcuzpAkxfsQREhSJATvhSQ5c/FAz/LWttUDGDn/mqTEPiypaxAJPhaSr8/vBdCuCQd0j5VJBh+oyNJyeawbcG2otxa549OkeGFLES/k9PEcrE2rPwL23yW9Z0rxnry7H4jSXn/bFVIPzdpQkVe2pXLCAeNzDG2pJ8kQODee4iUilK6Rnh2IJ6+VWoTJOIzOMBZ2JBJzZlT9sNbiVGDMjiVmOKU8hIU5Rwn8BAnCcwY2SX/+aqvwiIi0CtPVfHMLFsUyF7XbxUt5Jz7WvFxkudjMgsWG21r4gyfJ+UplntSzJObt3hUL9Se3LEwM+8Q/RnF4ef3Gw7dVFPoGvx8dQLCJv8VHt/ZVjaxqLF0Tyv0DeedIYWV74cgdMig+TOQa7ZsIlxT9ntWTEeCcs8ZY5xwQnawq6RjzEiLTkL+nVf2PdjU2FeMMdj1WLZz+OKcjHFX1T/WvrQAR+qdUC2MrZyyGakGS4/+kr1mFidD3JPkdJNR21L+ScevuJ99FfG1n8woWYWctuSN53l+3HFWHs2qATiDX/DvmcEIN0tml4u3wndIavdxzSfXROHdPFNdlGA6AdZPKPTwPJZf4CIfVo5POAhGOKZsCX603iSlrzPpXSr55HkMEW3ghWk7+rHVBh1+0/JfneWtlfECsgizLRulQxtxQwKeVzeOC0vugVHjhbt2D3dROh/clXFCCSOH8JihQxGJgXrMQeAELWocSzvVqANygt0JVwUJ6vNeZWPvrqs6wSrrzugeFLu20mMuZP7Kd/ckqLggG9W86CO20PTObbaK9yNvsS0XmxQ4Ow2q5nvrUcp15w8m+ZbZs+n931vSHVqpYJrDlaCMw6gB4PUoPvGAiXFage9vQcXE1dPz/wW9XHfy2Bd9/++tNDfn+7T+0gu9//FhdU6TTDSC1SqWWYgDZ0HzEyXaEyn4IzH6MzX4Qz55KyJ4M+Qx0TvaEVPaU2mcgBbOnNdskZkc6IGbr1HLxYAO1XFf9EbV8sKhTy2nI8ZE9O5qS49OTv7cmx00b9P5XPcv0fuVdenr/PzMwsdAk53asAAAAAElFTkSuQmCC',
    'salva': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAAAAADH8yjkAAACyklEQVR42u2aS2sUQRDH/9UzHsy6kxcEBC9eFg+Cl7iXCBGSHPIdzCXfQw/6SdwkmIMBLyqIqIcsIRH8AJ4CETYQNg9hIct0d3nIzrqT7Xn1zN66bvugflM1/66Zqm6AgNV3xyGXMn32ZYPgwWCE4C1XYt8ewTcARP2AldRlvWsl+axpJLS4X00EIXdNhBWWXJFJI+H9AKDLWTLhhHUVV59IoPDmM/9lWBvxNGkBAMo7Xz/yZew3AGC6enJF1gjBjz/MKc9MGAR4cQ+lrNkd3MuxLEWAWRJkb34yIQLMgMpEkEyoCJBMyACkZyYPIRUgRIZ8RCYhkunlw8txmQqN2p0U/2EPQo8QZPPzmFrTAEI3Xj+rpQB6+69+ZxKSUySocZpVIU4blJWlZICHPb5OL3HXvBd/jN0meCkAQq2jMwqh1p0aUrWUJZPCJv2j9XNPAYCn5j42dMUpiscQ8r5f7U0ez9KLDJm+WUqVaftlTKajatUCgBLfq1xoo4RP81oATN0KS0UsS0v9GwVqP9WBziixOuF7JX71ZhkAyM+QneVjVN+NrqzqdTAW26QAcAAHcAAHcAAHcICCvVty/17ADRcHeFAFAMn/TgAQKXi1vPnTPQXBXABAzM83nt73cwJk5+fWDyTMOkzvpoRgu+g8ZzuIOZi5GEx4TAAS9TbLUOUfR6lQcrsuKCdAYKf4HK/PO/81nw7wsMyhzUxwedhOjQCMQtm0eqfmzXwrmZS/SBYLXNCiryhXqZhasBntEBamctYi4VuWHeHKtQM4gAM4gAM4gAM4QHYLNdwVI/sdO5OPISCMWiBGaAsw+YgANO8PWiDiacsQjD5MG9YU2BFMPiSdPGCa2B1m+iMOB4Py0WbF2t9tHxqHtPJVeROLQHmrwFZVBzdMjWGrsqMnhl1CqfigLkAIWpOKoBWAAALWdsse/zF0tce7awDhH6H2x1GtbTFyAAAAAElFTkSuQmCC',
    'video': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABcCAAAAAC0S+8yAAAFhElEQVR42u1ZW2xUVRRd55ybtsirGh6BxgopbTWABQ2tTS3TEogk6gfRVCGiED7USPwhKpr4IEqMkmhsjKhRiwFNTFD8ADFQqIXKU6BSHhbUAC3BVhGK0Jbec87y496ZTufOMNPafpjM+ppkbvY6d6+9195nBhgESMcBgGElK2vbbVfT27lQGDQI5QgAonDJupOaHi5UDRKDUI4EgFurPjhqSFIbS1pNPh5hEAMOLqS1AMbdVVl+53AABkL40Yy8PrNZ2P9wcukoABhZ9uK2P0lSu8YyCi6/CL9C/99ACqEBONPKK0pyAFgrZG8UUgIg/ilok3bAiqJgyefNJGldHXVyq13jf9R8CM4AFc1ZUH24myS1NlHBjatJ8o9DXo7sWp/ASVVRGgPccncoNGMEAEMpeivRWqGExNWfd9Xvw5lsCkgRUlowxaQrBQAjSldubQ8qarRLkj2N7z+cCwDYRk3S6mmQKbyBkEJbwLmjrLLkNl/R3pPTUkkAv+354cdmAEJR6h3zCMA4oWPJVA4rmvfYJ78kVrR107MzMwHAURKAQjEtSc1vvTcQCU9uLYCJsyrKp2YB0ELIqO8tFYC/j9TvauwAoLynAQgOOzHJSlC0FVxJIEK4jbIrX6u7FK+NSJJd+9fcP85zOhl9SoUNdEkazolrSH7wrOIVm9sSBrf8Zv4k/+nYFDhYQk3S5Wo4MSILKbS1cArLKksmBxSNBvNHnUEGtQ3KaLG7J4MCAnNg4rTRpEc+atIk2UfRONg7F3DiKCicjCM0pGVnLmQkLxIAxj+w5kAXSbqu4Y1hNfllAWKyLLxAr9MlqbkonB8FIDv0yo6LCZMeB8ay49UR6K0tvx9HhV4+QkPSZY3HLwRyl29qJUmTLC99oMnmRYASgFAOADhFy79uiZyApzN9m1l1JW4bJSWzmqwtDUsxZXGN77DGL7WeAkhAORtJN8YYTeSMSfJkaNbmABMefOdgV6zDWpMPCeBdXrcB1724/aX7PiW1SSFP7dW1Hb560afs5n5HApjHSCqM1iR5be9b88cAQHkd6doUKIIOq0m2z4AEsMV7wmrXktTHPl442e9RBSw+nUKeAupZkuZE9WSvDS4w8u25r56a5nm4ZwBKYPSqK7Qm1boKO+y5r56eruC3mUuS1nZ8/0Lp8F7XjTgXCtanIkVvabR999w9wwEgHKfLq9mfAED1NUYAQgEVu5PlKVwaHbtXzxsTG+iUZxzX8x1HxB+YUE+23KhU/Zl5+L0FE+M57DrfXJfGn55COQoQb3bZBEm3JO3JzxZP8ZwuYN+o8o1jQ3A8RBx2YXVDj02k6NmNzxRlAIBS8VIgJhy/mQJWnr29O3rCCSFpAIydFZpdNCwwD2iFAnDxYP2uxs4+MzOI7d6aYYt7F2J/rI2OctjopIcVfSOoaBAOds711ow5B0R49aRF1tR7K2blBMaaJR0p0XOioe5gCwApaU2SvarUXzO2QYYXlcJl639N2KM8VfNEfiJF4+GmFq9QL431FK36sMkNzMyAon368UZwVGfDo1ZCmOyi2gkzQ7On+5cJ6cQ23OXD9fVHLwEyE7TouyclgiEcLKMmabhnS8ItyG3d/HyxHOhFaMrxDIrImhynIii6G3+/prIyJS37E727ocYFhDxE4/V8PwZyitiZreCYwlIjvb0r4VnswGDyxgsoM3+rHVB+k4O85oBoGfhlNqnEIyUwmPf+OHYPgENNgDRBmiBNkCZIE6QJ0gRpgjRBmiBNkCZIE6QJ/j8EHLKbPmAlgKvdQ3UXJy5LUJw/w6EiYJMElbtRmCEiEOsASDHmPF0OAXrYkOEJPbszpZ/w+wVrNFvz4P9NUNY0FG9QlxduA4WRK/Z1DOpPdvavHUsFJP4FL3YGkZfQA1cAAAAASUVORK5CYII=',
    'via': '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',
    'cartella': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABICAAAAAAsDK+/AAADKUlEQVR42rWYvWsUURTFz3tv1hAQVCxiYSMpRKImfmBnIyJWib2VRjDY2BjFNFY2/gWKqKCFWOWjs7ERPyoxWROwCAEhEtRKCRrnvXssdmZndrPOzs6+d6qFnbm/ueedd+cD0Dj17ItlZ/16OxUhQj8yuPmbRXozBqP6IUyTVv5b3lluXgFM9fonYusKO7Dk45192PScliRdZ5GkWH48Xt2mdZGiyxeSjLl5tapNyhoA2Frt+O/AMEQDEI0n139FtgqBJB2XO/9Zm3ENB8Vy6WQ1mwoBwJk1xnmbihWpHgEqwr4FimscxKe7Smyr9hIEIHpl5H8nONy+q5wBQDGrn7UUmPHj/dzGtgO6WAStcTa1ybKbvl/b1kM3ABBhaD61yRYrJu9A9wqAAdI0dZOLeb6thxIAaJ2lqYusvFO6ZwAQYd9CmQ4o/DvcYpIut1us2Ri/tV5mMkjtAFTLpZWT07x3f3/hSrmZi86A2NHWe0kJzM+V4kO+gZ3MLS2nCkdRZGudV6+XsVXYorAkoOKdpdmfUslPdgQYuGqAGMkUskzuG5HINoBSDgODlQCRTc7btds4APxpYVwbQJHnLp/YW9GkQUSAwaNGA/br6wd141p2stI7HtKj/lyHyQOUVi8YWycVlU6LRC4WTrXMIoNJbonHDpyzJ/OzSKIb0t9TYvsUppnOAQyPHVQG8Eo4rfMb7IJyXutDqaEMoJwZLzu9y2tL59oZG6FngGBVh3QIxMsM4MyEd4eMe6GzDI0GcGjpg845pH07JFhwOqhDnM9q8uhh7w6p5aXmQ1IYh+acSQHUE1C+HZJZpK5oHD1C492hReWagIkwDqWL7FSIDM1B0qqbI6P+M1RfVEwBv0M4NO9ME7AngEMyByYvgUCsIt8N6PoxYfP9oOa7fpIh+L+F5TPEgABR9UUlIQGNDIUDJBkKBmjMoZCAJEPBAGmGQgGaGQoGSDMUCtDMUCBAlqFQgGaGAgGyDIUB5DIUCJBlKAwgl6EggHyGwgByGQoCyGcI0PTfwKcsQ4DegOcHIqtmswwBuET6/HpA4dpQ67e3yTXxSJA/rw61LOw/IxJ/yJuTUD4AAAAASUVORK5CYII=',
    'tavolozza': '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',
    'giu': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAAA0CAAAAABQ7GIFAAACHUlEQVR42rWYy05UQRCG/6pu1oRH8FlYuvM5WCiZEEIIjgbRcAkhE4KGoATIZDQ8AxuehA0rE3dsqqnfxRwj4lzOpbsf4PvqP93p6lPA4uDeWWT5/WARWLplwXW7FA5fmQrKLKYXi/JzSUrxAfKXWETJZXrnXg7vfhf8ZQrFBCm+hQ5ppc6QcajQhetSBuP1gkIk/ihjMH6PIoBKGJUwGEdBFABUtIDBONIxH1DNv9PGoar+OU0iepXXYLzSpzeEqlzmNBgv5W/94wy4yGcwXuD5DSqK81wG4zn+v6FF8S2PwfgVkzqAKM5yGIxnmNxh8him8wFRnHY1GE8xvUOK4ks3g/EzZnVgUZx0MRhPMLvDdzPM5wMScNzWYDxGmPuCkIBBO4NxUIMPSMBRG4PxqBa/raE+H5CAw6YG42FtPiABB80MxoMGfEAC9psYjPuN+JUh1XzWe+JeQz4gAbt1Mxh3G/MBCfhEq5HBjR9b8AEJ2KmTwbjTil8Z5u2DJ35oyQckYnteBuM2Yus/GAl4P3Mf3Piudf1Vhv6Mr+SJ/Q71VxmmGzyx36n+KsPWFIMnbnWsvzJsTjR44mYGPiARGxMMnriRhT/FkJEPSMT6M4MnrmfjA4hY+8fgiWvI+QcvEb0nBk/s5ax/nKHHx8rgj+wh+wQiYrXK4ImrKDDhiHhDT2RyvkaRCUrEipGkraDQhCZg+ebh4WYZTaYnvwGmH2RojfGLRgAAAABJRU5ErkJggg==',
    'punto': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAAAAADH8yjkAAAEQUlEQVR42rVaz2tcVRg997uTyQ8Ck1qkXSQ2AR1SW0olgohWslEaSJouAooiaoLporv0j9CldqeCK0skxI0LXRVCo4itQ6A0SZkIjU6UFgrNlElMMvd+x0U6+TXJzJuZd8/2wTnzffd7b9473zGoDBFVAN29Z9I9JzpSzUlsbeZXHz3Izt9f3r1cAabiVUsFut7sfzXdXnatkP1j5pccIMajPhgLoOfqzQJJ0jnvVUlS1XvnSJKFm1d7AFhTL/3FqQJJV/TKMqgvOpKFqYsAbM38FmgZvUPSuUPId0ScI/n7h021Sogg+ekC6SuxlzQ8OfdBbX1KAIMZ0nlGgnfkbH/0Iozg1GR0+pLEV89HLMICnzymr4GeJJ3yr2FAorSn4zvSsWYUyS+aqrcpgfPzLCrrgPe81Y1ENf5LeRZZJ4r85/XKCglc0Xras3MSXLtcSSGBiZpP90Cb6N8/WiGBCTplQ/DKIxUSGG+Yn/TeDx+uYDEUAz/pdf21w6ZVcO6pesYAz3+7yu84I6nFRuZn/7T+mix7aiQwWf/8lyt8ebBJFh/Hx08tcnC/gpiuVa+xCdDrynMipWcnANFvX1FBbDCaOv6jcE+DBuI64N3H9xt7miTJu/FM6N6n0m9WdgsYi7sA0vG9UgnGtC1p/AI63ywGEMDy3RfVImZYfXnkGauxc/EXQDrNbN/OCbxDzwDwfBsJCIhxEAGwTWxEX1hsowkhYNZ7cyKC4TYfgh/Gt12GiGIEwTACNejKtgTpEECzkc4J3moJ0yHA+JYLEPSHmaHtOeqH2D5IKAFBn5XOl2BCCRikO+V0O8MJsL1XzkLDjanirKQRFGnpDncEANAjJ0PSG5yUjpAVGHRIKuwZpKQ5bAVJ4yVoBRqWHoAUw/JvyWa4hylAbEk+bAV5WQ1bwao8DPn7iYeyHLIC4IFkw55BVu4h4K0guCeLBRPuT98U7svKUsi3iuyK+Ey4/0xFxgtmQr5VzEBwa8MG6hHtxixEcrdD9UhxOycimA43ptOQ8B8gav/+OUyPFD/lrAoMvg4zRwbfbBMH+4yds88+xP31MBVc97ZkJfwZwkpYajXbFVDWPwtQgvn8vx3HKICd4/VuUoIaUhzY69pZ/BCvguP0PlcwblNQ/ZNOI+FsTRb50UHjNGZjdrLMH4/TWnZcSIkJaI7r03OHvapYDGkc9r66g75yvAsKdRw/egVyrWEFdZyovMRpcEnkK/HHsebSK9UWaY0t6vKXqq8C6141apHz56vxAwkcu1HXstSRNzqq8wMWGK193es9H49G3FkbQff3tS+sJ09BTPSV+1CNK/fMIKK0Z29oYHwxemhgYTwJkVpjD61jEWMPd8ZaI3a/LLgxMLVWLbixNjXQUDakFD3Rg9ETjRg9iRKeudDfd2h4JjMzWz08YyLGf06fSXefOJZqbkJxM//k0XJ2fnE5Uvznf8uQvC3ZaIcWAAAAAElFTkSuQmCC',
    'stile': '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',
    'testo': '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',
    'righe': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAAAAADH8yjkAAABrklEQVR42u2asU4CQRCG/1kUEi9cC4W1hY+AdsIL8D5aaOkDUHMW8BCWGsIjQEWiBQ8ABd7tjoUF3CJcZG9IMDP9zpfd2Zl//2QBAtqDWcolx9ds0AYIIMR9Fop+DIKpj9hmrvzsLrM8qhsg4ZXUDlacgO5ebQVSYSvtyvM1GzEAmwv6uGSSA9AnpWeQjJQYsmGgAAUowO/j8L6jfQBXwo68HDmAM1imgfnPIzizA+DM9OFtGQiIbh+vcoS1/lg3aZRR1sbE2XXWDUDGXdQoOGrocvYbwPGiSSVoD1FzwetHxBEbjWzU4mr4EVW5FVk6XpE3JdOZ6f178DW9ecpd05wmSzRaXvQFRoX/qih92J3+syVcD+gvgEOKXLAmWA/8a7kPcJAebM3/rRd28KjIjwY/wvXAm/+7AYfqgTf//TgBPfDn/7GLHKwH/vzfKhELN1q4HhSsCdeDgputeqD+QP2B+gP1B+oPVA/UH6g/UH+g/kD9wf/RAwUo4BQAmWz+zMwh2MuMuRnDyQEcxqYne0Q94EX244b81xNCnEjtIIl/vuegMyz/+086G3YAwjcbE4UJfC4TbgAAAABJRU5ErkJggg==',
    'sfondo': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABRCAAAAAAI1fzsAAADqUlEQVR42u2ZTYgURxTH/+9V9aCuJupZQQgiKuYSAoKsi+BNED9OIaKL5CCoaxKzXkREEQ+iIoI3v8GLnxk1R93cclq/ENzLorgSySUEZmVlu6qeh+nZne7p6enp6cpp36mH7v7/+lXVvHrvFaCw5OjopJOSzU2OHl0CBSgMvBFP9mYACuj/LMb6kLdGpvpBS0dXGA0/ZvS779ThHdaXPtgurdHLdcK+AHD0iib74NM+kcCvMeYAc4A5wBzAL0ByBLIe9gJLDAvV4anC0VQIcERw7GeIhHBzy6rVOx+zdBzHQkmJ/bSt/v5+ZzNTnoIAI7sQKGatcVJM+QAjf0ETAJCaPyFZWU+xORD8QZD61dSfcB4m+e/G3BJ99LKKFtPMIvnaA4CwSRpXtCFbpGDeOb0eFQJxBbt6WUXGtkmMrYyvrH9g/389/A9cJJZK+Gf/clLfHJuS7NIiIxaJ8O2rH9YObbBpAc0xah952TwIFQwVzsgQAPBlmW5zX0RMp9IIGfoHoBVrwmUJ2wQk27nyQqY+ASBuS8hjaKt/sLEZ9UZAR/2IMF0mwBkZat5Me/EBOfQBYlwpSECq/qFkMlCcgFz6EaHtPBjj2tXaSNH/OS2ZyfLBtg8pLQBn5Jf0ZIkYV1N9cFaqO77f+yI9qiKvfkRo9cGFchwA+h6lOojc+gCptHkI5QS05gCVVAIS+oejbCG3D6Gcqr/CCNIIiOv/mp2sthBcKKcbn8SoPGwlIPn9HTbjBCGUM7MuM1WqLQQ06//WOdmOE6ych6KmDKLye5KAuD6hG4KRCwiaX2HSSQJmB3M4X7FAjGuRiJXqwnjOwhQ8iBMw82cZzluMxAhPF3QgoDGYR/IXO02EUJ60+nC/mYBoMM/FB7MLwtMWgmomIHrsR+6mWiPG9QyCvjdLaAB+6q4cJMa1KGqEMtLXQrg7Q2gA9nZZb8Z8GFmUQrC9AZIEosQ8VKPoXRjQTJiWKsdT+AA/RPe4hzKfB2/oEAACs3WjU/Eqt6/3VoIID94ITL3qX4P4KhdXQq9ChAdv6lAAUe8hpfcqACHeg92wCJ4/YeujneOE95ytKTWyfcpDt6VeJmP44qp/n4GcHwAEPDEBsPPkAQDHJM7BHyCzkfA/9OwaHrDW5cpyAlAzptTjIdRiAMLmCrsym5luYxQ7vJ/h6PH6KZRzJSszA3A0ru9862Z+l27Ct72fBHo/y4TCwJiv09ixASgl6u2t2uKvKuWvn9eX9o0p+wUUnyDTlzGgXwAAAABJRU5ErkJggg==',
    'scritte': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABFCAAAAACQkrxhAAACo0lEQVR42u2Zv2sUQRTHv+/NbYzEnGASkEMQPFS0uuYEQSSKRQgoaGlhKdiGRBD8D8TOxnTmQCuJaKGFEW1ExIiIGsQqEC6BYJGgBryd+Vrkfu1e7tyFTHPsq5bZ3ffZN+/Nd34soCjPLYfcdQuX58pQwGB6i55saxoGmCJD58O9C8kpSOm9isKPObpT5m6JxpN/CHPDslKA+AKAqEro7fsBAFYIv6bIABkgA2SADJABMkAGyAAAkIuvV10T3WLbFKsz1fj6NOpfd7hmqsWr0x4AysrT9e3L/MSJ5qML78Kk7scuHYp9T2TXw4XR5o3BB7Qkae31NAGMLjCyH2uPgNg8WR2oJ0FqA0tHnMKayrVcihT8LXzLRzYE0QDQWswHmGWNDHlZUwBgEA1BYzUlnRWWS1WWEns+2kVbpR8BG12UXypQYM38FU0+WqR29NPebl1Ey8Viqx6e1ZPM22k2QcXF7dd2SjJA2Xz5EwQg+84drJcp5fOHhENNMHIhHy3TJAPN6a4NNICu0WBkB/34fwwqPaWiD9TUplA2tnrRtsrEJFbTJAjp1FunPSJw+urhetKsBGduDFIAkPr4ySYBQMauno8Romp6P1UAZ385R9LyVlvjbFRN2wGO1SEEJrHtwR3WSMuPMLl6W4ChKl0XQMjnSKMKxlxkSNZ4r01vDV70UNMRSIrp0dgREADGXPMtERxA1xzYcBwioklMRIG3tKRzG0WoiKqKCMZrtlsOaLk6GSSP4PCjht5+Pd0IIZhc7a2m+L6RuIeODTf1Fl/+bDfuP46easpU52vWdA6uuIcOsXPJ1a9NOMnGRKjoNzXtA4D169/qGj2mmVzTN+L8AZy89n/6vvZ7Qqz4OB+nM3pzHgYz/v6AzMAAinLFzz+cShmKf5x+fk3D5rorAAAAAElFTkSuQmCC',
    'audio': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABWCAAAAAAV0MxUAAAFdElEQVR42rVabWiWVRi+7vucfYmljU36UDHZNOtHRjndzHJE/ijaIioC0SLIt/BP0YIwWZr9KJSSiHQiZZN+lJBt2A+NkPxOUxJLrRmRWgu3Roayj/ec++7H+7gP5+bzvDvP/XO83Nc593Wd++sZkNwMsOJ8794qMFIxi7LtqqLtkykNBLKoPqNOtFffgA3vn4FMt2ZVNSsb4gAkvKSV4qaNxWIBgCReQBP5d5Vb53qOTkUxrxw/POzqDsx1hhLGNLY6RVa1lHmbVHPxw1O+uU5gkA4AsaturnA2H9nF+pn6zO58/McEsFLctLFIbF7vPp46P63uV2fwGzC7+gPVCdWZAMCIrPoqsTrjh8i6ss31QgbpABC7ec2Vzo4pO46uzmW7K5OGh8wgvuzo4Sn6YBkkYXhYPMASA8C6iq3zEquTxMwxR3v4+smc8NgFzepIltWPrnU8xh1HVE9WDU5abHkosbm/mkZVpwkBiIpPaNbphekD9JoR5PWsOtGkAAbz1alm9VgJU84P+8ol1ZP64VQvr9rFAmCWSD7qLwAB1t2zPmN8DvKVy1ed7TgIsFgzCgGjhGj87+pVNav1MADYN7w3znkZMOcLoLFL7tWmdGlpnyrA+uFEJYCr3vFiDQ8yo2Ppa8TsfckIwH7ySmGAXzPDXjONBQDefrzFeMDI8gph8AIN0/9x/7E8v3yWBSTFK5TA5URB3IteSUDKFxtIAaPP3O6Zg5yfRKeUe40QnNm2z3iQL8kgjH/Wu3aePL2xaIC91SCAsXicCwFAetOOReNLM80aEeH52yPswTK5NsgMYfTJaX2qfU83eL5ypU0AIFofaEgpEyYq8GtmSM6foPWiUTA9WBgCQLGHCSAtfiviWcyFPfBgTL8zBIDn/Z/kntYTM6MgEe0CALFVQUKkvPxnFpAULI5irnoYBlDcHQaAuhsIAONR8hEJZ7pIQZgVhmTPO39kD8KsKbnMo+j6EwrCrYEGUdYWKEhKKqPHxmiHAigNBKA4CgYUUyIAwr9QEG4INkr/DQIUN/an/G4AQGFK24C85+SR7WYoQPivP2YlAIC+QACEeyEA4VyunkMxEQTFpUAAQvUgKHe3RQCCW0AAusIAGHl4thgoTp3LLRgIpbeBoGgPU9DUvgsFBF+riaitKFWC4nSgirl+tjdQzn4GiZJdFTxAOB6k4Mj85d4Anr/8xUiU7BYBAPsfgpRMLBAFlHoaKUcx+0kPwEDwx09hSP6HRTVrGn+Nxg5G3QRPEN3fHaTg0PbzhUSFX6yNAgShZTkmWoO8ZKXOR7673NW0lEQjUh6aIwZqOr8Js9YTOrFwancHqL9tfhMKeLvtorES5A6sZ2Gi88O6p+73BmC3AeAO1RB3UCavV17FhHVKgOcdJ4znvfGWhzEgBp7F+qnCUJI1AHithwwrT2N6du7557wBhJuPGQ8+/LrhISOU+DH18+wXbPAMKHWtIAWsWeffHje0BGVzctD88t745kIhwNtX240HrOf3dyypKR8yxuYACkTzucB904QBZz/fYjwACzFtjcMYA4BTrJpHtLJQwNmTLwxsK9JYJXTOvH6SINTlvwyZG2eDa1FxcOR9xQgAINh584vjJTmLoiZVnwwg55pj9UWOezOZHvZJU58xA+mBr/fbTbVtxiVMfd5r3M5OvT1U02JF02sdnel8fDWTR3rGjPqO4XodkeTEza+Ibak5ZL2m110721a7yeRXOOIVTMc9mRd72aU3HwiZptoz1qU3gKi3B2tarUh6E44zHfWrmVPWa92AXsPJdLBeW2u+T6jXZG2Xs20LE+o1YV83WK9KqRAx6IN1QxofrPs/uXv9LcxG9Nr/NLDyL79vRqz4/g/HsW+Wc9sHcwAAAABJRU5ErkJggg==',
}


try:
    apply()
except Exception as _e:
    print('patch 366: %s' % _e)
