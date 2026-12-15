# 367 - impostazioni grafica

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
        return str(Database.get_config('patch_367', '1')).strip() in ('0', 'no', 'off')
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


_NUM = 367
_TEMA = dict(FONDO='#070a2b', LATO='#0b0f3a', CARTA='#11144d', BORDO='#2f3c8f', TESTO='#ffffff', TENUE='#b4bdea', ACCENTO='#38b6ff', CHIARO='#7df4ff', SOPRA='#171c63', SCELTA='#1f2a86', CAMPO='#060825')
# il colore che aveva il tasto -> la tinta nuova
_TINTE = {'#3d8bfd': '#38b6ff', '#1faa6b': '#35e07a', '#e5484d': '#ff6b6b', '#f5a524': '#ffb340', '#8b5cf6': '#c99bff', '#394150': '#8f9bd0'}
_SEGNI = (('importazione winlive', 'importa'), ('salva', 'salva'), ('save', 'salva'), ('aggiorna', 'giro'), ('refresh', 'giro'), ('test', 'suono'), ('verso il server', 'su'), ('sul server', 'su'), ('to server', 'su'),
          ('dal server', 'sotto'), ('from server', 'sotto'), ('ripristina', 'torna'), ('restore', 'torna'), ('rimetti', 'torna'), ('importa', 'importa'), ('import', 'importa'), ('sfoglia', 'cartella'), ('browse', 'cartella'),
          ('scegli', 'cartella'), ('choose', 'cartella'), ('rimuovi', 'cestino'), ('remove', 'cestino'), ('imposta', 'ruota'), ('ferma', 'stop'), ('stop', 'stop'), ('backup', 'pacco'), ('aggiungi', 'su'), ('add ', 'su'),
          ('chiudi', 'via'), ('close', 'via'), ('annulla', 'via'), ('cancel', 'via'), ('riavvia', 'giro'))
_LATO = ((('general',), 'mondo', '#38b6ff'), (('monitor',), 'schermo', '#c99bff'), (('sfondo', 'background'), 'sfondo', '#ff8ac2'), (('diretta', 'live'), 'diretta', '#ff7a7a'), (('audio',), 'suono', '#2ee6a0'),
         (('playlist',), 'playlist', '#ffb340'), (('backup', 'database'), 'pacco', '#ffd24a'), (('upgrade',), 'razzo', '#2ee6a0'))


def _pulisci(t):
    t = str(t)
    while t and (ord(t[0]) > 0x2000 or t[0] in ' \t\xa0'):
        t = t[1:]
    return t.strip()


def _vestito(w):
    import moduli.opzioni as O
    win = w.winfo_toplevel()
    v = getattr(win, '_vestito367', None)
    if v is None:
        v = win._vestito367 = _Veste(win, O.S)
    return v


def _vesti(w, v=None):
    """Passa tutti i pezzi; si puo' rifare quante volte si vuole."""
    v = v or _vestito(w)
    k = v.k
    if v.hc is not None and w.winfo_class() in ('Frame', 'Toplevel'):
        w.configure(bg=k['fondo'])
    for c in list(w.winfo_children()):
        try:
            if getattr(c, '_nostra', False):
                c._v341 = 10 ** 6
                continue
            q = c.winfo_class()
            if q in ('Frame', 'Labelframe'):
                if v.hc is not None:
                    c.configure(bg=k['fondo'])
                if getattr(c, '_c341', False):
                    c.configure(highlightthickness=0, bd=0, bg=k['carta'])
                    v.carta(c)
                _vesti(c, v)
            elif q == 'Button':
                _tasto(c, v)
            elif q in ('Checkbutton', 'Radiobutton'):
                v.spunta(c)
            elif q in ('Entry', 'Spinbox'):
                if not getattr(c, '_f367', False):
                    c._f367 = True
                    c.configure(font=v.car(10, 'bold' if q == 'Spinbox' else 'normal'))
                v.campo(c)
            elif q == 'TCombobox':
                if not getattr(c, '_ve', False):
                    v.elenco(c)
            elif q == 'Label':
                if str(c.cget('relief')) == 'solid':
                    c.configure(bd=0, relief='flat', highlightthickness=1, highlightbackground='#4655b8' if v.hc is None else k['testo'], anchor='center', bg=k['binario'])
                    c._riq = True
                f = str(c.cget('fg')).lower()
                if v.hc is not None:
                    c.configure(bg=k['binario'] if getattr(c, '_riq', False) else v.fondo_di(c), fg=k['testo'])
                elif f in ('#768191', '#666666', '#888888', '#999999'):
                    c.configure(fg='#b4bdea')
            elif q == 'Listbox':
                c.configure(bg=k['binario'], fg=k['testo'], relief='flat', bd=0, highlightthickness=1, highlightbackground=k['linea'], highlightcolor=k['linea'], activestyle='none',
                            selectbackground='#2463c4' if v.hc is None else v.hi, selectforeground='#ffffff' if v.hc is None else v.sh)
            elif q == 'Scrollbar':
                _barra(c, v)
        except Exception as e:
            print('[367] %s' % e)


def _tasto(c, v):
    k = v.k
    if not str(c.cget('text')).strip() and not getattr(c, '_v', None):
        # il quadratino di un colore scelto: il suo sfondo E' la scelta, non si tocca
        if not str(c.cget('image')):
            c.configure(bd=0, relief='flat', highlightthickness=0, cursor='hand2')
            if getattr(c, '_carta', None) is None:
                v.spazio(c, 6, 5)
            v.carta(c, k['binario'], '#b4bdea' if v.hc is None else k['testo'], 7, True, 4, 4)
        return
    if not hasattr(c, '_d367'):
        s = _pulisci(c.cget('text'))
        t = s.lower()
        tinta = _TINTE.get(str(c.cget('bg')).lower(), '#38b6ff')
        g = next((d for p, d in _SEGNI if p in t), None)
        c._d367 = dict(testo=s, tinta=tinta, glifo=g, pieno=t.startswith(('salva', 'save')) and 'server' not in t, alto=42 if t.startswith(('salva', 'save')) and len(s) > 6 else 36, piu=34)
    v.bottone(c, **c._d367)


def _barra(c, v):
    """La barra di scorrimento grigia di Windows diventa quella nuova."""
    import types
    f = c.master
    q = next((x for x in f.winfo_children() if x.winfo_class() in ('Listbox', 'Text')), None)
    if q is None or getattr(c, '_cambiata', False):
        return
    c._cambiata = True
    b = _Scorri(types.SimpleNamespace(k=v.k, hc=v.hc, x=v.S, cv=q, win=v.win), f, q.yview)
    b.cv._nostra = True
    c.pack_forget()
    b.cv.pack(side='right', fill='y', padx=(v.S(6), 0), before=q)
    q.configure(yscrollcommand=b.set)
    q._barra367 = b


