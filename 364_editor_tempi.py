# 364 - editor testo tempi

A_CALDO = True
_VER = 1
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
        return str(Database.get_config('patch_364', '1')).strip() in ('0', 'no', 'off')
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


class _Scorri(object):
    """Barra di scorrimento sottile nei colori della finestra."""

    def __init__(self, fin, padre, muovi):
        import tkinter as tk
        self.fin, self.muovi, self.a, self.b, self.da = fin, muovi, 0.0, 1.0, None
        self.cv = tk.Canvas(padre, width=fin.x(12), highlightthickness=0, bd=0, bg=fin.k['binario'], cursor='hand2')
        self.cv.bind('<Configure>', lambda e: self.disegna())
        self.cv.bind('<Button-1>', self.giu)
        self.cv.bind('<B1-Motion>', self.tira)

    def set(self, a, b):
        self.a, self.b = float(a), float(b)
        self.disegna()

    def disegna(self):
        c, h = self.cv, self.cv.winfo_height()
        c.delete('all')
        if self.b - self.a < .999:
            l, y0 = self.fin.x(8), self.a * h
            y1 = max(self.b * h, y0 + self.fin.x(24))
            col = '#5f72d8' if self.fin.hc is None else self.fin.k['testo']
            c.create_rectangle(self.fin.x(2), y0 + 2, self.fin.x(2) + l, y1 - 2, fill=col, width=0)

    def giu(self, e):
        h = float(max(1, self.cv.winfo_height()))
        if not self.a <= e.y / h <= self.b:
            self.muovi('moveto', max(0.0, e.y / h - (self.b - self.a) / 2))
        self.da = (e.y, self.a)

    def tira(self, e):
        if self.da:
            self.muovi('moveto', max(0.0, self.da[1] + (e.y - self.da[0]) / float(max(1, self.cv.winfo_height()))))


class _Attrezzi(_Base):
    """Righe dei file, avanzamento e diario per i convertitori."""
    X0 = 168

    def blocco(self, px=13.5, mono=True, padre=None):
        """Un testo con la sua barra."""
        import tkinter as tk
        q = tk.Frame(padre or self.cv, bg=self.k['binario'])
        car = ('Consolas' if mono else 'Segoe UI', -max(10, int(round(px * self.u))))
        t = tk.Text(q, wrap='word', font=car, undo=not mono, spacing1=self.x(1), **self.com)
        b = _Scorri(self, q, t.yview)
        t.configure(yscrollcommand=b.set)
        b.cv.pack(side='right', fill='y', padx=(self.x(6), 0))
        t.pack(side='left', fill='both', expand=True)
        t.quadro = q
        return t

    def riquadro(self, x, y, w, h, quadro):
        """Il posto di un blocco di testo."""
        X = self.x
        self.metti(x, y, _tondo(X(w), X(h), X(8), self.k['binario'], self.k['linea'], X(1.2)))
        self.cv.create_window(X(x + 10), X(y + 7), window=quadro, anchor='nw', width=X(w - 16), height=X(h - 14))

    def riga_file(self, y, nome, s, campo, glifo, fai):
        self.scritta(30, y + 17, s, self.k['testo'], 15)
        self.casella(self.X0, y, self.L - 26 - self.X0 - 44, 34, campo, 10)
        self.tasto(self.L - 26 - 38, y, 38, 34, nome, '', glifo, '#ffb340', fai)

    def avanzo(self, x, y, w):
        """La barra dell'avanzamento; poi si sposta da sola con 'quanto'."""
        X, k = self.x, self.k
        self.metti(x, y, _tondo(X(w), X(16), X(8), k['binario'], k['linea'], X(1.2)))
        self.av = (X(x + 4), X(y + 4), X(w - 8), X(y + 12))
        self.cv.create_rectangle(0, 0, 0, 0, width=0, fill='#2ee6a0' if self.hc is None else self.hc.get('highlight_bg', '#1aebff'), tags='avanti')
        self.cv.create_text(X(self.L - 28), X(y + 8), text='', fill=k['testo'], anchor='e', font=self.car(16), tags='cento')
        self.quanto()

    def percento(self):
        return 0

    def quanto(self):
        p = max(0.0, min(100.0, float(self.percento() or 0)))
        a, b, w, c = self.av
        self.cv.coords('avanti', a, b, a + w * p / 100.0, c)
        self.cv.itemconfigure('avanti', state='normal' if p > 0 else 'hidden')
        self.cv.itemconfigure('cento', text='%d%%' % int(round(p)))


class _Viva(_Finto):
    """Una scritta che cambia spesso: si aggiorna da sola, senza ridisegnare la finestra."""

    def __init__(self, fin, nome, **k):
        _Finto.__init__(self, fin, **k)
        self.nome = 'viva:' + nome

    def config(self, **k):
        self.o.update(k)
        if self.fin.viva() and 'text' in k:
            self.fin.cv.itemconfigure(self.nome, text=self.mostra(k['text']))
    configure = config

    def mostra(self, s):
        return _pulita(s)


