# 362 - convertitori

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
        return str(Database.get_config('patch_362', '1')).strip() in ('0', 'no', 'off')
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


def _senza(s):
    """Le scritte senza nomi di banchi e di expander di fuori: sono i suoni di KaraDom."""
    import re
    s = str(s or '')
    b = s.lower()
    if 'render offline' in b:
        return _lingua('\U0001f39b Uso i suoni di KaraDom', '\U0001f39b Using the KaraDom sounds')
    if 'x-light' not in b and '.kdl' not in b:
        return s
    if 'soundfont' in b and 'del mixer' in b or 'mixer soundfont' in b:
        return _lingua('\U0001f3b9 Suoni: Expander software di KaraDom', '\U0001f3b9 Sounds: KaraDom software expander')
    if 'non applicat' in b:
        return _lingua('Effetti: uso quelli di base', 'Effects: using the basic ones')
    if 'applicat' in b or 'applied' in b:
        return _lingua("Effetti dell'expander applicati", 'Expander effects applied')
    if 'render' in b or 'banco' in b:
        return _lingua('\U0001f39b Uso i suoni di KaraDom', '\U0001f39b Using the KaraDom sounds')
    if 'software' in b:
        return _lingua('Expander software di KaraDom', 'KaraDom software expander')
    if b.lstrip().startswith('soundfont:'):
        return _lingua('Suoni: quelli di KaraDom', 'Sounds: the KaraDom ones')
    s = re.sub(r"[^\s\"'«»]*\.kdl", _lingua('i suoni di KaraDom', 'the KaraDom sounds'), s, flags=re.I)
    return re.sub(r'\s*\(?X-Light\)?', '', s, flags=re.I).strip()


def _stato(s):
    s = _pulita(_senza(s))
    return {'Pronto.': 'Ready.', 'Completato.': 'Done.', 'Errore.': 'Error.', 'Annullamento in corso...': 'Cancelling...'}.get(s, s) if _lingua(0, 1) else s


class _Mp3(_Attrezzi):
    L, ALTO = 720, 690

    def __init__(self, w):
        import moduli.midi_mp3_exporter as MX
        _Attrezzi.__init__(self, None, MX._('KaraDom — MIDI/KAR → MP3'), w.parent, w.win)
        self.w, self.t = w, MX._
        w.win.minsize(1, 1)
        self.midi, self.esce = self.campo(var=w.midi_var), self.campo(var=w.out_var)
        w._suoni_label, w._suoni_btn = _Finto(self, text='', fg='#ffffff'), _Finto(self, w._pick_sf)
        w._suoni_btn.dove = 'suoni'
        w._btn_start, w._btn_cancel = _Finto(self, w._start, text='Crea MP3', state='normal'), _Finto(self, w._cancel)
        w._log_text = self.blocco()
        w._aggiorna_suoni_row()
        for v in (w.bitrate_var, w.enhance_var, w.status_var):
            v.trace_add('write', lambda *a: self.presto())
        w.progress_var.trace_add('write', lambda *a: self.quanto() if self.viva() else None)
        self.disegna()
        self.centra()
        self.win.attributes('-topmost', False)

    def percento(self):
        return self.w.progress_var.get()

    def disegna(self):
        w, k, L, hc = self.w, self.k, self.L, self.hc is not None
        self.testata('note', ('#7b46e6', '#5a2bbd'), '#b794ff', _lingua('Da MIDI/KAR a MP3', 'MIDI/KAR to MP3'),
                     _lingua('La base diventa un MP3, coi suoni di KaraDom', 'The backing track becomes an MP3, with the KaraDom sounds'))
        y = 66
        self.scheda(y, 168, 'cartella', '#ffb340', 'File')
        self.riga_file(y + 38, 'midi', 'MIDI/KAR', self.midi, 'cartella', w._pick_midi)
        yy = y + 80
        self.scritta(30, yy + 17, _lingua('Suoni', 'Sounds'), k['testo'], 15)
        s, c = _senza(w._suoni_label.cget('text')), str(w._suoni_label.cget('fg')).lower()
        self.metti(self.X0 + 2, yy + 7, _glifo('piano', self.x(20), k['oro'] if hc else '#c99bff'))
        self.scritta(self.X0 + 32, yy + 17, self.accorcia(s, 15, L - self.X0 - 110), k['testo'] if hc else {'#ff9900': '#ffb340', '#00ff00': '#3dff7c'}.get(c, '#dcc2ff'), 15)
        if s != _senza('Expander software (X-Light)'):
            self.tasto(L - 26 - 38, yy, 38, 34, 'suoni', '', 'giu', '#c99bff', w._suoni_btn.invoke)
        self.riga_file(y + 122, 'esce', _lingua('Salva come', 'Save as'), self.esce, 'salva', w._pick_out)

        y += 176
        self.scheda(y, 42, 'stella', '#38b6ff', _lingua('Qualit\xe0', 'Quality'))
        x = self.scelte(self.X0, y + 5, 'q', [(v, v + ' kbps') for v in ('192', '256', '320')], w.bitrate_var.get(), w.bitrate_var.set, 84)
        self.levetta(x + 20, y + 9, 'migliora', _lingua('Volume giusto', 'Even volume'), w.enhance_var.get(), lambda: w.enhance_var.set(not w.enhance_var.get()))

        y += 50
        self.metti(14, y, _tondo(self.x(L - 28), self.x(62), self.x(11), k['fondo'] if hc else ('#141858', '#0f1247'), k['linea'], self.x(1.2)))
        self.avanzo(26, y + 13, L - 26 - 96)
        self.scritta(L / 2.0, y + 44, self.accorcia(_stato(w.status_var.get()), 14, L - 80), k['testo'], 14, 'center')

        y += 70
        self.scheda(y, 226, 'diario', '#3dff7c', _lingua('Cosa sta facendo', 'What is happening'))
        self.riquadro(26, y + 38, L - 52, 176, w._log_text.quadro)

        y += 238
        s, spento = _lingua('Procedi', 'Proceed') if w._pending_export else _lingua('Crea MP3', 'Create MP3'), w._btn_start.cget('state') == 'disabled'
        self.tasto(14, y, 116, 42, 'chiudi', _lingua('Chiudi', 'Close'), 'via', '#8f9bd0', self.chiudi, False, 15.5)
        if w.exporter is not None or w._pending_export:
            self.tasto(L - 14 - 172 - 8 - 124, y, 124, 42, 'annulla', _lingua('Annulla', 'Cancel'), 'via', '#ff6b6b', w._btn_cancel.invoke, False, 15.5)
        if spento:
            self.tasto(L - 14 - 172, y, 172, 42, 'crea', _lingua('Lavoro…', 'Working…'), 'attesa', '#8f9bd0', lambda: None, False, 16)
        else:
            self.tasto(L - 14 - 172, y, 172, 42, 'crea', s, 'via_si', '#35e07a', w._btn_start.invoke, True, 16)
        self.finito(y + 56)

    def chiudi(self):
        from tkinter import messagebox
        w = self.w
        if w.exporter is not None:
            if not messagebox.askyesno(_lingua('MP3 in corso', 'MP3 in progress'), _lingua("Sto creando l'MP3.\n\nLo interrompo e chiudo?", 'The MP3 is being created.\n\nStop and close?'), parent=self.win):
                return
            try:
                w.exporter.cancel()
            except Exception:
                pass
        elif w._pending_export:
            w._cancel()
        if self.viva():
            self.win.destroy()