def _lato(self):
    """La colonna delle pagine."""
    cv, nb = self.cv, self.nb
    v = _vestito(cv)
    S, k, hc = v.S, v.k, v.hc is not None
    cv.configure(bg=k['fondo'] if hc else '#0b0f3a')
    cv.delete('all')
    q = S(36)

    def icona():
        im = _tondo(q, q, S(10), k['fondo'] if hc else ('#3d7bff', '#1f3fb8'), k['testo'] if hc else '#a9c4ff', 1.5)
        im.alpha_composite(_glifo('ruota', int(q * .64), k['oro'] if hc else '#ffffff'), (int(q * .18), int(q * .18)))
        return im
    cv.create_image(S(16), S(16), image=v.im(('i',), icona), anchor='nw')
    cv.create_text(S(62), S(34), text=_lingua('Impostazioni', 'Settings'), font=v.car(14, 'bold'), fill=k['testo'], anchor='w')
    self.y0 = S(74)
    try:
        scelto = nb.index(nb.select())
    except Exception:
        scelto = -1
    l, h = self.W - S(20), self.riga - S(6)
    for n, i in enumerate(nb.tabs()):
        try:
            if str(nb.tab(i, 'state')) == 'hidden':
                continue
        except Exception:
            pass
        nome = _pulisci(nb.tab(i, 'text'))
        g, c = next(((d, t) for p, d, t in _LATO if any(x in nome.lower() for x in p)), ('punto', '#8f9bd0'))
        ora, su = n == scelto, n == self.sopra
        y, t = self.y0 + n * self.riga, k['testo']
        if ora or su:
            if hc:
                fo, bo = (v.hi, v.hi) if ora else (k['fondo'], v.hi)
            else:
                fo, bo = (_misto('#0a0e24', c, .46 if ora else .2), _misto('#0a0e24', c, .24 if ora else .12)), c if ora else _misto('#0a0e24', c, .5)
            cv.create_image(S(10), y + S(3), image=v.im(('n', l, h, g, ora), lambda: _tondo(l, h, S(9), fo, bo, 1.4)), anchor='nw')
        if hc:
            c, t = (v.sh, v.sh) if ora else (k['oro'], k['testo'])
        elif ora:
            c = _misto(c, '#ffffff', .35)
        d = int(h * .5)
        cv.create_image(S(24), y + self.riga // 2, image=v.im(('g', g, c, d), lambda: _glifo(g, d, c)), anchor='w')
        cv.create_text(S(24) + d + S(12), y + self.riga // 2, text=nome, anchor='w', font=v.car(12, 'bold' if ora else 'normal'), fill=t)


def _stringi(w, v, quanto=8):
    for c in w.winfo_children():
        m = c.winfo_manager()
        if m in ('pack', 'grid') and not getattr(c, '_nostra', False):
            i = c.pack_info() if m == 'pack' else c.grid_info()
            p = i.get('pady', 0)
            p = p if isinstance(p, (tuple, list)) else (p, p)
            p = tuple(min(int(str(x)), v.S(quanto)) for x in p)
            c.pack_configure(pady=p) if m == 'pack' else c.grid_configure(pady=p)
        if c.winfo_class() == 'Frame':
            _stringi(c, v, quanto)


def _piccole(w):
    import tkinter.font as tf
    for c in w.winfo_children():
        if c.winfo_class() in ('Label', 'Checkbutton', 'Radiobutton', 'Entry', 'Spinbox'):
            f = tf.Font(root=c, font=c.cget('font')).actual()
            if abs(f['size']) > 7:
                c.configure(font=(f['family'], f['size'] - (1 if f['size'] > 0 else -1), f['weight'], f['slant']))
        _piccole(c)


def _spazio_schermo(w):
    """Il pezzo di schermo libero dalla barra di Windows: x, y, larghezza, altezza."""
    try:
        import ctypes
        from ctypes import wintypes
        r = wintypes.RECT()
        if ctypes.windll.user32.SystemParametersInfoW(48, 0, ctypes.byref(r), 0):
            return r.left, r.top, r.right - r.left, r.bottom - r.top
    except Exception:
        pass
    return 0, 0, w.winfo_screenwidth(), w.winfo_screenheight() - 48


def _sta_dentro(self):
    """Ogni pagina deve vedersi intera, bottone Salva compreso, con qualunque schermo e ingrandimento."""
    win, nb = self.window, self._notebook
    if not win.winfo_exists():
        return
    win.update_idletasks()
    if win.winfo_width() < 300:
        return          # non e' ancora a video
    v = _vestito(win)
    x0, y0, l, h = _spazio_schermo(win)
    titolo = max(win.winfo_rooty() - win.winfo_y(), v.S(30))
    tetto = h - titolo - 8
    pagine = [nb.nametowidget(i) for i in nb.tabs()]

    def serve():
        return max(p.winfo_reqheight() for p in pagine) + v.S(16)
    for spazio in (12, 8, 5, 3, 1):
        if serve() <= tetto:
            break
        for p in pagine:
            if p.winfo_reqheight() + v.S(16) > tetto:
                _stringi(p, v, spazio)
        win.update_idletasks()
    for p in pagine:
        # schermo piccolo e molto ingrandito: si rimpicciolisce appena il testo di quella pagina
        while p.winfo_reqheight() + v.S(16) > tetto and getattr(p, '_giu367', 0) < 4:
            p._giu367 = getattr(p, '_giu367', 0) + 1
            _piccole(p)
            win.update_idletasks()
    alta = min(tetto, max(win.winfo_height(), serve()))
    larga = win.winfo_width()
    if alta != win.winfo_height() or not getattr(win, '_posto367', False):
        win._posto367 = True
        win.geometry('%dx%d+%d+%d' % (larga, alta, x0 + max(0, (l - larga) // 2), y0 + max(0, (h - alta - titolo) // 2)))


def _nuove(self, g):
    """Le finestre che si aprono da qui (WinLive, ripristino)."""
    for t in self.window.winfo_children():
        try:
            if t.winfo_class() != 'Toplevel' or getattr(t, '_fatta367', False) or t.wm_overrideredirect() or not t.title():
                continue
            if str(t).endswith('popdown'):
                continue
            t._fatta367 = True
            v = _vestito(t)
            T = g['_tema']()
            t._b341 = t.cget('bg')
            t.configure(bg=v.k['fondo'])
            g['_veste'](self, t, g['_Caratteri'](t), False, 0)
            if T is not None:
                T._apply_recursive(t)
            _vesti(t, v)
            t.update_idletasks()
            l, h = max(t.winfo_width(), t.winfo_reqwidth()), max(t.winfo_height(), t.winfo_reqheight())
            x0, y0, sl, sh = _spazio_schermo(t)
            barra = max(t.winfo_rooty() - t.winfo_y(), v.S(34)) if t.winfo_ismapped() else v.S(38)
            tetto = sh - barra - 8
            for quanto in (8, 4, 1):
                if h <= tetto:
                    break
                # non ci sta: si stringono gli spazi fra i riquadri, cosi' i tasti in fondo restano interi
                _stringi(t, v, quanto)
                t.update_idletasks()
                h = t.winfo_reqheight()
            h = min(h, tetto)
            dove = '+%d+%d' % (x0 + max(0, (sl - l) // 2), y0 + max(0, (sh - h - barra) // 2))
            t.geometry('%dx%d%s' % (l, h, dove))
            # appena nata Windows si tiene la posizione di prima: si ripete a finestra aperta
            t.after(40, lambda t=t, dove=dove: t.winfo_exists() and t.geometry(dove))
        except Exception as e:
            print('[367] %s' % e)


def apply():
    if _spenta() or not _versione_5312():
        return False
    import moduli.opzioni as O
    C = O.OpzioniWindow
    if getattr(C, '_ver367', None) == _VER:
        return True
    g = getattr(getattr(C, getattr(C, '_n341', '') or 'create_widgets', None), '__globals__', {})
    if '_moderna' not in g or '_Lato' not in g:
        print('[367] manca la maschera delle impostazioni')
        return False
    if '_o367' not in g:
        g['_o367'] = {'_allinea': g['_allinea'], '_bordi': g['_bordi']}
    g.update(_TEMA)
    dentro = [0]

    def avvolgi(nome):
        vera = g['_o367'][nome]

        def nuova(w, *a):
            dentro[0] += 1
            try:
                r = vera(w, *a)
            finally:
                dentro[0] -= 1
            if not dentro[0]:
                _vesti(w)
            return r
        g[nome] = nuova
    avvolgi('_allinea')
    avvolgi('_bordi')
    g['_Lato'].disegna = _lato
    if '_moderna' not in g['_o367']:
        g['_o367']['_moderna'] = g['_moderna']

    def moderna(self):
        r = g['_o367']['_moderna'](self)

        def guarda():
            try:
                _sta_dentro(self)
            except Exception as e:
                print('[367] %s' % e)
        # le patch che aggiungono voci alle pagine arrivano subito dopo
        for ms in (1, 300, 900):
            self.window.after(ms, guarda)
        self._notebook.bind('<<NotebookTabChanged>>', lambda e: self.window.after(700, guarda), add='+')
        return r
    g['_moderna'] = moderna
    for nome in ('_apri_finestra_winlive', '_mostra_restore_dialog'):
        if hasattr(C, nome):
            if '_o367' + nome not in C.__dict__:
                setattr(C, '_o367' + nome, getattr(C, nome))

            def apri(self, _f='_o367' + nome, *a, **k):
                self.window.after(20, lambda: _nuove(self, g))
                r = getattr(self, _f)(*a, **k)
                try:
                    if self.window.winfo_exists():
                        _nuove(self, g)
                except Exception:
                    pass
                return r
            setattr(C, nome, apri)
    C._ver367 = _VER
    print('[367] impostazioni: grafica nuova')
    return True


def revert():
    pass


_GLIFI = {
    'giu': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAAA0CAAAAABQ7GIFAAACHUlEQVR42rWYy05UQRCG/6pu1oRH8FlYuvM5WCiZEEIIjgbRcAkhE4KGoATIZDQ8AxuehA0rE3dsqqnfxRwj4lzOpbsf4PvqP93p6lPA4uDeWWT5/WARWLplwXW7FA5fmQrKLKYXi/JzSUrxAfKXWETJZXrnXg7vfhf8ZQrFBCm+hQ5ppc6QcajQhetSBuP1gkIk/ihjMH6PIoBKGJUwGEdBFABUtIDBONIxH1DNv9PGoar+OU0iepXXYLzSpzeEqlzmNBgv5W/94wy4yGcwXuD5DSqK81wG4zn+v6FF8S2PwfgVkzqAKM5yGIxnmNxh8him8wFRnHY1GE8xvUOK4ks3g/EzZnVgUZx0MRhPMLvDdzPM5wMScNzWYDxGmPuCkIBBO4NxUIMPSMBRG4PxqBa/raE+H5CAw6YG42FtPiABB80MxoMGfEAC9psYjPuN+JUh1XzWe+JeQz4gAbt1Mxh3G/MBCfhEq5HBjR9b8AEJ2KmTwbjTil8Z5u2DJ35oyQckYnteBuM2Yus/GAl4P3Mf3Piudf1Vhv6Mr+SJ/Q71VxmmGzyx36n+KsPWFIMnbnWsvzJsTjR44mYGPiARGxMMnriRhT/FkJEPSMT6M4MnrmfjA4hY+8fgiWvI+QcvEb0nBk/s5ax/nKHHx8rgj+wh+wQiYrXK4ImrKDDhiHhDT2RyvkaRCUrEipGkraDQhCZg+ebh4WYZTaYnvwGmH2RojfGLRgAAAABJRU5ErkJggg==',
    'salva': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAAAAADH8yjkAAACyklEQVR42u2aS2sUQRDH/9UzHsy6kxcEBC9eFg+Cl7iXCBGSHPIdzCXfQw/6SdwkmIMBLyqIqIcsIRH8AJ4CETYQNg9hIct0d3nIzrqT7Xn1zN66bvugflM1/66Zqm6AgNV3xyGXMn32ZYPgwWCE4C1XYt8ewTcARP2AldRlvWsl+axpJLS4X00EIXdNhBWWXJFJI+H9AKDLWTLhhHUVV59IoPDmM/9lWBvxNGkBAMo7Xz/yZew3AGC6enJF1gjBjz/MKc9MGAR4cQ+lrNkd3MuxLEWAWRJkb34yIQLMgMpEkEyoCJBMyACkZyYPIRUgRIZ8RCYhkunlw8txmQqN2p0U/2EPQo8QZPPzmFrTAEI3Xj+rpQB6+69+ZxKSUySocZpVIU4blJWlZICHPb5OL3HXvBd/jN0meCkAQq2jMwqh1p0aUrWUJZPCJv2j9XNPAYCn5j42dMUpiscQ8r5f7U0ez9KLDJm+WUqVaftlTKajatUCgBLfq1xoo4RP81oATN0KS0UsS0v9GwVqP9WBziixOuF7JX71ZhkAyM+QneVjVN+NrqzqdTAW26QAcAAHcAAHcAAHcICCvVty/17ADRcHeFAFAMn/TgAQKXi1vPnTPQXBXABAzM83nt73cwJk5+fWDyTMOkzvpoRgu+g8ZzuIOZi5GEx4TAAS9TbLUOUfR6lQcrsuKCdAYKf4HK/PO/81nw7wsMyhzUxwedhOjQCMQtm0eqfmzXwrmZS/SBYLXNCiryhXqZhasBntEBamctYi4VuWHeHKtQM4gAM4gAM4gAM4QHYLNdwVI/sdO5OPISCMWiBGaAsw+YgANO8PWiDiacsQjD5MG9YU2BFMPiSdPGCa2B1m+iMOB4Py0WbF2t9tHxqHtPJVeROLQHmrwFZVBzdMjWGrsqMnhl1CqfigLkAIWpOKoBWAAALWdsse/zF0tce7awDhH6H2x1GtbTFyAAAAAElFTkSuQmCC',
    'giro': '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',
    'suono': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABWCAAAAAAV0MxUAAAFdElEQVR42rVabWiWVRi+7vucfYmljU36UDHZNOtHRjndzHJE/ijaIioC0SLIt/BP0YIwWZr9KJSSiHQiZZN+lJBt2A+NkPxOUxJLrRmRWgu3Roayj/ec++7H+7gP5+bzvDvP/XO83Nc593Wd++sZkNwMsOJ8794qMFIxi7LtqqLtkykNBLKoPqNOtFffgA3vn4FMt2ZVNSsb4gAkvKSV4qaNxWIBgCReQBP5d5Vb53qOTkUxrxw/POzqDsx1hhLGNLY6RVa1lHmbVHPxw1O+uU5gkA4AsaturnA2H9nF+pn6zO58/McEsFLctLFIbF7vPp46P63uV2fwGzC7+gPVCdWZAMCIrPoqsTrjh8i6ss31QgbpABC7ec2Vzo4pO46uzmW7K5OGh8wgvuzo4Sn6YBkkYXhYPMASA8C6iq3zEquTxMwxR3v4+smc8NgFzepIltWPrnU8xh1HVE9WDU5abHkosbm/mkZVpwkBiIpPaNbphekD9JoR5PWsOtGkAAbz1alm9VgJU84P+8ol1ZP64VQvr9rFAmCWSD7qLwAB1t2zPmN8DvKVy1ed7TgIsFgzCgGjhGj87+pVNav1MADYN7w3znkZMOcLoLFL7tWmdGlpnyrA+uFEJYCr3vFiDQ8yo2Ppa8TsfckIwH7ySmGAXzPDXjONBQDefrzFeMDI8gph8AIN0/9x/7E8v3yWBSTFK5TA5URB3IteSUDKFxtIAaPP3O6Zg5yfRKeUe40QnNm2z3iQL8kgjH/Wu3aePL2xaIC91SCAsXicCwFAetOOReNLM80aEeH52yPswTK5NsgMYfTJaX2qfU83eL5ypU0AIFofaEgpEyYq8GtmSM6foPWiUTA9WBgCQLGHCSAtfiviWcyFPfBgTL8zBIDn/Z/kntYTM6MgEe0CALFVQUKkvPxnFpAULI5irnoYBlDcHQaAuhsIAONR8hEJZ7pIQZgVhmTPO39kD8KsKbnMo+j6EwrCrYEGUdYWKEhKKqPHxmiHAigNBKA4CgYUUyIAwr9QEG4INkr/DQIUN/an/G4AQGFK24C85+SR7WYoQPivP2YlAIC+QACEeyEA4VyunkMxEQTFpUAAQvUgKHe3RQCCW0AAusIAGHl4thgoTp3LLRgIpbeBoGgPU9DUvgsFBF+riaitKFWC4nSgirl+tjdQzn4GiZJdFTxAOB6k4Mj85d4Anr/8xUiU7BYBAPsfgpRMLBAFlHoaKUcx+0kPwEDwx09hSP6HRTVrGn+Nxg5G3QRPEN3fHaTg0PbzhUSFX6yNAgShZTkmWoO8ZKXOR7673NW0lEQjUh6aIwZqOr8Js9YTOrFwancHqL9tfhMKeLvtorES5A6sZ2Gi88O6p+73BmC3AeAO1RB3UCavV17FhHVKgOcdJ4znvfGWhzEgBp7F+qnCUJI1AHithwwrT2N6du7557wBhJuPGQ8+/LrhISOU+DH18+wXbPAMKHWtIAWsWeffHje0BGVzctD88t745kIhwNtX240HrOf3dyypKR8yxuYACkTzucB904QBZz/fYjwACzFtjcMYA4BTrJpHtLJQwNmTLwxsK9JYJXTOvH6SINTlvwyZG2eDa1FxcOR9xQgAINh584vjJTmLoiZVnwwg55pj9UWOezOZHvZJU58xA+mBr/fbTbVtxiVMfd5r3M5OvT1U02JF02sdnel8fDWTR3rGjPqO4XodkeTEza+Ibak5ZL2m110721a7yeRXOOIVTMc9mRd72aU3HwiZptoz1qU3gKi3B2tarUh6E44zHfWrmVPWa92AXsPJdLBeW2u+T6jXZG2Xs20LE+o1YV83WK9KqRAx6IN1QxofrPs/uXv9LcxG9Nr/NLDyL79vRqz4/g/HsW+Wc9sHcwAAAABJRU5ErkJggg==',
    'su': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAAAAADH8yjkAAACcUlEQVR42u2Yu04bQRSG/zNeI4RRjJRnYIGGSLR5BOCRUuVlTENSICRapDh1SqdEItBEyMHG9i4+fwo7vixe7w47k6SYU1n2+PvmsjN7zgDlI8LRZa93eYQIXiLCcZcku8d+DHWcJnwmn5mcou6FP9IxSY458mCY8/0YFvk+DMt894Ys37XhJd+tYRXfpWE1350hj+/KkM93Y1jHd2FYz69uKOJXNRTzqxnK8KsYyvFfb4hK8qcG63ecwUlJPjnm6ATGjl/D4YAl+eSYg0PULAWfmbJ0pPxkJxA07lTLC1TvGpCcufYcqwWs9duSvOjo7OdsJNLu12jllfieFnEfi8mb7RyDxh/fNzJt30xa81ems/0vH74btRPAKBpL+1PY/NakgNJ915UlRdpHHj9/B6pBP/PV85TKn70XK6mwFUAzoxPOBlSX5RHk47H2DMnM9OJTBFZ7TL3vgyAIgiAIgiAIgiD4FwIRP2wRABEMdF3iVKHrCgONjGIbvfzU79X8Kdfo7lmn04rVuObHrU7nbFdx8GN9+r2QJu88UEnlww6kZPp/e4ArjlSHPC+ssawENZxzqDriFQY6qbG2iv5kIxBsTWo8HZhNAQDZ3Cie12RIAOAwKW678Ydbfm1Ze/oqCZlI+8mmHpuUoTYLZ/FAkLQQwCBu3d624uLz5ZUCGGB7u8z5tSCwuiVRg57tsWJ3DaMQ21PL9p6H4Y0WBEEQBEEQBP+lIJon8w6rBJlnEDNBSroTEGlWIG8jcWcQNmX2EasvvKsqphfpEP6tRXYtyk6Rv30w9Grg0FxL6o+fyjX2b+gxbvaBvYtH9UPXx4s9/AYPcX+kMX5bkAAAAABJRU5ErkJggg==',
    'sotto': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAAAAADH8yjkAAACSklEQVR42u2awU7bQBCG/1kHhAiiSH0GTLjAC/QRyCv10KcBIXKBC1fEoX2FHhFuuCGVWLFleaaHxCG2iXfWjtsedqRIsbL6vuyu17szCaAPg9HtbHY7gkEvYSh8FhF5DqkfQ4CJpCKpTBD0wSfsT5lFmKf7IIdx1cfuHgEA7e06TVzP4QVe4AVe4AVe4AVe4AVeoIxB43m6fLW6JqqcrqWNwIArkKx4m4k0t9UIDGO4U+qBfFp+b/o8oJIhi2FYNQzr/PDbl2Gl7eGitfyudCB+/Ppzo2FjPvYiDvHimrcFuJGEq1Hgah8kcuOWtxGG03eePZinww2j/Y8WmgTxD8r1lJy+x4G4zcHZXHLtCOUyP3PNnQ3GKSsNOacX7mMdqA05p+PGR87GNa4z5JyOsdPuOagxtOfrDF34GkM3vt3QlW8zdOc3G7bBbzLo+URtDHb+kmvM4uVosPILrgEODpof2x8Z7PwV9/gqii5DR4OCH15G0dUxcPpLsadWDXb+ck+PTnEvKXNiq4WWDfb5DTCRhDmVe8xZNLXQdYPi/lnWWIXnWGza8npkKba+GxT3P+HoVRaHBrUAA4xTyZgzsa+vVgIMMI5FROIL6/ptJ8AA59dRdH1u3x9bCjSLsiZw2qzZYNZ0VHdNQD4wgNzwcD5uCHyW6QVe4AVe4AX/dc2OiLDFX8+pJqjV4brEWn2vENTqcN16sKrvoaDW6nBdFYdUFvQ/ybL1f0n8pR6YpFeDJOaBsv74GT1g9CQ9xtMIOLl7437o/HZ3gj8bN0oFitkQhQAAAABJRU5ErkJggg==',
    'torna': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABZCAAAAADkhn6BAAAGn0lEQVR42rVaXYxdVRX+9t5nbofQcahpO1NamCkqtEwI5c+2/gQpNgqxom2BUmNCjAUjvGCnmJgQYxQNpqGBBwOoEQgaoamEBxVMGzD8NcSiM+mUhLbamnYmTaftzHRm6Mzea30+nHPv3Jl7z/05ePbLfTjnrG+tb6299jnfugb1l7EQAJf19Kzs7rykvdAifmJk+MSHAwOHJwHjVGs9XNe8NQIsWnvrmqva517yx/71+hsfJLdkXNYB8+98cZgkGYKIkiRVJQQhSXm3dzlgXDbzxgHLf3qEpPjEdPlSCZ7kxEvrMkI44KqnxsgQKo3PgHiSr28AnEnzMopsdfLRuWuc9FLmcfDJCjMRaVBy7xcAl57lKggR8P0hsui8ig9znfelyIKQv1lSLQiDaMtnh3YfcTK3NOXqJ76MkDyiGgEIg8cGB89OejfvkkXLlnW1ARDY+A6xZvDh38NV1NOCfSTPfwfRbHqAbSP0OkNBOPD4ps9cXH5L5y07/nIm8Z4kA/m79jl2ADzLae/J78664tD6DBlKD/LAD3uSqo3i5WK+F2/ZM16iUQL7r61AGBclRXhv2RWHJW8W3Rdl2LPeAYicLafYGBdZAN2PHC9BeI7eMRehmEJ+u3QlworD9Ak75Is3AqheaDDOAe29J0kpRvu9OcVUqkDdmiBEWDWY2BfynXWAczU6io2Ajsd98Qnh9tkxzNS43IUIQIQvDif0e07ucHC23n6PgLX7GW8MDfzBLIRSVYvKRkSI8PWJkv1/3pCyeypbSuGXCU0auK0cgWUI/hso4F4p8fnC/MqqS+8qm0dixzTI7WVule9MndqAXkrRkUcbc7/E0/X/iRFER1fM9IbyvS8c/QO1SGUvnGmmNUboHogRAvsvLpX07O5SLDdRPoDINNd8I1x6KEbw/HWJ3Dn9KyShhG81TH95IrqOxx56bizSW63HC8/flsE+4LBqTISk6MlPJiRVtX96TSb7QIRNcY/x/FUSQhX7eqIro30gwk6G+Gy6LkaodgiObcoMYFzhfQaSnq/GpVrtmCW3oiUjgsNN8UEnvBkuJckqcs/HIOlJepKBf4NNAaCqbMmKYO3CU6okRW6CSwGgqN6dFSHCw0kWnksHoGjSvTPk2bQPqpCqI52wSH2h0nAXXMYQfkJP0vNBRKkAFA13ZEOw5vIJKhn07zUiIAPPLjEmEwJeZiCVF7pR4zh0YcFmZgzhjwBgZN6XYJXpN8rSbHUk3HvOESBuhT1iQmqeXV82ANoz+6GAxfUt+GZ6EvjORdZkqyOzg55UfrQC2Nj30bSvsqZPP78QNmtDuplCUrjRWHWXVndzchiGGXsqFx9po4G4H9d6ccjIDwAD208hA1+wEGOrL6PMCkCr/4UCBl0RwMx2auwEPRFHssgip3Uq/mnPDeBcHEFbbgAX4p9CbgAh2XK5ASSHVcgNoDXRS3IDWAAAxHhuAB3xz0hOAIrLYABiOB8AozYBOJ4XRYuWxzLLh/kAWKycrwYwOJgTRWY1FKCdGkBOEbzGQAoP5dMqjC5eDQso3p/OBcCZr7SLAQz25cXQX+M3u6nl+dg3V04pk3fTPCgyvL8gAGh2Ixf7ZuGwKqkc6cwFYObz4LmMHxj1MtB5RpSk6OpcACI8zUAy8I1cCHL4XCw4Cb+aRwDGtfZRSAa+nVOGd8X6Y0g+9P/v9u8s2t9d036a5F/X/nVjoiRVRruMrTPYsR9L8XqwRgAG+NrPt1/RNIXlmt2rNRRFY+e9RHJ0a9OqY9dAUdccWlqDIIdHYsl/e7O66b9Lyuz6WgQZd1ACKcKnWxuWNsuU30SjqJGBlqMqscT53rUNatcRCo8VNVfPx2rrNA7Pczq5dbw3qn9mzFLfOc2n6iTPmu6y+cH+9YCtNz9YXJofqK9rH7DoOZrEoIHcs7bxCYgIdzbw+euw7O2yGQ5fuT1Kn+F0lc1wAvlQQ8XtcNFvZ02h+n50TdoU6nzJvHqe3tDg5rHAfWMzczQh5cCuzbPnaB237PjznDnavk9V1I9J3c7S8+S6ykngyaGzE8G2Vk4Cle7Cz36hTprY+eaBU43OMiWQr62Csc2d3lj6xGQD01gGIfu2oPkDxgFXPzNee55M8ST7txWadH9mIv7pR4+RDNUm4tTgldR9d7cg6/loHfCJe/50JjYXREspkRDn5PDOG5E+Dm/0Xwkdn1+35sq2Sknl4Ft7/3EBpoZ2aRoiigKg+5qVPZd3LGgrRPBTo+eGjh7q/+A0gKjm/yr+B2PKF+HoMyysAAAAAElFTkSuQmCC',
    'importa': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAAAAADH8yjkAAADwUlEQVR42u2az28TRxzF33d2iRPHdhxySIS4VBwiUFVuuXJocm5AKMr/xF9BeiDqCQXUClSEyCVww6gSIhJqJLgQKZiiqMT7Y14P69hrZ21/x96VqOQ5ejXvszM7nn1vvgsIsP7gKGTOLTh6sA4IIKjdZ0Htfg0CUz1gHNn81W0U86BqgB22ihpBizuQn/+MPRTVYm/du3eDpjAATVk+XKUUB5CPEvoosoVCFNsMpoD/G4Cui8JtkVoYWLebcgJYg1NUYE1BU2TN4fbq6vahsW6Tqm2xfbcMAMvvbKzv5QCIeBslkRJuM9L30m8VlH+vfQIhWH5f1m+QLs8gOCMA8CyY/pOngClgCpgCpoCcAaN80Eif5E/kgxQ+yZ/EB2l8khkagBpbq6tbDRNlX49MY2u0TxpmUxoVACg/ZkDSsllPgnW9SUsy4OPyaJ80FPALSiI+Sn8wuAgI+HsJvkgJd4b5pMEAy9MVEQAGc08Y9AMCPpmFASCycsrBQd5oLOm3zWeXwr5wd+nZ5pnKpA6fIr+9EuafM0iPIODz+fYC8bE53hQxYmO2LWJQecG4C4j5otK5NNsYE8CYezNyLlPd5/E54Jj71XN9mXnEeFx3HXUJHmovWU0AVb6sdfX3GI5v38M0YenpSgJYeboEr6sfTJIPwvQszc8l62JuPn3/wWQBJEVIRQJR649OOFkEB31FhEoRerdJlb4mo2UTlPqqEJhF0OrrUuZFglpfGWP7CXp9bU7uJTjoq4N4muCir0/6XYKTvsNRQsi9GfgiPlz0Xc4qQu6VAaD8yEHfBcCQr+9euXL3NV1qAU7npuMcSHUAfSBxtooDBAaNYNB5DSFuHc4B/Mr0jwti3Yy9NfwnfbNSk7T5pXy9mbpu+OPDy05lhdj7vPmX2NQdNhbaY2q7uGalt8faicu5WcSTtd7+lWbb7XUAi2Kk23wnQsSTNfip7kYWLwDqvU/PhZDo9y6h+iiAA+GivgqgJmTo6wBKQpa+EqAiZOprAQkhHL7/ZemrAfCxdswwim1mi6OQx1n6egB8XN8fNoL965lBOAUYUT+IvLe3trZ/WsyCs/lm9zd6kWa7pnz54Uv2xmosUJrNBJy1kstZqvW/68leNLICYsWw1RqQ4sXayUssjAe9AmDzquHwez4v6oxAJMeqr3RntQMImWNdlgj7AbLk51j5FS50XEW7YN3z0s8D0X7pR4WX3P1XV6036VLMfs4ArPeq8M8egF+L/XCj+E9PBLWdokawU0tOT7Cxm//nP+HR7gYg+A8ZkayhmuzhKwAAAABJRU5ErkJggg==',
    'cartella': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABICAAAAAAsDK+/AAADKUlEQVR42rWYvWsUURTFz3tv1hAQVCxiYSMpRKImfmBnIyJWib2VRjDY2BjFNFY2/gWKqKCFWOWjs7ERPyoxWROwCAEhEtRKCRrnvXssdmZndrPOzs6+d6qFnbm/ueedd+cD0Dj17ItlZ/16OxUhQj8yuPmbRXozBqP6IUyTVv5b3lluXgFM9fonYusKO7Dk45192PScliRdZ5GkWH48Xt2mdZGiyxeSjLl5tapNyhoA2Frt+O/AMEQDEI0n139FtgqBJB2XO/9Zm3ENB8Vy6WQ1mwoBwJk1xnmbihWpHgEqwr4FimscxKe7Smyr9hIEIHpl5H8nONy+q5wBQDGrn7UUmPHj/dzGtgO6WAStcTa1ybKbvl/b1kM3ABBhaD61yRYrJu9A9wqAAdI0dZOLeb6thxIAaJ2lqYusvFO6ZwAQYd9CmQ4o/DvcYpIut1us2Ri/tV5mMkjtAFTLpZWT07x3f3/hSrmZi86A2NHWe0kJzM+V4kO+gZ3MLS2nCkdRZGudV6+XsVXYorAkoOKdpdmfUslPdgQYuGqAGMkUskzuG5HINoBSDgODlQCRTc7btds4APxpYVwbQJHnLp/YW9GkQUSAwaNGA/br6wd141p2stI7HtKj/lyHyQOUVi8YWycVlU6LRC4WTrXMIoNJbonHDpyzJ/OzSKIb0t9TYvsUppnOAQyPHVQG8Eo4rfMb7IJyXutDqaEMoJwZLzu9y2tL59oZG6FngGBVh3QIxMsM4MyEd4eMe6GzDI0GcGjpg845pH07JFhwOqhDnM9q8uhh7w6p5aXmQ1IYh+acSQHUE1C+HZJZpK5oHD1C492hReWagIkwDqWL7FSIDM1B0qqbI6P+M1RfVEwBv0M4NO9ME7AngEMyByYvgUCsIt8N6PoxYfP9oOa7fpIh+L+F5TPEgABR9UUlIQGNDIUDJBkKBmjMoZCAJEPBAGmGQgGaGQoGSDMUCtDMUCBAlqFQgGaGAgGyDIUB5DIUCJBlKAwgl6EggHyGwgByGQoCyGcI0PTfwKcsQ4DegOcHIqtmswwBuET6/HpA4dpQ67e3yTXxSJA/rw61LOw/IxJ/yJuTUD4AAAAASUVORK5CYII=',
    'cestino': 'iVBORw0KGgoAAAANSUhEUgAAAFkAAABgCAAAAABTFYEWAAADaklEQVR42u2ZT2gVVxTGv3PuzBODUBGsERqQQLOQBxYUN8W1uiq4KpUsXJRWaRdCaRdZdxdIN2YjBJKFuMkmqyzcuVCku4QgKEFIJCGhECSNpDPnfF28F8y8NzPvjyO4mG81XO77vTP3nDP33HOBIoli5Pbi6wNnnvzg9eLtEahgYAkwucZyrU0CA6NF4nnSzAuxbkbOxzIgWkK8xMR62GwJl+IwGDpglofsrUPOIgwGvs6kbVaRWi+U8PpAaNFnnpJk2XoYSab+rCA+ckeDXXkBAUBZf/SGub+78MM4BQBx9e9g/Zoc4Q8mJFM+OV046fQTpiQT/o4oH5IjogkA1L3JvYbng3Vvcu0LCoAm2DcZOAsBPDzfCv8Vennr+Q0LEHxZ8Nf5w42W6e9K8kDkXcvYRtGSQrQ76NpA1cBCm6lHWdUddk5ECNblWUPaekis2OuGpPWQ5k0KFqmd/Tow+9LqZyCAYPRacUAFG21NOnNNs16m2KtdBe7vsHrt3IfcnYXnuaf17yz/HhZOUtyTzfMMqFwmW5IOsy30Fl03YJ8AbNgI/9xSVm41VX4F7qx/gthYvwNRH7mgwaa+t0ocaeHxn8H8zYFGHg7WAOyA1awDdlbbOQgTQZTGla1xrFEKGiKAhDsrjDf3kq9oBarJNfkzJDM3idg7tXqQaaJiOVuGivGjyBL2N9KumoMh3djvVZGXkkmbujhxaUGye7DLwqWJi1NO9lN8PmhX4h0V8k8AgAWmx0ZTzgMAfs6rrhM+yNSK+WTjCiKVWMbf+4eTkPv7cYlFI6zkoD+Qy1bD8VLgTLm5KzxWAe1uMqVDXsKH9mB7JTtCjN5HmVNnd02uyTW5JtfkmlyTa/LnRJajDkC2H1DcBu6XHJMAJM52EuJYAJDx0OSAyyc81gab51yPtQnPNdnQ2E9cLu2Wl5HFxqaZ+OGpvzInFYaZU4eecHrMpPQcUWa0/zL2cLP52zeZll7gt0+nV7/68TsPQ59Tjvr81tfoAKcJAGoO885J6gY37WUtetx/5LlJ+0iEOrtrck2uycOS96tqQHO/g7wq1VxQiKxkNmfh6KuRKtjkvxPbrdaQtre27RlNKjA50ZntbHtPtLFcetffj9yMy43O2yrBybkKbmjmTnYXOALcXHxrH0G1t4s3j1VO/wPrIDetKQOECAAAAABJRU5ErkJggg==',
    'ruota': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABZCAAAAADkhn6BAAAFEUlEQVR42u1aW4iVVRT+9t7/abzMhY4iNXkhGxpS0izoMchxOiUYRERFGFHB6Js9SKJRZCTVS0RCQTJRpBB0sQQhDDVFaxISlRp1bDQvQTpEzng78++9vx7OGc91r/8cjvMis54OZ+1/f2uvfVnf2msDIVERgAfeO+mOvAQYXa7WGnpFvxvYcB+ASKFeUQZoeX5HliS5ewlgVLk6s48kefWHZ6eUq5PFANNePUnSenpHfrWg2EwVAYu+JZ2ntyQHVrUCpj7zp7xyhrTWkzmUax+0X+/DADM3ZukcSdJbS57oieoYhAEeP0LaXAc5CPKf1VOgDGAUpq65QNqC1lmyr6vWQSiD274gY89i8THZ/xxgDLD8aIXaWfLjNKIa+tcKT54bG34JhCV/Wgx07SGtr1A7zxMZqEQ3aaTeJ2NWE2fJzVtKfVckMfkmkICgcPvOUAc5M+nDWsfv0jKC0q0HOUpBrJW0o9zbpCWECKuZZQMyyhfKZrr0CCAe9BoNiPL3V0xq5SpqRHTiHzdaJgAmACYAbj4AZdhwj2Wxv+RsjawYt+mZjxrCgaicN66UQVz/SZ9+45lbAmGVDnpMlHeBVgodqd+yxY5QhWPa6ZfXzQ4Z5gzw96FjZ4bROqtzYXvuj+py7K3NMPSVRPSRn0vITlksHu7tbh1r3drdOxKKzd6Sux4qp6sRMO/LqmxkjHZt6gCgoyiKokgD6NgUtsaSn3UUe98A09+9HKYLlqcygCksD2UMkDkVQqD1HF7fBmXyawKm53TQHtJyfzuisg2jI7Tvl77h4IsKRgEKyPSFvUNa7m6uxgkjNO8OI3hL7lsCKOjJn0vd0/FwW/XdYdB2mC78oSU/naSBjxiHW9G7i52h3WfQedGFTaOLuRGYmxXMJy1XIBVa8SmsoMT0vL0yC09R7v+ACicWyqgDMgKf0PeW77myrb+BKngAUnGDSHY9Fuq7xQZ6cLtyYb1T2we1ZCDu0XMkEzy2ZaUTnCa7DV5ywBw9TQLQ2Jl0/O+SYpZCWrdJAUDHf0D0gMfvsZaCVJtuFkZADJ2HGOOI80NCC4VmnRIdMHIpyUWXRkR1SsuZp/VJI/BW7CDSSfqEpA5JFupY1Lc0J7mouUVUx/qyOEfTZySNYMZ0cZVc0hfFlC41T6ZmGvNTXjLhP/2vNIsei5Nc9LC0UYghfVoC0FjW5ESW1bRMGiLxl+4XPeDnLqVA9gyXzhUTaw7oQ6KTibWK4XhAtVbcJ1odweyrCRGtp5GIdu3O8Y/J484qauBFuxriRePO7Arc1I0TN82z6/kyu/7krgbYdT4/yCTlB9fPzZbu3uFa84N6Mpxzh4+dHkHL7M4Fd0gZzvH1VTKc/FSk3xn2ATf54t3i4lArP7Suudj55SsPXwtb09k4juM4Dl97MuaHZd2XLHAb0TWatNOUBsmyW0fX2JUgADhOXIZMAEwA3PQAarwBrvnGrgUrPi+7dcSPuiEA6j6R6indtLeBKpQf5Y6UTqijpb8P04ukOprnN23JlTqslyqBW8RK4Os1rBKt8dhgqJa5pwtYEqxlDnTXVsOKMG1TZTXWkkeXF6qxtko19taaqrE5evHowVIIS15YM1WqJ/+6uI6iuDKYtOpswdnOMbtxJm5YRTxPV187W6jpb11UUdPfWqjpH1/Vgrpq+vlnB+meX3Ij2JcRXiVc2f705PpfJeTN1F29g65/pYau+q5iZb/78+2F8ruK/wHe1a/fkFHNAAAAAABJRU5ErkJggg==',
    'stop': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAAAAADH8yjkAAAA50lEQVR42u3arQ0CQRAF4Dc7FkEASQVgaARyIaEALA7qoIfrAAGFoCAnTuL4yRWwu4MAQQE7ijcFvC87I/cJoGm0nk/7ASUnd5dT/dAEQLFszWXaJRRQbM1iyqXTc4pmWyhQWUw+L0jRKsjwPLay6/85hNxmulm55UOsf9f9GOIFwNCT58AcAXlJclvQ9wwG3wkgQIAAAQIECBAgQIAAAQIECBAgQIAAAQIECBAgQIAAgX8Esm9+Dh0cP3wNXWjME7AmHMRzQ3Jwrz24Fzeg2PlVT3afcotreUY+9Z/FpHj953qsH5rwBqswT8CzBa5zAAAAAElFTkSuQmCC',
    'pacco': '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',
    'via': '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',
    'mondo': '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',
    'schermo': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABZCAAAAADkhn6BAAAB2UlEQVR42u2Zv0odQRTGv3Pmmmxl0GjIPyNWpkkgjSK3ThGfINzCF7HyAexthQTiE6QIQmpRUlgYwdtcULlCEr02YXfvfBZLEtLswjqnkfOVs8P32zNn5swwIwA04sX7dy8fTiCVih/fP38aQCMAQJFtDJlcw40MWvkv7JHlOKZ0j+OS3FuAAor5PvOYPoKYsz8PhWb7zGminPuZBq73inTZ/U+heF5+lWeHD6pcGCji6pX2psz8oZjq6SphKK7K+WOKnb+cSz5hGQEKMR0hwC7BDnCAAxzgAAc4wAEOcIADHOAABzjAAQ5wwB0FjG39S/0Fw2tB4lJPaAngie5aXmxSdmXxWwYxG6Hfb/R4W0qzDMv2MXRmwNLmgaLkYEYRsDxiYeFfcLSEAAR0TxmL1I9EReRpFwEAAuZ2qtZkIknuzFX+gALdraPrlBFcH211qzokFSEiPJ3spJs+o7MxFPFfSwipp+gfx79rTCRxkcBdUdPAiNb3YKT1hqe3iUDj5NtHdV148WWk8Rb/v9JvWlL9lfoYpPbb9OGTplreOXv9s+2u28Fa81NzzjV0WqdoNjYuP4mzrecAcaBN0RN60P5covKxuXB+kPaHN5H7m8PajSgON+/VV7EbtdzvmjN/hUAAAAAASUVORK5CYII=',
    'sfondo': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABRCAAAAAAI1fzsAAADqUlEQVR42u2ZTYgURxTH/+9V9aCuJupZQQgiKuYSAoKsi+BNED9OIaKL5CCoaxKzXkREEQ+iIoI3v8GLnxk1R93cclq/ENzLorgSySUEZmVlu6qeh+nZne7p6enp6cpp36mH7v7/+lXVvHrvFaCw5OjopJOSzU2OHl0CBSgMvBFP9mYACuj/LMb6kLdGpvpBS0dXGA0/ZvS779ThHdaXPtgurdHLdcK+AHD0iib74NM+kcCvMeYAc4A5wBzAL0ByBLIe9gJLDAvV4anC0VQIcERw7GeIhHBzy6rVOx+zdBzHQkmJ/bSt/v5+ZzNTnoIAI7sQKGatcVJM+QAjf0ETAJCaPyFZWU+xORD8QZD61dSfcB4m+e/G3BJ99LKKFtPMIvnaA4CwSRpXtCFbpGDeOb0eFQJxBbt6WUXGtkmMrYyvrH9g/389/A9cJJZK+Gf/clLfHJuS7NIiIxaJ8O2rH9YObbBpAc0xah952TwIFQwVzsgQAPBlmW5zX0RMp9IIGfoHoBVrwmUJ2wQk27nyQqY+ASBuS8hjaKt/sLEZ9UZAR/2IMF0mwBkZat5Me/EBOfQBYlwpSECq/qFkMlCcgFz6EaHtPBjj2tXaSNH/OS2ZyfLBtg8pLQBn5Jf0ZIkYV1N9cFaqO77f+yI9qiKvfkRo9cGFchwA+h6lOojc+gCptHkI5QS05gCVVAIS+oejbCG3D6Gcqr/CCNIIiOv/mp2sthBcKKcbn8SoPGwlIPn9HTbjBCGUM7MuM1WqLQQ06//WOdmOE6ych6KmDKLye5KAuD6hG4KRCwiaX2HSSQJmB3M4X7FAjGuRiJXqwnjOwhQ8iBMw82cZzluMxAhPF3QgoDGYR/IXO02EUJ60+nC/mYBoMM/FB7MLwtMWgmomIHrsR+6mWiPG9QyCvjdLaAB+6q4cJMa1KGqEMtLXQrg7Q2gA9nZZb8Z8GFmUQrC9AZIEosQ8VKPoXRjQTJiWKsdT+AA/RPe4hzKfB2/oEAACs3WjU/Eqt6/3VoIID94ITL3qX4P4KhdXQq9ChAdv6lAAUe8hpfcqACHeg92wCJ4/YeujneOE95ytKTWyfcpDt6VeJmP44qp/n4GcHwAEPDEBsPPkAQDHJM7BHyCzkfA/9OwaHrDW5cpyAlAzptTjIdRiAMLmCrsym5luYxQ7vJ/h6PH6KZRzJSszA3A0ru9862Z+l27Ct72fBHo/y4TCwJiv09ixASgl6u2t2uKvKuWvn9eX9o0p+wUUnyDTlzGgXwAAAABJRU5ErkJggg==',
    'diretta': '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',
    'playlist': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABLCAAAAACqmN0RAAAE40lEQVR42u1ZW4hVZRT+/suMl7xNGTopDpEQNt1MzBRNZSZGKdAHLeehHoxuoPQQWS9RDz0ZZUj1EBSEFWSEUkhkYw6pIfigBk6RqagxaMd0FGfU2f+/vh5m732Oc66z5z8PQevhcPbm7LX2Wutba33rPzBYve+qMJhIbnsrNArkNYaW3PJCC6soPqh6iZibrlSi32y7QwxCitLRxNwBK/Glvl+F1Q9AcwGYXgRXDwANBdZOiYRWT9WDfA70SpfPSBDxWl7MpTFS5vN1IENmANj4gfH5pJs3/woKU390LQoSqxQx6e4xAT3oO0Z9U1rDw/QmhQqA0kExFDSj/8t/QUJ1Ca0BSv3wE0PfWF0fD7TMWjH70sFDVwGtJXwhGGzoI8kz2zpnAIA1KrD+58goijzJy7tfeUCXDtYocDL1knck6Z0jKb9u6ZgCQIWyYbGGLuUULiLJ3u3r7wSgFSygTJakKJ9/qjmfVmVAim5eu/baod27jkABmf3QqQcbGQ0nR86RdF82wWqZ/vQjt4wQrkT/wW3ndHm6oAwoNJ2zVgBtvdlGY2977EMpD2IZ5Nv23h0ToyxRkuad83/XVSiPlWews5z1ajLIL4Y6RKEH4oYRdaeXMeNMtlw81qui2CtxBW5xQE/MTLvUhLFFuf/76/PaargYw079ZHO3Z7RAXugv4oznn2xa2NHWagFPBWnofwMfcjBbDm7wHdibc+DZYwCYua92XSFJXuiAmvrzHJ+pks0fiy6CAKzbuNVZABDd06q0cgBmLG6fc+2XT85ooGVPNg/2tBTVgeexoRUkbXMaVp9uWzZ//IgreeBQN8pVASnQCoQWgRUt3d0Zx1ilOkw+LASZ5g+91NjMAV9P2qJRZ7Gj2VcVQAUrdTGglY9D6+rhgdIeEx58aPZtjdd6T3RJPTJ3z9bTSckNnKUUFloIIjT5/eukREOS3/8CGTCY10NG6RmKSFgDBu1XGJU6YgpjQGNRf55ohTegVXNvGf0lDYy4khU/anZmZJVcrdkVbi7Gr1jt0uIRqfq0haqh2eXPNojXmWr0RgPwFf2xinh4XoWBQyUnu/uS3q/lviX5owJzcn9u5tLpUjnOzd9VnY5n1iW5stiUkCzxftM4ALe+R18JRU2H6aPK4sjkhMZgRwIhzxcAYw2wOX+rhIEtNdAWJ+emKAVAQR+N39dxLxoUAG0ajsf3SsL0KaneUI1MezRmmOOmxukivlIkAFHRtyjfT+00XROLa0l+PzbdzM4me406XUA3ijzor4V1KdWXID8/XibpBHqT03s3iuCo9ylXAw1yB+IoXO+L35J4TGJlbE/DdrEY73MHOOgqSzTId2MUaXTFkBE/MBeNxphGrE5wGvHjEiPy8X+q08RPbRwOi80SJZg8NQ8A0HE5GQiOzxcZUMa3rF8wvlI/kRPf7Mr3jLaupHCprn/2Y27mE51Imgdd6/FivqdrSnL6Zcyfki/cuKbTctlTrM2A2kBVFF3wVjbCSq+Tzu0JYWqdesNxzVH/OzDutzLzJuIPIYiiwZKiVXIoYNJ3V5ATWIOXS41877kKJhCdfYsyPEqOfHY0RHe4D76AFpH0jpfXBNMPGCw9QorzQlK8I7m3FSEP2Q3GvHS4wIH9nSinP+Oabzwal3csbGlqvJE7deD7/VCqzEj4F973PkKoWH7DAAAAAElFTkSuQmCC',
    'razzo': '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',
    'punto': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAAAAADH8yjkAAAEQUlEQVR42rVaz2tcVRg997uTyQ8Ck1qkXSQ2AR1SW0olgohWslEaSJouAooiaoLporv0j9CldqeCK0skxI0LXRVCo4itQ6A0SZkIjU6UFgrNlElMMvd+x0U6+TXJzJuZd8/2wTnzffd7b9473zGoDBFVAN29Z9I9JzpSzUlsbeZXHz3Izt9f3r1cAabiVUsFut7sfzXdXnatkP1j5pccIMajPhgLoOfqzQJJ0jnvVUlS1XvnSJKFm1d7AFhTL/3FqQJJV/TKMqgvOpKFqYsAbM38FmgZvUPSuUPId0ScI/n7h021Sogg+ekC6SuxlzQ8OfdBbX1KAIMZ0nlGgnfkbH/0Iozg1GR0+pLEV89HLMICnzymr4GeJJ3yr2FAorSn4zvSsWYUyS+aqrcpgfPzLCrrgPe81Y1ENf5LeRZZJ4r85/XKCglc0Xras3MSXLtcSSGBiZpP90Cb6N8/WiGBCTplQ/DKIxUSGG+Yn/TeDx+uYDEUAz/pdf21w6ZVcO6pesYAz3+7yu84I6nFRuZn/7T+mix7aiQwWf/8lyt8ebBJFh/Hx08tcnC/gpiuVa+xCdDrynMipWcnANFvX1FBbDCaOv6jcE+DBuI64N3H9xt7miTJu/FM6N6n0m9WdgsYi7sA0vG9UgnGtC1p/AI63ywGEMDy3RfVImZYfXnkGauxc/EXQDrNbN/OCbxDzwDwfBsJCIhxEAGwTWxEX1hsowkhYNZ7cyKC4TYfgh/Gt12GiGIEwTACNejKtgTpEECzkc4J3moJ0yHA+JYLEPSHmaHtOeqH2D5IKAFBn5XOl2BCCRikO+V0O8MJsL1XzkLDjanirKQRFGnpDncEANAjJ0PSG5yUjpAVGHRIKuwZpKQ5bAVJ4yVoBRqWHoAUw/JvyWa4hylAbEk+bAV5WQ1bwao8DPn7iYeyHLIC4IFkw55BVu4h4K0guCeLBRPuT98U7svKUsi3iuyK+Ey4/0xFxgtmQr5VzEBwa8MG6hHtxixEcrdD9UhxOycimA43ptOQ8B8gav/+OUyPFD/lrAoMvg4zRwbfbBMH+4yds88+xP31MBVc97ZkJfwZwkpYajXbFVDWPwtQgvn8vx3HKICd4/VuUoIaUhzY69pZ/BCvguP0PlcwblNQ/ZNOI+FsTRb50UHjNGZjdrLMH4/TWnZcSIkJaI7r03OHvapYDGkc9r66g75yvAsKdRw/egVyrWEFdZyovMRpcEnkK/HHsebSK9UWaY0t6vKXqq8C6141apHz56vxAwkcu1HXstSRNzqq8wMWGK193es9H49G3FkbQff3tS+sJ09BTPSV+1CNK/fMIKK0Z29oYHwxemhgYTwJkVpjD61jEWMPd8ZaI3a/LLgxMLVWLbixNjXQUDakFD3Rg9ETjRg9iRKeudDfd2h4JjMzWz08YyLGf06fSXefOJZqbkJxM//k0XJ2fnE5Uvznf8uQvC3ZaIcWAAAAAElFTkSuQmCC',
}


try:
    apply()
except Exception as _e:
    print('patch 367: %s' % _e)
