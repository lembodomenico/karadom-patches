# 356 - finestra dei suoni MIDI

_VER = 3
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
        return str(Database.get_config('patch_356', '1')).strip() in ('0', 'no', 'off')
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


# ------------------------------------------------------------------ il banco dell'expander
_NOME = 'core2.kdl'
_PESO = 323113614
_IMPRONTA = '73d8f6b5b52abc34'
_URL = 'https://github.com/lembodomenico/karadom-patches/releases/download/rt-v7/core2.kdl.zip'
_LAVORO = {'ora': False}
_LARGO = 560


def _leggi(k, d=''):
    try:
        from moduli.database import Database
        v = Database.get_config(k, d)
        return v if v not in (None, '') else d
    except Exception:
        return d


def _scrivi(k, v):
    try:
        from moduli.database import Database
        if str(_leggi(k, '')) != str(v):
            Database.set_config(k, str(v))
    except Exception as e:
        print('[356] %s' % e)


def _cartella():
    import os
    return os.path.join(os.environ.get('LOCALAPPDATA') or os.path.expanduser('~'), 'rt9f3a')


def _banco():
    import os
    return os.path.join(_cartella(), _NOME)


def _pronto():
    import os
    try:
        return os.path.getsize(_banco()) == _PESO
    except Exception:
        return False


def _giusto(p):
    import hashlib
    import os
    try:
        if os.path.getsize(p) != _PESO:
            return False
        h = hashlib.sha256()
        with open(p, 'rb') as f:
            for b in iter(lambda: f.read(1 << 20), b''):
                h.update(b)
        return h.hexdigest().startswith(_IMPRONTA)
    except Exception:
        return False


def _nascondi(p):
    """Attributo «nascosto» di Windows."""
    try:
        import ctypes
        k = ctypes.windll.kernel32
        a = k.GetFileAttributesW(ctypes.c_wchar_p(p))
        if a != -1 and not a & 2:
            k.SetFileAttributesW(ctypes.c_wchar_p(p), a | 2)
    except Exception:
        pass


def _aggancia_banco():
    """L'expander software usa questo banco, e solo questo."""
    if not _pronto():
        return False
    _scrivi('exp_banco_default', _banco())
    _scrivi('exp_banco_path', _banco())
    _scrivi('exp_slot', 'default')
    _scrivi('patch_125', '1')
    return True


def _fornitori():
    """Dove il banco c'e' gia' su questo PC."""
    import glob
    import os
    import sys
    l = [str(_leggi('soundfont_path', '')), str(_leggi('exp_banco_mio', ''))]
    for base in (os.getcwd(), os.path.dirname(os.path.abspath(sys.executable)), os.path.dirname(os.path.abspath(sys.argv[0] or '.'))):
        l += glob.glob(os.path.join(base, 'soundfonts', '*.sf2'))
    return [p for p in dict.fromkeys(l) if p and os.path.isfile(p) and os.path.getsize(p) == _PESO]