def _scegli_ingresso(self):
    """Da quale presa entra l'expander: l'elenco si apre sotto la riga Suoni."""
    import moduli.midi_mp3_exporter as MX
    from tkinter import messagebox
    f, voci = self._g362, MX._dispositivi_ingresso()
    if not voci:
        messagebox.showerror(_lingua('Nessun ingresso audio', 'No audio input'), _lingua("Windows non riporta nessun ingresso audio. Collega l'uscita dell'expander a una presa della scheda audio.", 'Windows reports no audio input. Connect the expander output to an input of the audio interface.'), parent=self.win)
        return
    nomi = ['%s  (%d can.)' % (n, c) for _i, n, c in voci]
    c = _Finto(f, values=nomi, valore=next((s for s, v in zip(nomi, voci) if v[1] == MX._ingresso_salvato()[1]), ''))

    def preso():
        i, n, _c = voci[nomi.index(c.get())]
        MX._salva_ingresso(n)
        self.device_ingresso = i
        self._log(_lingua("Ingresso dell'expander: ", 'Expander input: ') + n)
        self._aggiorna_suoni_row()
    f.apri_lista(f.X0, 66 + 80 + 36, f.L - f.X0 - 26, c, preso)


class _Barra(_Finto):
    """L'avanzamento: progress['value'] = quanto."""

    def config(self, **k):
        self.o.update(k)
        if self.fin.viva():
            self.fin.quanto()
    configure = config


class _Cdg(_Attrezzi):
    L, ALTO, X0 = 760, 712, 186

    def __init__(self, w):
        import moduli.cdg_to_sylt as C
        _Attrezzi.__init__(self, None, C._('CDG → SYLT — Estrattore di lyrics karaoke'), w.master or w, w)
        self.w, self.C = w, C
        w.minsize(1, 1)
        w.geometry('')
        self.campi = [self.campo(var=v) for v in (w.cdg_path, w.mp3_path, w.out_dir, w.tess_path)]
        self.lingua = self.campo(var=w.lang)
        self.lingua.configure(justify='center')
        self.colori = _Finto(self, values=list(C.COLOR_PROFILES.keys()), valore=w.color_profile.get())
        w.btn_start, w.btn_lyrics = _Finto(self, lambda: w._on_start(), state='normal'), _Finto(self, lambda: w._open_lyrics_modal())
        self.av = (0, 0, 0, 0)
        w.progress = _Barra(self, value=0)
        w.log = self.blocco()
        self.disegna()
        self.centra()
        w.attributes('-topmost', False)

    def percento(self):
        return self.w.progress.cget('value')

    def disegna(self):
        w, k, L, hc = self.w, self.k, self.L, self.hc is not None
        self.testata('disco', ('#1f8fd6', '#125c9c'), '#8fd8ff', _lingua('Da CDG a MP3 col testo', 'CDG to MP3 with lyrics'),
                     _lingua('Legge le parole del CDG e le mette, coi loro tempi, dentro l\'MP3', 'Reads the CDG words and puts them, with their timing, inside the MP3'))
        y = 66
        self.scheda(y, 210, 'cartella', '#ffb340', 'File')
        for i, (n, s, fai) in enumerate((('cdg', 'CDG', w._browse_cdg), ('mp3', 'MP3', w._browse_mp3), ('esce', _lingua('Salva in', 'Save to'), w._browse_out),
                                         ('tess', _lingua('Lettore (Tesseract)', 'Reader (Tesseract)'), w._browse_tess))):
            self.riga_file(y + 38 + i * 42, n, s, self.campi[i], 'cartella', fai)

        y += 218
        self.scheda(y, 88, 'ruota', '#c99bff', _lingua('Lettura', 'Reading'))
        self.scritta(30, y + 58, _lingua('Lingua', 'Language'), k['testo'], 15)
        self.casella(106, y + 41, 76, 34, self.lingua, 6)
        self.scritta(202, y + 58, _lingua('Colori del CDG', 'CDG colours'), k['testo'], 15)
        x = 212 + self.misura(_lingua('Colori del CDG', 'CDG colours'), 15)
        self.tendina(x, y + 40, L - 26 - x, 'colori', self.colori, lambda: w.color_profile.set(self.colori.get()))
        self.scritta(L - 28, y + 20, _lingua('auto = ci pensa KaraDom', 'auto = KaraDom decides'), k['spento'], 13, 'e')

        y += 98
        messo, spento = bool(w.reference_text_value), w.btn_start.cget('state') == 'disabled'
        mezzo = (L - 28 - 10) / 2.0
        self.tasto(14, y, mezzo, 44, 'testo', _lingua('Testo impostato', 'Lyrics set') if messo else _lingua('Testo del brano…', 'Song lyrics…'), 'ok' if messo else 'righe', '#38b6ff', w.btn_lyrics.invoke, messo, 16)
        if spento:
            self.tasto(24 + mezzo, y, mezzo, 44, 'estrai', _lingua('Lavoro…', 'Working…'), 'attesa', '#8f9bd0', lambda: None, False, 16)
        else:
            self.tasto(24 + mezzo, y, mezzo, 44, 'estrai', _lingua("Estrai e metti nell'MP3", 'Extract into the MP3'), 'via_si', '#35e07a', w.btn_start.invoke, True, 16)

        y += 56
        self.avanzo(14, y, L - 14 - 90)
        y += 26
        self.scheda(y, 222, 'diario', '#3dff7c', _lingua('Cosa sta facendo', 'What is happening'))
        self.riquadro(26, y + 38, L - 52, 172, w.log.quadro)
        self.finito(y + 234)

    def chiudi(self):
        from tkinter import messagebox
        if self.w.btn_start.cget('state') == 'disabled' and not messagebox.askyesno(
                _lingua('Lavoro in corso', 'Working'), _lingua('Sto leggendo il CDG.\n\nChiudo lo stesso?', 'Reading the CDG.\n\nClose anyway?'), parent=self.win):
            return
        self.win.destroy()


