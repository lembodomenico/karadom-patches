# 355 - mixer dei MIDI

_VER = 1
_LARGO, _ALTO = 580, 668                 # misure di base, poi in scala con lo schermo
_TESTA, _MAESTRO, _SUONI, _NOMI, _RIGA = 52, 58, 46, 26, 29.5
_COL = {'num': (16, 30), 'ico': (54, 24), 'nome': (88, 152), 'vol': (246, 36), 'cur': (292, 166), 'out': (470, 52), 'muto': (532, 32)}
_GEN = (150, 330, 22)                    # cursore generale: dove comincia, quanto e' lungo, pomello

_FAM = (('piano', '#4cc9ff'), ('campana', '#ffd24a'), ('tasti', '#c99bff'), ('chitarra', '#ffa351'), ('basso', '#ff7d7d'),
        ('violino', '#ff9fd0'), ('violino', '#f58bff'), ('tromba', '#ffcb3d'), ('sax', '#ffb35c'), ('vento', '#7df0d2'),
        ('onda', '#6ee7ff'), ('onde', '#9db4ff'), ('stella', '#d7a6ff'), ('mondo', '#8fe388'), ('tamburo', '#ff9a76'),
        ('lampo', '#e3e36a'))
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
        return str(Database.get_config('patch_355', '1')).strip() in ('0', 'no', 'off')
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


class _Posto(object):
    """Un pezzo del mixer visto da fuori come un widget nel suo posto (per menu e suggerimenti)."""

    def __init__(self, vero, dove):
        self.__dict__['_vero'], self.__dict__['_dove'] = vero, dove

    def __getattr__(self, n):
        return getattr(self._vero, n)

    def winfo_rootx(self):
        return int(self._dove()[0])

    def winfo_rooty(self):
        return int(self._dove()[1])

    def winfo_height(self):
        return int(self._dove()[2])


