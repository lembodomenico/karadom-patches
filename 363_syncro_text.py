# 363 - syncro text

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
        return str(Database.get_config('patch_363', '1')).strip() in ('0', 'no', 'off')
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
        return self.misura(s, px) + piu if s else 40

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


class _Syncro(_Larga):
    L, H, ALTO = 1180, 760, 770
    MIN = (1080, 748)

    def __init__(self, w):
        import tkinter as tk
        import moduli.syncro_text as ST
        from moduli.ui_scale import F
        _Larga.__init__(self, None, ST._('Syncro Text'), w.parent, w.window)
        self.w, self.F = w, F
        self.win.unbind('<Escape>')
        hc = self.hc
        w._edit_mode = False
        w.btn_edit, w.btn_edit_inline = _Finto(self, w._open_edit_window), _Finto(self, w._toggle_edit_mode)
        w.btn_save, w.btn_reload, w.btn_load_audio = _Finto(self), _Finto(self), _Finto(self)
        w.btn_play, w.btn_start = _Finto(self), _Finto(self, state='normal')
        w.btn_rec, w.btn_back, w.btn_stop, w.btn_fix_ts = (_Finto(self, state='disabled') for _i in range(4))
        w.audio_label, w.pos_label = _Finto(self, text=ST._('Nessun audio')), _Viva(self, 'pos', text='00:00 / 00:00')
        w.detail_syl_label, w.counter_label = _Sillaba(self, 'sill', text='---'), _Viva(self, 'conta', text='')
        w.info_label = _Viva(self, 'info', text=ST._("Inserisci il testo, carica l'audio,\npoi premi INIZIA SYNCRO"))
        w.font_size_var = tk.StringVar(self.win, '18')
        self.corpo = _Finto(self, values=['12', '14', '16', '18', '20', '24', '28'], valore='18')
        t = w.text_editor = self.blocco(15, False)
        t.configure(font=F('Arial', 18, 'bold'), undo=True, padx=self.x(6), pady=self.x(6), spacing1=self.x(4), spacing3=self.x(4))
        t.tag_configure('synced', foreground='#ff7070' if hc is None else hc.get('button_text', '#ffff00'))
        t.tag_configure('current', foreground='#14120a' if hc is None else hc.get('highlight_text', '#000000'), background='#ffd24a' if hc is None else hc.get('highlight_bg', '#1aebff'), underline=True)
        t.tag_configure('unsynced', foreground=self.k['testo'])
        t.tag_configure('sep', foreground=self.k['spento'])
        for n, c, fai in (('detail_ms_entry', '#7dffab', w._on_ms_edit), ('detail_time_entry', '#7df4ff', w._on_time_edit)):
            e = self.campo()
            e.configure(justify='center', fg=c if hc is None else self.k['testo'], font=('Consolas', -self.x(18), 'bold'))
            e.bind('<Return>', fai)
            setattr(w, n, e)
        self.disegna()
        self.allarga()

    def grandezza(self):
        n = self.corpo.get()
        self.w.font_size_var.set(n)
        self.w.text_editor.configure(font=self.F('Arial', int(n), 'bold'))

    def disegna(self):
        w, k, L, H, hc, cv, X = self.w, self.k, self.L, self.H, self.hc is not None, self.cv, self.x
        I = _lingua
        self.testata('sillabe', ('#e8a021', '#b0700c'), '#ffd98a', 'Syncro Text', I('Il testo a tempo, sillaba per sillaba', 'Lyrics in time, syllable by syllable'))
        cv.create_text(X(L - 16), X(19), text=w.pos_label.cget('text'), fill=k['oro'], anchor='e', font=('Consolas', -X(21), 'bold'), tags='viva:pos')
        self.scritta(L - 16, 41, self.accorcia(_pulita(w.audio_label.cget('text')), 13, L - 520), k['testo'], 13, 'e')

        agg, sinc = w._edit_mode, w.is_syncing
        y = 64
        x = self.fila(14, y, 38, [
            ('testo', I('Testo', 'Text'), 'apri', '#38b6ff', w._open_text_file, False),
            ('importa', I('Importa', 'Import'), 'importa', '#38b6ff', w._import_from_audio, False),
            ('edita', I('Conferma testo', 'Confirm lyrics') if agg else I('Edita testo', 'Edit lyrics'), 'ok' if agg else 'penna', '#35e07a' if agg else '#c99bff', w._toggle_edit_mode, agg)])
        if not agg:
            x = self.fila(x, y, 38, [('tempi', I('Modifica testo', 'Lyrics editor'), 'tabella', '#ffb340', w._open_edit_window, False),
                                     ('ricarica', I('Ricarica', 'Reload'), 'giro', '#8f9bd0', w._reload_text, False)])
        x = self.fila(x, y, 38, [('audio', I('Carica audio', 'Load audio'), 'suono', '#2ee6a0', w._load_audio, False)])
        self.scritta(x + 10, y + 19, 'Font', k['testo'], 14.5)
        self.tendina(x + 48, y + 1, 100, 'font', self.corpo, self.grandezza)
        s = I('Salva MP3', 'Save MP3')
        self.tasto(L - 14 - self.largo(s, 15, 60), y, self.largo(s, 15, 60), 38, 'salva', s, 'salva', '#35e07a', w._save_sylt_manual, True, 15)

        y, D = 112, 336
        xd = L - 14 - D
        self.riquadro(14, y, xd - 14 - 10, H - y - 14, w.text_editor.quadro)
        xi, wi = xd + 12, D - 24

        self.carta(xd, y, D, 130, 'note', '#2ee6a0', I('Ascolto', 'Playback'))
        self.tasto(xi, y + 38, wi, 42, 'play', I('Play / Pausa', 'Play / Pause'), 'play', '#2ee6a0', w._toggle_play_pause, True, 16)
        self.coppia(xi, y + 86, wi, 34, [('indietro5', '5s', 'ind', '#38b6ff', lambda: w._seek_relative(-5000), False), ('avanti5', '5s', 'av', '#38b6ff', lambda: w._seek_relative(5000), False)])

        y += 138
        self.carta(xd, y, D, 224, 'mano', '#ff6b6b', I('Metti a tempo', 'Sync'))
        if sinc or agg:
            self.fermo(xi, y + 38, wi, 44, I('INIZIA SYNCRO', 'START SYNC'), 17)
        else:
            self.tasto(xi, y + 38, wi, 44, 'inizia', I('INIZIA SYNCRO', 'START SYNC'), 'play', '#35e07a', w._start_sync, True, 17)
        if sinc:
            self.tasto(xi, y + 88, wi, 44, 'tap', I('TAP  [Invio]', 'TAP  [Enter]'), 'rec', '#ff5252', w._mark_timestamp, True, 17)
        else:
            self.fermo(xi, y + 88, wi, 44, I('TAP  [Invio]', 'TAP  [Enter]'), 17)
        self.coppia(xi, y + 138, wi, 34, [('torna', I('Indietro', 'Back'), 'torna', '#ffb340', w._undo_last if sinc else None, False), ('stop', 'Stop', 'stop', '#c99bff', w._stop_sync if sinc else None, False)])
        self.coppia(xi, y + 178, wi, 34, [('correggi', I('Correggi tempi', 'Fix timing'), 'chiave', '#8f9bd0', w._fix_timestamps_ui if w.btn_fix_ts.cget('state') == 'normal' else None, False)])

        y += 232
        self.carta(xd, y, D, 150, 'dita', '#ffd24a', I('Sillaba', 'Syllable'))
        cv.create_text(X(xd + D - 14), X(y + 18), text=w.counter_label.cget('text'), fill=k['oro'], anchor='e', font=('Consolas', -X(15), 'bold'), tags='viva:conta')
        self.metti(xi, y + 38, _tondo(X(wi), X(58), X(8), k['binario'], k['linea'], X(1.2)))
        cv.create_text(X(xi + wi / 2.0), X(y + 67), text=w.detail_syl_label.mostra(w.detail_syl_label.cget('text')), fill=k['oro'], anchor='center', font=('Segoe UI', -X(32), 'bold'), tags='viva:sill')
        self.scritta(xi + 2, y + 121, 'ms', k['testo'], 14)
        self.casella(xi + 28, y + 104, 104, 34, w.detail_ms_entry, 4)
        self.scritta(xi + 146, y + 121, I('tempo', 'time'), k['testo'], 14)
        self.casella(xi + 194, y + 104, wi - 194, 34, w.detail_time_entry, 4)

        y += 158
        self.metti(xd, y, _tondo(X(D), X(H - y - 14), X(11), k['fondo'] if hc else ('#141858', '#0f1247'), k['linea'], X(1.2)))
        cv.create_text(X(xd + D / 2.0), X((y + H - 14) / 2.0), text=_pulita(w.info_label.cget('text')), fill=k['testo'], anchor='center', justify='center', width=X(D - 30), font=self.car(14.5), tags='viva:info')

    def chiudi(self):
        self.w._on_close()