class _Testo(_Attrezzi):
    L, ALTO = 640, 640

    def __init__(self, w):
        _Attrezzi.__init__(self, None, _lingua('Testo del brano', 'Song lyrics'), w)
        self.w = w
        self.scritto = self.blocco(15, False)
        if w.reference_text_value:
            self.scritto.insert('1.0', w.reference_text_value)
        self.disegna()
        self.centra()
        self.win.transient(w)
        self.win.grab_set()
        self.scritto.focus_set()

    def disegna(self):
        k, L = self.k, self.L
        self.testata('righe', ('#1f8fd6', '#125c9c'), '#8fd8ff', _lingua('Testo del brano', 'Song lyrics'), _lingua('Una riga per verso. Vuoto = solo quello che si legge dal CDG', 'One line per verse. Empty = only what the CDG says'))
        self.scritta(22, 78, _lingua("Parole e a capo vengono da qui, i tempi dal CDG: serve dove la lettura sbaglia", 'Words and line breaks come from here, timing from the CDG: for bad readings'), k['spento'], 13)
        self.riquadro(14, 96, L - 28, 430, self.scritto.quadro)
        y = 538
        x = 14
        for n, s, g, c, fai, w in (('cerca', _lingua('Cerca su LRCLIB', 'Search LRCLIB'), 'cerca', '#38b6ff', self.cerca, 168), ('svuota', _lingua('Svuota', 'Clear'), 'cestino', '#ff6b6b', self.svuota, 104)):
            self.tasto(x, y, w, 40, n, s, g, c, fai, False, 14.5)
            x += w + 8
        self.tasto(L - 14 - 176 - 8 - 112, y, 112, 40, 'annulla', _lingua('Annulla', 'Cancel'), 'via', '#8f9bd0', self.chiudi, False, 14.5)
        self.tasto(L - 14 - 176, y, 176, 40, 'usa', _lingua('Usa questo testo', 'Use these lyrics'), 'ok', '#35e07a', self.usa, True, 14.5)
        self.finito(y + 54)

    def svuota(self):
        self.scritto.delete('1.0', 'end')

    def cerca(self):
        import re
        import webbrowser
        from pathlib import Path
        from tkinter import messagebox
        from urllib.parse import quote
        import moduli.cdg_to_sylt as C
        w = self.w
        artista, titolo = C.parse_artist_title(Path(w.mp3_path.get().strip() or w.cdg_path.get().strip() or '').stem)

        def pulito(s):
            s = re.sub(r'[\(\[\{].*?[\)\]\}]', ' ', s or '')
            s = re.sub(r'(?i)\b(karall|karaoke|cdg|midi|kar|base|playback|version|live)\b', ' ', s)
            return re.sub(r'\s+', ' ', s).strip(' -_')
        q = (pulito(artista) + ' ' + pulito(titolo)).strip()
        if not q:
            messagebox.showinfo('LRCLIB', _lingua("Scegli prima il file: serve 'Artista - Titolo' nel nome.", "Choose the file first: its name must be 'Artist - Title'."), parent=self.win)
            return
        webbrowser.open('https://lrclib.net/search/' + quote(q))
        w._log(_lingua('\U0001f50e LRCLIB aperto nel browser: ', '\U0001f50e LRCLIB opened in the browser: ') + q)

    def usa(self):
        w = self.w
        w.reference_text_value = self.scritto.get('1.0', 'end').strip()
        if w.reference_text_value:
            w._log(_lingua('✓ Testo impostato: %d parole', '✓ Lyrics set: %d words') % len(w.reference_text_value.split()))
        self.chiudi()
        w._g362.presto()


def apply():
    if _spenta() or not _versione_5312():
        return False
    import moduli.midi_mp3_exporter as MX
    import moduli.cdg_to_sylt as C
    W, V = MX.MidiMp3Window, C.CdgToSyltWindow
    if getattr(W, '_ver362', None) == _VER:
        return True
    if not hasattr(W, '_o362_log'):
        W._o362_log, W._o362_errore = W._log, W._done_error

    def build(self):
        self._g362 = _Mp3(self)

    def log(self, text):
        W._o362_log(self, _senza(text))

    def errore(self, error):
        W._o362_errore(self, _senza(error))
        self._g362.presto()

    def build_ui(self):
        self._g362 = _Cdg(self)

    def testo(self):
        _Testo(self)
    W._build, W._log, W._done_error, W._pick_ingresso = build, log, errore, _scegli_ingresso
    W._center = lambda self: None
    V._build_ui, V._open_lyrics_modal = build_ui, testo
    V._center_window = V._setup_style = lambda self: None
    W._ver362 = _VER
    print('[362] convertitori')
    return True


