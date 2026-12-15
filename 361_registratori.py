# 361 - registratori

A_CALDO = True
_VER = 4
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
        return str(Database.get_config('patch_361', '1')).strip() in ('0', 'no', 'off')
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


class _Livello(object):
    """La barra del livello: il registratore dice quanto e' lunga, qui si accendono le tacche."""

    def __init__(self, fin, nome):
        self.fin, self.nome, self.q, self.n = fin, nome, 0.0, 0

    def winfo_width(self):
        return 1000

    def coords(self, i, x0, y0, x1, y1):
        self.q = max(0.0, min(1.0, x1 / 1000.0)) if x1 > 5 else 0.0
        self.fin.tacche(self)

    def itemconfig(self, *a, **k):
        pass


class _Scritta(object):
    def __init__(self, s):
        self.s = s

    def cget(self, _nome):
        return self.s


class _ColNome(object):
    """Il sistema di sempre, ma col nome del brano appena finito: il file si salva con quello."""

    def __init__(self, vero, nome):
        self.__dict__.update(_vero=vero, info_brano_ref={'cantante': _Scritta(nome[0]), 'brano': _Scritta(nome[1])})

    def __getattr__(self, n):
        return getattr(self._vero, n)

    def __setattr__(self, n, v):
        setattr(self._vero, n, v)


