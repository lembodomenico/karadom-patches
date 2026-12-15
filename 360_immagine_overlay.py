# 360 - immagine overlay

A_CALDO = True
_VER = 3
_LARGO, _ALTO = 620, 456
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
        return str(Database.get_config('patch_360', '1')).strip() in ('0', 'no', 'off')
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


_APERTA = {'win': None}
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


class _Finestra(object):

    def __init__(self, parent, system):
        import json
        import os
        import tkinter as tk
        from moduli.database import Database
        from moduli.ui_scale import S
        self.parent, self.system = parent, system
        try:
            cfg = json.loads(Database.get_config('image_overlay_config', '') or '{}')
        except Exception:
            cfg = {}
        self.cfg = cfg
        try:
            self.quanto = max(20, min(100, int(round(float(cfg.get('size_frac', 1.0)) * 100))))
        except Exception:
            self.quanto = 100
        alto = parent.winfo_toplevel().winfo_screenheight()
        self.u = min(S(1000) / 1000.0, (alto - 110) / float(_ALTO))
        self.foto, self.zone, self.su, self.tira, self.letta = {}, [], None, False, (None, None)
        self.hc = hc = _contrasto()
        self.k = dict(_BLU)
        if hc is not None:
            f, t = hc.get('window_bg', '#000000'), hc.get('window_text', '#ffffff')
            b = hc.get('button_text', t)
            self.k = dict(fondo=f, carta=f, linea=t, testo=t, spento=t, binario=f, tit=b, oro=b, verde=b)
        w = self.win = tk.Toplevel(parent)
        w.withdraw()
        w.title(_lingua('Immagine Overlay', 'Image overlay'))
        try:
            if os.path.exists('img/icona.ico'):
                w.iconbitmap('img/icona.ico')
        except Exception:
            pass
        w.configure(bg=self.k['fondo'])
        w.resizable(False, False)
        self.cv = tk.Canvas(w, width=self.x(_LARGO), height=self.x(_ALTO), bg=self.k['fondo'], highlightthickness=0, bd=0)
        self.cv.pack()
        self.campo = tk.Entry(self.cv, font=self.car(15), bg=self.k['binario'], fg=self.k['testo'], insertbackground=self.k['testo'],
                              relief='flat', bd=0, highlightthickness=0, selectbackground='#1f6fe0' if hc is None else hc.get('highlight_bg', '#1aebff'),
                              selectforeground='#ffffff' if hc is None else hc.get('highlight_text', '#000000'))
        self.campo.insert(0, str(cfg.get('image_path', '') or ''))
        self.campo.xview_moveto(1.0)
        self.campo.bind('<KeyRelease>', lambda e: self.disegna())
        self.disegna()
        self.cv.bind('<Motion>', self.muovi)
        self.cv.bind('<Leave>', lambda e: self.passa(None))
        self.cv.bind('<ButtonPress-1>', self.giu)
        self.cv.bind('<B1-Motion>', self.trascina)
        self.cv.bind('<ButtonRelease-1>', self.lascia)
        w.bind('<Escape>', lambda e: w.destroy())
        w.bind('<Return>', lambda e: self.salva())
        self.centra()

    # ------------------------------------------------------------ disegno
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
        lato = X(min(h * .56, 20))
        largo = self.x(self.misura(testo, px)) if testo else 0
        ix = (im.width - lato - (largo + X(7) if testo else 0)) // 2
        im.alpha_composite(_glifo(glifo, lato, s), (max(0, ix), (im.height - lato) // 2))
        self.metti(x, y, im)
        if testo:
            self.cv.create_text(X(x) + ix + lato + X(7), X(y + h / 2.0), text=testo, fill=t, font=self.car(px), anchor='w')
        self.zone.append((x, y, x + w, y + h, nome, fai))

    def scheda(self, y, h, glifo, tinta, titolo):
        k, X, hc = self.k, self.x, self.hc is not None
        self.metti(14, y, _tondo(X(_LARGO - 28), X(h), X(11), k['fondo'] if hc else ('#141858', '#0f1247'), k['linea'], X(1.2)))
        self.metti(26, y + 9, _glifo(glifo, X(20), k['oro'] if hc else tinta))
        self.scritta(54, y + 19, titolo, k['testo'], 16)

    def casella(self, x, y, w, h, campo, px=10):
        """Il posto di un campo dove si scrive."""
        X = self.x
        self.metti(x, y, _tondo(X(w), X(h), X(7), self.k['binario'], self.k['linea'], X(1.2)))
        self.cv.create_window(X(x + px), X(y + 4), window=campo, anchor='nw', width=X(w - 2 * px), height=X(h - 8))

    def immagine(self):
        """L'immagine scelta, gia' piccola (si legge una volta sola); None se non si apre."""
        import os
        p = self.campo.get().strip().strip('"')
        if self.letta[0] != p:
            im = None
            try:
                if p and os.path.isfile(p):
                    from PIL import Image
                    with Image.open(p) as f:
                        f.draft('RGB', (1200, 1200))
                        im = f.convert('RGB').convert('RGBA')
                    im.thumbnail((900, 900), Image.LANCZOS)
            except Exception as e:
                print('[360] anteprima: %s' % e)
                im = None
            self.letta = (p, im)
        return self.letta[1]

    def anteprima(self, x, y, w, h):
        """Il monitor pubblico in piccolo, con l'immagine grande come si vedra'."""
        from PIL import Image
        X, k = self.x, self.k
        self.metti(x, y, _tondo(X(w), X(h), X(8), k['binario'], k['testo'] if self.hc is not None else '#5a6bd8', X(2)))
        b = X(5)
        W, H = X(w) - 2 * b, X(h) - 2 * b
        im = self.immagine()
        schermo = Image.new('RGBA', (W, H), (0, 0, 0, 255))
        if im is not None:
            q = self.quanto / 100.0
            # come sul monitor vero: al massimo riempie tutto (i bordi in piu' si tagliano), sotto ci sta intera
            r = max(W / im.width, H / im.height) if q >= .999 else min(W * q / im.width, H * q / im.height)
            p = im.resize((max(1, int(im.width * r)), max(1, int(im.height * r))), Image.BILINEAR if self.tira else Image.LANCZOS)
            schermo.paste(p, ((W - p.width) // 2, (H - p.height) // 2))
        else:
            g = _glifo('foto', X(54), k['spento'])
            schermo.alpha_composite(g, ((W - g.width) // 2, (H - g.height) // 2 - X(12)))
        from PIL import ImageTk
        f = self.foto[len(self.foto)] = ImageTk.PhotoImage(schermo, master=self.cv)
        self.cv.create_image(X(x) + b, X(y) + b, image=f, anchor='nw')
        if im is None:
            self.scritta(x + w / 2.0, y + h / 2.0 + 34, _lingua('Nessuna immagine', 'No image') if not self.letta[0] else _lingua('Immagine non trovata', 'Image not found'),
                         k['testo'], 13, 'center')

    def disegna(self):
        k, hc, cv, X = self.k, self.hc is not None, self.cv, self.x
        L = _LARGO
        cv.delete('all')
        self.foto.clear()
        self.zone = []
        if hc:
            cv.create_line(0, X(55), X(L), X(55), fill=k['testo'], width=X(2))
        else:
            self.metti(0, 0, _sfuma(X(L), X(54), '#1b2478', '#0f1450'))
            self.metti(0, 54, _sfuma(X(L), max(2, X(2)), '#00e5ff', '#7c4dff', True))
        im = _tondo(X(34), X(34), X(9), k['fondo'] if hc else ('#7b46e6', '#5a2bbd'), k['testo'] if hc else '#b794ff', X(1.5))
        im.alpha_composite(_glifo('foto', X(22), k['oro'] if hc else '#ffffff'), (X(6), X(6)))
        self.metti(14, 10, im)
        self.scritta(60, 18, _lingua('Immagine Overlay', 'Image overlay'), k['testo'], 18)
        self.scritta(60, 39, _lingua("L'immagine sul monitor pubblico fra un brano e l'altro", 'The picture on the public monitor between songs'), k['tit'], 13)

        y = 68
        self.scheda(y, 82, 'cartella', '#ffb340', _lingua('Immagine', 'Picture'))
        self.casella(26, y + 37, L - 52 - 122, 34, self.campo, 10)
        self.tasto(L - 26 - 114, y + 37, 114, 34, 'sfoglia', _lingua('Sfoglia', 'Browse'), 'cartella', '#38b6ff', self.sfoglia, False, 14)

        y += 90
        self.scheda(y, 236, 'schermo', '#c99bff', _lingua('Come si vede', 'How it looks'))
        self.anteprima(26, y + 38, 322, 184)
        a, b = 366, L - 34
        self.scritta(a, y + 50, _lingua('Dimensione', 'Size'), k['testo'], 15)
        self.scritta(b, y + 50, _lingua('Pieno', 'Full') if self.quanto >= 100 else '%d%%' % self.quanto, k['oro'] if hc else '#5fd0ff', 16, 'e')
        # cursore
        self.x0, self.x1, yc, r = a + 9, b - 9, y + 80, 9
        largo, f = self.x1 - self.x0, (self.quanto - 20) / 80.0
        hi = self.hc.get('highlight_bg', '#1aebff') if hc else '#38b6ff'
        self.metti(self.x0, yc - 4, _tondo(X(largo), X(8), X(4), k['binario'], k['linea'], X(1)))
        if f > .03:
            self.metti(self.x0, yc - 4, _tondo(X(largo * f), X(8), X(4), hi))
        self.metti(self.x0 + largo * f - r, yc - r, _tondo(X(2 * r), X(2 * r), X(r), k['testo'], hi, X(2.5)))
        self.zone.append((a - 4, yc - 15, b + 4, yc + 15, 'misura', lambda: None))
        for i, s in enumerate((_lingua('Al centro del monitor', 'Centred on the monitor'), _lingua('Sparisce quando parte un brano', 'Hidden when a song starts'),
                               _lingua('Riappare a fine brano', 'Back when the song ends'))):
            yy = y + 122 + i * 32
            self.metti(a, yy - 9, _glifo('ok', X(18), k['verde']))
            px = 13.0
            while px > 10 and self.misura(s, px) > b - a - 24:
                px -= .5
            self.scritta(a + 25, yy, s, k['testo'], px)

        y += 246
        self.tasto(L - 156, y + 2, 142, 40, 'salva', _lingua('Salva', 'Save'), 'ok', '#35e07a', self.salva, hc, 16)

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
        if z and z[4] == 'misura':
            self.tira = True
            self.trascina(e)

    def trascina(self, e):
        if self.tira:
            v = int(round(20 + 80 * max(0.0, min(1.0, (e.x / self.u - self.x0) / (self.x1 - self.x0)))))
            if v != self.quanto:
                self.quanto = v
                self.disegna()

    def lascia(self, e):
        if self.tira:
            self.tira = False
            self.disegna()
        else:
            self.clic(e)

    def sfoglia(self):
        import os
        from tkinter import filedialog
        ora = os.path.dirname(self.campo.get().strip())
        p = filedialog.askopenfilename(title=_lingua('Seleziona immagine', 'Choose a picture'), parent=self.win,
                                       initialdir=ora if os.path.isdir(ora) else None,
                                       filetypes=[(_lingua('Immagini', 'Pictures'), '*.png *.jpg *.jpeg *.gif *.bmp'), (_lingua('Tutti', 'All'), '*.*')])
        if p:
            self.campo.delete(0, 'end')
            self.campo.insert(0, p)
            self.campo.xview_moveto(1.0)

    def salva(self):
        import json
        from tkinter import messagebox
        from moduli.database import Database
        p = self.campo.get().strip().strip('"')
        if p and self.immagine() is None:
            messagebox.showwarning(_lingua('Attenzione', 'Warning'), _lingua("L'immagine non si apre.\n\nScegline un'altra con Sfoglia.", 'The picture cannot be opened.\n\nChoose another one with Browse.'), parent=self.win)
            return
        c = dict(self.cfg, enabled=True, image_path=p, size_frac=self.quanto / 100.0)
        Database.set_config('image_overlay_config', json.dumps(c))
        pub = getattr(self.system, 'monitor_pubblico', None)
        if not pub:
            self.win.destroy()
            return
        s = self.system
        if p and not pub.visible and (getattr(s, 'is_playing', False) or getattr(s, 'is_paused', False)):
            # monitor chiuso e brano in corso: l'immagine e' pronta e compare a fine brano
            pub._image_overlay_path, pub._image_overlay_size, pub.image_overlay_enabled = p, c['size_frac'], True
            pub.hide_image_overlay()
            self.win.destroy()
            return
        # vale anche col monitor chiuso: l'immagine si prepara li' e si vede appena lo si apre
        if p:
            pub.show_image_overlay(p, c['size_frac'])
        else:
            pub.close_image_overlay()
        self.win.destroy()


def open_image_overlay_config(parent, system):
    f = _APERTA['win']
    try:
        if f is not None and f.win.winfo_exists():
            f.win.deiconify()
            f.win.lift()
            f.win.focus_force()
            return
    except Exception:
        pass
    _APERTA['win'] = _Finestra(parent, system)


class _Porta(object):
    """KaraDom gia' aperto tiene la funzione vecchia: crede che la finestra ci sia e la porta davanti, e qui si apre la nuova."""

    def winfo_exists(self):
        return True

    def focus_force(self):
        pass

    def lift(self):
        import gc
        import tkinter as tk
        import moduli.system as ms
        s = None
        for o in gc.get_objects():
            if type(o) is ms.KaraokeMonitorSystem:
                s = o
        open_image_overlay_config(tk._default_root, s)


def apply():
    if _spenta() or not _versione_5312():
        return False
    import moduli.overlay_image as oi
    if getattr(oi, '_ver360', None) == _VER:
        return True
    oi.open_image_overlay_config, oi._overlay_image_window, oi._ver360 = open_image_overlay_config, _Porta(), _VER
    import moduli.karaoke_monitor as km
    f = getattr(km.MonitorPubblico.show_image_overlay, '_g360_prima', None)
    if f is not None:
        km.MonitorPubblico.show_image_overlay = f
    print('[360] immagine overlay')
    return True


def revert():
    pass


_GLIFI = {
    'foto': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABRCAAAAAAI1fzsAAADqUlEQVR42u2ZTYgURxTH/+9V9aCuJupZQQgiKuYSAoKsi+BNED9OIaKL5CCoaxKzXkREEQ+iIoI3v8GLnxk1R93cclq/ENzLorgSySUEZmVlu6qeh+nZne7p6enp6cpp36mH7v7/+lXVvHrvFaCw5OjopJOSzU2OHl0CBSgMvBFP9mYACuj/LMb6kLdGpvpBS0dXGA0/ZvS779ThHdaXPtgurdHLdcK+AHD0iib74NM+kcCvMeYAc4A5wBzAL0ByBLIe9gJLDAvV4anC0VQIcERw7GeIhHBzy6rVOx+zdBzHQkmJ/bSt/v5+ZzNTnoIAI7sQKGatcVJM+QAjf0ETAJCaPyFZWU+xORD8QZD61dSfcB4m+e/G3BJ99LKKFtPMIvnaA4CwSRpXtCFbpGDeOb0eFQJxBbt6WUXGtkmMrYyvrH9g/389/A9cJJZK+Gf/clLfHJuS7NIiIxaJ8O2rH9YObbBpAc0xah952TwIFQwVzsgQAPBlmW5zX0RMp9IIGfoHoBVrwmUJ2wQk27nyQqY+ASBuS8hjaKt/sLEZ9UZAR/2IMF0mwBkZat5Me/EBOfQBYlwpSECq/qFkMlCcgFz6EaHtPBjj2tXaSNH/OS2ZyfLBtg8pLQBn5Jf0ZIkYV1N9cFaqO77f+yI9qiKvfkRo9cGFchwA+h6lOojc+gCptHkI5QS05gCVVAIS+oejbCG3D6Gcqr/CCNIIiOv/mp2sthBcKKcbn8SoPGwlIPn9HTbjBCGUM7MuM1WqLQQ06//WOdmOE6ych6KmDKLye5KAuD6hG4KRCwiaX2HSSQJmB3M4X7FAjGuRiJXqwnjOwhQ8iBMw82cZzluMxAhPF3QgoDGYR/IXO02EUJ60+nC/mYBoMM/FB7MLwtMWgmomIHrsR+6mWiPG9QyCvjdLaAB+6q4cJMa1KGqEMtLXQrg7Q2gA9nZZb8Z8GFmUQrC9AZIEosQ8VKPoXRjQTJiWKsdT+AA/RPe4hzKfB2/oEAACs3WjU/Eqt6/3VoIID94ITL3qX4P4KhdXQq9ChAdv6lAAUe8hpfcqACHeg92wCJ4/YeujneOE95ytKTWyfcpDt6VeJmP44qp/n4GcHwAEPDEBsPPkAQDHJM7BHyCzkfA/9OwaHrDW5cpyAlAzptTjIdRiAMLmCrsym5luYxQ7vJ/h6PH6KZRzJSszA3A0ru9862Z+l27Ct72fBHo/y4TCwJiv09ixASgl6u2t2uKvKuWvn9eX9o0p+wUUnyDTlzGgXwAAAABJRU5ErkJggg==',
    'cartella': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABICAAAAAAsDK+/AAADKUlEQVR42rWYvWsUURTFz3tv1hAQVCxiYSMpRKImfmBnIyJWib2VRjDY2BjFNFY2/gWKqKCFWOWjs7ERPyoxWROwCAEhEtRKCRrnvXssdmZndrPOzs6+d6qFnbm/ueedd+cD0Dj17ItlZ/16OxUhQj8yuPmbRXozBqP6IUyTVv5b3lluXgFM9fonYusKO7Dk45192PScliRdZ5GkWH48Xt2mdZGiyxeSjLl5tapNyhoA2Frt+O/AMEQDEI0n139FtgqBJB2XO/9Zm3ENB8Vy6WQ1mwoBwJk1xnmbihWpHgEqwr4FimscxKe7Smyr9hIEIHpl5H8nONy+q5wBQDGrn7UUmPHj/dzGtgO6WAStcTa1ybKbvl/b1kM3ABBhaD61yRYrJu9A9wqAAdI0dZOLeb6thxIAaJ2lqYusvFO6ZwAQYd9CmQ4o/DvcYpIut1us2Ri/tV5mMkjtAFTLpZWT07x3f3/hSrmZi86A2NHWe0kJzM+V4kO+gZ3MLS2nCkdRZGudV6+XsVXYorAkoOKdpdmfUslPdgQYuGqAGMkUskzuG5HINoBSDgODlQCRTc7btds4APxpYVwbQJHnLp/YW9GkQUSAwaNGA/br6wd141p2stI7HtKj/lyHyQOUVi8YWycVlU6LRC4WTrXMIoNJbonHDpyzJ/OzSKIb0t9TYvsUppnOAQyPHVQG8Eo4rfMb7IJyXutDqaEMoJwZLzu9y2tL59oZG6FngGBVh3QIxMsM4MyEd4eMe6GzDI0GcGjpg845pH07JFhwOqhDnM9q8uhh7w6p5aXmQ1IYh+acSQHUE1C+HZJZpK5oHD1C492hReWagIkwDqWL7FSIDM1B0qqbI6P+M1RfVEwBv0M4NO9ME7AngEMyByYvgUCsIt8N6PoxYfP9oOa7fpIh+L+F5TPEgABR9UUlIQGNDIUDJBkKBmjMoZCAJEPBAGmGQgGaGQoGSDMUCtDMUCBAlqFQgGaGAgGyDIUB5DIUCJBlKAwgl6EggHyGwgByGQoCyGcI0PTfwKcsQ4DegOcHIqtmswwBuET6/HpA4dpQ67e3yTXxSJA/rw61LOw/IxJ/yJuTUD4AAAAASUVORK5CYII=',
    'schermo': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABZCAAAAADkhn6BAAAB2UlEQVR42u2Zv0odQRTGv3Pmmmxl0GjIPyNWpkkgjSK3ThGfINzCF7HyAexthQTiE6QIQmpRUlgYwdtcULlCEr02YXfvfBZLEtLswjqnkfOVs8P32zNn5swwIwA04sX7dy8fTiCVih/fP38aQCMAQJFtDJlcw40MWvkv7JHlOKZ0j+OS3FuAAor5PvOYPoKYsz8PhWb7zGminPuZBq73inTZ/U+heF5+lWeHD6pcGCji6pX2psz8oZjq6SphKK7K+WOKnb+cSz5hGQEKMR0hwC7BDnCAAxzgAAc4wAEOcIADHOAABzjAAQ5wwB0FjG39S/0Fw2tB4lJPaAngie5aXmxSdmXxWwYxG6Hfb/R4W0qzDMv2MXRmwNLmgaLkYEYRsDxiYeFfcLSEAAR0TxmL1I9EReRpFwEAAuZ2qtZkIknuzFX+gALdraPrlBFcH211qzokFSEiPJ3spJs+o7MxFPFfSwipp+gfx79rTCRxkcBdUdPAiNb3YKT1hqe3iUDj5NtHdV148WWk8Rb/v9JvWlL9lfoYpPbb9OGTplreOXv9s+2u28Fa81NzzjV0WqdoNjYuP4mzrecAcaBN0RN60P5covKxuXB+kPaHN5H7m8PajSgON+/VV7EbtdzvmjN/hUAAAAAASUVORK5CYII=',
    'ok': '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',
}


try:
    apply()
except Exception as _e:
    print('patch 360: %s' % _e)