class _Mixer(object):

    def __init__(self, pan):
        import tkinter as tk
        self.ver = _VER
        self.pan = pan
        self.cv = tk.Canvas(pan.parent_frame, highlightthickness=0, bd=0, takefocus=0)
        self.cv._custom_context_menu = True
        self.misura = None
        self.foto = {}                    # immagini tenute vive
        self.fatto = {}                   # quel che c'e' gia' disegnato
        self.luce = [0.0] * 16
        self.giro = None
        self.conta = 0
        self.preso = None
        self.sopra = None
        self.tt = None
        self.veri = {}
        for i, ch in enumerate(pan.channels):
            self._spia(ch, i)
            ch['name_label'] = _Posto(getattr(ch['name_label'], '_vero', ch['name_label']), lambda c=i: self._sotto_nome(c))
        for ev, f in (('<ButtonPress-1>', self._giu), ('<B1-Motion>', self._tira), ('<ButtonRelease-1>', self._su),
                      ('<Motion>', self._muovi), ('<Leave>', self._esce)):
            self.cv.bind(ev, f)

    # ------------------------------------------------------------ misure
    def _prendi_misure(self):
        from moduli.ui_scale import S
        r = self.pan.parent_frame
        y = S(80)
        try:
            ib = self.pan.system.monitor.info_bar
            y = ib.winfo_rooty() - r.winfo_rooty() + ib.winfo_height()
        except Exception:
            pass
        u = S(1000) / 1000.0
        libero = r.winfo_height() - y - S(165)
        if 200 < libero < _ALTO * u:
            u = max(u * 0.72, libero / float(_ALTO))
        return y, u

    def _x(self, v):
        return int(round(v * self.u))

    def _car(self, px):
        return ('Segoe UI Semibold', -max(9, int(round(px * self.u))))

    def _riga_y(self, i):
        return _TESTA + _MAESTRO + _SUONI + _NOMI + i * _RIGA

    def _sotto_nome(self, i):
        return (self.cv.winfo_rootx() + self._x(_COL['nome'][0] - 4), self.cv.winfo_rooty() + self._x(self._riga_y(i)), self._x(_RIGA))

    # ------------------------------------------------------------ disegno
    def _img(self, chiave, fai):
        im = self.foto.get(chiave)
        if im is None:
            from PIL import ImageTk
            im = self.foto[chiave] = ImageTk.PhotoImage(fai(), master=self.cv)
        return im

    def _colori(self):
        self.hc = hc = _contrasto()
        if hc is None:
            self.k = dict(_BLU)
        else:
            f, t = hc.get('window_bg', '#000000'), hc.get('window_text', '#ffffff')
            b = hc.get('button_text', t)
            self.k = {'fondo': f, 'bordo': t, 'carta': f, 'riga': (f, f), 'linea': t, 'testo': t, 'spento': t, 'binario': f, 'tit': b,
                      'oro': b, 'verde': hc.get('highlight_bg', '#1aebff')}
        self.scelto = (hc or {}).get('highlight_bg', '#1aebff')
        self.su_scelto = (hc or {}).get('highlight_text', '#000000')

    def _fondo(self):
        """Tutto quello che non cambia mai, in una foto sola."""
        from PIL import Image, ImageDraw
        k, X, hc = self.k, self._x, self.hc is not None
        w, h = X(_LARGO), X(_ALTO)
        im = (Image.new('RGB', (w, h), k['fondo']) if hc else _sfuma(w, h, '#0c1140', k['fondo'])).convert('RGBA')
        d = ImageDraw.Draw(im)

        def carta(x, y, l, a, riempi, bordo=None):
            im.alpha_composite(_tondo(X(l), X(a), X(9), riempi, bordo), (X(x), X(y)))
        if hc:
            d.rectangle((0, 0, w - 1, h - 1), outline=k['bordo'], width=max(2, X(1)))
        else:
            im.paste(_sfuma(w, X(_TESTA - 6), '#1b2478', '#0f1450'), (0, 0))
            im.paste(_sfuma(w, max(2, X(2)), '#00e5ff', '#7c4dff', True), (0, X(_TESTA - 6)))
            d.rectangle((0, 0, w - 1, h - 1), outline=k['bordo'], width=max(1, X(1)))
        im.alpha_composite(_tondo(X(32), X(32), X(9), k['fondo'] if hc else ('#1578e0', '#1a4fd0'), k['bordo'] if hc else '#38b6ff', X(1.5)), (X(12), X(7)))
        im.alpha_composite(_glifo('mixer', X(20), k['oro'] if hc else '#ffffff'), (X(18), X(13)))
        y = _TESTA
        carta(8, y, _LARGO - 16, _MAESTRO - 8, k['carta'] if hc else ('#2a2557', '#1a1b52'), k['bordo'] if hc else '#7a6a3a')
        im.alpha_composite(_glifo('volume', X(22), k['oro']), (X(20), X(y + 14)))
        y += _MAESTRO
        carta(8, y, _LARGO - 16, _SUONI - 6, k['carta'], k['linea'])
        im.alpha_composite(_glifo('tasti', X(20), k['tit']), (X(20), X(y + 10)))
        for i in range(16):
            a = self._riga_y(i)
            carta(8, a + 1, _LARGO - 16, _RIGA - 2, k['riga'][i % 2])
            if hc and i:
                d.line((X(12), X(a), w - X(12), X(a)), fill=_misto(k['fondo'], k['testo'], 0.45), width=1)
        return im.convert('RGB')

    def _rifai(self):
        k, X, cv = self.k, self._x, self.cv
        cv.delete('all')
        self.foto.clear()
        self.fatto.clear()
        cv.configure(width=X(_LARGO), height=X(_ALTO), bg=k['fondo'])
        cv.create_image(0, 0, image=self._img('fondo', self._fondo), anchor='nw')

        def t(x, y, s, c, px, anc='w', tag=()):
            cv.create_text(X(x), X(y), text=s, fill=c, font=self._car(px), anchor=anc, tags=tag)
        t(54, 23, _lingua('MIXER MIDI', 'MIDI MIXER'), k['testo'], 19)
        t(50, _TESTA + 25, _lingua('GENERALE', 'MASTER'), k['oro'], 15)
        t(_LARGO - 22, _TESTA + 25, '', k['oro'], 20, 'e', 'mpct')
        t(50, _TESTA + _MAESTRO + 20, '', k['testo'], 14, 'w', 'suoni')
        y = self._riga_y(0) - _NOMI / 2.0
        for s, n, anc in (('#', 'num', 'center'), (_lingua('Strumento', 'Instrument'), 'nome', 'w'), ('Vol', 'vol', 'center'),
                          (_lingua('Volume del canale', 'Channel volume'), 'cur', 'center'), (_lingua('Uscita', 'Output'), 'out', 'center'),
                          (_lingua('Muto', 'Mute'), 'muto', 'center')):
            x, l = _COL[n]
            t(x if anc == 'w' else x + l / 2.0, y, s, k['spento'], 12.5, anc)
        for i in range(16):
            y = self._riga_y(i) + _RIGA / 2.0
            cv.create_image(X(_COL['num'][0]), X(y), anchor='w', tags='n%d' % i)
            t(_COL['num'][0] + 15, y, str(i + 1), k['testo'], 13, 'center', 'nt%d' % i)
            cv.create_image(X(_COL['ico'][0]), X(y), anchor='w', tags='i%d' % i)
            t(_COL['nome'][0], y - 0.5, '', k['testo'], 14, 'w', 'nm%d' % i)
            cv.create_image(X(sum(_COL['nome']) - 16), X(y), anchor='w', image=self._img('giu', lambda: _glifo('giu', X(11), k['tit'])))
            t(_COL['vol'][0] + 18, y, '', k['testo'], 14, 'center', 'v%d' % i)
            cv.create_image(X(_COL['cur'][0]), X(y), anchor='w', tags='c%d' % i)
            cv.create_rectangle(-9, -9, -9, -9, width=0, fill=k['verde'], tags='l%d' % i)
            cv.create_image(X(_COL['out'][0]), X(y), anchor='w', tags='o%d' % i)
            t(_COL['out'][0] + 26, y, '', k['testo'], 13, 'center', 'ot%d' % i)
            cv.create_image(X(_COL['muto'][0]), X(y), anchor='w', tags='m%d' % i)
        cv.create_image(X(_GEN[0]), X(_TESTA + 25), anchor='w', tags='mc')
        self._tasti_testa()

    def _cursore(self, largo, alto, spesso, v, due):
        """Binario, parte piena sfumata e pomello."""
        from PIL import Image
        X, k, hc = self._x, self.k, self.hc is not None
        w, h, s = X(largo), X(alto), max(4, X(spesso))
        pezzi = self.foto.get(('cur', largo, due))
        if pezzi is None:
            vuoto = Image.new('RGBA', (w, h), (0, 0, 0, 0))
            vuoto.alpha_composite(_tondo(w, s, s, k['binario'], k['linea'], 1), (0, (h - s) // 2))
            pieno = Image.new('RGBA', (w, h), (0, 0, 0, 0))
            pieno.alpha_composite(_tondo(w, s, s, due, piano=True), (0, (h - s) // 2))
            p = X(alto - 2)
            pomo = _tondo(p, p, p, k['testo'] if hc else ('#ffffff', '#c9d4ff'), k['fondo'] if hc else due[1], max(1.5, X(2.4)))
            pezzi = self.foto[('cur', largo, due)] = (vuoto, pieno, pomo)
        vuoto, pieno, pomo = pezzi
        x = int(round((w - pomo.width) * v / 127.0))
        im = vuoto.copy()
        if v > 0:
            parte = pieno.crop((0, 0, x + pomo.width // 2, h))
            im.paste(parte, (0, 0), parte)
        im.alpha_composite(pomo, (x, (h - pomo.height) // 2))
        return im

    def _metti_foto(self, tag, im):
        from PIL import ImageTk
        nuova = self.foto[('viva', tag)] = ImageTk.PhotoImage(im, master=self.cv)
        self.cv.itemconfigure(tag, image=nuova)

    def _cambia(self, chi, valore):
        if self.fatto.get(chi) == valore:
            return False
        self.fatto[chi] = valore
        return True

    def _misuratore(self, car):
        f = self.foto.get(('car', car))
        if f is None:
            from tkinter import font as tf
            f = self.foto[('car', car)] = tf.Font(root=self.cv, font=car)
        return f

    def _taglia(self, s, largo, car):
        """Accorcia il nome che non ci sta."""
        f = self._misuratore(car)
        if f.measure(s) <= largo:
            return s
        while s and f.measure(s + '…') > largo:
            s = s[:-1]
        return s.rstrip() + '…'

    def _riga(self, i):
        ch, cv, k, X, hc = self.pan.channels[i], self.cv, self.k, self._x, self.hc is not None
        nome = str(ch['name_var'].get() or '---')
        prog = max(0, min(127, int(ch.get('program') or 0)))
        vivo, muto = i in self.pan.channel_has_notes, bool(ch['muted'])
        vol, usc = int(ch['vol_var'].get()), str(ch['out_label'].cget('text'))
        acceso = vivo and not muto
        if nome == '---':
            f, col = 'nota', k['spento']
        else:
            f, col = _FAM[14 if i == 9 else prog // 8]
            if f == 'chitarra' and prog > 25:
                f = 'elettrica'
            elif f == 'violino' and prog in (52, 53, 54):
                f = 'voce'
        col = k['oro'] if hc else (col if acceso else k['spento'])
        if self._cambia(('nome', i), (nome, f, col, acceso, muto)):
            cv.itemconfigure('nm%d' % i, text=self._taglia('—' if nome == '---' else nome, X(_COL['nome'][1] - 26), self._car(14)),
                             fill=k['testo'] if acceso else k['spento'])
            cv.itemconfigure('i%d' % i, image=self._img(('ico', f, col), lambda: self._tessera(f, col)))
            cv.itemconfigure('m%d' % i, image=self._img(('muto', muto), lambda: self._muto(muto)))
        if self._cambia(('num', i), (acceso, self.luce[i] > 0.35)):
            self._numero(i, acceso)
        if self._cambia(('vol', i), (vol, acceso)):
            cv.itemconfigure('v%d' % i, text=str(vol), fill=k['testo'] if acceso else k['spento'])
            if hc:
                due = (self.scelto, self.scelto) if acceso else (k['testo'], k['testo'])
            else:
                due = ('#1a6bff', '#19e0ff') if acceso else ('#46508f', '#7f8bc9')
            self._metti_foto('c%d' % i, self._cursore(_COL['cur'][1], 18, 7, vol, due))
        if self._cambia(('out', i), (usc, acceso)):
            try:
                n = int(usc.strip('% '))
            except Exception:
                n = 0
            tipo = 'zero' if n == 0 else ('fermo' if not acceso else ('basso' if n < 50 else 'su'))
            cv.itemconfigure('o%d' % i, image=self._img(('out', tipo), lambda: self._pastiglia(tipo)))
            cv.itemconfigure('ot%d' % i, text=usc, fill=k['testo'] if hc or tipo in ('basso', 'su') else k['spento'])

    def _tessera(self, f, col):
        X, k = self._x, self.k
        l = X(_COL['ico'][1])
        im = _tondo(l, l, X(7), _misto(k['carta'], col, 0.22) if self.hc is None else k['fondo'])
        g = _glifo(f, l * 0.74, col)
        im.alpha_composite(g, ((l - g.width) // 2, (l - g.height) // 2))
        return im

    def _numero(self, i, acceso):
        X, k, cv, hc = self._x, self.k, self.cv, self.hc is not None
        tipo = 'lampo' if self.luce[i] > 0.35 else ('vivo' if acceso else 'fermo')

        def fai():
            w, h = X(30), X(22)
            if tipo == 'lampo':
                return _tondo(w, h, X(7), self.scelto if hc else (k['verde'], '#12c85a'))
            return _tondo(w, h, X(7), k['binario'], k['verde'] if tipo == 'vivo' else k['linea'], X(1.3))
        cv.itemconfigure('n%d' % i, image=self._img(('num', tipo), fai))
        su = self.su_scelto if hc else '#00210d'
        cv.itemconfigure('nt%d' % i, fill=su if tipo == 'lampo' else (k['verde'] if tipo == 'vivo' else k['spento']))

    def _pastiglia(self, tipo):
        X, k = self._x, self.k
        w, h = X(_COL['out'][1]), X(21)
        if self.hc is not None:
            return _tondo(w, h, X(10), k['fondo'], k['testo'], X(1.3))
        due, b = {'su': (('#0d56c9', '#0a3f9e'), '#38b6ff'), 'basso': (('#8a4b00', '#6b3900'), '#ffa62b')}.get(tipo, ('#0a0d3a', '#3a458f'))
        return _tondo(w, h, X(10), due, b, X(1.3))

    def _muto(self, si):
        X, k = self._x, self.k
        w, h = X(_COL['muto'][1]), X(22)
        if self.hc is not None:
            im = _tondo(w, h, X(7), self.scelto if si else k['fondo'], k['testo'], X(1.3))
            g = _glifo('zitto' if si else 'volume', X(14), self.su_scelto if si else k['oro'])
        else:
            im = _tondo(w, h, X(7), ('#e0263f', '#b80f28') if si else ('#2a3384', '#1d2468'), '#ff9aa6' if si else '#4756b3', X(1.2))
            g = _glifo('zitto' if si else 'volume', X(14), '#ffffff' if si else '#c9d4ff')
        im.alpha_composite(g, ((w - g.width) // 2, (h - g.height) // 2))
        return im

    # ------------------------------------------------------------ tasti in alto
    def _tasti_veri(self):
        """I tasti che il mixer ha in questo momento (carica suoni, expander)."""
        try:
            return [w for w in self.pan.sf_label.master.winfo_children() if w.winfo_class() == 'Button' and w.winfo_manager()]
        except Exception:
            return []

    def _bottone(self, tag, x2, y, testo, glifo, due, bordo):
        """Tasto arrotondato allineato a destra in x2; restituisce dove comincia."""
        X, cv, k, hc = self._x, self.cv, self.k, self.hc is not None
        car, ic, h = self._car(13), X(16), X(28)
        w = ic + X(16) + (self._misuratore(car).measure(testo) + X(15) if testo else 0)

        def fai():
            im = _tondo(w, h, X(8), k['fondo'] if hc else due, k['testo'] if hc else bordo, X(1.4))
            g = _glifo(glifo, ic, k['oro'] if hc else '#ffffff')
            im.alpha_composite(g, (X(12) if testo else (w - g.width) // 2, (h - g.height) // 2))
            return im
        x = X(x2) - w
        cv.create_image(x, X(y), anchor='w', image=self._img(('bot', tag), fai), tags=('testa', tag))
        if testo:
            cv.create_text(x + X(19) + ic, X(y), text=testo, font=car, anchor='w', fill=k['oro'] if hc else '#ffffff', tags=('testa', tag))
        return x / self.u

    def _tasti_testa(self):
        cv, k = self.cv, self.k
        cv.delete('testa')
        for c in [c for c in self.foto if c[0] == 'bot']:
            self.foto.pop(c)
        x = self._bottone('chiudi', _LARGO - 12, 23, '', 'x', ('#e0263f', '#b80f28'), '#ff9aa6')
        if self.pan.export_mode:
            x = self._bottone('procedi', x - 8, 23, _lingua('Procedi', 'Proceed'), 'avanti', ('#0f7a35', '#0b6b2d'), '#4be37f')
        cv.create_text(self._x(x - 14), self._x(23), text=self.fatto.get('bpm') or '', font=self._car(16), fill=k['oro'], anchor='e',
                       tags=('testa', 'bpm'))
        self._metronomo()
        x, self.veri = _LARGO - 14, {}
        for n, w in enumerate(self._tasti_veri()):
            sf = 'SF2' in str(w.cget('text')).upper()
            self.veri['vero%d' % n] = w
            x = self._bottone('vero%d' % n, x, _TESTA + _MAESTRO + 20, _lingua('Carica SF2', 'Load SF2') if sf else 'Expander',
                              'cartella' if sf else 'regola', ('#0f7a35', '#0b6b2d') if sf else ('#7b46e6', '#5a2bbd'),
                              '#4be37f' if sf else '#b794ff') - 6
        self.suoni_fine = x
        self.fatto.pop('suoni', None)

    def _metronomo(self):
        cv = self.cv
        cv.delete('metro')
        b = cv.bbox('bpm')
        if b and self.fatto.get('bpm'):
            cv.create_image(b[0] - self._x(6), self._x(23), anchor='e', tags=('testa', 'metro'),
                            image=self._img('metro', lambda: _glifo('metronomo', self._x(18), self.k['oro'])))

    def _testata(self):
        p, cv, k = self.pan, self.cv, self.k
        if self._cambia('modo', (bool(p.export_mode), tuple(str(w) for w in self._tasti_veri()))):
            self._tasti_testa()
        try:
            b = str(p.bpm_label.cget('text')).replace('♩', '').strip()
        except Exception:
            b = ''
        if self._cambia('bpm', '' if b.startswith('--') else b):
            cv.itemconfigure('bpm', text=self.fatto['bpm'])
            self._metronomo()
        s, c = str(p.sf_label.cget('text')), str(p.sf_label.cget('fg')).lower()
        if self._cambia('suoni', (s, c)):
            col = {'#00ff00': '#8dffb0', '#c77dff': '#dcb8ff', 'red': '#ff9aa6'}.get(c, c if c.startswith('#') else k['testo'])
            cv.itemconfigure('suoni', text=self._taglia(s, self._x(self.suoni_fine - 58), self._car(14)), fill=col if self.hc is None else k['testo'])
        m = int(p.master_var.get())
        if self._cambia('mast', m):
            due = ('#ff9d00', '#ffe45c') if self.hc is None else (self.scelto, self.scelto)
            self._metti_foto('mc', self._cursore(_GEN[1], 24, 10, m, due))
            cv.itemconfigure('mpct', text=str(p.master_label.cget('text')))

    def aggiorna(self):
        self._testata()
        for i in range(min(16, len(self.pan.channels))):
            self._riga(i)

    # ------------------------------------------------------------ spie
    def _spia(self, ch, i):
        w = ch['num_label']
        vera = getattr(w, '_g355_vera', None) or w.configure
        w._g355_vera = vera

        def configure(cnf=None, **k):
            if k.get('bg') == '#00ff00':
                self.luce[i] = 1.0
            return vera(cnf, **k)
        w.configure = w.config = configure

    def _luci(self):
        X, cv = self._x, self.cv
        x, l = _COL['cur']
        for i, v in enumerate(self.luce):
            if v <= 0 and not self.fatto.get(('luce', i)):
                continue
            ch = self.pan.channels[i]
            v = self.luce[i] = 0.0 if ch['muted'] or v < 0.06 else v * 0.80
            acceso = i in self.pan.channel_has_notes and not ch['muted']
            if self._cambia(('num', i), (acceso, v > 0.35)):
                self._numero(i, acceso)
            lungo = X(l * v * int(ch['vol_var'].get()) / 127.0)
            if self._cambia(('luce', i), lungo):
                y = X(self._riga_y(i) + _RIGA - 4)
                cv.coords('l%d' % i, *((X(x), y, X(x) + lungo, y + max(2, X(2))) if lungo else (-9, -9, -9, -9)))

    def _batti(self):
        self.giro = None
        try:
            if not self.pan.visible or getattr(self.pan, '_g355', None) is not self:
                return
            self._luci()
            self.conta += 1
            if self.conta % 4 == 0:
                self.aggiorna()
        except Exception as e:
            print('[355] %s' % e)
        self.giro = self.cv.after(45, self._batti)

    # ------------------------------------------------------------ mostra e nascondi
    def prepara(self):
        y, u = self._prendi_misure()
        self._colori()
        m = (u, str(sorted(self.k.items())), self.hc is None, _lingua('it', 'en'))
        if m != self.misura:
            self.u, self.misura = u, m
            self._rifai()
        self.aggiorna()
        return y

    def mostra(self):
        import tkinter as tk
        y = self.prepara()
        self.cv.place(x=0, y=y, width=self._x(_LARGO), height=self._x(_ALTO))
        tk.Misc.lift(self.cv)
        self.pan.visible = True
        if self.giro is None:
            self.giro = self.cv.after(45, self._batti)

    def nascondi(self):
        self._esce()
        self.preso = None
        self.cv.place_forget()
        self.pan.visible = False

    # ------------------------------------------------------------ mouse
    def _dove(self, e):
        """Che cosa c'e' sotto il mouse: (nome, canale)."""
        for i in self.cv.find_overlapping(e.x, e.y, e.x, e.y):
            for t in self.cv.gettags(i):
                if t in ('chiudi', 'procedi') or t.startswith('vero'):
                    return t, None
        x, y = e.x / self.u, e.y / self.u
        if _TESTA <= y < _TESTA + _MAESTRO - 8 and _GEN[0] - 6 <= x <= _GEN[0] + _GEN[1] + 6:
            return 'generale', None
        i = int((y - self._riga_y(0)) // _RIGA)
        if 0 <= i < len(self.pan.channels):
            for n, a, b in (('nome', _COL['ico'][0], sum(_COL['nome'])), ('cur', _COL['cur'][0], sum(_COL['cur'])),
                            ('muto', _COL['muto'][0], sum(_COL['muto']))):
                if a - 5 <= x <= b + 5:
                    return n, i
        return None, None

    def _giu(self, e):
        n, i = self._dove(e)
        self._via_tt()
        self.preso = (n, i, 0) if n else None
        if n in ('cur', 'generale'):
            x0, l, p = _GEN if n == 'generale' else _COL['cur'] + (16,)
            ora = int((self.pan.master_var if n == 'generale' else self.pan.channels[i]['vol_var']).get())
            scarto = e.x / self.u - (x0 + p / 2.0 + (l - p) * ora / 127.0)
            if abs(scarto) <= p / 2.0 + 2:
                self.preso = (n, i, scarto)          # preso il pomello: non salta
            else:
                self._tira(e)
        return 'break'

    def _tira(self, e):
        if not self.preso or self.preso[0] not in ('cur', 'generale'):
            return 'break'
        n, i, scarto = self.preso
        x0, l, p = _GEN if n == 'generale' else _COL['cur'] + (16,)
        v = int(round(max(0, min(127, (e.x / self.u - scarto - x0 - p / 2.0) / (l - p) * 127.0))))
        if n == 'generale':
            if v != int(self.pan.master_var.get()):
                self.pan.master_var.set(v)
                self.pan._on_master_change(v)
                self._testata()
        elif v != int(self.pan.channels[i]['vol_var'].get()):
            self.pan.channels[i]['vol_var'].set(v)
            self.pan._on_volume_change(i, v)
            self._riga(i)
        return 'break'

    def _su(self, e):
        p, self.preso = self.preso, None
        if not p or p[0] in ('cur', 'generale') or self._dove(e) != p[:2]:
            return 'break'
        n, i = p[:2]
        if n == 'muto':
            self.pan._toggle_mute(i)
            self._riga(i)
        elif n == 'nome':
            self.pan._open_instrument_menu(i)
            self._riga(i)
        elif n == 'chiudi':
            self.pan._on_close_button()
        elif n == 'procedi':
            self.pan._on_export_proceed()
        elif n in self.veri:
            self.veri[n].invoke()
            self.aggiorna()
        return 'break'

    def _muovi(self, e):
        n, i = self._dove(e)
        if (n, i) == self.sopra:
            return
        self.sopra = (n, i)
        self.cv.configure(cursor='hand2' if n else '')
        self._via_tt()
        if n is None:
            return
        s = {'generale': ('Volume generale dei MIDI', 'MIDI master volume'), 'cur': ('Volume di questo canale', 'Volume of this channel'),
             'nome': ('Scegli lo strumento di questo canale', 'Choose the instrument of this channel'),
             'muto': ('Muto: spegne e riaccende questo canale', 'Mute: turns this channel off and on'),
             'chiudi': ('Chiudi il mixer (F4)', 'Close the mixer (F4)'),
             'procedi': ("Conferma i volumi e prosegui con l'MP3", 'Confirm the volumes and go on with the MP3')}.get(n)
        try:
            if s is None:
                s = ('Scegli con quali suoni suonano i MIDI', 'Choose the sounds MIDI songs play with')
                if 'SF2' in str(self.veri[n].cget('text')).upper():
                    s = ('Carica un altro banco di suoni', 'Load another sound bank')
            from moduli.libreria_widgets import ToolTip
            dove = (e.x_root - 10, e.y_root + 2, 1)
            self.tt = ToolTip.__new__(ToolTip)
            self.tt.widget, self.tt.text = _Posto(self.cv, lambda: dove), _lingua(*s)
            self.tt.tip_window = self.tt._after_id = None
            self.tt._schedule_tip()
        except Exception as ex:
            print('[355] suggerimento: %s' % ex)

    def _via_tt(self):
        tt, self.tt = self.tt, None
        if tt is not None:
            try:
                tt._cancel_schedule()
                tt.hide_tip()
            except Exception:
                pass

    def _esce(self, e=None):
        self.sopra = None
        self._via_tt()


def _vesti(pan):
    """Il mixer nuovo per questo pannello (uno solo, rifatto se la patch cambia)."""
    m = getattr(pan, '_g355', None)
    if m is not None and m.ver == _VER:
        return m
    pan._g355 = n = _Mixer(pan)
    if m is not None:
        m.cv.destroy()
    return n


def _toggle(self):
    m = _vesti(self)
    if self.visible:
        m.nascondi()
        self.mixer_frame.place_forget()
        return
    self._update_soundfont_display()
    try:
        m.mostra()
    except Exception as e:
        print('[355] mixer: %s' % e)
        self._g355_prima_toggle()


def _menu(self, parent):
    import tkinter as tk
    from moduli.ui_scale import S
    hc = _contrasto()
    c = ('#11144d', '#ffffff', '#0a53b8', '#ffffff') if hc is None else (
        hc.get('window_bg', '#000000'), hc.get('window_text', '#ffffff'), hc.get('highlight_bg', '#1aebff'), hc.get('highlight_text', '#000000'))
    return tk.Menu(parent, tearoff=0, bg=c[0], fg=c[1], activebackground=c[2], activeforeground=c[3], bd=0,
                   font=('Segoe UI', -max(12, S(15))))


def _presto(pan):
    """A mixer chiuso prepara il disegno, cosi' il primo F4 e' immediato."""
    def ora():
        try:
            if not pan.visible:
                _vesti(pan).prepara()
        except Exception as e:
            print('[355] %s' % e)
    try:
        pan.mixer_frame.after(700, ora)
    except Exception:
        pass


def apply():
    if _spenta() or not _versione_5312():
        return False
    try:
        import moduli.mixer as MX
        P = MX.MIDIMixerPanel
    except Exception as e:
        print('[355] %s' % e)
        return False
    if getattr(P, '_ver355', None) == _VER:
        return True
    if not hasattr(P, '_g355_prima_toggle'):
        P._g355_prima_toggle = P.toggle
        P._g355_prima_init = P.__init__
    prima = P._g355_prima_init

    def __init__(self, *a, **k):
        prima(self, *a, **k)
        _presto(self)
    P.__init__ = __init__
    P.toggle = _toggle
    P._dark_menu = _menu
    P._ver355 = _VER
    pan = P.get_instance()
    if pan is not None:
        def ora():
            if not pan.visible:
                _presto(pan)
                return
            try:
                _vesti(pan).mostra()
                pan.mixer_frame.place_forget()
            except Exception as e:
                print('[355] %s' % e)
        pan.mixer_frame.after(0, ora)
    print('[355] mixer dei MIDI')
    return True


def revert():
    pass


_GLIFI = {
    'piano': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABICAAAAABwhuybAAACWklEQVR42u2Yv2sUQRTHv+/N3nHRM2kElSs8YmzORiKKhXaCBAIBJWBjYWstCoK9pAiIKCKSxsb/Io2SShAURAUlymmCv4hgLre7857F7dzO7d4J3qYR9jW7vO/MZ9482JkvSzC2duXCzATGjd9vnjxWFjBmn2vBWJ0GE2ZXJy0Rxg9V0z77AVNvNSpaUahPA3NtMQ5QMEzcfGce7CcCoP3swC7Vex8hEAClfdSpoXgorQc1AErhpTYLALDcOS3ck4U3L0aUrM1y/0QqtBctKQBjj60oAagl/dG1DUf/4ZXdfeYt+9MTOmv9t+TpGl03riK/9TQRphX5AlddRXszILEqAKDi9xfWOtAIwYpDY5eiBJWgElSCSlAJKkH/KWi0Y9N/ATE21RkMka9xfzbjC6XCd5vFZkGKR1SxAkCs4btqUuEeUuEhTN4lq4ruTDsk4+pW4nq3b/nrMC5/c3Z4yQkGp1RURTdyIBAOzy1rrNfnjw72i3Fo7obGujzf6gt/A8EACxpqK7dvA7Q01AX4Yx1oiFm3VVsHMGU4ygiBTgGoGxPmZw1z/WIFgLV5O20tALFUfmslqASVoN0HufOIOUUyEwBizt4/rInAgxkf1BHpjw8RAuh6GXfioQsglDCT8UA0U03XN1EDhOaWyZLYNkFoNCvWzySEbrVXhb8NDQIgkmEtrQBxTJkMlD4FH4+AAFRzcyoj25o/54Xfm8YZ4cwl3zMAw296GjYUyks48Fnjoj+iIn25BzhnNZIiGIn013HA4Px60YpenYQBDA7efr0zPmX7xc1JGPwBy72NjqsfHSkAAAAASUVORK5CYII=',
    'campana': 'iVBORw0KGgoAAAANSUhEUgAAAEIAAABICAAAAABnpHxSAAADvUlEQVR42qWXT2xUVRTGv3PulP6ddsRhKMVWMGA0pEJqkT/+KVETDYls1MCGJWFh4kpW1q0L3cmGLcQ0kbDBxAY2Llh0obHpwoWJJkWLCQhDxRBj++49n4vOTN9Mp+W9O9/y5r3f+8655757jqCNxHlg6OXjh/ZXhrqx8uivXxfmfnoEFAKRSeKAgQ9mltikpZn3BwAnWQgOqEwvkqT3wUjSgvckuThdAVwWQveFu6T31uzCvCfvXuh+IkMUU/NkEthGISHnp6BbBqPAZ4GJcRNZwjAN6FaEvqu0wC0UjFf7NmcoSre2sNAwcqu0GUOkOMdVPlGrnCuKtC8HdyMLgVzlDde2QAq4mI1ArvIiCu3q4TQTZlTC0xvrQ3X4QQhZESE8GFbdYOJKdhNkwiutNhyOmGcOeXulhaGYZT4EZ5uLw2EieyLq6Zio2aiTzqshl0zPN1UVBu/R8rkw3huENFwopiom+VyIVd6ovw1A8A5zxgEY3025CHJUNC9C5ZiEOkK443lIXoRgf5lSQyj2FJkfweLe2uuAYBS5UwEYRiGNutgJ5kcQO1OlNYgoDaYQ2+IQ21KIQhyikEK4OIR2Hkh3CtEbh+htIIj+OEQ/2HBRyl/fgKCUcvFUnItSw4XJ9jgXT4utIQS95UhEL6SGKEcGsn1HA7G7hzEu2DPSQOxDiDERsK+GAA4gUgdqm2o4FJNNQHAQBijE+sdjEeN9JlAIXhihRh1U7n4RAoXi9bhsAgGvQaEwvBkXByB4CwYISvfz3qfr9+r9IYg6HCtbrAsrH4dT4FTMJVK/St4DgJ4/GBipwN97oHJi1DTWhdrYCVGei7nJ1m+0c8TkirED2coR99V4fBwArKssyyVKBwjKsoROPKy1flWyEwBZ1W8ldIIIMivP/LArca3j0dp+tZ6pjYsMXdVJ4PBSJ5tanYKoDX/8dkXSP+ZSEQIsN39PSwCw8ljTefj7+y9+cwK15ubAhTOXgwvu8y97/Hoz8t8nn/pCcB990+VTz/6zCjUA0trj7HpMC/bnUHqtuGTB7N+R1klI1xOYksM1JvT8TtGlIiLaJbhOz4TXUWh6VDYd/I/Sk57XhgBXKDhgYGZt5dWsLZXDZSak5y9n+gGg78Of6cmEX7clSPvB+8fngkNwuD1/G89O7EVwCG7x8HLmH5zipYdMyPqwFQKZ8OFB5DhPDpN3mAQy+CTxgQwJ70zm6y0dxm6S5oORFryRN8fydqcOODu/XsfzZyP6WxUUTl5aqHpfXbh0soDNx6b/Ab+HlQIjH7iTAAAAAElFTkSuQmCC',
    'tasti': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABICAAAAABwhuybAAABr0lEQVR42u2YP07DMBSHf89OBpa2EULqCL0BJ+AQXIFjsDF2R+wgroMYOlQCITaWhlKGSEnqH4PT/MXpkA5I+C1RPsefHUdxXh4URjfLlAMiXd6MoIDZMwfH8wwYL5iaYRqTcjHW15dZKCCKELSDvRyAiM6mubycQWFoGLxJGgLgxggBoRq1h+bGCBy81iUTApT1+ZdtHj9NWO+ya3LxqimwfPVtac7OUqy+e3jVZEUIxc4z7N5/KAIHr3cpRCRoD92nQyevdxn+xOBFXuRFXuRFXuRFXvQHRd3k1SIXryJonibpFmp3EQGDNOnjjhlRJw9ai8gugRat7xNNF29lcDSMo+IOVDh/X8VrQ5JmHa/e56ESNwcEUUxDsikCgKNocvpJY/h5OomOqhF/56UoaC+hShJsWSbA2rCXuxYb3EqZ8YYi3O7hThHAMuMtEuA93L9rXuRF/1wUlNtw7fMgXejiJSxEWe2HnMi60MVLaEVy3NjgxvILdHEL0SiyFLMt6iYN6OJVkeVQZR99cpFrtPdgaZaa+rkAeXB7sNLYwYp1WsWPZjrSAxYoe727+lA/JuNQCOm8Gj8AAAAASUVORK5CYII=',
    'chitarra': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABECAAAAAAHRCzgAAAEX0lEQVR42qWXS2hcZRTH/9/33UmTkhCjqVRJUpsGGkYj7SJIqQupLQiudCE+cFPB4qIt7lz4oBTEB+1KEvMwbV2YRdOCCipaWrUgJCSbLFLMwxLbaFNtq4RUne/xdzH33rnzuJl7Z2YTcpn7m/853zn/cz6g9o9QOENDkuRafZxBWtYNEgojgZ56QEJimDnWDRISI9SsGyQURn2O1VprfadmPaN+XEG2RU0c4T45qDMAYNX1bySB/2rUM+bHpXm1p57zOuXHZXi1Bw3K8zxVJ+eXHVC16zkdxrXUXR8nF3C2w6udc8bXY+rU82nIWdxeHyeIKy1HCCn8qhUIOYYLD6XgiKA8lCcBIVvPhue1mIIjFAC0bH2wTQCQUoruxTxIp9KjgPaXxmZW/l67eeX8kR5ASTSfpSYN57cl5giJjpOrBb+5O74LQgHD1Jo/dyXnAIf+II22zjlnjSb/PSbhSYwzHafhNKldQZEz5Nf3wJONc792pohr01dFGJJ0OU62wUNvT5o8j0d8PfzkeCmjJCCTcw5X4pA5noCSiTlSdK2ZIC6ntdY2/Id7UtSzwkA4aEzRHxpejAtMlGRZAGyfb/GfW3VjYiaXfSbr/Ned7J9WtqoUX/XBQJDhZ1sAYNOxQJPmhzFeVniqnEVz366dDzTtpvL1nHsRHoDcO/p4XpPAE8JW7dB9Y9eKCsfd2pJvXOlhKq/J8c69EBt36FM/5A/JBCemeSoQ7OG1fLiONls53flvKtt+8mU4SlGUgNngt4m5/OuCsqWyIg8APNM/vsMxWYUQsclW5sD5ZlPhMB5lWCRZOAmAwq3FoaCw925h9aqW7FttccmWonO1Eoc0nAA8z/ME3vTXF8PJ2EOT4kJ09Som5QuyIVKQ78cUpFD2lVETN3itujExncs+G7YI0T8T0yKi5bqzoQZrSzWVNO2leDc6FEmQJUt9MWoj1Hw81kbkpDOF359drpz3wNgG4u1ot47omW3t/T2epDndpGIb7Y3wResubwX6Ykk5znds4NdfhAuu4RAymRiSM45TnRv5/nwhvZaDkBk88lsZyWmSH23ecH78FTknzQGoiiTqz/dWmUOmOJ2DkBk8vFJEcu72W32A2ni5dyUJHYTKIFtEspwCqo6z9dIj/riMZHjZq769LpfUsuYQZAbZlcJzw3MJxuL3tKXlMgSZwc65sAU136u+T8upUsPLmFeHHeXSqij440wCC95f2qZkjiNovBgqdVzvSLCBNC2VxkZqDn1ZSLZx3yXaZN6t4I+WEbrh84muHNv+sa7cZCNe5xYahUiyxJyIs+wgzhcS7URSti6XZylqtt8m3K0U9tG4OI7ln10i4bKncLRshS0MA7M/+bLn4e2y8RHkxz6X5pKocMRVEOU0bz+d7rKpcGCB1EWqrCZ/7E17aVVo+2CNpMnXlLOG5MpRmf6yqYDu41eicc28fl+KJb+wWghp0bjnyce679+M9ZsLP12YdPBMcin/A1Br95eAyHsEAAAAAElFTkSuQmCC',
    'elettrica': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABECAAAAAAHRCzgAAAD1klEQVR42qXXu29cRRQG8G8eu2CiQHiIBirAr7VjFBBVoKIiEFv8BSAKijTEGIgiFCnQ8IoiUJCjPMCxEweMRAlESaChoqJBSNAgEz/Iw4rJEq93Z858FPfu9b0Yrffeu812P33nzJk7M0DxnzKYpidJsl7OOU5haUgZnGrnKQMpjZNssTSkNE7RsTSkDE7HjjjnnLtZOM/puK52t1UhR4XPXnEVABCzcEETaBbM83lcl+d8b5n1morr8pzvQ9VYa01J588+mOJ5ziR1XemHLeO08ywMlHGmkzwLg2WcmcRZrBXuj9aYSepaqpXL03aWh8s4Z5O6lneWcc4lef4q7miN2cS5OpLf0cZoAAqYTeq69nhuRxsAMFB6x/kNZ1deRxvg4bHRh6ANdtNL5FzP62gDPPLxKrl6AMZgrEkhPW88kc+JmL9J78n3YSz2NCjCG0/mchLGBTK0+AFsBc/WyZWn8jjaAI9+cov0gSQZHD+EqeCZtXoeRxvgsWP1hCHJWHp6d/eONkDvsXpUFFPSRzAG0OUYko5HEM1mt0V9mi0qK6lumb7JfyJGZJPU4jvdfMm0Afonb8dpZOMITX7Bc2jLHmkD9B+/3e6N57ffpa8IcXFhfItFS5i4N8Kf7qj+sEnyfLkjpA0wkGIo4eftWm37/j9SCK63U2kGGDzRSK2USPitD1XcdTkreX7VqdkagyfX0nMjpHCxtlkSN9Jx1Q40MnPj+SuD+x/Jc66jsy87xcJveibo29KlRAriRlQn6Epm9CTM9Si8Se+4OIQqei62L5yOX3Yex+zciexF1eINesfFYVRx58UoUxC3s2Mg3PSSWeLGc6hYTNA7LsWSkPT8Yov98R5DukeB61lJ9XwdhEFaw50DwR71mVUTru9BxeJ1ehcd8JP0dDy/9YbdNdXIzlFaqmGOwiBuWG21Xw1Qm7yVooTN51GxGKd3/OMSPbsLFJ0YR1bSey2S9jM6yRikNaRMtyfqu8uMD1NKaL6AisX+NRFP0nG228uZNsCDB+fbqYTNvaha/EjPOJDO8UzBjtd+Tya8NQqciD6Tjudy3RaVBba9uiJxJjd6NHKCtGrKIN/jSWE83qYhefk4ns1/fdV2+0KQeLfE/9Ia7L5DG4OOiY2HavFAgFJ3L4XMF0GaRQIBFm9lIjnOFLvgK3XPcipSkOZAoUCAxcFUJMfpoi8Ope69mkQqEQiweDuJ5Hmm8BMISt13LcR3PlnvLxwIsDgUR3KcKh4IUOr+60HKBwIsDtOVDwRo9cAqXfDB95YKBBi8RJLch3IOoPHi5V8ujOVw/gVed84pxKO1twAAAABJRU5ErkJggg==',
    'basso': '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',
    'violino': 'iVBORw0KGgoAAAANSUhEUgAAACsAAABICAAAAABKVlPoAAAD6klEQVR42sWWXWgcVRTH/+fc2V2TmJhYY7WR2OxuaRG/wY8EhVapCoLgB1ihtD5XfRC/EH0Q8cUnH6t9KIIg+FGxggptrA+WEtQKFklpcYvEIpSkrdAk3ezOPX8fdieZO9nZ5s3zNMz85t5zz/n/zwyQDsWdRxaNJGmXDo5BkRsq1XNciVPDIrlshL1cWkaX+CaicNdUEFW6lUe2GcxlAUiXZ12yX32c/4MVVQnKlNx39Fm2aQYnnuG64hj7VSW54e5yycd0ksmkb+ceRDjMmOm4fObL3UNBpg49b9Q4iWKWNZL8+7UC3ErO4yfI+MBqlubjmJy6JYEj7Kiz2eDXHViStCYvbGvBDk/TYsa5LNnkwgQcVP3tnzClmI76871fbTBVFD/usSt1z8Xr9xFqz98Vuyu2N4off8y09DLXognhK9CHt6xJP04e3KJPwNYkMis9qvdC1sQS9+lowDI/YVSigYB1RmZtl7CDUSGlIOCitg7aqeLRitax2Xl56+YyBHADnXNOwvMpFIGhwaGhdcMvNi2rINbQjH2btbMbUUz2+TErojg+DZLetxeuTSS79Zw0H5BGzsn+G28bgXetA9nBowsEpPDsA0yXwhS16WkA/U9OMVk5dE9ybfz2oasARAq499vZWdxsRRz4yO8BoA6ARIq3O/qh/b7tQLTse4lwIBeO+R6KwUAfnTfriHrWSu1Fk5bOfCO+sxaxf0kYzCj5Pk/kONxGE5b8Ex1dR5mfoYUs5vM0v1hfNX9783TeU8qwKmOdfSfsH0l2XM53e866HltDo6sOX2Beff/QYFgXsLdL315K9U0L2NlFD35xHAVpOc4Bu5re8lh6nt8KuMgBQPkjWj5KejbeXQ9Ado+Mb+sz6Tp8KDg/+csZIdC2UDfYHDAXxRB16DSmUluJYywXowhd/gpSdyNxUTazf5+5JATUbvrcUTK/LZm4+tTZtsizKDRUjFh0qys650ruDmSM4nUxa5kxb95778vZWb2os1l9VZPfpGx2/+jpkBVUwdb6YUWIaT2WZTeKB4R9IxnZ4hjuCVVjnB2EQFFphjONs9fp8d+C8wqu3QCBYDSydA6eh+bU9kmQhOkoBIJK6D+RD6Hy6V/OgqJV1alqWAbvjvykqguvS9iPsjWsYZWwCP7V1hD6jM20vX4Yq5bL5RPpyd3gO3AARK+ZTsO0er1er6eL0+B30vKyojITwNlocGogMY7Dpmk2fer7YCn/ec/JwZW+OKz7gmk69QGIyQ+idAsV2FUjGaebaOZjkr8+gtC5ouh/4efVC1+efM4hGVHLbzgPuX/7xKbre9v7+YVzJ48e+h1wiQb+A/X84Q4InPi/AAAAAElFTkSuQmCC',
    'voce': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABICAAAAABwhuybAAAENElEQVR42p2YXWhcRRTHz5k7+WgbSBPjB60Rv1qCIlhQsJX69eCLoqC+WZUKQmkoCtqCNfjetCgK9kGLphbELxQsGNASqW1IqyJUSPChqA82fpEsbdrudmfm/H3Yze69uzP3zmae7/3f3//MnDPnXKaIpdgR3b71ntvWDfRSZXF+dubEr0RahDpbCdHwK9NlpNbF46PXEiXciQwT3fTOeQDOOgEAcdYB+O+NG4lUJzpqTwkwNZHlJdYCpdd7KYnW4f5JwGRU6loG+Plu0tHx2YIrHpm6VHl7NJPqmYBBYFlgbwwTJ0xM9GFYSSxejXPHxCpXyeC5IndMfVuYVIGSs5VN+aeAk+QYvujmIiWLX3pyT2ZCu1HB0WIlg7E8c4qHl5xU8VVXkZK4petZ5QAdhAGqEUwGb4Z3TtH6JREApphJpDQUBNK0p/5eBJPBzpwc+0ns8mNFTFZOhJ1tbL4TwVTeEHS2HTaFXsDk8EJQ6GD6lSImi/eD1qZSRIVMDqeDZXEOLv1oPpPgXEhozTlIyxbnMl0KCa1daBEqYHIhoYHFVqF8pqDQVaU2oVymkDXu+iMb7HwmwZ+h3b9lUTx3R4jJ4VSgOOoZD1CYyeJQ4FzvzxzHQiaH5/017ZG8wtrOJLh8s7fIrvtHXEjIx2RlyhcgTd+EjAWYjDf5Ne0NG/MyOVkY9AVoqzOSK9TKZDDeXvyVGvgdDgUrzVR1rnRd23XEmj7LDZCHqYKX2y9ITTvTAZIIpgkc04rbAnRnxUrzcoCVIiaizb3EbamxerYZIBcXp1q/2mrsUNOYwdH773jpkuQxdRMTt7ciCT3d1KniMBHRizmhr+LLVYp9tWPDhUYTbDBBSmu9UcIRlyu419PQcNJ1qvF5gwlSTJo2B0MlBvi230Ok6UDDmMEHpJhY0dd+a2It8O9u3R5nSujRRl/uGjpHMkDiREScNRbA3/vWe/YrUzssjjd0sgW12TRM7bg6O9TUk42VPXyNawTuACnLLEe22VQyWn1xoR+olP6a+2HmN6JEnK92jDU/7vCQ6tEtPM7h5MiqwYG1a7iWlOwvrve5VGrgEyLilvKO8a7lMGgd6D1ZDWauMcFHDz/5fVrHYP4xYsXMzDk9tabPs7ss2dg6weQw6cJ5UdNoa3G1zqYbNvcaRYxTCW2qhMsFxOLsA6RUxCy1ejYnMx3w8VDUJJWpHZ5aUR6lqClR07bcue7MXbFT+a0XnIQnzXf7Ysff7ulggAxKz1D08LsrpOMcTo508LNhLtAvWGB/V/RUT0QmVP7mH+/ojwVVvLYEkzdE5ER6/Si+ptONxUe5vp5oO0VicPbBmJxoWeOotubEp0OdRLmRsm9lmAzKuzq2VcvZtFJHOeFVkuXD817fCmw1lN6GdYBYnH92RbaaSvtqzr4bWaGtRvGnp6YvV8/soBXbov8BA9kat3QXIhEAAAAASUVORK5CYII=',
    'tromba': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAAArCAAAAAD+5pFvAAAD6ElEQVR42q1WXYhVVRT+1tr7XseGmclJHIpJLaygKaR8q4booSCIKEzwJSjEp6yXsKesIMiyXuqpMMQQCgl6SUIIwtSyIM1CKJRwRsfhZvXiNHrnnr3W18M9Z+45t5HG7qynxdl7f3v9fOs7W9CzBXtzM6Z6x4HIj+SF3nEU6+bMz+oSAD1eN5EliCieYuJE76XGJibvHUhC32k350RccBUAwMKpelWL2a7bLLDnxGp4iom8SkT1PgqAWcPyGgXwWaI/AJR0uQsne2ifX63xEc82phqNRmMMeLcx1ZhunLwO+Kox3bjQ2I/yKVU89jeN7YgUEKtC9Y9QANSAFW1PgFUjAHBDBSZh+1tSBBQdgFSLGNqlFSAiR0QtL0nRDoX5+l2PkEWIctDisdcQU6dlXD1mAsg3M7h71ATSPGK4f4Bg+OMHIUQEBty5bUvdNG+wTIIk914PiYWFov4SCy/MezFGBYD+Jz5rkom5OSeQUsp4euM1zEq4ZdPusySTswQkBGABxz//JS2CxytGR9beumYZ4NTS3ZRJIQA4rkkFjFrdT5mMuRS4Lyo5AiISFqTfPLl6laUlsiIig8oSALkEwBUACeS66WWvHXlpdcHUTOXg1vt2wkBRLUKreMVkqIoDgFuXBsUESDi64xDwDkDJzgmHVlIAnG9h1QAFSOeIm+sAcGVaOLwiD8CqzSPJHYIY7nCaX9wQ+nQbM5K8R/UjZjRODaj+RGPil1qLI4eZzD/81EgrMTu+7XryYwm0YaHHb49r5p7X3wtRMC9udervn4yT8ef37n3haS0FFV8CEMxCm22uKgU1O1XtNFRU28tDeuKZD3Y94PObNMYYSsLmJDtZd9IvFSIPsh6OPfi6ziuZppTsfxHHLfCVzVmB1AuzDbX9G825ENBi2N3Zw6x2YGtemC4gCyGE/JuGkJ8JhSchhHJFkdX27o5WBTKIYNhac5b/vGbMWu2LL5m1T2eWzdkwABYqmPTF8+qloSWmm33K8Ze/jmmsHf34jRiFAFj2cBMDAAQrx4Ovfp7BZbI4F2Ze3VPRMsVRnxfz/zC32ZswP371M0yc0E4J3xAnzD1vAypewWx3I1r6/nQoPmlrD7yqAzvJLMtSlo9QyjLv8jxfP7y8Q3bF7XNZ+q380sH2S4tLbd9AmScip8i/KmXytU9uGFKuuYsC4MglrB+lUJqHDOODFMqf34Nzvx74DsLy8/i5R3Gx6xkHANjCFkmuA3azReM5ACeYmPGL7iH+t2a3qaRKxNTfRhwMWIYARRycRQ0BAfWgDmH3cKp0AcEdEJtrtiKAzNBstqLrrBlmr5havGz0heYXwD8jFHV6ApHw6QAAAABJRU5ErkJggg==',
    'sax': 'iVBORw0KGgoAAAANSUhEUgAAAEEAAABICAAAAACMk8dRAAADiklEQVR42sWYXYhVVRTH/2vvfeeSX2kNEjl9STBUMBVRppBFL1NkQfRUomkg4VsUMfhQSPgQ4WNQIGgEgRTFgPTxpGgoGhQVyZW0ifFrJNOmppyZsz/+PVjk3L3P2RvvQ/vlPmzu76y9/v+1zjpb8MSW2zTmruq3zr7PTkF7lKynKybX+bdvgS4ijNGGaHnnyYvryxAhpGMIlnyjCDHpPGsZWwsQetFqIUOARFsi/tFvO5o5hNn+B0kyFYoPp68VyQAEWDYw7+b7h2+HjyN25tXtxmXPAQC4Zv0YXSKIH4zkc6m0Nga4/pMEgv4uqCJXQAzwQYxwfBYmE8A/v3RKPX848jExkD3Cf9YSt3FaRdotyCXiikN6c+w9iYrpkrOqQIl/lZ3YpLqeKIsXn/xdULgErROMjXV6SFQpQuPTSA4/w/2NgnbtnUd3KlUf710apJAgsOkGgPIYEn+v5PCvij0QVPvsS41aZCwb5PvRnScl9EAwu9+ECj3EAMxrywx6IlSzmRhUzmOb3l8Zii0Jgx20kaur4caOncWzar2lQy8EaXH5UkoPBIDVdE9aBNv+YlKjJggGmryrv35ZMTS26GZX798xegkYvrsvuX1itMqoaTkCrRfuYd06cmP2FPONmdm2xtbl4YF38pl0bD3ldZ1m4bESw4pqskMBwVR7lfU1DUwdLHGUjHzVTleG6hvbXEAI+OXhFz4GExuHXlnZyaq5FQaiMMR4YrN8EVCmpOqp1ZLkxgIjtqx50Pk6qVHefnqo7v+fQOmVsJACiJqPcHUEhTXaGuPDutIYut/+KgzuWuSceW1tSPm6ivvkVPSEsO6RA+7BQSaD/TMmTMRBhpvWAsnXlsI5cC6B+CluyiqEmiag/HhM6NhWJF9dD6FMjKPL1QE/HwdLrRT4zbTqrgvj9yKUEiifx2bQWE3PshXCXwMJO4n+LrgyguVHqanAYCMLCZ6rUgRR7U4oOofjnnRJaDyZGGMSWXCzd4qumZx2lyAsX6+bjURdN57Xw/KA1lJbrStmvc8l4cyyho8Og2fYnE3Hyfsa5zuD51yTppYXVmU+6Q0ev0Bbf61wbCg7fxkMfskkI1jyw/6SSwXoLZOk9WGuCRx5agOKLjYUsPzdKZLeXaZcvlnhuW39UGVfj6KBW0eOzF4Zw9S+zf1RAE3zjXjgnodW3HHDkjanL545eujgj4DxXS3obzX3IYAMr8HmAAAAAElFTkSuQmCC',
    'vento': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAAA5CAAAAACw+DL/AAADvUlEQVR42qVXTWgdVRT+zj335TUl1SS4qYUWhUqSjRvlpdZSSFW0mypmIYXSgggGKS1uYsFFFRUXxYWrLnSjCEZBkSwUpFj82aRRodnYhFII0ojU1vyZvjf33s/FzLy8TN+b997krIY7M9+cn+875wzQ0hQY+/jaul+5+mEFUBQ1xfB0YGy1T/cURlIcW2ZwgWRw5J+VgkgGRz0jphbx30dhiuDIvjv0ZAPS/C4jRQKbavCHJGt8t0BwBkPOb8GhD7cHIXmvND89piFzFAaO5GWp+S3isPPOOedcHY8c3eqRsdZaq8mZbfGBNZveYfKkyF6w0YOQfEMDWwIFvPqVFQCyd+LBFAk7GqvhMfzk8GB1cfbndZjQQd73/xNCQoDP6mUTg0PfJlW9MVnOK6fY2Mr4MuFBFN5K/ReDt0lGURRFnrzyCBSA2jzrwXd0cf05ln5Z8RG9S3lR49IITFvej931CY8WypLinGctNLL++oARPFHJo/7Dp3rjZEelk5+oj/P82IzXxnei0sUJvMGOrMZvNgObzsgn+OqIVHuiXC2qAAi+NPPMKhlTfN98KSMWrxesuvwsBYDGmOkTy4aJVg5rzSY9Iq0xn8bFTgL745VNMVmc24ypfrUmeuZIfp/hysJPl6tSl4dwz/sPQCDYeUApXfenZlZZCqlPGypWTBtTwRYxicbndtE9500s7CVLB0i+g8w+kEQppWtJ9YL51QJQz0IDoobx1Ef5XADh/QMFYER6T0wGE9No7nELE85ODhaZNLAJJ0i8XoXiAIta0hYc34RaQcW7nmLT2BAkLc6/owGKUW7P5l+AAgITzp7rN8VcQu3W3NdTa+oBAYT9/UVXluj2BhC3KWxn9QFgbMxJiSlRGId1LXfllKCNCLrwSCUHQnjy+R0dgG0szlz6K2euKk53TJpbFwaa50EACK+O+I6yRFEsHJ+t1zuz1giWtQNnRNUqo/2XKt60Cm1srZOwQqLUm7vFtEr20FPlNqWT+8aH4lbv7NRLzYJrvbdlrG8mxGuAC01W5TjHNNpuApie/1bH4+QEXf0+u2KmG08IHVAwQiqrg/DbkeflpCUGLvbek1HbXhNH+ymA9B0/GFKy7SxvdN/gX75n0gfe7Cvg0S4f2WTA1vn997qwS6CAHzW7ZAT5jdZ1PQftXHDZKfRsga5qcSqz6DnOaqFfN/MDa42Kc2G0UJs3svt6wzbsPCcK/5U+9DvpfCCD9+RrHZS6FVLfByupR78c2sb4MsDwe1fu+Ls3vnjRtMD5Hy8ngU100dWGAAAAAElFTkSuQmCC',
    'onda': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABBCAAAAABXib1TAAAEzUlEQVR42p2YS2wWZRSG33NmikipKYVCIRBAYEFISaDhEsRrBIxcvJAQN4rGhdEaSdm5URYaNXGjQePCBA2RxEtCRJFLQWJk1VghQjAYWquECtYSCEraf77vvC6+obR/p5mZfpv580/mmfecOd+Z9wwwtFSAla8f67lpA137HgMijG9FwNYTCW+tHx+Eyvg4C78j6byRNG/ka4jGQYqxvo/ODQmi89w9juhiPJHwdlwkaRW+WZoUYe2geZKkT5xPws+ET5YkqTT10pGkpcE5kvT+7xmq5QR9HeLyZNf7z25sPR1ICT8pJSnC1lucf9tqAeCOPYHkbFUJkuikLvMkPS+2AHEcxYL9dCQdj0FLPLFWJiTNX12CGglJq+9J2fcXliQysds8ScctqBmCb0klHSwsKca29JpPhzhAhCN0JM01F5WkaDdHml2fJToMtNJ7kknh+lYsGDQjE3404ooIh+hIY189pFhkO0OqbYWMAMk6hsxtR1xM0Qk60vN0VdeQ+Bw96ay9ULrVpq+AAoYDNjIXkfscBqisnWuFHtxmOpKe91QlVbHEGcmELxeL7W0mpGdvbXVORTroCle3ogUCEJ3/Kau2IPeDgGLNnAKxad1iKEB0jLqt4YCPAPF3rpMCoLtnQADFKbAaJOd+EQOALWQ+aHFsANWdHwVCxG9hgOK+Bi/5ikCAuHJpNIg4iAgQP+Xe/HTr/HDJxZsyCmT4uUsMIDfm7xKdHR7ahYytyThppwEqD09weSSdEY6/ZZ0kDooCyvnLcmPTBggg+D3rpOFkvxLw2JAbm04GAEFGrgHqtZMwQLABPg80wXmX+KQvCwSVw6G4l8/jGLFpHBbSF/TCzCQoFlVopOO2vI0b7xIK4bIVmVw4u8wiECu/GKMLtWw2BeVqbv98JzSH09lmKcbOENHlWyGO8VCIo1BAuWTRGElSN+BcxfWqC2uMXWnouKIG+PihMSppahByI6fOGN04CQKCR5B9r+lBeH9ewQoOhQJYOyWrAxiaQqleygMZTlRiQqxhTVZsxKwA+iMXJN2nYIBldgBhXVOot27NN09HQEBlfUYHEMxshADiLhRwYatpJI2rR3eaCI/Sk8be+lxFhlPdYoDHJmQoWgoDDD3XckGMB4/SAMUm9aNz3RIOvxZ6rX8Tultzc3Vxi5+wPBA6izg61F2hkQl3VXcAxdIwcXBVMdO71xLS80z1bBJjR9jSl+uKOajHU5+xWqp9xvHgDg4UcnWCu9LYPhgZm2LeQPD1rcX8SoSPmZDGfxpERkh9NfxfWVDM+kZ4IHWBO4ffWXRiV/B0PxS10BKfpSe99Uwa1ihjPEdHMuELxSIDYrSlVrzt9iWqk3vMk2b9U1Fw1BRM6zcjve+bPjR31WB3Kui94oNPhHeZkHTcl04HWoPtYTTwN+eLFp8MZ9/wRtLxRdTEURwBz4Q5upQgIMJbwdY7ex4AMOdDmoUpc1qZKVO0/pJ5kmb88qnNrfuu0VsoxqfLzb0RtqVTuA2belnhZ2Un8Qh7WQkI5xJnKeen2rLfK0RrO1PSsC8DZ5qgKLkUM8+wYrcxCfl9Y3kOoGg8THpvpJnz5OAb8Xg4gAI7/hxS1L+nGRjX9xxABI2vtP/l/PXzX700FyO+5vwPtZhpLimDuDQAAAAASUVORK5CYII=',
    'onde': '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',
    'stella': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABICAAAAABwhuybAAAEzElEQVR42qVYW4hVVRj+/rXWmUuWWsqIyqAGGUOBkAkW2hiVoiCJ4fWhMAl6kSjKCJweIkzxoZfI8S1UCgpLjB68JIlKRWjNg6RMiaWI4KjTjOWcsy5fD+e2bzNzzp4FBzacvb/9f9//f//69wKaWSIPHin+vhgKE1wan9Cyf5LIBIEEfd4FdmWE1GyQTkGY9YdqOqbyL7VMwwgagFAAwBgVgBByAdEBACwADJSvYxwbBBK2b3kYAsyBAnbeloChz//IVmtMHNVyjMk18Kio5utnKUvWWmsDSVprrb3HPVE+Y1FTCqAvXxehGCEKQHCv4TBqCYeSz1LULs6KFvjota7C7Be7hk8dhRAQYtUcQPheZ1D44IYKGPpusCGxFTbdIsmjHTFj/UJHzhoviBivZWVRecYoAQBtjCmYX+nIx02LMaYx4yr8SEuSRW6sZ0Rwno5R0+pxABUWeE+SdOGH+mOCc3QMdSAZz7QKm1WocHx6fqjfpXzw4ut1sHnfazJGdxK0XmY5Ilr21LgZfEjyfKtUhXyX5MfVQsmSWlZUceh5oSaDSGHnb1/NrfAQ6Cv+nhuaMnr+NA4GyxrS0sQ7y8/pgp50lY7Ds0xhFMUF0+8wVIEse+tAoqEiuv5Fx6HWUb2m3eqpXteFX7N9qFrE9AgVnV9+QevpUGj/YoRn9o2Ss5N0dVM5rheTIv9OzHh7s3Hml0Ko32TDt+nESL8t2rKOzlobVCbQ+oKXaA6f6/SJGxVvGVQLSGDuZPf5C7XkV+R+MymmlmduRu74Z0NG2rRfcjoeqdfnFoHJLj7zSVXonRbUyOuD6LuSuUP10sZ7WAhPpMykaulvq3TTJLEweU1SWy+bU3IHMfo+Q1A9pAsqpPVpwUvR3FeK+4qgoNLDyTmO8GpbyrWiNYC5p0ISiJ5vtAMwKsGu+wYH1yZZKwNgyobD/zKkGj0D/9yzCIDSEvNSx/OdccuKVoBetvcamYVDepI/vzUPgNbxdqaSlLp29JF0LhOH9Jbk3cMbp8YoilZxSjO2niiRwY6CEsG63tutANGSMSG1r9o/QNJ6jreCcyT73n8svRspzP2ofyxKKSwbSHv8FZNEWjdI+kZRIhTPzIynfbFlybPZFVyRpys7Z2V9nyrjBleJq6O2UU9R5xyV2R1VSbXmn73bYkm7FpgTRy7FgHqVzYXkzN1DEm0eha+bqKF6/gO5MdGiTM/fJJ1rIvWeDGeXp7ffyesODTXmkKpH+ncvTA8yogF0bjvLBgrcW5ID+1e2VR7LbIwLd10a23LBBrJ0fOuMdKuMdkcB2lYeGCCZ3UrKtu/pSnS2TCwAHVuOFbPDIa992q0rrxz3S0oD6Oq5GUK60Z7aMHUsSikso4Adyf2RIfzXMS6l1EZrHikmI3LhCFqaNqVKtxbHdWKadpHBlgRQ4I0HIDm+yafdju9tsSmyqc+8A8HGc7YkH5Asjw1a0Um7yROQ+tyfnP2blXtXpJRCKM3PeayiscCHSO5P5j6eUfipXgGOr+ZkBhhsq3ELvDMdkjui2XerpWR5EBr5T5y+qc5/niskP5DB2opIPlxuRf5NVOT+6+WP2hJ355a6HNJ2lgLpODJPJnI2J6rwJUmyuGkCUlf2u7cvuuETzzaI8z+XOa9lAIUpFQAAAABJRU5ErkJggg==',
    'mondo': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABICAAAAABwhuybAAAGk0lEQVR42o1YbYyU5RU9z8csiyxsF4JasGmwaxs1UrYbk4ptiZaiBExjDIaARFNbbZvKJhSl2pDYn63+aaGxNaSlpK1pYmliEWnE0mo2iCSKHwgUKit002Vdga0Lu5nn3nv6431nd2bn8/05886Z+zz33nPOvQ61HhfMgLmLe2667uquWW0oXrowdPLdt945D3ivrPmTWp95Bb5w5ze+9OlpX/z3zZf3nQCC1YSqjgbo2LC/SJIiakaSZipCksX9GzqA4JrjBGD+Ex+QTGKc9pgkkqce6wJC83BmPjpISjVKCUvIgR/EJkF5YPV7ZFI2eDSRbywDfH2ciDnPksnYEMeoiXxqRv3jRfQepTaMhiQppCpf/zxiPZx7x5iaohwUipGJIytqI0X0kdIMJ/Hx3r+TQgplQy2kiC1Ua+FY/cCDHzGRavxONVLERkpzHCrf9h7XvkIhTXnfdKSANS3hUPRl+IiwjWI0leWVufNYMt5CukgWuRER3uHHFKPax58rryfnO443v+cM5+gs5wAXsYliFB5uK6vxgB3N857l7GQpgoitTGTi01OHC7ijVZw3FpRO4gr4NRNN7NYSkvPt/zJtCeel2VN/70Khn0rhkYJ3eZCbWwnIEneF8hwFXDuqRuH3shpwrmu4hYBM+DScr6y9b1OoNjjHOQARj7cQkBofq+KggH9QmLgZEXBu1hlTsgl3UB5AdFVserMq1T68wjlErG+lVT9ZVatBA3ZTKFyHCI8DJuT4zxuEIzz35ZqUEdwtphQ7AA90F43CVwtnqPVumfuur0NiHgcptGI3PFYVFMBz6c+w8leoqqoq4sKbd995LEgdoF0gtLAKwF6K8ZOFWFKn+wcejvC+rlp85jJN+CLi3F54CwcH45FDS3Wy3Ij0NwPA0UN/Oo+g9Wje/NnDXzOP3i7cRjJxi2vHw2XZS/xZuWQ2Ep6tTKTdhk0UKpchYv7FyWJSG+yMhRBCCNE1EebbqRRu8osB+rET0PDRHpSOQLd1FCm77caGwXDskidwE16jKt/3cMEtLxWAcG9mJlqwHAjHqMpX/QI4YtA8Ff886Sz/9sLKz1LRgueg1/+ADgt8J0CcgwNC+oPTPKnr9h49/H2whORcg5CGQOBTmCATt2fte+UQi5m2qZJ8Pqfj4AEXYgy+BmDENiZy3BcAYCK74eFvni14Z6LmPK14z4/UA86phRlUETUyVN/cBAC0xbz+suo6dHPf6uvaPQD1vqCbfvVxhGDd2u4ZI2dPnx44Ozyi8JWtNOkeJ8jEbXlPesAtuusnewbyqnwSQNvuqXYZPfH8SlT2b8R2JnIcI7TEXZNCkL0088ZvXTYzG16x7Ks7WRRVkZSywv/jIlQy9++ZjCP4N024b0ounQ/RA2VKV0Z7pqI83+fLSNdjP8V4KivId11lzbhCuEHEaKpVSi5k/1cmg5osSOykGEfno4rXd3LC6umS/WJeTi0OC8Zowt/mTXvr9B53vusw6xkmNQ6sB6IDAr6eNW1OIz90sapiO395voEa8K83AKGMRuaeown3VptdByy8/bl6CqPCsa3tCAEHKMahrpxq/3dVdYe6ALxFbeBtj6wArhnLqBboY6LwwRoyEf09jSTPErlr3v1MTOxDSY76axh5j1caa6cqPzxJoxW7kQuk2tIqIgvoaWpzhWQukJlkC19ANVALPk6VFK5HLJkItaXTkByuGmUrRlftzBXOeYZLzzgD3VNVN7R4jrVAtjD3zOXASaMlfKgycQF3mbQU0HBXxpyZ9TO9uKgicx43mrXkLDfnEeRmVPmar7Bk3vW3ZOVOtOdmtGSPE7ejUBFSzxi1eUB3lBvtHRnS5mlIy8eb2dTEHWXZdr7jOJUm/G6FUYxYVWyMJDze4V3VUGPCvgovFHG3NKpu1ctLKnsrH7NM+dMKlYhY22AcNOGa6Q2RD34m3LMQYepPCrif9XcA3FhrhNySD72Da1EGFfEQa9eTCbfUHmr78qGXL/QAkzUV8Yho7cbvqzdmZ+O6KYu/6QEQYnAO3l9TrNG8iWP31h/88wWCkPLi2nlZQtvCmmp6U+XR3no4QERnttIwITm8+5FbrvQAnpzeKZbIZzvr45QvWSxbF118/8Bffne68mSayPdWN1yyVK59TGqsW0yEHHx0ZvNdVOUiylTK4LJF1AdPzG++iMrlbHaj1djsmqux+su6lctrLOv2v1RvWecarQ+/uGRx99VdHQWksQtDp9458naD9eH/AfLDEXowmeA9AAAAAElFTkSuQmCC',
    'tamburo': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABICAAAAABwhuybAAAFeUlEQVR42u2YfWjVVRjHv8/5/dycurm7F9fmhtOJIE7NFAs0CxWiP9K/irCEqEyiN4iCFCosgsAkkAoKSvCvglDCoqCyCBVfiGm+hEvdi03n0uU0t3nPOc+3P353uy+719178U+ffy6cc57P8/yec87zPOcKAAACEMVIuqKEAAIpApOuKABiE6LfQt1JVRQEm45fbt9aUSgpQ1FM6S6S5KEqUxApUzHEGxz26oe5A0EhoBCb0hQlPO09SfXX6qQQl0zJqGItxAin3mUEgJjychbgUqDhqOJ0CIDSTu9J0usXZQjz/7ApOyM99YMNECDEBxxWqqfn4ZZ8SSHmtlHplXqTe6IYmdhhkqSjZd/DeR1MMVjbT0tPkuyaJSY6DrHPr3DgOFUduRnj710AbCGdkkf6eG33LJjRA1rT2mDeJJ16flk+3ueFqNxNr458HTWt0zHCASQAIJG3lkfn35IkIRafoo3iYAAYk/bRIiHmHqZVy4HHkPuMG8GTN2jVcn8LQkgaZtTlsp1U9eQ7OQMVwGwlvVd+VprbcQO85unU8bua7KtC1P1Ip47xl1JCk+X7A6y+QEvL9iUIJcv0snO0tOy6P8t0hskZ++jUcugZiBkTnuctnTr+0jD+wQ1Q8hHVe/JDSQ9UgAmfUL1XbgvyyRMGeC4e2W1MtRui+QCtOg49NcbXnIFafpZxN8SOZanjK7s55OL8c8l44Uk1Pu0HkiQ3lSRsm4lbopE9VdnDk50deHl/Qc+VjqGBn4eEAIQVKyaVN1U1HnkXgc8XZESM97k2w5AkxwUZwwRiclVtWf1EbS6hgKKd6s7Hewf+0wgnmgGTdIoDgOlz5syePaOmetIYs4NX+7vO/nW6/bwCCKnMBhKjBOYtW75g9uTEUNpKiBlZPdx5/MC+YxYIPbMlKyx972iUva113ivHiHrvrI3y4untKyXL3Q4Qrv+NJK3NRsjkOUuSbS9UZJICPHiE1Dwgo+KtJ9sfTc8BAV4hEy4XIN6S21J9CvAEnWMR4i3fSiFJaYcWxSHVD9VDorsO4aRqGhQlIhNrRkE0//5qbHEgJyfbRZOXq7G9iFiTGmf/otR9E8z4iXROC6I4R7bdk7b/BjAb2kk65/OlWJI9myanFhNB3Y4mYMrjP9wgqdY6vYVrqs5aJWn3bawGyj9eOIoSVOqlp0MAszZ+fX7kgFjrnPdeE+K9d86OXDT2ff9qKwCsPcnWFFCsj9y/vgIApt674dMDPfFbnMFLh3e8vKIGACau+ZZ0EUgACGNnK32Ijq92tTkAQMW0ppn1TQ2T68pQG51b/qP2wvD5ixc7unuvRvbnrVnXCoWZf8JoEhQjGQBte/cevZCyCQGqE35fUbrkRM2CB1YvDaEMgEyQQDUEcPWPI8dOdl/J+TSpbJy7aPGiWgAu6kQiUJiWaaFqKlesAPp7Os/1XO4e7MO1QSGA0hhiFQ01jTObp9cBgKqYML2EZeR+UClBVdX8xA24PgQAmBBLXnJPMWPaojBboQWiimMkRGXlyMTImATZi2qOS51QzjKWqzqP+5DK80GB2yR3QHdAtw/EIv/QSLlGUYEcOJUscoWJas85YbKJWEVfbBPxbEY7orRacKG15ObMd8aq04V2SN6SvevGtmzlb/eStPmVbfVWyWvb67M1kah78VBkyd2qA1TvrCPJE5tnpjSjqe2xB+5+5KGFU6LdAEQgIysIEGQiEyN+fO83Bz2CZP8sadnaAWhaeN/SlqYJuY9Nz5nfDx49AyBUzZlLjfEEUNLU3NLSUN1YVo0pEdIPyMD13v6/O852dQ1iTN+fLSkbkVFLYQUro2fAzcu4EU++V6j5ZXcRERB+rA1kfRqNWyYkuYDj/MH4PxoHniMM0Nc0AAAAAElFTkSuQmCC',
    'lampo': 'iVBORw0KGgoAAAANSUhEUgAAADUAAABICAAAAABzMeKzAAADbUlEQVR42pWXS2iUVxiG33MZAxqxXkqxxVUjFGyT4MJgsiiCQaQuJNCiSBi6sAvBZUHIqouKm7hQ8YKLInVdEQwqMW03EnsDJRa6iQtp0iY26SJRmDmX18VMZs78//xzzvzLhGe+93v53nO+A0S+EsrLryeFRDefxpil5+dQXUFHjHdVdxE6/HPnytqO/KAphZzvopLC4Cod6TmcrlBh7yIt6fn/TohkaM8LWpKWvyZDErvmaEnS8GarGcVuSL916mNb7+aPxEpC9MzQkCTpeTDNDCHl3Sa0uiOpL6Fwm9UaRMsnaZDG1QZEwxsZM4rm6MKGPJKGX6VQGhMBRM+hBDNKOEvjA2hle7wvjTJtE6LlbAo05kOIhteibWmMVlwI0fB0jNIYXqcLIXoeiJih0L+Sg/57p3NfCn0LtTEPzXich8KZV+6DB++7jBriWV5gQEm38/6HLt/Cb1p1SmHvbDgSjb5GAGhZFKhN020g0r+8PAJAKtE2UHfaQiTJ37/uA6CyoFC4VQR548k3905tzyoVGleagcp/zpBcvP6pbFGqcb5YXq2gtSSfTnwEoM5pnItADaWVh+VdG4E6EwaKEaVLl7YBKGG8JVBxpVOAxnHnUiGS9FVC43DFdwPRcg4YWstkI9YblwYwsNQttDYEzGUDFWnKVw5Dg9WunHDuODQwRdoufOc4SgC2XVomaZJ684ZnUKqNxrtfPjKkSyhoeK5+yAkFYN83fzKu1PB882QUSgKl0e9eRZRWeQU6zKXUAN47/ZProNTwFvJhVgAGvv2rWN4dKdsdHVoAPUe/f+XbQtObRMERLDWAQ/RtoNne4OxsPee8FT1qN1z215yeO7YufeGWQueGchKcmj+6onzHRejn/AWx0Nf5MhLo/TfTl+NKf+QGkxj0WWh9OH5Zjrcect5VRnNQ/q7Y3+qOFyentY1uhT+GZnjLcnyxEdjyT2CGNzy7EaiOpfpDMwwn0laoU4FAwwuJ29pk08Iqr7YGqljhTKNWlbehktZJbF7YMMPwbttAtSv1iWtAMz1CJD5mTtYFGv6ytcPanpsM1gL1/LM16VPfC4/qb4z5PcnvGYHNf9ORlot70x9BEvscScfVwS7edhonaOn4eiQyEpn/7vdeCDv2OJqNlq3yC3rasaThCxoTk2+Wy/FsvAUgda0iyiTgcwAAAABJRU5ErkJggg==',
    'nota': 'iVBORw0KGgoAAAANSUhEUgAAAD8AAABICAAAAABkE3J6AAADG0lEQVR42u2Xz2tVRxTHv3PmhoRGoYpiEm1RwWDAhaDUhY+iGEwLYvEXdtG0iIi/LbjxD3AhXUeqICkVF6WCESRRbDelqGBxISiGErRdRF0kKk+jQmbmfLt45ofJe/fOfXdZz/Ld+5k7Z9453+8ZoHYIPrvrHv3YNQeAJIKcYczCYSrJR+e/bgOAxJo8fIKdHKd6kixfP74KAGyOJRJ8q44kg/ck/Z1TG5rzZJKgm46VUO9I8p+fdrZGZzKdJ6nBKckXA4dWxmUygyfJ4DxJ99fJ9U0AJDE5+alMHp7btgCA5OanMhm5crAF9fCVTALJJ6UE9YUIqNraWy8PwFjLdkGRMCjG4wP/P+dj6jdATAGeFlAVqY8P9sTj7aVFAgYjOfW7m46Ou4H5W04PkqT3OkMHIvbfmNjn/f0Na7o2r2lMyaTm97uRGJsAwIoDV0ZJqgsT29A4/WCAEROGhs4uLG3ZuCwBfOUwTLT+MAAiOnL5ctPaL7tWJ0Agk3Lc/t8TLQDoOHqtTJJH8upfJRM/ONjTVtr00a/9dejnu0yeXLyYJ//3QxUiAEP9+q06q34nCpTKOvrPIoTJtjaRS0zyNgTM6Vj56cfyenjo3igQN6kkEzsP2PzNxiXvfn1++5dLb4zkUaHOPyvm7pxzgeTQ/gR7ZtdP1bBo7CHDVHOq9+SNpVvjeEHrDQY/0+A5/DM1ghe0PeB4lRGBJLN4gcHcgQ7XUOURNebkRHtX+4aq7h7xB4gN3+1y9Vex6Lwf1BbwH+5bpAVMSJr2soiHSam9kAfKF1AU4dfBFOKXFeTnF+SbCs4fIfMVl8q/AjMa5GXaG/I0k3+cyt9nKk+M/pvK/2FSz195tyxp/NWxtMegGcio70ta85JDqo4tziiQEn1t3vEMbIZ299VeIITykgwVE/PJMw01+HHuh800j684a6ybwC/ARljgMfpQFf+9Me6i/T1n3zSD50AzIk14x+h0+6vYF3ssokfN5X0kQ1AlqcGT/HsbTLQ0WKCz7+W0urlzuDlqgjCTbaZo7/p8VctceTvy8NZvNxU2RHz5P6mT5MW+6U6BAAAAAElFTkSuQmCC',
    'mixer': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAAA5CAAAAACw+DL/AAACQklEQVR42u1YO2sUURT+zr3XjWSKBHylUisfnY0gEl3sFC00jY1/QZMlv8QiVYo0NkLcWOxCiozNBhFsrJRNZZQw7GaFNAkyc+ceizU6b2fvTCPkq4Y7zJnzPt+5QBpEmFtyPa29rRfnQQRLCKC1x7/x/TlgKYkw02XWoWE2oWbecOwkkZjusW+ONTI+u1PSRpLEKvscgc8rkGUMESImJ7zV0yp6wqG6/VGGxWKMgUietU3AMQS8XiJChItPZiPe5Maiw3GXMB2+9Iu8xDjY+Ib5IdeA/SZ9vu7HrcsIEf/DQzCNHTIsUB1GqN3LCY0UrDTCo6M6fDRqEm48nY2EiU89O20Rtbe76TzqpvLItEvlUSKz9d138cyGVnc+lMjsdK2tJWtttUytZVS/sx2v/t60IMt+1GEOdGhMqAPmzoxtZxPA8uBYo8EyIMr9P+uMLyzcv3oWo/5me0BgW0GADAHl4FCPHyuAlAQAqai8a4veME5wgv8TZPUFZ5GPCWuQDAApuZpGBV2BJjKKzy08uHYGP/qbb4ZkXdIELHoTd84sOU67jl5OcsqtZbpIrBTOu+SkzY/Xzfc6Tp2iEziLQ+ZhnYs4QYpD5jKOAm455pDN/Tr40XCe+lf8ctYVcUvT+EJsauGQpHYqaAT9R6OvaI7q8NHRQ8Klx9ZR+/kqIABMB68/lc+j9I5iOgUcMj+zk1sTtLrXU2Euh5xgj1uz5JbJzXLbnlvGdt1uFW75d/vea1l3yPF9QMv1tPbcpbnkfcAv0zbVvUsHw64AAAAASUVORK5CYII=',
    'volume': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABBCAAAAABXib1TAAADsElEQVR42q2YW4hWVRTHf2vtPV7GyTCJsItSoWQPZllUGJEWmT0EQQSBZpD1YpEVQT1YBhFBD2UE8zIvDSYRqBVdKCgksBTSSjChDNQuQ5dpSm2GmXP2/vfwjeMMzeX7zpn1dg6H39lr7XPW+v83NBNurD8+8MZMM2pFwF6Skp4g1uJEFnyilIv0HqEGxgI3H1MhFdpVB+SwaUilpEK7a4Ais7qUk+qCIov3q8iqCTLnrj9USDVBAbZIpeqCIuftVMpqDhQn3vVyxfYrytjC7k5wv9zweQucicsTXpGSRse4qY38feO/MpYXd69K7lNuq2VCmji1UK7et6oMU//qygs6kp8taxwJb6x2czq76xOnZjZnx6kT685k9b81eVuXUtLUoMhzytJtBCB6jrcvmzm8Uj444OTFD+amOpi4vjDCm1f3eAaWHRz11sNmgSvHWc74K3pUQyr0PgFY9KuKMzFY/BgILFVzIHN/R6UK3UeAHRoaeTTph1ZAuM09mlPKxzvMfK1Gf0pNNvcQowE5nNyIPC3cqODnVpgMlspSAGXcsz0k1+ZZySsMGNPdXU+2mQHZtg645UV3itFVSDraRI0CD0naSTAg0K2izLuoADIOpcFBPdWg2k1KWX+e7xUy46SHtrR1UXbI2ve9S/NXVgK9KEztj8lBsfyUnKkCSuHDbSG57m0vDeBLMJZXACF7oS+YLroGB3GEAJdWAWXv/ZiUWY6B+G3AjPlead7ZVwALGy3gdD8wpxII9QHMblwUCWirBrJ5AAONi7YAlJVA0rUAJxofQ0c7cLoKyDV/DcH5BoFxwWyJ3iogy0/PS7JfDpLBWEqCYxVAIa15PIVsb/dHAdwI4lAFkNgSkPVvswxWxltx44tKoLk5FeH5457B7YYl2fzvvV5FVXb6jBm7Xg4ZQA+Ts/b2VJAbyTp77zj8Glng+bJ7FLK9BbnlxjZ6RES6Vebcc475P1LrVRqeIsTylnUpJOs8FfwjK8cUsrnsGlPE09wuLPvvr1vyZ3rayrPhrbVK6748e/Zn/3LBVV+PqsN3rc/+UnssGNG/vW7NshkjakQukjerRtYWlrzvAaTp0Edrz9ytqdjWT2LiAqt/HnEOk6vaBR34pKL/ks9U5ilB5kzhKgLh1dZ09iR2eMO/Y9OraGossuLIGNLkoAkrpTIeWLk7ZlE/psuvTZ+DBCJLpsPTTqPLBodHpsP3jzmJqAeCyIWNs5F3a4KGT2tKbaKux3Xj/p+GOsMk8v4/O4Ww3ycPIQYAAAAASUVORK5CYII=',
    'zitto': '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',
    'giu': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAAAnCAAAAACJJFEUAAABpUlEQVR42q3UzU5aURiF4few97wzBy2l/ra0RIJGYgi3pXfk1ThpR2IwGAyKEgQkDs93XB1QQkTg/PW7gCfv2oMN5/1IOS/qn8OZ/sudBZNPKpD33oJpYIWA/Ke3wmUQ5Xei4JLaRPkfW+MaNKd5pUjTJniaL/mkSC9NPHgaE1l2xzRp4AE8jXF2yTT+54DndJx1XaTR6dwBT32Urck0qi8c8NSfs0im53cOeE6G6SXT8OS9A57j1JJpeLzsgOdokE4yDY4+OuCppZJMg9oqBzzVp+SS6am62gFP9TGpZHpc64DnsJ9MMvUP1zvgqTwkkUwPlU0OOCr38ZLpvoLb/Nd5fvXiJFPv5+aemVSOkUy9crwDjvLdJsl0V47bNW/6sUEydb8n6Zk1HXTXSabuQbKembR/u1oy3e4nd8Czt1IydfaS7po37XY+SqbOTpqembRzsyyZblI74Nhekkzt7fQOOL61FS6cUO1SFgccpeuFFOo6owOOUmu+ztT6mtUBR7E1awrVKmZ3wFG8UiiFusrlgOPLH0n6/TmfA46ti9fXi61Y5y+C1X5TrdyrWQAAAABJRU5ErkJggg==',
    'x': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABICAAAAABwhuybAAAB30lEQVR42q2YS27CMBCG/zhFSrgb4hBIvQHtrtynrAqiEumSFdsuUJGq3gIh4Th/F+FR8vS441UUjT1fHHseP2KMNwe7nw1gIB4G0fOXPWzGiIEpSZKrRL6SQfpWzp4CIxaOLCzXqXQlgzSjLUhXcIRtkZMkT8yETAZJxhNJMi+2OPI8pEwG6Zr2MvuI6yOtiMkgyW7rMMeucCFM9zzOfWPCEKYKj+UTovl5wyRM9zy0XAxghpmYqcazTqOml30r1XhK5y2vRTzlBCFTh2MRU6dbAVOPU2+mXpeeTB4OvZi83HkYeW5Ar5n3L+kxFBySTlPRse0wFl6kVnPx1W6ZIL7YLVMCQk1z0IrEPM1McSznaWRaLhmWtCpMjnQMS6PV5JcHJtEaE0PTeo0pkKeNKaT0AQySjz+bTNIF8ACAiZIFb9vMnIskMh2OBYNASJ2ZZBqfprXZWr9f60BqXRGtS6sVRhoC20NIYNMKtVrBXysdaSVIrZStVURolTVahZZW6adVjGqVx1oFu1YLodXUaLVZWo2fXisaFLSqzocGyXtQGL1zf+I8wouOgDDBj9OQNIodch2RxerJPmpCVCmNuZzZP6Wxi1j3GlRnpqurWFfKh5+PCJMPB7N9ftiMEf8CfBIm8Oa1D9cAAAAASUVORK5CYII=',
    'avanti': 'iVBORw0KGgoAAAANSUhEUgAAAD0AAABICAAAAABg5qJHAAAB4ElEQVR42sWYvW7UQBSFr+1FCCrooIM0FAgJIUgdRLs98ADkAXgAQotESgqoSUjoEP32oQVRIC1llBQkQsIUO3fuRxFF2mS99szcgq8/8tH4zP0ZaeTO7mE82Lon0kg+j44AaF9dkbrOFa8cEwxT+PlUZFTlqd8TALAAn27n2v9lxglRaTcuSZNj/1QLoPB1LDJKVzOPBdi6kWGfs8TI0fORNFWRGhT21lLtL6ixAO+uSVUXqSEa+8+Sfj6dBJjcTzi9bjWmzF5fHcwuy1CYPh6yv1SNBfg8kF16iEr74nJfdulF4du4x36/+iS7K0vtM0SMHC/NLsMo7D3s/nyCGlN4e70ruyQRjf11WbRPIgqTBwv2U9WYEjbP113SUZieq7sZ6o7skkVU2pdz2SWTs9nNVWMBPpxml3zm6i4lKHxZE6nK1FiANxfrQjVE5WNVIaWEC+sOtcl3h1pkVouHkTic//Cdmu+P/Y+0eJLquSWuG+qpDp7K5KqKnors6gYKk9XCTuTpgq4O7On+nsnDAmyXTj2eiSsq7UbhtOeaNBWmTwqnXFNmm6UTtme692wWrq3Gs1F5tjkLsH0zY5P0bbG+DXrHtb3f+uN5OZDxbwD+Fr1aNHJ39zAe7KyWvJj8A3D7wV88rFFuAAAAAElFTkSuQmCC',
    'cartella': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAAA9CAAAAAAraXDpAAACW0lEQVR42u2XvW8TQRDF3+zuBQdRgPgDgCYdooICCVcRICWhpyFVKGioLEWiIQ1JQEoHfwCioaBIARJp+GpQKmoqPqogSAKJMPHdzKM4E2Jy57uLT0h8vMKWT+Pfzs6+3Z2Dx4n7K8ZfZV+ejMMLKujCOnM0U4l0/Ctjy8Ko8iZCedIDJqTGu2S0mHMVclo1y55YRZKYwNzyc2c9T7Hv8pA5JGF+OihLkUjGvL77+fiWKVkhJ5Ixb4VG6NUQJjqmtJizJUkkY85LJL1ChIkOuzkFgfTRDtAc/K4RPMa+0ciYs0V1Dg4I6Z9ChmEaDy/e3Q/xyTRnaH1ASQJnQoDyeS0rwG0eGwYAc+/6cfjh6e33DiwhLQpYaUKYFip7MNf9tv5F0mj1pBA1KAn36gERH+sBAXT1cCB1gfCPg8h6QCqiJZatxGjrOFhDRtTWyEirxLldsK8TLgDAApOCwKKMBIs+ivwiis7tUJiyKaD2Bxqyz9QUACx1I9WYXi17APn0IwBA8H6PhiRw53FMUJbXBDx0igKJzl1B7vLl+qeVFd3K9VNORpRPR9tph2LcPgCdDb85TKlWI9WeXZ+WHGZVt0jCqazoqapTA9G5sRSDwOtNAQ+MAILo7LWoarF/qgnv0SwMy/cRzQEw173Tu7+kuiHFA8CPNirtp/xfsmm3pyhl2tGijAyjqqqjsAHPbLP2ZKMx2c57Pyg05E69xZE67jXSwUTquCCtzNrW1bHhf6P1O0EbrGXd2u6l2OAY5Ss5/cKpH5Tj5DxwaYsDy64CHmcerdpAlI1nY/DfAXkCSDrpHGABAAAAAElFTkSuQmCC',
    'regola': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABCCAAAAADRHc/9AAADXElEQVR42u1Yv2scRxT+3pvdk8A/wCA4EPgfMNikSZeAXQlSGRSC7cq9TVzYKnWIlIorE9zGlYoIhbSuctjp3NgujF24jMgRg+Cwke52530uVne72p2705zsxnjKmZtv33vf972ZG6AYivW99w9bKqgNkc1+f1Oa85o+fL+3Dj067XCd9OzAob5wi2a8FVjo0JPXagsOf9ow9y9Q/7Ki67PMd+tfhuCFz4e2MwIar6uoqID1FKAqotqYJkRFxZVf/ETjCwZKpqwJgJGARAQIUHEMIBED4IvNpAcAJeOByLMOUEsBID2nBvh+fETK9m/fJwLgDBzw7VsAzJ/e7olFRiSPVqo/OwcAWD39QyRrau0r3kiOikKSNH+5bRoZUYuOcpRBQH0rWkeU8PQXYBHhRLXHFXsovrGJxmFkRKa9v51Kbajr9jRWkLx5qOzKVP70NiUyNcN/P56tN3zfn8z/NPf3Aw6cy/0SiHOK+1UBuKKBSYFbNJ9RFqowm90h1QxAjgEA5HlTRGI2UVVVIPtmZREivAQFljcAwv/TLTcKl3/CH7uzkW4M2Bz3xvpSubBL7l6QpuBe0uf8a3xk/89hlmVZZiRpWZZl2cD22yMvOGxxf59bjbO/DpQsMa3U45DExXbvMBfiPFPwPGalpkGpVuViAshs1lRmeVymmv4z9CNGNdRpqTHos/iz/91SVt9l6aA3LSgnleIlTgCYJXd+D5wwnYn9C4AUTkQOAINDV2my9Wpl8QgphUWm4PDydw4CLEMElzaExMHj52HapMLqE+Y5n5SewVrAU4PriYUumn5yPNb+hZmOS1X8lK0HSdlr5DisC9uLaDVMxaUyHEe647Ae7LZCLblYOOWPJcSwqcY15NrrN/dTlRM6xeEGSW40DoM6a4qLFmCN5bVp1Ya5vwo/O7Ng35FxBE6dqM4kjugdLGR1xTB9F9tGqL2OtJLaSIc/J7HVNPn1WWGRSpQHj59HA4HS7QbaUTwQQro1mwOoZLZqqhP0bHGk+xRA9KcWyuvh3ECi6f03r9fGZk3mNlXeuQts/rvl/Mki8rjq86Gt4qQREepM9Ovf9XmAjEYjQjYiA7daAY1WHlxjoG1JRXcCjzLb6pxuB55xdlRS2W5Gtr73IfYh6kPlIeoj8S+myCdsRaUAAAAASUVORK5CYII=',
    'metronomo': 'iVBORw0KGgoAAAANSUhEUgAAAEIAAABICAAAAABnpHxSAAAFZ0lEQVR42qWXXYidVxWG37W/fTrT0UnaSUyCoYjjJCAai9pUraUaalsiMVPsD+qNtBREqhGsWNIbf2jxB7yQtiCKXkRtKqIWioUYA22xDWhREwytNsG2SZPWpFNCfpycvfd6vDgzyZnv+05mnHkv97fPu9a71trv3kdqwhTv2T9NDdP774kyLQhmK3bTij+M2cI4QvVHkjcJPLErhIUwVLqNLuA1AF0mVS2I4rGS2oUk/20LRUObMfbiGCadykbfahyVsKl1U32rPcRGEmXTWKmw1zee6qM3H/3LaqyMbfpNlefXscMTyX9R//BLTyT/+fzFML31GE7mVutYHzp2Oxnn2Oi8s1FpMwVnasXcraaVb+IUNjfSaPZ5K66iJ9+o5pSNcOIpFTmT8+sY/jeFzOetVuhod5IpvDQ8j5JK11FwTr29vjFo7Rmcwsf6lZg1hJgm5XI9czTU2u/h1Wflck1eILcKqnpOFp+nkPmiNQYm6sskCi907MJYjow0dWx0x5l+Z7POQRPncNyvnlFiGv7+K4e/26lH+jaJzNMtnZJpL5nE/b2RtlA9AfBwbVf4K5nE15qDL0VtJ1H4ezBJVmkH57zk6Vqu78kOnt7dlkXQ+4qD5w0KUtQPSODldC3O10lknms3Jwv7KCS2K6qje0lA4sGa2mfIJL7RpkOKeoBEZq8s6g6SQ+bZ5XMzfVev5h9oP46VPozj3p0I2lKKQ+b5t9WifIlE4UBlA3y58y8Kia/q2jNeIHNkfG60oN1kEt9r1yFF/ZBE5on1JyhQmLqyzrD2NE7ho4NspdL1FODkUQqU8t/rasGi3UGmcGho0Fk0jRymADh49sl6ukGPkUg8OEiHVOmnnsAdPHGnOvUQM750w2B7jNray4LWEY52O5nCkbcM9hTT5Ud7HF2+0+L+esQTyX92MY+O2kMGCj9WbDiFlr2OU5gcXAp1tC0VoPComsNTaQsF5/hlg3VEfQ53IHFbS6Con3gi+a8uVsybUvFeLX/X3Ga69BUKmc9aHNjRq095rx/OG2ONZCttouCcXDVIR6X1r1HAM5D59HkloWbdT/+nbt3nr+s1v19dgmSVJNiq+r7ZQ3jXAB3Blj1HBuf0Dhzn1fr4VPoQjnP2CoV2w+rsJoFnbh0+i1O4sVbQWUPaM4Ch0qMk8MQ22S4yyR+qtXXWFre1zpVFPUQXSHxLw7qbROHgJXOU9MzZvTvRmkXUN0lAl4cVK41P4zjXzFESdd+ssbYy3E1ySOxUZTL9iUyqnbPZi2p7+xX0GbJDYlcMJkXdS6Kwv/+UBK3rXrhkGgw3dHtu/edRC5KC3psdvFzZtzvqK31XXX0orzrZc+sXVs38xMLfyCTu68s5aA+ZxANzn2hmZlHrjvXc+tiE4uzT7f565YKuODtzBTWx+p+9oTy+oW/x/e443XUKM0/XwE2X5ujh4OHLGxMx+uv1pRJMf+Hgynw+6JFDEx5yZ/OLwXsP6OCPbymVdO5s/XFsDI14kKR0YsTPfzVGhqRS7flE8JmOrjqJMwBl0AecM2sVpCBVdv2yYpLUtnG2b3NXJcnKyI3Wo4Cbe2uyFly4kxuraBLv6Vh+fLCOi8F5c4VMQUEfX+kL/NtWK3a5bJNVCtJsOv8/YBIk08iRi5R9HiXHRmUh6Jq1HhaXhfmaaxWC6WYtUofkbJXJLjm0WB1QeGlIgQ+OExabRfB3bFTQp1S0aLi2KFSfVFg8RdDmaFftjVoK8kfCLbEshaHEW2z/Bl+CEHn4h00PaWk4F6olMqgKL7svhcD95bAzLK2cYaeWH6Drix1w73JguTS+jyVg37iqMPWIr1m2uKKmQz+667XwP99sNDZb/9mKAAAAAElFTkSuQmCC',
}


try:
    apply()
except Exception as _e:
    print('patch 355: %s' % _e)