class _Audio(_Base):
    TACCHE = 44

    def __init__(self, rec):
        import tkinter as tk
        import moduli.registratore as MR
        import moduli.registratore_v2 as RV
        from moduli.database import Database as D
        _Base.__init__(self, rec, MR._('\U0001f399️ Registratore Audio'))
        self.D, self.RV, self.t = D, RV, RV._t
        r, w = rec, self.win
        r.btn_rec = _Finto(self, r._toggle_recording, text='REC', state='normal')
        r.btn_monitor = _Finto(self, r._toggle_monitor, text='Monitor')
        r.timer_label = _Finto(self, text='00:00:00')
        r.status_label = _Finto(self, text=self.t('Pronto'), fg='#ffffff')
        r.level_label, r.mic_level_label = _Finto(self, text='-- dB'), _Finto(self, text='-- dB')
        r.vu_canvas, r.vu_mic_canvas, r.vu_bar, r.vu_mic_bar = _Livello(self, 'pc'), _Livello(self, 'mic'), 0, 0
        r.vu_frame = r.vu_mic_frame = None
        r.is_monitoring = False
        r._v2_lab, r._v2_usa = _Finto(self, text=''), _Finto(self, self.usa)
        r._v2_bd, r._v2_bm, r._v2_piu_mic, r._v2_fondo1 = _Finto(self), _Finto(self), _Finto(self), _Finto(self)
        r.device_combo = _Finto(self, values=[])
        r.mic_combo = _Finto(self, values=[self.t('(nessuno)')], valore=self.t('(nessuno)'))
        r.device_info_label = _Finto(self, text='')
        r.brano_label = _Finto(self, text=self.t('Nessun brano in riproduzione'), fg='#ffffff')
        r.mic_vol_var = tk.IntVar(w, int(D.get_config('rec_mic_vol', '100')))

        def testo(nome, chiave, serie):
            v = tk.StringVar(w, D.get_config(chiave, serie))
            v.trace_add('write', lambda *a: (D.set_config(chiave, v.get()), self.presto()))
            setattr(r, nome, v)

        def spunta(nome, chiave, serie, poi=lambda: None):
            v = tk.BooleanVar(w, D.get_config(chiave, serie) == 'true')
            v.trace_add('write', lambda *a: (D.set_config(chiave, 'true' if v.get() else 'false'), poi(), self.presto()))
            setattr(r, nome, v)
        testo('format_var', 'rec_format', 'WAV')
        testo('sample_rate_var', 'rec_sample_rate', '48000')
        testo('channels_var', 'rec_channels', '2')
        spunta('auto_stop_var', 'rec_ferma_fine', 'false')
        spunta('normalize_var', 'rec_normalize', 'true')
        spunta('multitrack_var', 'rec_multitrack', 'false', self.stato)
        r.asio_channels_entry = self.campo(str(D.get_config('rec_asio_channels', 'auto')))
        r.asio_channels_entry.configure(justify='center')
        for ev in ('<FocusOut>', '<Return>'):
            r.asio_channels_entry.bind(ev, lambda e: D.set_config('rec_asio_channels', r.asio_channels_entry.get().strip() or 'auto'))
        r.folder_entry = self.campo(D.get_config('rec_output_folder', r.output_folder))
        self.aperte = D.get_config('rec_impostazioni_aperte', '0') == '1'
        r._scan_devices()
        r._update_brano_info()
        self.stato()
        self.disegna()
        self.centra()
        self.ascolta = dict(visto=False, fermo=None, nome=None, da=0.0)
        self.fine_brano()

    # ------------------------------------------------------------ si ferma a fine brano
    def brano_ora(self):
        """Suona (o e' in pausa, o sta caricando) un brano che non sia il sottofondo?"""
        s = self.rec.system
        m = getattr(s, '_sottofondo_manager', None)
        if m is not None and getattr(m, 'is_playing', False) and not getattr(m, '_paused_for_user', False):
            return False
        return bool(getattr(s, 'is_playing', False) or getattr(s, 'is_paused', False) or getattr(s, '_loading_new_file', False))

    def nome_ora(self):
        try:
            i = self.rec.system.info_brano_ref
            return str(i['cantante'].cget('text')), str(i['brano'].cget('text'))
        except Exception:
            return ('---', '---')

    def fine_brano(self):
        if not self.viva():
            return
        try:
            self.guarda_brano(time.monotonic())
        except Exception as e:
            print('[361] fine brano: %s' % e)
        self.win.after(250, self.fine_brano)

    def guarda_brano(self, ora):
        r, a = self.rec, self.ascolta
        if not r.is_recording or not r.auto_stop_var.get():
            a.update(visto=False, fermo=None, nome=None)
            return
        fine = False
        if self.brano_ora():
            if not a['visto'] or (a['fermo'] is not None and ora - a['fermo'] < 1.5):
                if not a['visto']:
                    a.update(visto=True, da=ora, nome=None)
                a['fermo'] = None
            elif a['fermo'] is not None:
                fine = True             # il brano di prima era finito e ne e' partito un altro
            # il nome si legge a brano avviato; se poi cambia, si e' passati a un altro brano senza silenzio in mezzo
            n = self.nome_ora()
            if a['nome'] is None:
                if ora - a['da'] > 3:
                    a['nome'] = n
            elif n != a['nome']:
                a['cambio'] = a.get('cambio') or ora
                fine = fine or ora - a['cambio'] > 1
            else:
                a['cambio'] = None
        elif a['visto']:
            if a['fermo'] is None:
                a['fermo'] = ora
            fermo = ora - a['fermo']
            # nei video la dissolvenza continua a sentirsi dopo lo stop: si aspetta il silenzio
            zitto = fermo > 4 if getattr(r, '_using_asio', False) else r.vu_canvas.q < .25
            fine = fermo >= 12 or (fermo >= 1.5 and zitto)
        if fine:
            nome, vero, padre = a['nome'], r.system, self.win.master
            a.update(visto=False, fermo=None, nome=None, cambio=None)
            print('[361] brano finito: la registrazione si ferma')
            if nome and not isinstance(vero, _ColNome):
                r.system = _ColNome(vero, nome)

                def rimetti():
                    if r.btn_rec.cget('state') == 'disabled':
                        padre.after(200, rimetti)
                    else:
                        r.system = vero
                padre.after(200, rimetti)
            r.auto_stop_recording()

    # ------------------------------------------------------------ cosa si vede
    def stato(self):
        """Coi canali del mixer (multitraccia) ingresso e microfono non servono; il microfono compare solo se c'e' o se lo si chiede."""
        r = self.rec
        multi = bool(r.multitrack_var.get())
        mic = not multi and (r.selected_mic is not None or getattr(r, '_v2_mic_voluto', False))
        r._v2_bd.config(visto=not multi)
        r._v2_bm.config(visto=mic)
        r._v2_piu_mic.config(visto=not multi and not mic)
        if not multi:
            r._on_device_selected()

    def cambiato(self, chi):
        r = self.rec
        for lab, nome in ((getattr(r, 'timer_label', None), 'tempo'), (getattr(r, 'level_label', None), 'db_pc'), (getattr(r, 'mic_level_label', None), 'db_mic')):
            if chi is lab:
                s = str(chi.cget('text'))
                self.cv.itemconfigure(nome, text=s)
                if nome == 'tempo' and self.hc is None and s[-1:].isdigit():
                    self.cv.itemconfigure('punto', fill='#ff4d4d' if int(s[-1]) % 2 == 0 else '#5c1d3a')
                return
        self.presto()

    def tacche(self, l, tutte=False):
        n, prima = int(round(l.q * self.TACCHE)), l.n
        l.n = n
        for i in range(self.TACCHE) if tutte else range(min(n, prima), max(n, prima)):
            self.cv.itemconfigure('%s%d' % (l.nome, i), fill=self.tinta(l.nome, i / float(self.TACCHE), i < n))

    def tinta(self, nome, q, accesa):
        if self.hc is not None:
            return self.hc.get('highlight_bg', '#1aebff') if accesa else self.k['fondo']
        c = '#ff4d4d' if q >= .9 else ('#ffd24a' if q >= .7 else ('#2ef07a' if nome == 'pc' else '#38b6ff'))
        return c if accesa else _misto('#060825', c, .16)

    def barra(self, y, nome, s, l, lab):
        k, X = self.k, self.x
        self.metti(28, y - 10, _glifo('pc' if nome == 'pc' else 'mic', X(20), k['oro'] if self.hc is not None else ('#2ef07a' if nome == 'pc' else '#5fc8ff')))
        self.scritta(56, y, s, k['testo'], 15)
        a, b = 98, self.L - 124
        self.metti(a - 5, y - 12, _tondo(X(b - a + 10), X(24), X(6), k['binario'], k['linea'], X(1.2)))
        p = (b - a) / float(self.TACCHE)
        for i in range(self.TACCHE):
            self.cv.create_rectangle(X(a + i * p), X(y - 7), X(a + i * p + p - 2.5), X(y + 7), width=0, tags='%s%d' % (nome, i))
        self.tacche(l, True)
        self.cv.create_text(X(self.L - 28), X(y), text=lab.cget('text'), fill=k['testo'], anchor='e', font=('Consolas', -X(17), 'bold'), tags='db_' + nome)

    def disegna(self):
        r, t, k, X, L, hc, cv = self.rec, self.t, self.k, self.x, self.L, self.hc is not None, self.cv
        self.testata('mic', ('#e6463f', '#a81f33'), '#ff9d94', t('Registratore'), _lingua('Registra la serata: la base del PC e la voce', 'Records the evening: the PC backing track and the voice'))

        y = 66
        self.metti(14, y, _tondo(X(L - 28), X(170), X(11), k['fondo'] if hc else ('#141858', '#0f1247'), k['linea'], X(1.2)))
        spento, va = r.btn_rec.cget('state') == 'disabled', 'STOP' in str(r.btn_rec.cget('text')).upper()
        if spento:
            self.tasto(26, y + 12, 172, 54, 'rec', _lingua('Salvo…', 'Saving…'), 'salva', '#8f9bd0', lambda: None, False, 20)
        else:
            self.tasto(26, y + 12, 172, 54, 'rec', 'STOP' if va else 'REC', 'stop' if va else 'rec', '#ff3b3b', r.btn_rec.invoke, va, 23)
        m = bool(getattr(r, 'is_monitoring', False))
        self.tasto(208, y + 12, 158, 54, 'monitor', _lingua('Ferma', 'Stop') if m else 'Monitor', 'muto' if m else 'suono', '#38b6ff', r.btn_monitor.invoke, m, 19)
        cv.create_text(X(L - 28), X(y + 39), text=r.timer_label.cget('text'), fill=k['testo'], anchor='e', font=('Consolas', -X(40), 'bold'), tags='tempo')
        if va:
            cv.create_oval(X(L - 238), X(y + 32), X(L - 224), X(y + 46), width=0, fill='#ff4d4d' if not hc else k['testo'], tags='punto')
        self.riga_stato(30, y + 86, L - 62, r.status_label, 15.5)
        self.barra(y + 115, 'pc', 'PC', r.vu_canvas, r.level_label)
        self.barra(y + 147, 'mic', 'Mic', r.vu_mic_canvas, r.mic_level_label)

        # ---- da dove registro
        y += 178
        s, largo = _pulita(r._v2_lab.cget('text')).replace('Device', _lingua('Ingresso', 'Input')) or '…', L - 52 - 46 - 106
        i = cv.create_text(0, 0, text=s, font=self.car(14.5), width=X(largo), anchor='nw')
        b = cv.bbox(i)
        cv.delete(i)
        ac = max(48, (b[3] - b[1]) / self.u + 18)
        dev, mic, piu = (bool(q.cget('visto')) for q in (r._v2_bd, r._v2_bm, r._v2_piu_mic))
        h = 40 + ac + 10 + (64 if dev else 24) + (84 if mic else 0) + (40 if piu else 0)
        self.scheda(y, h, 'presa', '#ffb340', t('Da dove registro'))
        self.tasto(L - 26 - 112, y + 6, 112, 28, 'rileggi', _lingua('Aggiorna', 'Refresh'), 'giro', '#8f9bd0', r._scan_devices, False, 13)
        self.metti(26, y + 40, _tondo(X(L - 52), X(ac), X(9), k['fondo'] if hc else ('#0f4a34', '#0b3a30'), k['testo'] if hc else '#2fbf71', X(1.4)))
        self.metti(37, y + 40 + ac / 2.0 - 11, _glifo('lampada', X(22), k['oro']))
        cv.create_text(X(68), X(y + 40 + ac / 2.0), text=s, font=self.car(14.5), width=X(largo), anchor='w', fill=k['testo'])
        self.tasto(L - 26 - 96, y + 40 + ac / 2.0 - 17, 86, 34, 'usa', t('Usa'), 'ok', '#35e07a', self.usa, False, 15)
        yy = y + 40 + ac + 10
        if dev:
            self.scritta(30, yy + 18, _lingua('Ingresso', 'Input'), k['testo'], 15)
            self.tendina(124, yy, L - 26 - 124, 'ingresso', r.device_combo, self.preso)
            self.scritta(126, yy + 47, self.accorcia(_pulita(r.device_info_label.cget('text')), 12.5, L - 160), k['spento'], 12.5)
            yy += 64
        else:
            self.scritta(30, yy + 5, self.accorcia(_lingua('Registra i canali del mixer: ingresso e microfono non servono', 'Records the mixer channels: input and microphone are not needed'), 13, L - 60), k['spento'], 13)
            yy += 24
        if mic:
            self.scritta(30, yy + 18, t('Microfono'), k['testo'], 15)
            self.tendina(124, yy, L - 26 - 124, 'microfono', r.mic_combo, self.preso_mic)
            self.scritta(30, yy + 60, t('Voce'), k['testo'], 15)
            self.cursore(yy + 60)
        if piu:
            s = t('Microfono a parte')
            self.tasto(26, yy, self.misura(s, 14) + 58, 32, 'piu', s, 'piu', '#38b6ff', self.vuole_mic, False, 14)

        # ---- impostazioni
        y += h + 8
        ha = 258 if self.aperte else 40
        self.scheda(y, ha, 'ruota', '#c99bff', t('Impostazioni'))
        self.metti(L - 50, y + 11, _glifo('giu' if self.aperte else 'destra', X(18), k['tit']))
        self.zone.append((14, y, L - 14, y + 38, 'imp', self.apre))
        if self.aperte:
            yy = y + 42
            self.scritta(30, yy + 16, t('Formato'), k['testo'], 15)
            self.scelte(124, yy, 'f', [(v, v) for v in ('WAV', 'FLAC', 'OGG')], r.format_var.get(), r.format_var.set)
            self.scritta(L - 168, yy + 16, t('Canali'), k['testo'], 15, 'e')
            self.scelte(L - 158, yy, 'c', [('1', 'Mono'), ('2', 'Stereo')], r.channels_var.get(), r.channels_var.set, 63)
            yy += 40
            self.scritta(30, yy + 16, _lingua('Qualit\xe0', 'Quality'), k['testo'], 15)
            sr, voci = str(r.sample_rate_var.get()), ['44100', '48000', '96000']
            if sr not in voci:
                voci.insert(0, sr)
            self.scelte(124, yy, 's', [(v, v + ' Hz') for v in voci], sr, r.sample_rate_var.set)
            yy += 44
            self.levetta(30, yy, 'fine', t('Si ferma a fine brano'), r.auto_stop_var.get(), lambda: r.auto_stop_var.set(not r.auto_stop_var.get()))
            self.levetta(318, yy, 'volume', t('Volume automatico'), r.normalize_var.get(), lambda: r.normalize_var.set(not r.normalize_var.get()))
            yy += 36
            self.levetta(30, yy, 'multi', t('Multitraccia ASIO (un file per canale)'), r.multitrack_var.get(), lambda: r.multitrack_var.set(not r.multitrack_var.get()))
            self.scritta(L - 124, yy + 12, t('canali'), k['testo'], 14.5, 'e')
            self.casella(L - 26 - 88, yy - 4, 88, 32, r.asio_channels_entry, 6)
            s, px = t('auto = tutti i canali (i muti si buttano) \xb7 0 = solo il primo \xb7 0,2 = primo e terzo'), 13.0
            while px > 10 and self.misura(s, px) > L - 60:
                px -= .5
            self.scritta(30, yy + 42, s, k['spento'], px)
            yy += 56
            self.scritta(30, yy + 17, t('Salva in'), k['testo'], 15)
            self.casella(124, yy, L - 26 - 124 - 44, 34, r.folder_entry, 10)
            self.tasto(L - 26 - 38, yy, 38, 34, 'cartella', '', 'cartella', '#ffb340', r._select_folder)

        # ---- il brano in corso
        y += ha + 8
        suona = str(r.brano_label.cget('fg')).lower() == '#00ff00'
        self.metti(14, y, _tondo(X(L - 28), X(36), X(11), k['binario'], k['linea'], X(1.2)))
        s = self.accorcia(_pulita(r.brano_label.cget('text')), 15, L - 100)
        x = (L - self.misura(s, 15) - 26) / 2.0
        self.metti(x, y + 9, _glifo('note', X(18), k['verde'] if suona else k['tit']))
        self.scritta(x + 26, y + 18, s, k['verde'] if suona else k['testo'], 15)
        self.finito(y + 50)

    def cursore(self, yc):
        """Quanto sta sopra la base la voce (gli stessi valori di prima, 25-200)."""
        import math
        k, X, hc, r, v = self.k, self.x, self.hc, 9, self.rec.mic_vol_var.get()
        x0, x1 = 134, self.L - 116
        f, hi = max(0.0, min(1.0, (v - 25) / 175.0)), hc.get('highlight_bg', '#1aebff') if hc is not None else '#38b6ff'
        self.metti(x0, yc - 4, _tondo(X(x1 - x0), X(8), X(4), k['binario'], k['linea'], X(1)))
        if f > .03:
            self.metti(x0, yc - 4, _tondo(X((x1 - x0) * f), X(8), X(4), hi))
        self.metti(x0 + (x1 - x0) * f - r, yc - r, _tondo(X(2 * r), X(2 * r), X(r), k['testo'], hi, X(2.5)))
        self.scritta(self.L - 30, yc, '%+.0f dB' % (self.RV.VOCE_SOPRA_BASE_DB + 20 * math.log10(max(1, v) / 100.0)), k['testo'], 15, 'e')

        def muovi(x):
            n = int(round(25 + 175 * max(0.0, min(1.0, (x - x0) / float(x1 - x0)))))
            if n != self.rec.mic_vol_var.get():
                self.rec.mic_vol_var.set(n)
                self.D.set_config('rec_mic_vol', str(n))
                self.disegna()
        self.zone.append((x0 - 12, yc - 16, x1 + 12, yc + 16, 'tira:voce', muovi))

    # ------------------------------------------------------------ gesti
    def apre(self):
        self.aperte = not self.aperte
        self.D.set_config('rec_impostazioni_aperte', '1' if self.aperte else '0')

    def vuole_mic(self):
        self.rec._v2_mic_voluto = True
        self.stato()

    def preso(self):
        self.rec._on_device_selected()
        self.microfoni()
        self.stato()

    def preso_mic(self):
        r = self.rec
        if r.mic_combo.get() == r.mic_combo['values'][0]:
            r.selected_mic = None
            self.D.set_config('rec_mic', '')
        else:
            r._on_mic_selected()
        self.presto()

    def microfoni(self):
        """Tutti gli ingressi meno quello scelto per la base."""
        import moduli.registratore as MR
        r = self.rec
        dev = r.selected_device
        gem = r._gemello_wasapi(dev) if dev is not None and hasattr(r, '_gemello_wasapi') else dev
        voci = [self.t('(nessuno)')] + ['%d: %s' % (i, n) for i, n, _a in self.RV._ingressi(MR.sd) if i not in (dev, gem)]
        salvato = str(self.D.get_config('rec_mic', '') or '')
        r.mic_combo['values'] = voci
        r.mic_combo.set(next((v for v in voci[1:] if salvato and v.split(':')[0] == salvato), voci[0]))
        self.preso_mic()

    def usa(self):
        """Mette il consiglio nei campi."""
        import moduli.registratore as MR
        r = self.rec
        try:
            c = self.RV.consiglio(MR.sd, bool(getattr(MR, 'ASIO_REC_AVAILABLE', False)))
            if c.get('multitraccia') is not None:
                r.multitrack_var.set(bool(c['multitraccia']))
            if c.get('device') is not None:
                v = next((v for v in r.device_combo['values'] if v.split(':')[0] == str(c['device'])), None)
                if v:
                    r.device_combo.set(v)
                    r._on_device_selected()
            self.D.set_config('rec_mic', '' if c.get('mic') is None else str(c['mic']))
            self.microfoni()
            r._v2_lab.config(text=c['testo'])
            self.stato()
        except Exception as e:
            print('[361] consiglio: %s' % e)

    def chiudi(self):
        """Mentre registra si chiede; se si chiude, prima si ferma e si salva."""
        from tkinter import messagebox
        r = self.rec
        if r.is_recording:
            if not messagebox.askyesno(_lingua('Registrazione in corso', 'Recording'), _lingua('Sto registrando.\n\nFermo, salvo e chiudo?', 'Recording in progress.\n\nStop, save and close?'), parent=self.win):
                return
            r._stop_recording()
        if getattr(r, 'is_monitoring', False):
            r._stop_monitor()
        if r.btn_rec.cget('state') != 'disabled':
            self.win.destroy()
            return
        self.win.withdraw()

        def guarda():
            # se intanto e' stata riaperta, resta aperta
            if self.viva() and not self.win.winfo_viewable():
                if r.btn_rec.cget('state') == 'disabled':
                    self.win.after(200, guarda)
                else:
                    self.win.destroy()
        guarda()