def _prendi():
    """Copia il banco (o lo scarica), lo controlla e solo dopo lo mette al suo posto."""
    import os
    import shutil
    dest = _banco()
    parte, zipp = dest + '.parte', dest + '.zip'
    try:
        os.makedirs(_cartella(), exist_ok=True)
        preso = False
        for p in _fornitori():
            shutil.copyfile(p, parte)
            if _giusto(parte):
                preso = True
                break
        if not preso:
            import urllib.request
            import zipfile
            r = urllib.request.Request(_URL, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(r, timeout=120) as s, open(zipp, 'wb') as f:
                shutil.copyfileobj(s, f, 1 << 19)
            with zipfile.ZipFile(zipp) as z, z.open(z.namelist()[0]) as s, open(parte, 'wb') as f:
                shutil.copyfileobj(s, f, 1 << 19)
            preso = _giusto(parte)
        if preso:
            os.replace(parte, dest)
            _nascondi(dest)
            _nascondi(_cartella())
            _aggancia_banco()
            print('[356] banco dell\'expander pronto')
        else:
            print('[356] banco non valido: resta quello di prima')
    except Exception as e:
        print('[356] banco: %s (resta quello di prima)' % e)
    finally:
        for p in (parte, zipp):
            try:
                os.remove(p)
            except Exception:
                pass
        _LAVORO['ora'] = False


def _prepara_banco():
    import threading
    if _pronto():
        _nascondi(_banco())
        _nascondi(_cartella())
        _aggancia_banco()
    elif not _LAVORO['ora']:
        _LAVORO['ora'] = True
        threading.Thread(target=_prendi, name='banco356', daemon=True).start()


def _regolazioni():
    """Niente piu' cursori: i valori di serie dell'expander software."""
    for k, v in (('exp_sw_vol', '50'), ('exp_sw_vol_utente', '50'), ('exp_sw_bass', '66'), ('exp_sw_bright', '78'), ('exp_sw_reverb', '30')):
        _scrivi(k, v)


def _via_mio():
    """Chi usava il banco scelto a mano lo ritrova come SoundFont."""
    import os
    if str(_leggi('exp_slot', 'default')) != 'mio':
        return
    mio = str(_leggi('exp_banco_mio', ''))
    # se era gia' il banco completo resta sull'expander software: i suoni sono gli stessi
    if str(_leggi('sorgente_scelta', '')) == 'software' and os.path.isfile(mio) and os.path.getsize(mio) != _PESO:
        _scrivi('soundfont_path', mio)
        _scrivi('sorgente_scelta', 'sf2')
        _scrivi('expander_socket', '0')
        _scrivi('expander_mode', 'off')
        print('[356] banco scelto a mano: ora e\' il SoundFont')
    _scrivi('exp_slot', 'default')


# ------------------------------------------------------------------ la finestra
def _sf2():
    import os
    p = str(_leggi('soundfont_path', ''))
    return os.path.basename(p) if p and os.path.isfile(p) else _lingua('nessun file scelto', 'no file chosen')


def _porte():
    import moduli.expander_midi as ex
    try:
        return [p for p in ex.list_ports() if p.get('tipo') == 'expander' and p.get('punteggio', 0) > 0]
    except Exception:
        return []


def _in_uso(porte):
    s = str(_leggi('sorgente_scelta', '')).lower()
    if s in ('sf2', 'fisico', 'software'):
        return s
    if porte:
        return 'fisico'
    return 'software' if str(_leggi('expander_socket', '1')) == '1' else 'sf2'


class _Vista(object):

    def __init__(self, fin):
        import tkinter as tk
        from moduli.ui_scale import S
        self.fin, self.u, self.foto, self.zone = fin, S(1000) / 1000.0, {}, []
        self.hc = hc = _contrasto()
        self.k = dict(_BLU)
        self.scelto, self.su_scelto = '#19e0ff', '#ffffff'
        if hc is not None:
            f, t = hc.get('window_bg', '#000000'), hc.get('window_text', '#ffffff')
            b = hc.get('button_text', t)
            self.k = dict(fondo=f, carta=f, linea=t, testo=t, spento=t, binario=f, tit=b, oro=b, verde=b)
            self.scelto, self.su_scelto = hc.get('highlight_bg', '#1aebff'), hc.get('highlight_text', '#000000')
        self.cv = tk.Canvas(fin.win, highlightthickness=0, bd=0, bg=self.k['fondo'], width=self.x(_LARGO), height=self.x(406))
        self.cv.pack()
        self.cv.bind('<ButtonRelease-1>', self.clic)
        self.cv.bind('<Motion>', lambda e: self.cv.configure(cursor='hand2' if self.sotto(e) else ''))

    def x(self, v):
        return int(round(v * self.u))

    def sotto(self, e):
        for z in reversed(self.zone):
            if z[0] <= e.x / self.u <= z[2] and z[1] <= e.y / self.u <= z[3]:
                return z[4]
        return None

    def clic(self, e):
        f = self.sotto(e)
        if f:
            f()
        return 'break'

    def car(self, px):
        return ('Segoe UI Semibold', -max(10, int(round(px * self.u))))

    def misura(self, s, px):
        from tkinter import font as tf
        return tf.Font(root=self.cv, font=self.car(px)).measure(s) / self.u

    def scritta(self, x, y, s, colore, px, anc='w', largo=None):
        if largo:
            while len(s) > 2 and self.misura(s, px) > largo:
                s = s.rstrip('…')[:-1] + '…'
        self.cv.create_text(self.x(x), self.x(y), text=s, fill=colore, font=self.car(px), anchor=anc)

    def metti(self, x, y, im):
        from PIL import ImageTk
        f = ImageTk.PhotoImage(im, master=self.cv)
        self.foto[len(self.foto)] = f
        self.cv.create_image(self.x(x), self.x(y), image=f, anchor='nw')

    def tasto(self, x2, y, testo, glifo, due, bordo, fai, alto=32):
        """Tasto allineato a destra in x2; restituisce dove comincia."""
        k, X, hc = self.k, self.x, self.hc is not None
        w = self.misura(testo, 13.5) + 50
        im = _tondo(X(w), X(alto), X(8), k['fondo'] if hc else due, k['testo'] if hc else bordo, X(1.4))
        g = _glifo(glifo, X(16), k['oro'] if hc else '#ffffff')
        im.alpha_composite(g, (X(12), (im.height - g.height) // 2))
        self.metti(x2 - w, y, im)
        self.scritta(x2 - w + 35, y + alto / 2.0, testo, k['oro'] if hc else '#ffffff', 13.5)
        self.zone.append((x2 - w, y, x2, y + alto, fai))
        return x2 - w

    def scheda(self, y, alto, chi, glifo, colore, titolo, sotto, spazio):
        """Una delle tre scelte: pallino, icona, nome e riga sotto."""
        k, X, hc, fin = self.k, self.x, self.hc is not None, self.fin
        si = fin.var_sorgente.get() == chi
        w = _LARGO - 24
        fondo = k['fondo'] if hc else (('#17409a', '#142a78') if si else ('#141858', '#10134a'))
        self.metti(12, y, _tondo(X(w), X(alto), X(11), fondo, self.scelto if si else k['linea'], X(2.6 if si else 1.2)))
        p = _tondo(X(20), X(20), X(10), k['binario'], self.scelto if si else k['spento'], X(2))
        if si:
            p.alpha_composite(_tondo(X(10), X(10), X(5), self.scelto), (X(5), X(5)))
        self.metti(26, y + 22, p)
        im = _tondo(X(36), X(36), X(9), k['fondo'] if hc else _misto('#11144d', colore, 0.25))
        g = _glifo(glifo, X(26), k['oro'] if hc else colore)
        im.alpha_composite(g, ((im.width - g.width) // 2, (im.height - g.height) // 2))
        self.metti(58, y + 14, im)
        self.scritta(106, y + 22, titolo, k['testo'], 17)
        self.scritta(106, y + 44, sotto, '#b8c3f2' if not hc else k['testo'], 13, largo=spazio)

        def scegli():
            fin.var_sorgente.set(chi)
            self.disegna()
        self.zone.append((12, y, 12 + w, y + alto, scegli))

    def disegna(self):
        fin, k, X, cv, hc = self.fin, self.k, self.x, self.cv, self.hc is not None
        cv.delete('all')
        self.foto.clear()
        self.zone = []
        s = fin.var_sorgente.get()
        uso = _in_uso(fin.porte)
        nomi = {'sf2': 'SoundFont  ·  ' + _sf2(), 'software': 'Expander Software',
                'fisico': fin.porte[0]['nome'] if fin.porte else _lingua('Expander fisico', 'Hardware expander')}
        if not hc:
            self.metti(0, 0, _sfuma(X(_LARGO), X(54), '#1b2478', '#0f1450'))
            self.metti(0, 54, _sfuma(X(_LARGO), max(2, X(2)), '#00e5ff', '#7c4dff', True))
        else:
            cv.create_line(0, X(55), X(_LARGO), X(55), fill=k['testo'], width=X(2))
        im = _tondo(X(34), X(34), X(9), k['fondo'] if hc else ('#7b46e6', '#5a2bbd'), k['testo'] if hc else '#b794ff', X(1.5))
        im.alpha_composite(_glifo('regola', X(20), k['oro'] if hc else '#ffffff'), (X(7), X(7)))
        self.metti(14, 10, im)
        self.scritta(60, 18, _lingua('Con che suoni suonano i MIDI', 'Which sounds MIDI songs play with'), k['testo'], 17)
        self.scritta(60, 39, _lingua('In uso: ', 'In use: ') + nomi[uso], k['verde'], 13, largo=_LARGO - 76)

        y = 70
        self.scheda(y, 66, 'sf2', 'cartella', '#3dff7c', 'SoundFont (SF2)', _sf2(), 276)
        self.tasto(_LARGO - 26, y + 17, _lingua('Carica SF2', 'Load SF2'), 'apri', ('#0f7a35', '#0b6b2d'), '#4be37f', self.carica)
        y += 76
        n = len(fin.porte)
        self.scheda(y, 106, 'fisico', 'tasti', '#ffd24a', _lingua('Expander fisico', 'Hardware expander'),
                    _lingua('Collegato', 'Connected') if n else _lingua('Nessuno collegato', 'None connected'), 400)
        a = self.tasto(_LARGO - 26, y + 64, _lingua('Rileva', 'Detect'), 'giro', ('#2a3384', '#1d2468'), '#7f8dea', fin._rileva)
        a = self.tasto(a - 8, y + 64, _lingua('Prova', 'Test'), 'volume', ('#0d56c9', '#0a3f9e'), '#38b6ff', fin._prova)
        l = a - 8 - 106
        self.metti(106, y + 64, _tondo(X(l), X(32), X(8), k['binario'], k['linea'], X(1.2)))
        self.scritta(116, y + 80, fin.var_porta.get() if n else _lingua('Porta: —', 'Port: —'), k['testo'] if n else k['spento'], 13, largo=l - 34)
        if n:
            self.metti(106 + l - 20, y + 74, _glifo('giu', X(12), k['tit']))
            self.zone.append((106, y + 64, 106 + l, y + 96, lambda: self.porta(106, y + 96)))
        y += 116
        self.scheda(y, 66, 'software', 'onde', '#c99bff', 'Expander Software',
                    _lingua('Suoni KaraDom già pronti', 'KaraDom sounds, ready to use') if not _LAVORO['ora'] else
                    _lingua('Preparo i suoni…', 'Getting the sounds ready…'), 400)
        y += 80
        self.tasto(_LARGO - 14, y, _lingua('Applica', 'Apply'), 'ok', ('#0f7a35', '#0b6b2d'), '#4be37f', fin._g356_applica, 40)
        if s != uso:
            self.scritta(16, y + 20, _lingua('Premi Applica per cambiare', 'Press Apply to change'), k['oro'], 13.5)

    def carica(self):
        self.fin._scegli_sf2()
        if self.fin.win.winfo_exists():
            self.fin._aggiorna_stato()
            self.fin.win.lift()

    def porta(self, x, y):
        import tkinter as tk
        k, fin = self.k, self.fin
        m = self.menu = tk.Menu(self.cv, tearoff=0, bg=k['carta'], fg=k['testo'], bd=0, font=self.car(14),
                                activebackground='#0a53b8' if self.hc is None else self.scelto, activeforeground=self.su_scelto)

        def prendi(v):
            fin.var_porta.set(v)
            fin.var_sorgente.set('fisico')
            self.disegna()
        for v in fin.combo['values']:
            m.add_command(label=v, command=lambda v=v: prendi(v))
        try:
            m.tk_popup(self.cv.winfo_rootx() + self.x(x), self.cv.winfo_rooty() + self.x(y))
        finally:
            m.grab_release()


def _costruisci(self):
    import tkinter as tk
    from tkinter import ttk
    self.win.withdraw()
    self.porte = _porte()
    self.var_sorgente = tk.StringVar(value=_in_uso(self.porte))
    # le altre patch leggono ancora questi: restano, ma non si vedono
    for n, k in (('var_vol', 'exp_sw_vol'), ('var_bri', 'exp_sw_bright'), ('var_rev', 'exp_sw_reverb'), ('var_bass', 'exp_sw_bass')):
        setattr(self, n, tk.IntVar(value=int(_leggi(k, '50'))))
    self.lbl_stato, self.lbl_sf, self.lbl_banco = (tk.Label(self.win) for _ in range(3))
    self.rb_fisico = tk.Radiobutton(self.win)
    self.combo = ttk.Combobox(self.win, textvariable=self.var_porta, state='readonly')
    self._g356 = _Vista(self)
    self.win.configure(bg=self._g356.k['fondo'])
    self.win.bind('<Return>', lambda e: self._g356_applica())
    self.win.bind('<Escape>', lambda e: self.win.destroy())
    if _LAVORO['ora']:
        def guarda():
            if not self.win.winfo_exists():
                return
            if _LAVORO['ora']:
                self.win.after(500, guarda)
            else:
                self._g356.disegna()
        self.win.after(500, guarda)


def _aggiorna_stato(self):
    self.porte = _porte()
    nomi = ['[%s] %s' % (p['id'], p['nome']) for p in self.porte]
    self.combo['values'] = nomi
    if self.var_porta.get() not in nomi:
        salvata = str(_leggi('expander_port', '')).strip().lower()
        self.var_porta.set(next((v for v, p in zip(nomi, self.porte) if p['nome'].strip().lower() == salvata), nomi[0] if nomi else ''))
    self._g356.disegna()


def _applica_scelta(self):
    _aggancia_banco()
    f = getattr(self, '_ok_chiude', None)
    if f is not None:
        f()
    else:
        self._scegli_sorgente()
        self.win.destroy()


def _centra(self):
    self.win.update_idletasks()
    w, h = self.win.winfo_reqwidth(), self.win.winfo_reqheight()
    x = max(0, (self.win.winfo_screenwidth() - w) // 2)
    y = max(10, (self.win.winfo_screenheight() - 90 - h) // 2)
    self.win.geometry('+%d+%d' % (x, y))
    try:
        self.win.transient(self.parent)
    except Exception:
        pass
    self.win.deiconify()
    self.win.lift()
    try:
        self.win.grab_set()
        self.win.focus_force()
    except Exception:
        pass


def apply():
    if _spenta() or not _versione_5312():
        return False
    try:
        import moduli.expander_gui as eg
        import moduli.expander_midi as ex
        F = eg.FinestraExpander
    except Exception as e:
        print('[356] %s' % e)
        return False
    _via_mio()
    _regolazioni()
    _prepara_banco()
    if getattr(F, '_ver356', None) == _VER:
        return True
    if not hasattr(F, '_scegli_sf2') or not hasattr(F, '_scegli_sorgente'):
        print('[356] finestra non riconosciuta')
        return False
    F._costruisci, F._aggiorna_stato, F._centra, F._g356_applica = _costruisci, _aggiorna_stato, _centra, _applica_scelta
    # chi rimette un altro banco (patch vecchie, scaricamenti lenti) non vince: si rimette prima di suonare
    if not hasattr(ex, '_g356_prima'):
        ex._g356_prima = ex.get_expander_player

    def get_expander_player(*a, **k):
        if str(_leggi('sorgente_scelta', '')) != 'sf2':
            _aggancia_banco()
        return ex._g356_prima(*a, **k)
    ex.get_expander_player = get_expander_player
    F._ver356 = _VER
    print('[356] finestra dei suoni MIDI')
    return True


def revert():
    pass


_GLIFI = {
    'regola': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABCCAAAAADRHc/9AAADXElEQVR42u1Yv2scRxT+3pvdk8A/wCA4EPgfMNikSZeAXQlSGRSC7cq9TVzYKnWIlIorE9zGlYoIhbSuctjp3NgujF24jMgRg+Cwke52530uVne72p2705zsxnjKmZtv33vf972ZG6AYivW99w9bKqgNkc1+f1Oa85o+fL+3Dj067XCd9OzAob5wi2a8FVjo0JPXagsOf9ow9y9Q/7Ki67PMd+tfhuCFz4e2MwIar6uoqID1FKAqotqYJkRFxZVf/ETjCwZKpqwJgJGARAQIUHEMIBED4IvNpAcAJeOByLMOUEsBID2nBvh+fETK9m/fJwLgDBzw7VsAzJ/e7olFRiSPVqo/OwcAWD39QyRrau0r3kiOikKSNH+5bRoZUYuOcpRBQH0rWkeU8PQXYBHhRLXHFXsovrGJxmFkRKa9v51Kbajr9jRWkLx5qOzKVP70NiUyNcN/P56tN3zfn8z/NPf3Aw6cy/0SiHOK+1UBuKKBSYFbNJ9RFqowm90h1QxAjgEA5HlTRGI2UVVVIPtmZREivAQFljcAwv/TLTcKl3/CH7uzkW4M2Bz3xvpSubBL7l6QpuBe0uf8a3xk/89hlmVZZiRpWZZl2cD22yMvOGxxf59bjbO/DpQsMa3U45DExXbvMBfiPFPwPGalpkGpVuViAshs1lRmeVymmv4z9CNGNdRpqTHos/iz/91SVt9l6aA3LSgnleIlTgCYJXd+D5wwnYn9C4AUTkQOAINDV2my9Wpl8QgphUWm4PDydw4CLEMElzaExMHj52HapMLqE+Y5n5SewVrAU4PriYUumn5yPNb+hZmOS1X8lK0HSdlr5DisC9uLaDVMxaUyHEe647Ae7LZCLblYOOWPJcSwqcY15NrrN/dTlRM6xeEGSW40DoM6a4qLFmCN5bVp1Ya5vwo/O7Ng35FxBE6dqM4kjugdLGR1xTB9F9tGqL2OtJLaSIc/J7HVNPn1WWGRSpQHj59HA4HS7QbaUTwQQro1mwOoZLZqqhP0bHGk+xRA9KcWyuvh3ECi6f03r9fGZk3mNlXeuQts/rvl/Mki8rjq86Gt4qQREepM9Ovf9XmAjEYjQjYiA7daAY1WHlxjoG1JRXcCjzLb6pxuB55xdlRS2W5Gtr73IfYh6kPlIeoj8S+myCdsRaUAAAAASUVORK5CYII=',
    'cartella': 'iVBORw0KGgoAAAANSUhEUgAAAD0AAABICAAAAABg5qJHAAAEVklEQVR42sWYXYhVVRTH/2vtfefL1BEJDAIDTSQYBEWCjESJxLCJgj5IzLKQIHyqmZEeJcoZq7eol5Q0QgXRPuhFIgIhwvIpoRT7eFAak5tp2cw9e69/D+feO+ee+zHn3pcWDAxn5nf+a6+99n/te+Gw5ti0sXNYnB6DEzTH6HUWitfhm/GRW0xsftYC9zfj7v2R6MWidQoFROIDA6c9c3jZrFjmlvDNvLqYwPTsV2poE8LS7gUAgOAn9/rYIE8y4T50jMtM80vya/cAgAXeh/baQwoAhLgwgb3OmKMtoAOd/kkA8WFCJjLJK4oFcXEGhA/jk0GlWzri5FMg4cL4ZKzjRWlgyacvKCk+jE/GWtMWp6Me3KlsTL44DRs8/GwNrybfBY3EH6nhU2nyvgsawR/BYYP4MIZxZ+xKGwilIztS9bGpqNKFtnoPcOCj0kFQfBiTMR+La/8bZkIIMzi07ToJH159K2hRbcWWD9Jz6G6Whwn48EqcKE6vXp3pfQA+jJeL0GlnWN0Bqp3m7LUidBIjNdMaJCACkUXzV42uctx5zYUAAAtom0yE0QFpPPNLFgKQ1JkOzLfv2tcQQ33vMCFZqOaisdLYcxYyzjTf0mNuDDhKcRrITQGyW3do3UP/M03plbZoUWYb9qf4u/S4036ezBTVsbjj+BevbS2/8Z3G+uuiXzptwqLy/bUzmO7/k+f/PDMyj7rHASYkIQ5wmce7SPKnoc6Lr9NZYZTwPEOwwDWdxWu0z3ZhKXnuoKlAa4fHCY0d35JRTp49ZCIAqkXTCKD9naSB9smODy27XrF77//5lLnYQd2piIiIw3bG9H5iXAuF4iWSX9+dKWqLqtXiGavCKS1YfI2zCa9uaMbnqrZntB+AUO+TbPkhHB6OJQm3f7HpXNu1H8jc5+Z+WQuFujOskIG/LVVtk/lMSEIaxhyNlecZyIQf53Ov0y0vlVwLBQQLjzKQgRtzeI3u1FLUm09/4iKAvWD33mJOdl1RU25eYdq9M0VXnhJK7HsQPdAwOXHLEVjfkysaL18EBcthvXiq8ioILG5dtvkdzLWYJUVp0zsgQBnSA62yYiWVvNRTzR13liJEvuklc5+s3GOO+s+XbWreybZcWHR0ESTKqd9da7qD82pcdXqdKSXsbzMd/I2FQRquYZkRt+XocHQIpakf2nnby+3cQWTwFyZkwm/78y+uO9O7F7YNpk70xOKGgyS27E5zSEqXHp9tW505YMMNxgbtoV9ZMX6/vPo/4usx4N+ueqpLH7g+bPy7iqfe4rD1Dybv3dZyV/cxIbO3Bh82fz5oCoCy7pwahMtGrpyvDhOh337PXEE3rTdt7H6Ph2Yszvla+iPVC1/fZ3n3s3KulA/PWiTN1qXpitP6SdvGSjIXkQw8kd+JRwMjI5vGv8duVnIf5m+NNI2Yx2YZeLY/34Mqd/3Fxm8Jro+2mG+P/Fg5s6q5zoqtF2JmYEwfWwP3H5//cxG9Jd0qAAAAAElFTkSuQmCC',
    'apri': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAAA9CAAAAAAraXDpAAACW0lEQVR42u2XvW8TQRDF3+zuBQdRgPgDgCYdooICCVcRICWhpyFVKGioLEWiIQ1JQEoHfwCioaBIARJp+GpQKmoqPqogSAKJMPHdzKM4E2Jy57uLT0h8vMKWT+Pfzs6+3Z2Dx4n7K8ZfZV+ejMMLKujCOnM0U4l0/Ctjy8Ko8iZCedIDJqTGu2S0mHMVclo1y55YRZKYwNzyc2c9T7Hv8pA5JGF+OihLkUjGvL77+fiWKVkhJ5Ixb4VG6NUQJjqmtJizJUkkY85LJL1ChIkOuzkFgfTRDtAc/K4RPMa+0ciYs0V1Dg4I6Z9ChmEaDy/e3Q/xyTRnaH1ASQJnQoDyeS0rwG0eGwYAc+/6cfjh6e33DiwhLQpYaUKYFip7MNf9tv5F0mj1pBA1KAn36gERH+sBAXT1cCB1gfCPg8h6QCqiJZatxGjrOFhDRtTWyEirxLldsK8TLgDAApOCwKKMBIs+ivwiis7tUJiyKaD2Bxqyz9QUACx1I9WYXi17APn0IwBA8H6PhiRw53FMUJbXBDx0igKJzl1B7vLl+qeVFd3K9VNORpRPR9tph2LcPgCdDb85TKlWI9WeXZ+WHGZVt0jCqazoqapTA9G5sRSDwOtNAQ+MAILo7LWoarF/qgnv0SwMy/cRzQEw173Tu7+kuiHFA8CPNirtp/xfsmm3pyhl2tGijAyjqqqjsAHPbLP2ZKMx2c57Pyg05E69xZE67jXSwUTquCCtzNrW1bHhf6P1O0EbrGXd2u6l2OAY5Ss5/cKpH5Tj5DxwaYsDy64CHmcerdpAlI1nY/DfAXkCSDrpHGABAAAAAElFTkSuQmCC',
    'tasti': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABICAAAAABwhuybAAABr0lEQVR42u2YP07DMBSHf89OBpa2EULqCL0BJ+AQXIFjsDF2R+wgroMYOlQCITaWhlKGSEnqH4PT/MXpkA5I+C1RPsefHUdxXh4URjfLlAMiXd6MoIDZMwfH8wwYL5iaYRqTcjHW15dZKCCKELSDvRyAiM6mubycQWFoGLxJGgLgxggBoRq1h+bGCBy81iUTApT1+ZdtHj9NWO+ya3LxqimwfPVtac7OUqy+e3jVZEUIxc4z7N5/KAIHr3cpRCRoD92nQyevdxn+xOBFXuRFXuRFXuRFXvQHRd3k1SIXryJonibpFmp3EQGDNOnjjhlRJw9ai8gugRat7xNNF29lcDSMo+IOVDh/X8VrQ5JmHa/e56ESNwcEUUxDsikCgKNocvpJY/h5OomOqhF/56UoaC+hShJsWSbA2rCXuxYb3EqZ8YYi3O7hThHAMuMtEuA93L9rXuRF/1wUlNtw7fMgXejiJSxEWe2HnMi60MVLaEVy3NjgxvILdHEL0SiyFLMt6iYN6OJVkeVQZR99cpFrtPdgaZaa+rkAeXB7sNLYwYp1WsWPZjrSAxYoe727+lA/JuNQCOm8Gj8AAAAASUVORK5CYII=',
    'onde': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAAA9CAAAAAAraXDpAAACyUlEQVR42u1YTUhUURT+zr3vOQMuEiOjAjUIcmOTW8NVEq0mgja1MbGQlrUOImtdy4jARTtBolaJKEIEtSratQgyIcIimVmkM753z9fCUWfGd2dG3yw9i7t4c9835/9858EiN7OqTCG6OpODBfIFppZCHhhcZ6TpYDTi+qB9ds4FglQixnUcl7UupMQBQBRE08MAAIXJPzjCmH3ZR88fbB+tivHgLI5NfvZp6zEuQWK+BtD5SV3rOZAI5HgBmSzGGbUOFCTbW5RI5G8lMRQtuD3wuI4CmortBipyQCDuHBD5gb6DRq06FqWbAwPjJdZHkC5m06iRgzAWVxgz4hREMFXvd90Kyq6YphovWGvtQp3qFMzPrhl6fOQIu8erdBau8obqVuEQ/67NofdNTk2Sj9QGQcNspgkCowCcvJgLO1buSaJGNB9muyZO+iuM8n26fOM8BcAXQ2e+ReHu7aq6eCVA/4pqtbMdR2AtRujo9GsPkFnUmBEnEBj0lal7nE3Dh8xkl5+L8yik8vR3NlN+LFKbaPWmyeaaRMb89Hcc/JKI8ic590xNXQBqG+UCAV/CmOS6aFo4+y6RlB3yEOgQ6BAoAUh2Dm8j8V+o6dkCGNcASAUQbQbEsJthoKcaNJETDEMegzYEEpUHUi71T9J629rdnlI5c59MsnK31VpefT/bdcs/RQzPfpwuXx+iBeAMYDR5HIkODzfke8LTj4CtmZhTG2yeCZMHpHFx3JDkisaxGgCWty9Hm71PfCM70TtiZWeQbxNdYefb+eLF7qpJEDTJMzWj7wQchZpaK+USap81oTWqG2PZ7NiG1u8rGteuMM2ASHJ5+aBktCZNyL4UHLKqGERaYrWJVxRHGIY8WpmqrS0l7WL+yQyNsvgyc2doP1tN27aj9u1r7dogTYFsAwwLZsnXO/cjKktt2/uBfDH9l4hiHmjXt5H/wDcerscdiIkAAAAASUVORK5CYII=',
    'giro': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABHCAAAAACB0F5OAAAE+ElEQVR42u1YTWxVRRT+5qc0LbzQhtAqtW6ARIwgxUaoKYk2JSqJLAATMeJGgxhocOHCLkjjCtiw7kZi0iYYVBLDAkoq0SgWMbSElIAQ8hKMsbzS2MZG4N2Z+Vzcn3ffffe9chV3fJub3DvzzXfPOXPmnBFIgVDOAU3rNqxd/WTzkjrh3Zst3Lo6cfl3ANqyfLCCE9JSpNBIC6x+tbezLfHhzyujpy8BysWppPMnVfIooGHXyAOStMY6R5LOWWMcSV7sawFUaZpEz/Hxs/tlBY0Ecgeuk/T8iXE445G8c7gdUNHwfSTJUw0VcuT7t0hTyRLAGvLuQC4QJbHOOc+aIg+XyxHY+CNpLGvAeeSN7b4ojUMsknS2kJAz4JXTOGuMMcZYl6A6thQa0Bhynv+ujOepUToTN4mNz479rjW81gkNjSH6RNQRjzYbv2w3KjSjhVLA34XC3APW5VpalmrAhkaWMM98/94XOi0IJbbOh+ykceTc2f6epxcFq7S+1HdymmQk2JAHUF9SVOLZUoxGWUue39MWhKdSQdwse3uEdDYyHz+BHE4QCdGYj3gMeaYXgNRKivC70grAphO+Wt+GPIgkkUJvyOMsJ7cBQonKLSiBV8ZIG3lvz2CCSGO39d9Y8uhiSIVUSAXVH9nAOU7TJRR1+18NZ3eUdkAKlMDmfMkrESLZdZd435gib3dAC9SCRtuFkMm5JJHEmjxJXl0FjQWgkDtXoUmU8krL3hfd+cE5ZWuyCAUos+TUZierjJBlj+pqAnztyrd26T+cUA7Supo80i7veUIA0pt4rYEC/xYSO6eqZJdMPApdjp4P89+IvmGxiiKZgUdY9RxV1ejKBFPlPYtZFFHZMZFK5YkL2ZwmVs3Q2Qo4zndmdX/HWNpBNd6NjDElHZ5flphEzE5kclqtHSSROcqFqJySNR4f4zH+d4hHF6sy0+vqiqQT65sr9vPdK2El/vDoHk8rXcc6smrqnE/PeTOrRDam79IPmAf8vFZxk4L76TW+db+qTMlK1+PRHFTV7GDFpFWZYinxSyY42um6MtqoylE+tTOj+3V5IN47NFfnAE6dm14gIP1qilUUWfdVRWn2kPWdKDeokz+8Ma8tYGsbWtnch93y4mChpDthG4/ncgtbWWPlBEnm15Q0RbvLhUwXViwQQ0Kj4zaLxtznpTpR1Wse890QqmZhu2M27BO6I/mBHk4zbDcNi/0Kqor3lcTio2Ff49l3IvWhjMEP6AVMlhx7GZBp/ZEAtk3G1uxNKPI4jIPxTownNgFQWoV5WEilJYDe04w1dvnGKE9HRBL90Uq0jhzZtSyQocIGcMWe835/GdpgS9JrHodQj4/Ke1YWTvZ1tQY2WNTe0z8yx1gb7nF+a4knCEijh3drmLc+azSR6/2eeq5Q+Kso6puWtzYi1meDVv/25s/aoFKRhkbntfgFgjNeLO3ZeOdvHEfbyyLX/+a5If9moekY6bmF7iKsoflUle+AgnUkizwE7Qfb9hsJqso07JE/dSFxOBxh0VjPubW+3YRCbuBujYsWZwyZ36uQjLKGUyTJfZH9FdB+5E6tG6SbHy9Ny9Fy/9nx4z3xzKKAlr5fguXjd1ok6X377uK0bCUC/5flQyEt8MLrveuaE6P/GB89cz15yxZWI0I5StjkpjIA2tZveHZlS1NDHb352ambk+NXZgChUpPeP9UX3A/QThWOAAAAAElFTkSuQmCC',
    'volume': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABBCAAAAABXib1TAAADsElEQVR42q2YW4hWVRTHf2vtPV7GyTCJsItSoWQPZllUGJEWmT0EQQSBZpD1YpEVQT1YBhFBD2UE8zIvDSYRqBVdKCgksBTSSjChDNQuQ5dpSm2GmXP2/vfwjeMMzeX7zpn1dg6H39lr7XPW+v83NBNurD8+8MZMM2pFwF6Skp4g1uJEFnyilIv0HqEGxgI3H1MhFdpVB+SwaUilpEK7a4Ais7qUk+qCIov3q8iqCTLnrj9USDVBAbZIpeqCIuftVMpqDhQn3vVyxfYrytjC7k5wv9zweQucicsTXpGSRse4qY38feO/MpYXd69K7lNuq2VCmji1UK7et6oMU//qygs6kp8taxwJb6x2czq76xOnZjZnx6kT685k9b81eVuXUtLUoMhzytJtBCB6jrcvmzm8Uj444OTFD+amOpi4vjDCm1f3eAaWHRz11sNmgSvHWc74K3pUQyr0PgFY9KuKMzFY/BgILFVzIHN/R6UK3UeAHRoaeTTph1ZAuM09mlPKxzvMfK1Gf0pNNvcQowE5nNyIPC3cqODnVpgMlspSAGXcsz0k1+ZZySsMGNPdXU+2mQHZtg645UV3itFVSDraRI0CD0naSTAg0K2izLuoADIOpcFBPdWg2k1KWX+e7xUy46SHtrR1UXbI2ve9S/NXVgK9KEztj8lBsfyUnKkCSuHDbSG57m0vDeBLMJZXACF7oS+YLroGB3GEAJdWAWXv/ZiUWY6B+G3AjPlead7ZVwALGy3gdD8wpxII9QHMblwUCWirBrJ5AAONi7YAlJVA0rUAJxofQ0c7cLoKyDV/DcH5BoFxwWyJ3iogy0/PS7JfDpLBWEqCYxVAIa15PIVsb/dHAdwI4lAFkNgSkPVvswxWxltx44tKoLk5FeH5457B7YYl2fzvvV5FVXb6jBm7Xg4ZQA+Ts/b2VJAbyTp77zj8Glng+bJ7FLK9BbnlxjZ6RES6Vebcc475P1LrVRqeIsTylnUpJOs8FfwjK8cUsrnsGlPE09wuLPvvr1vyZ3rayrPhrbVK6748e/Zn/3LBVV+PqsN3rc/+UnssGNG/vW7NshkjakQukjerRtYWlrzvAaTp0Edrz9ytqdjWT2LiAqt/HnEOk6vaBR34pKL/ks9U5ilB5kzhKgLh1dZ09iR2eMO/Y9OraGossuLIGNLkoAkrpTIeWLk7ZlE/psuvTZ+DBCJLpsPTTqPLBodHpsP3jzmJqAeCyIWNs5F3a4KGT2tKbaKux3Xj/p+GOsMk8v4/O4Ww3ycPIQYAAAAASUVORK5CYII=',
    'ok': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABICAAAAABwhuybAAAEM0lEQVR42q2Y3W8UVRjGn3PObIWyQJa4TTFRDFYlUUqXRoMhRjFYNHBBTOAGeiN+JoYmRGzChbcm6D2GkOh/4JVCYhMSvDGaFISS9EuikOK2tKxKoWTnnPfxotO6nY+dmS3vxV7M7Pzmfc5557wfCnGmjAiwqbuy/dnO0ro21O/XqhPXLl+9C2jtGPtI3DXtgOffenPn5tCNv4Z/vDAGGIlFRb0Biv1DdZK01omQpIizliTrQ/1FwKh0jgHKp26Q9K0wZGJ9kpOflQCT7s7ak1OkjVKWWJb84xMvxSkNHBghfccm5nzyl9cAnczxsOEs6QtTTHzyy8eS5XnovU7nmMGc48/PwUviHJ6nz4zmc7YvnuRhgLTMbJa2P47kYZBOmMOc8P0oycNx2lwcUhyPhkkGh3JzSHF278q90+hZyLZdYXVzzzTGk9LF0Tzr3Ljiv7Y1xLjBuez7Ho6Cr/4XZ7CvVQ7Fyu4lktJrxsW1CKLllYJWwc5/2rJDJC0/XowBpUozrTtEOpnaoBQ0DD8qO42WTbsnPqABlFp3czUOkU7+bFdKGx58UvI4xPDJr+WpgzTQuCg21/cVCV0rF6GBrnqOb8yRt2sMPyD1LmjsL7jMspyuvrNt2xdKQpcL+wH8kP0rs7z9AgB8F3rE8ntg0zQlO+dFFFSb924ogIXVkrejAyqjLlPtG/F80G6N5P2OHl2By8qZ7hvxLIy/9UOGMpFTFd2N7JxrnoVxWy48zoiI7fiJLtv6THfDAwy2jEd3x/ESfs+01pYzPQFnIuaoEE5iNg4kEuFUljkx0SKcxcPY969MKZZ3Ksm6SJILcHH8+r9scNTyzs4muhZXKQbk+HXX5mP/LG+C5WxvM10B6GFU13kAeOXvgNTAGU/+mhaii+3zPdOmCti96JPj3EtpuiicjW6/z89RADy8eo9uJSfRH+FkNCBFpjphAA+vz7POuy+n66LjJXwbue84XF4kvXGPc7tSdZG0/AYnoi+yy6S+sV3pukhansCe2IR+uQwDaLRDp+oiSdkTf7D5gU864Ew0T8XCainhqF0iqQy6gqMWA7FvW1KXRRd9DiAxHfkcLqOgC6m6gnSUnCB9DncAeDrVnyBBejiS8E/L8aOVY7fSs5XlEXjNigjX8Nu0iLjZrpSmuX8mnDmXqwMHl15giDrzwPBRFFozJaWgQVM7neBSJhN1uma4+mLUydiaoBhdVXlMn/saC+1VFOznGroRpYujdK3VxqNFrR5BU+Me9KxskltssywPhVvklho/y+NxLeRgTpJYDsY3tXmbYw4ktdn52vX5w8mNf54BwvXeJA7gYWPmkcbZjcmcHEOWkQNNhyxZxz5TJ9emz6LSB1E3TpXTB1HBaGx9s9HY+tjRWPKw7u29McO6ofNJwzrVbHy4o6e7q7NULMCfr1Unr175rcn48D/grQ4KoNwoUwAAAABJRU5ErkJggg==',
    'giu': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAAAnCAAAAACJJFEUAAABpUlEQVR42q3UzU5aURiF4few97wzBy2l/ra0RIJGYgi3pXfk1ThpR2IwGAyKEgQkDs93XB1QQkTg/PW7gCfv2oMN5/1IOS/qn8OZ/sudBZNPKpD33oJpYIWA/Ke3wmUQ5Xei4JLaRPkfW+MaNKd5pUjTJniaL/mkSC9NPHgaE1l2xzRp4AE8jXF2yTT+54DndJx1XaTR6dwBT32Urck0qi8c8NSfs0im53cOeE6G6SXT8OS9A57j1JJpeLzsgOdokE4yDY4+OuCppZJMg9oqBzzVp+SS6am62gFP9TGpZHpc64DnsJ9MMvUP1zvgqTwkkUwPlU0OOCr38ZLpvoLb/Nd5fvXiJFPv5+aemVSOkUy9crwDjvLdJsl0V47bNW/6sUEydb8n6Zk1HXTXSabuQbKembR/u1oy3e4nd8Czt1IydfaS7po37XY+SqbOTpqembRzsyyZblI74Nhekkzt7fQOOL61FS6cUO1SFgccpeuFFOo6owOOUmu+ztT6mtUBR7E1awrVKmZ3wFG8UiiFusrlgOPLH0n6/TmfA46ti9fXi61Y5y+C1X5TrdyrWQAAAABJRU5ErkJggg==',
}


try:
    apply()
except Exception as _e:
    print('patch 356: %s' % _e)
