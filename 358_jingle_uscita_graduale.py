# 358 - jingle: uscita graduale

A_CALDO = True
_VER = 4
_PIL = {}
_ESCE = 3000     # millisecondi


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
        return str(Database.get_config('patch_358', '1')).strip() in ('0', 'no', 'off')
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


def _figli(w):
    for c in w.winfo_children():
        yield c
        for x in _figli(c):
            yield x


def stop_all_samples(self):
    """STOP: con Fade acceso la musica scende piano fino a zero, altrimenti si ferma subito."""
    for b in self.banks_data:
        if b['channel'].get_busy():
            if self.fade_master.get():
                b['channel'].fadeout(_ESCE)
            else:
                b['channel'].stop()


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


_TINTE = ('#e74c3c', '#3498db', '#2ecc71', '#f1c40f', '#9b59b6', '#e67e22', '#1abc9c', '#ff66cc', '#95a5a6', '#34495e')


def _luce(c):
    v = [x / 255.0 for x in _rgb(c)]
    v = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in v]
    return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]


def _testata(c):
    """Il colore pieno di sempre e, sopra, il numero nero o bianco: quello che si legge meglio."""
    if _luce(c) < .10:
        return c, '#ffffff'
    while (_luce(c) + .05) / .05 < 4.8:
        c = _misto(c, '#ffffff', .03)
    return c, '#000000'