class _Sillaba(_Viva):
    def mostra(self, s):
        s = str(s or '').strip()
        return s if len(s) < 18 else s[:17] + '\u2026'


def _inizia(self):
    """Il testo mostrato e' quello delle sillabe: non si rifa' da capo per un trattino fra le virgolette."""
    if self.units and not self._edit_mode and self.text_editor.cget('state') == 'disabled':
        testo = self._units_to_plain_text()
        self._strip_syllabic_dashes = lambda _t: testo
    try:
        return type(self)._o363_inizia(self)
    finally:
        self.__dict__.pop('_strip_syllabic_dashes', None)


def _apre(self):
    import tkinter as tk
    import traceback
    if self.window and self.window.winfo_exists():
        self.window.deiconify()
        self.window.lift()
        self.window.focus_force()
        return
    try:
        self.window = tk.Toplevel(self.parent)
        self.window.withdraw()
        self._g363 = _Syncro(self)
    except Exception:
        print('[363] %s' % traceback.format_exc())
        try:
            self.window.destroy()
        except Exception:
            pass
        self.window = None
        return type(self)._o363_show(self)

    def poi():
        if self.window and self.window.winfo_exists():
            self._init_vlc()
            self._auto_detect_brano()
    self.window.after(60, poi)


def apply():
    if _spenta() or not _versione_5312():
        return False
    import moduli.syncro_text as ST
    W = ST.SyncroText
    if getattr(W, '_ver363', None) == _VER:
        return True
    if not hasattr(W, '_o363_show'):
        W._o363_show, W._o363_inizia = W.show, W._start_sync
    W.show, W._start_sync = _apre, _inizia
    W._ver363 = _VER
    print('[363] syncro text')
    return True


def revert():
    pass