class _Schermo(_Base):
    L, ALTO = 600, 640

    def __init__(self, rec):
        import threading
        import tkinter as tk
        import moduli.registratore_schermo as MS
        _Base.__init__(self, rec, MS._('\U0001f3ac Registratore Schermo'))
        self.t = MS._
        cerca = 'Ricerca in corso...'
        rec.combo_system, rec.combo_mic = _Finto(self, values=[cerca], valore=cerca), _Finto(self, values=[cerca], valore=cerca)
        rec.folder_var, rec.fps_var = tk.StringVar(self.win, rec.output_folder), tk.StringVar(self.win, str(rec.framerate))
        rec.btn_rec, rec.timer_label, rec.rec_indicator = _Finto(self, rec._toggle_recording), _Finto(self, text='00:00:00'), _Finto(self)
        rec.status_label = _Finto(self, text=self.t('Ricerca dispositivi audio...'), fg='#ffffff')
        self.cartella = self.campo(var=rec.folder_var)
        self.disegna()
        self.centra()
        threading.Thread(target=rec._load_devices, daemon=True).start()

    def cambiato(self, chi):
        if chi is getattr(self.rec, 'timer_label', None):
            self.cv.itemconfigure('tempo', text=chi.cget('text'))
        else:
            self.presto()

    def disegna(self):
        r, k, L = self.rec, self.k, self.L
        self.testata('ciak', ('#e6463f', '#a81f33'), '#ff9d94', _lingua('Registratore Schermo', 'Screen recorder'),
                     _lingua('Filma la finestra di KaraDom, con base e voce', 'Films the KaraDom window, with backing track and voice'))
        y = 66
        self.scheda(y, 198, 'suono', '#3dff7c', 'Audio')
        self.scritta(30, y + 50, _lingua('Audio del PC (la base)', 'PC audio (backing track)'), k['testo'], 15)
        self.tendina(26, y + 64, L - 52, 'sistema', r.combo_system, self.presto)
        self.scritta(30, y + 112, self.accorcia(_lingua("Se manca, attiva 'Mix stereo' nelle impostazioni audio di Windows", "If missing, enable 'Stereo Mix' in the Windows sound settings"), 13, L - 60), k['spento'], 13)
        self.scritta(30, y + 137, _lingua('Microfono (la voce)', 'Microphone (voice)'), k['testo'], 15)
        self.tendina(26, y + 151, L - 52, 'microfono', r.combo_mic, self.presto)
        y += 206
        self.scheda(y, 126, 'ciak', '#38b6ff', 'Video')
        self.scritta(30, y + 57, _lingua('Salva in', 'Save to'), k['testo'], 15)
        self.casella(136, y + 40, L - 26 - 136 - 44, 34, self.cartella, 10)
        self.tasto(L - 26 - 38, y + 40, 38, 34, 'cartella', '', 'cartella', '#ffb340', r._choose_folder)
        self.scritta(30, y + 98, _lingua('Fotogrammi', 'Frame rate'), k['testo'], 15)
        self.scelte(136, y + 82, 'fps', [(v, v + ' fps') for v in ('15', '24', '30')], r.fps_var.get(), self.fps, 74)
        y += 138
        self.cv.create_text(self.x(L - 22), self.x(y + 29), text=r.timer_label.cget('text'), fill=k['testo'], anchor='e', font=('Consolas', -self.x(38), 'bold'), tags='tempo')
        self.tasto(14, y, L - 28 - 196, 58, 'rec', _lingua('Avvia registrazione', 'Start recording'), 'rec', '#ff3b3b', r.btn_rec.invoke, True, 21)
        y += 78
        self.riga_stato(22, y, L - 44, r.status_label, 14.5)
        self.scritta(22, y + 26, self.accorcia(_lingua('Si ferma dalla barretta in alto a destra o con Ctrl+Shift+R', 'Stop it from the small bar at the top right or with Ctrl+Shift+R'), 13.5, L - 44), k['spento'], 13.5)
        self.finito(y + 46)

    def fps(self, v):
        self.rec.fps_var.set(v)

    def chiudi(self):
        self.rec._on_close()