class _Riquadro(object):
    """Un jingle: numero (suona), nome del file (sceglie), volume. I pezzi di prima restano sotto e tengono i valori."""

    def __init__(self, sam, i):
        import tkinter as tk
        self.sam, self.i, self.b, self.c = sam, i, sam.banks_data[i], _TINTE[i]
        self.su = self.giu = None
        self.foto, self.pronte = {}, {}
        dove = self.b['button'].master.master
        self.cv = tk.Canvas(dove.master, highlightthickness=0, bd=0, width=10, height=10)
        g = dove.grid_info()
        self.cv.grid(row=g['row'], column=g['column'], sticky='nsew', padx=g['padx'], pady=g['pady'])
        for ev, f in (('<Configure>', self.disegna), ('<Motion>', self.muovi), ('<Leave>', self.esce), ('<ButtonPress-1>', self.premi),
                      ('<B1-Motion>', self.tira), ('<ButtonRelease-1>', self.lascia)):
            self.cv.bind(ev, f)
        for n in ('label', 'vol_num'):
            w = self.b[n]

            def cambia(*a, _w=w, **k):
                r = type(_w).configure(_w, *a, **k)
                if a or k:
                    self.presto()
                return r
            w.config = w.configure = cambia
        self.b['button_tooltip'].attach(self.cv)

    def presto(self):
        if not getattr(self, 'att', False) and self.cv.winfo_exists():
            self.att = True
            self.cv.after_idle(self.disegna)

    def zona(self, e):
        if not (0 <= e.x < self.cv.winfo_width() and 0 <= e.y < self.cv.winfo_height()):
            return None
        return 'suona' if e.y < self.y1 else 'nome' if e.y < self.y2 else 'volume' if e.y > self.ys - self.p else None

    def muovi(self, e):
        z = self.zona(e)
        if z != self.su:
            self.su = z
            self.cv.configure(cursor='hand2' if z else '')
            self.disegna()

    def esce(self, e):
        if self.giu != 'volume':
            self.su = self.giu = None
            self.disegna()

    def premi(self, e):
        self.giu = self.zona(e)
        if self.giu == 'volume':
            self.tira(e)
        else:
            self.disegna()

    def tira(self, e):
        if self.giu == 'volume':
            self.b['volume_slider'].set(int(round(max(0.0, min(1.0, (e.x - self.x0) / float(self.x1 - self.x0))) * 100)))

    def lascia(self, e):
        g, self.giu = self.giu, None
        self.disegna()
        if g == self.zona(e):
            if g == 'suona':
                self.sam.play_bank(self.i)
            elif g == 'nome':
                self.sam.load_sample(self.i, self.b['label'])

    def _base(self, w, h, hc):
        """Fondo, testata e casella del nome: una volta sola per ogni aspetto."""
        from PIL import Image, ImageTk
        from moduli.ui_scale import S
        chi = (w, h, self.su, self.giu, str(hc))
        if chi in self.pronte:
            return self.pronte[chi]
        if len(self.pronte) > 12:
            self.pronte.clear()
        r, c = S(9), self.c
        if hc is not None:
            f, t, o = hc.get('window_bg', '#000000'), hc.get('window_text', '#ffffff'), hc.get('button_text', '#ffff00')
            hi = hc.get('highlight_bg', '#1aebff')
            im = _tondo(w, h, r, f, hi if self.su == 'suona' else o, S(3) if self.su == 'suona' else S(2))
            if self.giu == 'suona':
                im.paste(_tondo(w, h, r, hi).crop((0, 0, w, self.y1)), (0, 0))
            im.paste(Image.new('RGBA', (w - S(4), S(2)), _rgb(o) + (255,)), (S(2), self.y1 - S(1)))
            casella, filo = f, hi if self.su == 'nome' else t
        else:
            # il grigio scuro del 10 ha bisogno di un bordo piu' chiaro per vedersi
            bordo = c if _luce(c) > .12 else _misto(c, '#ffffff', .38)
            if self.su == 'suona':
                bordo = _misto(bordo, '#ffffff', .45)
            forte = _testata(c)[0]
            alto = _misto(forte, '#ffffff', .0 if self.giu == 'suona' or _luce(c) < .10 else .07)
            im = _tondo(w, h, r, (_misto('#0a0e24', c, .24), _misto('#0a0e24', c, .10)), bordo, S(2))
            im.paste(_tondo(w, h, r, (alto, forte), bordo, S(2)).crop((0, 0, w, self.y1)), (0, 0))
            im.paste(Image.new('RGBA', (w - S(4), S(1)), _rgb(bordo) + (255,)), (S(2), self.y1 - S(1)))
            casella, filo = _misto('#060819', c, .07), bordo if self.su == 'nome' else _misto('#0a0e24', bordo, .45)
        im.alpha_composite(_tondo(w - S(12), self.y2 - self.y1 - S(5), S(5), casella, filo, S(1)), (S(6), self.y1 + S(4)))
        f = self.pronte[chi] = ImageTk.PhotoImage(im, master=self.cv)
        return f

    def disegna(self, e=None):
        import os
        import tkinter.font as tkfont
        from PIL import ImageTk
        from moduli.ui_scale import S
        self.att = False
        cv = self.cv
        w, h = cv.winfo_width(), cv.winfo_height()
        if w < 30 or h < 40:
            return
        hc, si = _contrasto(), bool(self.b.get('file_path'))
        self.y1, self.y2 = int(h * .36), int(h * .60)
        self.ys, self.p, self.x0, self.x1 = int(h * .875), max(5, S(8)), S(14), w - S(14)
        chiaro = _misto(self.c, '#ffffff', .55)
        if hc is not None:
            t, nome, num, oro = [hc.get('window_text', '#ffffff')] * 3 + [hc.get('button_text', '#ffff00')]
            numero = hc.get('highlight_text', '#000000') if self.giu == 'suona' else oro
        else:
            t, nome, num, numero = '#ffffff', '#ffffff' if si else '#aab3d8', chiaro, _testata(self.c)[1]

        def car(px):
            return tkfont.Font(root=cv, family='Segoe UI Semibold', size=-max(9, int(px)))
        cv.delete('all')
        cv.configure(bg=cv.master.cget('bg'))
        cv.create_image(0, 0, image=self._base(w, h, hc), anchor='nw')
        self.f1, self.f2 = car(min(S(22), self.y1 * .62)), car(min(S(13), (self.y2 - self.y1) * .52))
        cv.create_text(w // 2, self.y1 // 2, text=str(self.i + 1), fill=numero, font=self.f1)
        s = os.path.splitext(os.path.basename(self.b['file_path']))[0] if si else _lingua('Nessun file', 'No file')
        if self.f2.measure(s) > w - S(26):
            while s and self.f2.measure(s + '…') > w - S(26):
                s = s[:-1]
            s = s.rstrip() + '…'
        cv.create_text(S(13), (self.y1 + self.y2) // 2 + S(1), text=s, fill=nome, font=self.f2, anchor='w')
        v = int(float(self.b['volume_slider'].get()))
        yv = (self.y2 + self.ys - self.p) // 2 + S(1)
        cv.create_text(self.x0, yv, text=_lingua('Volume', 'Volume'), fill=t, font=self.f2, anchor='w')
        cv.create_text(self.x1, yv, text=str(v), fill=num, font=self.f2, anchor='e')
        # cursore
        largo, a = self.x1 - self.x0, max(4, S(6))
        x = int(largo * v / 100.0)
        if hc is not None:
            via, pieno, filo, palla = hc.get('window_bg', '#000000'), hc.get('highlight_bg', '#1aebff'), t, t
        else:
            via, pieno, filo, palla = '#060819', self.c if _luce(self.c) > .12 else _misto(self.c, '#ffffff', .38), _misto('#0a0e24', chiaro, .45), '#ffffff'
        im = _tondo(largo + 2 * self.p, 2 * self.p, 1, '#000000')
        im.putalpha(0)
        im.alpha_composite(_tondo(largo, a, a / 2.0, via, filo, 1), (self.p, self.p - a // 2))
        if x > a:
            im.alpha_composite(_tondo(x, a, a / 2.0, pieno), (self.p, self.p - a // 2))
        d = 2 * self.p - 2
        im.alpha_composite(_tondo(d, d, d / 2.0, palla, pieno, max(1, S(2))), (self.p + x - d // 2, 1))
        self.foto = ImageTk.PhotoImage(im, master=cv)
        cv.create_image(self.x0 - self.p, self.ys - self.p, image=self.foto, anchor='nw')


def _riquadri(self):
    for q in getattr(self, '_g358_riq', ()):
        q.cv.destroy()
    self._g358_riq = [_Riquadro(self, i) for i in range(len(self.banks_data))]
    for ms in (800, 3000):
        self.frame.after(ms, lambda: [q.presto() for q in self._g358_riq])


class _Tasto(object):
    """Un bottone disegnato: fondo scuro, bordo luminoso, icona e scritta."""

    def __init__(self, dove, glifo, colore, fai, aiuto, riga, colonna, largo=1):
        import tkinter as tk
        from moduli.ui_scale import S
        self.glifo, self.colore, self.fai, self.testo, self.acceso = glifo, colore, fai, '', True
        self.su = self.giu = False
        self.cv = tk.Canvas(dove, highlightthickness=0, bd=0, width=10, height=10, cursor='hand2')
        self.grande = largo > 1
        self.cv.grid(row=riga, column=colonna, columnspan=largo, sticky='nsew', padx=S(2), pady=S(2))
        self.aiuto = aiuto(self.cv, text='')
        for ev, f in (('<Configure>', self.disegna), ('<Enter>', self.entra), ('<Leave>', self.esce),
                      ('<ButtonPress-1>', self.premi), ('<ButtonRelease-1>', self.lascia)):
            self.cv.bind(ev, f, add='+')

    def entra(self, e):
        self.su = True
        self.disegna()

    def esce(self, e):
        self.su = self.giu = False
        self.disegna()

    def premi(self, e):
        self.giu = True
        self.disegna()

    def lascia(self, e):
        si = self.giu and 0 <= e.x < self.cv.winfo_width() and 0 <= e.y < self.cv.winfo_height()
        self.giu = False
        self.disegna()
        if si:
            self.fai()

    def disegna(self, e=None):
        from PIL import ImageTk
        from moduli.ui_scale import S
        cv = self.cv
        w, h = cv.winfo_width(), cv.winfo_height()
        if w < 20 or h < 10:
            return
        hc, sotto = _contrasto(), cv.master.cget('bg')
        if hc is not None:
            f, t = hc.get('window_bg', '#000000'), hc.get('window_text', '#ffffff')
            segno = hc.get('button_text', t)
            if self.giu or (self.glifo == 'fade' and self.acceso):
                f, t = hc.get('highlight_bg', '#1aebff'), hc.get('highlight_text', '#000000')
                segno = t
            due, bordo, spesso = f, segno if not self.su else hc.get('highlight_bg', '#1aebff'), S(3) if self.su else S(2)
        else:
            c = self.colore if self.acceso else '#8f9bd0'
            q = .12 if self.giu else (.46 if self.su else .34)
            due = (_misto('#0a0e24', c, q), _misto('#0a0e24', c, q * .45))
            bordo, t, spesso = c, '#ffffff', S(2)
            segno = _misto(c, '#ffffff', .25)
        im = _tondo(w, h, S(8), due, bordo, spesso)
        import tkinter.font as tkfont
        if self.grande:
            # icona e scritta affiancate, al centro
            px, lato, vuoto = min(S(24), int(h * .5)), min(S(30), int(h * .6)), S(10)
        else:
            # icona sopra e scritta sotto
            px, lato, vuoto = min(S(14), int(h * .36)), min(S(20), int(h * .44)), S(1)
        px = max(9, px)
        car = tkfont.Font(root=cv, family='Segoe UI Semibold', size=-px)
        while px > 8 and car.measure(self.testo) > w - S(8) - (lato + vuoto if self.grande else 0):
            px -= 1
            car.configure(size=-px)
        g = _glifo(self.glifo, lato, segno)
        if self.grande:
            x = (w - lato - vuoto - car.measure(self.testo)) // 2
            y, tx, ty, anc = (h - lato) // 2, x + lato + vuoto, h // 2, 'w'
        else:
            alto = car.metrics('linespace')
            x, y = (w - lato) // 2, max(S(3), (h - lato - vuoto - alto) // 2)
            tx, ty, anc = w // 2, y + lato + vuoto + alto // 2, 'center'
        im.alpha_composite(g, (x, y))
        self.foto = ImageTk.PhotoImage(im, master=cv)
        cv.delete('all')
        cv.configure(bg=sotto)
        cv.create_image(0, 0, image=self.foto, anchor='nw')
        cv.create_text(tx, ty, text=self.testo, anchor=anc, fill=t, font=car)


def _bottone(self):
    """Stop grande sopra; sotto Fade e Ricarica, uguali e affiancati."""
    import tkinter as tk
    from moduli.ui_scale import S
    tutti = list(_figli(self.frame))
    stop = next(w for w in tutti if w.winfo_class() == 'Button' and str(w.cget('text')) == 'STOP')
    stop.configure(command=self.stop_all_samples)
    fila = stop.master
    vecchia = getattr(self, '_g358_posto', None)
    if vecchia is not None:
        vecchia.destroy()
    fila.pack_forget()
    posto = self._g358_posto = tk.Frame(fila.master, bg=fila.master.cget('bg'))
    posto.pack(fill='both', expand=True, padx=S(5), pady=S(3))
    for c in (0, 1):
        posto.grid_columnconfigure(c, weight=1, uniform='g358')
    posto.grid_rowconfigure(0, weight=11, uniform='g358')
    posto.grid_rowconfigure(1, weight=10, uniform='g358')
    aiuto = __import__(type(self).__module__, fromlist=['x'])._SamplerTooltip
    ferma = _Tasto(posto, 'stop', '#ff4d5e', lambda: self.stop_all_samples(), aiuto, 0, 0, 2)
    fade = _Tasto(posto, 'fade', '#35e07a', lambda: self.fade_master.set(not self.fade_master.get()), aiuto, 1, 0)
    ric = _Tasto(posto, 'giro', '#38b6ff', lambda: self.ricarica_banks(), aiuto, 1, 1)
    self._g358_tasti = (ferma, fade, ric)
    ferma.testo, ric.testo = 'Stop', _lingua('Ricarica', 'Reload')
    ferma.aiuto.update(_lingua('Ferma tutti i jingle', 'Stop all jingles'))
    ric.aiuto.update(_lingua('Rilegge dal disco i file dei jingle', 'Read the jingle files again from disk'))

    def colora():
        if not posto.winfo_exists():
            return
        posto.configure(bg=posto.master.cget('bg'))
        si = fade.acceso = bool(self.fade_master.get())
        fade.testo = 'Fade ON' if si else 'Fade OFF'
        fade.aiuto.update(_lingua('Stop abbassa piano i jingle in 3 secondi', 'Stop fades the jingles out over 3 seconds') if si else
                          _lingua('Stop ferma i jingle di colpo', 'Stop cuts the jingles at once'))
        for b in self._g358_tasti:
            b.disegna()
    self._g358_colora = colora
    if not getattr(self, '_g358_segue', False):
        self._g358_segue = True
        if getattr(self, '_g358', None) is None:       # la prima versione seguiva gia' la scelta
            self.fade_master.trace_add('write', lambda *a: self._g358_colora())
    colora()
    # dopo che gli altri hanno dato i loro colori
    posto.after(3000, colora)


_GLIFI = {
    'stop': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABICAAAAABwhuybAAAAm0lEQVR42u3YsRGCUBCE4b17rwAzUyuC2C7sxhEaoQsaYQaJgVsDC3DGe+FuAd9s/MOAflqCfy+WqQcMXgem96oOjDzOyChxHhyBjntkD8XOrjxvcCRntKutF1oWAu1tkWe+FNFmDkGCBAkSJEiQIEGCBAkSJEiQoF9QoxJB39CAIjafGXkoOJf1HpYNNozyaJfGmsS6oTpa5cMPbxbu4z5sRdcAAAAASUVORK5CYII=',
    'fade': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAAAuCAAAAACuKwDcAAACoUlEQVR42q3UyU8UQRgF8Fc11bixxJNHGTEhEo1E44KamBAQATFqjAfjX+AZuXjTm1cv3v0HQEwMiQmbxng3GoNCjID7woHZuqqeh5oZhplq0k3b5+5fv/f114XsdOnNeSikvuZpuNb7HyRqaub70kvvqGm4nl7q+UtNw1x66ewaDQ3z/SklhXNOyl1ILZ1x7fLppZ4/ThpA4L1DKJkRsaTTVcmXyRkylnTyd7Qksfv+9MN9yMSTfjnpYkM7idY5ku/3x5ROOKlQL0m0zLGoS1yIKx3/WZFUvROS1Fxojyv9cNJgjSTRMs+Q1JZh/EzHytJQVarksaRlyA9xM3V/p6axVansWMvHRZok7bq/UdOw6KSKE3IMN7Q1STId/UpNY4vDCCDRMsuQVnMUO3DdOCnbKImMyjRIR7446RKa0Dzr8oxCQeGatobaI4mN7d8krTppBK01DqBwNfRKArj1YMjT7vAqNQ3Dm1Ou153y5ANccdLHbO2mSTSNk7zrkbpWqGlJmloHCHC55KQDG5mkaJpkqWQLvol3LVPTGkMb1jiAapSkaJpkSJLeb3domZrcnMdlGinRUHOxLEkRPGGJJK1/Czo/M6QJ6xxAYdht5mIHMmUnJCMSARl0fqIlx6BE/TuGClVJiGCi4jBqMw/O5Fdue065AIMFGoZc6kBGjbte0RAkkG3znq4KA3kaai61Y2LDiYIgBSL+KoWBHA013z6t9toCclSE1J+joSEN40Bb/dt9OVoazZQQFHpXjSVTQ1Jinjo9JLFzatN8tglJ7Jqqz7MdSGLP89rvvl1Ionna4zC50zrnc5jYaXvpdRJCAntf+Z1kkJBtryMcJtzoeyz6HSuTQMQp7X/ACplsSM+U92yhfJFwRsGjdePppWey/wBsewEVBnL8NQAAAABJRU5ErkJggg==',
    'giro': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABHCAAAAACB0F5OAAAE+ElEQVR42u1YTWxVRRT+5qc0LbzQhtAqtW6ARIwgxUaoKYk2JSqJLAATMeJGgxhocOHCLkjjCtiw7kZi0iYYVBLDAkoq0SgWMbSElIAQ8hKMsbzS2MZG4N2Z+Vzcn3ffffe9chV3fJub3DvzzXfPOXPmnBFIgVDOAU3rNqxd/WTzkjrh3Zst3Lo6cfl3ANqyfLCCE9JSpNBIC6x+tbezLfHhzyujpy8BysWppPMnVfIooGHXyAOStMY6R5LOWWMcSV7sawFUaZpEz/Hxs/tlBY0Ecgeuk/T8iXE445G8c7gdUNHwfSTJUw0VcuT7t0hTyRLAGvLuQC4QJbHOOc+aIg+XyxHY+CNpLGvAeeSN7b4ojUMsknS2kJAz4JXTOGuMMcZYl6A6thQa0Bhynv+ujOepUToTN4mNz479rjW81gkNjSH6RNQRjzYbv2w3KjSjhVLA34XC3APW5VpalmrAhkaWMM98/94XOi0IJbbOh+ykceTc2f6epxcFq7S+1HdymmQk2JAHUF9SVOLZUoxGWUue39MWhKdSQdwse3uEdDYyHz+BHE4QCdGYj3gMeaYXgNRKivC70grAphO+Wt+GPIgkkUJvyOMsJ7cBQonKLSiBV8ZIG3lvz2CCSGO39d9Y8uhiSIVUSAXVH9nAOU7TJRR1+18NZ3eUdkAKlMDmfMkrESLZdZd435gib3dAC9SCRtuFkMm5JJHEmjxJXl0FjQWgkDtXoUmU8krL3hfd+cE5ZWuyCAUos+TUZierjJBlj+pqAnztyrd26T+cUA7Supo80i7veUIA0pt4rYEC/xYSO6eqZJdMPApdjp4P89+IvmGxiiKZgUdY9RxV1ejKBFPlPYtZFFHZMZFK5YkL2ZwmVs3Q2Qo4zndmdX/HWNpBNd6NjDElHZ5flphEzE5kclqtHSSROcqFqJySNR4f4zH+d4hHF6sy0+vqiqQT65sr9vPdK2El/vDoHk8rXcc6smrqnE/PeTOrRDam79IPmAf8vFZxk4L76TW+db+qTMlK1+PRHFTV7GDFpFWZYinxSyY42um6MtqoylE+tTOj+3V5IN47NFfnAE6dm14gIP1qilUUWfdVRWn2kPWdKDeokz+8Ma8tYGsbWtnch93y4mChpDthG4/ncgtbWWPlBEnm15Q0RbvLhUwXViwQQ0Kj4zaLxtznpTpR1Wse890QqmZhu2M27BO6I/mBHk4zbDcNi/0Kqor3lcTio2Ff49l3IvWhjMEP6AVMlhx7GZBp/ZEAtk3G1uxNKPI4jIPxTownNgFQWoV5WEilJYDe04w1dvnGKE9HRBL90Uq0jhzZtSyQocIGcMWe835/GdpgS9JrHodQj4/Ke1YWTvZ1tQY2WNTe0z8yx1gb7nF+a4knCEijh3drmLc+azSR6/2eeq5Q+Kso6puWtzYi1meDVv/25s/aoFKRhkbntfgFgjNeLO3ZeOdvHEfbyyLX/+a5If9moekY6bmF7iKsoflUle+AgnUkizwE7Qfb9hsJqso07JE/dSFxOBxh0VjPubW+3YRCbuBujYsWZwyZ36uQjLKGUyTJfZH9FdB+5E6tG6SbHy9Ny9Fy/9nx4z3xzKKAlr5fguXjd1ok6X377uK0bCUC/5flQyEt8MLrveuaE6P/GB89cz15yxZWI0I5StjkpjIA2tZveHZlS1NDHb352ambk+NXZgChUpPeP9UX3A/QThWOAAAAAElFTkSuQmCC',
}


def apply():
    if _spenta() or not _versione_5312():
        return False
    import moduli.sampler as sm
    C = sm.SamplerFrame
    if getattr(C, '_ver358', None) == _VER:
        return True
    C.stop_all_samples = stop_all_samples
    if '_o358_crea' not in C.__dict__:
        C._o358_crea = C.create_widgets

    def create_widgets(self):
        self._o358_crea()
        try:
            _bottone(self)
            _riquadri(self)
        except Exception as e:
            print('[358] %s' % e)
    C.create_widgets, C._ver358 = create_widgets, _VER

    def subito():
        import gc
        for o in gc.get_objects():
            if type(o) is C and getattr(o, 'banks_data', None):
                try:
                    _bottone(o)
                    _riquadri(o)
                    print('[358] tre bottoni dei jingle')
                except Exception as e:
                    print('[358] %s' % e)
    import threading
    import tkinter as tk
    r = getattr(tk, '_default_root', None)
    if r is not None:
        if threading.current_thread() is threading.main_thread():
            subito()
        else:
            r.after(0, subito)
    print('[358] jingle: uscita graduale')
    return True


def revert():
    pass


try:
    apply()
except Exception as _e:
    print('patch 358: %s' % _e)