_GLIFI = {
    'note': 'iVBORw0KGgoAAAANSUhEUgAAAFkAAABgCAAAAABTFYEWAAAE80lEQVR42u2ZzW9UVRjGn/ecW5Tw1ZQifoLETAcEEk21MyhtE2NM2Ljxg5UbF8Zo4sIQl/4L7vwKuDBRMJHEhcTERUFmasAILQWEEDGo4aPW0A8o6NxzzuNi2plpmXvuvXOnK7mbWcw5v3nue8553/c5A7TpERUEABBse+PAJXNuN6QtVFG0AFS+sLOYWwYAfFXaRQ3yxf5CjwLgqMTqS9IOqu4pDBZ6NABLJQIAbD0aNermwkAxpxqpcwOyUDt6Cv2LtGYg17TmiwOFvDSnpibXtOYLg305BcCgKTUVuU7tGyjkdLTWVOT6au3oL+YknpqIXNe6o7+v2R5oiVzfA8WBvp4U1BiyEgsg2FIY7MuJf7XSkZXDsnwxXQQS/uT2z847kjShdUz/RCrGM9Mkw9aoJBn1iqKP9VaCLBGQqCA/ePGebMlbRX3RoTOuWCSZWbeAwlI9d8mNCxS0l+pY21Lt00xrKDqQKddOzXTUooGJkfIPt4+3izxPHR8plU9PApukHWQ6KqWB8dFyeew6ABXYjswrWIvAidLw6DQApeiccdn2xjz12khp+PTkPNUtGBO0HtfRUnksgpqeXKOeLJfGpqOp6ci1CJwsD49N+anJyfWddTQRNRl5nnp1pDQcF4FUZFap5cRaE5Nl/ERp+NRMOmo8mVJ5qTSdnppEc3jkppbU1CRZVFaJM5ZLUVMc71bY/yk5aFMbL4JF3XjQjpsN2Ln+JWiAB9m51gL337dcZq9NGCjdLrJy9t4XXiw83Alw8tej3/zoYhd2Q4WOjrPrvZ2/Rsc7F0iSrupnfnr5Met1QAnJGk//TNrQOkc6Z0NHjlXaQA7w2i2GttFRWRvj2hKRA7xFmsVuzWYna+ymsZF+sPUzqOyWfU7UUpxu9ekKn7CWyYF7ZafRS5GRrNpDWYpcp9n7FHQKskhCEy/YBZs0iypFRwCiY+YAgEMxxvAHDXc7DljeIZXbJj5RiQs2JSOLstjwfH/+gZVy48qZoaEJfwwBrFyb6JJCAcX9M/XzM7F3a6f3DArWzdDF3/ZorPnQkSY01jlrQkP+8+Ut0kfunvKT/62Ct52mMw0DXTj3GU1e8aeP7PiXArQtHt4WSuMdjAS0MU3q7DU4n62/oqDs1m+7TccdN1RxK3OGno6PHFWC1V+vNUH6PuCI9yJXvofGxwyjwxWVnwXrZ1xkoJ0b7wJ6nWF6MjT2RisK+QGAA9EDfGQludsmQrSzNzcINt7w7B5ftdJ4n5Xm0yrcA423adkSWbQeav66FR4SDRz0hNlfYZV0n22musKTnSLAuVY1AwqPjDBcFEsb8vh6KACTvsMf08kodB3kglbGhuT+1dV6EmYgQwFvXiYZhsYYE4Yk/3h9vlDFkKe7vWlYBOveG61POPFuF1R1gkx2ehPP1c0z4nWE2kI9UXx84yre+P3ssVFAz+cy7wpanlJxpUMW5JygNlr94ktZDhecjjGxNKKCQCulg0CJqY1WQ/42oJSg2tGZajEyC6y073Q7V8ll6PwO+FLWoSwtpSeLGu6M7Q58VuOTKNEhP88AhqjV55qjDX/rUpLJeW/9uxnacPrJjLZcozhxZzYMOTmYJRZz6O2LOxljeb63DaZcY81HJK21VcNoSe7ryqx4LhsWvrhe1zz11bOZrz6k3uU+uuu5LQ+txOzl84e/uwjtMv5z9R+EW1dhoTwQHAAAAABJRU5ErkJggg==',
    'sillabe': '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',
    'apri': 'iVBORw0KGgoAAAANSUhEUgAAAFEAAABgCAAAAABAwsHiAAAC6ElEQVR42u2Zz0uUQRjHv8/MrCFIqEchkC4GnfJQly0hM/NSt/6EvEdEkXTwGkHZ77Uff8BCeAu8de2wdVAwEOuS10BcLfedeTqo+7ruzDs78y6F8T6nhd397Pf5sd+ZeQeQGJypbXJA6G+3QARXSIytcHDMQ7iR5W1OdBjPNPidGzm4xo1wjQ1+C+lA3uOEOQb5xqXyi9HcXeQmR0aDX9uRESxt9pDz1lpG6ctEhivkj+usm8j2xCPqNzO61URW2lVGEB9hot5EvmpDRhAfCFzcdCNjiOjFeIp8eaiWUUSlMJ4m/qJVZRwRCuNbDmQkEQqXHCpjiVAHO/78ADKaCIWJNPFnKTKeeBC5w0+byBxEKFxOVTaReYhQmEyRT/aQuYhQmNw+jMxHRClF7vAcJOUmQuFKqnIOknITUcJUinwMmZ8IhalfTeTD1vc6DKFav9X74fp7yQRAJTe/xmicbf+Rcz92lzOtv4drFLhwW5hWjy1tLA0ZAiBwghhdjpg6GmNRLvZfdV+jQEEsiAXxfyO6vcdjIRRKNBmH072dgyM9h5sZgQ2TWa3jMCJAoxGf7n9uZORNpTOzZx1I+6Gq1uftQF/NfqK0EhO+ih7Kjh5cs596bVmz5GVKPL1OaIl3F+kO6khM/b5Wg9BPNqC9M1pN3xDKtyBOQ6tOO8Oa75Q8Gkt32X7Ud8wj03Itq5KkRk8zhUy4a3w7+IRzB2CMx2JcP3kU9hTOGWFf1hSYtZY+La5PON3s54p2my5BnhpwNdsx4ZUhj8ShimPCHd6zAIjsABbs3mP3Ry6T919IZbtIWy1Y8Dq0rzFYZ8EdziMZGmZfryUPk6FOO5PwYsbyub+4LgbUkTVXRzzEkWqYmxnxey2zkvLkMcc8/rX/DMC+XQodYTcriAWxIBbEf0KsdxlYF6u+TVjYAzBeFdWuujhTNfIG0vlscm0AOB9+S+q6AUt4uxx7k+uIlTFI7N4217uAq9dmBiHxBw3qnnpdGNtJAAAAAElFTkSuQmCC',
    'importa': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAAAAADH8yjkAAACSklEQVR42u2awU7bQBCG/1kHhAiiSH0GTLjAC/QRyCv10KcBIXKBC1fEoX2FHhFuuCGVWLFleaaHxCG2iXfWjtsedqRIsbL6vuyu17szCaAPg9HtbHY7gkEvYSh8FhF5DqkfQ4CJpCKpTBD0wSfsT5lFmKf7IIdx1cfuHgEA7e06TVzP4QVe4AVe4AVe4AVe4AVeoIxB43m6fLW6JqqcrqWNwIArkKx4m4k0t9UIDGO4U+qBfFp+b/o8oJIhi2FYNQzr/PDbl2Gl7eGitfyudCB+/Ppzo2FjPvYiDvHimrcFuJGEq1Hgah8kcuOWtxGG03eePZinww2j/Y8WmgTxD8r1lJy+x4G4zcHZXHLtCOUyP3PNnQ3GKSsNOacX7mMdqA05p+PGR87GNa4z5JyOsdPuOagxtOfrDF34GkM3vt3QlW8zdOc3G7bBbzLo+URtDHb+kmvM4uVosPILrgEODpof2x8Z7PwV9/gqii5DR4OCH15G0dUxcPpLsadWDXb+ck+PTnEvKXNiq4WWDfb5DTCRhDmVe8xZNLXQdYPi/lnWWIXnWGza8npkKba+GxT3P+HoVRaHBrUAA4xTyZgzsa+vVgIMMI5FROIL6/ptJ8AA59dRdH1u3x9bCjSLsiZw2qzZYNZ0VHdNQD4wgNzwcD5uCHyW6QVe4AVe4AX/dc2OiLDFX8+pJqjV4brEWn2vENTqcN16sKrvoaDW6nBdFYdUFvQ/ybL1f0n8pR6YpFeDJOaBsv74GT1g9CQ9xtMIOLl7437o/HZ3gj8bN0oFitkQhQAAAABJRU5ErkJggg==',
    'penna': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAAAAADH8yjkAAAC1ElEQVR42u2aTW7TQBzFX2w3iu/AAkFjiTO0B+mq5QhwE6RIqHQJ3fQEyQbBghOwgAWLuHxJSCAkJKRqvh4Lx+k4uInnC7Hofxv592bee7ZHVoCAGQGH55fy6v3sAbIRok+G8UyRJPnzcQKFDOWcRhnSKPIJ8lF0/oKi2QCNiK6QoVxQcj0yskKGScs3JoGCxddkfIUMk9Z/zW8iuoKVr+Ll3SPquApWvop1BZzEVbD4kvUUeYETah1NoeNPvY8CKHAcbw9df6YoAGAvnoLVT8Xlig/sxcphk5+3PxRxFKz+Ky6ra34khU6+y6r1J5pLVr6a9dRef5Q92HzzttrkrxT87wf7+a/4Ant/Xx90P3Sf/5pnfe/IgPvB6udqD6d913snvcknZb+CZ9JW/9cjeNrn0qaC+/u9s4dsh0uPvN7vg10y+ncVwCcln21XUHzq689WlwocNycBbT4ErH9r0ke/mj1cufdzSA4F7nw1miRVIL9foUD1kZqk4Wf3/u92qUC1ZLN+Xnjne3PSOaolm2O9Mgf++d7kUo5pyxecxeB374fimi+5GOeh/my6VGBar/nzEqMI67eTLrBfr/1ZlMgC+tmXQ45pvT5VRuU3Ch1/dvMFnUbwDPvLof6UznxS8fm7a/5kF1/SeTTZHlqS8Ek1nC/oP3KA/zKAL2L303X9/4AvUvpTBvMnKfOV/wH/tv+3/b/tf5J8RyjnKfuPfJy0nwBmKf0BcGBUQn8AXFAl6z8A4Mvqs22CfjajmJaPlPmGCYhhfCRev7fAYD7S+uMrIAb1x19AOvCRmo+U+foJCDc+Eq/fWcCZj7T+uAoIp/64C0gPPlLzkTJfNwHhx0fi9Q8W8OYjrT8ATKr+t/NjwLlIBvDxuvmInYyPk51HR/98AQDjNztO1yKMD9z7RKVvysEow3kYP8P9V1u/w83GQXwgw+jhy+/9W1CX54dA0J8A/gBCPrz6M7qC4QAAAABJRU5ErkJggg==',
    'ok': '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',
    'tabella': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABKCAAAAABhxA60AAABxUlEQVR42u2YvUoDQRDHZz+IXxCNYCNYWIiFSOwsggiKFhZWQgrJA+Q5fAWfwcJSn8AHSBcIoqKdhaAQYwSzu3+L2zu5PQLJ6gaEnWYXZu/+szN7sz+O6LD1hUD21Togtn81C0ZhDKx/zNobSlIoU7LNFGcUzmAYKKxxigJRIApEgSgQBaJAFPgLS6FLF/CFiWGekSx9PDgXJTsw/OaWm1wAWDxJ8PL62SMIbtZ3TZJ+AMAA9cKaFQCARtUv8joGAIC0BmUpVT6ERTurSKHHT4wqu0VW5AjozAPtwdU6fmhRIApMvl0LKZ1uJTKPYB6vFY5AVylnzasd3wqeUToFdXMCnJp7hXadjHTm2a5t9id04fznK3Nix9QUU8SHeUZLEZ8oVYA9vuSlGGY2k1nn3SMIhqVV+yPNUkWjsGbNUsW2X+QNhypK3KWKaTub4l5UUXKKDGNyX/JPbWGYGVvAZI/H+yAKRIFIFWNQxdG8SxXLlipOt7nxoIpaShW9uaAl6Mm7KngwqjDsXl5uGSLKalI08Yv4wS+p8mCvngA2wMMCUe0TSod4vVbo14gE7XRC7aCzQ0JAPF10K+XSn5+fj/Z581bob/3zILL1Xn7zAAAAAElFTkSuQmCC',
    'giro': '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',
    'suono': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABWCAAAAAAV0MxUAAAFdElEQVR42rVabWiWVRi+7vucfYmljU36UDHZNOtHRjndzHJE/ijaIioC0SLIt/BP0YIwWZr9KJSSiHQiZZN+lJBt2A+NkPxOUxJLrRmRWgu3Roayj/ec++7H+7gP5+bzvDvP/XO83Nc593Wd++sZkNwMsOJ8794qMFIxi7LtqqLtkykNBLKoPqNOtFffgA3vn4FMt2ZVNSsb4gAkvKSV4qaNxWIBgCReQBP5d5Vb53qOTkUxrxw/POzqDsx1hhLGNLY6RVa1lHmbVHPxw1O+uU5gkA4AsaturnA2H9nF+pn6zO58/McEsFLctLFIbF7vPp46P63uV2fwGzC7+gPVCdWZAMCIrPoqsTrjh8i6ss31QgbpABC7ec2Vzo4pO46uzmW7K5OGh8wgvuzo4Sn6YBkkYXhYPMASA8C6iq3zEquTxMwxR3v4+smc8NgFzepIltWPrnU8xh1HVE9WDU5abHkosbm/mkZVpwkBiIpPaNbphekD9JoR5PWsOtGkAAbz1alm9VgJU84P+8ol1ZP64VQvr9rFAmCWSD7qLwAB1t2zPmN8DvKVy1ed7TgIsFgzCgGjhGj87+pVNav1MADYN7w3znkZMOcLoLFL7tWmdGlpnyrA+uFEJYCr3vFiDQ8yo2Ppa8TsfckIwH7ySmGAXzPDXjONBQDefrzFeMDI8gph8AIN0/9x/7E8v3yWBSTFK5TA5URB3IteSUDKFxtIAaPP3O6Zg5yfRKeUe40QnNm2z3iQL8kgjH/Wu3aePL2xaIC91SCAsXicCwFAetOOReNLM80aEeH52yPswTK5NsgMYfTJaX2qfU83eL5ypU0AIFofaEgpEyYq8GtmSM6foPWiUTA9WBgCQLGHCSAtfiviWcyFPfBgTL8zBIDn/Z/kntYTM6MgEe0CALFVQUKkvPxnFpAULI5irnoYBlDcHQaAuhsIAONR8hEJZ7pIQZgVhmTPO39kD8KsKbnMo+j6EwrCrYEGUdYWKEhKKqPHxmiHAigNBKA4CgYUUyIAwr9QEG4INkr/DQIUN/an/G4AQGFK24C85+SR7WYoQPivP2YlAIC+QACEeyEA4VyunkMxEQTFpUAAQvUgKHe3RQCCW0AAusIAGHl4thgoTp3LLRgIpbeBoGgPU9DUvgsFBF+riaitKFWC4nSgirl+tjdQzn4GiZJdFTxAOB6k4Mj85d4Anr/8xUiU7BYBAPsfgpRMLBAFlHoaKUcx+0kPwEDwx09hSP6HRTVrGn+Nxg5G3QRPEN3fHaTg0PbzhUSFX6yNAgShZTkmWoO8ZKXOR7673NW0lEQjUh6aIwZqOr8Js9YTOrFwancHqL9tfhMKeLvtorES5A6sZ2Gi88O6p+73BmC3AeAO1RB3UCavV17FhHVKgOcdJ4znvfGWhzEgBp7F+qnCUJI1AHithwwrT2N6du7557wBhJuPGQ8+/LrhISOU+DH18+wXbPAMKHWtIAWsWeffHje0BGVzctD88t745kIhwNtX240HrOf3dyypKR8yxuYACkTzucB904QBZz/fYjwACzFtjcMYA4BTrJpHtLJQwNmTLwxsK9JYJXTOvH6SINTlvwyZG2eDa1FxcOR9xQgAINh584vjJTmLoiZVnwwg55pj9UWOezOZHvZJU58xA+mBr/fbTbVtxiVMfd5r3M5OvT1U02JF02sdnel8fDWTR3rGjPqO4XodkeTEza+Ibak5ZL2m110721a7yeRXOOIVTMc9mRd72aU3HwiZptoz1qU3gKi3B2tarUh6E44zHfWrmVPWa92AXsPJdLBeW2u+T6jXZG2Xs20LE+o1YV83WK9KqRAx6IN1QxofrPs/uXv9LcxG9Nr/NLDyL79vRqz4/g/HsW+Wc9sHcwAAAABJRU5ErkJggg==',
    'salva': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAAAAADH8yjkAAACyklEQVR42u2aS2sUQRDH/9UzHsy6kxcEBC9eFg+Cl7iXCBGSHPIdzCXfQw/6SdwkmIMBLyqIqIcsIRH8AJ4CETYQNg9hIct0d3nIzrqT7Xn1zN66bvugflM1/66Zqm6AgNV3xyGXMn32ZYPgwWCE4C1XYt8ewTcARP2AldRlvWsl+axpJLS4X00EIXdNhBWWXJFJI+H9AKDLWTLhhHUVV59IoPDmM/9lWBvxNGkBAMo7Xz/yZew3AGC6enJF1gjBjz/MKc9MGAR4cQ+lrNkd3MuxLEWAWRJkb34yIQLMgMpEkEyoCJBMyACkZyYPIRUgRIZ8RCYhkunlw8txmQqN2p0U/2EPQo8QZPPzmFrTAEI3Xj+rpQB6+69+ZxKSUySocZpVIU4blJWlZICHPb5OL3HXvBd/jN0meCkAQq2jMwqh1p0aUrWUJZPCJv2j9XNPAYCn5j42dMUpiscQ8r5f7U0ez9KLDJm+WUqVaftlTKajatUCgBLfq1xoo4RP81oATN0KS0UsS0v9GwVqP9WBziixOuF7JX71ZhkAyM+QneVjVN+NrqzqdTAW26QAcAAHcAAHcAAHcICCvVty/17ADRcHeFAFAMn/TgAQKXi1vPnTPQXBXABAzM83nt73cwJk5+fWDyTMOkzvpoRgu+g8ZzuIOZi5GEx4TAAS9TbLUOUfR6lQcrsuKCdAYKf4HK/PO/81nw7wsMyhzUxwedhOjQCMQtm0eqfmzXwrmZS/SBYLXNCiryhXqZhasBntEBamctYi4VuWHeHKtQM4gAM4gAM4gAM4QHYLNdwVI/sdO5OPISCMWiBGaAsw+YgANO8PWiDiacsQjD5MG9YU2BFMPiSdPGCa2B1m+iMOB4Py0WbF2t9tHxqHtPJVeROLQHmrwFZVBzdMjWGrsqMnhl1CqfigLkAIWpOKoBWAAALWdsse/zF0tce7awDhH6H2x1GtbTFyAAAAAElFTkSuQmCC',
    'giu': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAAA0CAAAAABQ7GIFAAACHUlEQVR42rWYy05UQRCG/6pu1oRH8FlYuvM5WCiZEEIIjgbRcAkhE4KGoATIZDQ8AxuehA0rE3dsqqnfxRwj4lzOpbsf4PvqP93p6lPA4uDeWWT5/WARWLplwXW7FA5fmQrKLKYXi/JzSUrxAfKXWETJZXrnXg7vfhf8ZQrFBCm+hQ5ppc6QcajQhetSBuP1gkIk/ihjMH6PIoBKGJUwGEdBFABUtIDBONIxH1DNv9PGoar+OU0iepXXYLzSpzeEqlzmNBgv5W/94wy4yGcwXuD5DSqK81wG4zn+v6FF8S2PwfgVkzqAKM5yGIxnmNxh8him8wFRnHY1GE8xvUOK4ks3g/EzZnVgUZx0MRhPMLvDdzPM5wMScNzWYDxGmPuCkIBBO4NxUIMPSMBRG4PxqBa/raE+H5CAw6YG42FtPiABB80MxoMGfEAC9psYjPuN+JUh1XzWe+JeQz4gAbt1Mxh3G/MBCfhEq5HBjR9b8AEJ2KmTwbjTil8Z5u2DJ35oyQckYnteBuM2Yus/GAl4P3Mf3Piudf1Vhv6Mr+SJ/Q71VxmmGzyx36n+KsPWFIMnbnWsvzJsTjR44mYGPiARGxMMnriRhT/FkJEPSMT6M4MnrmfjA4hY+8fgiWvI+QcvEb0nBk/s5ax/nKHHx8rgj+wh+wQiYrXK4ImrKDDhiHhDT2RyvkaRCUrEipGkraDQhCZg+ebh4WYZTaYnvwGmH2RojfGLRgAAAABJRU5ErkJggg==',
    'play': 'iVBORw0KGgoAAAANSUhEUgAAAFEAAABgCAAAAABAwsHiAAACvklEQVR42s2Zv0tWcRjFn/feN8pAyIKgaGgoKCiwQaihCISCCCKHGlpqCSIICWpJo6UaamhyaWlpSSiHClwaWhwqMYiQkBoEhUAQNDTv8/1+Gnyt/PH63vfeM3j+gMPzwLn3e55zzFJr6x2e9YmXZ8yqFSuP1Dq+sog37WapgPLwNFmAGCK/H7ZakpQlbBkhq83oMHq+/Oo3cJYQM+jfV3b1TzHwDyEwfXuTpWXGnGU5HD52lhqTlYgOT3dZJZExQohMXrXCq7MWHN51FF19TUaikz3aVkyc1IHD2IVC4qzHSMzg1YECq1MfITBzZ7OliYwRHEZOm1V1jMQMnu1pbnUaIAR+Xm9KnDSEw/tjTYzZmJHo+JPtucVJHjj8uJRXnJCX8/WhfKvnZCQ4v+615BEnueHw5WwOceZnJDo839twdZpBCEx1Jw3ESXNwGDq+/upNMhKd2LdzPXHSNEJk/PI64qQAHAbrO5oijERn/n49R0MxrONoCjISM3ixpqOhMOo5GkrA4UPnKnGWYVx0NLtXOBrKIUQmVjgaymKVoynNSHQW/nc0COAwdvGvOBWMxAwGDtZWR4PgzPRssVTHuOhoTlkiZCRm0GupkBHcuWYVTIhoc+1aRgtpn5gR+y5mNFtITI2qibceF88YK4N69UhnDCS3xsRf4V3lV+jwWfmnCM5MT4vubyb/46pfhegsPG4Tvlzq11XtAOQupZYNVTeq24sZ9O8XOlKH0S6ha47O/AOls3cYPCK8PkJk/IrwQooO0ivOYeiE8NIMganuVHcNyy/2pVShUaDSVPKxVZh8qNMZdYIkT7nUSVwtLaxWNmqiqU5dg2uT4ZjBgDK9Vifs8hZA3VSo25TSjY++lRqWN2c35e1e6+iyBrJLUL4encNrLemCpCVN7OS32oxvRU1uajt6h2d9cuCcpm3+A/j3MTVOYas1AAAAAElFTkSuQmCC',
    'ind': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAAA+CAAAAADxd0FjAAADJUlEQVR42r2YS0hWQRiG35k5SEkZKS4UpNpUFLWoxCJqUSERUUSLloEFXUxKxJ1totsqKBflqrKCkhal0SJaVGgbF6kVgWAlGSkUaJSh5/K2OKf8L3Muo55/1jPnec783/nnmxdINCxgd+eoO9F9TELGzBUKi1v6J53h9urYucGQEhU3PZIkn1dCRE5WwN53/tw/zVAJ9etG6bke6drsXyJFpEvlbdLxSM8hm5LoC6zuIh1filNsjdCygMNf6br+XNexNyB+Q2XTBJ1gg0jP/VURtklSYOXjGRfS4f2Y5yugpjtzCenyACytiwV5ZjzDhfS8b3H6xRemaWcsIW2vXgtQwMYX2S4k3Rj92oG8JTYbNAChsPDcVJa+PyJ+XIXyG8zRDwMoYEdfnkskwAIOff5fD9EAIbG0VeMSAZACyzu0RhqABRz8SM8lkwKEBZz4rtPXAKRE1T3SJhMDFLDumV4/H2ABR0ZDXPQAoVDUMqmpBx1ACax5GuqiBShgW2/UkgyAsCCbf4a7aABCoeSKq6+HPIACanoi9fMAFrBvMKwecgBCYdElO1o/ByAlKm+F10M2QAG1b+P0swHZf7XRAClR3sbIrcwFSIFVnQmMaLMBC8I+81CAsCAax2M31AecFlj2IHYrswAK2PQqiT5Jm0dR/4OOy8QAoVB8fjqRPkmHVx8mdAkACtjVb7CETOriAxTKrieqh5mD0MQFCns+xXxacxoC+x/BsZDaEFVvylyV3vMhm9J9PsTQiphec66AqSKkOiRSHnIkqjeaD0CX8FIFiKq+0nTL9EsdlJMiQKkPvVtLydRKVVEN3i2pFq5IjqBnVnvp/l0rgEINtWOLlfAlXHltZK1wjV/C6Mg8ZXZkzubQ7zA79NNvWwrQeBWgdZxF83vZrPmdRfu++bVZ++6v2p7iBaQAVyj/JdYbXQLHjC6BwTX2ZIrX2PQv4gWIEoIwpM0gDNlpGIYg7GOdtzgnuJlcNAmkXpoFUvq7dmSk1mgWqelDwd/zGQoGseaT9GLNf8HsWHrBbLDKKFp+bxYtZ4TjPcfjw3GpUHJ2YNIZvlMNib/W8aK9A9ut5gAAAABJRU5ErkJggg==',
    'av': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAAA+CAAAAADxd0FjAAAC8UlEQVR42rWYTYiOURTHz/M8b0I+kixMiRVSipAVCyQhiYWdKRRCiNmxkY8VNRFm5SsLk83MyEIWktmwMTNsLMyIyUwZGWVknnPvz+I1887H83Gv6f7X5/R7z/ucc++5f5FY1t3/pEMd52ZLEkmxYokPvxo0fa3bRCripkQafgPAu50iSWFsJHXPq7H2zkKJYzfCGVALVuFeXWFWFM/tIDVgjaXvgGMRa1I11V9lDL31RVmJ3OBPNRaFtuUSORTxCIVaVsvS3KxI6n4ZOxJrlcEzcflnk692NAes8uNULJXMrIrswdRiUXi1vuyziYxNqWa9WJOdVZFjNh0ba1OGL80sK4IJssqfCzOysipygnTSz+ncWlIEk6TwdlNGVgYAm8LtBZLEPgBsCtfnSRyVA8AYevYV9R5ZMpaPeydmZQNAoXlJfseSrRQeLho/dnkAjOHbUcnpvTwAxtB3cFwRuQBQeLYy52OTK4WnKyRKHABYZejctMyOzQdglZ8NtbErAoDC6w1ZRVAkhfbRYS0GYFPM1TmTiygEYJX0yqxqVgkAjOXDrkkdS4kUuqrDWgqAFO5OPPLLANgUmhZIHDsAMIbe/eOLoFz/hnW6AwAUWpeNHTtclMKjxRKddABglR+no9rYOQEwysAxOeQCAIWXa0c7FkcpPG4cc/uVFDF8ceSicAVgFXcpdGypFuGTZd1jbQo350viBfCTsXRvlyRCgkkrsrslJEBMMrA6KEBM0hgWgHSHBYgMxxJYFQn7F30JW4GN2gK36fdVISvQRA58DgewVHp2tCTBDjuFW36HXejjOvCFY5SB4wGvzBSaA176gdcW78Wr3m/xCrw6hl5+fdf3a37ru+8D5M1GvwdI4CeUMfSHfAQGfsYGfoiHthIU3m72MEOa/MwQXzunq8zOmaIhdbnUkJqSpdbuYKkFNwX/39Z84mZrylkfY7Zz1JjtdzVma9byey9ruc7ZWo5l3YNPOtR5fk5hO4+Y40fa/czxv3/fTmshjugVAAAAAElFTkSuQmCC',
    'mano': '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',
    'rec': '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',
    'torna': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABRCAAAAAAI1fzsAAAE20lEQVR42rWZW4hWVRTH//tyRrPRmQYqLIlyUEkSIhOzwiQLotF0dGwwi4gIiiAJIgx86EkLoccoix5k0jFfIkiikJy8TJndTBzNFCEaRFHHyzfm7Mu/h3PG73aOc74z5+yXb2D4/r+91l57rbXXB8QtjUe+v3bu48kQKGRpLCuR5M5AFkIIsMLS0o+wC6qQ/a803pE0biP0eNVkvb5d2asoAUDKPLZbr/+FoMzNH7VKge3anqd+LUCbVb0SOerXaGm7apukyDdkqvV7c/VPjQWBfTZ3/UqANt1bBXLWr9DTtntrzv6vOgNtu7chb/9UWBDY1YXojwK0Wd1DFKAfuUjb53pQTPKXkf7nYDHFRQII7JoeX4T/Ixdp8/wWivj9C5HGLt4QoG2yPumZZptCCtLHA7R9YYtPOl+l0lQ0ejoA0OFHDRtrenxifF68IFJYYErn//370KGTAFS9xY8775nHuvrzxocAqBpniINzXXLnQKYLFRJCAej/tHcYsvowTD77J70znhx4Wda0OkMuLwJJZ8n9j0JUnKmaNt8lXzHvfLoVxbmQ3t/1ou7zquzbln6aXDxkXPiH9fx2atlNAm3fzLPx0e7l7q+lH/uIm1ruvGfGrYCnAgDa4MTyw8pdT0ZtBxJsMHw3dcppW7ThT9K56Itn5pZtUGj7MZ5guElP1GmWEgD00l2kDd3EM3PKt1cmEQzfT938CqUBdB6l9SHh1NQyIcmGRgAAhJJo2cwwMRju0eVLrdAaR2gQAEABr7tRwqaKG6dwy/56QuMACI3Oa6OExyoIMo6QAQAEWOacJ2l5eELFC0yhtY6QCYAAr4RChmsr05JCSy0hGwABPqQl6fxga2WlVGjdW03ICBBq0gAdScs3q74vawkZAVB4ko6k88eaRHUL01JFyAqAws7QSXyiqhp7dfHpfdrm0AyJ9ygAeK6sQ0/5oWxDZgsgxC90pOOxidXFxslLS/bkYIPidnhAov0+WVsCciF4fOcVAafmy7oic6lj/ARi4J+wo3pA1pexyx19ESFzw0353xEQEJglYwrl5aV92gCguJC9aT8RAqbG/3fybhozQjM766NHYx0N6TmUwG/+kuTVlzKPizReC8N9RMe3E1eWP7Xw0ldHpMt8ziMJ05zrNyV+mJTeglejnK2T4kwJeD+OSJ0ShuFwYipw47wKd4Qf5wt6+nm0QwDE6WIAwjfdGwL+KgiAmXeHaeA3WdDre7FyAlD+JxQE2EdLOp68uRB9JeY5R9L4z4oxQGFHVJOXFKS/wIVdxambipiwCKUP0pK0XD/+2XdsZ7ch6uzO3SZEEfpdNJ6k4foifh0IsHDYeZLOn2zO//cNobFoiC7sqpbkb4AS6C6N6n+Su75UCDYw1Lf8Y1KuDhJSC2BhP130yjw7Ixo4Jm6noTRIR4+H3+hGOBtyqtR5XLkx3ouNBc+ctX2M3EPL0uLRrSe4SXD6g01pJ7VNLdOmz26XiLYPE5xdsffG7afE21caHbcYG82MHA/OKrs+dpPKde2AbexBECUFOo2P3ird2P+Q2OUyDZGcIQeeGbuhEvjduwzqjhx8p7lu8BgXQlt4rZFpl3fWkuSxdbenCkApZp5u3ICjmzsmxsxN4wn+/g8WTEgZpbTD5weP/3rg0FVAu9pJ6/+PnZ+bFtjMDAAAAABJRU5ErkJggg==',
    'stop': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAAAAADH8yjkAAAA50lEQVR42u3arQ0CQRAF4Dc7FkEASQVgaARyIaEALA7qoIfrAAGFoCAnTuL4yRWwu4MAQQE7ijcFvC87I/cJoGm0nk/7ASUnd5dT/dAEQLFszWXaJRRQbM1iyqXTc4pmWyhQWUw+L0jRKsjwPLay6/85hNxmulm55UOsf9f9GOIFwNCT58AcAXlJclvQ9wwG3wkgQIAAAQIECBAgQIAAAQIECBAgQIAAAQIECBAgQIAAgX8Esm9+Dh0cP3wNXWjME7AmHMRzQ3Jwrz24Fzeg2PlVT3afcotreUY+9Z/FpHj953qsH5rwBqswT8CzBa5zAAAAAElFTkSuQmCC',
    'chiave': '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',
    'dita': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAAAAADH8yjkAAADaklEQVR42u1awU4UQRB91T27RAaGgwTQGE9GEi/GBC9qggn4A9wNCZ+gZzzo0Q/gRgJI4CM8aOKGGLkQ4wHigahRJPGAsBiY7ioPs7MMssz04nQwZvuyPdOdetvVVV1v3gxAwPjSZiwlt8PNpXGAAEI0J57aXASC6l0Ra7h862ysrPQqYF4OfK3gQOZBYy+thq9m9bh+fkOUNwBR3fT5ipA/APpCcQCfLSaB36bQAThvgKIYasQAtTeUaflRxM0VGqjsYpmbf43zvZALwAr1GABVLwCwlFpi0QB+HQqASghWZ3QRq40nb+oAVM/l4dGxq7CKAAhrfHr5euPrHgMI7z29notw+lloeX0wMzGafC9iRazI+8koMzC4zvZ0KzkARibQRUREpHSggerjXTFGdh9VAR1olYx1YULMWQBY9oYoEyKkgVsfRD7cAnT2Pg3tCZcAAFAF/Wtr/agcv3tWgKyLUosa/f3QTct/56Jjm6x1M6vo+J2iTc7LA1Yb07U6AK5bKJEEIfkhhg4VgPDus9wwdUo08+3dwqvsVBLcf3j7UuCQaMilBfZo7S+io1OHEL1oNafNPUhiiZmZbWyk1qsaCKR6a2Jim4wVGIA7x1lMTzWFRXcu5QwgsYwmEaoxKu5Uto2CI1Npb0p8VDRFI4ElgGwwQsoDAGGgO+l1D4C81OQg3eSgQ1s6AB2AUrnpEREVSKaGwDWZ3QAYCoRKelkhKuSkbQGwQj0W2mksQX4YocJS6cSuj3NU+ZlMpogcOKlTTW7FUR05aRsV7YiAIUu5CgiXCy9KH6br175DWtSHwY9h8UP8P5BoZMM7Uj3poqrcCS2d/yY7hul07USYFnDSdvKgmWg3d0hA0rfW555oTpmsGCGAIKWOF3tQ7lEBBYFQ3NRoRMg1/gJnVoRsFLkTo05F6wB0ANoDMNw4mowXAMH2ftLb34Z4AGBZNVoA0WZV2IeLaDbtzbYjp5/3g7hnKeF0MWTRVQzxLucUCFKJbporSJWjm55dUjtHUdC7rOldmG0hLT8qVVouSRx30k1VeHl4dPwPeX/9a53L0k2p0t3iBcV+LH+ZaP5fsfh/SdRhFf8HgPFr36gteIwjwZZ6C/YHwHirZvy6aAZY8Pvhhv9PTwjRvK8VzEcNlvBgufzPf+LN5QcA4Tc5n74VDWzJMwAAAABJRU5ErkJggg==',
}


try:
    apply()
except Exception as _e:
    print('patch 363: %s' % _e)