def _barretta(self):
    """La barretta che resta in alto a destra mentre si registra lo schermo."""
    import tkinter as tk
    from moduli.ui_scale import S, F
    hc = _contrasto()
    if hc is None:
        fondo, testo, bordo, rosso, st, su, sut = '#0b0f3a', '#ffffff', '#ff5a5a', '#c62828', '#ffffff', '#b71c1c', '#ffffff'
    else:
        fondo, testo = hc.get('window_bg', '#000000'), hc.get('window_text', '#ffffff')
        bordo, rosso, st, su, sut = testo, hc.get('button_face', '#000000'), hc.get('button_text', testo), hc.get('highlight_bg', '#1aebff'), hc.get('highlight_text', '#000000')
    m = self._mini = tk.Toplevel(self.root)
    m.overrideredirect(True)
    m.attributes('-topmost', True)
    m.configure(bg=bordo)
    d = tk.Frame(m, bg=fondo)
    d.pack(fill='both', expand=True, padx=S(2), pady=S(2))
    self._mini_dot = tk.Label(d, text='⬤', font=F('Segoe UI', 12), fg='#e74c3c', bg=fondo)
    self._mini_dot.pack(side='left', padx=(S(10), S(4)))
    self._mini_timer = tk.Label(d, text='00:00:00', font=F('Consolas', 16, 'bold'), fg=testo, bg=fondo)
    self._mini_timer.pack(side='left', padx=(0, S(10)))
    tk.Button(d, text='■  STOP', command=self._stop_recording, font=F('Segoe UI', 11, 'bold'), bg=rosso, fg=st, activebackground=su, activeforeground=sut,
              relief='flat' if hc is None else 'solid', cursor='hand2', bd=0 if hc is None else 1, padx=S(10)).pack(side='right', padx=S(6), pady=S(5))
    tk.Label(d, text='Ctrl+Shift+R', font=F('Segoe UI', 9), fg='#c3cbf5' if hc is None else testo, bg=fondo).pack(side='right', padx=S(4))
    m.update_idletasks()
    m.geometry('+%d+%d' % (m.winfo_screenwidth() - m.winfo_reqwidth() - S(10), S(10)))
    self._update_mini_timer()
    self._blink_mini_dot()