def revert():
    pass


_GLIFI = {
    'note': 'iVBORw0KGgoAAAANSUhEUgAAAFkAAABgCAAAAABTFYEWAAAE80lEQVR42u2ZzW9UVRjGn/ecW5Tw1ZQifoLETAcEEk21MyhtE2NM2Ljxg5UbF8Zo4sIQl/4L7vwKuDBRMJHEhcTERUFmasAILQWEEDGo4aPW0A8o6NxzzuNi2plpmXvuvXOnK7mbWcw5v3nue8553/c5A7TpERUEABBse+PAJXNuN6QtVFG0AFS+sLOYWwYAfFXaRQ3yxf5CjwLgqMTqS9IOqu4pDBZ6NABLJQIAbD0aNermwkAxpxqpcwOyUDt6Cv2LtGYg17TmiwOFvDSnpibXtOYLg305BcCgKTUVuU7tGyjkdLTWVOT6au3oL+YknpqIXNe6o7+v2R5oiVzfA8WBvp4U1BiyEgsg2FIY7MuJf7XSkZXDsnwxXQQS/uT2z847kjShdUz/RCrGM9Mkw9aoJBn1iqKP9VaCLBGQqCA/ePGebMlbRX3RoTOuWCSZWbeAwlI9d8mNCxS0l+pY21Lt00xrKDqQKddOzXTUooGJkfIPt4+3izxPHR8plU9PApukHWQ6KqWB8dFyeew6ABXYjswrWIvAidLw6DQApeiccdn2xjz12khp+PTkPNUtGBO0HtfRUnksgpqeXKOeLJfGpqOp6ci1CJwsD49N+anJyfWddTQRNRl5nnp1pDQcF4FUZFap5cRaE5Nl/ERp+NRMOmo8mVJ5qTSdnppEc3jkppbU1CRZVFaJM5ZLUVMc71bY/yk5aFMbL4JF3XjQjpsN2Ln+JWiAB9m51gL337dcZq9NGCjdLrJy9t4XXiw83Alw8tej3/zoYhd2Q4WOjrPrvZ2/Rsc7F0iSrupnfnr5Met1QAnJGk//TNrQOkc6Z0NHjlXaQA7w2i2GttFRWRvj2hKRA7xFmsVuzWYna+ymsZF+sPUzqOyWfU7UUpxu9ekKn7CWyYF7ZafRS5GRrNpDWYpcp9n7FHQKskhCEy/YBZs0iypFRwCiY+YAgEMxxvAHDXc7DljeIZXbJj5RiQs2JSOLstjwfH/+gZVy48qZoaEJfwwBrFyb6JJCAcX9M/XzM7F3a6f3DArWzdDF3/ZorPnQkSY01jlrQkP+8+Ut0kfunvKT/62Ct52mMw0DXTj3GU1e8aeP7PiXArQtHt4WSuMdjAS0MU3q7DU4n62/oqDs1m+7TccdN1RxK3OGno6PHFWC1V+vNUH6PuCI9yJXvofGxwyjwxWVnwXrZ1xkoJ0b7wJ6nWF6MjT2RisK+QGAA9EDfGQludsmQrSzNzcINt7w7B5ftdJ4n5Xm0yrcA423adkSWbQeav66FR4SDRz0hNlfYZV0n22musKTnSLAuVY1AwqPjDBcFEsb8vh6KACTvsMf08kodB3kglbGhuT+1dV6EmYgQwFvXiYZhsYYE4Yk/3h9vlDFkKe7vWlYBOveG61POPFuF1R1gkx2ehPP1c0z4nWE2kI9UXx84yre+P3ssVFAz+cy7wpanlJxpUMW5JygNlr94ktZDhecjjGxNKKCQCulg0CJqY1WQ/42oJSg2tGZajEyC6y073Q7V8ll6PwO+FLWoSwtpSeLGu6M7Q58VuOTKNEhP88AhqjV55qjDX/rUpLJeW/9uxnacPrJjLZcozhxZzYMOTmYJRZz6O2LOxljeb63DaZcY81HJK21VcNoSe7ryqx4LhsWvrhe1zz11bOZrz6k3uU+uuu5LQ+txOzl84e/uwjtMv5z9R+EW1dhoTwQHAAAAABJRU5ErkJggg==',
    'cartella': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABICAAAAAAsDK+/AAADKUlEQVR42rWYvWsUURTFz3tv1hAQVCxiYSMpRKImfmBnIyJWib2VRjDY2BjFNFY2/gWKqKCFWOWjs7ERPyoxWROwCAEhEtRKCRrnvXssdmZndrPOzs6+d6qFnbm/ueedd+cD0Dj17ItlZ/16OxUhQj8yuPmbRXozBqP6IUyTVv5b3lluXgFM9fonYusKO7Dk45192PScliRdZ5GkWH48Xt2mdZGiyxeSjLl5tapNyhoA2Frt+O/AMEQDEI0n139FtgqBJB2XO/9Zm3ENB8Vy6WQ1mwoBwJk1xnmbihWpHgEqwr4FimscxKe7Smyr9hIEIHpl5H8nONy+q5wBQDGrn7UUmPHj/dzGtgO6WAStcTa1ybKbvl/b1kM3ABBhaD61yRYrJu9A9wqAAdI0dZOLeb6thxIAaJ2lqYusvFO6ZwAQYd9CmQ4o/DvcYpIut1us2Ri/tV5mMkjtAFTLpZWT07x3f3/hSrmZi86A2NHWe0kJzM+V4kO+gZ3MLS2nCkdRZGudV6+XsVXYorAkoOKdpdmfUslPdgQYuGqAGMkUskzuG5HINoBSDgODlQCRTc7btds4APxpYVwbQJHnLp/YW9GkQUSAwaNGA/br6wd141p2stI7HtKj/lyHyQOUVi8YWycVlU6LRC4WTrXMIoNJbonHDpyzJ/OzSKIb0t9TYvsUppnOAQyPHVQG8Eo4rfMb7IJyXutDqaEMoJwZLzu9y2tL59oZG6FngGBVh3QIxMsM4MyEd4eMe6GzDI0GcGjpg845pH07JFhwOqhDnM9q8uhh7w6p5aXmQ1IYh+acSQHUE1C+HZJZpK5oHD1C492hReWagIkwDqWL7FSIDM1B0qqbI6P+M1RfVEwBv0M4NO9ME7AngEMyByYvgUCsIt8N6PoxYfP9oOa7fpIh+L+F5TPEgABR9UUlIQGNDIUDJBkKBmjMoZCAJEPBAGmGQgGaGQoGSDMUCtDMUCBAlqFQgGaGAgGyDIUB5DIUCJBlKAwgl6EggHyGwgByGQoCyGcI0PTfwKcsQ4DegOcHIqtmswwBuET6/HpA4dpQ67e3yTXxSJA/rw61LOw/IxJ/yJuTUD4AAAAASUVORK5CYII=',
    'piano': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAAAAADH8yjkAAAB90lEQVR42u2avU7jQBSFzx07DQjHiBaJLsU2PMSGp9unIFsA70BNRLlvEGlT0CCHFSCIkzkUjn8ZM5Y2U3GnivJdz6drR5F15gICTK8WOfe81ourKSCAILlkoHWZQGCO5txu7P53t5st50cGmPE9VAfvnEF+3m4jhFrbaBr9+kEDAGx8Lz31HMirGpoD+XtKCdYBZSl5XHz8V+slcSvLGh9v1uTCwvR0/iS7yzn+M3Z0Vdb4eGePuMSPz1Xphj0N72p8vFVTCjCSyj7qu6UjEXp5Z49KQJY/ArL3mRH08/YeBoGXClSgAhWoQAUqUIEKVKACFahABSpQwX8K1m/OuINv62HcI2D0Opc1yToxKZJWuXuN6OefIxiSlllaRX1GJg+ukPJhImYIByBIMxZZrEMAg8nNMsuy1S6utassy5Y3k7JdH/cKYIDD9Dg9W9GSlquz9Dg9bNxOH28KYtfjsgYvqHO3IoszsEN5czkFsJBm7jYSYetyH/cK0M7m6ixuMNe/ChWoQAUqUIEKvpugeqsQ6Zx/Sv0m9on5eINVgrx7gkjkvczHG6wUyEks7SrhWPqYj9cMrgPr7qGzi/l4yTbBj9zj+1MbdQ/8u8MDfe+FX3EBABvdBx97AH6HHdwIP3oiSGahOpglxXgOLq73P/6TL64vAMEHeyYyfQM2kLkAAAAASUVORK5CYII=',
    'salva': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAAAAADH8yjkAAACyklEQVR42u2aS2sUQRDH/9UzHsy6kxcEBC9eFg+Cl7iXCBGSHPIdzCXfQw/6SdwkmIMBLyqIqIcsIRH8AJ4CETYQNg9hIct0d3nIzrqT7Xn1zN66bvugflM1/66Zqm6AgNV3xyGXMn32ZYPgwWCE4C1XYt8ewTcARP2AldRlvWsl+axpJLS4X00EIXdNhBWWXJFJI+H9AKDLWTLhhHUVV59IoPDmM/9lWBvxNGkBAMo7Xz/yZew3AGC6enJF1gjBjz/MKc9MGAR4cQ+lrNkd3MuxLEWAWRJkb34yIQLMgMpEkEyoCJBMyACkZyYPIRUgRIZ8RCYhkunlw8txmQqN2p0U/2EPQo8QZPPzmFrTAEI3Xj+rpQB6+69+ZxKSUySocZpVIU4blJWlZICHPb5OL3HXvBd/jN0meCkAQq2jMwqh1p0aUrWUJZPCJv2j9XNPAYCn5j42dMUpiscQ8r5f7U0ez9KLDJm+WUqVaftlTKajatUCgBLfq1xoo4RP81oATN0KS0UsS0v9GwVqP9WBziixOuF7JX71ZhkAyM+QneVjVN+NrqzqdTAW26QAcAAHcAAHcAAHcICCvVty/17ADRcHeFAFAMn/TgAQKXi1vPnTPQXBXABAzM83nt73cwJk5+fWDyTMOkzvpoRgu+g8ZzuIOZi5GEx4TAAS9TbLUOUfR6lQcrsuKCdAYKf4HK/PO/81nw7wsMyhzUxwedhOjQCMQtm0eqfmzXwrmZS/SBYLXNCiryhXqZhasBntEBamctYi4VuWHeHKtQM4gAM4gAM4gAM4QHYLNdwVI/sdO5OPISCMWiBGaAsw+YgANO8PWiDiacsQjD5MG9YU2BFMPiSdPGCa2B1m+iMOB4Py0WbF2t9tHxqHtPJVeROLQHmrwFZVBzdMjWGrsqMnhl1CqfigLkAIWpOKoBWAAALWdsse/zF0tce7awDhH6H2x1GtbTFyAAAAAElFTkSuQmCC',
    'stella': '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',
    'diario': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABNCAAAAAB8wT4MAAADS0lEQVR42u1Zz2sdVRT+zrkvsU2LNQF/9Ke+ShTFUF0JpoVUKFS76b60dNEuK6KI4B+gVQNu3AhG3OlKNCJmobRItdBuGqIJDW0JVmwTbaxgwnszc8/XxcybN2/TRe7cjbxvNXcW586595zvfHMOoJCTP/zl166c3Q2HLrSBUDgFRG3vpwfz9a03vnS+tG/YPCIh5nl3DWpA83dm3kifkaehHftofnKjlYagtTQ1CoeBn5gwh/fpC8UpKV66zXDcmQBOMCvXKb/NXVDZfpttb2HwCVeaOGe+3MBsfRcUQAPvl36FIOWUjkn3JoWbxyCAeD1Mh3A4vtIYQSVUTIYhALjpEanBPgSPaqvnhbTzh2wdrGMHrOsSrerSdRhAl85WX28Yxln9Trqf6m1xvlh+LAjfwUwm8fhqN4wSni7z4F0yS8OQkZMAjtOnRpI+4bSodDL59ZXwPHsbKs6/9pHCU1QwfWytvFvhwxN7NeiAls4vCwGH/TNtkrx6BtWQrSUPAAGcx+jYSHvxShtSjc3yuDZMp1aY6xhyiAApthAYiT766KOP+1CFiDAiU0hRxWKRnfMYbD6Y3FxFV/r2sOzG6bog6cc+WEzI5a8nqvWmtoLj/KHPdwAUAO+94zo1Amp4dmdYyfzzN6gB+1tMvJGWZZws5bvDoV9C1Wl66QgcHrrGtKN9U75aypYTRmZhIHkKeKsi3zO7mF+s4rnEcjET5IKlL+JyVb4zfQoKwGGq9CsEGaf1aenepFjjmVy+u3FqHVHE8cbWnouXLXmoDm6TetJsWP/rTa1C2iX/1sMcvKtXKzqd6hdAgM7/LHXIdy8X7hdFrCWKoucBDsTN5JhcdOtXqAEO2ws2PRiFTct68McdqMWoB/ErWvya3Ecfffw/5HvkP/3YvYq829JanI3UbXEYn2lF7BfF73hVe3bf1N+zi991/LAqvPzCoAgAh5eZ+mAPfMqjmLeqIXu+kO9fWR3y3dsFfaIi3+HlSSggfmCfaC0Ztk839UQuH8gfGkOoR78P6Wq1za7yDwhA2iu1EAe5rHMVS5TWXC7fbUZ8LfL9+/gznOhTKDRvRpujfTYK1zMJfPOLnkng0HAtk0CFnPzxb1ubPbsnxizzHhizYJVzcproAAAAAElFTkSuQmCC',
    'via': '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',
    'via_si': 'iVBORw0KGgoAAAANSUhEUgAAAFEAAABgCAAAAABAwsHiAAACvklEQVR42s2Zv0tWcRjFn/feN8pAyIKgaGgoKCiwQaihCISCCCKHGlpqCSIICWpJo6UaamhyaWlpSSiHClwaWhwqMYiQkBoEhUAQNDTv8/1+Gnyt/PH63vfeM3j+gMPzwLn3e55zzFJr6x2e9YmXZ8yqFSuP1Dq+sog37WapgPLwNFmAGCK/H7ZakpQlbBkhq83oMHq+/Oo3cJYQM+jfV3b1TzHwDyEwfXuTpWXGnGU5HD52lhqTlYgOT3dZJZExQohMXrXCq7MWHN51FF19TUaikz3aVkyc1IHD2IVC4qzHSMzg1YECq1MfITBzZ7OliYwRHEZOm1V1jMQMnu1pbnUaIAR+Xm9KnDSEw/tjTYzZmJHo+JPtucVJHjj8uJRXnJCX8/WhfKvnZCQ4v+615BEnueHw5WwOceZnJDo839twdZpBCEx1Jw3ESXNwGDq+/upNMhKd2LdzPXHSNEJk/PI64qQAHAbrO5oijERn/n49R0MxrONoCjISM3ixpqOhMOo5GkrA4UPnKnGWYVx0NLtXOBrKIUQmVjgaymKVoynNSHQW/nc0COAwdvGvOBWMxAwGDtZWR4PgzPRssVTHuOhoTlkiZCRm0GupkBHcuWYVTIhoc+1aRgtpn5gR+y5mNFtITI2qibceF88YK4N69UhnDCS3xsRf4V3lV+jwWfmnCM5MT4vubyb/46pfhegsPG4Tvlzq11XtAOQupZYNVTeq24sZ9O8XOlKH0S6ha47O/AOls3cYPCK8PkJk/IrwQooO0ivOYeiE8NIMganuVHcNyy/2pVShUaDSVPKxVZh8qNMZdYIkT7nUSVwtLaxWNmqiqU5dg2uT4ZjBgDK9Vifs8hZA3VSo25TSjY++lRqWN2c35e1e6+iyBrJLUL4encNrLemCpCVN7OS32oxvRU1uajt6h2d9cuCcpm3+A/j3MTVOYas1AAAAAElFTkSuQmCC',
    'attesa': 'iVBORw0KGgoAAAANSUhEUgAAAEIAAABgCAAAAACMW/sJAAACTElEQVR42u2Zv2sUQRzF3+yMwZ8p7ioLUYQQEUmhRVIdXJkqIGqhhaDYxEKwszCVKIiFKFiIRbRNY62FCCoEwWiaxBC4RiFoQFEX1uzMPIsTb8/cbebmK1b7/QMe85mZ73vfnQU06jMLKSMqXbhahwY0miuMrvdNaKCR0bo4AWeZNYBai3n8KnK2avrycWcQXYmrfVdvx5jES8CrRfVjF2SVKkJaCSqJSqKSqCQCJXKpQpZ8pMi3yFbyVHmI7PcxDqXOxeeI85/26vV00kPFrgHJuXloXCdt3BoseQkaSDC1FpeJOT9MQgOAwYFndH7gbXB8sg+/w1TD3BwYxpLXVHsNAJAonPg8GEzOtSmowt1WBiMvaYNhvOXzgzDdB2kwdDsYxpK3TAei0G+nv4TB5Fw/2QVRgDk8HwDjLV+N/g3Rgdl+b0sYS94dgikxj7PfymFyfj3TE+IPjMbYmxIYb/n6CHR5SxnsfED26V1H3t8BE+CEF9LeMDnT80FWqTSOLfaA8Zbvjm4F0YEZfrQJxpEP9yB4RNXAxaz7dC2zaWy+kKUwE8sssHgujYdCFGBmvetY5OxwX4jQKBo4KZTG+JIIRL6d4kOVXy35BRe3mbzZ5ZYTanx3+hmf3H7lISCOIqUx8kIUiPJYlg8H8hFFiwcljSvicW06+gWEdI6ngFH56Hpjwuv4+Vn53RuqtT969m07+7La2Cb9mKieQCqJSqKS+J8SqVQhTVYpe7/gajInsz6quX/wlA40fkof9GW/FVaa7VyO/7kxU4fGL+T7SCYVlUqcAAAAAElFTkSuQmCC',
    'giu': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAAA0CAAAAABQ7GIFAAACHUlEQVR42rWYy05UQRCG/6pu1oRH8FlYuvM5WCiZEEIIjgbRcAkhE4KGoATIZDQ8AxuehA0rE3dsqqnfxRwj4lzOpbsf4PvqP93p6lPA4uDeWWT5/WARWLplwXW7FA5fmQrKLKYXi/JzSUrxAfKXWETJZXrnXg7vfhf8ZQrFBCm+hQ5ppc6QcajQhetSBuP1gkIk/ihjMH6PIoBKGJUwGEdBFABUtIDBONIxH1DNv9PGoar+OU0iepXXYLzSpzeEqlzmNBgv5W/94wy4yGcwXuD5DSqK81wG4zn+v6FF8S2PwfgVkzqAKM5yGIxnmNxh8him8wFRnHY1GE8xvUOK4ks3g/EzZnVgUZx0MRhPMLvDdzPM5wMScNzWYDxGmPuCkIBBO4NxUIMPSMBRG4PxqBa/raE+H5CAw6YG42FtPiABB80MxoMGfEAC9psYjPuN+JUh1XzWe+JeQz4gAbt1Mxh3G/MBCfhEq5HBjR9b8AEJ2KmTwbjTil8Z5u2DJ35oyQckYnteBuM2Yus/GAl4P3Mf3Piudf1Vhv6Mr+SJ/Q71VxmmGzyx36n+KsPWFIMnbnWsvzJsTjR44mYGPiARGxMMnriRhT/FkJEPSMT6M4MnrmfjA4hY+8fgiWvI+QcvEb0nBk/s5ax/nKHHx8rgj+wh+wQiYrXK4ImrKDDhiHhDT2RyvkaRCUrEipGkraDQhCZg+ebh4WYZTaYnvwGmH2RojfGLRgAAAABJRU5ErkJggg==',
    'disco': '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',
    'ruota': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABZCAAAAADkhn6BAAAFEUlEQVR42u1aW4iVVRT+9t7/abzMhY4iNXkhGxpS0izoMchxOiUYRERFGFHB6Js9SKJRZCTVS0RCQTJRpBB0sQQhDDVFaxISlRp1bDQvQTpEzng78++9vx7OGc91r/8cjvMis54OZ+1/f2uvfVnf2msDIVERgAfeO+mOvAQYXa7WGnpFvxvYcB+ASKFeUQZoeX5HliS5ewlgVLk6s48kefWHZ6eUq5PFANNePUnSenpHfrWg2EwVAYu+JZ2ntyQHVrUCpj7zp7xyhrTWkzmUax+0X+/DADM3ZukcSdJbS57oieoYhAEeP0LaXAc5CPKf1VOgDGAUpq65QNqC1lmyr6vWQSiD274gY89i8THZ/xxgDLD8aIXaWfLjNKIa+tcKT54bG34JhCV/Wgx07SGtr1A7zxMZqEQ3aaTeJ2NWE2fJzVtKfVckMfkmkICgcPvOUAc5M+nDWsfv0jKC0q0HOUpBrJW0o9zbpCWECKuZZQMyyhfKZrr0CCAe9BoNiPL3V0xq5SpqRHTiHzdaJgAmACYAbj4AZdhwj2Wxv+RsjawYt+mZjxrCgaicN66UQVz/SZ9+45lbAmGVDnpMlHeBVgodqd+yxY5QhWPa6ZfXzQ4Z5gzw96FjZ4bROqtzYXvuj+py7K3NMPSVRPSRn0vITlksHu7tbh1r3drdOxKKzd6Sux4qp6sRMO/LqmxkjHZt6gCgoyiKokgD6NgUtsaSn3UUe98A09+9HKYLlqcygCksD2UMkDkVQqD1HF7fBmXyawKm53TQHtJyfzuisg2jI7Tvl77h4IsKRgEKyPSFvUNa7m6uxgkjNO8OI3hL7lsCKOjJn0vd0/FwW/XdYdB2mC78oSU/naSBjxiHW9G7i52h3WfQedGFTaOLuRGYmxXMJy1XIBVa8SmsoMT0vL0yC09R7v+ACicWyqgDMgKf0PeW77myrb+BKngAUnGDSHY9Fuq7xQZ6cLtyYb1T2we1ZCDu0XMkEzy2ZaUTnCa7DV5ywBw9TQLQ2Jl0/O+SYpZCWrdJAUDHf0D0gMfvsZaCVJtuFkZADJ2HGOOI80NCC4VmnRIdMHIpyUWXRkR1SsuZp/VJI/BW7CDSSfqEpA5JFupY1Lc0J7mouUVUx/qyOEfTZySNYMZ0cZVc0hfFlC41T6ZmGvNTXjLhP/2vNIsei5Nc9LC0UYghfVoC0FjW5ESW1bRMGiLxl+4XPeDnLqVA9gyXzhUTaw7oQ6KTibWK4XhAtVbcJ1odweyrCRGtp5GIdu3O8Y/J484qauBFuxriRePO7Arc1I0TN82z6/kyu/7krgbYdT4/yCTlB9fPzZbu3uFa84N6Mpxzh4+dHkHL7M4Fd0gZzvH1VTKc/FSk3xn2ATf54t3i4lArP7Suudj55SsPXwtb09k4juM4Dl97MuaHZd2XLHAb0TWatNOUBsmyW0fX2JUgADhOXIZMAEwA3PQAarwBrvnGrgUrPi+7dcSPuiEA6j6R6indtLeBKpQf5Y6UTqijpb8P04ukOprnN23JlTqslyqBW8RK4Os1rBKt8dhgqJa5pwtYEqxlDnTXVsOKMG1TZTXWkkeXF6qxtko19taaqrE5evHowVIIS15YM1WqJ/+6uI6iuDKYtOpswdnOMbtxJm5YRTxPV187W6jpb11UUdPfWqjpH1/Vgrpq+vlnB+meX3Ij2JcRXiVc2f705PpfJeTN1F29g65/pYau+q5iZb/78+2F8ruK/wHe1a/fkFHNAAAAAABJRU5ErkJggg==',
    'ok': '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',
    'righe': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAAAAADH8yjkAAABrklEQVR42u2asU4CQRCG/1kUEi9cC4W1hY+AdsIL8D5aaOkDUHMW8BCWGsIjQEWiBQ8ABd7tjoUF3CJcZG9IMDP9zpfd2Zl//2QBAtqDWcolx9ds0AYIIMR9Fop+DIKpj9hmrvzsLrM8qhsg4ZXUDlacgO5ebQVSYSvtyvM1GzEAmwv6uGSSA9AnpWeQjJQYsmGgAAUowO/j8L6jfQBXwo68HDmAM1imgfnPIzizA+DM9OFtGQiIbh+vcoS1/lg3aZRR1sbE2XXWDUDGXdQoOGrocvYbwPGiSSVoD1FzwetHxBEbjWzU4mr4EVW5FVk6XpE3JdOZ6f178DW9ecpd05wmSzRaXvQFRoX/qih92J3+syVcD+gvgEOKXLAmWA/8a7kPcJAebM3/rRd28KjIjwY/wvXAm/+7AYfqgTf//TgBPfDn/7GLHKwH/vzfKhELN1q4HhSsCdeDgputeqD+QP2B+gP1B+oPVA/UH6g/UH+g/kD9wf/RAwUo4BQAmWz+zMwh2MuMuRnDyQEcxqYne0Q94EX244b81xNCnEjtIIl/vuegMyz/+086G3YAwjcbE4UJfC4TbgAAAABJRU5ErkJggg==',
    'cerca': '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',
    'cestino': 'iVBORw0KGgoAAAANSUhEUgAAAFkAAABgCAAAAABTFYEWAAADaklEQVR42u2ZT2gVVxTGv3PuzBODUBGsERqQQLOQBxYUN8W1uiq4KpUsXJRWaRdCaRdZdxdIN2YjBJKFuMkmqyzcuVCku4QgKEFIJCGhECSNpDPnfF28F8y8NzPvjyO4mG81XO77vTP3nDP33HOBIoli5Pbi6wNnnvzg9eLtEahgYAkwucZyrU0CA6NF4nnSzAuxbkbOxzIgWkK8xMR62GwJl+IwGDpglofsrUPOIgwGvs6kbVaRWi+U8PpAaNFnnpJk2XoYSab+rCA+ckeDXXkBAUBZf/SGub+78MM4BQBx9e9g/Zoc4Q8mJFM+OV046fQTpiQT/o4oH5IjogkA1L3JvYbng3Vvcu0LCoAm2DcZOAsBPDzfCv8Vennr+Q0LEHxZ8Nf5w42W6e9K8kDkXcvYRtGSQrQ76NpA1cBCm6lHWdUddk5ECNblWUPaekis2OuGpPWQ5k0KFqmd/Tow+9LqZyCAYPRacUAFG21NOnNNs16m2KtdBe7vsHrt3IfcnYXnuaf17yz/HhZOUtyTzfMMqFwmW5IOsy30Fl03YJ8AbNgI/9xSVm41VX4F7qx/gthYvwNRH7mgwaa+t0ocaeHxn8H8zYFGHg7WAOyA1awDdlbbOQgTQZTGla1xrFEKGiKAhDsrjDf3kq9oBarJNfkzJDM3idg7tXqQaaJiOVuGivGjyBL2N9KumoMh3djvVZGXkkmbujhxaUGye7DLwqWJi1NO9lN8PmhX4h0V8k8AgAWmx0ZTzgMAfs6rrhM+yNSK+WTjCiKVWMbf+4eTkPv7cYlFI6zkoD+Qy1bD8VLgTLm5KzxWAe1uMqVDXsKH9mB7JTtCjN5HmVNnd02uyTW5JtfkmlyTa/LnRJajDkC2H1DcBu6XHJMAJM52EuJYAJDx0OSAyyc81gab51yPtQnPNdnQ2E9cLu2Wl5HFxqaZ+OGpvzInFYaZU4eecHrMpPQcUWa0/zL2cLP52zeZll7gt0+nV7/68TsPQ59Tjvr81tfoAKcJAGoO885J6gY37WUtetx/5LlJ+0iEOrtrck2uycOS96tqQHO/g7wq1VxQiKxkNmfh6KuRKtjkvxPbrdaQtre27RlNKjA50ZntbHtPtLFcetffj9yMy43O2yrBybkKbmjmTnYXOALcXHxrH0G1t4s3j1VO/wPrIDetKQOECAAAAABJRU5ErkJggg==',
}


try:
    apply()
except Exception as _e:
    print('patch 362: %s' % _e)