class _Larga(_Attrezzi):
    """Finestra che si allarga: il contenuto segue la misura."""
    MIN = (1080, 720)

    def allarga(self):
        """Da chiamare dopo il primo disegno: la apre al centro e lascia tirare i bordi."""
        w = self.win
        x0, y0, x1, y1 = self.schermo(*self._mezzo())
        l, a = min(self.x(self.L), x1 - x0 - 20), min(self.x(self.H), y1 - y0 - 50)
        w.geometry('%dx%d+%d+%d' % ((l, a) + self._dove(l, a, (x0, y0, x1, y1))))
        w.minsize(min(l, self.x(self.MIN[0])), min(a, self.x(self.MIN[1])))
        w.resizable(True, True)
        self.cv.pack_configure(fill='both', expand=True)
        w.deiconify()
        w.lift()
        w.focus_force()
        self.misure, self.rifai = None, None
        self.cv.bind('<Configure>', self._misurata)

    def _mezzo(self):
        r = self.parent.winfo_toplevel()
        return r.winfo_rootx() + r.winfo_width() // 2, r.winfo_rooty() + r.winfo_height() // 2

    def _dove(self, l, a, s):
        r = self.parent.winfo_toplevel()
        x, y = (self._mezzo()[0] - l // 2, self._mezzo()[1] - (a + 30) // 2) if r.winfo_viewable() and r.winfo_width() > 300 else ((s[0] + s[2] - l) // 2, (s[1] + s[3] - a - 30) // 2)
        return max(s[0], min(x, s[2] - l - 8)), max(s[1], min(y, s[3] - a - 40))

    def _misurata(self, e):
        if (e.width, e.height) == self.misure or e.width < 50:
            return
        self.misure = (e.width, e.height)
        self.L, self.H = e.width / self.u, e.height / self.u
        if self.rifai is not None:
            self.win.after_cancel(self.rifai)

        def ora():
            self.rifai = None
            if self.viva():
                self.disegna()
        self.rifai = self.win.after(50, ora)

    def finito(self, y):
        pass

    def carta(self, x, y, w, h, glifo, tinta, titolo):
        """Un riquadro col titolo, largo quanto serve."""
        k, X, hc = self.k, self.x, self.hc is not None
        self.metti(x, y, _tondo(X(w), X(h), X(11), k['fondo'] if hc else ('#141858', '#0f1247'), k['linea'], X(1.2)))
        if titolo:
            self.metti(x + 12, y + 8, _glifo(glifo, X(19), k['oro'] if hc else tinta))
            self.scritta(x + 38, y + 18, titolo, k['testo'], 15)

    def largo(self, s, px=14.5, piu=56):
        return self.misura(s, px) + piu + (12 if self.u < 0.85 else 0) if s else 40

    def fila(self, x, y, h, voci, px=14.5, spazio=6):
        """Bottoni in fila, larghi quanto la loro scritta: (nome, scritta, disegno, tinta, comando, pieno)."""
        for n, s, g, c, fai, pieno in voci:
            w = self.largo(s, px)
            self.tasto(x, y, w, h, n, s, g, c, fai, pieno, px)
            x += w + spazio
        return x

    def coppia(self, x, y, w, h, voci, px=14, spazio=6):
        """Bottoni uguali affiancati."""
        n = len(voci)
        l = (w - spazio * (n - 1)) / float(n)
        for i, (nome, s, g, c, fai, pieno) in enumerate(voci):
            if fai is None:
                self.fermo(x + i * (l + spazio), y, l, h, s, px)
            else:
                self.tasto(x + i * (l + spazio), y, l, h, nome, s, g, c, fai, pieno, px)

    def fermo(self, x, y, w, h, s, px):
        """Un bottone che adesso non si puo' premere."""
        k, X = self.k, self.x
        if self.hc is None:
            self.metti(x, y, _tondo(X(w), X(h), X(8), '#0c1038', '#262f70', X(1.2)))
        self.scritta(x + w / 2.0, y + h / 2.0, s, k['spento'], px, 'center')


class _Parte(_Finto):
    """Un pezzo della riga con righe, durata e scelte."""

    def config(self, **k):
        self.o.update(k)
        if self.fin.viva():
            self.fin.cv.itemconfigure('viva:conti', text=self.fin.conti())
    configure = config


def _tabella(fin, padre, colonne, riga, px, scelta='extended'):
    """Una tabella nei colori della finestra, con la sua barra."""
    import tkinter as tk
    from tkinter import ttk
    k, hc = fin.k, fin.hc
    st = ttk.Style(fin.win)
    try:
        st.element_create('KD364.field', 'from', 'clam', 'Treeview.field')
    except tk.TclError:
        pass
    st.layout('KD364.Treeview', [('KD364.field', {'sticky': 'nswe', 'border': '0', 'children': [('Treeview.treearea', {'sticky': 'nswe'})]})])
    hi, ht = ('#2463c4', '#ffffff') if hc is None else (hc.get('highlight_bg', '#1aebff'), hc.get('highlight_text', '#000000'))
    st.configure('KD364.Treeview', background=k['binario'], fieldbackground=k['binario'], foreground=k['testo'], borderwidth=0, relief='flat',
                 font=('Segoe UI', -fin.x(px), 'bold'), rowheight=fin.x(riga), bordercolor=k['binario'], lightcolor=k['binario'], darkcolor=k['binario'])
    st.map('KD364.Treeview', background=[('selected', hi)], foreground=[('selected', ht)])
    q = tk.Frame(padre, bg=k['binario'])
    t = ttk.Treeview(q, columns=[c[0] for c in colonne], show='', selectmode=scelta, style='KD364.Treeview')
    for n, l, a, s in colonne:
        t.column(n, width=fin.x(l), minwidth=10, anchor=a, stretch=s)
    b = _Scorri(fin, q, t.yview)
    t.configure(yscrollcommand=b.set)
    b.cv.pack(side='right', fill='y', padx=(fin.x(6), 0))
    t.pack(side='left', fill='both', expand=True)
    t.tag_configure('even', background=k['binario'])
    t.tag_configure('odd', background='#10144a' if hc is None else k['binario'])
    t.quadro = q
    return t


class _Editor(_Larga):
    L, H, ALTO = 1300, 800, 810
    MIN = (1170, 736)

    def __init__(self, w):
        import tkinter as tk
        _Larga.__init__(self, None, _lingua('Editor Testo / Tempi', 'Lyrics / Timing Editor'), w.root.master or w.root, w.root)
        self.w = w
        self.win.unbind('<Escape>')
        try:
            w.root.state('normal')
        except Exception:
            pass
        w.colors.update(bg_dark=self.k['binario'], accent=self.k['oro'], text=self.k['testo'])
        self.suona = hasattr(w, 'play_midi')
        w.file_frame = None
        w.lbl_entries, w.lbl_duration, w.lbl_selected = _Parte(self, text=''), _Parte(self, text=''), _Parte(self, text='')
        w.lbl_pos = _Viva(self, 'pos', text='0:00.000')
        w.format_var = tk.StringVar(self.win, 'MIDI / KAR' if self.suona else 'SYLT')
        self.formato = _Finto(self, values=(['MIDI / KAR'] if self.suona else []) + ['SYLT', 'WL5SYNCT'], valore=w.format_var.get())
        w.format_var.trace_add('write', lambda *a: self.formato.set(w.format_var.get()))
        w.file_label = _Finto(self, text=_lingua('Premi qui per aprire un file', 'Press here to open a file'))
        w.offset_var, w.glob_offset_var = tk.StringVar(self.win, '100'), tk.StringVar(self.win, '1000')
        w.edit_text_var, w.edit_ts_var = tk.StringVar(self.win), tk.StringVar(self.win)
        self.sposta, self.sposta_tutte = self.campo(var=w.offset_var), self.campo(var=w.glob_offset_var)
        w.edit_text_entry, w.edit_ts_entry = self.campo(var=w.edit_text_var), self.campo(var=w.edit_ts_var)
        for e in (self.sposta, self.sposta_tutte, w.edit_ts_entry):
            e.configure(justify='center')
        for e in (w.edit_text_entry, w.edit_ts_entry):
            e.bind('<Return>', lambda ev: w._apply_edit())
        w.btn_convert = _Finto(self)
        w.status_var = tk.StringVar(self.win, _lingua('Pronto: apri un MIDI / KAR o un MP3 col testo', 'Ready: open a MIDI / KAR or an MP3 with lyrics'))
        w.status_var.trace_add('write', lambda *a: self.cv.itemconfigure('viva:stato', text=self.stato()) if self.viva() else None)
        t = w.tree = _tabella(self, self.cv, (('idx', 62, 'center', False), ('text', 300, 'w', True), ('ts_ms', 120, 'center', False), ('ts_fmt', 130, 'center', False)), 36, 19)
        t.tag_configure('suona', background='#ffd24a', foreground='#000000')
        t.bind('<Double-1>', w._on_double_click)
        t.bind('<<TreeviewSelect>>', w._on_tree_select)
        if self.suona:
            self.win.bind('<F5>', lambda e: w.tempo_qui())
            t.bind('<space>', lambda e: (w.tempo_qui(), 'break')[1])
        self.disegna()
        self.allarga()

    def conti(self):
        w = self.w
        return '   ·   '.join(s for s in (str(p.cget('text')) for p in (w.lbl_entries, w.lbl_duration, w.lbl_selected)) if s)

    def stato(self):
        return self.accorcia(_pulita(self.w.status_var.get()), 14, self.L - 60)

    def cambia_formato(self):
        self.w.format_var.set(self.formato.get())
        self.w._on_format_change(self.formato.get())

    def disegna(self):
        w, k, L, H, cv, X, I = self.w, self.k, self.L, self.H, self.cv, self.x, _lingua
        self.testata('tabella', ('#e8a021', '#b0700c'), '#ffd98a', I('Editor Testo / Tempi', 'Lyrics / Timing Editor'), I('Parole e tempi dei MIDI / KAR e degli MP3', 'Words and timing of MIDI / KAR and MP3'))
        if self.suona:
            cv.create_text(X(L - 16), X(19), text=w.lbl_pos.cget('text'), fill=k['oro'], anchor='e', font=('Consolas', -X(21), 'bold'), tags='viva:pos')
        cv.create_text(X(L - 16), X(41), text=self.conti(), fill=k['testo'], anchor='e', font=self.car(13), tags='viva:conti')

        y = 64
        self.scritta(16, y + 19, I('Formato', 'Format'), k['testo'], 14)
        self.tendina(78, y + 1, 152, 'formato', self.formato, self.cambia_formato)
        s1, s2 = I('Salva come…', 'Save as…'), I('SALVA', 'SAVE')
        l1, l2 = self.largo(s1), self.largo(s2, 16, 70)
        self.tasto(L - 14 - l2, y, l2, 38, 'salva', s2, 'salva', '#35e07a', w.save_file, True, 16)
        self.tasto(L - 20 - l2 - l1, y, l1, 38, 'salvacome', s1, 'copia', '#38b6ff', w.save_file_as, False, 14.5)
        lf = L - 28 - l2 - l1 - 238
        self.tasto(238, y, lf, 38, 'apri', self.accorcia(_pulita(w.file_label.cget('text')), 15, lf - 60), 'cartella', '#ffb340', w.browse_file, False, 15)

        y = 110
        voci = []
        if self.suona:
            voci = [('play', 'Play', 'play', '#2ee6a0', w.play_midi, True),
                    ('dalla', I('Dalla sillaba', 'From syllable'), 'da', '#2ee6a0', lambda: w.play_midi(dalla_sel=True), False),
                    ('ferma', 'Stop', 'stop', '#ff6b6b', w.stop_midi, False),
                    ('qui', I('Tempo qui  (F5 / Spazio)', 'Time here  (F5 / Space)'), 'ora', '#ffd24a', w.tempo_qui, True),
                    ('inserisci', I('Inserisci testo', 'Insert lyrics'), 'righe', '#38b6ff', w.inserisci_testo, False)]
        if hasattr(w, 'copia_su_file'):
            voci.append(('altrofile', I('Copia su altro file', 'Copy to another file'), 'copia', '#c99bff', w.copia_su_file, False))
        if voci:
            self.fila(14, y, 38, voci)
            y = 156
        D, fondo = 250, H - 40
        self.sinistra(14, y, D, fondo)
        self.destra(L - 14 - D, y, D)

        xc, lc = 14 + D + 8, L - 28 - 2 * D - 16
        self.metti(xc, y, _tondo(X(lc), X(fondo - y), X(10), k['binario'], k['linea'], X(1.2)))
        fine = xc + lc - 10 - 18
        for x, s, a in ((xc + 39, '#', 'center'), (xc + 74, I('Testo', 'Lyrics'), 'w'), (fine - 190, 'ms', 'center'), (fine - 65, I('Tempo', 'Time'), 'center')):
            self.scritta(x, y + 17, s, k['tit'], 14, a)
        cv.create_line(X(xc + 8), X(y + 33), X(xc + lc - 8), X(y + 33), fill=k['linea'], width=X(1.2))
        cv.create_window(X(xc + 8), X(y + 36), window=w.tree.quadro, anchor='nw', width=X(lc - 14), height=X(fondo - y - 44))
        cv.create_text(X(18), X(H - 20), text=self.stato(), fill=k['testo'], anchor='w', font=self.car(14), tags='viva:stato')

    def sinistra(self, x, y, D, fondo):
        w, k, I, xi, wi = self.w, self.k, _lingua, x + 12, D - 24
        for nome, s, campo, fai in (('sc', I('Sposta le righe scelte', 'Shift selected rows'), self.sposta, w._apply_offset),
                                    ('tu', I('Sposta tutto', 'Shift everything'), self.sposta_tutte, w._apply_global_offset)):
            self.carta(x, y, D, 82, 'ora', '#38b6ff', s)
            self.scritta(xi, y + 55, 'ms', k['testo'], 14)
            self.casella(xi + 26, y + 38, 82, 34, campo, 4)
            self.coppia(xi + 116, y + 38, wi - 116, 34, [(nome + '-', '', 'meno', '#38b6ff', lambda f=fai: f(-1), False), (nome + '+', '', 'piu', '#38b6ff', lambda f=fai: f(1), False)])
            y += 90
        self.carta(x, y, D, 160, 'penna', '#c99bff', I('Riga scelta', 'Selected row'))
        self.scritta(xi, y + 55, I('Testo', 'Lyrics'), k['testo'], 14)
        self.casella(xi + 48, y + 38, wi - 48, 34, w.edit_text_entry, 8)
        self.scritta(xi, y + 95, 'ms', k['testo'], 14)
        self.casella(xi + 48, y + 78, wi - 48, 34, w.edit_ts_entry, 8)
        self.coppia(xi, y + 118, wi, 34, [('applica', I('Applica  (Invio)', 'Apply  (Enter)'), 'ok', '#35e07a', w._apply_edit, False)])
        y += 168
        self.carta(x, y, D, 82, 'scelta', '#ffd24a', I('Selezione', 'Selection'))
        self.coppia(xi, y + 38, wi, 34, [('tutto', I('Tutto', 'All'), 'ok', '#ffd24a', w.select_all, False), ('niente', I('Niente', 'None'), 'via', '#8f9bd0', w.deselect_all, False)])
        y += 90
        self.tasto(x, y, D, 38, 'converti', 'SYLT  ⇄  WL5SYNCT', 'giro', '#2ee6a0', w.convert_to_other_format, False, 14)
        y += 46
        if self.suona and fondo - y > 70:
            cv, X = self.cv, self.x
            self.carta(x, y, D, fondo - y, '', '', '')
            cv.create_text(X(x + D / 2.0), X((y + fondo) / 2.0), text=I('Mentre suona premi F5 o Spazio quando la sillaba viene cantata: prende il tempo e passa alla successiva',
                           'While playing press F5 or Space when the syllable is sung: it takes the time and moves on'),
                           fill=k['testo'], anchor='center', justify='center', width=X(D - 22), font=self.car(13))

    def destra(self, x, y, D):
        w, I, xi, wi = self.w, _lingua, x + 12, D - 24
        self.carta(x, y, D, 82, 'torna', '#8fd0ff', I('Modifiche', 'Changes'))
        self.coppia(xi, y + 38, wi, 34, [('annulla', I('Annulla', 'Undo'), 'torna', '#8fd0ff', w.undo, False), ('rifai', I('Rifai', 'Redo'), 'rifai', '#8fd0ff', w.redo, False)])
        y += 90
        self.carta(x, y, D, 242, 'righe', '#ffb340', I('Righe', 'Rows'))
        b = '#ffb340'
        tutte = ((('elimina', I('Elimina', 'Delete'), 'cestino', '#ff6b6b', w.delete_selected, False), ('inserisciriga', I('Inserisci', 'Insert'), 'piu', b, w.insert_row, False)),
                 (('duplica', I('Duplica', 'Duplicate'), 'doppio', b, w.duplicate_selected, False), ('acapo', I('A capo…', 'Wrap…'), 'acapo', b, w._show_wrap_dialog, False)),
                 (('su', I('Su', 'Up'), 'su', b, w.move_up, False), ('gi', I('Gi\xf9', 'Down'), 'sotto', b, w.move_down, False)),
                 (('qui1', I('A capo qui', 'Wrap here'), 'acapo', b, w.wrap_selected_row, False), ('qui0', I('Unisci', 'Unwrap'), 'via', b, w.unwrap_selected_row, False)),
                 (('copia', I('Copia', 'Copy'), 'copia', b, w.copy_selected, False), ('incolla', I('Incolla', 'Paste'), 'incolla', b, w.paste_clipboard, False)))
        for i, due in enumerate(tutte):
            self.coppia(xi, y + 38 + i * 40, wi, 34, due, 13.5)
        y += 250
        self.carta(x, y, D, 162, 'ciak', '#ff8ac2', I('Speciali', 'Special'))
        for i, (n, s, g, c, fai) in enumerate((('apertura', I('Apertura', 'Intro'), 'ciak', '#ff8ac2', w._show_intro_dialog), ('chiusura', I('Chiusura', 'Outro'), 'fine', '#ff8ac2', w._show_outro_dialog),
                                               ('controllo', I('Controllo', 'Check'), 'cerca', '#2ee6a0', w._show_check_dialog))):
            self.tasto(xi, y + 38 + i * 40, wi, 34, n, s, g, c, fai, False, 14)

    def chiudi(self):
        from tkinter import messagebox
        w = self.w
        if w.modified and w.sylt_entries and not messagebox.askyesno(_lingua('Modifiche non salvate', 'Unsaved changes'), _lingua(
                'Ci sono modifiche non salvate.\n\nChiudo senza salvare?', 'There are unsaved changes.\n\nClose without saving?'), parent=self.win):
            return
        w._on_close()


class _Piccola(_Attrezzi):
    """Le finestrelle dell'editor."""

    def __init__(self, w, titolo):
        _Attrezzi.__init__(self, None, titolo, w.root)
        self.w = w

    def via(self):
        self.disegna()
        self.centra()
        self.win.transient(self.w.root)
        self.win.grab_set()

    def bottoni(self, y, s, glifo, fai):
        l = self.misura(s, 15.5) + 70
        self.tasto(14, y, 116, 40, 'annulla', _lingua('Annulla', 'Cancel'), 'via', '#8f9bd0', self.chiudi, False, 14.5)
        self.tasto(self.L - 14 - l, y, l, 40, 'fatto', s, glifo, '#35e07a', fai, True, 15.5)
        self.finito(y + 54)

    def elenco(self, y, titolo, righe):
        """Le sillabe di adesso, coi tempi."""
        h = 46 + 22 * max(1, len(righe))
        self.scheda(y, h, 'righe', '#38b6ff', titolo)
        for i, (t, ts) in enumerate(righe):
            self.cv.create_text(self.x(30), self.x(y + 48 + i * 22), text=self.w._fmt_time(ts), fill=self.k['oro'], anchor='w', font=('Consolas', -self.x(15), 'bold'))
            self.scritta(124, y + 48 + i * 22, self.accorcia(t.replace('\n', ' ').strip(), 14.5, self.L - 160), self.k['testo'], 14.5)
        return y + h + 8

    def righe(self, y, voci, x0):
        for s, campo, largo in voci:
            self.scritta(30, y + 17, s, self.k['testo'], 14.5)
            self.casella(x0, y, largo or self.L - 26 - x0, 34, campo, 10)
            y += 42

    def numero_di(self, campo, serie):
        try:
            return int(campo.get())
        except ValueError:
            return serie

    def aggiorna(self, s):
        w = self.w
        w._refresh_tree()
        w._update_info()
        if s:
            w.status_var.set(s)


class _Apertura(_Piccola):
    L, ALTO = 620, 620

    def __init__(self, w):
        _Piccola.__init__(self, w, _lingua('Apertura del brano', 'Song intro'))
        t, a = w._get_title_artist()
        self.campi = [self.campo(s) for s in (t.upper(), '(%s)' % a if a else '', 'BY DOM', '-' * 27, '1000')]
        self.via()

    def prima(self):
        return next((ts for t, ts in self.w.sylt_entries if t.strip() and t != '\n' and ts > 0), 0)

    def disegna(self):
        I, w = _lingua, self.w
        p = self.prima()
        self.testata('ciak', ('#d63a86', '#8f1f55'), '#ffb0d6', I('Apertura del brano', 'Song intro'), I('Il canto comincia a %s (%d ms)', 'Singing starts at %s (%d ms)') % (w._fmt_time(p), p))
        y = self.elenco(66, I('Come comincia adesso', 'Current start'), [(t, ts) for t, ts in w.sylt_entries[:30] if t.strip()][:6])
        self.scheda(y, 252, 'penna', '#ff8ac2', I("Righe da mettere all'inizio", 'Rows to add at the start'))
        self.righe(y + 38, list(zip((I('Titolo', 'Title'), I('Artista', 'Artist'), I('Autore', 'Author'), I('Separatore', 'Separator'), I('Intervallo (ms)', 'Interval (ms)')), self.campi, (0, 0, 0, 0, 120))), 160)
        y += 262
        self.scritta(20, y + 8, I('Si aggiungono prima del testo: i tempi che ci sono non cambiano', 'Added before the lyrics: existing timing does not change'), self.k['spento'], 13)
        self.bottoni(y + 26, I("Metti l'apertura", 'Add the intro'), 'ok', self.metti_apertura)

    def metti_apertura(self):
        w = self.w
        passo, pezzi = self.numero_di(self.campi[4], 1000), [c.get().strip() for c in self.campi[:4] if c.get().strip()]
        if not pezzi:
            return
        w._push_undo(_lingua('apertura brano', 'song intro'))
        da, nuove = max(0, self.prima() - len(pezzi) * passo - 2000), []
        for i, p in enumerate(pezzi):
            nuove += [[p, da + i * passo], ['\n', da + i * passo + passo - 50]]
        w.sylt_entries = nuove + w.sylt_entries
        self.chiudi()
        self.aggiorna(_lingua('Apertura: %d righe da %s', 'Intro: %d rows from %s') % (len(pezzi), w._fmt_time(da)))


class _Chiusura(_Piccola):
    L, ALTO = 620, 560

    def __init__(self, w):
        _Piccola.__init__(self, w, _lingua('Chiusura del brano', 'Song outro'))
        self.dura, self.ultimo = w._mp3_dur(), w.sylt_entries[-1][1]
        self.campi = [self.campo(s) for s in ('-' * 27, '2000', str(self.dura if self.dura > 0 else self.ultimo + 5000))]
        self.via()

    def disegna(self):
        I, w = _lingua, self.w
        s = I('Il testo finisce a %s, il brano a %s', 'Lyrics end at %s, the song at %s') % (w._fmt_time(self.ultimo), w._fmt_time(self.dura))
        if self.dura > 0 and self.ultimo < self.dura - 3000:
            s += I('  —  mancano %s', '  —  %s missing') % w._fmt_time(self.dura - self.ultimo)
        self.testata('fine', ('#d63a86', '#8f1f55'), '#ffb0d6', I('Chiusura del brano', 'Song outro'), s)
        y = self.elenco(66, I('Come finisce adesso', 'Current end'), [(t, ts) for t, ts in w.sylt_entries[-30:] if t.strip()][-6:])
        self.scheda(y, 168, 'penna', '#ff8ac2', I('Da aggiungere in fondo', 'To add at the end'))
        self.righe(y + 38, list(zip((I('Separatore', 'Separator'), I("Dopo l'ultima di (ms)", 'After the last (ms)'), I('Durata totale (ms)', 'Total length (ms)')), self.campi, (0, 120, 120))), 200)
        y += 178
        self.scritta(20, y + 8, I("Si aggiunge in coda: il testo che c'\xe8 non cambia", 'Added at the end: existing lyrics do not change'), self.k['spento'], 13)
        self.bottoni(y + 26, I('Metti la chiusura', 'Add the outro'), 'ok', self.metti_chiusura)

    def metti_chiusura(self):
        w = self.w
        w._push_undo(_lingua('chiusura brano', 'song outro'))
        ora = w.sylt_entries[-1][1]
        dopo, dura, sep = self.numero_di(self.campi[1], 2000), self.numero_di(self.campi[2], ora + 5000), self.campi[0].get().strip()
        if sep:
            w.sylt_entries += [['\n', ora + dopo], [sep, ora + dopo], ['\n', ora + dopo + 100]]
        if dura > ora:
            w.sylt_entries.append([' ', dura])
        self.chiudi()
        self.aggiorna(_lingua('Chiusura: durata %s', 'Outro: length %s') % w._fmt_time(w.sylt_entries[-1][1]))


class _Controllo(_Piccola):
    L, ALTO = 820, 620

    def __init__(self, w):
        _Piccola.__init__(self, w, _lingua('Controllo dei tempi', 'Timing check'))
        self.casi = self.cerca_casi()
        self.t = _tabella(self, self.cv, (('si', 44, 'center', False), ('cosa', 380, 'w', True), ('come', 250, 'w', False)), 34, 15, 'browse')
        for i, c in enumerate(self.casi):
            self.t.insert('', 'end', iid=str(i), values=self.mostra(c), tags=('even' if i % 2 == 0 else 'odd',))
        self.t.bind('<ButtonRelease-1>', lambda e: self.gira(self.t.identify_row(e.y)))
        self.t.bind('<space>', lambda e: self.gira(self.t.focus()))
        self.via()

    def cerca_casi(self):
        """[da correggere, si puo', cosa non va, come si corregge, dove, tempo]"""
        w, I, f = self.w, _lingua, self.w._fmt_time
        v, dura, casi = w.sylt_entries, w._mp3_dur(), []
        if v[0][1] > 500:
            casi.append([True, True, I("Manca l'apertura: si comincia a %s", 'No intro: it starts at %s') % f(v[0][1]), I('sillaba vuota a 0', 'empty syllable at 0'), 0, 0])
        if dura > 0 and v[-1][1] < dura - 3000:
            casi.append([True, True, I('Manca la chiusura: testo fino a %s su %s', 'No outro: lyrics until %s of %s') % (f(v[-1][1]), f(dura)), I('sillaba vuota a %s', 'empty syllable at %s') % f(dura), len(v), dura])
        for i in range(1, len(v)):
            g = v[i][1] - v[i - 1][1]
            if g > 30000:
                m = v[i - 1][1] + g // 2
                casi.append([True, True, I('Buco di %s fra la riga %d e la %d', 'Gap of %s between rows %d and %d') % (f(g), i, i + 1), I('sillaba vuota a %s', 'empty syllable at %s') % f(m), i, m])
        for i in range(1, len(v)):
            if v[i][1] < v[i - 1][1]:
                casi.append([False, False, I('Fuori ordine: la riga %d viene prima della %d', 'Out of order: row %d comes before row %d') % (i + 1, i), I('da correggere a mano', 'fix it by hand'), i, 0])
        return casi

    def mostra(self, c):
        return ('✓' if c[0] else ('' if c[1] else '–'), c[2], c[3])

    def gira(self, i):
        if i:
            c = self.casi[int(i)]
            c[0] = not c[0] and c[1]
            self.t.item(i, values=self.mostra(c))

    def disegna(self):
        w, I, n = self.w, _lingua, len(self.casi)
        self.testata('cerca', ('#12a37a', '#0b6b50'), '#8ff5d6', I('Controllo dei tempi', 'Timing check'), I('%d sillabe, da %s a %s; il brano dura %s', '%d syllables, from %s to %s; the song lasts %s') % (
            len(w.sylt_entries), w._fmt_time(w.sylt_entries[0][1]), w._fmt_time(w.sylt_entries[-1][1]), w._fmt_time(w._mp3_dur())))
        if not n:
            self.scritta(self.L / 2.0, 110, I('Tutto a posto: nessun problema', 'All good: no problems'), self.k['verde'], 20, 'center')
            self.tasto(self.L / 2.0 - 60, 150, 120, 40, 'fatto', 'OK', 'ok', '#35e07a', self.chiudi, True, 15.5)
            self.finito(206)
            return
        h = 34 * min(n, 11) + 14
        self.scheda(66, h + 48, 'righe', '#ffb340', (I('Da guardare: %d   (tocca una riga per metterla o toglierla)', 'To check: %d   (tap a row to include or exclude it)') if any(c[1] for c in self.casi) else I('Da guardare: %d', 'To check: %d')) % n)
        self.riquadro(26, 104, self.L - 52, h, self.t.quadro)
        y = 66 + h + 58
        if any(c[1] for c in self.casi):
            self.tasto(138, y, 100, 40, 'tutti', I('Tutti', 'All'), 'ok', '#ffd24a', self.tutti, False, 14.5)
            self.bottoni(y, I('Correggi', 'Fix'), 'chiave', self.correggi)
        else:
            self.tasto(self.L - 14 - 140, y, 140, 40, 'fatto', I('Ho capito', 'Got it'), 'ok', '#35e07a', self.chiudi, True, 15.5)
            self.finito(y + 54)

    def tutti(self):
        for i, c in enumerate(self.casi):
            c[0] = c[1]
            self.t.item(str(i), values=self.mostra(c))

    def correggi(self):
        w, fare = self.w, [c for c in self.casi if c[0]]
        if not fare:
            return
        w._push_undo(_lingua('controllo durata', 'timing check'))
        for c in sorted(fare, key=lambda c: c[4], reverse=True):
            w.sylt_entries.insert(c[4], [' ', c[5]])
        self.chiudi()
        self.aggiorna(_lingua('Corretti %d problemi', '%d problems fixed') % len(fare))


class _ACapo(_Piccola):
    L, ALTO = 700, 650

    def __init__(self, w):
        _Piccola.__init__(self, w, _lingua('A capo', 'Line breaks'))
        self.parole, self.lettere = self.campo('6'), self.campo('32')
        for e in (self.parole, self.lettere):
            e.configure(justify='center')
        self.testo = self.blocco(15)
        self.rileggi()
        self.via()

    def rileggi(self):
        t = self.testo
        t.configure(state='normal')
        t.delete('1.0', 'end')
        for i, r in enumerate(''.join(s for s, _ts in self.w.sylt_entries).split('\n')):
            t.insert('end', '%3d  %s\n' % (i + 1, r))
        t.configure(state='disabled')

    def fai(self, come):
        self.w._push_undo(_lingua('a capo', 'line breaks'))
        come()
        self.aggiorna('')
        self.rileggi()

    def ogni(self, campo, come):
        n = self.numero_di(campo, 0)
        if n > 0:
            self.fai(lambda: come(n))

    def disegna(self):
        I, k, L, w = _lingua, self.k, self.L, self.w
        self.testata('acapo', ('#e8a021', '#b0700c'), '#ffd98a', I('A capo', 'Line breaks'), I('Dove il testo va alla riga dopo', 'Where the lyrics go to the next line'))
        self.scheda(66, 318, 'righe', '#38b6ff', I('Le righe di adesso', 'Current lines'))
        self.riquadro(26, 104, L - 52, 270, self.testo.quadro)
        self.scheda(392, 168, 'acapo', '#ffb340', I('Rifai gli a capo', 'Redo the breaks'))
        y = 430
        for n, s, campo, come in (('parole', I('Ogni quante parole', 'Every how many words'), self.parole, w._wrap_words), ('lettere', I('Ogni quante lettere', 'Every how many letters'), self.lettere, w._wrap_chars)):
            self.scritta(30, y + 17, s, k['testo'], 14.5)
            self.casella(220, y, 70, 34, campo, 4)
            self.tasto(300, y, 110, 34, n, I('Applica', 'Apply'), 'ok', '#35e07a', lambda c=campo, f=come: self.ogni(c, f), False, 14)
            y += 42
        s1, s2 = I('Alla sillaba scelta', 'At the selected syllable'), I('Togli tutti', 'Remove all')
        l1, l2 = self.misura(s1, 14) + 56, self.misura(s2, 14) + 56
        self.tasto(26, y, l1, 34, 'scelta', s1, 'piu', '#ffb340', self.alla_scelta, False, 14)
        self.tasto(34 + l1, y, l2, 34, 'togli', s2, 'cestino', '#ff6b6b', self.togli, False, 14)
        self.tasto(L - 14 - 130, 570, 130, 40, 'fatto', I('Fatto', 'Done'), 'ok', '#35e07a', self.chiudi, True, 15.5)
        self.finito(624)

    def alla_scelta(self):
        from tkinter import messagebox
        w = self.w
        sel = w.tree.selection()
        if not sel:
            messagebox.showinfo(_lingua('A capo', 'Line breaks'), _lingua('Scegli prima una sillaba nella lista', 'Select a syllable in the list first'), parent=self.win)
            return
        i = int(sel[-1])

        def qui():
            if not w.sylt_entries[i][0].startswith('\n'):
                w.sylt_entries[i][0] = '\n' + w.sylt_entries[i][0]
        self.fai(qui)

    def togli(self):
        w = self.w

        def via():
            puliti = [[t.replace('\n', '').replace('\r', ''), ts] for t, ts in w.sylt_entries]
            w.sylt_entries = [p for p in puliti if p[0]]
        self.fai(via)


class _Sopra(object):
    """Messaggi e scelte dei file sempre davanti all'editor (che sta sopra alle altre finestre)."""

    def __init__(self, vero):
        self.vero = vero

    def __getattr__(self, n):
        f = getattr(self.vero, n)
        if not callable(f):
            return f

        def chiama(*a, **k):
            w = _APERTA.get('editor')
            try:
                if 'parent' not in k and w is not None and w.winfo_exists():
                    k['parent'] = w
            except Exception:
                pass
            return f(*a, **k)
        return chiama


def _con_testo(classe):
    def apri(self):
        from tkinter import messagebox
        if not self.sylt_entries:
            messagebox.showwarning(_lingua('Attenzione', 'Warning'), _lingua('Apri prima un file!', 'Open a file first!'), parent=self.root)
            return
        classe(self)
    return apri


def apply():
    if _spenta() or not _versione_5312():
        return False
    from tkinter import filedialog, messagebox
    import moduli.karaoke_editor as KE
    giro = [c for c in KE.KaraokeTimestampEditor.__mro__ if c is not object]
    K = next(c for c in giro if '_bind_keys' in c.__dict__)
    if getattr(K, '_ver364', None) == _VER:
        return True

    def create_ui(self):
        _APERTA['editor'] = self.root
        self._g364 = _Editor(self)
    K._create_ui = create_ui
    K._show_intro_dialog, K._show_outro_dialog = _con_testo(_Apertura), _con_testo(_Chiusura)
    K._show_check_dialog, K._show_wrap_dialog = _con_testo(_Controllo), _con_testo(_ACapo)
    for c in giro:
        if '_integra_midi' in c.__dict__:
            c._integra_midi = lambda self: self.root.title(_lingua('Editor Testo / Tempi', 'Lyrics / Timing Editor'))
        g = getattr(c.__dict__.get('load_file') or c.__dict__.get('copia_su_file'), '__globals__', None)
        if isinstance(g, dict):
            for n, v in (('messagebox', messagebox), ('filedialog', filedialog)):
                if n in g:
                    g[n] = _Sopra(v)
    K._ver364 = _VER
    print('[364] editor testo / tempi')
    return True


def revert():
    pass


_GLIFI = {
    'tabella': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABKCAAAAABhxA60AAABxUlEQVR42u2YvUoDQRDHZz+IXxCNYCNYWIiFSOwsggiKFhZWQgrJA+Q5fAWfwcJSn8AHSBcIoqKdhaAQYwSzu3+L2zu5PQLJ6gaEnWYXZu/+szN7sz+O6LD1hUD21Togtn81C0ZhDKx/zNobSlIoU7LNFGcUzmAYKKxxigJRIApEgSgQBaJAFPgLS6FLF/CFiWGekSx9PDgXJTsw/OaWm1wAWDxJ8PL62SMIbtZ3TZJ+AMAA9cKaFQCARtUv8joGAIC0BmUpVT6ERTurSKHHT4wqu0VW5AjozAPtwdU6fmhRIApMvl0LKZ1uJTKPYB6vFY5AVylnzasd3wqeUToFdXMCnJp7hXadjHTm2a5t9id04fznK3Nix9QUU8SHeUZLEZ8oVYA9vuSlGGY2k1nn3SMIhqVV+yPNUkWjsGbNUsW2X+QNhypK3KWKaTub4l5UUXKKDGNyX/JPbWGYGVvAZI/H+yAKRIFIFWNQxdG8SxXLlipOt7nxoIpaShW9uaAl6Mm7KngwqjDsXl5uGSLKalI08Yv4wS+p8mCvngA2wMMCUe0TSod4vVbo14gE7XRC7aCzQ0JAPF10K+XSn5+fj/Z581bob/3zILL1Xn7zAAAAAElFTkSuQmCC',
    'salva': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAAAAADH8yjkAAACyklEQVR42u2aS2sUQRDH/9UzHsy6kxcEBC9eFg+Cl7iXCBGSHPIdzCXfQw/6SdwkmIMBLyqIqIcsIRH8AJ4CETYQNg9hIct0d3nIzrqT7Xn1zN66bvugflM1/66Zqm6AgNV3xyGXMn32ZYPgwWCE4C1XYt8ewTcARP2AldRlvWsl+axpJLS4X00EIXdNhBWWXJFJI+H9AKDLWTLhhHUVV59IoPDmM/9lWBvxNGkBAMo7Xz/yZew3AGC6enJF1gjBjz/MKc9MGAR4cQ+lrNkd3MuxLEWAWRJkb34yIQLMgMpEkEyoCJBMyACkZyYPIRUgRIZ8RCYhkunlw8txmQqN2p0U/2EPQo8QZPPzmFrTAEI3Xj+rpQB6+69+ZxKSUySocZpVIU4blJWlZICHPb5OL3HXvBd/jN0meCkAQq2jMwqh1p0aUrWUJZPCJv2j9XNPAYCn5j42dMUpiscQ8r5f7U0ez9KLDJm+WUqVaftlTKajatUCgBLfq1xoo4RP81oATN0KS0UsS0v9GwVqP9WBziixOuF7JX71ZhkAyM+QneVjVN+NrqzqdTAW26QAcAAHcAAHcAAHcICCvVty/17ADRcHeFAFAMn/TgAQKXi1vPnTPQXBXABAzM83nt73cwJk5+fWDyTMOkzvpoRgu+g8ZzuIOZi5GEx4TAAS9TbLUOUfR6lQcrsuKCdAYKf4HK/PO/81nw7wsMyhzUxwedhOjQCMQtm0eqfmzXwrmZS/SBYLXNCiryhXqZhasBntEBamctYi4VuWHeHKtQM4gAM4gAM4gAM4QHYLNdwVI/sdO5OPISCMWiBGaAsw+YgANO8PWiDiacsQjD5MG9YU2BFMPiSdPGCa2B1m+iMOB4Py0WbF2t9tHxqHtPJVeROLQHmrwFZVBzdMjWGrsqMnhl1CqfigLkAIWpOKoBWAAALWdsse/zF0tce7awDhH6H2x1GtbTFyAAAAAElFTkSuQmCC',
    'copia': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAAAAADH8yjkAAAB00lEQVR42u2avU7DQAzH7UtSCpXaIgYeANGGiY2FkddCTLwFz8DWhZUPMXcFIaSq4mNAiJaU0qAzQ6o0QXf0SJwByf+lUtPe73xOfPY5AGYpCHtjTaWkx70u2MbHzpAYNAg9C0Cf7M08KKt4vYPGC0hrd5uApQFAU2W5UqszDA+Aq/7SORQdev7pu/6wqJYBaFTMBGyiC4BwtPuGf0cgtfotQicLXt4LWfBFrj4IsJAFgasPgKjIjUS0iDkVSwACEEDyJKMhRqffIToEbPoNoEAb/hCn2yqRyzpoK0BpaASGcDufN274y4NdHIGyEXy9fbzfMG0YgAAIzb6DAdHl0Y2VsPPAkf88dVDlfNh+pSRtgzP61Cal6ZmLpnQKnhmAHysc6Q88b00yvkJq37eTLVMx5T/1moQKAQhAAAIQgAAEIAABCEAAJU8d3UuQbD2dqbPZALl6OlNncwHy9fSizgYkHsDPA9z0YJYLUL2TyXLm/X8ssDUoKlui5N6tXVS8RI8HXBYY+wzR1eEtD8DSZ4gjUGwWGPsMCjSbk419Bs35oFn6DLKjCUAAAhCAAAAA1JR48p+ZDXCOMUPujtcTzzLTcMDRJBrmm0Q5dTle8wmtzvwGq2whXxjx7rQAAAAASUVORK5CYII=',
    'cartella': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABICAAAAAAsDK+/AAADKUlEQVR42rWYvWsUURTFz3tv1hAQVCxiYSMpRKImfmBnIyJWib2VRjDY2BjFNFY2/gWKqKCFWOWjs7ERPyoxWROwCAEhEtRKCRrnvXssdmZndrPOzs6+d6qFnbm/ueedd+cD0Dj17ItlZ/16OxUhQj8yuPmbRXozBqP6IUyTVv5b3lluXgFM9fonYusKO7Dk45192PScliRdZ5GkWH48Xt2mdZGiyxeSjLl5tapNyhoA2Frt+O/AMEQDEI0n139FtgqBJB2XO/9Zm3ENB8Vy6WQ1mwoBwJk1xnmbihWpHgEqwr4FimscxKe7Smyr9hIEIHpl5H8nONy+q5wBQDGrn7UUmPHj/dzGtgO6WAStcTa1ybKbvl/b1kM3ABBhaD61yRYrJu9A9wqAAdI0dZOLeb6thxIAaJ2lqYusvFO6ZwAQYd9CmQ4o/DvcYpIut1us2Ri/tV5mMkjtAFTLpZWT07x3f3/hSrmZi86A2NHWe0kJzM+V4kO+gZ3MLS2nCkdRZGudV6+XsVXYorAkoOKdpdmfUslPdgQYuGqAGMkUskzuG5HINoBSDgODlQCRTc7btds4APxpYVwbQJHnLp/YW9GkQUSAwaNGA/br6wd141p2stI7HtKj/lyHyQOUVi8YWycVlU6LRC4WTrXMIoNJbonHDpyzJ/OzSKIb0t9TYvsUppnOAQyPHVQG8Eo4rfMb7IJyXutDqaEMoJwZLzu9y2tL59oZG6FngGBVh3QIxMsM4MyEd4eMe6GzDI0GcGjpg845pH07JFhwOqhDnM9q8uhh7w6p5aXmQ1IYh+acSQHUE1C+HZJZpK5oHD1C492hReWagIkwDqWL7FSIDM1B0qqbI6P+M1RfVEwBv0M4NO9ME7AngEMyByYvgUCsIt8N6PoxYfP9oOa7fpIh+L+F5TPEgABR9UUlIQGNDIUDJBkKBmjMoZCAJEPBAGmGQgGaGQoGSDMUCtDMUCBAlqFQgGaGAgGyDIUB5DIUCJBlKAwgl6EggHyGwgByGQoCyGcI0PTfwKcsQ4DegOcHIqtmswwBuET6/HpA4dpQ67e3yTXxSJA/rw61LOw/IxJ/yJuTUD4AAAAASUVORK5CYII=',
    'giu': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAAA0CAAAAABQ7GIFAAACHUlEQVR42rWYy05UQRCG/6pu1oRH8FlYuvM5WCiZEEIIjgbRcAkhE4KGoATIZDQ8AxuehA0rE3dsqqnfxRwj4lzOpbsf4PvqP93p6lPA4uDeWWT5/WARWLplwXW7FA5fmQrKLKYXi/JzSUrxAfKXWETJZXrnXg7vfhf8ZQrFBCm+hQ5ppc6QcajQhetSBuP1gkIk/ihjMH6PIoBKGJUwGEdBFABUtIDBONIxH1DNv9PGoar+OU0iepXXYLzSpzeEqlzmNBgv5W/94wy4yGcwXuD5DSqK81wG4zn+v6FF8S2PwfgVkzqAKM5yGIxnmNxh8him8wFRnHY1GE8xvUOK4ks3g/EzZnVgUZx0MRhPMLvDdzPM5wMScNzWYDxGmPuCkIBBO4NxUIMPSMBRG4PxqBa/raE+H5CAw6YG42FtPiABB80MxoMGfEAC9psYjPuN+JUh1XzWe+JeQz4gAbt1Mxh3G/MBCfhEq5HBjR9b8AEJ2KmTwbjTil8Z5u2DJ35oyQckYnteBuM2Yus/GAl4P3Mf3Piudf1Vhv6Mr+SJ/Q71VxmmGzyx36n+KsPWFIMnbnWsvzJsTjR44mYGPiARGxMMnriRhT/FkJEPSMT6M4MnrmfjA4hY+8fgiWvI+QcvEb0nBk/s5ax/nKHHx8rgj+wh+wQiYrXK4ImrKDDhiHhDT2RyvkaRCUrEipGkraDQhCZg+ebh4WYZTaYnvwGmH2RojfGLRgAAAABJRU5ErkJggg==',
    'play': 'iVBORw0KGgoAAAANSUhEUgAAAFEAAABgCAAAAABAwsHiAAACvklEQVR42s2Zv0tWcRjFn/feN8pAyIKgaGgoKCiwQaihCISCCCKHGlpqCSIICWpJo6UaamhyaWlpSSiHClwaWhwqMYiQkBoEhUAQNDTv8/1+Gnyt/PH63vfeM3j+gMPzwLn3e55zzFJr6x2e9YmXZ8yqFSuP1Dq+sog37WapgPLwNFmAGCK/H7ZakpQlbBkhq83oMHq+/Oo3cJYQM+jfV3b1TzHwDyEwfXuTpWXGnGU5HD52lhqTlYgOT3dZJZExQohMXrXCq7MWHN51FF19TUaikz3aVkyc1IHD2IVC4qzHSMzg1YECq1MfITBzZ7OliYwRHEZOm1V1jMQMnu1pbnUaIAR+Xm9KnDSEw/tjTYzZmJHo+JPtucVJHjj8uJRXnJCX8/WhfKvnZCQ4v+615BEnueHw5WwOceZnJDo839twdZpBCEx1Jw3ESXNwGDq+/upNMhKd2LdzPXHSNEJk/PI64qQAHAbrO5oijERn/n49R0MxrONoCjISM3ixpqOhMOo5GkrA4UPnKnGWYVx0NLtXOBrKIUQmVjgaymKVoynNSHQW/nc0COAwdvGvOBWMxAwGDtZWR4PgzPRssVTHuOhoTlkiZCRm0GupkBHcuWYVTIhoc+1aRgtpn5gR+y5mNFtITI2qibceF88YK4N69UhnDCS3xsRf4V3lV+jwWfmnCM5MT4vubyb/46pfhegsPG4Tvlzq11XtAOQupZYNVTeq24sZ9O8XOlKH0S6ha47O/AOls3cYPCK8PkJk/IrwQooO0ivOYeiE8NIMganuVHcNyy/2pVShUaDSVPKxVZh8qNMZdYIkT7nUSVwtLaxWNmqiqU5dg2uT4ZjBgDK9Vifs8hZA3VSo25TSjY++lRqWN2c35e1e6+iyBrJLUL4encNrLemCpCVN7OS32oxvRU1uajt6h2d9cuCcpm3+A/j3MTVOYas1AAAAAElFTkSuQmCC',
    'da': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAAAAADH8yjkAAADaklEQVR42u1awU4UQRB91T27RAaGgwTQGE9GEi/GBC9qggn4A9wNCZ+gZzzo0Q/gRgJI4CM8aOKGGLkQ4wHigahRJPGAsBiY7ioPs7MMssz04nQwZvuyPdOdetvVVV1v3gxAwPjSZiwlt8PNpXGAAEI0J57aXASC6l0Ra7h862ysrPQqYF4OfK3gQOZBYy+thq9m9bh+fkOUNwBR3fT5ipA/APpCcQCfLSaB36bQAThvgKIYasQAtTeUaflRxM0VGqjsYpmbf43zvZALwAr1GABVLwCwlFpi0QB+HQqASghWZ3QRq40nb+oAVM/l4dGxq7CKAAhrfHr5euPrHgMI7z29notw+lloeX0wMzGafC9iRazI+8koMzC4zvZ0KzkARibQRUREpHSggerjXTFGdh9VAR1olYx1YULMWQBY9oYoEyKkgVsfRD7cAnT2Pg3tCZcAAFAF/Wtr/agcv3tWgKyLUosa/f3QTct/56Jjm6x1M6vo+J2iTc7LA1Yb07U6AK5bKJEEIfkhhg4VgPDus9wwdUo08+3dwqvsVBLcf3j7UuCQaMilBfZo7S+io1OHEL1oNafNPUhiiZmZbWyk1qsaCKR6a2Jim4wVGIA7x1lMTzWFRXcu5QwgsYwmEaoxKu5Uto2CI1Npb0p8VDRFI4ElgGwwQsoDAGGgO+l1D4C81OQg3eSgQ1s6AB2AUrnpEREVSKaGwDWZ3QAYCoRKelkhKuSkbQGwQj0W2mksQX4YocJS6cSuj3NU+ZlMpogcOKlTTW7FUR05aRsV7YiAIUu5CgiXCy9KH6br175DWtSHwY9h8UP8P5BoZMM7Uj3poqrcCS2d/yY7hul07USYFnDSdvKgmWg3d0hA0rfW555oTpmsGCGAIKWOF3tQ7lEBBYFQ3NRoRMg1/gJnVoRsFLkTo05F6wB0ANoDMNw4mowXAMH2ftLb34Z4AGBZNVoA0WZV2IeLaDbtzbYjp5/3g7hnKeF0MWTRVQzxLucUCFKJbporSJWjm55dUjtHUdC7rOldmG0hLT8qVVouSRx30k1VeHl4dPwPeX/9a53L0k2p0t3iBcV+LH+ZaP5fsfh/SdRhFf8HgPFr36gteIwjwZZ6C/YHwHirZvy6aAZY8Pvhhv9PTwjRvK8VzEcNlvBgufzPf+LN5QcA4Tc5n74VDWzJMwAAAABJRU5ErkJggg==',
    'stop': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAAAAADH8yjkAAAA50lEQVR42u3arQ0CQRAF4Dc7FkEASQVgaARyIaEALA7qoIfrAAGFoCAnTuL4yRWwu4MAQQE7ijcFvC87I/cJoGm0nk/7ASUnd5dT/dAEQLFszWXaJRRQbM1iyqXTc4pmWyhQWUw+L0jRKsjwPLay6/85hNxmulm55UOsf9f9GOIFwNCT58AcAXlJclvQ9wwG3wkgQIAAAQIECBAgQIAAAQIECBAgQIAAAQIECBAgQIAAgX8Esm9+Dh0cP3wNXWjME7AmHMRzQ3Jwrz24Fzeg2PlVT3afcotreUY+9Z/FpHj953qsH5rwBqswT8CzBa5zAAAAAElFTkSuQmCC',
    'ora': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAAAAADH8yjkAAAFEUlEQVR42rVaS2xVVRRdZ5/7Hm2D6dNoIJEHbSINyCdETP1ETNUBlFBKQgdGQwiiZUDioE4cMWAiDozKTJ1KShocijIgaYBoBBsSpJQUE5CigYSkljw+8s7Zy0Epn/e7977eswdvcu9b6+7P2Wefs7dBYxFRBdCxYlVX56JC+4Icyv/N/Hvj8uT4xSuPHjcQ0/CppQLFN3pe7lpY9aw0+fvoqSlAjEdzYiyAzr3HSyRJ57xXJUlV750jSZaO7+0EYE2z8JtGSiRd2SurRH3ZkSyNbAJgU+NboOWDMySdqwH+kMQ5kr/tyKWlEEH+owukb4Q+x+HJs++ns1MEbBkjnWci8Y482ZNcCSNYNpwcfo7im+cSKmGBXTfpU8CTpFP+1Q9IEvMUvicdU0uZ/CoXb6YI68ZZVjYh3vNEB6I4/K0zLLNJKfPv1xozRNijzZjnoSd4e1sjhghDqb1bYSb69+ozRBiiU85LvLIuQ4TBeeOT3vv+2gwWffH4vlz2sTrceaVWtArW3tLYPz/8afjSP8VHK25ucRvz1K8rfcwyUTl9DBu7NWa9uuiXt7yy0gHDsfHvuR8A9sfqUObXlUay2BmL7/gzJJcTHItbKlrmlicZxBSnvcZ+106TA3Im/lu8XntG5IFvAcDwywLjcq3BNAmQ04h7VfT5A2oeEVjfu90n2C5Mkkpk1uT+w9dnEQUAmP+cBtmK+cJyjsDqjjUq2eJb/+qA2lkCo62fEpkL9y2gAQSwfPcFtVnjW31xQC0ggLcfB1AA4JD1gCDiO+tos8e3fOltRhAQgwijAQZBiPilvZAQBILNRS8i6G/zJgSB8W3bIKIYQDAZgIoWu8NYCBB0F1XwZksYCwHGt2yAoCdMDM3GUQ/Erg9lIUCw3sqS5TChCAy6lsjKhQxHwIUrZDU0XJgqVstyBJWuqDO9C+hrHr1paqTMzmhx+q/K2zrJt8qbBoujQloNPE5tqxUX5tmBjZUbr0EBM9TEp4v+mAPS/sqKTDkT5dP7wNhaGtDovo3dT1Y/Bvko30QGcHUOGDzaXZl2cqnSRFsTSSW635L85b5hG9Vd9zTKzVX2LqdwMr3uQmonm6vFxLmIMId/LNVL7rXClGbKnEtTNcZ8S9VjlT+i62tS7VEN4W21ztejy6k2tNQF2mW5FDabTsr5cDsmIDgvEyUTbtM3pYty7VLIqmLymvixcHumYswLRkNWFaMQnLhnA9mI9t5JiEydDmUjxekpEcGRcGF6BGJEl060Bam9aO6smBJRe/WnMDZSHJ2yKjD4NkwcGXw3C2zsWXXMXJyetQ8O4v5gGA0OPigxjGn9M3sVnF5qNbMaUO5+FkAFc+CuzK1gyZ9Tn60CXs/l5bF9qpcZ28ix9/Htz+KHbBkcjzyxvSa6FEx1vzy9xEjaa81UjYSdlfVBkovZFPjDVYW+kfaJrNzgeKFdTFOX4wkj9NbaWqWKRZ+6DBytrvJeOdsGhToO1m+BfDJvBnUcatzEmWeTyDfCz6LNpXviGmnza9TNbI1vBTbdatQyx9fF4QMRCoeaapY68lAhHr/Zdq/3vLkr4QHFCDoOp29YDy+DmOQt976ULfexLUhinseHBgYnkg8NXBjMQyTt2EPr7oRjD2d2tzZxPDQWQO/I7bjBjdsjvfOaDZkbPdHK0RNNOHqSZHhmQ8/6msMzY6Mn44dnTMLxn5WrujoWPd2ez+P+/ZnpG1cmxyeuJBr/+R9DmyaJ4IMFUwAAAABJRU5ErkJggg==',
    'righe': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAAAAADH8yjkAAABrklEQVR42u2asU4CQRCG/1kUEi9cC4W1hY+AdsIL8D5aaOkDUHMW8BCWGsIjQEWiBQ8ABd7tjoUF3CJcZG9IMDP9zpfd2Zl//2QBAtqDWcolx9ds0AYIIMR9Fop+DIKpj9hmrvzsLrM8qhsg4ZXUDlacgO5ebQVSYSvtyvM1GzEAmwv6uGSSA9AnpWeQjJQYsmGgAAUowO/j8L6jfQBXwo68HDmAM1imgfnPIzizA+DM9OFtGQiIbh+vcoS1/lg3aZRR1sbE2XXWDUDGXdQoOGrocvYbwPGiSSVoD1FzwetHxBEbjWzU4mr4EVW5FVk6XpE3JdOZ6f178DW9ecpd05wmSzRaXvQFRoX/qih92J3+syVcD+gvgEOKXLAmWA/8a7kPcJAebM3/rRd28KjIjwY/wvXAm/+7AYfqgTf//TgBPfDn/7GLHKwH/vzfKhELN1q4HhSsCdeDgputeqD+QP2B+gP1B+oPVA/UH6g/UH+g/kD9wf/RAwUo4BQAmWz+zMwh2MuMuRnDyQEcxqYne0Q94EX244b81xNCnEjtIIl/vuegMyz/+086G3YAwjcbE4UJfC4TbgAAAABJRU5ErkJggg==',
    'meno': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAAAMCAAAAAC4xefFAAAAeUlEQVR42rXTsQ3DMAxE0SMFtS5cKAO48jiZwWt4B8+QVhMJCGJAtTdQJJ+nuDfAZ0ESjnScnQL9PBIcWAtlygrMhe3W5O/GMof93aNBwkJPw74LRH0AxM9ahNLfIeaV1NXJ6tmGbsCwLD9T+aMFv3J8TYpdj/rZqj+LAOJBGkVWygAAAABJRU5ErkJggg==',
    'piu': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAAAAADH8yjkAAABd0lEQVR42u2aQUoDUQyG/2SmgisX7VZBwb0ncO1CYTxNe5sewYKCpVAKnkDoRhDaRU/gstOZ97toh87OVM2ikOwGMvMl4b0MfwhgNsHJYL5ezwcnEDiYSHdGkuSsKx4EzSYsE5lKTjL9/+9nKFhuMyhZIDPHZUc8clcYYXFA4lZH4rypvMgF6JCB/vUtHwtAAAIQgAAEIAABCEAAAhCAxnJA1CKItC2ORdUkrBORQ1hbIkmo9g9VSkZxTRGiuL9Sg+vN2U5mUr7e5eek0+JlBAF6Y7rZaw9yOr7d2CYDuveiqUJk5+0O/Ua/e1jJvnxcOx7VhE8pO67XYON90agL65H+VYnSUoda+wFqHfofU9eLNu5BhCgeLl1axfJ5BIF9gjhltY2r4hTmSWUOGtt1yltNXjWZ2zVs7RqpFQUTUvyTAxCAAAQgAAEIQAACEIAAHDGgpWlqB4BgRTb6d2WXjgdk8NRIV8oIR7h64r88s13/KcsD13++AcROscsHjV7IAAAAAElFTkSuQmCC',
    'penna': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAAAAADH8yjkAAAC1ElEQVR42u2aTW7TQBzFX2w3iu/AAkFjiTO0B+mq5QhwE6RIqHQJ3fQEyQbBghOwgAWLuHxJSCAkJKRqvh4Lx+k4uInnC7Hofxv592bee7ZHVoCAGQGH55fy6v3sAbIRok+G8UyRJPnzcQKFDOWcRhnSKPIJ8lF0/oKi2QCNiK6QoVxQcj0yskKGScs3JoGCxddkfIUMk9Z/zW8iuoKVr+Ll3SPquApWvop1BZzEVbD4kvUUeYETah1NoeNPvY8CKHAcbw9df6YoAGAvnoLVT8Xlig/sxcphk5+3PxRxFKz+Ky6ra34khU6+y6r1J5pLVr6a9dRef5Q92HzzttrkrxT87wf7+a/4Ant/Xx90P3Sf/5pnfe/IgPvB6udqD6d913snvcknZb+CZ9JW/9cjeNrn0qaC+/u9s4dsh0uPvN7vg10y+ncVwCcln21XUHzq689WlwocNycBbT4ErH9r0ke/mj1cufdzSA4F7nw1miRVIL9foUD1kZqk4Wf3/u92qUC1ZLN+Xnjne3PSOaolm2O9Mgf++d7kUo5pyxecxeB374fimi+5GOeh/my6VGBar/nzEqMI67eTLrBfr/1ZlMgC+tmXQ45pvT5VRuU3Ch1/dvMFnUbwDPvLof6UznxS8fm7a/5kF1/SeTTZHlqS8Ek1nC/oP3KA/zKAL2L303X9/4AvUvpTBvMnKfOV/wH/tv+3/b/tf5J8RyjnKfuPfJy0nwBmKf0BcGBUQn8AXFAl6z8A4Mvqs22CfjajmJaPlPmGCYhhfCRev7fAYD7S+uMrIAb1x19AOvCRmo+U+foJCDc+Eq/fWcCZj7T+uAoIp/64C0gPPlLzkTJfNwHhx0fi9Q8W8OYjrT8ATKr+t/NjwLlIBvDxuvmInYyPk51HR/98AQDjNztO1yKMD9z7RKVvysEow3kYP8P9V1u/w83GQXwgw+jhy+/9W1CX54dA0J8A/gBCPrz6M7qC4QAAAABJRU5ErkJggg==',
    'ok': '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',
    'scelta': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAAAAADH8yjkAAACrklEQVR42u1aPW8TQRB9s2c7lu2YFJESOdREoqBGosQp+ZAVMH+GipIfkDqmSCSoHCIECh8CQpSKpHSqSFDkByRAvHf7KBzbZ/vOsc+33Y7kxrt+b3d2ZmeevIAA1a1TzZStfbpVBQQQlDdpyTbLEKj5Awa+SR/d+AEP5hXQ4KWtHVyyAbm/F3iwZYFX9V7eprJGQFWQXzcp9gjkt+gMbJoWwq4pOAJH4AgmJWDShJzsojBQMMl2OxGBUThHCUZZcpGvjp+urj47USbRjXp9+ebbAgAstUwwfVXDBPi7c8iIzKFG3wJBm+/yUABEls85fXNw3Rno7Ifav2TOj44iQgbx9x7/7eB7/t1ivz+ITwsZd8hB0Pn0/fOxcBVoCvnj3hkEY057aCwzLt519vPDP531K+Ze3zFeb96FjtlAtjiUL2FutuqVypMj6u76vxS765dcs/s1A7bqKwsxtlJvMYiOosC0lgCguMs2SWp+LYXx20Pz4mwwX0IEPmuYE8kg/56a1Pw+H4XfnRdnQ/nSJzA8XxYBoFD4RK25X47E782Li6LBfBkgWOr8UKH0jfxxA14EfnIC+nx0lRYeyj+PFqLxk7uIPo/zvaBfXIz0z/SHHG4djdpZ12IAQIjOiGL2zQOdHSoPJ8/3L2Lgi/de3AonwkBvGnh9BsTiJ080UrOZk9DwqH+mviqGrutBhjh8kibWrqkHYYYx+DMUnD5DKvgRFU2zmUNGJIM08KNKpmazAACFnRTwI2uy5tF6pbLeu7ZnskiNNkujNXI1MeVWcTKCkeKfPoHTB04fOH3g9IHTB04fOH3g9IHTB04fOH3g9IH7g8IROAIbBL5dfF+dwWIuE2fqEMYegcGh2rDrog3gld2HG/afngjKDVs7aJQ7z3Owtp3+8x99ur0GCP4Dw/ZekashICwAAAAASUVORK5CYII=',
    'via': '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',
    'giro': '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',
    'torna': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABRCAAAAAAI1fzsAAAE20lEQVR42rWZW4hWVRTH//tyRrPRmQYqLIlyUEkSIhOzwiQLotF0dGwwi4gIiiAJIgx86EkLoccoix5k0jFfIkiikJy8TJndTBzNFCEaRFHHyzfm7Mu/h3PG73aOc74z5+yXb2D4/r+91l57rbXXB8QtjUe+v3bu48kQKGRpLCuR5M5AFkIIsMLS0o+wC6qQ/a803pE0biP0eNVkvb5d2asoAUDKPLZbr/+FoMzNH7VKge3anqd+LUCbVb0SOerXaGm7apukyDdkqvV7c/VPjQWBfTZ3/UqANt1bBXLWr9DTtntrzv6vOgNtu7chb/9UWBDY1YXojwK0Wd1DFKAfuUjb53pQTPKXkf7nYDHFRQII7JoeX4T/Ixdp8/wWivj9C5HGLt4QoG2yPumZZptCCtLHA7R9YYtPOl+l0lQ0ejoA0OFHDRtrenxifF68IFJYYErn//370KGTAFS9xY8775nHuvrzxocAqBpniINzXXLnQKYLFRJCAej/tHcYsvowTD77J70znhx4Wda0OkMuLwJJZ8n9j0JUnKmaNt8lXzHvfLoVxbmQ3t/1ou7zquzbln6aXDxkXPiH9fx2atlNAm3fzLPx0e7l7q+lH/uIm1ruvGfGrYCnAgDa4MTyw8pdT0ZtBxJsMHw3dcppW7ThT9K56Itn5pZtUGj7MZ5guElP1GmWEgD00l2kDd3EM3PKt1cmEQzfT938CqUBdB6l9SHh1NQyIcmGRgAAhJJo2cwwMRju0eVLrdAaR2gQAEABr7tRwqaKG6dwy/56QuMACI3Oa6OExyoIMo6QAQAEWOacJ2l5eELFC0yhtY6QCYAAr4RChmsr05JCSy0hGwABPqQl6fxga2WlVGjdW03ICBBq0gAdScs3q74vawkZAVB4ko6k88eaRHUL01JFyAqAws7QSXyiqhp7dfHpfdrm0AyJ9ygAeK6sQ0/5oWxDZgsgxC90pOOxidXFxslLS/bkYIPidnhAov0+WVsCciF4fOcVAafmy7oic6lj/ARi4J+wo3pA1pexyx19ESFzw0353xEQEJglYwrl5aV92gCguJC9aT8RAqbG/3fybhozQjM766NHYx0N6TmUwG/+kuTVlzKPizReC8N9RMe3E1eWP7Xw0ldHpMt8ziMJ05zrNyV+mJTeglejnK2T4kwJeD+OSJ0ShuFwYipw47wKd4Qf5wt6+nm0QwDE6WIAwjfdGwL+KgiAmXeHaeA3WdDre7FyAlD+JxQE2EdLOp68uRB9JeY5R9L4z4oxQGFHVJOXFKS/wIVdxambipiwCKUP0pK0XD/+2XdsZ7ch6uzO3SZEEfpdNJ6k4foifh0IsHDYeZLOn2zO//cNobFoiC7sqpbkb4AS6C6N6n+Su75UCDYw1Lf8Y1KuDhJSC2BhP130yjw7Ixo4Jm6noTRIR4+H3+hGOBtyqtR5XLkx3ouNBc+ctX2M3EPL0uLRrSe4SXD6g01pJ7VNLdOmz26XiLYPE5xdsffG7afE21caHbcYG82MHA/OKrs+dpPKde2AbexBECUFOo2P3ird2P+Q2OUyDZGcIQeeGbuhEvjduwzqjhx8p7lu8BgXQlt4rZFpl3fWkuSxdbenCkApZp5u3ICjmzsmxsxN4wn+/g8WTEgZpbTD5weP/3rg0FVAu9pJ6/+PnZ+bFtjMDAAAAABJRU5ErkJggg==',
    'rifai': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABRCAAAAAAI1fzsAAAEzklEQVR42rWYW4hVZRTH/+v7vlPqqKNDF7SX0DQQnQejiyUyDyOEV8yxyXqKCqQXQQgsfKgXK+qhpyAJBB11sgifTIQu3sZLYxjFTIM4Cd0k0bRGY853+few9xnPnNm72eecvb/Hwz7rt7611rduQLNHMOOja6NfPwWDQo6o0mGSvLW+IIJGF8uBju4ZlIoAGLztLUkf7MakO6jmEUoBgKLu3ehMEYCKJOqDCYT8AFCUT7pcqTgAFFTvJmuKA0CoDmyqsVKuACiq3hpCvgAoSu+z4/yQMwAKsr+72g8q99RBtb+7ykq5A6AoB6oI+QOgiAObx/xQAAAK7Nlc8UMhKVaAfbLfuKJuAAix7/nID8UAoBh6XnClyUwkWZSVFAL3So9xaQAlwkBmAKR9JeAe9BiXBNDiQozJUtF0mh+4Fz3GTCzi3gPz2tsfeqCtpZTFn7NTzKBC2Mt9MkE88MT6zsVT8nA1wZVSA8W0515eBsAzzX1Z3QwAXp+vaUHUS4NksD4wnxPsuMjB8j7SeeZ2gr9xxz/aq7fe0F7ioGBgXW1LsolMT5V55hxlcBHZ21xsZHm6Vcb0X3xovjUCAF4UcPXiz7/dLGfQP6zuCMl3cObbp6+P6f/In7SR9p78YWdHW+ZgfDP+40T9z7VBmVj/9iP3eBNFFr764AsHiMoUpsa1IEX/s6uuax9XiDmX6UgyOP60AYDRGR8BDN5NvIHlmbZKrhZdOhF9FAJ3tUJllp4OsDzTNpalNN6ryPevIi151QWwPDOrSn5HRf7oBhhB8wDLvjvyRd39Ix3J4P36+oeUJIBl3+w7tVJja/SF5SsNDEEJgHH6Q2TWH8GTdPywkSFrIsCyr7XKkQbb6Eh6Dk7TkgPA8mS1fMhdQ8GT9FxZZ/wkAyxPzhrfq3QyMtDhhuTXAixPto6Tr9DFAED4juRQJJ05teqmDtU/TRmiJz37RdD0DSyPz6wxhFoyHwoIOEidg/4n1vyt/HjA49oD1OEoQj7ya8SopQBA+WUQbF7+qgnyoRZCAGJgVLHxVjqSf2z1yAT5UHMjwKXG++y/hACsObb2H5Vg5hsMpOX2RkcRhUWWZWv5zYxkHctReG1peNbRePFfkoemJ8uvdL/lhn3r1e6z62YePwKVGIYmKvXNLKuCGhgAJCXM1e0oPFvRDMEYnTatqLgzmtvMCwjO+dQguAICgnnNP+QUwMUIsKgUpBjAd9FjfHAhCgKcCxoQrzuLGplbhulJx1NFAbA7WJLePyq6GMCauCZ/imIAMvVy1FX4ZcUQDHbQkXTsN7qIQBK571rc2e0sZn2usYOWZLDsKoQgavpw8CSDv72iEILG2qiz8bzRUfd8kI3wcYVwqxsFPAdRLd9HM6And5agVf57yAVX4ynT8/QKQIySnI20fCQi0JG9TwKANvUcNelz67wVEzzJY1uXlOrW8f8Xi8Yt//xeW4rXSEC4NDD8681y1s1WuX9YONkdHj5PH++KnK13sTLyWkq6l6p9Ucv7W+DifESS9aW0TZ9pP1ksYd0gaRvaeFn/5eQVSzSmv/476Rtg+HAhS1HXwP3bh0jSOR/q2XqNck+mciIamLJ611D9V7iyUFSm/bdoB0xtf2zpgrlt07JmPo6e3nYhufn9DzYYEPogNcZ7AAAAAElFTkSuQmCC',
    'cestino': 'iVBORw0KGgoAAAANSUhEUgAAAFkAAABgCAAAAABTFYEWAAADaklEQVR42u2ZT2gVVxTGv3PuzBODUBGsERqQQLOQBxYUN8W1uiq4KpUsXJRWaRdCaRdZdxdIN2YjBJKFuMkmqyzcuVCku4QgKEFIJCGhECSNpDPnfF28F8y8NzPvjyO4mG81XO77vTP3nDP33HOBIoli5Pbi6wNnnvzg9eLtEahgYAkwucZyrU0CA6NF4nnSzAuxbkbOxzIgWkK8xMR62GwJl+IwGDpglofsrUPOIgwGvs6kbVaRWi+U8PpAaNFnnpJk2XoYSab+rCA+ckeDXXkBAUBZf/SGub+78MM4BQBx9e9g/Zoc4Q8mJFM+OV046fQTpiQT/o4oH5IjogkA1L3JvYbng3Vvcu0LCoAm2DcZOAsBPDzfCv8Vennr+Q0LEHxZ8Nf5w42W6e9K8kDkXcvYRtGSQrQ76NpA1cBCm6lHWdUddk5ECNblWUPaekis2OuGpPWQ5k0KFqmd/Tow+9LqZyCAYPRacUAFG21NOnNNs16m2KtdBe7vsHrt3IfcnYXnuaf17yz/HhZOUtyTzfMMqFwmW5IOsy30Fl03YJ8AbNgI/9xSVm41VX4F7qx/gthYvwNRH7mgwaa+t0ocaeHxn8H8zYFGHg7WAOyA1awDdlbbOQgTQZTGla1xrFEKGiKAhDsrjDf3kq9oBarJNfkzJDM3idg7tXqQaaJiOVuGivGjyBL2N9KumoMh3djvVZGXkkmbujhxaUGye7DLwqWJi1NO9lN8PmhX4h0V8k8AgAWmx0ZTzgMAfs6rrhM+yNSK+WTjCiKVWMbf+4eTkPv7cYlFI6zkoD+Qy1bD8VLgTLm5KzxWAe1uMqVDXsKH9mB7JTtCjN5HmVNnd02uyTW5JtfkmlyTa/LnRJajDkC2H1DcBu6XHJMAJM52EuJYAJDx0OSAyyc81gab51yPtQnPNdnQ2E9cLu2Wl5HFxqaZ+OGpvzInFYaZU4eecHrMpPQcUWa0/zL2cLP52zeZll7gt0+nV7/68TsPQ59Tjvr81tfoAKcJAGoO885J6gY37WUtetx/5LlJ+0iEOrtrck2uycOS96tqQHO/g7wq1VxQiKxkNmfh6KuRKtjkvxPbrdaQtre27RlNKjA50ZntbHtPtLFcetffj9yMy43O2yrBybkKbmjmTnYXOALcXHxrH0G1t4s3j1VO/wPrIDetKQOECAAAAABJRU5ErkJggg==',
    'doppio': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAAAAADH8yjkAAABnUlEQVR42u2aP0/CYBDGn3tbCYoRnJgdKOAHMFETP5qLfgu/gC5OLK5owuxqnAgQNkj4k1LMnQOC6UsnvXe7Z2nTJvd7e/f0mrxXIC+HVmfGoiKedZrw41MyEEX1W5EH4IeLLIKW1qcJ5S6QVD7rIDUAJHUIKjr00hGtrs51UkTecVsDaXTrus/g24iTu+uKQtwTKgbAMSoH/w4v1feqEADE/j12WChk5kt+TvYAYAWbkuySEBeZV8H/8tt7AisuKvTfF14EcGA1QEGsWMWW2962gPMJMTfuNV4sAMDi7fZjj9Aeafb/cUIOAKE2kc1nCy+yYjWl8owoD4hvpKTnyZJcHi0p5yVXJtXeWS7tGSuwDGAAAxjAAAYwgAEMYAADGMAABjCAAQxgAAMYAOrb+yGUpQKEG9RJtOxRJpLRKzS3xoVlUgNthq5jEZFROxAADsnjcPjUAIlqamh6Nt2EdIxjzOFCFRnsMIcDBwOAQeBwNt3NpKxVGMAAgEt1m1Ga+YAurfXir6m3jLwVt/qa/XqwGZbm1NT83ae1V9RvvqbZJcLxnggAAAAASUVORK5CYII=',
    'acapo': 'iVBORw0KGgoAAAANSUhEUgAAAEoAAABgCAAAAACfjLv9AAACeElEQVR42u3XvW4TQRAA4NmdMQjoKIht/AAhMQkSNKShCCAKhEyc0EPBk1AQXiA1D4AgcWI4WzRIFAiEKOjoI9EgIgQJ3pkdCv/EcezkcrsSzW3l6vPM3MzcHkDoMcY+2XafbkH4sbCm6vX3zQjSNWVRp19tOHVF1QLptI2QoQEAMBiB2o8vp3Iqp3Iqp3Iqp3Iqp3Lq/1A06RvBglGJQXUZo+GU9fRwcfflxsmscQdh6r2q6rMUpSR4rE5VVSdIX7TDzukiYHpqzN+iFJN5LiCp3gUTUiuUqWSOCQCMORfUVyjFVlcCAA2hUIrJQArqdpRSMicUYXC6MWGEGUQptS5ny26EQikn2aXhZkApJ1WhCEsGpZRUs9bpAIVSblezZzdEoZRbs0FSn0K52JoVirCQUcrJbEidBk8QpdyeCcuuFxVKJYIEFgClkswIRXjjoFRalybEZIlSAP1fKJX29KTs/jAfRzHs9KkjJAs3Vq0/rkJ+vtcG5sLbqiDEOLR61LR4n4IwvUjMr7PGQJyoTkeSlOnjwhGl0tSvHD71Aa7vqWiE833ewL0XqOOvBmp+bKe8gPDnp9+AoOb8+Licrp1kBC3Tq2U2ftKEphpNAwatt8C0vuKMD3p6oOLBAnBh/YGzHmJcax2tr0SwLAAA00a9E2x124CpsdwxPsq9nQuN5dAc+83pqBGa46DPmTYDrf2RYdqs/w2xhqaPC2HW8CA72grJ8cBOYNq6nz2ug+uFqbm0l9Ua2VRcaNazWqNLz1FzKWOOh/Yn0+taNuvwKmZ6U+vl6AWCryR39pTVd/QRYLB1e0dV9d0Za8Ljutra/fn8/Ek+B+Efpv5baWIIaVUAAAAASUVORK5CYII=',
    'su': 'iVBORw0KGgoAAAANSUhEUgAAAFAAAABgCAAAAACvAKrcAAABmElEQVR42u3WPU7DMBQH8PecVB0q0UMAVZmArqgniHolJm7CFapeAKTODNygYoIhKP1ImuTPQFG/EtuJ34Lk/+TB+un52bJNZE5Io1mSzEYUkkhCimIAiCMZsUOTDDmQI5tQR8RLywIACqQC4t6TEQ89CfHYcxdPPVfx3HMTqzwXsdprL9Z5bcV6r52o89qIeq+5aPKaimavmWjjNRHtPHvR1rMV7T07sYlnIzbzzGJTzyQ29/RiG08ntvPqxbZendjeqxZdvCrRzTsXXb1T0d07FiW8QzEU8XZiKOftxUjIAwqkEfH9S69UMp9xKtVyHDwPi0DIIy66l7zuMskFqSLZcDC+yozo3xpgmpgHr3TzAcF83jFdPz30DAVe/JaIb0OJ6/njO6uSetqXkNF/64MJHN/GrCXzhFRYKlqaOrNT8JUYZioqQypJf24Y+2uJ9RVSSRSaNw84GBk3WvocetCDHvSgBz3oQQ960IMe9KAH/weYbUBEhE0mAiJYzXlLtOX5KoDIIniwAIDFgJVUW4bTJJkOrRr+A4qVbVaAANzOAAAAAElFTkSuQmCC',
    'sotto': 'iVBORw0KGgoAAAANSUhEUgAAAFAAAABgCAAAAACvAKrcAAABm0lEQVR42u3Yz07CQBAG8G/KggQSNfEVlMBNw9H4BA1v5NFH8cyFhBcQn8IryhlDY0rpjgdE+dN2d7uTeNnvtEmbX6bTzaZTwJwI/clqNekjgkgi6s2Zmec9khEbGHPKnPIYDQmP0Flozaz1ogOy6I85rTYBALVbVg0XTgADGMAABjCAAQxgAAMYwAAG8N9BBRhGTPq7TmSYRhlQiKANN2W7ZcZsel6tIo1us7JCvvipi64UVYpZgohw83TfNYzg51uRPw0FJq+Pbxh8sGDeB43n23Vk/kvw2/PqZJfX9HVGgpuGU/mNPaNcTstpRncvXS1Vpo6SByBOdS7zinOdxoDCSEjMdTqCkhN3npSY63SE5u7E8Rf3PQnx0PMXjz1f8dTzE4s8H7HYqy+WeXXFcq+eWOXVEas9d9HkuYpmz0208VxEO89etPVsRXvPTnTxbEQ3zyy6eibR3asW63hVYj2vXKzrlYn1vWLRxysS/bxT0dc7Fv29Q1HC2xdlPEBhtOYN84bXIh6gEC+ZmZfx9ntSQhxOk2Q6tPK+ATw6YLFpgCX5AAAAAElFTkSuQmCC',
    'incolla': 'iVBORw0KGgoAAAANSUhEUgAAAE4AAABgCAAAAACWZxuHAAADcklEQVR42u1Yz2sVVxT+7rnje5AS0lLC26ik4qK0G6vFH6AEFSO0i0K7UvSP6M6/oKXtoouAdK9k4UpdKChGJG4KrelCDCIkSkqN1WqaYExm5p6vi5dq4pw78158C5H5djN3zvfOPfec757zHErglRgcPrBzy4d9WPpndnLixt+AD9gQnAcOn33INZgbOwqI2wibBw5eI6l5UJLUkCvJm18AfiNs7/9CtileQvNAnm0hqdzZeiDBrimGnAXkgTP7kRQM1lAlUmDHl4vM2gQhy5XUPAvt54zL36AQP0lWX0nRO+++yth2bZ2D7YfA8LXzRe8EcPDhg5NHtjXWO8dtogJAncNv47fu/4uBoZ2HPgcpAFR02nGdRTp99cwzH+BxdJoGdNWbsb2vbPaOrTqolsX0CDwwkjHNw+vQdpTujQAu8V7E+8QBI/faEdWCQZ4yOwK0HjKnjYzjg/Brjkk8Bsf/P6HimfOvFr6PsuW80nw9wxI0r5YYfIcpDfZi4O3+Yv579N9mzEKn8CLyUxqWd1jV5LFjOWjE6AUYDdyPdi0l+CkaPsbolPMtJxaduNY8Y+5JpIYDzj8StVZUHl1ATPMk+v6iczG1uFhiZoKSTlLtNeVkKrTXIspFN/cksWMHJ0/mttJ1Qwc8XYyL48LTrejKO4ehcyViO4RYXIleIrpZlt1/PnaZ9dg7QU1X09V0Nd1bSheTTyVLO2npii5U9fqRD2w1pvvz97SErLFrc+RmtHux0wPlzg2ctrsyy7vgxw9XTCI5rh0y92t2kcfdpnLvNrnjZhNqn9C803I6dfMdnywxfKlZkV8rw2CHR6G6sK8qX/ctqHZ4FKB7/vP1lRKy5sFv3zMzJZZ3leVkfxJpKhjKi1kjXcrb3aPEkp+sGM67asi0yuvIBzadCu4HxBx08EMxPltRJnY3xUUhzd0TtqLAnPzu9FXFvO+OOWmKWd+jSw24EqCxNGqqRGLGZkbikWtLosyYs4CYivKJJq4UiX7asaIEfdCqil3rgRk7M1FUpk79msZ36xp7fvjYzJSooiyWjin93SmKVhRzbD2qKBU1Ww9RNV1NV9PVdDXdu0mX9pItlVn27GokZ+Vy1TTXOdRdch/90U/pEdvCZ8AxMov9wd8FNCOPAR4nHrMneHwCHvDYPnp35U25Vu6ObofHf2g+0qo9ssk3AAAAAElFTkSuQmCC',
    'ciak': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABcCAAAAAC0S+8yAAAFhElEQVR42u1ZW2xUVRRd55ybtsirGh6BxgopbTWABQ2tTS3TEogk6gfRVCGiED7USPwhKpr4IEqMkmhsjKhRiwFNTFD8ADFQqIXKU6BSHhbUAC3BVhGK0Jbec87y496ZTufOMNPafpjM+ppkbvY6d6+9195nBhgESMcBgGElK2vbbVfT27lQGDQI5QgAonDJupOaHi5UDRKDUI4EgFurPjhqSFIbS1pNPh5hEAMOLqS1AMbdVVl+53AABkL40Yy8PrNZ2P9wcukoABhZ9uK2P0lSu8YyCi6/CL9C/99ACqEBONPKK0pyAFgrZG8UUgIg/ilok3bAiqJgyefNJGldHXVyq13jf9R8CM4AFc1ZUH24myS1NlHBjatJ8o9DXo7sWp/ASVVRGgPccncoNGMEAEMpeivRWqGExNWfd9Xvw5lsCkgRUlowxaQrBQAjSldubQ8qarRLkj2N7z+cCwDYRk3S6mmQKbyBkEJbwLmjrLLkNl/R3pPTUkkAv+354cdmAEJR6h3zCMA4oWPJVA4rmvfYJ78kVrR107MzMwHAURKAQjEtSc1vvTcQCU9uLYCJsyrKp2YB0ELIqO8tFYC/j9TvauwAoLynAQgOOzHJSlC0FVxJIEK4jbIrX6u7FK+NSJJd+9fcP85zOhl9SoUNdEkazolrSH7wrOIVm9sSBrf8Zv4k/+nYFDhYQk3S5Wo4MSILKbS1cArLKksmBxSNBvNHnUEGtQ3KaLG7J4MCAnNg4rTRpEc+atIk2UfRONg7F3DiKCicjCM0pGVnLmQkLxIAxj+w5kAXSbqu4Y1hNfllAWKyLLxAr9MlqbkonB8FIDv0yo6LCZMeB8ay49UR6K0tvx9HhV4+QkPSZY3HLwRyl29qJUmTLC99oMnmRYASgFAOADhFy79uiZyApzN9m1l1JW4bJSWzmqwtDUsxZXGN77DGL7WeAkhAORtJN8YYTeSMSfJkaNbmABMefOdgV6zDWpMPCeBdXrcB1724/aX7PiW1SSFP7dW1Hb560afs5n5HApjHSCqM1iR5be9b88cAQHkd6doUKIIOq0m2z4AEsMV7wmrXktTHPl442e9RBSw+nUKeAupZkuZE9WSvDS4w8u25r56a5nm4ZwBKYPSqK7Qm1boKO+y5r56eruC3mUuS1nZ8/0Lp8F7XjTgXCtanIkVvabR999w9wwEgHKfLq9mfAED1NUYAQgEVu5PlKVwaHbtXzxsTG+iUZxzX8x1HxB+YUE+23KhU/Zl5+L0FE+M57DrfXJfGn55COQoQb3bZBEm3JO3JzxZP8ZwuYN+o8o1jQ3A8RBx2YXVDj02k6NmNzxRlAIBS8VIgJhy/mQJWnr29O3rCCSFpAIydFZpdNCwwD2iFAnDxYP2uxs4+MzOI7d6aYYt7F2J/rI2OctjopIcVfSOoaBAOds711ow5B0R49aRF1tR7K2blBMaaJR0p0XOioe5gCwApaU2SvarUXzO2QYYXlcJl639N2KM8VfNEfiJF4+GmFq9QL431FK36sMkNzMyAon368UZwVGfDo1ZCmOyi2gkzQ7On+5cJ6cQ23OXD9fVHLwEyE7TouyclgiEcLKMmabhnS8ItyG3d/HyxHOhFaMrxDIrImhynIii6G3+/prIyJS37E727ocYFhDxE4/V8PwZyitiZreCYwlIjvb0r4VnswGDyxgsoM3+rHVB+k4O85oBoGfhlNqnEIyUwmPf+OHYPgENNgDRBmiBNkCZIE6QJ0gRpgjRBmiBNkCZIE6QJ/j8EHLKbPmAlgKvdQ3UXJy5LUJw/w6EiYJMElbtRmCEiEOsASDHmPF0OAXrYkOEJPbszpZ/w+wVrNFvz4P9NUNY0FG9QlxduA4WRK/Z1DOpPdvavHUsFJP4FL3YGkZfQA1cAAAAASUVORK5CYII=',
    'fine': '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',
    'cerca': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAAAAADH8yjkAAAH6klEQVR42rVZbWxW1R3/nZf7PKW0QFte1mFLITolVJegEmCOyBjRTZmgZE5m5gZhkS3OD7Itmiy66Ie5RLNki9sM0WQ6jds+gRMMio1SgUkioR1qZ+SlVCilrQ+1b895+e9Dn3vvufd5v2nPp/s8957/7/92zvmf35+h2GAcBkDTshVtSxfNq/EoOzrUe7rn4zMKYMJaVDZYUfEGqL95/ZrlX+GRF+OnP+x4twcQMEg+mAD4hud7iYjIaG1yQ2tLRJTt3N0GcJFYvgDmPfQhERk1JdEZ1mhNRJmXvwFwnkg8BxoePUdklKHCw2pFRPvXA4IlUZ/tPEOki0n3MSzRv1YA1RrBGVa9R6QslR3a0tgTachq1f9Ntpz2IQTR8ZurcpNEy1tkdb5DrDXG5ltlFY3/HIxXLn9db9w7VqvQIKPigddEe7xKAyHxg3FSUelT1mSHLpzv678y9WcUwyo62FACwfGf1D/9K6zzKVkBjHX/5+Qn/cNjiqXr5n+1feVNV+deBEN5x+/sF6YC/R8kY13tiSZe//GS2GfpVU+coGicFJ1YUN5LEveTu2w10eDT1wJgUgrOGGOMcyEFAL5xL0W+VXSsjrFy+bk+a4wrf/IPLQAXPG8XlABuPUSkXYR9rHS2crRdolC+sdRxIyCL2C04sKPfzYcsPVtyxTGROuJopMk8xiBLqCQYlvzbDZmi+yBKBeBpRx9Nn3+77OqRwFMUrj1jvlhafIrAN20YNE1d15RUP+dVjp9oa8JZB4uawERNd+ggTR8srGgHYxKbJ0MERduLIQj8MnSQpq75qPCs8nC3CSw3tr+pcK4y1jwcZKihvlZUfBZ62Omq9kzhmQLPBF9ZPbm2mh3ec+ea0bZCceZs8ZUgGxQ9XNUJwiQ/HIRP0R8LmSDwZKCEpgNVnlAc14z4y8HaL5rz9ySGuj7fAGtGlrEqixGJ3Y4Jj+brJ/HD4ANNj1dpAMBEqtvPVUMfp1i+jQf8vdfY3jnVlzoCWwINDa3Pj8JVo2R9Ax6p2gAAnB/3EZR9Ll/Cj/y3li43sgSFlMT9vghDn6byyt2X/BxS9DySlJsMcy9SkEg3xvKIp1f5/3D8I4H+AInMG36pbdjaeKK2T/oLkfpmIxGCZEGYFb0S8wK/PpW7Shh0jgpKAmDoyEhuJscKZlgUAIHQ95MZAGIXT+WkMLTOj+XYteGCOIFEBgACJ2H9gC+Oqslbc7+JT5xJCgCcCtzFmmMATcHvwf7kAOdCqYtiAPN8R2JoPKl4wiU/OQmNsRjM8l2EDBglBciEas+OAXjB42TCJAKACQrcm8q7Mk3ziAnkKnhMJY8x0iwQrGIA48ESmQNiSZWeEyr3ZQwgEzw2ppP7ZYEPwDAcA7gcWNC0MLnbWxCQI7HVxHt9AFvbCp4U4rpAHl2IAXziP1l8PWmeGtzgryY20hcD6AqlrkmYRoya2nPGE84NxABOquBAuyVtEpnA2aoGy3Ju+K+NHTg9p3Px4dR2E0sWBLojjPHRmJ/55HEER9rWRAuBmdpNfnoIdCJOtj0Q1hx9dSwR/7M5FHE6nZcpLWNh4bUzSd3C0REWXvmVD8ebYenYk65+8xPYQOH15bY8AKcuI02/SFD8siOhhz6ryfMQQ/3nvgbWDCyqtvqV2O6U708WUFDiKecC8kq1FxDWPBBcL+zY0gK7DcfiEecKta06BIm9jof/VjBJBJ4NC3yTWV5NJnn4tXMJVO0FVyqPXmNPNVS+qXq4K+R1NL1YRDeJX7m33Y6ayjm4W74MCBFrrrQU2WoYr+kmhxLYP6syL3lYO+zO2110msA6h2xUdGh+BZFmErdnyCFDjsninJTA7x06R1H3DRC8LIH+MxXKt3asvRT3KLyjEUIq8wBKMjpcYO4eCqkW0rQdXskNa+mAS6kRvdpaHIIL4PaPIrygodfSJXND4FvKYcispoFH6gCR71YuObD85QgpSESG9qZKnlcFaM2eh5oACCk4YwAYY1xKBuD650Zd9/i84L7SNkjsiiBYTXTxLxvrA1Yp97Bkx/5sXP1cbryeLsSFONTyg38mcr6wJIDzHxzt+nRoJAugdu7C5SvXrKwFTMFjQ8s37pngtngtLPW2F1PaXQFkOAdgBzNjmqVmN9VPnd2ueLLhL+Ud2JKHEPXSrX1xet9ol23X8a6RISKXPT0wq0wclrxdwL/WGqONMbZAg2Jij3byW9GbtWWylT+eraiD47dYVmObsS7CwdI2cIbVnZU3iX5bgxTuMyaCMLv0biwgdp2N9zkKtLmI6J/tgICHe61jQ5beLoPAgYbHzpdu1Gki2rcu16iTuFdbN9LvlEFgAmh6+ESxVqPSRDT8wuqw1ejh+9E4vFNf5sxiEpC37TmXa0MpPTVUrgk1fmhXc6RZ6mGrjiB0lEMAkwDqNvyu43LMgvGPXtpxda5J4eb3VhVBeNdHYOUa1o3LvrbsqgUNszzKjgxeONvzv7MGYMLE7ipS3/MaD/cZLd/blOG2fFlY6EQQBTsvEndHbTg8t7KTnQnht6H41FPRXWBLFKFzHpK3tAsXGZujCO83JL+2FrHhrmwE4eh0I3j4XhThWOM0My0Sm7Lk7hpvedOPMBnZvXdNN1vk4U4HwZjD0w0AiTsmAgRLn2EGEL4bIBjbhZlA+I6PoOhPmCkEZckqGmrDzCBsvERERIMbgBlCuO7vF03/qysg/g8jPfRT9JCT5AAAAABJRU5ErkJggg==',
    'chiave': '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',
}


try:
    apply()
except Exception as _e:
    print('patch 364: %s' % _e)