def _segna_tempo(self):
    """Lo stesso tempo nella barretta e nella finestra."""
    import time
    n = max(0, int(time.time() - self.start_time))
    s = '%02d:%02d:%02d' % (n // 3600, n % 3600 // 60, n % 60)
    for nome in ('_mini_timer', 'timer_label'):
        try:
            getattr(self, nome).config(text=s)
        except Exception:
            pass


def _tempo(self):
    if self.is_recording:
        _segna_tempo(self)
        try:
            self._mini.after(1000, self._update_mini_timer)
        except Exception:
            pass


def _ferma(self):
    if self.is_recording and self.start_time:
        _segna_tempo(self)
    return self._o361_stop()


def _mostra(quale, prima, pronto):
    def show(self):
        if not pronto():
            return prima(self)
        f = _APERTA.get(quale)
        if f is not None and f.viva():
            if not (quale == 'schermo' and f.rec.is_recording):
                f.win.deiconify()
                f.win.lift()
                f.win.focus_force()
            if quale == 'schermo' and f.rec is not self:
                # KaraDom si segna l'ultimo: deve restare quello che sta registrando
                self.parent.after(50, lambda: setattr(self.system, 'screen_recorder', f.rec))
            return
        try:
            _APERTA[quale] = _CLASSI[quale](self)
        except Exception as e:
            import traceback
            traceback.print_exc()
            print('[361] %s: %s' % (quale, e))
            try:
                self.window.destroy()
            except Exception:
                pass
            self.window = None
            return prima(self)
    return show


_CLASSI = {'audio': _Audio, 'schermo': _Schermo}


def _monitor(self):
    """Il Monitor apre l'ingresso come fa REC: velocita' e canali veri della scheda."""
    import numpy as np
    import sounddevice as sd
    from tkinter import messagebox
    fin, scelto = self.window, self.selected_device
    if scelto is None:
        messagebox.showwarning(_lingua('Attenzione', 'Warning'), _lingua('Scegli prima un ingresso.', 'Choose an input first.'), parent=fin)
        return
    try:
        from moduli import cuffia_guida as G
        if getattr(G.guida, '_asio_started', False):
            messagebox.showinfo('Monitor', _lingua("La voce guida in cuffia sta usando il mixer.\n\nSpegnila per usare il Monitor.", 'The headphone guide vocal is using the mixer.\n\nTurn it off to use the Monitor.'), parent=fin)
            return
    except Exception:
        pass

    def arriva(dati, _n, _t, _s):
        if self.is_monitoring:
            v = float(np.abs(dati).max())
            try:
                fin.after(0, lambda: self._update_vu_meter(v) if self.is_monitoring else None)
            except Exception:
                pass
    prove, errore = [], None
    for i in (self._gemello_wasapi(scelto), scelto):
        if i not in prove:
            prove.append(i)
    for i in prove:
        f = None
        try:
            d = sd.query_devices(i)
            entrate = int(d.get('max_input_channels') or 0)
            if entrate < 1:
                continue
            f = sd.InputStream(device=i, samplerate=int(round(float(d['default_samplerate']))), channels=max(1, min(int(self.channels_var.get()), entrate)), callback=arriva)
            self.is_monitoring = True
            f.start()
            self.monitor_stream = f
            self.btn_monitor.config(text='Stop')
            self.status_label.config(text=_lingua('Monitoraggio attivo', 'Monitoring'), fg='#17a2b8')
            return
        except Exception as e:
            errore, self.is_monitoring = e, False
            print('[361] monitor %s: %s' % (i, e))
            try:
                f.close()
            except Exception:
                pass
    messagebox.showwarning('Monitor', _lingua("Questo ingresso adesso non risponde.\n\nPremi Aggiorna e scegline un altro in \u00abDa dove registro\u00bb.", 'This input is not responding.\n\nPress Refresh and choose another one.'), parent=fin)


def apply():
    if _spenta() or not _versione_5312():
        return False
    import moduli.registratore as MR
    import moduli.registratore_schermo as MS
    A, B = MR.Registratore, MS.RegistratoreSchermo
    if getattr(A, '_ver361', None) == _VER:
        return True
    if not hasattr(A, '_o361_show'):
        A._o361_show, B._o361_show = A.show, B.show
    if not hasattr(B, '_o361_stop'):
        B._o361_stop = B._stop_recording
    A._start_monitor = _monitor
    A.show = _mostra('audio', A._o361_show, lambda: bool(getattr(MR, 'AUDIO_AVAILABLE', True)))
    B.show = _mostra('schermo', B._o361_show, MS._ffmpeg_available)
    B._show_mini_bar, B._update_mini_timer, B._stop_recording = _barretta, _tempo, _ferma
    A._ver361 = _VER
    print('[361] registratori')
    return True


def revert():
    pass


_GLIFI = {
    'mic': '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',
    'rec': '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',
    'stop': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAAAAADH8yjkAAAA50lEQVR42u3arQ0CQRAF4Dc7FkEASQVgaARyIaEALA7qoIfrAAGFoCAnTuL4yRWwu4MAQQE7ijcFvC87I/cJoGm0nk/7ASUnd5dT/dAEQLFszWXaJRRQbM1iyqXTc4pmWyhQWUw+L0jRKsjwPLay6/85hNxmulm55UOsf9f9GOIFwNCT58AcAXlJclvQ9wwG3wkgQIAAAQIECBAgQIAAAQIECBAgQIAAAQIECBAgQIAAgX8Esm9+Dh0cP3wNXWjME7AmHMRzQ3Jwrz24Fzeg2PlVT3afcotreUY+9Z/FpHj953qsH5rwBqswT8CzBa5zAAAAAElFTkSuQmCC',
    'salva': 'iVBORw0KGgoAAAANSUhEUgAAAEIAAABgCAAAAACMW/sJAAACTElEQVR42u2Zv2sUQRzF3+yMwZ8p7ioLUYQQEUmhRVIdXJkqIGqhhaDYxEKwszCVKIiFKFiIRbRNY62FCCoEwWiaxBC4RiFoQFEX1uzMPIsTb8/cbebmK1b7/QMe85mZ73vfnQU06jMLKSMqXbhahwY0miuMrvdNaKCR0bo4AWeZNYBai3n8KnK2avrycWcQXYmrfVdvx5jES8CrRfVjF2SVKkJaCSqJSqKSqCQCJXKpQpZ8pMi3yFbyVHmI7PcxDqXOxeeI85/26vV00kPFrgHJuXloXCdt3BoseQkaSDC1FpeJOT9MQgOAwYFndH7gbXB8sg+/w1TD3BwYxpLXVHsNAJAonPg8GEzOtSmowt1WBiMvaYNhvOXzgzDdB2kwdDsYxpK3TAei0G+nv4TB5Fw/2QVRgDk8HwDjLV+N/g3Rgdl+b0sYS94dgikxj7PfymFyfj3TE+IPjMbYmxIYb/n6CHR5SxnsfED26V1H3t8BE+CEF9LeMDnT80FWqTSOLfaA8Zbvjm4F0YEZfrQJxpEP9yB4RNXAxaz7dC2zaWy+kKUwE8sssHgujYdCFGBmvetY5OxwX4jQKBo4KZTG+JIIRL6d4kOVXy35BRe3mbzZ5ZYTanx3+hmf3H7lISCOIqUx8kIUiPJYlg8H8hFFiwcljSvicW06+gWEdI6ngFH56Hpjwuv4+Vn53RuqtT969m07+7La2Cb9mKieQCqJSqKS+J8SqVQhTVYpe7/gajInsz6quX/wlA40fkof9GW/FVaa7VyO/7kxU4fGL+T7SCYVlUqcAAAAAElFTkSuQmCC',
    'suono': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABWCAAAAAAV0MxUAAAFdElEQVR42rVabWiWVRi+7vucfYmljU36UDHZNOtHRjndzHJE/ijaIioC0SLIt/BP0YIwWZr9KJSSiHQiZZN+lJBt2A+NkPxOUxJLrRmRWgu3Roayj/ec++7H+7gP5+bzvDvP/XO83Nc593Wd++sZkNwMsOJ8794qMFIxi7LtqqLtkykNBLKoPqNOtFffgA3vn4FMt2ZVNSsb4gAkvKSV4qaNxWIBgCReQBP5d5Vb53qOTkUxrxw/POzqDsx1hhLGNLY6RVa1lHmbVHPxw1O+uU5gkA4AsaturnA2H9nF+pn6zO58/McEsFLctLFIbF7vPp46P63uV2fwGzC7+gPVCdWZAMCIrPoqsTrjh8i6ss31QgbpABC7ec2Vzo4pO46uzmW7K5OGh8wgvuzo4Sn6YBkkYXhYPMASA8C6iq3zEquTxMwxR3v4+smc8NgFzepIltWPrnU8xh1HVE9WDU5abHkosbm/mkZVpwkBiIpPaNbphekD9JoR5PWsOtGkAAbz1alm9VgJU84P+8ol1ZP64VQvr9rFAmCWSD7qLwAB1t2zPmN8DvKVy1ed7TgIsFgzCgGjhGj87+pVNav1MADYN7w3znkZMOcLoLFL7tWmdGlpnyrA+uFEJYCr3vFiDQ8yo2Ppa8TsfckIwH7ySmGAXzPDXjONBQDefrzFeMDI8gph8AIN0/9x/7E8v3yWBSTFK5TA5URB3IteSUDKFxtIAaPP3O6Zg5yfRKeUe40QnNm2z3iQL8kgjH/Wu3aePL2xaIC91SCAsXicCwFAetOOReNLM80aEeH52yPswTK5NsgMYfTJaX2qfU83eL5ypU0AIFofaEgpEyYq8GtmSM6foPWiUTA9WBgCQLGHCSAtfiviWcyFPfBgTL8zBIDn/Z/kntYTM6MgEe0CALFVQUKkvPxnFpAULI5irnoYBlDcHQaAuhsIAONR8hEJZ7pIQZgVhmTPO39kD8KsKbnMo+j6EwrCrYEGUdYWKEhKKqPHxmiHAigNBKA4CgYUUyIAwr9QEG4INkr/DQIUN/an/G4AQGFK24C85+SR7WYoQPivP2YlAIC+QACEeyEA4VyunkMxEQTFpUAAQvUgKHe3RQCCW0AAusIAGHl4thgoTp3LLRgIpbeBoGgPU9DUvgsFBF+riaitKFWC4nSgirl+tjdQzn4GiZJdFTxAOB6k4Mj85d4Anr/8xUiU7BYBAPsfgpRMLBAFlHoaKUcx+0kPwEDwx09hSP6HRTVrGn+Nxg5G3QRPEN3fHaTg0PbzhUSFX6yNAgShZTkmWoO8ZKXOR7673NW0lEQjUh6aIwZqOr8Js9YTOrFwancHqL9tfhMKeLvtorES5A6sZ2Gi88O6p+73BmC3AeAO1RB3UCavV17FhHVKgOcdJ4znvfGWhzEgBp7F+qnCUJI1AHithwwrT2N6du7557wBhJuPGQ8+/LrhISOU+DH18+wXbPAMKHWtIAWsWeffHje0BGVzctD88t745kIhwNtX240HrOf3dyypKR8yxuYACkTzucB904QBZz/fYjwACzFtjcMYA4BTrJpHtLJQwNmTLwxsK9JYJXTOvH6SINTlvwyZG2eDa1FxcOR9xQgAINh584vjJTmLoiZVnwwg55pj9UWOezOZHvZJU58xA+mBr/fbTbVtxiVMfd5r3M5OvT1U02JF02sdnel8fDWTR3rGjPqO4XodkeTEza+Ibak5ZL2m110721a7yeRXOOIVTMc9mRd72aU3HwiZptoz1qU3gKi3B2tarUh6E44zHfWrmVPWa92AXsPJdLBeW2u+T6jXZG2Xs20LE+o1YV83WK9KqRAx6IN1QxofrPs/uXv9LcxG9Nr/NLDyL79vRqz4/g/HsW+Wc9sHcwAAAABJRU5ErkJggg==',
    'muto': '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',
    'pc': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABZCAAAAADkhn6BAAACo0lEQVR42u2Zv2tUQRDHvzP7oqeQaOQiRBNDQLhKwcIf4WwshMTKLhIwZQo7a6v8AcFKiIWFoGA6OwsJ2kggJIikCILXnCRyop5eGnNvd8bivTuTiPdCbh9a7DTv7t3efHZmdmaWXQLAgjO3JkrFHviS+Mv7F8+qYAEAMAqzNfUutdkCONE/uqxqnfjULs6qLo+CAcZIRZvi3wJpamUEDC6saFNzkaauFNjovanYX3R3iYmH7Gs6vXYsiUUOIvhxjqf6c9MPRv8U31DkKDpBm4NK+emnT9TsydMCNClXDwH5BTgAAiAAAiAAAiAAAiAAAiAAAiAAAiAA/pQofYr4nnk69dyPEqL0VOTNB68o0rPl9BRHVVVjnfQ980mNVVW1FYPeKLI+HWN79wbZwicAVkKi/XNAa9GzS55HPJP4aBrsqF5UAmH8gYn8ZRqRjIMApTqWxKmq0xm/FsyoU1UnS9HiFQFA+vDq8+++TKDjN28rAVBepNLbAii3QP+8YL4OXbQGAJzC1zUFRBkArHn0GFysqs3ngsJqtcgwuNxIC59nibVxCQYwKG+oxL4viWLRjTIMABgMLyRvs6T9930NXBhO9AMMlOfXt3xasLU+X07qECUEgTnVF2Vkv9y/5gyceXWXM7YItrHpwJBWwxEYuI/Z67oOBRT1d/vIAQO3s6M5UGa2GZcOjti4zBxze1omNLNOkKRDVEj+v53dX6fNbdeZlhcpMu2XKtoVgOW3ty22kw/b1u4a0gWApe/6SWp/KSXXt6U7baX6+WWDpYuGPVbJSqnKWOc4UsffTqwN7vRG6nrduUijzfPfoAddANPZV81Nne7o587LdEAoOzsGDpwHilXOsl7BqzhwL2d6ml04nxB3sb05PFfr2IikNneocxX7BYQTlCgiuN7uAAAAAElFTkSuQmCC',
    'presa': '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',
    'giro': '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',
    'lampada': 'iVBORw0KGgoAAAANSUhEUgAAAEsAAABgCAAAAABwTtDDAAAFU0lEQVR42tWYW4hVZRTH/2t9+8xINV7SSXyw8kKjopVRIWhCdAErvNBLFCkYgZnSk5QvBhJBDRFSkiVFYxH0kD4YaVkW5o0kL3kZg/FSUabNTE06Oufs7/v+PZzR2WefM3vvc+a8tB7Owzn7/M5/rbO+tda3BBVN1QKYOPOO6Tc3jxyWkzDf0/X7iWOHTuYBA8+KX5KKJHEIZs+7f2pT7IPwzP7t31wAzCC0crwBJq9tJ0lvnfOeJOmds44kOz96AIDJhDJAy7uXSB+6IiVi3oWW5L7FDRDNImp06yUydBzEvHXkT08DRlJFPXmGtJ5J5iz53SwgUVqA5k/IMJnUTyu8mkOQhJrTQeuYxSy5d8qgMDFYmmfIjOZDds8fBCYGa+gds5sll1dMDgnQmhbzsqg5rq6kLMDrSUH31panG33Il8phAVazMDiq6HpYptuHXBaHGTyRpMqxZ+e2DsfyzPPWzyuNmcGMXpeE+vIWoHHGC19b0sY+810To0kret2x+DMlj59tQmAA4M71F+P/teVeEzlOBuuS8irkOuQA0UCByR/GpYV8ecBLgzk+KRtCvqL98VUDPHK6FOZtfsZVmGhwMMFD0nIPTK7fDw3QvLXUC8udVyNm8EwiinRcBQBG+9MH6+OwhcXEELn+bNrR8dz6/H1NgGqxGaC1BGb9kUCLsp5LkUXSk/z1nXv7a7MYbCiF8XEEAKShPcOJtqEn+eltxWoqRnZEBVi/WxQIMJ8uY5Hx/OdZqABQuemPqALHWTAw2OLDKqrMuiIswIKosJAbYYCxF5m90viQbUU3A2yJwDwvDAfwVHrko1bg2wgAqLT0+ajiBQDasrvYD1sGA8BgU+S/DP0GoPFnuqpY3va2iAGM3O19JPhHA0wvsEoL+TkUgMr+gfB4XpmiM3Me1VngHp3tDaD8DNdGFPHDZup0sEoWiOUA4PGVM5E3b9cpkGpZBvNudALixC8ScWqqjkfVJn7ULChowsPwA4PceB1TvS543iUKCK5Eh8IxOhw1CJOHySDn5Z6BriEYgTxrMMcVALC2JDXz4qUGYYRs2e4WPuajExglDFCLUa6+XDMbFGpjiaPEZpyCXqw+V4tJFhhT6navdtXIKre/9VydSMQFba+TLqJDj0HqpKxdD1itC0lxSE/+Bl8PF6X7qF4+UBeWx8E/Fd/WJWDEDgCT8vQcsnk7DaqnfuDQnXT4sV1U8XE9fJQ2GghGd/mhOul9dzNEabraxA3VRWn7yxBQuTVpts8ky12eKAqF17MbdWjR9/r+6SJCZWznkIR51z1Org3SyxkOgRVyZeSyoN9XN4TFx//IJUbR0mt9zR5eaolergyW1uxlyMWlTSTABhZqQhX4ZuwyKsZ8UROswK0SX6CoNO2uwc2Qu28QKa+xI/dUrazA/aMqbWIUTduqVBZyx4jKSx1F7j1Wt+v4oGGw/ZAKVlWx7rBck7AFkwAvZlbm+BqChDIqAfZlPE2OR0wsGTTWTfBW5sbzhhMmd98JVzK1Jc++CfFgafzXOv/NKKynk0xkATZrifW23Kn6mVYIatbgp7IKPZloRE8hhUXjDmcaCTyPOMO0O9iDmapFgQ+l76QN2phPO0cuz00Z1tuijZtJOju4OZKbh2mGkUaAFceTz6Q9vrLS5r8CXAgzbVxC4vlzJxyEWS/BNT0hg1w2E4NBEv9vU63XQ5krh6bHXjh71eTUNGRH657UrDCYm20zkJ+bmjoqu9jn0q2Pu8p6YxBfrzROYi5DyHKc1JCPeRmvXxKel0z1S86Hklq/FjFDU/PkovSjplhyKvVO4/2pJeVJ8R+dlcYoDxUJJQAAAABJRU5ErkJggg==',
    'ok': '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',
    'giu': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAAA0CAAAAABQ7GIFAAACHUlEQVR42rWYy05UQRCG/6pu1oRH8FlYuvM5WCiZEEIIjgbRcAkhE4KGoATIZDQ8AxuehA0rE3dsqqnfxRwj4lzOpbsf4PvqP93p6lPA4uDeWWT5/WARWLplwXW7FA5fmQrKLKYXi/JzSUrxAfKXWETJZXrnXg7vfhf8ZQrFBCm+hQ5ppc6QcajQhetSBuP1gkIk/ihjMH6PIoBKGJUwGEdBFABUtIDBONIxH1DNv9PGoar+OU0iepXXYLzSpzeEqlzmNBgv5W/94wy4yGcwXuD5DSqK81wG4zn+v6FF8S2PwfgVkzqAKM5yGIxnmNxh8him8wFRnHY1GE8xvUOK4ks3g/EzZnVgUZx0MRhPMLvDdzPM5wMScNzWYDxGmPuCkIBBO4NxUIMPSMBRG4PxqBa/raE+H5CAw6YG42FtPiABB80MxoMGfEAC9psYjPuN+JUh1XzWe+JeQz4gAbt1Mxh3G/MBCfhEq5HBjR9b8AEJ2KmTwbjTil8Z5u2DJ35oyQckYnteBuM2Yus/GAl4P3Mf3Piudf1Vhv6Mr+SJ/Q71VxmmGzyx36n+KsPWFIMnbnWsvzJsTjR44mYGPiARGxMMnriRhT/FkJEPSMT6M4MnrmfjA4hY+8fgiWvI+QcvEb0nBk/s5ax/nKHHx8rgj+wh+wQiYrXK4ImrKDDhiHhDT2RyvkaRCUrEipGkraDQhCZg+ebh4WYZTaYnvwGmH2RojfGLRgAAAABJRU5ErkJggg==',
    'destra': 'iVBORw0KGgoAAAANSUhEUgAAADQAAABgCAAAAAB3DA7WAAAB8ElEQVR42r3Yz04UQRDH8eqZvRufycchHtSgSBCNilGUqOGP4B9CQCKIb8HVq8/gxQcw9Gx/PSy7MLvT01WVjX3/5NeZ3e6uKpEbW7/jr9siQfTr5jkAx3Wo9GiHi0SKnFnUn2ECiJzWQb3DxGhFTqpKq2CivgXtDrmmjkNVGRGRr0G3Q1rqSKdoq0PRKKbUgUa1ERfsK9QUIvKlrJhVn4uKDvWxpOhSuwVFp/ogdTAiIju9ioza7lPk1GaPIqve5xV59S6r6FFvcyqPUmQjo6Av63W3ol+tdyoK6pUMghGlyMuOLChlvZhVJZQiz2d2COWsZ9OqjFLD06kdgibrSTtLg1LkcUuBLmv1utKh1LAiAyMiNSxfZaFVkYeTLNBnPRhnYVH3L7MwqcVRFjZ1TwZGRGq4IwMjGivMakECYlsgt8xIhvW5HQl/K3EsOxqGn64P4frk/+HHTQ13rX8jzx/WczRGR9d83Jesx91zsXiusNTwyHxZOq5l1wPgeGpSdDxqHY+uImfN/FA7SgJX8RFZN5c5uTKs37yxlm6uIrGniJ1r4espsT3FvKdtKLU182qFInvmpivyydzeadrPebSsnubY04Z7Gn7PaMEzxPCMSyyDmasR0GmtHgFNhk3fDcOm8Vjrh2Ws5RqgeUZ1/wARVAXC8AZ9QwAAAABJRU5ErkJggg==',
    'piu': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAAAAADH8yjkAAABd0lEQVR42u2aQUoDUQyG/2SmgisX7VZBwb0ncO1CYTxNe5sewYKCpVAKnkDoRhDaRU/gstOZ97toh87OVM2ikOwGMvMl4b0MfwhgNsHJYL5ezwcnEDiYSHdGkuSsKx4EzSYsE5lKTjL9/+9nKFhuMyhZIDPHZUc8clcYYXFA4lZH4rypvMgF6JCB/vUtHwtAAAIQgAAEIAABCEAAAhCAxnJA1CKItC2ORdUkrBORQ1hbIkmo9g9VSkZxTRGiuL9Sg+vN2U5mUr7e5eek0+JlBAF6Y7rZaw9yOr7d2CYDuveiqUJk5+0O/Ua/e1jJvnxcOx7VhE8pO67XYON90agL65H+VYnSUoda+wFqHfofU9eLNu5BhCgeLl1axfJ5BIF9gjhltY2r4hTmSWUOGtt1yltNXjWZ2zVs7RqpFQUTUvyTAxCAAAQgAAEIQAACEIAAHDGgpWlqB4BgRTb6d2WXjgdk8NRIV8oIR7h64r88s13/KcsD13++AcROscsHjV7IAAAAAElFTkSuQmCC',
    'ruota': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABZCAAAAADkhn6BAAAFEUlEQVR42u1aW4iVVRT+9t7/abzMhY4iNXkhGxpS0izoMchxOiUYRERFGFHB6Js9SKJRZCTVS0RCQTJRpBB0sQQhDDVFaxISlRp1bDQvQTpEzng78++9vx7OGc91r/8cjvMis54OZ+1/f2uvfVnf2msDIVERgAfeO+mOvAQYXa7WGnpFvxvYcB+ASKFeUQZoeX5HliS5ewlgVLk6s48kefWHZ6eUq5PFANNePUnSenpHfrWg2EwVAYu+JZ2ntyQHVrUCpj7zp7xyhrTWkzmUax+0X+/DADM3ZukcSdJbS57oieoYhAEeP0LaXAc5CPKf1VOgDGAUpq65QNqC1lmyr6vWQSiD274gY89i8THZ/xxgDLD8aIXaWfLjNKIa+tcKT54bG34JhCV/Wgx07SGtr1A7zxMZqEQ3aaTeJ2NWE2fJzVtKfVckMfkmkICgcPvOUAc5M+nDWsfv0jKC0q0HOUpBrJW0o9zbpCWECKuZZQMyyhfKZrr0CCAe9BoNiPL3V0xq5SpqRHTiHzdaJgAmACYAbj4AZdhwj2Wxv+RsjawYt+mZjxrCgaicN66UQVz/SZ9+45lbAmGVDnpMlHeBVgodqd+yxY5QhWPa6ZfXzQ4Z5gzw96FjZ4bROqtzYXvuj+py7K3NMPSVRPSRn0vITlksHu7tbh1r3drdOxKKzd6Sux4qp6sRMO/LqmxkjHZt6gCgoyiKokgD6NgUtsaSn3UUe98A09+9HKYLlqcygCksD2UMkDkVQqD1HF7fBmXyawKm53TQHtJyfzuisg2jI7Tvl77h4IsKRgEKyPSFvUNa7m6uxgkjNO8OI3hL7lsCKOjJn0vd0/FwW/XdYdB2mC78oSU/naSBjxiHW9G7i52h3WfQedGFTaOLuRGYmxXMJy1XIBVa8SmsoMT0vL0yC09R7v+ACicWyqgDMgKf0PeW77myrb+BKngAUnGDSHY9Fuq7xQZ6cLtyYb1T2we1ZCDu0XMkEzy2ZaUTnCa7DV5ywBw9TQLQ2Jl0/O+SYpZCWrdJAUDHf0D0gMfvsZaCVJtuFkZADJ2HGOOI80NCC4VmnRIdMHIpyUWXRkR1SsuZp/VJI/BW7CDSSfqEpA5JFupY1Lc0J7mouUVUx/qyOEfTZySNYMZ0cZVc0hfFlC41T6ZmGvNTXjLhP/2vNIsei5Nc9LC0UYghfVoC0FjW5ESW1bRMGiLxl+4XPeDnLqVA9gyXzhUTaw7oQ6KTibWK4XhAtVbcJ1odweyrCRGtp5GIdu3O8Y/J484qauBFuxriRePO7Arc1I0TN82z6/kyu/7krgbYdT4/yCTlB9fPzZbu3uFa84N6Mpxzh4+dHkHL7M4Fd0gZzvH1VTKc/FSk3xn2ATf54t3i4lArP7Suudj55SsPXwtb09k4juM4Dl97MuaHZd2XLHAb0TWatNOUBsmyW0fX2JUgADhOXIZMAEwA3PQAarwBrvnGrgUrPi+7dcSPuiEA6j6R6indtLeBKpQf5Y6UTqijpb8P04ukOprnN23JlTqslyqBW8RK4Os1rBKt8dhgqJa5pwtYEqxlDnTXVsOKMG1TZTXWkkeXF6qxtko19taaqrE5evHowVIIS15YM1WqJ/+6uI6iuDKYtOpswdnOMbtxJm5YRTxPV187W6jpb11UUdPfWqjpH1/Vgrpq+vlnB+meX3Ij2JcRXiVc2f705PpfJeTN1F29g65/pYau+q5iZb/78+2F8ruK/wHe1a/fkFHNAAAAAABJRU5ErkJggg==',
    'cartella': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABICAAAAAAsDK+/AAADKUlEQVR42rWYvWsUURTFz3tv1hAQVCxiYSMpRKImfmBnIyJWib2VRjDY2BjFNFY2/gWKqKCFWOWjs7ERPyoxWROwCAEhEtRKCRrnvXssdmZndrPOzs6+d6qFnbm/ueedd+cD0Dj17ItlZ/16OxUhQj8yuPmbRXozBqP6IUyTVv5b3lluXgFM9fonYusKO7Dk45192PScliRdZ5GkWH48Xt2mdZGiyxeSjLl5tapNyhoA2Frt+O/AMEQDEI0n139FtgqBJB2XO/9Zm3ENB8Vy6WQ1mwoBwJk1xnmbihWpHgEqwr4FimscxKe7Smyr9hIEIHpl5H8nONy+q5wBQDGrn7UUmPHj/dzGtgO6WAStcTa1ybKbvl/b1kM3ABBhaD61yRYrJu9A9wqAAdI0dZOLeb6thxIAaJ2lqYusvFO6ZwAQYd9CmQ4o/DvcYpIut1us2Ri/tV5mMkjtAFTLpZWT07x3f3/hSrmZi86A2NHWe0kJzM+V4kO+gZ3MLS2nCkdRZGudV6+XsVXYorAkoOKdpdmfUslPdgQYuGqAGMkUskzuG5HINoBSDgODlQCRTc7btds4APxpYVwbQJHnLp/YW9GkQUSAwaNGA/br6wd141p2stI7HtKj/lyHyQOUVi8YWycVlU6LRC4WTrXMIoNJbonHDpyzJ/OzSKIb0t9TYvsUppnOAQyPHVQG8Eo4rfMb7IJyXutDqaEMoJwZLzu9y2tL59oZG6FngGBVh3QIxMsM4MyEd4eMe6GzDI0GcGjpg845pH07JFhwOqhDnM9q8uhh7w6p5aXmQ1IYh+acSQHUE1C+HZJZpK5oHD1C492hReWagIkwDqWL7FSIDM1B0qqbI6P+M1RfVEwBv0M4NO9ME7AngEMyByYvgUCsIt8N6PoxYfP9oOa7fpIh+L+F5TPEgABR9UUlIQGNDIUDJBkKBmjMoZCAJEPBAGmGQgGaGQoGSDMUCtDMUCBAlqFQgGaGAgGyDIUB5DIUCJBlKAwgl6EggHyGwgByGQoCyGcI0PTfwKcsQ4DegOcHIqtmswwBuET6/HpA4dpQ67e3yTXxSJA/rw61LOw/IxJ/yJuTUD4AAAAASUVORK5CYII=',
    'note': 'iVBORw0KGgoAAAANSUhEUgAAAFkAAABgCAAAAABTFYEWAAAE80lEQVR42u2ZzW9UVRjGn/ecW5Tw1ZQifoLETAcEEk21MyhtE2NM2Ljxg5UbF8Zo4sIQl/4L7vwKuDBRMJHEhcTERUFmasAILQWEEDGo4aPW0A8o6NxzzuNi2plpmXvuvXOnK7mbWcw5v3nue8553/c5A7TpERUEABBse+PAJXNuN6QtVFG0AFS+sLOYWwYAfFXaRQ3yxf5CjwLgqMTqS9IOqu4pDBZ6NABLJQIAbD0aNermwkAxpxqpcwOyUDt6Cv2LtGYg17TmiwOFvDSnpibXtOYLg305BcCgKTUVuU7tGyjkdLTWVOT6au3oL+YknpqIXNe6o7+v2R5oiVzfA8WBvp4U1BiyEgsg2FIY7MuJf7XSkZXDsnwxXQQS/uT2z847kjShdUz/RCrGM9Mkw9aoJBn1iqKP9VaCLBGQqCA/ePGebMlbRX3RoTOuWCSZWbeAwlI9d8mNCxS0l+pY21Lt00xrKDqQKddOzXTUooGJkfIPt4+3izxPHR8plU9PApukHWQ6KqWB8dFyeew6ABXYjswrWIvAidLw6DQApeiccdn2xjz12khp+PTkPNUtGBO0HtfRUnksgpqeXKOeLJfGpqOp6ci1CJwsD49N+anJyfWddTQRNRl5nnp1pDQcF4FUZFap5cRaE5Nl/ERp+NRMOmo8mVJ5qTSdnppEc3jkppbU1CRZVFaJM5ZLUVMc71bY/yk5aFMbL4JF3XjQjpsN2Ln+JWiAB9m51gL337dcZq9NGCjdLrJy9t4XXiw83Alw8tej3/zoYhd2Q4WOjrPrvZ2/Rsc7F0iSrupnfnr5Met1QAnJGk//TNrQOkc6Z0NHjlXaQA7w2i2GttFRWRvj2hKRA7xFmsVuzWYna+ymsZF+sPUzqOyWfU7UUpxu9ekKn7CWyYF7ZafRS5GRrNpDWYpcp9n7FHQKskhCEy/YBZs0iypFRwCiY+YAgEMxxvAHDXc7DljeIZXbJj5RiQs2JSOLstjwfH/+gZVy48qZoaEJfwwBrFyb6JJCAcX9M/XzM7F3a6f3DArWzdDF3/ZorPnQkSY01jlrQkP+8+Ut0kfunvKT/62Ct52mMw0DXTj3GU1e8aeP7PiXArQtHt4WSuMdjAS0MU3q7DU4n62/oqDs1m+7TccdN1RxK3OGno6PHFWC1V+vNUH6PuCI9yJXvofGxwyjwxWVnwXrZ1xkoJ0b7wJ6nWF6MjT2RisK+QGAA9EDfGQludsmQrSzNzcINt7w7B5ftdJ4n5Xm0yrcA423adkSWbQeav66FR4SDRz0hNlfYZV0n22musKTnSLAuVY1AwqPjDBcFEsb8vh6KACTvsMf08kodB3kglbGhuT+1dV6EmYgQwFvXiYZhsYYE4Yk/3h9vlDFkKe7vWlYBOveG61POPFuF1R1gkx2ehPP1c0z4nWE2kI9UXx84yre+P3ssVFAz+cy7wpanlJxpUMW5JygNlr94ktZDhecjjGxNKKCQCulg0CJqY1WQ/42oJSg2tGZajEyC6y073Q7V8ll6PwO+FLWoSwtpSeLGu6M7Q58VuOTKNEhP88AhqjV55qjDX/rUpLJeW/9uxnacPrJjLZcozhxZzYMOTmYJRZz6O2LOxljeb63DaZcY81HJK21VcNoSe7ryqx4LhsWvrhe1zz11bOZrz6k3uU+uuu5LQ+txOzl84e/uwjtMv5z9R+EW1dhoTwQHAAAAABJRU5ErkJggg==',
    'ciak': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABcCAAAAAC0S+8yAAAFhElEQVR42u1ZW2xUVRRd55ybtsirGh6BxgopbTWABQ2tTS3TEogk6gfRVCGiED7USPwhKpr4IEqMkmhsjKhRiwFNTFD8ADFQqIXKU6BSHhbUAC3BVhGK0Jbec87y496ZTufOMNPafpjM+ppkbvY6d6+9195nBhgESMcBgGElK2vbbVfT27lQGDQI5QgAonDJupOaHi5UDRKDUI4EgFurPjhqSFIbS1pNPh5hEAMOLqS1AMbdVVl+53AABkL40Yy8PrNZ2P9wcukoABhZ9uK2P0lSu8YyCi6/CL9C/99ACqEBONPKK0pyAFgrZG8UUgIg/ilok3bAiqJgyefNJGldHXVyq13jf9R8CM4AFc1ZUH24myS1NlHBjatJ8o9DXo7sWp/ASVVRGgPccncoNGMEAEMpeivRWqGExNWfd9Xvw5lsCkgRUlowxaQrBQAjSldubQ8qarRLkj2N7z+cCwDYRk3S6mmQKbyBkEJbwLmjrLLkNl/R3pPTUkkAv+354cdmAEJR6h3zCMA4oWPJVA4rmvfYJ78kVrR107MzMwHAURKAQjEtSc1vvTcQCU9uLYCJsyrKp2YB0ELIqO8tFYC/j9TvauwAoLynAQgOOzHJSlC0FVxJIEK4jbIrX6u7FK+NSJJd+9fcP85zOhl9SoUNdEkazolrSH7wrOIVm9sSBrf8Zv4k/+nYFDhYQk3S5Wo4MSILKbS1cArLKksmBxSNBvNHnUEGtQ3KaLG7J4MCAnNg4rTRpEc+atIk2UfRONg7F3DiKCicjCM0pGVnLmQkLxIAxj+w5kAXSbqu4Y1hNfllAWKyLLxAr9MlqbkonB8FIDv0yo6LCZMeB8ay49UR6K0tvx9HhV4+QkPSZY3HLwRyl29qJUmTLC99oMnmRYASgFAOADhFy79uiZyApzN9m1l1JW4bJSWzmqwtDUsxZXGN77DGL7WeAkhAORtJN8YYTeSMSfJkaNbmABMefOdgV6zDWpMPCeBdXrcB1724/aX7PiW1SSFP7dW1Hb560afs5n5HApjHSCqM1iR5be9b88cAQHkd6doUKIIOq0m2z4AEsMV7wmrXktTHPl442e9RBSw+nUKeAupZkuZE9WSvDS4w8u25r56a5nm4ZwBKYPSqK7Qm1boKO+y5r56eruC3mUuS1nZ8/0Lp8F7XjTgXCtanIkVvabR999w9wwEgHKfLq9mfAED1NUYAQgEVu5PlKVwaHbtXzxsTG+iUZxzX8x1HxB+YUE+23KhU/Zl5+L0FE+M57DrfXJfGn55COQoQb3bZBEm3JO3JzxZP8ZwuYN+o8o1jQ3A8RBx2YXVDj02k6NmNzxRlAIBS8VIgJhy/mQJWnr29O3rCCSFpAIydFZpdNCwwD2iFAnDxYP2uxs4+MzOI7d6aYYt7F2J/rI2OctjopIcVfSOoaBAOds711ow5B0R49aRF1tR7K2blBMaaJR0p0XOioe5gCwApaU2SvarUXzO2QYYXlcJl639N2KM8VfNEfiJF4+GmFq9QL431FK36sMkNzMyAon368UZwVGfDo1ZCmOyi2gkzQ7On+5cJ6cQ23OXD9fVHLwEyE7TouyclgiEcLKMmabhnS8ItyG3d/HyxHOhFaMrxDIrImhynIii6G3+/prIyJS37E727ocYFhDxE4/V8PwZyitiZreCYwlIjvb0r4VnswGDyxgsoM3+rHVB+k4O85oBoGfhlNqnEIyUwmPf+OHYPgENNgDRBmiBNkCZIE6QJ0gRpgjRBmiBNkCZIE6QJ/j8EHLKbPmAlgKvdQ3UXJy5LUJw/w6EiYJMElbtRmCEiEOsASDHmPF0OAXrYkOEJPbszpZ/w+wVrNFvz4P9NUNY0FG9QlxduA4WRK/Z1DOpPdvavHUsFJP4FL3YGkZfQA1cAAAAASUVORK5CYII=',
}


try:
    apply()
except Exception as _e:
    print('patch 361: %s' % _e)
