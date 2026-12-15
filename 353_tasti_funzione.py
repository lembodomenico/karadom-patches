# 353 - tasti della maschera principale: riquadro scuro, bordo luminoso, icona e nome

_VER = 37
A_CALDO = True

# sigla -> (nome, nome inglese, colore del bordo, colori "da fermo" usati da KaraDom, fila)
_TASTI = {
    'SMP': ('Jingle', 'Jingle', '#22f03c', ('#28a745',), 'alto'),
    'OVT': ('Testo', 'Text', '#ff9800', ('#e67e22',), 'alto'),
    'OVF': ('Immagine', 'Image', '#ff30e6', ('#9c27b0',), 'alto'),
    'MIM': ('Mixer', 'Mixer', '#fff000', ('#dc3545',), 'alto'),
    'KMN': ('Monitor', 'Monitor', '#00f0ff', ('#17a2b8',), 'alto'),
    'REC': ('Registra', 'Record', '#ff0022', ('#b91c1c', '#7f1d1d'), 'alto'),
    'SOT': ('Sottofondo', 'Background', '#00d99a', ('#6366f1',), 'alto'),
    'ASS': ('Assistenza', 'Support', '#a3acff', ('#6366f1',), 'alto'),
    'PB': ('Piano bar', 'Piano bar', '#e8eef8', ('#4a4a4a',), 'alto'),
    'AUT': ('Auto', 'Auto', '#ffa592', ('#4a4a4a',), 'alto'),
    'SCA': ('Scaletta', 'Setlist', '#1c64ff', ('#0078d7',), 'basso'),
    'YTD': ('YouTube', 'YouTube', '#ff6233', ('#ff0000',), 'basso'),
    'PRE': ('Richieste', 'Requests', '#d8b04a', ('#555555',), 'basso'),
    'DDB': ('Svuota', 'Clear', '#ff3d8b', ('#dc3545',), 'basso'),
    'DJS': ('DJ', 'DJ', '#7a1cff', ('#8b5cf6',), 'basso'),
    'PBS': ('Piano bar', 'Piano bar', '#e8eef8', ('#4a4a4a',), 'sinistra'),      # le copie in basso di PB e AUT
    'AUS': ('Auto', 'Auto', '#ffa592', ('#4a4a4a',), 'sinistra'),
    'SYT': ('Sync Text', 'Sync Text', '#b4f000', ('#16a34a',), 'sinistra'),
    'EDT': ('Editor Timestamp', 'Timestamp Editor', '#c868ff', ('#d97706',), 'sinistra'),
    'ASR': ('Assistenza remota', 'Remote support', '#18a8ff', ('#0284c7',), 'sinistra'),
}
# colore del nome a tasto fermo (acceso = bianco)
_SCRITTE = {
    'SMP': '#64f476', 'OVT': '#ffb74c', 'OVF': '#ff93f2', 'MIM': '#fff44c', 'KMN': '#4cf4ff', 'REC': '#ff99a7',
    'SOT': '#4ce4b8', 'ASS': '#bfc5ff', 'PB': '#eff3fa', 'AUT': '#ffc0b3',
    'SCA': '#89aeff', 'YTD': '#ff9f83', 'PRE': '#e4c880', 'DDB': '#ff9ac3', 'DJS': '#ba89ff',
    'PBS': '#eff3fa', 'AUS': '#ffc0b3', 'SYT': '#caf44c', 'EDT': '#dda3ff', 'ASR': '#5dc2ff',
}
# icona del tasto (stessa serie per tutti) e sua tinta, dall'alto in basso
_DISEGNI = {
    'SMP': ('music-notes', '#d7fcdc', '#3df253'), 'OVT': ('text-aa', '#ffecd1', '#ffa41f'),
    'OVF': ('image', '#ffdafa', '#ff49e9'), 'MIM': ('sliders-horizontal', '#fffcd1', '#fff21f'),
    'KMN': ('monitor', '#d1fcff', '#1ff2ff'), 'REC': ('record', '#ffd1d7', '#ff1f3d'),
    'SOT': ('speaker-high', '#d1f8ed', '#1fdea6'), 'ASS': ('headset', '#eef0ff', '#aeb6ff'),
    'PB': ('martini', '#fbfcfe', '#ebf0f9'), 'AUT': ('magic-wand', '#ffefeb', '#ffb09f'),
    'SCA': ('list-bullets', '#d6e3ff', '#3777ff'), 'YTD': ('youtube-logo', '#ffe3da', '#ff754b'),
    'PRE': ('bell-ringing', '#f8f1de', '#ddb960'), 'DDB': ('trash', '#ffdcea', '#ff5499'),
    'DJS': ('vinyl-record', '#e7d6ff', '#8a37ff'),
    'PBS': ('martini', '#fbfcfe', '#ebf0f9'), 'AUS': ('magic-wand', '#ffefeb', '#ffb09f'),
    'SYT': ('subtitles', '#f2fcd1', '#bdf21f'), 'EDT': ('timer', '#f5e4ff', '#cf7aff'),
    'ASR': ('lifebuoy', '#d5efff', '#34b2ff'),
}
# tasti rapidi in piccolo sotto i nomi (False = come prima)
_CON_RAPIDI = True
_RAPIDI = {'SMP': 'F1', 'OVT': 'F2', 'OVF': 'F3', 'MIM': 'F4', 'KMN': 'F5', 'REC': 'F6', 'SOT': 'F7', 'ASS': 'F8',
           'PB': 'F9', 'AUT': 'F10', 'SCA': 'F11', 'YTD': 'F12', 'PRE': 'Ctrl+F1', 'DDB': 'Ctrl+F2', 'DJS': 'Ctrl+F3',
           'SCAMBIO': 'Ctrl+F5', 'SYT': 'Ctrl+F6', 'EDT': 'Ctrl+F7', 'ASR': 'Ctrl+F8', 'PBS': 'F9', 'AUS': 'F10'}
_NUOVI = {k: v.replace('Ctrl+', 'Control-') for k, v in _RAPIDI.items() if k not in ('PBS', 'AUS')}     # S, Ctrl+K e Home restano
_VIVI = {}
_RAPIDI_LETTORE = ('O', ('Spazio', 'Space'), 'Z', 'R', 'F', 'Q', '', '', ('Pag\u2193', 'PgDn'), ('Pag\u2191', 'PgUp'))
_FONDO = '#01040c'
_BORDO_LETTORE = '#6f97ff'
_CACHE = {}
_PIL = {}
_ATTIVA = [True]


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
    for dove, come in (('moduli.versione', 'APP_VERSION'), ('moduli.ui', 'APP_VERSION'),
                       ('moduli.updater', 'CURRENT_VERSION')):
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
        return str(Database.get_config('patch_353', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _inglese():
    try:
        from moduli import i18n
        return str(getattr(i18n, '_current_language', 'it')).lower().startswith('en')
    except Exception:
        return False


def _sigla(testo):
    t = (testo or '').strip()
    if t.startswith('\U0001f6e0'):
        return 'ASS'
    if t == 'PB':
        return 'PB'
    s = t[:3].strip().upper()
    return s if s in _TASTI else None


def _nome(s):
    if s == 'ASR' and _CORTO[0] == 2:
        return 'Remote' if _inglese() else 'Remota'
    if s in _BREVI and _CORTO[0]:
        return _BREVI[s][1 if _inglese() else 0]
    return _TASTI[s][1 if _inglese() else 0]


def _rgb(c):
    c = c.lstrip('#')
    if len(c) == 3:
        c = ''.join(x * 2 for x in c)
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def _chiaro(c):
    r, g, b = _rgb(c)
    return 0.299 * r + 0.587 * g + 0.114 * b >= 140


def _misto(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def _rgb_di(w, colore, ripiego=(6, 12, 28)):
    try:
        return tuple(v // 256 for v in w.winfo_rgb(colore))
    except Exception:
        return ripiego


def _metti_cache(chiave, valore):
    if len(_CACHE) > 600:
        _CACHE.clear()
    _CACHE[chiave] = valore
    return valore


def _sfuma(im, r):
    try:
        from PIL import ImageFilter
        return im.filter(ImageFilter.GaussianBlur(r))
    except Exception:
        from PIL import Image
        k = max(2, int(r * 1.6))
        return im.resize((max(1, im.width // k), max(1, im.height // k)), Image.BOX).resize(im.size, Image.BICUBIC)


def _riquadro(w, h, colore, barra, forza, acceso, lampo, m, raggio):
    """Il riquadro: alone, interno quasi nero, bordo sottile piu' chiaro al centro dei lati lunghi."""
    from PIL import Image, ImageDraw
    Z = 3
    W, H, M = w * Z, h * Z, m * Z
    R = raggio * Z
    col = _rgb(colore)
    box = (M, M, W - M - 1, H - M - 1)
    sp = max(Z, int(round(h * Z * (0.046 if acceso else 0.036))))
    im = Image.new('RGB', (W, H), barra)

    linea = Image.new('L', (W, H), 0)
    ImageDraw.Draw(linea).rounded_rectangle(box, R, outline=255, width=sp)
    k = min(1.35, (1.35 if acceso else 0.95) + 0.4 * forza)
    alone = _sfuma(linea, M * 0.62).point([min(255, int(v * 2.3 * k)) for v in range(256)])
    im.paste(Image.new('RGB', (W, H), col), (0, 0), alone)

    dentro = Image.new('L', (W, H), 0)
    ImageDraw.Draw(dentro).rounded_rectangle(box, R, fill=255)
    base = _rgb(_FONDO)
    tinta = 0.50 + 0.12 * forza + (0.22 if acceso else 0.0)
    # i colori molto luminosi hanno l'interno piu' scuro: il nome resta leggibile
    lum = sum(k * (v / 255.0) ** 2.2 for k, v in zip((0.2126, 0.7152, 0.0722), col))
    tinta *= min(1.0, (0.20 / max(0.01, lum)) ** 0.42)
    colonna = Image.new('RGB', (1, H))
    for y in range(H):
        t = y / float(H - 1)
        q = 0.85 if lampo else tinta * (0.42 + 0.58 * t ** 1.3)
        colonna.putpixel((0, y), _misto(base, col, q))
    im.paste(colonna.resize((W, H)), (0, 0), dentro)

    # bordo: colore del tasto, schiarito verso il centro in alto e in basso
    riga = Image.new('RGB', (W, 1))
    chiaro = 0.70 if acceso else 0.60
    for x in range(W):
        d = abs(x / float(W - 1) - 0.5) * 2
        b = chiaro * max(0.0, 1 - d * 1.15) ** 1.3 + (0.40 if acceso else 0.22) + 0.25 * forza
        riga.putpixel((x, 0), _misto(col, (255, 255, 255), 1.0 if lampo else min(0.95, b)))
    im.paste(riga.resize((W, H)), (0, 0), linea)

    if acceso or forza > 0.5:
        # punto di luce al centro del lato basso, come sul tasto scelto
        punto = Image.new('L', (W, H), 0)
        lx, ly = int(W * 0.17), max(2, int(sp * 0.45))
        yb = H - M
        ImageDraw.Draw(punto).ellipse((W // 2 - lx, yb - ly, W // 2 + lx, yb + ly), fill=255)
        punto = _sfuma(punto, sp * 0.55)
        im.paste(Image.new('RGB', (W, H), _misto(col, (255, 255, 255), 0.75)), (0, 0), punto)
    return im.resize((w, h), Image.LANCZOS)


def _glifo(nome, tinta=None):
    """Disegno della serie di icone: bianco, di un colore, o sfumato dall'alto in basso."""
    import base64
    import io
    from PIL import Image
    a = Image.open(io.BytesIO(base64.b64decode(_GLIFI[nome]))).convert('L')
    if tinta is None or isinstance(tinta, str):
        im = Image.new('RGBA', a.size, _rgb(tinta or '#ffffff') + (255,))
    else:
        c = Image.new('RGB', (1, a.height))
        for y in range(a.height):
            c.putpixel((0, y), _misto(_rgb(tinta[0]), _rgb(tinta[1]), y / float(a.height - 1)))
        im = c.resize(a.size).convert('RGBA')
    im.putalpha(a)
    return im


def _icona_pil(s, contrasto=None):
    """Immagine RGBA dell'icona, ritagliata sul disegno."""
    chiave = (s, contrasto)
    if chiave in _PIL:
        return _PIL[chiave]
    im = None
    try:
        from PIL import Image
        nome, su, giu = _DISEGNI[s]
        im = _glifo(nome, None if contrasto else (su, giu))
    except Exception as e:
        print('[353] icona %s: %s' % (s, e))
        im = None
    _PIL[chiave] = im
    return im


def _incolla_icona(im, ic, cx, cy, lw, lh):
    from PIL import Image
    if ic is None:
        return
    k = min(lw / float(ic.width), lh / float(ic.height))
    ic = ic.resize((max(1, int(round(ic.width * k))), max(1, int(round(ic.height * k)))), Image.LANCZOS)
    im.paste(ic, (int(round(cx - ic.width / 2.0)), int(round(cy - ic.height / 2.0))), ic)


def _carattere(w, fila, altezza, largo):
    """Stessa misura di scritta per tutta la fila: la piu' grande con cui entra il nome piu' lungo."""
    import tkinter.font as tkfont
    if fila == 'sinistra':
        fila = 'basso'
    chiave = ('font', fila, altezza, largo, _inglese())
    if chiave not in _CACHE:
        def prova():
            nomi = [_nome(s) for s in _TASTI if _TASTI[s][4] == fila or (fila == 'basso' and _TASTI[s][4] == 'sinistra')]
            px = max(6, int(round(altezza * 0.245)))
            while True:
                f = tkfont.Font(root=w, family='Segoe UI', size=-px, weight='bold')
                lungo = max(f.measure(n) for n in nomi)
                if px <= 6 or largo is None or lungo <= largo:
                    return px, lungo
                px -= 1
        _CORTO[0] = 1
        r = prova() + (1,)
        if fila == 'basso' and r[0] < altezza * 0.19:          # troppo piccola: il nome piu' lungo si accorcia
            _CORTO[0] = 2
            r = prova() + (2,)
        _metti_cache(chiave, r)
    r = _CACHE[chiave]
    if fila == 'basso':
        _CORTO[0] = r[2]
    return r[:2]


def _largo_rapido(w, fila, utile, largo):
    """Tasti rapidi: la stessa misura per tutta la fila."""
    import tkinter.font as tkfont
    if fila == 'sinistra':
        fila = 'basso'
    chiave = ('rapidi', fila, utile, largo, _inglese())
    if chiave not in _CACHE:
        px = max(7, int(round(utile * 0.27)))
        while px > 6:
            f = tkfont.Font(root=w, family='Segoe UI', size=-px, weight='bold')
            if max(f.measure(_rapido(s)) for s in _TASTI if _TASTI[s][4] == fila or (fila == 'basso' and _TASTI[s][4] == 'sinistra')) <= largo:
                break
            px -= 1
        _metti_cache(chiave, px)
    return _CACHE[chiave]


def _misure(self, s):
    """Le due barre si alzano e i tasti le riempiono: sopra e sotto stessa altezza e stessa larghezza."""
    fila = _TASTI[s][4]
    bar = self.master.master
    q = _quanto(self, bar, fila)
    _alza_barra(bar, (1.32 if fila == 'alto' else 1.46 * _CORNICE) * q, fila)
    w, h = _misura_a(self, bar, fila, q)
    if fila == 'basso' and getattr(bar, '_g353_wb', None):
        w = min(w, bar._g353_wb)
    return w, h


def _misura_a(self, bar, fila, q):
    """Misura del tasto con la barra stretta di q (1 = piena)."""
    w0, h0 = [v * q for v in self._g353_mis0]
    barra = getattr(bar, '_g353_h0', 0) * q
    if fila == 'alto':
        h = max(h0, barra - 2) if barra else h0
        m = max(3, int(round(h * 0.075)))
        _px, lungo = _carattere(self, fila, int(h - 2 * m), None)
        w = max(w0, lungo + 2 * m + max(10, int(h * 0.26)))
        if barra:
            h = int(round(barra * 1.32)) - 2
        largo = 0.0485
    else:
        w, largo = w0 * 1.42 / 1.16, 0.0535
        h = max(h0, int(round(barra * 84 / 92.0))) if barra else h0
    n = int(round(w * 1.16))
    return int(max(w if fila == 'alto' else w0, min(n, int(_finestra(self) * largo * (q if fila == 'basso' else 1))))), int(h)


def _tasti_di(posto):
    import moduli.glow_button as gb
    return [c for c in posto.winfo_children() if isinstance(c, gb.GlowButton) and c.winfo_manager() and
            getattr(c, '_g353_mis0', None) is not None and _sigla(c._text)]


def _quanto(self, bar, fila):
    """Di quanto si stringe la barra perche' tutto ci stia: 1 se lo spazio basta."""
    try:
        if not hasattr(bar, '_g353_h0'):
            bar._g353_h0 = int(str(bar.cget('height')))
        larga = _finestra(self)
        tasti = _tasti_di(self.master) or [self]
        chiave = (_VER, larga, len(tasti), _inglese(), tuple(c._g353_mis0 for c in tasti), getattr(self.winfo_toplevel(), '_g353_sx', ()))
        if getattr(bar, '_g353_q', (None,))[0] == chiave:
            return bar._g353_q[1]
        q = (_stretto_alto if fila == 'alto' else _stretto_basso)(bar, tasti, larga)
        bar._g353_q = (chiave, q)
        return q
    except Exception as e:
        print('[353] spazio: %s' % e)
        return 1.0


def _aria(c):
    if c.winfo_manager() != 'pack':
        return 0
    v = [int(x) for x in str(c.pack_info().get('padx', 0)).replace('(', '').replace(')', '').replace(',', ' ').split()]
    return sum(v) if len(v) > 1 else v[0] * 2


_CORNICE = 112 / 104.0     # la barra in basso ha in piu' il bordo dei tre riquadri


def _stretto_basso(bar, tasti, larga):
    def serve(q):
        k = bar._g353_h0 * 1.46 * q / 104.0
        n = 0
        for c in tasti:
            p = getattr(c, '_g353_pad', None)
            n += _misura_a(c, bar, 'basso', q)[0] + 2 * (max(1, p // 2) if p is not None else max(1, _aria(c) // 4))
        return k, n
    sx_ = getattr(bar.winfo_toplevel(), '_g353_sx', ())
    bar._g353_wb, bar._g353_n = None, min(3, len([s for s in sx_ if s in _MENU]))
    if len(sx_) > bar._g353_n:
        # anche Piano bar e Auto in basso: tasti tutti uguali, larghi quanto serve perche' la riga sia piena
        for q in [1 - i * 0.02 for i in range(26)]:
            k, n = serve(q)
            u = k
            pieno, h = _misura_a(tasti[0], bar, 'basso', q)
            fuori = n - sum(_misura_a(c, bar, 'basso', q)[0] for c in tasti)
            w = int((larga - 704 * u - fuori - (len(sx_) - 1) * 5 * u) / (len(tasti) + len(sx_)))
            m = max(3, int(round(h * 0.075)))
            if w >= pieno * 0.84 and _carattere(bar, 'basso', h - 2 * m, min(w, pieno) - 2 * m - 2)[0] >= 9:
                bar._g353_wb, bar._g353_n = min(w, pieno), len(sx_)
                return q
    # prima si prova a tenere play al centro esatto, poi basta che ci stia tutto
    for giro, quanti in ((0, 11), (1, 11), (2, 33)):
        for q in [1 - i * 0.02 for i in range(quanti)]:
            k, n = serve(q)
            sx = 3 * _misura_a(tasti[0], bar, 'basso', q)[0] + 46 * k      # il riquadro a sinistra coi suoi tre tasti
            if giro == 0 and larga / 2.0 + 284 * k + n <= larga and larga / 2.0 - 396 * k - sx >= 0:
                return q
            if giro == 1 and 690 * k + n + sx <= larga:
                return q
            if giro == 2 and 678 * k + n <= larga:
                return q
    return 0.34


def _scritte_alto(bar):
    """I tempi (a colonne) e l'orologio della barra in alto, con il carattere di partenza."""
    gruppi = []
    for g in bar.winfo_children():
        if any(hasattr(c, '_bw') for c in g.winfo_children()):
            continue
        for w in [g] + g.winfo_children():
            et = [c for c in w.winfo_children() if c.winfo_class() == 'Label' and str(c.cget('text'))]
            if et and any(_quale(str(c.cget('text')).strip()) for c in et):
                gruppi.append(et)
    for et in gruppi:
        for c in et:
            if not hasattr(c, '_g353_f0'):
                import tkinter.font as tkfont
                a = tkfont.Font(root=c, font=c.cget('font')).actual()
                c._g353_f0 = (a['family'], int(a['size']), a['weight'])
    return gruppi


def _corpo(c, q):
    f, n, p = c._g353_f0
    return (f, (1 if n > 0 else -1) * max(5, int(round(abs(n) * q))), p)


def _stretto_alto(bar, tasti, larga):
    import tkinter.font as tkfont
    gruppi = _scritte_alto(bar)
    fissi = sum(_aria(g) for g in bar.winfo_children() if g.winfo_manager() == 'pack') + 10
    fissi += sum(_aria(et[0].master) for et in gruppi if et[0].master.master is not bar)
    gialla, riserva = getattr(bar.master, 'temporal_progress_frame', None), 0
    if gialla is not None:
        if not hasattr(gialla, '_g353_w0'):
            gialla._g353_w0 = int(str(gialla.cget('width')))
        fissi += _aria(gialla.master)
        riserva = int(gialla._g353_w0 * 0.22)

    def serve(q, tutto):
        n = fissi + sum(_misura_a(c, bar, 'alto', q)[0] + _aria(c) for c in tasti) + (riserva if tutto == 0 else 24)
        for et in gruppi:
            if tutto == 2 and _minore(et):
                continue
            col = 0
            for c in et:
                f = tkfont.Font(root=c, font=_corpo(c, q))
                testo = str(c.cget('text')).strip()
                col = max(col, f.measure(testo) + 8 + (int(f.metrics('linespace') * 1.05) + 4 if _quale(testo) else 0))
            n += col
        return n
    # prima si stringe; sugli schermi minuscoli cede il posto la barra gialla, poi Signature e Current
    for tutto, quanti in ((0, 16), (1, 21), (2, 26)):
        for q in [1 - i * 0.02 for i in range(quanti)]:
            if serve(q, tutto) <= larga:
                bar._g353_via = tutto == 2
                return q
    bar._g353_via = True
    return 0.5


def _minore(et):
    return any(str(c.cget('text')).strip() in ('Signature', 'Current') for c in et)


def _stringi_scritte(bar):
    """Tempi e orologio seguono la barra; la barra gialla del MIDI prende il posto che resta."""
    q = getattr(bar, '_g353_q', (None, 1.0))[1]
    gruppi = _scritte_alto(bar)
    for et in gruppi:
        for c in et:
            if getattr(c, '_g353_fq', 1.0) == q:
                continue
            c._g353_fq = q
            type(c).configure(c, font=_corpo(c, q))
            g = getattr(c, '_g353_et', None)
            if g:
                _vesti_etichetta(c, g[1])
    gialla = getattr(bar.master, 'temporal_progress_frame', None)
    for et in gruppi:
        col = et[0].master
        if _minore(et) and gialla is not None:
            if getattr(bar, '_g353_via', False) and col.winfo_manager():
                col._g353_pack = col.pack_info()
                col.pack_forget()
            elif not getattr(bar, '_g353_via', False) and not col.winfo_manager() and hasattr(col, '_g353_pack'):
                col.pack(side='left', padx=col._g353_pack.get('padx', 0), before=gialla.master)
    if gialla is not None and gruppi:
        bar.update_idletasks()
        posto = gialla.master.master
        if posto.winfo_reqheight() > int(str(bar.cget('height'))):
            bar.configure(height=posto.winfo_reqheight())
        usato = sum(g.winfo_reqwidth() + _aria(g) for g in bar.winfo_children() if g is not posto and g.winfo_manager() and
                    g is not getattr(getattr(bar.master, 'filename_label', None), 'master', None))
        usato += sum(g.winfo_reqwidth() + _aria(g) for g in posto.winfo_children() if g is not gialla.master and g.winfo_manager()) + _aria(posto)
        largo = max(24, min(gialla._g353_w0, _finestra(bar) - usato - _aria(gialla.master) - 8))
        if int(str(gialla.cget('width'))) != largo:
            gialla.configure(width=largo)


def _adatta(sca):
    """La finestra cambia larghezza (o compare un tasto): si rifanno i conti."""
    r = sca.winfo_toplevel()

    def rifai():
        r._g353_dopo = None
        try:
            if not _ATTIVA[0] or not sca.winfo_exists():
                return
            prima = _PIU[0]
            _rimisura(sca)
            _lettore(sca)
            if _PIU[0] != prima:
                _ridisegna_scaletta()
        except Exception as e:
            print('[353] adatta: %s' % e)

    def cambia(e):
        if e.widget is not r and e.widget is not sca.master:
            return
        ora = (r.winfo_width(), len(sca.master.winfo_children()), len(_tasti_di(sca.master)))
        if getattr(r, '_g353_largo', None) == ora:
            return
        r._g353_largo = ora
        if getattr(r, '_g353_dopo', None):
            r.after_cancel(r._g353_dopo)
        r._g353_dopo = r.after(150, rifai)
    if not hasattr(r, '_g353_cambia'):
        r.bind('<Configure>', lambda e: r._g353_cambia(e), add='+')
    r._g353_cambia = cambia


def _rimisura(qui):
    """A finestra aperta: misure definitive e fila in basso piu' stretta fra un tasto e l'altro."""
    import tkinter as tk
    import moduli.glow_button as gb
    alto = None
    _suggerimenti(qui.winfo_toplevel())
    qui.winfo_toplevel()._g353_sx = _a_sinistra(qui.winfo_toplevel())
    for c in list(_figli(qui.winfo_toplevel())):
        try:
            if not isinstance(c, gb.GlowButton) or getattr(c, '_g353_mis0', None) is None:
                continue
            s = _sigla(c._text)
            if s is None or _TASTI[s][4] == 'sinistra':
                continue
            mis = _misure(c, s)
            if mis != (c._bw, c._bh):
                c._bw, c._bh = mis
                tk.Canvas.configure(c, width=mis[0], height=mis[1])
                c._draw(c._t)
            if _TASTI[s][4] == 'basso' and c.winfo_manager() == 'pack':
                if not hasattr(c, '_g353_pad'):
                    c._g353_pad = int(str(c.pack_info().get('padx', 0)).split()[0])
                c.pack_configure(padx=max(1, c._g353_pad // 2))
            if _TASTI[s][4] == 'alto':
                alto = c.master.master
        except Exception as e:
            print('[353] misure: %s' % e)
    if alto is not None:
        _stringi_scritte(alto)


def _finestra(w):
    """Larghezza su cui fare i conti (all'avvio la finestra non ha ancora la sua)."""
    r = w.winfo_toplevel()
    n = r.winfo_width()
    return n if n > 200 else r.winfo_screenwidth()


_PIU = [0]     # di quanto e' cresciuta la barra in basso


def _alza_barra(bar, k, fila):
    """Altezza originale della barra; la barra diventa k volte piu' alta."""
    try:
        if not hasattr(bar, '_g353_h0'):
            bar._g353_h0 = int(str(bar.cget('height')))
        alta = int(round(bar._g353_h0 * k))
        if int(str(bar.cget('height'))) != alta:
            bar.configure(height=alta)
        if fila == 'basso':
            # la scaletta finisce dove comincia la barra (KaraDom la tiene a 90 punti fissi dal fondo)
            p = str(bar.pack_info().get('pady', 0)).replace('(', '').replace(')', '').replace(',', ' ').split()
            _PIU[0] = alta + int(p[-1]) - 8 - 90
        return bar._g353_h0
    except Exception:
        return 0


def _su_fondo(fondo):
    """Nero o bianco: quello che si legge meglio su quel fondo."""
    v = [x / 255.0 for x in _rgb(fondo)]
    v = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in v]
    return '#000000' if .2126 * v[0] + .7152 * v[1] + .0722 * v[2] > .179 else '#ffffff'


def _disegna(self, s, t, lampo):
    w, h = self._bw, self._bh
    if w < 12 or h < 12:
        return
    _it, _en, colore, fermi, fila = _TASTI[s]
    attuale = str(self._color or '').lower()
    acceso = bool(self._color_overridden and attuale and attuale not in fermi)
    if acceso and self._hc:
        # col contrasto elevato il tema assegna il proprio fondo a tutta la fila: non e' uno stato
        r, g, b = _rgb(attuale)
        acceso = max(r, g, b) > 60 and attuale != str(self._hc_colors.get('button_face', '')).lower()
    if acceso:
        import moduli.glow_button as gb
        colore = gb.vivify(self._color)
    passo = 5 if lampo else int(round(max(0.0, min(1.0, (t - 0.55) / 0.45)) * 4))
    hc = bool(self._hc)
    su = bool(self._hover or lampo)
    m = max(3, int(round(h * 0.075)))
    raggio = max(4, int(round(h * 0.11)))
    utile = h - 2 * m
    px, _lungo = _carattere(self, fila, utile, w - 2 * m - (6 if fila == 'alto' else 2))
    chiave = (s, w, h, colore, acceso, (su if hc else passo), hc, _nome(s), px, self._g353_barra)
    if getattr(self, '_g353_ora', None) == chiave and self.find_withtag('g353'):
        return
    faccia, scritta = None, '#ffffff'
    c = self._hc_colors
    if hc:
        if su:
            faccia, scritta = c.get('highlight_bg', '#0000ff'), c.get('highlight_text', '#ffffff')
        elif acceso:
            faccia = self._color
            scritta = _su_fondo(faccia)
        else:
            faccia, scritta = c.get('button_face', '#000000'), c.get('button_text', '#ffffff')
    elif not acceso and not lampo:
        scritta = _SCRITTE.get(s, '#ffffff')
    # icona, nome e tasto rapido: un blocco solo, al centro del riquadro (maiuscole alte 0,7 della misura)
    rapido = _rapido(s) if _CON_RAPIDI else ''
    pr = _largo_rapido(self, fila, utile, w - 2 * m - 12) if rapido else 0
    spazio, sotto = utile * 0.07, utile * 0.105
    resto = 0.7 * px + spazio + ((0.7 * pr + sotto) if rapido else 0)
    hi = min(utile * 0.50, utile * 0.85 - resto)
    su0 = m + (utile - hi - resto) / 2.0
    foto = _CACHE.get(chiave)
    if foto is None:
        from PIL import Image, ImageDraw, ImageTk
        barra = _rgb_di(self, self._g353_barra)
        if hc:
            Z = 3
            im = Image.new('RGB', (w * Z, h * Z), barra)
            ImageDraw.Draw(im).rounded_rectangle((2 * Z, 2 * Z, (w - 2) * Z - 1, (h - 2) * Z - 1), raggio * Z,
                                                 fill=_rgb(faccia), outline=_rgb(c.get('window_text', '#ffffff')),
                                                 width=2 * Z)
            im = im.resize((w, h), Image.LANCZOS)
            ic = _icona_pil(s, 'w' if _chiaro(scritta) else 'k')
            if ic is not None:
                tinta = Image.new('RGBA', ic.size, _rgb(scritta) + (255,))
                tinta.putalpha(ic.getchannel('A'))
                ic = tinta
        else:
            im = _riquadro(w, h, colore, barra, min(passo, 4) / 4.0, acceso, bool(lampo), m, raggio)
            ic = _icona_pil(s)
        _incolla_icona(im, ic, w / 2.0, su0 + hi / 2.0, (w - 2 * m) * 0.62, hi)
        foto = _metti_cache(chiave, ImageTk.PhotoImage(im, master=self))
    self.delete('all')
    self._icon_ref = foto
    yn = int(round(su0 + hi + spazio + 0.35 * px - 0.064 * px))
    self.create_image(0, 0, image=foto, anchor='nw', tags='g353')
    if not hc:
        self.create_text(w // 2 + 1, yn + 1, text=_nome(s), fill='#000000',
                         font=('Segoe UI', -px, 'bold'), tags='g353')
    self.create_text(w // 2, yn, text=_nome(s), fill=scritta,
                     font=('Segoe UI', -px, 'bold'), tags='g353')
    if rapido:
        self.create_text(w // 2, int(round(su0 + hi + spazio + sotto + 0.7 * px + 0.35 * pr - 0.064 * pr)), text=rapido, fill=scritta if hc else '#ffffff',
                         font=('Segoe UI', -pr, 'bold'), tags='g353')
    self._g353_ora = chiave


def _draw(self, t=0.55, flash=False):
    import moduli.glow_button as gb
    G = gb.GlowButton
    if self._text == 'MIX' and _ATTIVA[0]:
        return _via_console(self)
    s = _sigla(self._text)
    if s is None or not _ATTIVA[0]:
        return G._o353_draw(self, t, flash)
    try:
        if getattr(self, '_g353_mis0', None) is None:
            _prepara(self, s)
        _disegna(self, s, t, flash)
        sotto = getattr(self, '_g353_copia', None)
        if sotto is not None and sotto.winfo_exists() and sotto._color != self._color:
            sotto.configure(fg_color=self._color)           # acceso e spento come l'originale
    except Exception as e:
        if not getattr(self, '_g353_err', False):
            self._g353_err = True
            print('[353] %s: %s' % (s, e))
        self._g353_ora = None
        return G._o353_draw(self, t, flash)


def _via_console(b):
    """Il tasto della console del mixer non si mostra: chi lo rimette a video non ottiene niente."""
    if b.__dict__.get('_g353_via'):
        return
    b._g353_via = True
    cl = type(b)
    if b.winfo_manager() == 'pack':
        cl.pack_forget(b)
    for n in ('pack', 'pack_configure', 'grid', 'place'):
        setattr(b, n, lambda *a, **k: None)
    tutte = b.winfo_toplevel().__dict__.get('_g353_tutte')
    if tutte and 'MIX' in tutte:
        b.winfo_toplevel().unbind('<Control-F4>')
        tutte['MIX'] = lambda e=None: None
    print('[353] tasto Console del mixer tolto')


def _prepara(self, s):
    """Una volta per tasto: fondo della barra e misura."""
    import tkinter as tk
    self._g353_mis0 = (int(self._bw), int(self._bh))
    try:
        self._g353_barra = str(self.master.cget('bg'))
    except Exception:
        self._g353_barra = '#060c1c'
    w, h = _misure(self, s) if _TASTI[s][4] != 'sinistra' else (self._bw, self._bh)
    self._bw, self._bh = w, h
    tk.Canvas.configure(self, width=w, height=h, bg=self._g353_barra)
    _lega(self, s)
    if s == 'SCA':
        self.after_idle(lambda: _lettore(self))
        self.after(1200, lambda: _lettore(self))
        self.after_idle(lambda: _rimisura(self))
        _adatta(self)
        for ms in (1300, 5000):
            self.after(ms, lambda: (_etichette(self), _rimisura(self), _lettore(self)))


def _lega(w, s):
    """Il tasto rapido fa quello che fa il clic sul bottone."""
    seq = _NUOVI.get(s)
    if not seq:
        return
    _VIVI[s] = w
    ctrl = seq.startswith('Control')

    def premuto(e=None):
        try:
            b = _VIVI.get(s)
            if not _CON_RAPIDI or not _ATTIVA[0] or b is None or not b.winfo_exists() or not (b.winfo_manager() or s in _MENU or getattr(b, '_g353_copia', None) is not None):
                return None
            st = getattr(e, 'state', 0)
            st = st if isinstance(st, int) else 0
            if st & 0x20000 or (not ctrl and st & 0x4):       # Alt+F4 e simili restano quello che sono
                return None
            # tasto tenuto giu': conta una volta sola
            import time
            ora = time.time()
            prima = getattr(b, '_g353_colpo', 0)
            b._g353_colpo = ora
            if ora - prima < (0.35 if getattr(b, '_g353_tenuto', False) else 0.55):
                b._g353_tenuto = True
                return 'break'
            b._g353_tenuto = False
            _GIU[s] = True
            chiudi = _aperta(s, b)
            if chiudi is not None:
                chiudi()
                return 'break'
            if not _dalla_maschera(e, b) and not _sua(e, s, b):
                return None
            if hasattr(b, '_on_click'):
                b._on_click(None)
            else:
                b.invoke()
            return 'break'
        except Exception as ex:
            print('[353] tasto rapido %s: %s' % (seq, ex))
            return None
    r = w.winfo_toplevel()
    r.bind('<%s>' % seq, premuto)
    # anche quando davanti c'e' la finestra aperta da quel tasto
    tutte = r.__dict__.setdefault('_g353_tutte', {})
    if s not in tutte:
        r.bind_all('<%s>' % seq, lambda e: None if _in(e, r) else tutte[s](e), add='+')
    tutte[s] = premuto
    if s in _FUORI:
        _ascolta(r)


_GIU = {}
_FUORI = {'DJS': (0x72, True), 'ASS': (0x77, False), 'DDB': (0x71, True), 'ASR': (0x77, True)}      # tasto di Windows, con Ctrl


def _in(e, r):
    try:
        return e.widget.winfo_toplevel() is r
    except Exception:
        return True


def _dalla_maschera(e, b):
    return e is None or _in(e, b.winfo_toplevel())


def _sua(e, s, b):
    """Il tasto premuto dentro la finestra che lui stesso ha aperto."""
    try:
        w = e.widget.winfo_toplevel()
        if s == 'KMN':
            m = getattr(getattr(b.winfo_toplevel(), '_karadom_system', None), 'monitor_pubblico', None)
            return m is not None and (m is w or any(v is w for v in vars(m).values()))
    except Exception:
        pass
    return False


def _aperta(s, b):
    """Se quello che apre il tasto e' gia' aperto, la funzione che lo chiude."""
    import sys
    try:
        if s == 'SOT':
            f = getattr(getattr(sys.modules.get('moduli.sottofondo'), '_sottofondo_window', None), 'window', None)
            if f is not None and f.winfo_exists():
                return f.destroy
        elif s == 'PRE':
            lib = getattr(getattr(b.winfo_toplevel(), '_karadom_system', None), 'libreria', None)
            if getattr(lib, '_rr_visible', False):
                def via():
                    lib._rr_frame.place_forget()
                    lib._rr_visible = False
                return via
            f = getattr(getattr(sys.modules.get('moduli.richieste_remote'), '_remote_instance', None), 'finestra', None)
            if f is not None and f.winfo_exists():
                return f.destroy
        elif s in ('SYT', 'EDT'):
            f = _finestra_di(s)
            if f is not None:
                return lambda: _chiudi_come_x(f)
        elif s in ('DJS', 'ASS', 'ASR'):
            h = _finestra_fuori(s)
            if h:
                return lambda: _messaggio(h, 0x10, 0)        # come la X
    except Exception as ex:
        print('[353] chiudi %s: %s' % (s, ex))
    return None


def _u32():
    import os
    if os.name != 'nt':
        return None
    if 'u32' not in _PIL:
        import ctypes
        from ctypes import wintypes as W
        u = ctypes.WinDLL('user32')
        u.GetForegroundWindow.restype = W.HWND
        u.GetAsyncKeyState.argtypes, u.GetAsyncKeyState.restype = [ctypes.c_int], ctypes.c_short
        u.PostMessageW.argtypes = [W.HWND, W.UINT, W.WPARAM, W.LPARAM]
        u.GetClassNameW.argtypes = [W.HWND, W.LPWSTR, ctypes.c_int]
        u.GetDlgItemTextW.argtypes = [W.HWND, ctypes.c_int, W.LPWSTR, ctypes.c_int]
        u.GetWindowThreadProcessId.argtypes = [W.HWND, ctypes.POINTER(W.DWORD)]
        u.FindWindowExW.argtypes, u.FindWindowExW.restype = [W.HWND, W.HWND, W.LPCWSTR, W.LPCWSTR], W.HWND
        u.IsWindowVisible.argtypes = u.IsWindow.argtypes = [W.HWND]
        _PIL['u32'] = u
    return _PIL['u32']


def _messaggio(h, m, w):
    _u32().PostMessageW(h, m, w, 0)


def _pid(h):
    import ctypes
    n = ctypes.c_ulong(0)
    _u32().GetWindowThreadProcessId(h, ctypes.byref(n))
    return n.value


def _programma(h):
    import ctypes
    from ctypes import wintypes as W
    k = ctypes.WinDLL('kernel32')
    k.OpenProcess.restype, k.OpenProcess.argtypes = W.HANDLE, [W.DWORD, W.BOOL, W.DWORD]
    k.QueryFullProcessImageNameW.argtypes = [W.HANDLE, W.DWORD, W.LPWSTR, ctypes.POINTER(W.DWORD)]
    k.CloseHandle.argtypes = [W.HANDLE]
    p = k.OpenProcess(0x1000, False, _pid(h))
    if not p:
        return ''
    try:
        t, n = ctypes.create_unicode_buffer(600), W.DWORD(600)
        return t.value.replace('/', '\\').split('\\')[-1].lower() if k.QueryFullProcessImageNameW(p, 0, t, ctypes.byref(n)) else ''
    finally:
        k.CloseHandle(p)


def _finestra_fuori(s):
    """La finestra del programma a parte (KaraDom DJ, console assistenza), se c'e'."""
    import sys
    u = _u32()
    if u is None:
        return None
    if s == 'DJS':
        a = getattr(sys.modules.get('moduli.karadom_dj'), '_APERTA', None)
        h = getattr(a, '_hwnd_mixxx', None) if a is not None and not getattr(a, '_chiusa', False) else None
        return h if h and u.IsWindow(h) else None
    h = None
    while True:
        # solo la finestra principale: quelle dei collegamenti ai clienti hanno un'altra classe
        h = u.FindWindowExW(None, h, 'FLUTTER_RUNNER_WIN32_WINDOW', None)
        if not h:
            return None
        if u.IsWindowVisible(h) and _programma(h) in (('assistenzakd_qs.exe', 'assistenzakd.exe') if s == 'ASR' else ('assistenzakd console.exe', 'rustdesk.exe')):
            return h


def _domanda_svuota(h):
    """La conferma di Svuota: stessa finestra di Windows, si riconosce dal testo."""
    import ctypes
    import os
    u = _u32()
    t = ctypes.create_unicode_buffer(400)
    u.GetClassNameW(h, t, 400)
    if t.value != '#32770' or _pid(h) != os.getpid():
        return False
    u.GetDlgItemTextW(h, 0xFFFF, t, 400)
    frase = 'Sei sicuro di voler eliminare TUTTE le righe?\n\nQuesta operazione canceller\xe0 tutta la lista!'
    try:
        from moduli.i18n import translate
        altra = translate(frase)
    except Exception:
        altra = frase
    return any(t.value[:25] == f[:25] for f in (frase, altra))


def _guarda():
    u = _u32()
    ctrl = bool(u.GetAsyncKeyState(0x11) & 0x8000)
    alt = bool(u.GetAsyncKeyState(0x12) & 0x8000)
    for s, (vk, con) in _FUORI.items():
        giu = bool(u.GetAsyncKeyState(vk) & 0x8000)
        prima, _GIU[s] = _GIU.get(s, False), giu
        if not giu or prima or ctrl != con or alt or not _CON_RAPIDI or not _ATTIVA[0]:
            continue
        h = u.GetForegroundWindow()
        b = _VIVI.get(s)
        if not h or b is None:
            continue
        if s == 'DDB':
            if not _domanda_svuota(h):
                continue
            _messaggio(h, 0x111, 7)                  # No
        else:
            mia = _finestra_fuori(s)
            if not mia or (h != mia if s in ('ASS', 'ASR') else _pid(h) != _pid(mia)):
                continue
            _messaggio(mia, 0x10, 0)
        import time
        b._g353_colpo = time.time() + 0.5            # tenuto giu' non riapre


def _ascolta(r):
    """KaraDom DJ, console assistenza e conferma di Svuota non passano i tasti a KaraDom: si guardano da qui."""
    if _u32() is None or getattr(r, '_g353_ascolto', None) == _VER:
        return
    r._g353_ascolto = _VER

    def giro():
        if getattr(r, '_g353_ascolto', None) != _VER:
            return
        try:
            _guarda()
        except Exception as ex:
            print('[353] ascolto: %s' % ex)
            return
        r.after(40, giro)
    r.after(40, giro)


def _rapido(s):
    return _RAPIDI.get(s, '')


# ------------------------------------------------------------------ tasti del lettore (play, pausa, ...)
def _contrasto():
    try:
        from moduli.theme import Theme
        th = Theme.get()
        if th.high_contrast:
            return dict(getattr(th, '_sys_colors', {}) or {})
    except Exception:
        pass
    return None


def _segno(btn):
    """Il disegno bianco del tasto, preso dall'icona che ha gia' (fondo nero tolto)."""
    from PIL import Image, ImageTk
    im = ImageTk.getimage(btn.image).convert('RGBA')
    nero = Image.new('RGBA', im.size, (0, 0, 0, 255))
    nero.alpha_composite(im)
    a = nero.convert('L').point([0 if v < 60 else min(255, int((v - 60) * 1.31)) for v in range(256)])
    bianco = Image.new('RGBA', im.size, (255, 255, 255, 255))
    bianco.putalpha(a)
    return bianco


def _scrivi(im, testo, colore, y, alto, largo):
    from PIL import ImageDraw, ImageFont
    f = None
    while alto >= 8:
        for nome in ('segoeuib.ttf', 'arialbd.ttf', 'DejaVuSans-Bold.ttf'):
            try:
                f = ImageFont.truetype(nome, alto)
                break
            except Exception:
                f = None
        if f is None:
            return 0
        bb = f.getbbox(testo)
        if bb[2] - bb[0] <= largo or alto == 8:
            break
        alto -= 1
    if im is not None:
        ImageDraw.Draw(im).text((im.width / 2.0 - (bb[2] - bb[0]) / 2.0 - bb[0], y), testo, font=f, fill=colore,
                                anchor='ls')
    return alto


def _foto_lettore(btn, w, h, barra, segno, su, hc, rapido=''):
    from PIL import Image, ImageDraw, ImageTk
    scritta = '#e8edf5'
    if hc is not None:
        Z = 3
        faccia = hc.get('highlight_bg', '#0000ff') if su else hc.get('button_face', '#000000')
        scritta = hc.get('highlight_text', '#ffffff') if su else hc.get('button_text', '#ffffff')
        im = Image.new('RGB', (w * Z, h * Z), barra)
        ImageDraw.Draw(im).rounded_rectangle((0, 0, w * Z - 1, h * Z - 1), int(h * 0.13) * Z, fill=_rgb(faccia),
                                             outline=_rgb(hc.get('window_text', '#ffffff')), width=2 * Z)
        im = im.resize((w, h), Image.LANCZOS)
        tinta = Image.new('RGBA', segno.size, _rgb(scritta) + (255,))
        tinta.putalpha(segno.getchannel('A'))
        segno = tinta
    else:
        im = _riquadro(w, h, _BORDO_LETTORE, barra, 0.75 if su else 0.0, False, False,
                       max(2, int(round(h * 0.055))), max(4, int(round(h * 0.13))))
    if rapido:
        bb = segno.getchannel('A').getbbox()
        if bb:
            segno = segno.crop(bb)
        alto = _scrivi(None, rapido, None, 0, max(9, min(18, int(round(h * 0.38)))), w - int(w * 0.18)) or 0
        posto = h * 0.34
        k = min(posto / segno.height, w * (0.30 if segno.width > 2.2 * segno.height else 0.58) / segno.width)
        segno = segno.resize((max(1, int(round(segno.width * k))), max(1, int(round(segno.height * k)))), Image.LANCZOS)
        cima = (h - posto - h * 0.10 - 0.7 * alto) / 2.0
        im.paste(segno, ((w - segno.width) // 2, int(round(cima + (posto - segno.height) / 2.0))), segno)
        _scrivi(im, rapido, _rgb(scritta), int(round(h - cima)), alto, w)
        return ImageTk.PhotoImage(im, master=btn)
    k = min(w / float(segno.width), h / float(segno.height)) * (1.12 if segno.width < w * 1.01 else 1.0)
    segno = segno.resize((int(round(segno.width * k)), int(round(segno.height * k))), Image.LANCZOS)
    im.paste(segno, ((w - segno.width) // 2, (h - segno.height) // 2), segno)
    return ImageTk.PhotoImage(im, master=btn)


def _veste(btn, w, h, segno, fondo, rapido=''):
    barra = _rgb_di(btn, fondo)
    hc = _contrasto()
    ferma = _foto_lettore(btn, w, h, barra, segno, False, hc, rapido)
    sopra = _foto_lettore(btn, w, h, barra, segno, True, hc, rapido)
    btn._g353 = (ferma, sopra)
    btn._g353_v = _VER
    btn.config(image=ferma, bg=fondo, activebackground=fondo, bd=0, relief='flat', highlightthickness=0,
               padx=0, pady=0)
    btn.bind('<Enter>', lambda e: btn.config(image=sopra, bg=fondo), add='+')
    btn.bind('<Leave>', lambda e: btn.config(image=ferma, bg=fondo), add='+')


def _figli(w):
    for c in w.winfo_children():
        yield c
        for x in _figli(c):
            yield x


def _lettore(sca):
    """I comandi a sinistra (play ... velocita') e il tasto delle due frecce: stessa misura, stessa veste."""
    import tkinter as tk
    if not _ATTIVA[0]:
        return
    try:
        if not sca.winfo_exists():
            return
        controls = sca.master.master
        if _CENTRO:
            for b in controls.winfo_children():
                if b.winfo_class() == 'Button' and str(b.cget('text')) == '\u21c6':
                    _lega(b, 'SCAMBIO')
            if _centro(sca):
                return
        fila = [b for b in _figli(controls) if b.winfo_class() == 'Button' and
                getattr(b, '_bordo_holder', None) is not None and getattr(b, 'image', None) is not None]
        rapidi = {}
        if _CON_RAPIDI and len(fila) == len(_RAPIDI_LETTORE):
            for b, r in zip(fila, _RAPIDI_LETTORE):
                rapidi[str(b)] = r if isinstance(r, str) else r[1 if _inglese() else 0]
        for b in list(_figli(controls)):
            if b.winfo_class() != 'Button' or getattr(b, '_g353_v', None) == _VER:
                continue
            try:
                tieni = getattr(b, '_bordo_holder', None)
                if tieni is not None and getattr(b, 'image', None) is not None:
                    fondo = str(tieni.master.cget('bg'))
                    if not hasattr(tieni, '_g353_mis0'):
                        tieni._g353_mis0 = (tieni.winfo_reqwidth(), tieni.winfo_reqheight(), tieni.pack_info().get('padx', 0))
                    w, h, px = tieni._g353_mis0
                    if w < 12 or h < 12:
                        continue
                    # il tasto cresce nello spazio vuoto fra uno e l'altro: la fila non si sposta
                    px = [int(v) for v in (px if isinstance(px, (tuple, list)) else str(px).split())]
                    px = (px * 2)[:2]
                    cresce = max(0, int(round(w * 0.17)))
                    sx = min(px[0], cresce // 2)
                    dx = min(px[1], cresce - cresce // 2)
                    w, h = w + cresce, h + cresce
                    tk.Pack.pack_configure(tieni, padx=(px[0] - sx, px[1] - dx))
                    _veste(b, w, h, _segno(b), fondo, rapidi.get(str(b), ''))
                    # il filo quadrato di prima sparisce, l'ingombro resta lo stesso
                    tieni.config(bg=fondo, width=w, height=h)
                    tieni.pack_propagate(False)
                    tk.Pack.pack_configure(b, padx=0, pady=0, expand=True)
                elif b.cget('text') == '⇆' and b.master is controls:
                    if not hasattr(b, '_g353_mis0'):
                        b._g353_mis0 = (b.winfo_reqwidth(), b.winfo_reqheight())
                    w, h = b._g353_mis0
                    if w >= 12 and h >= 12:
                        w, h = int(round(w * 1.17)), int(round(h * 1.17))
                        _veste(b, w, h, _due_frecce(str(b.cget('fg')), int(min(w, h) * 0.62)),
                               str(controls.cget('bg')), _rapido('SCAMBIO') if _CON_RAPIDI else '')
                        _lega(b, 'SCAMBIO')
            except Exception as e:
                print('[353] lettore: %s' % e)
    except Exception as e:
        print('[353] lettore: %s' % e)


def _due_frecce(colore, n):
    from PIL import Image, ImageDraw
    N = n * 4
    a = Image.new('L', (N, N), 0)
    d = ImageDraw.Draw(a)
    sp, pu = max(2, int(N * 0.085)), int(N * 0.15)
    x0, x1 = int(N * 0.10), int(N * 0.90)
    y = int(N * 0.33)
    d.rectangle((x0, y - sp // 2, x1 - pu, y + sp // 2), fill=255)
    d.polygon([(x1, y), (x1 - int(pu * 1.4), y - pu), (x1 - int(pu * 1.4), y + pu)], fill=255)
    y = int(N * 0.67)
    d.rectangle((x0 + pu, y - sp // 2, x1, y + sp // 2), fill=255)
    d.polygon([(x0, y), (x0 + int(pu * 1.4), y - pu), (x0 + int(pu * 1.4), y + pu)], fill=255)
    segno = Image.new('RGBA', (n, n), _rgb(colore if colore.startswith('#') else '#00ff88') + (255,))
    segno.putalpha(a.resize((n, n), Image.LANCZOS))
    return segno


# ------------------------------------------------------------------ "Sampler" si chiama "Jingle" ovunque
_FRASI = ('Sampler', 'Apri/Chiudi Sampler', 'Chiudi Sampler', 'Caricamento sampler...',
          '\U0001f39b\ufe0f Sampler (solo con Sampler aperto)')


def _jingle(x):
    return x.replace('Sampler', 'Jingle').replace('sampler', 'jingle')


def _nomi_jingle():
    try:
        from moduli import i18n
        d = i18n._translations
        for k in set(_FRASI) | {k for k, v in d.items() if isinstance(v, str) and 'Sampler' in v}:
            d[k] = _jingle(d.get(k) or k)
    except Exception as e:
        print('[353] nomi: %s' % e)


def _aggancia_nomi():
    try:
        from moduli import i18n
        if '_o353_carica' not in i18n.__dict__:
            i18n._o353_carica = i18n.load_language

            def load_language(*a, **k):
                r = i18n._o353_carica(*a, **k)
                i18n._g353_nomi()
                return r
            i18n.load_language = load_language
        i18n._g353_nomi = _nomi_jingle
        _nomi_jingle()
        import importlib
        for nome in ('moduli.ui', 'moduli.tasti_rapidi'):
            m = importlib.import_module(nome)
            if '_o353_tr' in m.__dict__:
                continue
            m._o353_tr = m._

            def tr(testo, _prima=m._o353_tr):
                r = _prima(testo)
                return _jingle(r) if testo in _FRASI else r
            m._ = tr
    except Exception as e:
        print('[353] nomi: %s' % e)
    try:
        import moduli.monitor as mm
        M = mm.KaraokeMonitor
        if '_o353_tip' not in M.__dict__:
            M._o353_tip = M._add_tooltip

            def _add_tooltip(self, widget, text):
                if isinstance(text, str) and text.startswith('Sampler'):
                    text = 'Jingle - 10 audio banks' if _inglese() else 'Jingle - 10 banchi audio'
                return M._o353_tip(self, widget, text)
            M._add_tooltip = _add_tooltip
    except Exception as e:
        print('[353] suggerimento: %s' % e)


# ------------------------------------------------------------------ icone moderne nelle etichette
_ETICHETTE = {
    'Elapsed': ('timer', '#00ff00'), 'Total': ('disc', '#ffc0cb'), 'CountDown': ('hourglass', '#ffff00'),
    'Signature': ('metronome', '#ffa500'), 'Current': ('music-note', '#3aa0ff'),
    'Cant:': ('microphone-stage', '#ffcc00'), 'Sng:': ('microphone-stage', '#ffcc00'),
    'Brano (filtro):': ('music-notes', '#38b6ff'), 'Song (filter):': ('music-notes', '#38b6ff'),
    'Ton:': ('piano-keys', '#2ef07a'), 'Key:': ('piano-keys', '#2ef07a'),
    'Preferiti': ('star', '#ffcc00'), 'Favorites': ('star', '#ffcc00'), 'Playlist': ('playlist', '#c77dff'),
}


def _quale(testo):
    import re
    if testo.startswith('User: '):
        return ('user-circle', '#ffcc00')
    if re.match(r'^\d\d:\d\d:\d\d$', testo):
        return ('clock', '#00e5ff')
    return _ETICHETTE.get(testo)


def _icona_etichetta(w, cosa, passo=None):
    import base64
    import io
    import tkinter.font as tkfont
    from PIL import Image, ImageTk
    nome, colore = cosa
    if _contrasto() is not None:
        colore = '#%02x%02x%02x' % _rgb_di(w, w.cget('fg'), (255, 255, 255))
    lato = max(9, int(round(tkfont.Font(root=w, font=w.cget('font')).metrics('linespace') * 0.80)))
    largo = None
    if passo:
        largo = max(1, int(round((lato * 1.28) / passo))) * passo
        lato = min(lato, largo - 3)
    chiave = ('etichetta', nome, colore, lato, largo)
    if chiave not in _CACHE:
        a = Image.open(io.BytesIO(base64.b64decode(_GLIFI[nome]))).convert('L')
        k = lato / float(max(a.size))
        a = a.resize((max(1, int(round(a.width * k))), max(1, int(round(a.height * k)))), Image.LANCZOS)
        im = Image.new('RGBA', (largo or a.width + max(3, int(lato * 0.28)), lato), _rgb(colore) + (0,))
        tinta = Image.new('RGBA', a.size, _rgb(colore) + (255,))
        tinta.putalpha(a)
        im.paste(tinta, (0, (lato - a.height) // 2))
        _metti_cache(chiave, ImageTk.PhotoImage(im, master=w))
    return _CACHE[chiave]


def _vesti_etichetta(w, cosa, passo=None):
    foto = _icona_etichetta(w, cosa, passo)
    w._g353_et = (_VER, cosa, foto)
    type(w).configure(w, image=foto, compound='left')


def _segui_testo(w):
    """Preferiti / Playlist: stessa etichetta, cambia il testo e quindi l'icona."""
    if getattr(w, '_g353_segue', False):
        return
    w._g353_segue = True
    prima = w.configure

    def configure(*a, **k):
        r = prima(*a, **k)
        if 'text' in k:
            try:
                cosa = _quale(str(k['text']).strip())
                if cosa:
                    _vesti_etichetta(w, cosa)
            except Exception:
                pass
        return r
    w.configure = w.config = configure


_BARRA = ('microphone-stage', 'music-notes', 'piano-keys')


def _barra_scaletta(trovate):
    """Cant / Brano / Ton: la barra puo' essere gia' piena e le colonne delle righe seguono Brano e Ton. Ogni icona
    e' larga un numero intero di caratteri e il campo accanto ne perde altrettanti: non si sposta niente."""
    import tkinter.font as tkfont
    gruppi = {}
    for w, cosa in trovate:
        gruppi.setdefault(str(w.master.master), {})[cosa[0]] = (w, cosa)
    for g in gruppi.values():
        if len(g) != 3:
            continue
        campi = []
        for n in _BARRA[:2]:
            c = [x for x in g[n][0].master.winfo_children() if x.winfo_class() == 'Entry']
            if not c:
                break
            campi.append(c[0])
        if len(campi) != 2 or all((getattr(g[n][0], '_g353_et', None) or (0,))[0] == _VER for n in _BARRA):
            continue
        passo = [max(1, tkfont.Font(root=c, font=c.cget('font')).measure('0')) for c in campi]
        quanti = {}
        for n, p in zip(_BARRA, (passo[0], passo[1], passo[1])):
            w, cosa = g[n]
            _vesti_etichetta(w, cosa, p)
            quanti[n] = w._g353_et[2].width() // p
        for c, togli in ((campi[0], quanti[_BARRA[0]]), (campi[1], quanti[_BARRA[1]] + quanti[_BARRA[2]])):
            if not hasattr(c, '_g353_w0'):
                c._g353_w0 = int(c.cget('width'))
            c.configure(width=max(8, c._g353_w0 - togli))
        campi[0].after(400, _ridisegna_scaletta)


def _etichette(qui):
    if not _ATTIVA[0]:
        return
    _oro()
    _aggancia_scaletta()
    try:
        r = qui.winfo_toplevel()
        barra = []
        for w in list(_figli(r)):
            try:
                if w.winfo_class() != 'Label':
                    continue
                g = getattr(w, '_g353_et', None)
                cosa = _quale(str(getattr(w, '_g353_tutto', None) or w.cget('text')).strip())
                if cosa and cosa[0] in _BARRA:
                    barra.append((w, cosa))
                    continue
                if cosa is None or (g and g[0] == _VER and g[1] == cosa) or (not g and str(w.cget('image'))):
                    continue
                _vesti_etichetta(w, cosa)
                if cosa[0] in ('star', 'playlist'):
                    _segui_testo(w)
            except Exception as e:
                print('[353] etichetta: %s' % e)
        _barra_scaletta(barra)
    except Exception as e:
        print('[353] etichette: %s' % e)


# ------------------------------------------------------------------ scaletta: pastiglie del Tipo e posto per il Ton
_TIPI = {'MP3': '#d436f0', 'MP4': '#22a7ff', 'MID': '#1fdc3c', 'MIDI': '#1fdc3c', 'KAR': '#19c8f0',
         'CDG': '#7d5cff', 'YT': '#ff3b3b', 'WAV': '#ffa01e'}


def _nome_tipo(v):
    v = str(v or '').strip().upper()
    return 'MIDI' if v == 'MID' else v


def _foto_tipo(w, v, larga, alta):
    """Pastiglia: bordo luminoso, dentro scura e sfumata. La scritta bianca la mette la tela."""
    from PIL import Image, ImageDraw, ImageTk
    larga, alta = max(12, int(round(larga))), max(10, int(round(alta)))
    colore = _rgb(_TIPI.get(_nome_tipo(v), '#93a1b5'))
    chiave = ('tipo', colore, larga, alta)
    if chiave not in _CACHE:
        q = 4
        W, H = larga * q, alta * q
        r = int(H * 0.26)
        bordo = max(q, int(round(alta * 0.085 * q)))
        passi = max(4, int(H * 0.26))
        im = Image.new('RGBA', (W, H), colore + (0,))
        d = ImageDraw.Draw(im)
        chiaro, scuro = _misto(colore, (255, 255, 255), 0.22), _misto(colore, (4, 4, 22), 0.80)
        d.rounded_rectangle((0, 0, W - 1, H - 1), r, fill=chiaro + (255,))
        for i in range(passi + 1):
            z = i / float(passi)
            k = bordo + i
            if W - 2 * k < 4 or H - 2 * k < 4:
                break
            d.rounded_rectangle((k, k, W - 1 - k, H - 1 - k), max(1, r - k),
                                fill=_misto(_misto(colore, (4, 4, 22), 0.22), scuro, z ** 0.55) + (255,))
        _metti_cache(chiave, ImageTk.PhotoImage(im.resize((larga, alta), Image.LANCZOS), master=w))
    return _CACHE[chiave]


_RIGHE = {'drag': 'dots-six-vertical', 'add': 'plus', 'openpl': 'playlist', 'del': 'trash', 'rot': 'arrows-clockwise'}
_BARRE = {'\u25b6': 'play', '\U0001f5d1': 'trash', '\u2715': 'x', '+': 'plus', '\u2212': 'minus', '-': 'minus',
          '\U0001f4cb': 'playlist', 'R': 'pencil-simple', '\u2197': 'export', '\u2199': 'download-simple',
          '\u266b': 'music-notes-plus', '\U0001f4c1': 'folder-plus', 'A': 'fast-forward', 'MIX': 'faders'}


def _grigio(c):
    r, g, b = c
    return max(r, g, b) - min(r, g, b) < 0.45 * max(1, max(r, g, b))


def _foto_bottone(w, col, larga, alta, glifo=None, tinta='#ffffff'):
    """Bottone di scaletta e playlist: bordo luminoso del suo colore, dentro scuro, icona chiara."""
    from PIL import Image, ImageDraw, ImageTk
    larga, alta = max(10, int(round(larga))), max(10, int(round(alta)))
    chiave = ('bottone', col, larga, alta, glifo, tinta)
    foto = _CACHE.get(chiave)
    if foto is not None:
        return foto
    c = _rgb(col)
    if _grigio(c):
        k = 190.0 / max(1, max(c))
        c = tuple(min(255, int(v * max(1.0, k))) for v in c)
    q = 4
    W, H = larga * q, alta * q
    r = int(min(W, H) * 0.20)
    bordo = max(q, int(round(min(larga, alta) * 0.055 * q)))
    passi = max(4, int(H * 0.20))
    notte = (3, 5, 20)
    im = Image.new('RGBA', (W, H), c + (0,))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, W - 1, H - 1), r, fill=_misto(c, (255, 255, 255), 0.30) + (255,))
    for i in range(passi + 1):
        k = bordo + i
        if W - 2 * k < 4 or H - 2 * k < 4:
            break
        z = (i / float(passi)) ** 0.6
        d.rounded_rectangle((k, k, W - 1 - k, H - 1 - k), max(1, r - k),
                            fill=_misto(_misto(c, notte, 0.15), _misto(c, notte, 0.62), z) + (255,))
    im = im.resize((larga, alta), Image.LANCZOS)
    if glifo:
        g = _glifo(glifo, tinta)
        n = min(larga, alta) * 0.54
        k = n / float(max(g.size))
        g = g.resize((max(1, int(round(g.width * k))), max(1, int(round(g.height * k)))), Image.LANCZOS)
        im.alpha_composite(g, ((larga - g.width) // 2, (alta - g.height) // 2))
    return _metti_cache(chiave, ImageTk.PhotoImage(im, master=w))


def _azione(tags):
    for x in (tags if isinstance(tags, (tuple, list)) else (tags,)):
        if isinstance(x, str) and x.startswith('btn_'):
            a = x.split('_', 2)[1]
            if a in _RIGHE:
                return a
    return None


def _glifo_barra(w):
    if getattr(w, '_g335_icona', None) is not None:
        return 'magnifying-glass'
    try:
        return _BARRE.get(str(w.tk.call(w._w, 'cget', '-text')).replace('\ufe0f', '').strip())
    except Exception:
        return None


def _abito(b):
    """Con l'icona disegnata la scritta del bottone non si mostra (ma resta, KaraDom la legge)."""
    if getattr(b, '_g353_ab', None) == _VER:
        return
    b._g353_ab = _VER
    vera = type(b)._configure

    def _configure(cmd, cnf=None, kw=None):
        if not kw and not isinstance(cnf, dict):
            return vera(b, cmd, cnf, kw or {})
        d = dict(cnf or {}) if isinstance(cnf, dict) or not cnf else {}
        d.update(kw or {})
        if 'image' in d and 'compound' in d and _contrasto() is None and _ATTIVA[0]:
            d['compound'] = 'none' if _glifo_barra(b) else 'center'
        r = vera(b, cmd, d, {})
        if ('text' in d or 'fg' in d) and 'image' not in d and getattr(b, '_g335ridisegna', None) is not None:
            try:
                b.after_idle(b._g335ridisegna)
            except Exception:
                pass
        return r
    b._configure = _configure


def _img_tonda(w, col, lato, bordo=None, largo=None, icona=None):
    """Al posto di quella della 335, per i bottoni dentro la scaletta."""
    vera = _SCALETTA['img']
    try:
        lib = _SCALETTA.get('lib')
        sf = getattr(lib, 'slider_frame', None) if lib is not None else None
        if bordo or not _ATTIVA[0] or _contrasto() is not None or (sf is not None and
                                                                  not str(w).startswith(str(sf) + '.')):
            return vera(w, col, lato, bordo, largo, icona)
        col = '#%02x%02x%02x' % _rgb_di(w, col)
        g = _glifo_barra(w)
        tinta = '#ffffff'
        if g and _grigio(_rgb(col)):
            tinta = '#ff9a1e' if g == 'magnifying-glass' else '#%02x%02x%02x' % _rgb_di(
                w, str(w.tk.call(w._w, 'cget', '-fg')), (255, 255, 255))
        _abito(w)
        return _foto_bottone(w, col, largo or lato, lato, g, tinta)
    except Exception as e:
        print('[353] bottone: %s' % e)
        return vera(w, col, lato, bordo, largo, icona)


def _tondo(cv, c, o):
    f = cv.__dict__.get('_g353_rett')
    if f is None or not _ATTIVA[0] or _contrasto() is not None:
        return _SCALETTA['tondo'](cv, c, o)
    return f(*c, **o)


def _rivesti(lib):
    """Bottoni gia' sullo schermo: prendono subito la veste nuova."""
    for w in _figli(lib.slider_frame):
        f = getattr(w, '_g335ridisegna', None)
        if f is not None:
            try:
                f()
            except Exception:
                pass
    for n in ('_pl_tree', '_rr_tree'):
        tela = getattr(getattr(lib, n, None), '_g335_tela', None)
        if tela is not None:
            try:
                tela.disegna()
            except Exception:
                pass
    if hasattr(lib, '_pl_btn_canvas'):
        try:
            lib._pl_redraw_buttons()
        except Exception as e:
            print('[353] playlist: %s' % e)


def _tieni_foto(cv, foto):
    """La tela non trattiene le immagini: le tengo io, poche e sempre le stesse."""
    d = cv.__dict__.setdefault('_g353_foto', {})
    d[str(foto)] = foto


def _tela_tipo(cv):
    """Dove la scaletta disegna il rettangolo pieno del Tipo, metto la pastiglia."""
    if cv is None or cv.__dict__.get('_g353_tipo') == _VER:
        return
    if '_g353_vere' not in cv.__dict__:
        cv._g353_vere = (cv.create_rectangle, cv.create_text, cv.itemconfig)
    rett0, testo0, conf0 = cv._g353_vere
    cv._g353_tipo = _VER
    attesa = {}
    tasti = cv._g353_tasti = {}

    def foto_riga(act, lato, col):
        foto = _foto_bottone(cv, col, lato, lato, _RIGHE[act])
        _tieni_foto(cv, foto)
        return foto

    def create_rectangle(*c, **o):
        g = o.get('tags') or ()
        act = _azione(g)
        if act and len(c) >= 4 and _ATTIVA[0] and _contrasto() is None:
            try:
                x0, y0, x1, y1 = [float(v) for v in c[:4]]
                lato = int(min(x1 - x0, y1 - y0)) - 2
                if lato >= 10:
                    x, y = int(round((x0 + x1 - lato) / 2.0)), int(round((y0 + y1 - lato) / 2.0))
                    foto = foto_riga(act, lato, o.get('fill') or '#64748b')
                    r = rett0(x, y, x + lato, y + lato, fill='', outline='', tags=g)
                    im = cv.create_image(x, y, image=foto, anchor='nw', tags=g)
                    if len(tasti) > 4000:
                        vivi = set(cv.find_all())
                        for k in [k for k in tasti if k not in vivi]:
                            del tasti[k]
                    tasti[r] = (im, act, lato)
                    cv.__dict__.setdefault('_g335t', set()).add(r)
                    return r
            except Exception as e:
                print('[353] tasto riga: %s' % e)
        if 'g335t' in g and len(c) >= 4 and _ATTIVA[0] and _contrasto() is None:
            o['fill'] = o['outline'] = ''
            attesa[g[-1]] = tuple(c[:4])
        return rett0(*c, **o)

    def create_text(*c, **o):
        g = o.get('tags') or ()
        if _azione(g) and _ATTIVA[0] and _contrasto() is None:
            o['text'] = ''
            return testo0(*c, **o)
        for x in (g if isinstance(g, (tuple, list)) else (g,)):
            if isinstance(x, str) and x.startswith('txt_ext_'):
                iid = x[8:]
                q = attesa.pop(iid, None)
                if q:
                    try:
                        foto = _foto_tipo(cv, o.get('text'), q[2] - q[0], q[3] - q[1])
                        _tieni_foto(cv, foto)
                        cv.create_image(q[0], q[1], image=foto, anchor='nw',
                                        tags=('g335', 'g335_' + iid, 'g353t_' + iid, iid))
                        o['text'] = _nome_tipo(o.get('text'))
                        o['fill'] = 'white'
                    except Exception as e:
                        print('[353] tipo: %s' % e)
                break
        return testo0(*c, **o)

    def itemconfig(quale, cnf=None, **k):
        if k and not cnf and ('fill' in k or 'outline' in k):
            try:
                n = int(quale)
            except Exception:
                n = None
            if n in tasti:
                im, act, lato = tasti[n]
                col = k.pop('fill', None)
                k.pop('outline', None)
                k.pop('width', None)
                if col:
                    conf0(im, image=foto_riga(act, lato, col))
                return conf0(quale, **k) if k else None
            if n is None:
                try:
                    return conf0(quale, cnf, **k)
                except Exception:
                    for it in cv.find_withtag(quale):
                        if cv.type(it) != 'image':
                            itemconfig(it, **k)
                    return None
        if isinstance(quale, str) and quale.startswith('txt_ext_') and 'text' in k:
            try:
                im = cv.find_withtag('g353t_' + quale[8:])
                if im:
                    b = cv.tk.call('image', 'width', cv.itemcget(im[0], 'image')), \
                        cv.tk.call('image', 'height', cv.itemcget(im[0], 'image'))
                    foto = _foto_tipo(cv, k['text'], int(b[0]), int(b[1]))
                    _tieni_foto(cv, foto)
                    conf0(im[0], image=foto)
                    k['text'] = _nome_tipo(k['text'])
            except Exception:
                pass
        return conf0(quale, cnf, **k)
    cv._g353_rett = create_rectangle
    cv.create_rectangle, cv.create_text = create_rectangle, create_text
    cv.itemconfig = cv.itemconfigure = itemconfig


def _etichetta_tabella(self, cv, xc, ym, v, f, fg=None, larga=None):
    """La stessa pastiglia nelle tabelle di Playlist e Richieste."""
    g = _SCALETTA['globali']
    if not _ATTIVA[0] or _contrasto() is not None:
        return _SCALETTA['etichetta'](self, cv, xc, ym, v, f, fg, larga)
    v = _nome_tipo(v)
    if not v:
        return
    S = self._S
    w = max(g['_misura'](self, x, f) for x in ('MP3', 'MP4', 'MIDI', 'CDG', 'KAR', 'WAV', 'YT', v)) + S(14)
    if larga:
        w = min(w, larga - S(6))
    foto = _foto_tipo(cv, v, w, S(24))
    _tieni_foto(cv, foto)
    cv.create_image(xc, ym, image=foto, anchor='center')
    cv.create_text(xc, ym, text=v, fill='white', font=f, anchor='center')


_SCALETTA = {}


def _largo_nome(self, nome):
    """Quanto e' lungo un nome di cantante nella lista (misurato una volta sola)."""
    import tkinter.font as tkfont
    m = _SCALETTA.setdefault('misure', {})
    chi = (nome, self._S(1000))
    if chi not in m:
        if 'car_nome' not in _SCALETTA or _SCALETTA['car_nome'][0] != chi[1]:
            f = None
            for i in self._sc_cv.find_withtag('click_cantante'):
                f = self._sc_cv.itemcget(i, 'font')
                break
            if not f:
                return 0
            _SCALETTA['car_nome'] = (chi[1], tkfont.Font(root=self._sc_cv, font=f))
        m[chi] = _SCALETTA['car_nome'][1].measure(nome)
    return m[chi]


def _nomi(self, nuovo=None):
    """Il nome piu' lungo della lista: la colonna Brano comincia dopo. Vero se si e' allargata."""
    prima = getattr(self, '_g353_nome', 0)
    try:
        if nuovo is not None:
            self._g353_nome = max(prima, _largo_nome(self, str(nuovo).strip().upper()))
        else:
            self._g353_nome = max([_largo_nome(self, str(r['cantante'].get()).strip().upper()) for r in self.righe] or [0])
    except Exception:
        pass
    return getattr(self, '_g353_nome', 0) > prima


def _colonne(self, prima):
    """Il Ton sta sotto il suo campo, ma senza mai entrare nella colonna del Tipo."""
    r = prima(self)
    try:
        x_cant, x_brano, x_ton = r
        S = self._S
        cv = self._sc_cv
        chiave = ('largo_tipo', S(100))
        if chiave not in _SCALETTA:
            import tkinter.font as tkfont
            f = tkfont.Font(root=cv, font=self._F('Arial', 14, 'bold'))
            _SCALETTA[chiave] = max(f.measure(v) for v in ('MIDI', 'MP4', 'CDG', 'KAR', 'WAV')) + S(14)
        tipo = _SCALETTA[chiave]
        largo = cv.winfo_width()
        if largo > 50:
            x_brano = max(x_brano, min(x_cant + getattr(self, '_g353_nome', 0) + S(22), int(largo * .42)))
            if getattr(self, '_devoc_ok', False):
                tetto = max(largo, S(900)) - S(122) - tipo - S(12) - S(40)
            else:
                tetto = max(largo, 900) - S(72) - S(6) - S(40)
            if tetto > x_brano + S(120):
                x_ton = min(x_ton, tetto)
        return x_cant, x_brano, x_ton
    except Exception:
        return r


def _intesta_ton(self):
    """La scritta Ton dell'intestazione segue la colonna delle righe anche quando la colonna si e' fermata prima."""
    try:
        if _contrasto() is None and not _ATTIVA[0]:
            return
        hc, cv = self._sc_header, self._sc_cv
        from moduli.i18n import _ as tr
        dx = cv.winfo_rootx() - hc.winfo_rootx()
        col = self._sc_get_col_x()
        posti = {tr('Brano'): col[1] + dx, tr('Ton'): col[2] + dx - self._S(8)}
        for it in hc.find_all():
            if hc.type(it) == 'text' and 'g335h' not in hc.gettags(it):
                x = posti.get(hc.itemcget(it, 'text'))
                c = hc.coords(it)
                if x is not None and abs(c[0] - x) > 1:
                    hc.coords(it, x, c[1])
        if getattr(self, '_g353_hc', None) != _VER:
            self._g353_hc = _VER
            hc.bind('<Configure>', lambda e: hc.after(60, lambda: _intesta_ton(self)), add='+')
    except Exception:
        pass


def _oro():
    """Tutti i suggerimenti: scritta oro su fondo nero, come quelli della scaletta."""
    try:
        import moduli.libreria_widgets as LW
        f = LW.clamp_tooltip_to_monitor
        if getattr(f, '_g353', None) == _VER:
            return
        vera = getattr(f, '_g353_prima', f)

        def clamp_tooltip_to_monitor(tip_window, anchor_widget, *a, **k):
            try:
                if _ATTIVA[0] and _contrasto() is None:
                    for w in [tip_window] + list(_figli(tip_window)):
                        if w.winfo_class() == 'Label':
                            w.configure(bg='#000000', fg='#FFD700', font=('Arial', 9, 'bold'))
                        elif w.winfo_class() in ('Toplevel', 'Frame'):
                            w.configure(bg='#000000')
            except Exception:
                pass
            return vera(tip_window, anchor_widget, *a, **k)
        clamp_tooltip_to_monitor._g353, clamp_tooltip_to_monitor._g353_prima = _VER, vera
        LW.clamp_tooltip_to_monitor = clamp_tooltip_to_monitor
    except Exception as e:
        print('[353] suggerimenti: %s' % e)


def _aggancia_335(C):
    """Le funzioni di disegno della 335, dovunque sia avvolta."""
    g, visti, coda = None, set(), [f for f in C.__dict__.values() if hasattr(f, '__globals__')]
    while coda and g is None:
        f = coda.pop()
        if id(f) in visti or len(visti) > 4000:
            continue
        visti.add(id(f))
        if '_img_tonda' in f.__globals__ and '_etichetta' in f.__globals__ and '_pastiglia' in f.__globals__:
            g = f.__globals__
            break
        for x in list(f.__defaults__ or ()) + [c.cell_contents for c in (f.__closure__ or ()) if _piena(c)]:
            for y in (x.values() if isinstance(x, dict) and len(x) < 50 else (x,)):
                if hasattr(y, '__globals__') and hasattr(y, '__closure__'):
                    coda.append(y)
    if g is None:
        return
    _SCALETTA['globali'] = g
    for nome, sigla, mia in (('_etichetta', 'etichetta', _etichetta_tabella), ('_img_tonda', 'img', _img_tonda),
                             ('_tondo', 'tondo', _tondo)):
        e = g[nome]
        _SCALETTA[sigla] = getattr(e, '_g353_prima', e)
        mia._g353_prima = _SCALETTA[sigla]
        g[nome] = mia
    _blu_tavolozza(g)


def _piena(c):
    try:
        c.cell_contents
        return True
    except ValueError:
        return False


# ------------------------------------------------------------------ i pannelli che si aprono sotto la barra in alto
def _sotto_barra(pan, cornice, aperto, fino_in_fondo=False):
    """Il pannello comincia dove finisce la barra dei tasti (KaraDom lo teneva a un'altezza fissa) e la segue."""
    bar = getattr(getattr(getattr(pan, 'system', None), 'monitor', None), 'info_bar', None)
    if bar is None:
        return

    def metti(e=None):
        try:
            if not aperto() or not cornice.winfo_manager() or not bar.winfo_ismapped():
                return
            r = cornice.master
            y = max(0, bar.winfo_rooty() - r.winfo_rooty() + bar.winfo_height())
            d = {'y': y}
            if fino_in_fondo:
                alto = r.winfo_height()
                d.update(relheight=0, height=max(200, min(int(alto * 0.75), alto - 90 - _PIU[0] - y)))
            ora = cornice.place_info()
            if any(str(ora.get(k)) != str(v) for k, v in d.items()):
                cornice.place_configure(**d)
        except Exception as e:
            print('[353] pannello: %s' % e)
    cornice._g353_sotto = metti
    if getattr(bar, '_g353_pan', None) is None:
        bar._g353_pan = []
        bar.bind('<Configure>', lambda e: [bar.after_idle(c._g353_sotto) for c in bar._g353_pan], add='+')
        cornice.winfo_toplevel().bind('<Configure>', lambda e: e.widget is cornice.winfo_toplevel() and [bar.after_idle(c._g353_sotto) for c in bar._g353_pan], add='+')
    if cornice not in bar._g353_pan:
        bar._g353_pan.append(cornice)
    metti()


def _aggancia_pannelli():
    for modulo, classe, metodo, cornice, stato, fondo in (('moduli.sampler', None, 'toggle', 'frame', 'visible', False),
                                                          ('moduli.playlist_auto', 'PlaylistAutoSlider', 'toggle_slider', 'slider_frame', 'slider_visible', True)):
        try:
            m = __import__(modulo, fromlist=['x'])
            C = getattr(m, classe) if classe else next(c for c in vars(m).values() if isinstance(c, type) and 'toggle' in c.__dict__ and 'play_bank' in c.__dict__)
            f = C.__dict__[metodo]
            if getattr(f, '_g353', None) == _VER:
                continue
            vera = getattr(f, '_g353_prima', f)

            def apre(self, *a, _vera=vera, _c=cornice, _s=stato, _f=fondo, **k):
                r = _vera(self, *a, **k)
                if getattr(self, _s, False):
                    _sotto_barra(self, getattr(self, _c), lambda: getattr(self, _s, False), _f)
                return r
            apre._g353, apre._g353_prima = _VER, vera
            setattr(C, metodo, apre)
        except Exception as e:
            print('[353] pannelli: %s' % e)


def _aggancia_scaletta():
    try:
        import moduli.libreria as L
        C = L.LibreriaSlider
        _aggancia_335(C)
        _misura_scaletta(C)
        for n in ('_sc_redraw_all', 'crea_riga', '_pl_redraw_buttons', '_mostra_brani_playlist', '_ensure_playlist_container'):
            if not hasattr(C, n):
                continue
            f = C.__dict__.get(n) or getattr(C, n)
            if getattr(f, '_g353', None) == _VER:
                continue
            vera = getattr(f, '_g353_prima', f)

            def nuova(self, *a, _vera=vera, _nome=n, _testa=(n == '_sc_redraw_all'), **k):
                try:
                    _SCALETTA['lib'] = self
                    _tela_tipo(getattr(self, '_sc_cv', None))
                    _tela_tipo(getattr(self, '_pl_btn_canvas', None))
                except Exception as e:
                    print('[353] tela: %s' % e)
                if _testa:
                    _nomi(self)
                r = _vera(self, *a, **k)
                if _nome == 'crea_riga' and _nomi(self, a[0] if a else k.get('cantante', '')) and not getattr(self, '_g353_rif', False):
                    self._g353_rif = True

                    def rifai():
                        self._g353_rif = False
                        self._sc_redraw_all()
                    self._sc_cv.after(40, rifai)
                if _nome == '_ensure_playlist_container':
                    _pl_grande(self)
                if _nome != '_pl_redraw_buttons':
                    _blu_presto(self, _nome)
                if _testa:
                    _intesta_ton(self)
                    if getattr(self, '_g353_sg', None) != _VER and (getattr(getattr(self, '_lbl_brano', None), '_g353_et', None) or _contrasto() is not None):
                        self._g353_sg = _VER
                        _segui_scaletta(self)
                return r
            nuova._g353, nuova._g353_prima = _VER, vera
            setattr(C, n, nuova)
        # la scaletta sta a 90 punti dal fondo: sale quanto e' cresciuta la barra
        for n in ('_posiziona_grip_tab', 'do_resize'):
            f = C.__dict__.get(n) or getattr(C, n)
            if getattr(f, '_g353', None) == _VER:
                continue
            vera = getattr(f, '_g353_prima', f)

            def sale(self, *a, _vera=vera, _linea=(n == 'do_resize'), **k):
                r = _vera(self, *a, **k)
                try:
                    if getattr(self, 'slider_visible', False) and _PIU[0]:
                        if _linea:
                            w = getattr(self, '_resize_line', None)
                        else:
                            self.slider_frame.place_configure(y=-90 - _PIU[0])
                            w = self._grip_tab
                        if w is not None:
                            w.place_configure(y=int(float(w.place_info()['y'])) - _PIU[0])
                except Exception as e:
                    print('[353] posto scaletta: %s' % e)
                return r
            sale._g353, sale._g353_prima = _VER, vera
            setattr(C, n, sale)
        f = C._sc_get_col_x
        if getattr(f, '_g353', None) != _VER:
            vera = getattr(f, '_g353_prima', f)

            def col(self, _vera=vera):
                return _colonne(self, _vera)
            col._g353, col._g353_prima = _VER, vera
            C._sc_get_col_x = col
    except Exception as e:
        print('[353] aggancio scaletta: %s' % e)


class _Ridotto(object):
    """Lo scaler di KaraDom con una misura un po' piu' piccola: solo per la scaletta."""

    def __init__(self, vero, k, dpi):
        # oltre il 125% di Windows le lettere crescono piu' delle righe: qui restano in proporzione
        self._vero, self._k, self._kf = vero, k, k * min(1.0, 125.0 / dpi)

    def s(self, v, minimum=1):
        return self._vero.s(v * self._k, minimum)

    def font(self, famiglia, size, *stile, minimum=5):
        return self._vero.font(famiglia, size * self._kf, *stile, minimum=max(5, int(minimum * self._kf)))

    def __getattr__(self, n):
        return getattr(self._vero, n)


def _quanto_scaletta(sc):
    """1 se la barra della scaletta (Cant, Brano, Ton, Aggiungi, voce) ci sta tutta, altrimenti di quanto ridurla."""
    import tkinter as tk
    import tkinter.font as tkfont
    r = getattr(sc, 'root', None) or tk._default_root
    dpi = _dpi(r)
    largo = r.winfo_screenwidth() - 290

    def m(size, testo, fam='Arial', peso='bold'):
        f = tkfont.Font(root=r, font=(fam, size, peso))
        return f.measure(testo), f.metrics('linespace')
    nomi = ('Sng:', 'Song (filter):', 'Key:', 'Add') if _inglese() else ('Cant:', 'Brano (filtro):', 'Ton:', 'Aggiungi')
    tondo = min(64, max(46, m(12, '0', 'Segoe UI')[1] + 12))

    def serve(k):
        g = _Ridotto(sc, k, dpi)
        n16 = g.font('Arial', 16, 'bold')[1]
        n = sum(m(n16, t)[0] + 14 for t in nomi[:3]) + int(3.3 * m(n16, '0')[1])
        n += (11 + 12 + 3) * m(n16, '0')[0] + 2 * tondo + 80
        n += max(m(g.font('Segoe UI', 12, 'bold')[1], nomi[3], 'Segoe UI')[0] + 22, m(g.font('Segoe UI', 9, 'bold')[1], '0', 'Segoe UI')[0] * 11 + 14) * 2
        return n
    k = 1.0
    while k > 0.45 and serve(k) > largo:
        k -= 0.02
    return k, dpi


def _dpi(w):
    return max(50.0, float(w.winfo_fpixels('1i')) / 0.96)


def _misura_scaletta(C):
    """La scaletta prende la sua misura da qui (vale dall'avvio: i pezzi nascono una volta sola)."""
    if C.__dict__.get('_g353_sc') == _VER:
        return

    def prendi(self):
        return self.__dict__.get('_scaler')

    def metti(self, v):
        try:
            if v is not None and not isinstance(v, _Ridotto) and _ATTIVA[0]:
                k, dpi = _quanto_scaletta(v)
                if k < 0.995 or dpi > 127:
                    v = _Ridotto(v, k, dpi)
                    print('[353] scaletta a misura %.2f (Windows %d%%)' % (k, dpi))
        except Exception as e:
            print('[353] misura scaletta: %s' % e)
        self.__dict__['_scaler'] = v
    C._scaler = property(prendi, metti)
    C._g353_sc = _VER


def _sec_chiaro(lib):
    """Contrasto elevato: le scritte grigie accanto ai tasti delle playlist si leggono come le altre."""
    hc, striscia = _contrasto(), getattr(lib, '_playlist_strip', None)
    if hc is None or striscia is None:
        return
    for w in striscia.winfo_children():
        if w.winfo_class() == 'Label' and str(w.cget('fg')).lower() in _GRIGI + ('#888888', '#888', 'gray', 'grey', '#aaaaaa', '#aaa', '#999999'):
            w.configure(fg=hc.get('window_text', '#ffffff'))


def _via_mix(lib):
    """Il MIX delle playlist (col suo filo) e i tre tasti degli snapshot non si mostrano."""
    b, dopo = getattr(lib, 'btn_pl_mixer', None), getattr(lib, '_pl_mixer_controls', None)
    if b is None or getattr(b, '_g353_via', False):
        return
    b._g353_via = True
    striscia = lib._playlist_strip
    fila = striscia.pack_slaves()
    suo = next((i for i, w in enumerate(fila) if w is b or b in list(_figli(w)) or w is getattr(b, '_bordo_holder', None)), None)
    if suo:
        filo = fila[suo - 1]
        if filo.winfo_class() == 'Frame' and not filo.winfo_children() and int(str(filo.cget('width'))) <= 4:
            filo.pack_forget()
        fila[suo].pack_forget()
    b.pack_forget()
    if dopo is not None:
        dopo.pack_forget()
        dopo.pack = dopo.pack_configure = lambda *a, **k: None
    print('[353] tasto MIX delle playlist tolto')


def _pl_grande(lib):
    """I brani delle playlist scritti grandi come quelli della scaletta, con la stessa altezza di riga."""
    tv = getattr(lib, '_pl_tree', None)
    if tv is None or getattr(tv, '_g353_gr', False):
        return
    try:
        if not tv.winfo_exists():
            return
        from tkinter import ttk
        F, S = lib._F, lib._S
        tv._g353_gr = True
        lib._pl_row_h = getattr(lib, '_sc_row_h', None) or S(44)
        ttk.Style().configure('PL.Treeview', font=F('Arial', 18, 'bold'), rowheight=lib._pl_row_h)
        for n, w in (('ton', 74), ('ext', 92)):
            tv.column(n, width=max(int(tv.column(n, 'width')), S(w)))
        tela = getattr(tv, '_g335_tela', None)
        f = getattr(tela, 'riga', None)
        for nome, cella in zip(getattr(getattr(f, '__code__', None), 'co_freevars', ()), getattr(f, '__closure__', None) or ()):
            if nome in ('f_tit', 'f_art'):
                cella.cell_contents = F('Arial', 18, 'bold')
            elif nome == 'f_ton':
                cella.cell_contents = F('Arial', 16, 'bold')
            elif nome == 'F':
                cella.cell_contents = lambda fam, n, *st, **k: F(fam, 14 if n == 12 else n, *st, **k)
        if tela is not None:
            tela.presto()
        tv.after(60, lambda: lib._pl_redraw_buttons())
    except Exception as e:
        print('[353] playlist grande: %s' % e)


_CANTANTE = 8     # lettere del campo del cantante


def _invito(campo):
    """«Cantante» sopra il campo vuoto: quello lungo di KaraDom non ci sta, ma gli altri pezzi lo cercano e quindi resta sotto."""
    import tkinter as tk
    if getattr(campo, '_g353_inv', None) is not None:
        return
    v = campo._g353_var = tk.StringVar(master=campo, value=campo.get())
    campo.configure(textvariable=v)
    l = campo._g353_inv = tk.Label(campo, anchor='w', bd=0, padx=2, pady=0, cursor='xterm')
    l.bind('<Button-1>', lambda e: campo.focus_set())

    def segui(*a):
        try:
            if v.get().strip().lower() in ('inserisci il cantante', 'enter singer'):
                hc = _contrasto()
                l.configure(text='Singer' if _inglese() else 'Cantante', font=campo.cget('font'), bg=campo.cget('bg'),
                            fg='#aebbf0' if hc is None else hc.get('window_text', '#ffffff'))
                l.place(x=0, y=0, relwidth=1, relheight=1, width=8)
            else:
                l.place_forget()
        except tk.TclError:
            pass
    v.trace_add('write', segui)
    segui()
    for ms in (500, 3000):     # i colori arrivano dopo
        campo.after(ms, segui)


def _campi_scaletta(lib):
    """I due campi si accorciano quanto serve perche' Ton e Aggiungi restino sullo schermo."""
    fila = lib._lbl_brano.master.master
    campi = (lib.entry_cantante, lib.entry_filtro)
    if fila.winfo_width() < 200:
        return
    largo = fila.winfo_width() - 4
    # «Brano:» e basta; il posto di «(filtro)» va al cantante e il campo del brano resta dov'e'
    import tkinter.font as tkfont
    et = lib._lbl_brano
    if '(' in str(et.cget('text')):
        et._g353_tutto = str(et.cget('text'))
        et.configure(text=et._g353_tutto.split('(')[0].strip() + ':')
    car = tkfont.Font(root=fila, font=et.cget('font'))
    libero = car.measure(getattr(et, '_g353_tutto', None) or et.cget('text')) - car.measure(et.cget('text'))
    largo_0 = max(1, tkfont.Font(root=fila, font=campi[0].cget('font')).measure('0'))
    in_piu = int(round(libero / largo_0))
    # Ton al centro del suo campo; la lente arriva a ridosso di Ton e il posto libero va alla ricerca
    ton, cerca = lib.entry_ton, lib.entry_filtro
    if str(ton.cget('justify')) != 'center':
        ton.configure(justify='center')
    if ton.master.winfo_manager() == 'pack' and not hasattr(ton.master, '_g353_ton'):
        ton.master._g353_ton = True
        ton.master.pack_configure(padx=(2, 4))
        for w in ton.master.winfo_children():
            if w.winfo_class() == 'Label' and w.winfo_manager() == 'pack':
                w.pack_configure(padx=(3, 3))
        ton.pack_configure(padx=(2, 5))
        cerca.master.pack_configure(padx=(_aria(cerca.master) // 2, 0))
    alto = max([c.winfo_reqheight() for c in campi]) + 14
    if alto > int(str(fila.cget('height'))):
        fila.configure(height=alto)
    # le cornici di Aggiungi e Togli voce non devono tagliare quello che contengono
    for b in _figli(lib._cornice_aggiungi):
        st = _stato_335(b)
        if st and (st.get('lungo') or 0) + 2 > int(str(lib._cornice_aggiungi.cget('width'))):
            lib._cornice_aggiungi.configure(width=st['lungo'] + 2)
    cv = getattr(lib, '_tv329_alto', None)
    q = cv.bbox('all') if cv is not None and cv.winfo_ismapped() else None
    if q and q[2] - q[0] + 4 > int(str(lib._cornice_voce.cget('width'))):
        lib._cornice_voce.configure(width=q[2] - q[0] + 4)
    fila.update_idletasks()
    for c in campi:
        base = getattr(c, '_g353_wb', None)
        if base is None:
            base = c._g353_wb = int(c.cget('width'))
    # il cantante tiene poco posto: quello che resta e' tutto del brano, coi bottoni in fondo a destra
    campi[0]._g353_wb = _CANTANTE + in_piu
    _invito(campi[0])
    serve = sum(w.winfo_reqwidth() + _aria(w) for w in fila.winfo_children() if w.winfo_manager() == 'pack')
    import tkinter.font as tkfont
    passo = max(1, tkfont.Font(root=fila, font=campi[0].cget('font')).measure('0'))
    ora = [int(c.cget('width')) for c in campi]
    pieno = serve + sum(c._g353_wb - n for c, n in zip(campi, ora)) * passo
    togli = max(0, -(-(pieno - largo) // passo))
    nuovi = [c._g353_wb for c in campi]
    basta = 6 + in_piu
    while togli > 0 and max(nuovi) > 5:
        i = 0 if nuovi[0] > min(basta, nuovi[1]) or nuovi[0] > nuovi[1] else 1
        nuovi[i] -= 1
        togli -= 1
    if campi[0].master.pack_info().get('expand'):
        campi[0].master.pack_configure(expand=False)
        fila.after(80, lambda: _ridisegna_scaletta())
    if nuovi != ora:
        for c, n in zip(campi, nuovi):
            c.configure(width=n)
        fila.after(80, lambda: _ridisegna_scaletta())
    # Aggiungi si era stretto mentre stava a meta' fuori: riprende la sua misura
    for b in _figli(lib._cornice_aggiungi):
        s = _stato_335(b)
        if s and s.get('maxw') and s['maxw'] < (s.get('lungo') or 0):
            s.pop('maxw')
            b._g335ridisegna()
    _testa_preferiti(lib)
    _via_mix(lib)
    _sec_chiaro(lib)
    _pl_grande(lib)


def _stato_335(b):
    f = getattr(b, '_g335ridisegna', None)
    for c in getattr(f, '__closure__', None) or ():
        if isinstance(c.cell_contents, dict) and 'lato' in c.cell_contents:
            return c.cell_contents
    return None


def _testa_preferiti(lib):
    """Preferiti e i suoi tasti stanno in un riquadro di misura fissa: con Windows ingrandito non devono uscirne."""
    t = getattr(lib, 'label_tree_header', None)
    dpi = _dpi(lib.slider_frame)
    if t is None or dpi <= 127 or getattr(t, '_g353_testa', None) == _VER:
        return
    t._g353_testa = _VER
    type(t).configure(t, font=('Arial', max(5, int(round(12 * 125.0 / dpi))), 'bold'))
    g = getattr(t, '_g353_et', None)
    if g:
        _vesti_etichetta(t, g[1])
    for b in t.master.winfo_children():
        s = _stato_335(b)
        if s:
            s['base'], s['lato'], s['tetto'] = min(s['base'], 40), min(s['lato'], 40), 40
            b._g335ridisegna()


def _segui_scaletta(lib):
    fila = lib._lbl_brano.master.master

    def dopo(e=None):
        if e is not None and getattr(fila, '_g353_l', None) == e.width:
            return
        if e is not None:
            fila._g353_l = e.width
        if not getattr(fila, '_g353_att', False):
            fila._g353_att = True
            fila.after(60, fai)

    def fai():
        fila._g353_att = False
        try:
            _campi_scaletta(lib)
        except Exception as e:
            print('[353] campi scaletta: %s' % e)
    if not hasattr(fila, '_g353_dopo'):
        fila.bind('<Configure>', lambda e: fila._g353_dopo(e), add='+')
    fila._g353_dopo = dopo
    dopo()
    fila.after(1200, dopo)


def _ridisegna_scaletta():
    """Solo quando la patch arriva a KaraDom aperto: le righe riprendono le colonne giuste."""
    try:
        import gc
        import moduli.libreria as L
        for o in gc.get_objects():
            if type(o) is L.LibreriaSlider:
                o._sc_redraw_all()
                _rivesti(o)
                o._posiziona_grip_tab()
                print('[353] scaletta ridisegnata, colonne %s' % (o._sc_get_col_x(),))
    except Exception as e:
        print('[353] scaletta: %s' % e)


def _a_caldo(G):
    import tkinter as tk
    r = getattr(tk, '_default_root', None)
    n = 0
    for c in list(_figli(r)) if r is not None else []:
        try:
            if isinstance(c, G) and c._text == 'MIX':
                _via_console(c)
                continue
            if isinstance(c, G) and c.winfo_exists() and _sigla(c._text) and _TASTI[_sigla(c._text)][4] != 'sinistra':
                c._g353_ora = None
                if getattr(c, '_g353_mis0', None) is not None:
                    c._bw, c._bh = _misure(c, _sigla(c._text))
                    tk.Canvas.configure(c, width=c._bw, height=c._bh)
                c._draw(c._t)
                _lega(c, _sigla(c._text))
                if _sigla(c._text) == 'SCA':
                    _adatta(c)
                    _etichette(c)
                    _rimisura(c)
                    _lettore(c)
                    c.after(400, _ridisegna_scaletta)
                n += 1
        except Exception as e:
            print('[353] a caldo: %s' % e)
    if n:
        print('[353] tasti ridisegnati: %d' % n)
    return n


def apply():
    if _spenta() or not _versione_5312():
        return False
    try:
        import moduli.glow_button as gb
    except Exception as e:
        print('[353] %s' % e)
        return False
    G = gb.GlowButton
    if getattr(G, '_ver353', None) == _VER:
        return True
    if '_o353_draw' not in G.__dict__:
        G._o353_draw = G._draw
    G._draw = _draw
    G._ver353 = _VER
    _aggancia_nomi()
    _aggancia_scaletta()
    _aggancia_pannelli()
    _oro()
    _elenco_rapidi()
    try:
        import threading
        import tkinter as tk
        r = getattr(tk, '_default_root', None)
        if r is not None:
            if threading.current_thread() is threading.main_thread():
                _a_caldo(G)
            else:
                r.after(0, lambda: _a_caldo(G))
    except Exception as e:
        print('[353] %s' % e)
    return True


# ------------------------------------------------------------------ blocco al centro: tempo, titolo, comandi, tonalita' e velocita'
_CENTRO = True          # False = tornano i due riquadri e i comandi a sinistra
_ORO = '#ffc928'
_NOTTE = '#11144d'     # il blu del cielo della schermata



def _notte(sca, hc):
    """La barra in basso dello stesso blu dello sfondo."""
    import tkinter as tk
    controls = sca.master.master
    if hc is not None:
        return
    for w in (controls.winfo_toplevel(), controls, sca.master):
        if str(w.cget('bg')) != _NOTTE:
            w.configure(bg=_NOTTE)
    for b in sca.master.winfo_children():
        if getattr(b, '_g353_mis0', None) is not None and b._g353_barra != _NOTTE:
            b._g353_barra = _NOTTE
            tk.Canvas.configure(b, bg=_NOTTE)
            b._g353_ora = None
            b._draw(b._t)


def _centro(sca):
    """Al posto dei due riquadri. I comandi di prima restano vivi fuori vista: questi premono quelli."""
    controls = sca.master.master
    c = getattr(controls, '_g353_centro', None)
    hc = _contrasto()
    alta = int(str(controls.cget('height')))
    _notte(sca, hc)
    if c is not None and c.ver == _VER and c.alta == alta and c.hc == hc and c.cv.winfo_exists():
        c._posa()
        return True
    if c is not None:
        c.via()
    p = _pezzi(controls)
    if p is None:
        return False
    _scambio_youtube(controls.winfo_toplevel(), p['scambio'])
    controls._g353_centro = _Centro(sca, controls, p, alta, hc)
    for w in p['vecchi']:
        if w.winfo_manager() != 'place':
            w.pack_forget()
            w.place(x=-6000, y=0)
    return True


def _pezzi(controls):
    from moduli.glow_panel import GlowPanel
    tasti = [b for b in _figli(controls) if b.winfo_class() == 'Button' and
             getattr(b, '_bordo_holder', None) is not None and getattr(b, 'image', None) is not None]
    pannelli = [w for w in controls.winfo_children() if isinstance(w, GlowPanel)]
    frecce = [w for w in controls.winfo_children() if w.winfo_class() == 'Button' and str(w.cget('text')) == '⇆']
    barra = [w for w in _figli(controls) if hasattr(w, '_on_release') and hasattr(w, 'variable')]
    if len(tasti) != 10 or len(pannelli) != 2 or len(frecce) != 1 or len(barra) != 1:
        return None

    def etichette(w):
        return [x for x in w.winfo_children() if x.winfo_class() == 'Label']
    p = dict(zip(('play', 'pausa', 'stop', 'indietro', 'avanti', 'fade', 'ton-', 'ton+', 'vel-', 'vel+'), tasti))
    p['scambio'], p['barra'] = frecce[0], barra[0]
    tempi = [x for x in etichette(barra[0].master) if str(x.cget('text')) != '/']
    p['tempo'], p['durata'] = tempi[0], tempi[-1]
    for n in ('ton', 'vel'):
        p[n] = [x for x in etichette(p[n + '-']._bordo_holder.master) if int(str(x.cget('width'))) == 5][0]
    dentro = [w for w in pannelli[0].body.winfo_children() if w.winfo_class() == 'Frame']
    p['cantante'], p['brano'] = etichette(dentro[0])[:2]
    p['tipo'] = etichette(dentro[1])[-1]
    p['ascolta'] = ([b for b in _figli(pannelli[1].body) if b.winfo_class() == 'Button'] or [None])[0]
    p['vecchi'] = [p['play']._bordo_holder.master.master, pannelli[0], frecce[0], pannelli[1]]
    return p


def _palla(d, stato, barra, hc, forte):
    """Tasto tondo: nero lucido col filo d'argento; quello al centro azzurro luminoso."""
    from PIL import Image, ImageDraw
    Z = 4
    N = d * Z
    im = Image.new('RGB', (N, N), barra)
    M = int(N * (0.085 if forte else 0.045))
    box = (M, M, N - M - 1, N - M - 1)
    if hc is not None:
        fondo = hc.get('highlight_bg', '#0000ff') if stato or forte else hc.get('button_face', '#000000')
        ImageDraw.Draw(im).ellipse(box, fill=_rgb(fondo), outline=_rgb(hc.get('window_text', '#ffffff')), width=2 * Z)
        return im.resize((d, d), Image.LANCZOS)
    tondo = Image.new('L', (N, N), 0)
    ImageDraw.Draw(tondo).ellipse(box, fill=255)
    filo = Image.new('L', (N, N), 0)
    ImageDraw.Draw(filo).ellipse(box, outline=255, width=max(Z, int(N * (0.05 if forte else 0.035))))
    if forte or stato:
        luce = (38, 160, 255) if forte else (110, 165, 255)
        alone = _sfuma(filo, M * (0.75 if forte else 1.3)).point(
            [min(255, int(v * (2.6 if forte else 1.5))) for v in range(256)])
        im.paste(Image.new('RGB', (N, N), luce), (0, 0), alone)
    su, giu = ((10, 44, 120), (24, 128, 246)) if forte else ((58, 62, 70), (8, 9, 12))
    if stato:
        su, giu = _misto(su, (255, 255, 255), 0.14), _misto(giu, (255, 255, 255), 0.14)
    if stato == 2:
        su, giu = giu, su
    col, arg = Image.new('RGB', (1, N)), Image.new('RGB', (1, N))
    for y in range(N):
        t = y / float(N - 1)
        col.putpixel((0, y), _misto(su, giu, t if forte else min(1.0, t * 1.7)))
        arg.putpixel((0, y), _misto((150, 220, 255), (40, 150, 255), t) if forte else
                     _misto((205, 212, 222), (74, 80, 90), min(1.0, t * 1.5)))
    im.paste(col.resize((N, N)), (0, 0), tondo)
    rif = Image.new('L', (N, N), 0)
    ImageDraw.Draw(rif).ellipse((int(N * .2), int(M * 1.5), int(N * .8), int(N * .45)), fill=70 if forte else 46)
    im.paste(Image.new('RGB', (N, N), (255, 255, 255)), (0, 0), _sfuma(rif, N * .05))
    im.paste(arg.resize((N, N)), (0, 0), filo)
    return im.resize((d, d), Image.LANCZOS)


_LATO = 36 / 114.0        # quanto prendono meno e piu': in mezzo resta giusto il posto per "100%"


def _pillola(w, h, barra, hc, su):
    """Meno, valore, piu': un solo riquadro con la casella nera in mezzo. su = 0, -1 o 1 (lato acceso)."""
    from PIL import Image, ImageDraw
    Z = 4
    W, H = w * Z, h * Z
    im = Image.new('RGB', (W, H), barra)
    r = int(H * .34)
    a, b = int(W * _LATO), int(W * (1 - _LATO))
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).rounded_rectangle((Z, Z, W - Z - 1, H - Z - 1), r, fill=255)
    col = Image.new('RGB', (1, H))
    for y in range(H):
        col.putpixel((0, y), _rgb(hc.get('button_face', '#000000')) if hc is not None else
                     _misto((54, 60, 72), (16, 19, 27), y / float(H - 1)))
    f = col.resize((W, H))
    if su:
        f.paste(_rgb(hc.get('highlight_bg', '#0000ff')) if hc is not None else (44, 92, 168),
                (0, 0, a, H) if su < 0 else (b, 0, W, H))
    im.paste(f, (0, 0), m)
    d = ImageDraw.Draw(im)
    filo = _rgb(hc.get('window_text', '#ffffff')) if hc is not None else (112, 120, 136)
    d.rounded_rectangle((Z, Z, W - Z - 1, H - Z - 1), r, outline=filo, width=int(Z * 1.3))
    d.rounded_rectangle((a, Z, b, H - Z - 1), int(r * .45), fill=(0, 0, 0), outline=filo, width=int(Z * 1.3))
    return im.resize((w, h), Image.LANCZOS)


class _Riquadri(object):
    """Le sezioni della barra, ognuna nel suo riquadro: testi, comandi e tasti."""

    def __init__(self, c):
        import tkinter as tk
        self.c, self.ora, self.foto = c, None, []
        self.cv = tk.Canvas(c.controls, bg='#000000' if c.hc is not None else c.fondo, bd=0, highlightthickness=0, takefocus=0)
        self.cv.place(x=0, y=0, relwidth=1, relheight=1)
        tk.Misc.lower(self.cv)

    def mostra(self, larga, r):
        if self.ora == (larga, r):
            return
        self.ora = (larga, r)
        from PIL import ImageTk
        self.cv.delete('all')
        foto = []
        for a, b in r:
            if b - a > 20:
                foto.append(ImageTk.PhotoImage(self._fai(b - a, self.c.alta), master=self.cv))
                self.cv.create_image(a, 0, image=foto[-1], anchor='nw')
        self.foto = foto

    def _fai(self, w, h):
        from PIL import Image, ImageChops, ImageDraw
        c, Z = self.c, 2
        fuori = _rgb(str(self.cv.cget('bg')))
        W, H, m = w * Z, h * Z, max(1, c.u(1)) * Z
        box, rr = (m, m, W - m - 1, H - m - 1), c.u(9) * Z
        im = Image.new('RGB', (W, H), fuori)
        d = ImageDraw.Draw(im)
        filo = max(1, int(round(c.u(10) / 8.0))) * Z
        if c.hc is not None:
            d.rounded_rectangle(box, rr, fill=c.barra, outline=_rgb(c.testo), width=filo)
            return im.resize((w, h), Image.LANCZOS)
        d.rounded_rectangle(box, rr, fill=c.barra, outline=(44, 84, 158), width=filo)
        linea = Image.new('L', (W, H), 0)
        ImageDraw.Draw(linea).rounded_rectangle(box, rr, outline=255, width=filo)
        # la luce corre sul bordo di sopra e, piu' piano, su quello di sotto
        luce = Image.new('L', (128, 2))
        for x in range(128):
            t = x / 127.0
            for y, dove, forza in ((0, .62, 1.0), (1, .40, .70)):
                luce.putpixel((x, y), int(255 * forza * max(0.0, 1 - ((t - dove) / .62) ** 2)))
        su = luce.crop((0, 0, 128, 1)).resize((W, H // 2), Image.BICUBIC)
        sotto = luce.crop((0, 1, 128, 2)).resize((W, H - H // 2), Image.BICUBIC)
        luce = Image.new('L', (W, H))
        luce.paste(su, (0, 0))
        luce.paste(sotto, (0, H // 2))
        basso = Image.new('L', (1, H), 0)                       # solo sopra e sotto, non sui fianchi
        for y in range(H):
            basso.putpixel((0, y), int(255 * max(0.0, 1 - min(y, H - 1 - y) / float(rr * 1.3))))
        luce = ImageChops.multiply(luce, basso.resize((W, H)))
        alone = _sfuma(linea, c.u(2) * Z).point([min(255, int(v * 1.7)) for v in range(256)])
        im.paste((30, 130, 255), (0, 0), ImageChops.multiply(alone, luce))
        im.paste((120, 215, 255), (0, 0), ImageChops.multiply(linea, luce))
        return im.resize((w, h), Image.LANCZOS)

    def via(self):
        try:
            self.cv.destroy()
        except Exception:
            pass


class _Centro(object):
    def __init__(self, sca, controls, p, alta, hc):
        import tkinter as tk
        import tkinter.font as tkfont
        self.ver, self.alta, self.hc, self.p = _VER, alta, hc, p
        self.sca, self.controls, self.root = sca, controls, sca.winfo_toplevel()
        k = alta / 104.0 / _CORNICE
        u = self.u = lambda n: int(round(n * k))
        self.fondo = str(controls.cget('bg'))
        self.barra = _rgb_di(controls, self.fondo)
        self.W, self.LC, self.S = u(632), u(500), u(132)     # S = dove cominciano tempo e comandi
        self.testo = hc.get('window_text', '#ffffff') if hc is not None else '#f2f5fa'
        self.oro = self.testo if hc is not None else _ORO
        self.giu_di = (alta - u(104)) // 2
        self.sotto = _Riquadri(self)
        self.cv = cv = tk.Canvas(controls, width=self.W, height=u(104), bg=self.fondo, bd=0, highlightthickness=0, takefocus=0)
        self.f = tkfont.Font(root=cv, family='Segoe UI', size=-max(7, u(13)), weight='bold')
        self.fm = tkfont.Font(root=cv, family='Segoe UI', size=-max(7, u(14)), weight='bold')
        self.foto, self.zone, self.prima = {}, [], {}
        self.su = self.giu = self.trascina = self.tip = self.tip_dopo = None
        self.vivo = True
        self._fisso()
        self.scelta = _Scelta(self)
        self._tasto_togli()
        self.sinistra = _Sinistra(self, sca)
        for ev, fa in (('<Motion>', self._muovi), ('<Leave>', self._esci), ('<ButtonPress-1>', self._premi),
                       ('<B1-Motion>', self._tira), ('<ButtonRelease-1>', self._lascia), ('<Button-3>', self._destro)):
            cv.bind(ev, fa)
        controls.bind('<Configure>', lambda e: self._posa(), add='+')
        sca.master.bind('<Configure>', lambda e: self._posa(), add='+')
        self._posa()
        self._giro()

    # ---- disegno
    def _img(self, nome, fa):
        from PIL import ImageTk
        if nome not in self.foto:
            self.foto[nome] = ImageTk.PhotoImage(fa(), master=self.cv)
        return self.foto[nome]

    def _segno(self, nome, alto, tinta):
        from PIL import Image
        g = _glifo(nome, tinta)
        q = alto / float(max(g.size))
        return g.resize((max(1, int(round(g.width * q))), max(1, int(round(g.height * q)))), Image.LANCZOS)

    def _tasto_img(self, d, glifo, forte, stato):
        def fa():
            im = _palla(d, stato, self.barra, self.hc, forte)
            tinta = '#ffffff'
            if self.hc is not None:
                tinta = self.hc.get('highlight_text' if stato or forte else 'button_text', '#ffffff')
            if glifo == 'scambio':
                g = _due_frecce('#31f08a' if self.hc is None and not forte else tinta, int(d * .60))
            else:
                g = self._segno(glifo, int(round(d * (.42 if forte else .44))), tinta)
            x = (d - g.width) // 2 + (max(1, d // 26) if glifo == 'play' else 0)
            im.paste(g, (x, (d - g.height) // 2), g)
            return im
        return self._img((d, glifo, forte, stato), fa)

    def _fisso(self):
        cv, u, LC, S = self.cv, self.u, self.LC, self.S
        self.y_t = u(13)
        self.i_tempo = cv.create_text(S + u(4), self.y_t, text='00:00', font=self.fm, fill=self.testo, anchor='w')
        self.i_durata = cv.create_text(S + LC - u(4), self.y_t, text='00:00', font=self.fm, fill=self.testo, anchor='e')
        lato = self.fm.measure('00:00') + u(16)
        self.x0, self.x1 = S + lato, S + LC - lato
        self.hb = max(8, u(16))
        vuota, self.piena = self._strisce(self.x1 - self.x0, self.hb)
        cv.create_image(self.x0, self.y_t, image=self._img('vuota', lambda: vuota), anchor='w')
        self.i_piena = cv.create_image(self.x0, self.y_t, anchor='w')
        self.i_pomo = cv.create_image(self.x0, self.y_t, image=self._img('pomo', self._pomo))
        # titolo
        self.y_n, hr = u(38), u(22)
        cv.create_image(S, self.y_n, image=self._img('riga', lambda: self._riga(LC, hr)), anchor='w')
        cv.create_image(S + u(17), self.y_n, image=self._img('nota', lambda: self._segno(
            'music-notes', u(13), self.testo if self.hc is not None else '#2ea2ff')))
        self.x_n = S + u(34)
        self.i_nome = cv.create_text(self.x_n, self.y_n, text='', font=self.f, fill=self.testo, anchor='w')
        # comandi
        y = u(77)
        for nome, x, d, glifo in (('togli', 70, 38, 'eject'), ('indietro', 126, 42, 'skip-back'), ('stop', 186, 42, 'stop'),
                                  ('pp', 250, 52, 'play'), ('avanti', 314, 42, 'skip-forward'),
                                  ('fade', 374, 38, 'arrows-clockwise'), ('scambio', 430, 38, 'scambio')):
            X, D = S + u(x), u(d)
            i = cv.create_image(X, y, image=self._tasto_img(D, glifo, nome == 'pp', 0))
            self.zone.append(dict(nome=nome, box=(X - D // 2, y - D // 2, X + D // 2, y + D // 2), i=i, d=D,
                                  glifo=glifo, forte=nome == 'pp'))
        # tonalita' e velocita'
        X, w, h = u(1), u(114), u(27)
        q = int(round(w * _LATO))
        for n, testo, glifo, yt, yp in (('ton', self._p('Tonalit\xe0', 'Key'), 'music-notes', 12, 35),
                                        ('vel', self._p('Velocit\xe0', 'Speed'), 'gauge', 63, 86)):
            cv.create_image(X + u(10), u(yt), image=self._img('i' + n, lambda g=glifo: self._segno(g, u(17), self.oro)))
            cv.create_text(X + u(25), u(yt), text=testo, font=self.f, fill=self.testo, anchor='w')
            i = cv.create_image(X, u(yp), image=self._img((n, 0), lambda: _pillola(w, h, self.barra, self.hc, 0)), anchor='w')
            setattr(self, 'i_' + n, cv.create_text(X + w // 2, u(yp), text='', font=self.fm, fill=self.testo))
            y0, y1 = u(yp) - h // 2, u(yp) + h // 2
            for v, a, b, g in ((-1, X, X + q, 'minus'), (1, X + w - q, X + w, 'plus')):
                cv.create_image((a + b) // 2, u(yp), image=self._img(g, lambda g=g: self._segno(g, u(15), self.testo)))
                self.zone.append(dict(nome=n + ('-' if v < 0 else '+'), box=(a, y0, b, y1), i=i, pill=(n, w, h), lato=v))

    def _strisce(self, w, h):
        from PIL import Image, ImageDraw
        Z = 4
        r = []
        for piena in (False, True):
            im = Image.new('RGB', (w * Z, h * Z), self.barra)
            q = int(h * Z * .30)
            box = (0, q, w * Z - 1, h * Z - q - 1)
            rr = (box[3] - box[1]) // 2
            m = Image.new('L', im.size, 0)
            ImageDraw.Draw(m).rounded_rectangle(box, rr, fill=255)
            if self.hc is not None:
                im.paste(_rgb(self.hc.get('highlight_bg', '#00ffff') if piena else '#000000'), (0, 0), m)
                ImageDraw.Draw(im).rounded_rectangle(box, rr, outline=_rgb(self.testo), width=Z)
            elif piena:
                im.paste((20, 120, 235), (0, 0), _sfuma(m, h * Z * .10).point([int(v * .75) for v in range(256)]))
                col = Image.new('RGB', (1, h * Z))
                for y in range(h * Z):
                    col.putpixel((0, y), _misto((120, 210, 255), (14, 110, 235),
                                                min(1.0, max(0.0, (y - q) / float(box[3] - q)))))
                im.paste(col.resize(im.size), (0, 0), m)
            else:
                im.paste((30, 34, 44), (0, 0), m)
                ImageDraw.Draw(im).rounded_rectangle(box, rr, outline=(96, 104, 120), width=Z)
            r.append(im.resize((w, h), Image.LANCZOS))
        return r

    def _pomo(self):
        from PIL import Image, ImageDraw
        d, Z = self.hb, 4
        im = Image.new('RGBA', (d * Z, d * Z), (255, 255, 255, 0))
        ImageDraw.Draw(im).ellipse((Z, Z, d * Z - Z - 1, d * Z - Z - 1), fill=(255, 255, 255, 255),
                                   outline=(150, 190, 235, 255) if self.hc is None else (0, 0, 0, 255), width=Z)
        return im.resize((d, d), Image.LANCZOS)

    def _riga(self, w, h):
        from PIL import Image, ImageDraw
        Z = 4
        im = Image.new('RGB', (w * Z, h * Z), self.barra)
        ImageDraw.Draw(im).rounded_rectangle((Z, Z, w * Z - Z - 1, h * Z - Z - 1), int(h * Z * .32),
                                             fill=(0, 0, 0) if self.hc is not None else (9, 19, 38),
                                             outline=_rgb(self.testo) if self.hc is not None else (58, 78, 112), width=Z)
        return im.resize((w, h), Image.LANCZOS)

    def _p(self, it, en):
        return en if _inglese() else it

    # ---- posto: al centro della finestra, senza finire sotto i tasti di destra
    def _posa(self):
        try:
            if not self.vivo:
                return
            if self.sinistra.sigle != self.sinistra.volute():
                self.sinistra.via()
                self.sinistra = _Sinistra(self, self.sca)
            larga = self.controls.winfo_width()
            if larga < 300:
                larga = _finestra(self.controls)
            # play al centro esatto della finestra; se i tasti di destra non ci stanno si cede il minimo
            tasti = self.sca.master.winfo_reqwidth()
            x = (larga - self.LC) // 2 - self.S
            u = self.u
            x = min(x, larga - tasti - self.W - u(34))
            x = max(x, min(self.sinistra.serve() + u(34), larga - tasti - self.W - u(34)))
            lato = self.sinistra.posa(x - u(14))
            x = max(u(12), x)
            aria = u(22) + max(0, larga - x - self.W - tasti - u(34)) // 2
            if self.prima.get('x') != (x, aria):
                self.prima['x'] = (x, aria)
                self.cv.place(x=x, y=self.giu_di)
                self.sca.master.pack_configure(side='left', padx=(x + self.W + aria, 0))
            r = [(x - u(8), x + self.W + u(8)), (x + self.W + u(14), larga - u(4))]
            if lato:
                r.insert(0, lato)
            self.sotto.mostra(larga, r)
        except Exception as e:
            print('[353] centro: %s' % e)

    # ---- valori
    def _giro(self):
        if not self.vivo:
            return
        try:
            if not self.cv.winfo_exists():
                self.vivo = False
                return
            self._valori()
        except Exception as e:
            if self.prima.get('errore') != str(e):
                self.prima['errore'] = str(e)
                print('[353] centro: %s' % e)
        self.cv.after(100, self._giro)

    def _metti(self, i, testo):
        if self.prima.get(i) != testo:
            self.prima[i] = testo
            self.cv.itemconfigure(i, text=testo)

    def _valori(self):
        p = self.p
        self._metti(self.i_tempo, str(p['tempo'].cget('text')))
        self._metti(self.i_durata, str(p['durata'].cget('text')))
        ton, vel = str(p['ton'].cget('text')), str(p['vel'].cget('text'))
        self._metti(self.i_ton, ton)
        self._metti(self.i_vel, vel)
        nome = self._titolo()
        if self.prima.get('nome') != nome:
            self.prima['nome'] = nome
            posto = self.S + self.LC - self.u(12) - self.x_n
            t = nome
            while t and self.f.measure(t + ('' if t == nome else '…')) > posto:
                t = t[:-1]
            self.cv.itemconfigure(self.i_nome, text=t if t == nome else t.rstrip() + '…')
        if self.trascina is None:
            self._segna_tempo(float(p['barra'].variable.get()) / 100.0)
        for z in self.zone[:7]:
            if z['nome'] == 'pp':
                nuovo = ('pause' if self._suona() else 'play', True)
            elif z['nome'] == 'scambio':
                nuovo = ('scambio', bool(self._prossimo()))
            else:
                continue
            if (z['glifo'], z['forte']) != nuovo:
                z['glifo'], z['forte'] = nuovo
                self._vesti(z)

    def _titolo(self):
        p = self.p
        brano, cantante, tipo = [str(p[n].cget('text')).strip() for n in ('brano', 'cantante', 'tipo')]
        if brano in ('', '---'):
            return self._p('Nessun brano caricato', 'No song loaded')
        if brano.endswith('…') or cantante.endswith('…'):
            # nel riquadro di prima e' gia' tagliato: si riprende dal nome del file
            import os
            f = os.path.splitext(os.path.basename(str(getattr(self._sistema(), 'current_file', '') or '')))[0]
            intero = []
            for v in (brano, cantante):
                q = [x.strip() for x in f.split(' - ', 1) + [f] if v.endswith('…') and
                     x.strip().lower().startswith(v[:-1].strip().lower())]
                intero.append(q[0] if q else v)
            brano, cantante = intero
        t = brano if cantante in ('', '---') else '%s – %s' % (brano, cantante)
        return t if tipo in ('', '---') else '%s (%s)' % (t, tipo)

    def _sistema(self):
        return getattr(self.root, '_karadom_system', None)

    def _suona(self):
        s = self._sistema()
        return bool(getattr(s, 'is_playing', False)) and not getattr(s, 'is_paused', False)

    def _prossimo(self):
        d = getattr(self.root, 'prenotazione_corrente', None)
        if not isinstance(d, dict) or not d.get('path'):
            return ''
        t = ' - '.join(str(v) for v in (d.get('cantante'), d.get('brano')) if v)
        return '%s (%s)' % (t, d['ext']) if d.get('ext') else t

    def _link(self):
        return _e_youtube(self.root.prenotazione_corrente.get('path'))

    def _segna_tempo(self, q):
        from PIL import ImageTk
        n = int(round(max(0.0, min(1.0, q)) * (self.x1 - self.x0)))
        if self.prima.get('px') == n:
            return
        self.prima['px'] = n
        if n > 0:
            foto = ImageTk.PhotoImage(self.piena.crop((0, 0, n, self.piena.height)), master=self.cv)
            self.cv.itemconfigure(self.i_piena, image=foto)
            self.foto['piena'] = foto
        else:
            self.cv.itemconfigure(self.i_piena, image='')
        self.cv.coords(self.i_pomo, self.x0 + n, self.y_t)

    # ---- mouse
    def _zona(self, e):
        for z in self.zone:
            a, b, c, d = z['box']
            if a <= e.x <= c and b <= e.y <= d:
                return z
        return None

    def _sul_tempo(self, e):
        return self.x0 - self.hb // 2 <= e.x <= self.x1 + self.hb // 2 and abs(e.y - self.y_t) <= self.hb // 2 + 2

    def _vesti(self, z):
        if 'pill' in z:
            n, w, h = z['pill']
            s = self.su['lato'] if self.su is not None and self.su.get('pill') == z['pill'] else 0
            im = self._img((n, s), lambda: _pillola(w, h, self.barra, self.hc, s))
        else:
            im = self._tasto_img(z['d'], z['glifo'], z['forte'], 2 if z is self.giu else (1 if z is self.su else 0))
        self.cv.itemconfigure(z['i'], image=im)

    def _muovi(self, e):
        z = self._zona(e)
        mano = 'hand2' if z is not None or self._sul_tempo(e) else ''
        if self.prima.get('mano') != mano:
            self.prima['mano'] = mano
            self.cv.configure(cursor=mano)
        sul = z is None and self._sul_tempo(e) and self.trascina is None
        if sul != self.prima.get('sul', False):
            self.prima['sul'] = sul
            if sul:
                self._via_tip()
                self.tip_dopo = self.cv.after(450, lambda x=e.x: self._mostra_tip({'nome': 'tempo', 'box': (x, self.y_t - self.hb // 2, x, self.y_t)}))
            elif z is self.su:
                self._via_tip()
        if z is self.su:
            return
        prima, self.su = self.su, z
        for q in (prima, z):
            if q is not None:
                self._vesti(q)
        if not sul:
            self._via_tip()
        if z is not None:
            self.tip_dopo = self.cv.after(450, lambda: self._mostra_tip(z))

    def _esci(self, e=None):
        self.prima['sul'] = False
        prima, self.su = self.su, None
        if prima is not None:
            self._vesti(prima)
        self._via_tip()

    def _premi(self, e):
        self._via_tip()
        z = self._zona(e)
        if z is not None:
            self.giu = self.su = z
            self._vesti(z)
        elif self._sul_tempo(e):
            self.trascina = 0.0
            # la barra vera crede di essere premuta: cosi' smette di aggiornarsi finche' si trascina
            self.p['barra'].event_generate('<ButtonPress-1>', x=1, y=1)
            self._tira(e)

    def _tira(self, e):
        if self.trascina is not None:
            self.trascina = max(0.0, min(1.0, (e.x - self.x0) / float(self.x1 - self.x0)))
            self._segna_tempo(self.trascina)

    def _lascia(self, e):
        if self.trascina is not None:
            q, self.trascina = self.trascina, None
            self.p['barra'].variable.set(q * 100.0)
            self.p['barra'].event_generate('<ButtonRelease-1>', x=1, y=1)
            return
        z, self.giu = self.giu, None
        if z is not None:
            self._vesti(z)
            if self._zona(e) is z:
                self.premi(z['nome'])

    def premi(self, nome):
        if nome == 'pp':
            # lo stesso tasto: suona -> pausa, in pausa -> riprende, fermo -> play
            nome = 'pausa' if self._suona() or getattr(self._sistema(), 'is_paused', False) else 'play'
        if nome == 'togli':
            return self.togli()
        self.p[nome].invoke()

    def togli(self):
        """Ferma e toglie il brano caricato: si torna come appena aperto, col logo. Il prossimo resta dov'e'."""
        s, p = self._sistema(), self.p
        if s is None:
            return
        p['stop'].invoke()
        s.current_file = s._original_file = None
        for n in ('cantante', 'brano', 'tipo'):
            p[n].configure(text='---')
        pub = getattr(s, 'monitor_pubblico', None)
        for fa in (getattr(getattr(s, 'monitor', None), 'show_logo', None), getattr(pub, 'reset', None),
                   getattr(getattr(pub, 'monitor_frame', None), 'show_logo', None)):
            try:
                if fa is not None:
                    fa()
            except Exception as e:
                print('[353] togli: %s' % e)

    def _tasto_togli(self):
        """U, se non si sta scrivendo in un campo."""
        r = self.root
        if not hasattr(r, '_g353_u'):
            def premuto(e):
                try:
                    w = r.focus_get()
                    if w is None or w.winfo_class() not in ('Entry', 'Text', 'TEntry', 'Spinbox', 'TSpinbox', 'TCombobox', 'Listbox'):
                        r._g353_u()
                except KeyError:
                    pass
            for t in ('<u>', '<U>'):
                r.bind(t, premuto, add='+')
        r._g353_u = lambda: self.togli() if self.vivo else None

    def _destro(self, e):
        z = self._zona(e)
        if z is not None and z['nome'] == 'scambio':
            if self.p['ascolta'] is not None and self._prossimo() and not self._link():
                self.p['ascolta'].invoke()
            return 'break'

    # ---- suggerimenti
    def _frase(self, nome):
        P = self._p
        if nome == 'scambio':
            q = self._prossimo()
            t = P('Carica il prossimo brano', 'Load the next song') + ' (Ctrl+F5)'
            if q:
                t += '\n%s: %s' % (P('Prossimo', 'Next'), q)
                if not self._link():
                    t += '\n' + P('Tasto destro: preascolto', 'Right click: preview')
            return t
        return {'tempo': P('Clicca o trascina per spostarti nel brano', 'Click or drag to move inside the song'), 'togli': P('Togli il brano caricato (U)', 'Unload the song (U)'),
                'indietro': P('Indietro di 10 secondi (R)', 'Back 10 seconds (R)'), 'stop': 'Stop (Z)',
                'pp': P('Pausa (Spazio)', 'Pause (Space)') if self._suona() else P('Play (O)  -  Riprendi (Spazio)', 'Play (O)  -  Resume (Space)'),
                'avanti': P('Avanti di 10 secondi (F)', 'Forward 10 seconds (F)'), 'fade': P('Dissolvenza e stop (Q)', 'Fade out and stop (Q)'),
                'ton-': P('Abbassa di un semitono (-)', 'Down one semitone (-)'), 'ton+': P('Alza di un semitono (+)', 'Up one semitone (+)'),
                'vel-': P('Rallenta del 5% (Pag↓)', 'Slower by 5% (PgDn)'), 'vel+': P('Accelera del 5% (Pag↑)', 'Faster by 5% (PgUp)')}[nome]

    def _mostra_tip(self, z):
        import tkinter as tk
        self.tip_dopo = None
        if not self.vivo or (z['nome'] != 'tempo' and self.su is not z):
            return
        self.tip = t = tk.Toplevel(self.cv)
        t.withdraw()
        t.overrideredirect(True)
        t.attributes('-topmost', True)
        tk.Label(t, text=self._frase(z['nome']), bg='#000000', fg='#FFD700', font=('Arial', 9, 'bold'), justify='left',
                 relief='solid', bd=1, padx=6, pady=3).pack()
        t.update_idletasks()
        x = self.cv.winfo_rootx() + (z['box'][0] + z['box'][2]) // 2 - t.winfo_reqwidth() // 2
        y = self.cv.winfo_rooty() + z['box'][1] - t.winfo_reqheight() - 6
        t.geometry('+%d+%d' % (x, y))
        t.deiconify()

    def _via_tip(self):
        if self.tip_dopo is not None:
            self.cv.after_cancel(self.tip_dopo)
            self.tip_dopo = None
        if self.tip is not None:
            try:
                self.tip.destroy()
            except Exception:
                pass
            self.tip = None

    def via(self):
        self.vivo = False
        self.sotto.via()
        self.sinistra.via()
        try:
            self._via_tip()
            self.cv.destroy()
        except Exception:
            pass


# ------------------------------------------------------------------ finestra Tasti Rapidi
def _elenco_rapidi():
    """L'elenco completo: prima i tasti funzione, poi gli altri come funzionano oggi."""
    try:
        import moduli.tasti_rapidi as T
        C = T.TastiRapidiWindow
        if getattr(C, '_g353', None) == _VER:
            return
        prima = C.__dict__.get('_o353_widgets') or C._create_widgets
        sezione = C.__dict__.get('_o353_sezione') or C._create_section
        C._o353_widgets, C._o353_sezione = prima, sezione

        def _create_section(self, titolo, voci):
            if not getattr(self, '_g353_muta', False):
                sezione(self, titolo, voci)

        def _create_widgets(self):
            self._g353_muta = bool(_ATTIVA[0] and _CON_RAPIDI)
            prima(self)
            if not self._g353_muta:
                return
            self._g353_muta = False
            for titolo, voci in _tutti_i_rapidi():
                sezione(self, titolo, voci)
            # la rotella funziona anche sopra le scritte
            tela = self.scrollable_frame.master
            for w in _figli(self.scrollable_frame):
                w.bind('<MouseWheel>', lambda e: tela.yview_scroll(int(-e.delta / 120), 'units'))
        C._create_section, C._create_widgets = _create_section, _create_widgets
        C._g353 = _VER
    except Exception as e:
        print('[353] elenco tasti rapidi: %s' % e)


def _tutti_i_rapidi():
    L = 1 if _inglese() else 0
    spazio = ('Spazio', 'Space')
    funzione = [(_rapido(s), _TASTI[s][L]) for s in _TASTI if s in _NUOVI and s in _VIVI]
    if 'SCAMBIO' in _VIVI:
        funzione.append((_rapido('SCAMBIO'), ('Carica il prossimo brano', 'Load the next song')[L]))
    r = [(('⚡ Tasti funzione (lo stesso tasto apre e chiude)', '⚡ Function keys (the same key opens and closes)')[L], funzione)]
    for titolo, voci in (
        (('\U0001f3b5 Riproduzione', '\U0001f3b5 Playback'), (
            ('O', ('Play, o ricomincia da capo', 'Play, or start again')), (spazio, ('Pausa / Riprendi', 'Pause / Resume')),
            ('Z', ('Stop', 'Stop')), ('U', ('Togli il brano caricato', 'Unload the song')), ('Q', ('Dissolvenza e stop', 'Fade out and stop')),
            ('R', ('Indietro di 10 secondi', 'Back 10 seconds')), ('F', ('Avanti di 10 secondi', 'Forward 10 seconds')),
            ('Ctrl+Alt+O', ('Chiudi i pannelli e Play', 'Close panels and Play')))),
        (('\U0001f39a️ Tonalit\xe0 e velocit\xe0', '\U0001f39a️ Key and speed'), (
            ('+', ('Alza di un semitono', 'Up one semitone')), ('-', ('Abbassa di un semitono', 'Down one semitone')),
            (('Pag↑', 'PgUp'), ('Accelera del 5%', 'Faster by 5%')), (('Pag↓', 'PgDn'), ('Rallenta del 5%', 'Slower by 5%')),
            ('T', ('Tonalit\xe0 e velocit\xe0 come in origine', 'Reset key and speed')))),
        (('\U0001f50a Volume e schermo', '\U0001f50a Volume and screen'), (
            (('Maiusc+↑', 'Shift+↑'), ('Alza il volume del 5%', 'Volume up 5%')),
            (('Maiusc+↓', 'Shift+↓'), ('Abbassa il volume del 5%', 'Volume down 5%')),
            ('N', ('Normalizzazione volumi s\xec/no', 'Volume normalization on/off')),
            ('M', ('Melodia del MIDI s\xec/no', 'MIDI melody on/off')),
            ('W', ('Cambia la grandezza del testo', 'Change text size')),
            ('Ctrl+K', ('Apri/chiudi il monitor pubblico', 'Open/close the public monitor')),
            ('F11', ('Dentro il monitor pubblico: schermo intero (anche doppio clic)',
                     'Inside the public monitor: full screen (or double click)')))),
        (('\U0001f4c2 Pannelli', '\U0001f4c2 Panels'), (
            ('Home', ('Apri/chiudi la scaletta', 'Open/close the set list')),
            ('P', ('Apri le playlist / torna ai preferiti', 'Open playlists / back to favourites')),
            ('S', ('Apri/chiudi i jingle', 'Open/close jingles')),
            ('Backspace', ('Apri la scaletta e cerca un brano', 'Open the set list and search')),
            ('Esc', ('Chiudi il pannello aperto', 'Close the open panel')))),
        (('\U0001f4cb Con la scaletta aperta', '\U0001f4cb With the set list open'), (
            ('Ctrl+1 ... 9', ('Fai partire la riga da 1 a 9', 'Play row 1 to 9')), (spazio, ('Preascolto della riga', 'Preview the row')),
            ('G', ('Sposta la prima riga in fondo', 'Move the first row to the end')))),
        (('\U0001f39b️ Con i jingle aperti', '\U0001f39b️ With jingles open'), (
            ('1 ... 9, 0', ('Fai partire il jingle da 1 a 10', 'Play jingle 1 to 10')),
            ('\\', ('Ferma tutti i jingle', 'Stop all jingles')))),
    ):
        r.append((titolo[L], [(a if isinstance(a, str) else a[L], b[L]) for a, b in voci]))
    return r


# ------------------------------------------------------------------ la riga scelta in scaletta e' il prossimo brano
class _Scelta(object):
    def __init__(self, centro):
        self.c, self.mia, self.dopo = centro, None, None
        r = centro.root
        r._g353_tocco, r._g353_parte = self._tocco, self._parte
        vecchio = r.__dict__.pop('_g353_lettore', None)           # il lettore della versione di prima
        if vecchio is not None:
            vecchio.ferma()
        self._giro()

    def _giro(self):
        if not self.c.vivo:
            return
        try:
            self._aggancia()
        except Exception as e:
            print('[353] scelta: %s' % e)
        self.c.cv.after(500, self._giro)

    def _aggancia(self):
        """Selezionare una riga della scaletta basta."""
        lib = getattr(self.c._sistema(), 'libreria', None) or _SCALETTA.get('lib')
        if lib is None or '_g353_tocco' in lib.__dict__ or not hasattr(lib, 'select_riga'):
            return
        vera, root = lib.select_riga, self.c.root
        lib._g353_tocco = True

        def select_riga(i, *a, **k):
            r = vera(i, *a, **k)
            try:
                fa = getattr(root, '_g353_tocco', None)
                if fa is not None and 0 <= i < len(lib.righe):
                    fa(lib.righe[i])
            except Exception as e:
                print('[353] scelta: %s' % e)
            return r
        lib.select_riga = select_riga
        suona = lib.play_brano

        def play_brano(path, *a, **k):
            try:
                fa = getattr(root, '_g353_parte', None)
                if fa is not None:
                    fa(str(path or k.get('brano') or ''))
            except Exception as e:
                print('[353] scelta: %s' % e)
            return suona(path, *a, **k)
        lib.play_brano = play_brano

    def _parte(self, path):
        """Fatto partire dalla sua riga: non e' piu' il prossimo."""
        d = getattr(self.c.root, 'prenotazione_corrente', None)
        if path and path == self.mia and isinstance(d, dict) and d.get('path') == path:
            self.mia = None
            for k in ('cantante', 'brano', 'path', 'ext'):
                d[k] = None

    def _tocco(self, riga):
        if not self.c.vivo:
            return
        n = [str((x.get() if hasattr(x, 'get') else x) or '').strip() for x in (riga.get('cantante'), riga.get('brano'))]
        path = str(riga.get('path') or '')
        if not path and not n[1]:
            return
        link = next((v for v in (path, n[1]) if _e_youtube(v)), '')
        ton = riga.get('ton')
        ton = str((ton.get() if hasattr(ton, 'get') else ton) or '0').strip()
        # scorrendo con le frecce conta la riga su cui ci si ferma
        if self.dopo is not None:
            self.c.cv.after_cancel(self.dopo)
        self.dopo = self.c.cv.after(120, lambda: self._prenota(n[0], n[1], link or path, bool(link), ton))

    def _prenota(self, cantante, brano, path, link=False, ton='0'):
        import os
        self.dopo = None
        root = self.c.root
        d = getattr(root, 'prenotazione_corrente', None)
        fa = getattr(root, 'aggiungi_prenotazione', None)
        if not path or fa is None or not isinstance(d, dict) or d.get('path') == path or not (link or os.path.exists(path)):
            return
        if self._in_onda(path):
            return
        self.mia = path
        fa(cantante, brano, path, 'YT' if link else os.path.splitext(path)[1][1:].upper())
        if link:
            d['ton'] = int(ton) if ton.lstrip('+-').isdigit() else 0

    def _in_onda(self, path):
        return bool(self.c._suona()) and str(getattr(self.c._sistema(), 'current_file', '') or '') == path


# ------------------------------------------------------------------ scaletta, playlist e preferiti blu notte
_BLU = {'C_RIGA': ('#11144d', '#232a7a'), 'C_INTEST': '#0c0f3c', 'C_INTEST_TXT': '#a9b4dc', 'C_ALTO': '#11144d',
        'C_ALTO_LINEA': '#2f3c8f', 'C_SEL': '#0a53b8', 'C_SEL_BAR': '#a8e6ff'}
_BLU_K = {'tela': '#11144d', 'past_fondo': '#0a0d3a', 'tv_sel_bg': '#0a53b8', 'sel_contorno': '#a8e6ff', 'linea': '#2f3c8f'}
_CAMPO = '#0a0d3a'


def _blu_tavolozza(g):
    """I colori di fondo della 335 diventano blu: scaletta, playlist, preferiti, richieste e YouTube."""
    if 'C_RIGA' not in g:
        return
    if _contrasto() is None and not g.get('HC', [False])[0]:
        g.update({n: v for n, v in _BLU.items() if n in g})
        g['K'].update(_BLU_K)
    try:
        from moduli import yt2mp3
        P = yt2mp3.YoutubePanel
    except Exception:
        return
    for n in ('_build_ui', '_mostra_loading', '_errore_risultati', '_render_grid', '_card_risultato'):
        f = P.__dict__.get(n)
        if f is None or getattr(f, '_g353', None) == _VER:
            continue
        vera = getattr(f, '_g353_prima', f)

        def anche(self, *a, _vera=vera, _subito=(n != '_card_risultato'), **k):
            r = _vera(self, *a, **k)
            try:
                if _ATTIVA[0]:
                    if _subito and _contrasto() is None:
                        _blu_sotto(self.panel)
                    if _subito:
                        _leggibili(self.panel)
            except Exception as e:
                print('[353] blu youtube: %s' % e)
            return r
        anche._g353, anche._g353_prima = _VER, vera
        setattr(P, n, anche)


def _nero(w, c):
    """Fondo nero o grigio quasi nero (i colori veri restano)."""
    r, g, b = _rgb_di(w, c, (255, 255, 255))
    return max(r, g, b) <= 0x36 and max(r, g, b) - min(r, g, b) <= 0x18


def _blu_presto(lib, da=''):
    """Dopo un ridisegno, una volta sola anche se ne arrivano tanti."""
    if not _ATTIVA[0]:
        return
    cv = getattr(lib, '_sc_cv', None)
    if cv is None:
        return
    fatti = lib.__dict__.setdefault('_g353_blu_fatti', set())
    if (_VER, da) not in fatti and da != 'crea_riga':       # i pezzi nascono la prima volta: poi restano blu
        fatti.add((_VER, da))
        lib._g353_blu_tutto = True
    if getattr(lib, '_g353_blu', None):
        return

    def ora():
        lib._g353_blu = None
        try:
            if lib.__dict__.pop('_g353_blu_tutto', False):
                if _contrasto() is None:
                    _blu(lib)
                _leggibili(lib.slider_frame)
            for n in ('_sc_header', '_pl_btn_header'):
                _leggibile_tela(getattr(lib, n, None))
            if da in ('crea_riga', '_sc_redraw_all'):
                _SCALETTA['globali']['_sfondi'](lib)          # anche le righe appena aggiunte: una chiara e una scura
        except Exception as e:
            print('[353] blu: %s' % e)
    lib._g353_blu = cv.after(60, ora)


_GRIGI = ('gray', 'grey', '#808080', '#888888', '#777777', '#666666', '#555555', '#999999', '#6b7280')


def _chiaro_hc():
    hc = _contrasto()
    return hc.get('window_text', '#ffffff') if hc is not None else '#b9c4ea'


def _leggibile_tela(cv):
    """I titoli delle colonne non restano grigi."""
    if cv is None or cv.winfo_class() != 'Canvas' or not cv.winfo_exists():
        return
    hc = _contrasto()
    tinta = hc.get('button_text', '#ffffff') if hc is not None else _BLU['C_INTEST_TXT']
    for i in cv.find_all():
        if cv.type(i) == 'text' and str(cv.itemcget(i, 'fill')).lower() in _GRIGI:
            cv.itemconfigure(i, fill=tinta)


def _leggibili(radice):
    """Suggerimenti nei campi e scritte grigie: per chi vede poco diventano chiari, anche quando il campo li rimette."""
    for w in [radice] + list(_figli(radice)):
        try:
            cl = w.winfo_class()
            if cl not in ('Entry', 'Label') or getattr(w, '_g353_chiaro', False):
                continue
            w._g353_chiaro = True
            vera = w.configure

            def configure(cnf=None, _vera=vera, **k):
                k = dict(cnf or {}, **k) if isinstance(cnf, dict) or k else k
                for n in ('fg', 'foreground'):
                    if str(k.get(n, '')).lower() in _GRIGI:
                        k[n] = _chiaro_hc()
                return _vera(**k) if k else _vera(cnf)
            w.configure = w.config = configure
            configure(fg=str(w.cget('fg')))
        except Exception:
            pass


def _blu(lib):
    from tkinter import ttk
    if not lib.slider_frame.winfo_exists():
        return
    st = ttk.Style()
    for n in ('Custom.Treeview', 'PL.Treeview', 'RRDock.Treeview'):
        if str(st.lookup(n, 'fieldbackground')) != _BLU['C_RIGA'][0]:
            st.configure(n, background=_BLU['C_RIGA'][0], fieldbackground=_BLU['C_RIGA'][0])
            st.configure(n + '.Heading', background=_BLU['C_INTEST'])
            st.map(n, background=[('selected', _BLU['C_SEL'])], foreground=[('selected', 'white')])
            st.map(n + '.Heading', background=[('active', _BLU['C_INTEST']), ('pressed', _BLU['C_INTEST'])])
    n = _blu_sotto(lib.slider_frame)
    fr = getattr(lib, '_rr_frame', None)
    if fr is not None and fr.winfo_exists():
        _blu_sotto(fr)
    if n:
        for n in ('_sc_header', '_pl_btn_header'):
            h = getattr(lib, n, None)
            if h is not None and h.winfo_exists():
                h.configure(bg=_BLU['C_INTEST'])
        _rivesti(lib)


def _blu_sotto(radice):
    """Tutto quello che li' dentro e' rimasto nero o grigio scuro."""
    n = 0
    for w in [radice] + list(_figli(radice)):
        try:
            cl = w.winfo_class()
            if cl == 'Treeview':
                for tag, col in (('g335p', _BLU['C_RIGA'][0]), ('g335d', _BLU['C_RIGA'][1]), ('open', _BLU['C_RIGA'][0])):
                    if str(w.tag_configure(tag, 'background') or '') not in ('', col):
                        w.tag_configure(tag, background=col)
                continue
            if cl not in ('Frame', 'Canvas', 'Label', 'Entry', 'Spinbox', 'Listbox', 'Button', 'PanedWindow'):
                continue
            if not _nero(w, str(w.tk.call(w._w, 'cget', '-bg'))):
                continue
            if cl == 'Button' and not hasattr(w, '_g335ridisegna'):
                continue
            campo = cl in ('Entry', 'Spinbox', 'Listbox')
            w.tk.call(w._w, 'configure', '-bg', _CAMPO if campo else _BLU['C_RIGA'][0])
            f = getattr(w, '_g335ridisegna', None)
            if f is not None:
                f()
            n += 1
        except Exception:
            pass
    return n


# ------------------------------------------------------------------ righe YouTube: prossimo brano
def _e_youtube(v):
    v = str(v or '').lower()
    return 'youtu.be/' in v or 'youtube.com/' in v


def _scambio_youtube(root, b):
    """Il tasto del prossimo brano sa far partire anche un link: sfuma quello che suona e lo avvia come dalla riga."""
    if getattr(b, '_g353_yt', None) == _VER:
        return
    vero = getattr(b, '_g353_cmd', None) or str(b.cget('command'))
    b._g353_cmd, b._g353_yt = vero, _VER

    def premuto():
        d = getattr(root, 'prenotazione_corrente', None)
        if not isinstance(d, dict) or not _e_youtube(d.get('path')):
            return root.tk.call(vero) if vero else None
        s = getattr(root, '_karadom_system', None)
        lib = getattr(s, 'libreria', None) or _SCALETTA.get('lib')
        if lib is None or getattr(root, '_g353_sfuma', False):
            return None
        cosa = dict(d)
        for k in ('cantante', 'brano', 'path', 'ext'):
            d[k] = None
        root._g353_sfuma = True
        fine = []

        def sfuma():
            try:
                if getattr(s, 'is_playing', False):
                    s.fade_out(1500)
            except Exception as e:
                print('[353] sfuma: %s' % e)
            fine.append(1)

        def aspetta():
            if not fine:
                root.after(50, aspetta)
                return
            root._g353_sfuma = False
            try:
                lib.play_brano(cosa['path'], tonalita=int(cosa.get('ton') or 0), cantante=cosa.get('cantante') or '',
                               brano=cosa.get('brano') or '')
            except Exception as e:
                print('[353] youtube: %s' % e)
        import threading
        threading.Thread(target=sfuma, name='sfuma-youtube', daemon=True).start()
        root.after(50, aspetta)
        return None
    b.configure(command=premuto)


# ------------------------------------------------------------------ riquadro a sinistra: Sync Text, Editor Timestamp e Assistenza remota
_CORTO = [1]             # 1 nomi brevi, 2 brevissimi
_BREVI = {'EDT': ('Timestamp', 'Timestamp'), 'ASR': ('Ass. remota', 'Remote')}
_MENU = {'SYT': 'Syncro Text', 'EDT': 'Editor Timestamp', 'ASR': 'Apri assistenza remota'}


def _voce_menu(root, s):
    """La voce del menu che apre quella finestra (manca dove la versione non la prevede)."""
    nomi = [_MENU[s]]
    try:
        from moduli.i18n import translate
        nomi.append(translate(_MENU[s]))
    except Exception:
        pass
    for m in _figli(root):
        if m.winfo_class() != 'Menu':
            continue
        fine = m.index('end')
        for i in range(0 if fine is None else fine + 1):
            if m.type(i) == 'command' and str(m.entrycget(i, 'label')) in nomi:
                return m, i
    return None


def _originale(root, s):
    """Piano bar e Auto della fila in alto: quelli in basso premono loro."""
    import moduli.glow_button as gb
    for b in _figli(root):
        if isinstance(b, gb.GlowButton) and _sigla(b._text) == {'PBS': 'PB', 'AUS': 'AUT'}[s]:
            return b
    return None


def _a_sinistra(root):
    r = [s for s in ('ASR', 'SYT', 'EDT') if _voce_menu(root, s) is not None]
    return tuple(r + [s for s in ('PBS', 'AUS') if _originale(root, s) is not None])


def _finestra_di(s):
    """La finestra aperta da quel tasto, se c'e'."""
    import sys
    if s == 'SYT':
        w = getattr(getattr(sys.modules.get('moduli.syncro_text'), '_syncro_instance', None), 'window', None)
    else:
        C = getattr(sys.modules.get('moduli.karaoke_editor'), 'KaraokeTimestampEditor', None)
        w = getattr(getattr(C, '_open_instance', None), 'root', None)
    try:
        return w if w is not None and w.winfo_exists() else None
    except Exception:
        return None


def _chiudi_come_x(w):
    """Come la X: se c'e' qualcosa da salvare la finestra lo chiede."""
    cmd = w.protocol('WM_DELETE_WINDOW')
    if cmd:
        w.tk.call(cmd)
    else:
        w.destroy()


class _Sinistra(object):
    def __init__(self, c, sca):
        import tkinter as tk
        import moduli.glow_button as gb
        self.c, self.sca, self.tasti, self.mis = c, sca, [], None
        self.sigle = self.volute()
        self.f = tk.Frame(c.controls, bg=c.fondo, bd=0)
        frasi = {'ASR': ('Assistenza remota: fatti aiutare a distanza', 'Remote support: get help from a distance'),
                 'SYT': ('Sync Text: sincronizza il testo con la musica', 'Sync Text: sync the lyrics with the music'),
                 'EDT': ('Editor Timestamp: correggi i tempi del testo', 'Timestamp Editor: fix the lyrics timing'),
                 'PBS': ("Piano bar: brano abbassato di tono, effetti pi\xf9 caldi", 'Piano bar: lower key, warmer effects'),
                 'AUS': ('Auto: regia di effetti ed EQ sul mixer, i volumi restano tuoi', 'Auto: effects and EQ on the mixer, volumes stay yours')}
        for s in self.sigle:
            b = gb.GlowButton(self.f, text=s, command=lambda s=s: self._apri(s), width=sca._bw, height=sca._bh, fg_color=_TASTI[s][3][0])
            b.pack(side='left')
            try:
                from moduli.ui import add_tooltip
                add_tooltip(b, '%s (%s)' % (c._p(*frasi[s]), _rapido(s)))
            except Exception as e:
                print('[353] suggerimento: %s' % e)
            self.tasti.append(b)
            if s in ('PBS', 'AUS'):
                su = _originale(c.root, s)
                su._g353_copia = b
                if su._color != b._color:
                    b.configure(fg_color=su._color)
        self._in_alto(not [s for s in self.sigle if s in ('PBS', 'AUS')])

    def volute(self):
        return tuple(getattr(self.c.root, '_g353_sx', ()))[:getattr(self.c.controls, '_g353_n', 3)]

    def _in_alto(self, si):
        """Piano bar e Auto stanno in alto solo se in basso non c'e' posto."""
        cambiato = False
        for s in ('PBS', 'AUS'):
            b = _originale(self.c.root, s)
            if b is None or bool(b.winfo_manager()) == si:
                continue
            cambiato = True
            if si:
                b._g353_copia = None
                b.pack(side='left', padx=0)
            else:
                b.pack_forget()
        if cambiato:
            self.sca.after_idle(lambda: _rimisura(self.sca))

    def _apri(self, s):
        if s in ('PBS', 'AUS'):
            b = _originale(self.c.root, s)
            if b is not None:
                b._on_click(None)
            return
        v = _voce_menu(self.c.root, s)
        if v is not None:
            v[0].invoke(v[1])

    def serve(self):
        """Larghezza minima dei tasti, tutti come quelli di destra."""
        n = len(self.tasti)
        return n * self.sca._bw + (n - 1) * self.c.u(4) if n else 0

    def posa(self, fine):
        """Da sinistra fino ai comandi. Rende il riquadro (inizio, fine), oppure None se non c'e' posto."""
        import tkinter as tk
        u, w, h = self.c.u, self.sca._bw, self.sca._bh
        posto, n = fine - u(4) - 2 * u(8), len(self.tasti)
        vuoto = min(u(10), (posto - n * w) // (n - 1)) if n > 1 else 0
        if not n or n * w > posto or vuoto < 0:
            self.f.place_forget()
            self.mis = None
            self._in_alto(True)
            return None
        mis = (w, h, vuoto, fine, _CORTO[0])
        if mis != self.mis:
            self.mis = mis
            for i, b in enumerate(self.tasti):
                b._bw, b._bh = w, h
                tk.Canvas.configure(b, width=w, height=h)
                b.pack_configure(padx=(vuoto if i else 0, 0))
                b._g353_ora = None
                b._draw(b._t)
            largo = n * w + (n - 1) * vuoto
            self.f.place(x=u(4) + (fine - u(4) - largo) // 2, y=(self.c.alta - h) // 2)
        return u(4), fine

    def via(self):
        try:
            self.f.destroy()
        except Exception:
            pass


# ------------------------------------------------------------------ suggerimenti dove mancano
_FRASI = {
    'Strumenti': ('Impostazioni, registratori, convertitori, salvataggio e riavvio', 'Settings, recorders, converters, save and restart'),
    'Extra': ('Guida, assistenza, aggiornamenti e brani eseguiti', 'Guide, support, updates and played songs'),
    'About': ('Versione di KaraDom e licenza', 'KaraDom version and license'),
    '▾': ('Scegli lo strumento di questo canale', 'Choose the instrument of this channel'),
    'M': ('Muto: spegne e riaccende questo canale', 'Mute: turns this channel off and on'),
    '×': ('Chiudi il mixer (F4)', 'Close the mixer (F4)'),
    'EXPANDER': ('Scegli con quali suoni suonano i MIDI', 'Choose the sounds MIDI songs play with'),
    'CARICA SF2': ('Carica un altro banco di suoni', 'Load another sound bank'),
    'Procedi': ("Conferma i volumi e prosegui con l'MP3", 'Confirm the volumes and go on with the MP3'),
    '◀': ("Torna all'elenco delle playlist", 'Back to the playlists'),
    'Nuova Playlist': ('Crea una playlist nuova', 'Create a new playlist'),
    '✏': ('Cambia nome alla playlist', 'Rename the playlist'),
    '\U0001f3b6': ('Apri questa playlist', 'Open this playlist'),
    '⏸': ('Pausa della playlist', 'Pause the playlist'),
    '⏹': ('Ferma la playlist', 'Stop the playlist'),
    '⏭': ('Passa al brano dopo', 'Skip to the next song'),
    '▶': ('Fai partire la playlist', 'Start the playlist'),
    '➕': ('Aggiungi brani alla playlist', 'Add songs to the playlist'),
    '\U0001f4c1': ('Aggiungi una cartella intera', 'Add a whole folder'),
    '➖': ('Togli il brano scelto', 'Remove the selected song'),
    '⬆': ('Sposta il brano in su', 'Move the song up'),
    '⬇': ('Sposta il brano in gi\xf9', 'Move the song down'),
    '+': ('Aggiungi il brano alla scaletta', 'Add the song to the set list'),
    'X': ('Togli il brano dalla playlist', 'Remove the song from the playlist'),
}


def _testo_di(w):
    for v in (w, w.master):
        try:
            t = str(v.cget('text')).strip()
            if t:
                return t
        except Exception:
            pass
    return ''


def _fratelli(w):
    return [str(c.cget('text')).strip() for c in w.master.winfo_children() if c.winfo_class() in ('Button', 'Label')]


def _cosa_fa(w):
    """La frase per un pezzo senza suggerimento, o None se non e' roba da spiegare."""
    cl = w.winfo_class()
    if cl == 'Scale':
        vicini = _fratelli(w)
        return ('Volume di questo canale', 'Volume of this channel') if 'M' in vicini and '▾' in vicini else ('Volume generale dei MIDI', 'MIDI master volume')
    if cl not in ('Button', 'Label', 'Canvas'):
        return None
    if cl != 'Button' and type(w.master).__name__ != 'CTkButton':
        return None
    t = _testo_di(w)
    if not t:
        return None
    if cl != 'Button':
        try:
            from moduli.i18n import translate
        except Exception:
            translate = lambda v: v
        for k in ('Strumenti', 'Extra', 'About'):
            if t in (k, translate(k)):
                return _FRASI[k]
        return None
    if t == '✕':
        return ('Chiudi il pannello', 'Close the panel')
    if t == '\U0001f5d1':
        return ('Elimina questa playlist', 'Delete this playlist') if '✏' in _fratelli(w) else ('Svuota la playlist', 'Empty the playlist')
    if t in _FRASI:
        return _FRASI[t]
    if t.startswith('\U0001f3b6'):
        return _FRASI['\U0001f3b6']
    if '⭐' not in t:
        for k, it in (('EXPANDER', 'EXPANDER'), ('CARICA SF2', 'CARICA SF2'), ('LOAD SF2', 'CARICA SF2'), ('Procedi', 'Procedi'), ('Proceed', 'Procedi'),
                      ('Nuova Playlist', 'Nuova Playlist'), ('New Playlist', 'Nuova Playlist')):
            if k in t:
                return _FRASI[it]
    return None


def _passa(e):
    """Il mouse entra in un pezzo qualsiasi della maschera: se non ha un suggerimento, lo riceve."""
    w = e.widget
    try:
        if isinstance(w, str) or not _ATTIVA[0] or getattr(w, '_g353_sug', None) == _VER:
            return
        w._g353_sug = _VER
        import tkinter as tk
        if w.winfo_toplevel() is not tk._default_root or 'schedule' in str(w.bind('<Enter>')):
            return
        lib = getattr(getattr(tk._default_root, '_karadom_system', None), 'libreria', None)
        if w is getattr(lib, '_pl_btn_canvas', 0):
            _tasti_playlist(lib)                    # nasce quando si aprono le playlist
            return
        frase = _cosa_fa(w)
        if frase is None:
            return
        from moduli.libreria_widgets import ToolTip
        w._g353_tt = ToolTip(w, frase[1 if _inglese() else 0])
        w._g353_tt._schedule_tip()
    except Exception as ex:
        print('[353] suggerimento: %s' % ex)


def _suggerimenti(r):
    prima = getattr(r, '_g353_passa', None)
    r._g353_passa = _passa                          # una versione nuova prende il posto della vecchia
    if prima is None:
        r.bind_all('<Enter>', lambda e: r._g353_passa(e), add='+')


def _tasti_playlist(lib):
    """I tre tasti accanto a ogni brano delle playlist: trascina, aggiungi, togli."""
    cv = getattr(lib, '_pl_btn_canvas', None)
    if cv is None:
        return
    nuovo = not hasattr(cv, '_g353_frase')
    stato = {'cosa': None, 'tt': None}

    def muovi(e):
        x, y = cv.canvasx(e.x), cv.canvasy(e.y)
        sopra = [i for i in cv.find_overlapping(x - 1, y - 1, x + 1, y + 1)]
        segni = [t for i in sopra for t in cv.gettags(i)]
        cosa = None
        if any(t.startswith('btn_add_') for t in segni):
            cosa = ('Aggiungi il brano alla scaletta', 'Add the song to the set list')
        elif any(t.startswith('btn_del_') for t in segni):
            cosa = ('Togli il brano dalla playlist', 'Remove the song from the playlist')
        elif sopra and x < cv.winfo_width() / 3.0:
            cosa = ('Trascina per riordinare', 'Drag to reorder')
        if cosa == stato['cosa']:
            return
        via()
        stato['cosa'] = cosa
        if cosa:
            from moduli.libreria_widgets import ToolTip
            if stato['tt'] is None:
                stato['tt'] = ToolTip.__new__(ToolTip)
                stato['tt'].widget, stato['tt'].tip_window, stato['tt']._after_id = cv, None, None
            stato['tt'].text = cosa[1 if _inglese() else 0]
            stato['tt']._schedule_tip()

    def via(e=None):
        stato['cosa'] = None
        if stato['tt'] is not None:
            stato['tt'].hide_tip()
    cv._g353_frase = (muovi, via)
    if nuovo:
        cv.bind('<Motion>', lambda e: cv._g353_frase[0](e), add='+')
        for ev in ('<Leave>', '<ButtonPress-1>'):
            cv.bind(ev, lambda e: cv._g353_frase[1](e), add='+')

_GLIFI = {
    'timer': 'iVBORw0KGgoAAAANSUhEUgAAAD4AAABICAAAAACL0RlEAAAEFElEQVR42p2XT2hdRRTGv5m5rw00qaCBQpo2DU2rGKtdpGQj4kafu1ikuG0oQkO34l4pha66McZ/jSt3WWkVoYuiSGxKIjSJzetroIZYTakRmrwnSWbmfC6uyft359373lnOe7/7nXNm5sw5QKNpnF3xwioTv3IWGplMo2+TNTQp3OxL4hOXhjutql1TtnM4Iy5YRI61a8xhEZLV+7EnrLMnFxNjV0m8YvehWnn1+G9FZLVsUYbUAVW/TraCA0orgPE/KCHHVQD1dbGb5E8k4Fo7AD0nT/YdemY/tp8+XikW/wQQiaTjWnl0vPrWay90VS1uFn764ectGKZsvTLAictFkvTWWuuctdZ6kixePgEY1Yw2wEuTZdLb+itjPVmeHARMM+nua1tkrFZv3pJb17qDDmjg3ArphAETR/5+LnCCDDomSBuESVIsOdGRFIBB7zSdZ4p5x+neRt5g8CEtM5jlw8F63uDUWjaatFw7Vctr9D+iY0ZzfNRfnT+lDy5k1Y71Fw7qyv5FmGqFJi2nEFUCv5SFFueq+Eu74Ws1UHaSSnuyUr7FlY4r/b/4jQxp83S3fqlO341Y3iCfgbZcHgLe3d67So55GABaz6Tjjsv9iCJ8vZckxxmtM4pbLh9DhJz5sJJjxzdhoPG9uFTtB8dgoDRmuXcrnHwHDQzsiKRpF/tgoAzGKzRFto8D+CBtzy3vH43pj2vCtHwfwI8poVsWju5q29qQbgFHNigp9JGY/qTOTeHTw3gnjV7qjemJhiCFb+szTZ9tFy298YfxSvtPL7qooRE4g2/pm2nfOxzv2GfcSTjH32CxCe74W09Mf560PZ4LWAvH7rnYE8f9RYI2KVzDv+H7LX/1xtpfJtIky3BNAv8IOSiN68GD5aJmb94/MBSZHG3IeeV93goXCPl1H4CvQp6T3FLrzzLkANX0ON57PahNta4eDARxUAEQHf55Wa8i3K8p8d6HO2FiVS81waGNCbcDIJb0HBTaNIU5PWN1u7i2M4jm6dmWec5H2t3M2mg3Nu43ncYU2vReYwpQ+q64dnx3clcrbWS8zdSrcTFQqnNV2kiel9VOpTRN6apqI3mirpYMAaU7Cq3Leynsj/sTg3xrrUlcS/K77YVpUk+C9PW93kzprgJb2jzHQleltdJ4pdRK+F5KL1cfNoMRZuiOKp31SG1bGWGUPqO+9xxFXQGLcJ7Z4nfkeTSUvwgjG1nyb7kxgoTiGeH0fGoA3nP+NBJLb4SuidAgUxlnJroQBYeZ/ByDI4V35Fwe4fKgDHJjRVLq5jBSvBWyOJZrPskZ4MCF27GWjxs2ER/7c/vCgWZj3N4YieErd8p1L/GdK8NIGCJVwgccgOeHhl7se65zH3ZK6yv3ZmfvA4h8w4vyH2mMDBqvFRD3AAAAAElFTkSuQmCC',
    'disc': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABICAAAAABwhuybAAAFGklEQVR42qVYS2xVVRRd5/MotCBIlY9RNMU0IKAgGEK0Me0AAUuEKIkjHTgwQowRggMTAxOjMeqEYNRIojHGgTH4AwJIUmMQacKfvppKiVAQAgJBXqVwz97LwaPtu6/v3tdLz+x97rprn7PP3msvg0rLuABg6tx5sxomT6jN4Wbh8vmuI4eOXwWsUVZ8pNJ3VoDHlrTMqS/7oefAjl1/Aa4y1FA2wJTXD5CkhiCqJKkqQUiy94dnawBnquM44L73LpCMgrJsaQgkO18bD7jqdMZtvEwWX19haQjkydW+CikLrOgiI2XKkkC2NwM2LazxW6rBkKRE5Pu55PA8Hu1IDioOJWy7Fz4J57kCIw5zRTy1sDKSxxoykMNHurasEpLHOooywwqMVgxF8ljNkAFHAykaDeHksDITDkklRQsL42dnMac3S1yi3e9QlcIzU4wtzee6fJZ9ZsTlWMOgjLi7NMcdPh3+uZOM+BFG4xVGyojrB4NzWJwJR9hZ62wOGxhRQ9+M/uCMHdOlkuXAwiI4GI+vGRi4s5+Sw/qMgW2EB2DsuC4KA1uLSMbUX8xCKHCfK+6vw+MSGPSwtwaAx1tZCGnondFfQTw2MTBwJRxgzLizWQhFXD1wTMZOPK8SdC8s4PFilhQK3FaSyx5rGSi6AA4Wv+rwgVQuTi1JZWPGnqFE3AwPNEaahdCq2DX12MBI2DMGwNoMWx34Rfy6WzxwXVXYAmBHlS0KURAp9iZhvrase1hsZ4j4Lmz9/LR2AKXzzlrvjAJgTb2UAZmtgMGTxrTsYUqHEoe9245eG/3QU0sgDmr3N2msYVt9MJ9T++8srEuLLPDPp289sWgfA+OXvagd7HGKcik+TwES7p8E651z3qHmWwaqXLorLjwcvmIU+IadjsTI1JxefiGnQUSC+BvPtzsxOvGFckrHAKAR3dRkQiuQK3n1wzdVg/4Wf7PHKgbhTlxKBBIeKa3HcNjKoCxMiSE5NFGFh2xdYmiK7SwFMuZ70LCuwY9yduAh4goMUOdzyRIHHbHP5B9wUFcXAgBrQZIArosDRvk0lVNAacoQ/8HA4sP2fEd3T58CgLVWRBxAH9UkA8XDNqgFjcHs2UB0rjufz588FylwAwAi31uTlNnEzHiophHiAVXY3LRpzUBfz4l8Ph8VyScff+BBxE/tm4HkVQlRdKuuFpTCXfZvJGldp/OW6eAeOpnZysEi67y3VAmBdQZEj+1GsmjmpjuDH4C1n4zWckHuvDcEgBP2WIo0ZcN3E4LzzjrvxHzZJC5B81t0oIWadvuPN9/6+9y25NutLDSY+s67UwqSOOz+MX91bOOS1pwkqli1h+dXK7WDqiml90W6GRa7kTaiWCNBoUGYUpCN2YmM7Shhiy6Oh7Vdv0MwoiX46aqzFp+ZkeHAYguyi4gKOaLt1sLSXfvY6IgYmQ/UFoXWPyOhFPRYzho4wPVysdjb5kP7ct7q7YjR8lv080CxySqP40qwb+Zgr8kq2GNKsLSHZx4hSnB2xcbkrEPN4EU+PSnWRG9nzCIp2rugfETOOvgVcULr0FE7+ygqlFWVh9qsw/H1Z5LG7Gzj+tknkgf/4RsIyl/uhx+ppaGB8rZPc2wssLKqyaIRub8p1WQBjMMd1W2f06/66l5UuhEVkTz15sTqRlS/Nbb2YII1FrW9VNnPSjbrljYPMevOHdqzozPBrDMp9uE9j8ybNX3yhFqPm4Ur508cPXz0MmCcVGyo/wNTNKwt1orN0AAAAABJRU5ErkJggg==',
    'hourglass': 'iVBORw0KGgoAAAANSUhEUgAAADIAAABICAAAAACR7fnKAAABe0lEQVR42u2XO07DQBCG/9m1TEo6jkBACrkIblF49NTcBAIIBAcgDWdIx0uiQnRcICmMq0iJnRmaKDjESfxHovP0n/bb3XnswqPZ6amVCu11mvBAlBgRSQQ0BpZqWUBTGzT8zd44EJQMceNwS+JNlCYAGBJRBgAAEwMbDhVSIQwyYomh+1JlALUPP44yT2S++jO4R66Q7wGp3Zpl5YjM7Nw5CHCSWFqGSC1uwQkgAXbfLFspp5k9bWOy7wC1q5VymdlFiCB3n8cr5FKLW5DcxYvHzusSuYnUbDMKsHG5UO6PVF7uu1huTmoqF6D+UiBXKJWTa8/JLZDKyR3Gs3ILpXInV3/OyS2V+pUL2/lVlklN5QRRX9XMTLW/XyDlCmcIFbQYv33+kOmr5BPGAUdcWtLJz5cYX8h0uxDPNiURuvW54JpusA9cG78DTm1EPPo0tQP5rFPDT+VdhiE7+Kr3WIX8O0LnmLnEKMgscV3hnnDSXeNjtc73jf8k/gBo3Mi9UETQ8gAAAABJRU5ErkJggg==',
    'metronome': 'iVBORw0KGgoAAAANSUhEUgAAAEIAAABICAAAAABnpHxSAAAFZ0lEQVR42qWXXYidVxWG37W/fTrT0UnaSUyCoYjjJCAai9pUraUaalsiMVPsD+qNtBREqhGsWNIbf2jxB7yQtiCKXkRtKqIWioUYA22xDWhREwytNsG2SZPWpFNCfpycvfd6vDgzyZnv+05mnHkv97fPu9a71trv3kdqwhTv2T9NDdP774kyLQhmK3bTij+M2cI4QvVHkjcJPLErhIUwVLqNLuA1AF0mVS2I4rGS2oUk/20LRUObMfbiGCadykbfahyVsKl1U32rPcRGEmXTWKmw1zee6qM3H/3LaqyMbfpNlefXscMTyX9R//BLTyT/+fzFML31GE7mVutYHzp2Oxnn2Oi8s1FpMwVnasXcraaVb+IUNjfSaPZ5K66iJ9+o5pSNcOIpFTmT8+sY/jeFzOetVuhod5IpvDQ8j5JK11FwTr29vjFo7Rmcwsf6lZg1hJgm5XI9czTU2u/h1Wflck1eILcKqnpOFp+nkPmiNQYm6sskCi907MJYjow0dWx0x5l+Z7POQRPncNyvnlFiGv7+K4e/26lH+jaJzNMtnZJpL5nE/b2RtlA9AfBwbVf4K5nE15qDL0VtJ1H4ezBJVmkH57zk6Vqu78kOnt7dlkXQ+4qD5w0KUtQPSODldC3O10lknms3Jwv7KCS2K6qje0lA4sGa2mfIJL7RpkOKeoBEZq8s6g6SQ+bZ5XMzfVev5h9oP46VPozj3p0I2lKKQ+b5t9WifIlE4UBlA3y58y8Kia/q2jNeIHNkfG60oN1kEt9r1yFF/ZBE5on1JyhQmLqyzrD2NE7ho4NspdL1FODkUQqU8t/rasGi3UGmcGho0Fk0jRymADh49sl6ukGPkUg8OEiHVOmnnsAdPHGnOvUQM750w2B7jNray4LWEY52O5nCkbcM9hTT5Ud7HF2+0+L+esQTyX92MY+O2kMGCj9WbDiFlr2OU5gcXAp1tC0VoPComsNTaQsF5/hlg3VEfQ53IHFbS6Con3gi+a8uVsybUvFeLX/X3Ga69BUKmc9aHNjRq095rx/OG2ONZCttouCcXDVIR6X1r1HAM5D59HkloWbdT/+nbt3nr+s1v19dgmSVJNiq+r7ZQ3jXAB3Blj1HBuf0Dhzn1fr4VPoQjnP2CoV2w+rsJoFnbh0+i1O4sVbQWUPaM4Ch0qMk8MQ22S4yyR+qtXXWFre1zpVFPUQXSHxLw7qbROHgJXOU9MzZvTvRmkXUN0lAl4cVK41P4zjXzFESdd+ssbYy3E1ySOxUZTL9iUyqnbPZi2p7+xX0GbJDYlcMJkXdS6Kwv/+UBK3rXrhkGgw3dHtu/edRC5KC3psdvFzZtzvqK31XXX0orzrZc+sXVs38xMLfyCTu68s5aA+ZxANzn2hmZlHrjvXc+tiE4uzT7f565YKuODtzBTWx+p+9oTy+oW/x/e443XUKM0/XwE2X5ujh4OHLGxMx+uv1pRJMf+Hgynw+6JFDEx5yZ/OLwXsP6OCPbymVdO5s/XFsDI14kKR0YsTPfzVGhqRS7flE8JmOrjqJMwBl0AecM2sVpCBVdv2yYpLUtnG2b3NXJcnKyI3Wo4Cbe2uyFly4kxuraBLv6Vh+fLCOi8F5c4VMQUEfX+kL/NtWK3a5bJNVCtJsOv8/YBIk08iRi5R9HiXHRmUh6Jq1HhaXhfmaaxWC6WYtUofkbJXJLjm0WB1QeGlIgQ+OExabRfB3bFTQp1S0aLi2KFSfVFg8RdDmaFftjVoK8kfCLbEshaHEW2z/Bl+CEHn4h00PaWk4F6olMqgKL7svhcD95bAzLK2cYaeWH6Drix1w73JguTS+jyVg37iqMPWIr1m2uKKmQz+667XwP99sNDZb/9mKAAAAAElFTkSuQmCC',
    'music-note': 'iVBORw0KGgoAAAANSUhEUgAAAD8AAABICAAAAABkE3J6AAADG0lEQVR42u2Xz2tVRxTHv3PmhoRGoYpiEm1RwWDAhaDUhY+iGEwLYvEXdtG0iIi/LbjxD3AhXUeqICkVF6WCESRRbDelqGBxISiGErRdRF0kKk+jQmbmfLt45ofJe/fOfXdZz/Ld+5k7Z9453+8ZoHYIPrvrHv3YNQeAJIKcYczCYSrJR+e/bgOAxJo8fIKdHKd6kixfP74KAGyOJRJ8q44kg/ck/Z1TG5rzZJKgm46VUO9I8p+fdrZGZzKdJ6nBKckXA4dWxmUygyfJ4DxJ99fJ9U0AJDE5+alMHp7btgCA5OanMhm5crAF9fCVTALJJ6UE9YUIqNraWy8PwFjLdkGRMCjG4wP/P+dj6jdATAGeFlAVqY8P9sTj7aVFAgYjOfW7m46Ou4H5W04PkqT3OkMHIvbfmNjn/f0Na7o2r2lMyaTm97uRGJsAwIoDV0ZJqgsT29A4/WCAEROGhs4uLG3ZuCwBfOUwTLT+MAAiOnL5ctPaL7tWJ0Agk3Lc/t8TLQDoOHqtTJJH8upfJRM/ONjTVtr00a/9dejnu0yeXLyYJ//3QxUiAEP9+q06q34nCpTKOvrPIoTJtjaRS0zyNgTM6Vj56cfyenjo3igQN6kkEzsP2PzNxiXvfn1++5dLb4zkUaHOPyvm7pxzgeTQ/gR7ZtdP1bBo7CHDVHOq9+SNpVvjeEHrDQY/0+A5/DM1ghe0PeB4lRGBJLN4gcHcgQ7XUOURNebkRHtX+4aq7h7xB4gN3+1y9Vex6Lwf1BbwH+5bpAVMSJr2soiHSam9kAfKF1AU4dfBFOKXFeTnF+SbCs4fIfMVl8q/AjMa5GXaG/I0k3+cyt9nKk+M/pvK/2FSz195tyxp/NWxtMegGcio70ta85JDqo4tziiQEn1t3vEMbIZ299VeIITykgwVE/PJMw01+HHuh800j684a6ybwC/ARljgMfpQFf+9Me6i/T1n3zSD50AzIk14x+h0+6vYF3ssokfN5X0kQ1AlqcGT/HsbTLQ0WKCz7+W0urlzuDlqgjCTbaZo7/p8VctceTvy8NZvNxU2RHz5P6mT5MW+6U6BAAAAAElFTkSuQmCC',
    'microphone-stage': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABICAAAAABwhuybAAAENElEQVR42p2YXWhcRRTHz5k7+WgbSBPjB60Rv1qCIlhQsJX69eCLoqC+WZUKQmkoCtqCNfjetCgK9kGLphbELxQsGNASqW1IqyJUSPChqA82fpEsbdrudmfm/H3Yze69uzP3zmae7/3f3//MnDPnXKaIpdgR3b71ntvWDfRSZXF+dubEr0RahDpbCdHwK9NlpNbF46PXEiXciQwT3fTOeQDOOgEAcdYB+O+NG4lUJzpqTwkwNZHlJdYCpdd7KYnW4f5JwGRU6loG+Plu0tHx2YIrHpm6VHl7NJPqmYBBYFlgbwwTJ0xM9GFYSSxejXPHxCpXyeC5IndMfVuYVIGSs5VN+aeAk+QYvujmIiWLX3pyT2ZCu1HB0WIlg7E8c4qHl5xU8VVXkZK4petZ5QAdhAGqEUwGb4Z3TtH6JREApphJpDQUBNK0p/5eBJPBzpwc+0ns8mNFTFZOhJ1tbL4TwVTeEHS2HTaFXsDk8EJQ6GD6lSImi/eD1qZSRIVMDqeDZXEOLv1oPpPgXEhozTlIyxbnMl0KCa1daBEqYHIhoYHFVqF8pqDQVaU2oVymkDXu+iMb7HwmwZ+h3b9lUTx3R4jJ4VSgOOoZD1CYyeJQ4FzvzxzHQiaH5/017ZG8wtrOJLh8s7fIrvtHXEjIx2RlyhcgTd+EjAWYjDf5Ne0NG/MyOVkY9AVoqzOSK9TKZDDeXvyVGvgdDgUrzVR1rnRd23XEmj7LDZCHqYKX2y9ITTvTAZIIpgkc04rbAnRnxUrzcoCVIiaizb3EbamxerYZIBcXp1q/2mrsUNOYwdH773jpkuQxdRMTt7ciCT3d1KniMBHRizmhr+LLVYp9tWPDhUYTbDBBSmu9UcIRlyu419PQcNJ1qvF5gwlSTJo2B0MlBvi230Ok6UDDmMEHpJhY0dd+a2It8O9u3R5nSujRRl/uGjpHMkDiREScNRbA3/vWe/YrUzssjjd0sgW12TRM7bg6O9TUk42VPXyNawTuACnLLEe22VQyWn1xoR+olP6a+2HmN6JEnK92jDU/7vCQ6tEtPM7h5MiqwYG1a7iWlOwvrve5VGrgEyLilvKO8a7lMGgd6D1ZDWauMcFHDz/5fVrHYP4xYsXMzDk9tabPs7ss2dg6weQw6cJ5UdNoa3G1zqYbNvcaRYxTCW2qhMsFxOLsA6RUxCy1ejYnMx3w8VDUJJWpHZ5aUR6lqClR07bcue7MXbFT+a0XnIQnzXf7Ysff7ulggAxKz1D08LsrpOMcTo508LNhLtAvWGB/V/RUT0QmVP7mH+/ojwVVvLYEkzdE5ER6/Si+ptONxUe5vp5oO0VicPbBmJxoWeOotubEp0OdRLmRsm9lmAzKuzq2VcvZtFJHOeFVkuXD817fCmw1lN6GdYBYnH92RbaaSvtqzr4bWaGtRvGnp6YvV8/soBXbov8BA9kat3QXIhEAAAAASUVORK5CYII=',
    'music-notes': 'iVBORw0KGgoAAAANSUhEUgAAAEMAAABICAAAAACIZhdsAAAD5ElEQVR42s2XT2hcVRTGv3PvyzQBIaFB/APF5m9NlEqwSZoQR9GNIEjBnbiJoIsi6q4guHBRkAriyrUrCVSLCBbJRk2TDjQjqG1SC1prJGhtRGjSNJl37/lcvEwSM/dN3ptx4V0Nb973O+fcd8655wL5l5jIAkB09OSny5XzD0pevRh6AFHf6BMj/QWAMi0N6FsGjhdHegWA0ogayavvHyuO9gkATyMCAJQc+gMDx4vHegWAw5Y++T+jvvDwWHGkF7vtZ2JU9a2DYxPDPaixvx9jx//x4nA3AHiISXk39NAk+rZHxiaOdafbr8cwCrQOjhdHHgIAJ2n26zCEjz4z8XhXNn14Gbwek2TsPLMtqQ2k6ycTmzz2o9rgDhvfktPzmqUUNMuAoHlG3hU1oVXCNsNQ0pom/Kjql0vygpr8DCUjA2C5PDN39faJ3Iyq/aXybOnKGiC2PVcsVfu/lWfmFtYBWKGJfWZGVX+jPFtauJPo1e/kUZRR/+v8zMWFDQBWlD5zfpCKyAC4Xp4tLa7v2M+cY56RGOCXSzMXr26G7e/LsMDP5QulxY36+joMymdfln6s7K9PZ1Bw8vdM+rp12xFF4p2ymdrPqP+v+sf/hRE1MkolhaINM8T46ue2tjGGUS/Do/2d/ONy6Vpjfljf8uorjyW/3YUzmlYnT9Ir2R/a7ghD86TGcRzHjuQSSTKXH9Y9N3WPMyYRUc2h3LFY/9S5gt9WiN0aCXPkh+H9UwVva0/VHAzRM/c521SeGj/4okb75LqISN2qeMlq3Vw3RhWAMZLWdDyeTpkqoi0bqmhpk7sVhQmHJ2zvTok8Sj4ajj4/0d1h/r7+zRffr6UwDrbX++4YOOuqQ577+DXVQJ4a9HpqaCz0ACwmV8nYeVXvYjJ5s5ZxaD3MWAUsTpHx9hN1yYt7GYLWJQYmVuU1Y/3ku25X2YgNbz7txhUydCBfMnrkw2y3KcHnErxgfAKc2xXIrlVT+4KDt3zNhni9XMBQHNyoQP+I8AYre1+LeQJ4jy4jQ6yZ3gvZ5EewmKfPyIBI53es7HJbK5w+YAQrzBoLYHDvV2Sc7Ir6mDzbBgHilEtJsJ8aRO+skvTOKclbbyZtKMhQup5ggRmg5/QPmyR5Z/6tByACQFY6A1cNyu2+P4XhIwrSdbiDf91YAmzSKIJ76rloU3vRdk5HW8bN1wgnsE/r+OrE2CiyBq6qDOaY57OwOU6NQK47fmvzDBVy5K7fsyMas5jLDYtJ/jscrfDtXIiaHkSn/CAnArB4eY10Xkn1jvSnYPNeLWExMLWx7cb5kYaGNAsMnZ67GbuV8vvjyB3IP02IfheHE8yXAAAAAElFTkSuQmCC',
    'piano-keys': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABICAAAAABwhuybAAABr0lEQVR42u2YP07DMBSHf89OBpa2EULqCL0BJ+AQXIFjsDF2R+wgroMYOlQCITaWhlKGSEnqH4PT/MXpkA5I+C1RPsefHUdxXh4URjfLlAMiXd6MoIDZMwfH8wwYL5iaYRqTcjHW15dZKCCKELSDvRyAiM6mubycQWFoGLxJGgLgxggBoRq1h+bGCBy81iUTApT1+ZdtHj9NWO+ya3LxqimwfPVtac7OUqy+e3jVZEUIxc4z7N5/KAIHr3cpRCRoD92nQyevdxn+xOBFXuRFXuRFXuRFXvQHRd3k1SIXryJonibpFmp3EQGDNOnjjhlRJw9ai8gugRat7xNNF29lcDSMo+IOVDh/X8VrQ5JmHa/e56ESNwcEUUxDsikCgKNocvpJY/h5OomOqhF/56UoaC+hShJsWSbA2rCXuxYb3EqZ8YYi3O7hThHAMuMtEuA93L9rXuRF/1wUlNtw7fMgXejiJSxEWe2HnMi60MVLaEVy3NjgxvILdHEL0SiyFLMt6iYN6OJVkeVQZR99cpFrtPdgaZaa+rkAeXB7sNLYwYp1WsWPZjrSAxYoe727+lA/JuNQCOm8Gj8AAAAASUVORK5CYII=',
    'star': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABFCAAAAADMGP9FAAAENUlEQVR42q1YTWhcVRT+zr13zE+T2pkmtY5QbCAU1Kalgk1s1IBYEHRRoigooRtT40aFLly4UBBE6aJiNwrizvoHugoiVfAH/CuJUgqCrXFhIbZJpk0nMcm95x4XL8nMm3nv9b033tVj3n3fOec7P9+9AyQvwtjZlZWzYyC0tDSdEhEROUWqJRwcF8sibOV56Pw4RKUFZhER5r87KH90BhNig9CcPA6T3yM17d0G0FdQ+ZkeEZb15d1AIkuJVmQCfuOZ9XhehxR2LXu/6ZHMlZKKSSW9OtrBm5+S2/5Evgogap+pUSTiZFpRvtyPipO6xTKSyyWFMz4EZOWjPEAKe52vxxHvl3bFc5rwYlxzmDTuPJq9KAnFOQl7JCwz7ZkbzuBYmOogcaOZG47UVBTQmWyxERXUA/U1VGu4vcrcIDoipbQxxuig7E5vDJBwBbwNAKS1MUZrpUKgZIwOG9E333bfUiPV6w13d7k7HJ3SRhNAUEGDd3R1FYul3p7tO0rFYnfXlljXq9XrlYWFK3PzlyuVSrW6EqB5Ur5tdHhnT3Hr1i2F0AiJZiL8s60uLi7MzX732ZoC9kzXCsVZa61z7CPCqhU4u2BfLRtTe4BbLsqadY4TP04AZefsmlzcoU88ZAtKKaI8IkFEpJTStqeb/ultVUQBCK4QK/wfy6tFkdZhRK6rSeLWgZi+wO755ubMupzM9wEjV1tFslK5H9DY/2dUf2bB+WMAGjAo/9AKkpVvdwaioNH5qVifD8Y7+aBtQ1wUcFI4FxKzvF6nIKTwokRNxBuni4+hfpiRwWPL2ZNn5erDMNSgGkOXslJu5cI+FJr1p+/XbEhWvr81Sp0Mtk1mQPJWPmyPPgto6HfFpUyeZ3kjVvAV4WWRVEhe/HPQsYOMNMaupSkoz5cfaUxXI9K5NPXk5MvkQ4BC/1qa2LzMN55MG1QTBwqcYoSTL93V9Gl4DSPV5PUYSvSIMZhOUwiHamf5KIrKS+nSz3KpM2xShe0c6PSpPFJSviP8rcrgcCIJKkzhvellNyEthFJFUvYay4VCyKgKPe/f5lN6pHB7fywQYSgtRQDrexq8qKfoUBRF4jjyADIcT1HXbARFLpg+zSSdU7GX/IPNON4Jn3hHmnXPy+rumMFm8ELTqLUi3wwCh6ekSWPiL/AanzQAsZfZZwGj0fbSNWFusPFWNBDhptDVU7wVea8MUoAG+j9uiM/JT9HVq7CPwxvllwexbpQMcOT3UHxequVIJI0jdfuYpXK8UDfflUbXa/9K3eHay2CkHGkc3ozMW5HTfQjv08DApNRo9H4gMm2E3sV1Pp3I+UfRJBNkgKdnNuJj/ivmPqnxSvBnEcvyq53QEdaUQukkC3sRtvJMzKWblH4/cPrzOxF3MdfAwa+DXW/G3iaJMD69uvzzU0gQPzLAxG+ryz8+Gcb5D2X3Eeul5o3jAAAAAElFTkSuQmCC',
    'playlist': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAAA5CAAAAACw+DL/AAADr0lEQVR42t1XTWhcVRT+zr13Jtok/tSSSFtbQYnSgAUVi6gLK6IUA7HdJu2iUhd1Uy2I4MZtF4JVSncFKf5gxEU3ogZduNBSRWjHmkjFtmhNjamttZm8d8/5XMyb6UwyU9682flt3vB4891zzv3ud84FnvimaiwGPbMXDhkeu8xe8DJ8RvQd0+I00RbvhAAA3AMMKAxvN23OknOR6AnV7Bk+H0t8YRYtX/herPZ7w+lear30XL3YgjX7tpSzgnUHgj8fPuGygApRNKEhI4F4K0wjNPz/UazW4kFj76vXtsp713xaivDY8I6tA/NV0vne4tk2R/K39yfXA0DwBaXoZONVJqmS/OeLVzYLAO+zyuVDtnDAq0xIWowk7YcDW/sBkW6q5DOity3zQospSZ59dxwIosOjIUeWjJU5qe04pUkFNLdhcnJqJ7BvIadlLOyHAxBwcJk7a5rwTewhYz6Qu+CbibTRfUwv4ZzGnBGletJLa0RprHOpW5dbVN6tHWRTNa1SDV4sGqE8E67cIjkFRbtyreXA7UiffvbxNQ6gx2s4wDQnEr7RWqNRAHeMHfrJ+OsE0Hc0t9O/1+daarTJlR0AP/pQP1xYmjjySDlPZsnx6eWvLJo4iRXAaxBMT+f2rpUWRIUIqAhE3tNL7fCetZMDzW+MIkLXft3QjX8oAShcT0QihlX3rL25evHUYi9EzvjoC09tBIBZh+IO67H6CElq1Ou62tQ+yRvzjJympjUS1cJEDnefZ7JC6S1ELpcQ+z5aH0s3/iigsyAtGzWc7n84LdU16Vz3PdvVZ7GFmhlmNWqbWiDGtvS1Vf7FYzPOAPg4frs6AHSXp2bu2r7O2sa06uOOtvHvBBwAjylLSSp/HAEw9FU9ptZde4udjSy9Dw4CV6GStORBlEMJw3+ZtSH6WzveRBK+jgDBwB80UvktPICAD+rG1lKjwc4CEBuqfRNqQ+yf2WVhrjHWNm/MOXa0EXOnAABLiyAgGAEcRGwUAhBJteXrnaS2h3H2VhFAcJyRpHI34ARPRjXS+Ht/q3ZevNDpNvblvVmPPmwpSdPFPf0oPT9PJRnts5Zai7Pb7m/vJZcqEALw+syndemcPT80UhsiYth7KETkG/6yf0vppMVai290fNX51cs7a6dBy11falv97Df8KOFLBezN4+AyF0l4rIhNincfsskbNeHXg67IDCoi75AajaSpklOD3dtsxoTxE42IZnajIA8gHmH70dmreu2XT3YNYGVe/wGjJn2v3DHNrAAAAABJRU5ErkJggg==',
    'user-circle': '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',
    'clock': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABICAAAAABwhuybAAADs0lEQVR42q1Yz2tUZxQ9934vMZrROJaIDbSLJrYr86NZhpiNNS26cKMbzU5LC1ZXGnDjXrsrRZBZ9x9oob+yFUqLTYwKsc2EIsRKUNNFjJL3vnu6kNKZyfveezMvdznDO5z787v3CNJMnBlwYHjsyOFD1d5ubL1cf/rn/fnFF4CqZ+onab+pBz74+KMP32754+/ff/7hEeAsFWo7G6AyM7dFkknizUjSzCcJSW7NzVQAJ/k4Dui/tkIyTowtZklMcvlqFXD5dHZfWSWT7Sj/YSXkXxejHFIKnHxAxp4Z5mPy1ylAwzgR9t0mY2OOWUze3BV2L8L4Q3rPAuY9f3kfUQjnzAZjFrSYz46nI0W4TCYsbAmTmTSkCLP0xjbMGy9sR4pwiaGUh8JmnudakRxOh3DMM0TVfHKsOXeK0VfhdNXrYe+eDzbWk2hlKRBns82z3d3nNs0CEf+tu6HGHWqhvMe8DlVcD///5f/OOUwH68dz0kWRm2Qo4IlNwL3pLmHPV8xoHE/6cJdDvu6iAAo4u3jYKzo050fOmwMAkeqaBTPmOQnnEHSN9La6TwQKx8/6OycEqB/4lA4qvvdzlsABlF/s8aKOp96xckD27ik6NZwnShovwNSGJnInee57MTFkihNdviwj33UCimlIWSDBceiBcWhZIMV4VUcO7gSjg6M6htIhAryM6TB2xI5Eg8U8M2v9ofHNFgxGA4WAVHX7694INBD1FaGDhaMt4Y2mru5qpLAfr3MeLx4NFP7ZpsnySrvy6QAQ12KR+2ZFG+LWHeX1IyoSFcrb67wX/tvAhy2uybO3mJk2yne1f8htm93UbEOwKc+l/l42EFigPCj16EkekPjUSmsqSMoTrSNvQDqnKRZJU0rqurgzvXZf58sOWgBwnNd7ayg//LG2oC/uwsoCGe6uK37cCUY/ARjaamsFTd1ttoagunyn7LD1uLOsqqiVH/41KER6H5sv45i3x3tElO7lLSmVN5Nbm455i1YRQmtVESjo1m+UoWRyY93xzZbd80fnlLw96lHJX48LnFvTjYt2rVOkmLWGrhetLLEj5xIuVVSKHjVZF+nmaPObm3FmZfVYwtOt4yzr8MvAuZR2Qs62iWQJZ9OP2naPY14OndntnesbZ8KHfzsCwsNxRGEpoq+wpHG7D9EOiCwPTiJ7qy4m+6xe2Z2vReULUSvX+lHkVRUH7M2SxvamSmNhse6TYyli3dz3IbFOsuTDkdHhoUPVShfijfWny4sL9zLkw38BrdqmRSjBM88AAAAASUVORK5CYII=',
    'text-aa': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAAAwCAAAAACX92M3AAAEmklEQVR42qWWW4jVVRTGv32ZmdJkpqRJrabpYuFkhSSlpOAkYgRlWkRToJZgIjSBPiTSTJenIBiyBx+MwAgJKswwvCRRA1laoKEYjko1auqYUyPjhePee3097H0u/3MZwVlv/8M+a3977W/99gIqQuOx3bl/14/VCqMKre8bopCfQY8ukcFG5iiOM2FGJUjdcTEI6eWr0SUy6KEjSXFT1SgyKdX8nwhJOm4cjSSL7iiIIpfvUvraBTWejoJIx3XXLsnidfqYhyLnJyh1rYKu/0NCSkTHd2BrL1Uj7GKxNAoKQlJkoKnqYmVsLJ62pnoyZQ9K/mQkPVdVk2QAQN3Q1FhX+AIyCU1YuDkYQPSWh1qhIOp422WwbDNQz547veWmBhk68evO3qCUVLr6Z/GkBNfcRUfSc1m5JA0s2V8Uzf2LUXG3BnMZSDp+jpZhETLI73XZKmlM3EGK80FEgneB3NlSnknjW3qSITyssD5Jei4jSavbjtCFEkXB8eT0bCajHpFA0nM7rJqcEyG97M24W2Mrc8yG4+DUDHIMvqQjGTgHxmBT+phXsp1GqwtCkt4FCc6nTEfG6VLVbU5Iev4IDaOm+Sjvu5LdNKZIdFhejpDkFb6fEfRxKstTMIDBN7FgMqMoSamGw8x5R257bf6MOcu3koGkhOHWUqBdilX5zSgABrMZJZUCzuDxyyQHn07f7f1pUVcF0Dxfivek0UtfATiNaRt2rrsbxlprrcW956JNfioHWpCjDdE5Bk/SVwIuFqw+/qLHoIuOFJ4rB5rnyrxxtN4nvhJw2pgGABgTe20WA0n6MqAF+Xtc3soWHUlSFnAGmPDyp/tODv5zdNd7s2amGywDmuPagpOVqu+TUAE4g1s/GCza8XiyeRZowqFbrDUp6vXKlL0EcAYdZ0jvQhAJ3hUMlQWaY3e2/Y4yZAFn8BZZ/Hv0EUnGnYJdTQAwVw49WkIX43vvIaBC8ys91kdidb8dlEX5LRbkLkzIF1aLIH+NUSotjHLE+UKvFY+WgJbejtIoMHcZLKDUjafi21BcXZooD7TakQBn8UZ8PT3Prnt25pwV24pnKAXaCBEBp8whCSQDv5gYizL/NIvXnwda2akyx/OyV2mNKT6C5mvAGmOsxQNDRUPmgVYrhAlwDXiGsWfuzPuqHu+m/1poaVtAC4BhWLHKW9cEAMSaXYLxIEB9+E+VeivoXV06WVHJaustIHrJdhMqBy9ueiIYGGmfsecqE1prHmg1VhQBhwW1jwZbANqLqFNVwuCHBLgH1f0jFFs1D0V+9NVXn4cN5qdn8xPUV1z/qeL1v5kELa81wmj9SwLcZKzNGPLVUkM2noyC+sfWGncsFiU0fIjxtVtkTSrlqhFmqjjsiJxvwaKaTXtChBQ501h7/rJYnCR1KXTTV+1LUOKS2oKg1HXHJJAufISGcrD5xB/00dHLhZtHGjstVjJH5tiJOoOOATLE2TD4WCfPfsy7SJKdIw7CSo89QAoPNikFg0k9A0VF328ghfI80L777IGlVxmoNVq2XLi09Xbo+BxNWrH52AVxA3t62oHOftf3Av4HMZBTJxiBIhcAAAAASUVORK5CYII=',
    'image': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAAA9CAAAAAAraXDpAAAC/0lEQVR42u3YO08UURQH8P899+7yEASlMCHRxk6DUBnjg0RjY5QtLO38BJYmViY2amJj42fAZ1A0KCioUWMwamNha9SAJAKRxYSZe/4W+2B3dgZnme30FlvszPxy5t4z95wZWAyOziszDJ0fHYQFCkvMPJYKwMAqA83GaMDVAXtjn3cGmYYRn99hfvYiowOAWDKanQEAGqI1Q/Af+och18zJqkaS8reJhCQMAG+zRkSD2c99h7s1YTZS7xVcOAVg1zh97PHUkA+PwTqL3HuGWaCQk8gByONMPCSpZ/qjEEBoPsFmy6MuBQBjOsBmIDJ63nGrzojTEfj0q+bJ6EyEvAYAOLTiNfVkh+ScRiXP0eH+vedXqKmXP+CL/T1Djxg0hFlUJjhxUMAn7QDkFtcigSqTayBinKkOOFgjt6MxUZNLKWKcTggAMfZOg8TUUMBnneWcEOPuRu8uNRRweks1t8TYe6klRJyZrpocFePGYu5Og7BxzhFZ9666XBeTG2uISWt+46GAL7sjz4wYdz8Sk+eviycvLEbzFXXO1oZnT0z+QZ3kuXgAwNBcREKN82przA4hJj9eI3kuH0Te5rFvvl7CuvO6J3YvEOQfViXPX0fgADgM1kuoOm96E/YUQVvluVP+PlquF1EJFeftNtikImrKkvqF4WrdiUgo7xsbOICgbYJrpOrX3esFrF5C6c5nt2/gAIL2CQak59zeBAkkvX7o29ABBO2PGZAhv9dLPyoSSAa8hNxfm42OSa41SkPz5YJZgq4ahzRSJSZbI/0oSSXoSooeQNA5VZK+7VlPFIehr6pNQRB0Pi1JX/pNVcrjMoMmKi0AldXCtAthg51n16/TcsfUTMemUhyZcYEqe2r/3UTrp1IceZ6TNtysXL7ZHlJl5eT1z68L70Qz9ZCAmuI5URjN3NXSWDWWLWiP6Q19YjMqzgGb7a+lBiqG4WahEMUSRAPBiS2Ny5D21UGHIQBb9k7rpk97C9UMigjUTrfsvR8oLGf/ErFcAFr1beQPuGKqSa8LSDMAAAAASUVORK5CYII=',
    'sliders-horizontal': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAAA5CAAAAACw+DL/AAACQklEQVR42u1YO2sUURT+zr3XjWSKBHylUisfnY0gEl3sFC00jY1/QZMlv8QiVYo0NkLcWOxCiozNBhFsrJRNZZQw7GaFNAkyc+ceizU6b2fvTCPkq4Y7zJnzPt+5QBpEmFtyPa29rRfnQQRLCKC1x7/x/TlgKYkw02XWoWE2oWbecOwkkZjusW+ONTI+u1PSRpLEKvscgc8rkGUMESImJ7zV0yp6wqG6/VGGxWKMgUietU3AMQS8XiJChItPZiPe5Maiw3GXMB2+9Iu8xDjY+Ib5IdeA/SZ9vu7HrcsIEf/DQzCNHTIsUB1GqN3LCY0UrDTCo6M6fDRqEm48nY2EiU89O20Rtbe76TzqpvLItEvlUSKz9d138cyGVnc+lMjsdK2tJWtttUytZVS/sx2v/t60IMt+1GEOdGhMqAPmzoxtZxPA8uBYo8EyIMr9P+uMLyzcv3oWo/5me0BgW0GADAHl4FCPHyuAlAQAqai8a4veME5wgv8TZPUFZ5GPCWuQDAApuZpGBV2BJjKKzy08uHYGP/qbb4ZkXdIELHoTd84sOU67jl5OcsqtZbpIrBTOu+SkzY/Xzfc6Tp2iEziLQ+ZhnYs4QYpD5jKOAm455pDN/Tr40XCe+lf8ctYVcUvT+EJsauGQpHYqaAT9R6OvaI7q8NHRQ8Klx9ZR+/kqIABMB68/lc+j9I5iOgUcMj+zk1sTtLrXU2Euh5xgj1uz5JbJzXLbnlvGdt1uFW75d/vea1l3yPF9QMv1tPbcpbnkfcAv0zbVvUsHw64AAAAASUVORK5CYII=',
    'monitor': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABCCAAAAADRHc/9AAABTklEQVR42u2XvUoDQRSFz7mzCxZir2AhFsKWNrEWH8BH8D2WgD5CqpSxVhDbEPARbIOIWJhOSJFIsmF35losWM2K2dlGmNNe+Gbmzg/zASSywXSlLbOaDjKQAAX5QoOyyCGEwUi1cu0xrlIdwQC5blzYjNxGczB7ToQIi7rq1NycqQRyQE2Fr8cInRCgeON6B12koKKbCCIogiIogiIogiIogiIogv49qOiGU8hMO/hpq85kQhcOcpx0Z0efelEGkrRMrx9qgyytax1b1gZJQX8dZpDrPoQEoSdX54dtbav4eLp9IZQAjAV205ag8qsG1KcyCeg2EwHwo6EM0NBfAdJ0CZ3r6i43lNjg30eXe56aYvH4voUGG/bmTYdm3qPZYmFjLUpvCh37F5f4N+LAJv5xafehf26d4M409FTM/RavKiUdLq2vQ3Y5TP1vxTf1IhNY60yXbgAAAABJRU5ErkJggg==',
    'record': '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',
    'speaker-high': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABBCAAAAABXib1TAAADsElEQVR42q2YW4hWVRTHf2vtPV7GyTCJsItSoWQPZllUGJEWmT0EQQSBZpD1YpEVQT1YBhFBD2UE8zIvDSYRqBVdKCgksBTSSjChDNQuQ5dpSm2GmXP2/vfwjeMMzeX7zpn1dg6H39lr7XPW+v83NBNurD8+8MZMM2pFwF6Skp4g1uJEFnyilIv0HqEGxgI3H1MhFdpVB+SwaUilpEK7a4Ais7qUk+qCIov3q8iqCTLnrj9USDVBAbZIpeqCIuftVMpqDhQn3vVyxfYrytjC7k5wv9zweQucicsTXpGSRse4qY38feO/MpYXd69K7lNuq2VCmji1UK7et6oMU//qygs6kp8taxwJb6x2czq76xOnZjZnx6kT685k9b81eVuXUtLUoMhzytJtBCB6jrcvmzm8Uj444OTFD+amOpi4vjDCm1f3eAaWHRz11sNmgSvHWc74K3pUQyr0PgFY9KuKMzFY/BgILFVzIHN/R6UK3UeAHRoaeTTph1ZAuM09mlPKxzvMfK1Gf0pNNvcQowE5nNyIPC3cqODnVpgMlspSAGXcsz0k1+ZZySsMGNPdXU+2mQHZtg645UV3itFVSDraRI0CD0naSTAg0K2izLuoADIOpcFBPdWg2k1KWX+e7xUy46SHtrR1UXbI2ve9S/NXVgK9KEztj8lBsfyUnKkCSuHDbSG57m0vDeBLMJZXACF7oS+YLroGB3GEAJdWAWXv/ZiUWY6B+G3AjPlead7ZVwALGy3gdD8wpxII9QHMblwUCWirBrJ5AAONi7YAlJVA0rUAJxofQ0c7cLoKyDV/DcH5BoFxwWyJ3iogy0/PS7JfDpLBWEqCYxVAIa15PIVsb/dHAdwI4lAFkNgSkPVvswxWxltx44tKoLk5FeH5457B7YYl2fzvvV5FVXb6jBm7Xg4ZQA+Ts/b2VJAbyTp77zj8Glng+bJ7FLK9BbnlxjZ6RES6Vebcc475P1LrVRqeIsTylnUpJOs8FfwjK8cUsrnsGlPE09wuLPvvr1vyZ3rayrPhrbVK6748e/Zn/3LBVV+PqsN3rc/+UnssGNG/vW7NshkjakQukjerRtYWlrzvAaTp0Edrz9ytqdjWT2LiAqt/HnEOk6vaBR34pKL/ks9U5ilB5kzhKgLh1dZ09iR2eMO/Y9OraGossuLIGNLkoAkrpTIeWLk7ZlE/psuvTZ+DBCJLpsPTTqPLBodHpsP3jzmJqAeCyIWNs5F3a4KGT2tKbaKux3Xj/p+GOsMk8v4/O4Ww3ycPIQYAAAAASUVORK5CYII=',
    'headset': 'iVBORw0KGgoAAAANSUhEUgAAAEMAAABICAAAAACIZhdsAAAEY0lEQVR42u2YXYiVVRSG37X3PqOj5sw4k5FKpFAyNVYz0EU3XoSoZYIRWvSD2U0T/WDFYEGEXXYlUZBkP9eBQgZGUIQGKf4zY2mUVJKUyjQzjg7l2Wuvt4szo3PO+c6c7zRXgevqnPPt/bDW+639rs0RVIf4RGBhd8+yJfNbmr3+M3zhdP+xgXMTT6rWV//iEtD10Kq728p/Hxz4+ot+wFsGpSI8MHvj3kTSVJOZ0cySqpHk/mdbAF+H4Bxmb/6ZZFQzjVGNZOmDaST525YWiKuTxFM/kaqWYmJ5pGiWlPxlU2UqUq7E0m0PQJ0zemDo+4Efzw6OqZ/Tsajzrq42IIljCvhq88laqohg0wg1MSXy7PY1N5Y9nb/2gz/IlJgiL/UCmfU4+PdIpSl58OlWABKC984570MQAPM2HSDVqORHM7IgDjfsYTQq2b9eAO+lomk8gHWHSKVF7u2ofj8Ord+xSEZefm0G4CWz9wT+xSFGssj+BZWZiMwZRxxYNlUHeOC2b6jGyIH2coh4t4dFmnJ7E4JM9foD3Daqsch9TWXZBrxbQrwOqduGgldKkE8QJmf4JCNN+XydJEpJB/SWIC9cq9rJ4ovJGPkqCvURAAroY6TplXuuSuLxJZWR7+REAAW8z0jl4TAuicejjFTuE58TAfHhIJVxohqRWb9aSmnkVjjkDYelY8lSujBPBEDAS1QqeyerXDcCtlAZuRUeEJl1xpLyUP5KStU0nbKU7HwrBAEbqUxcUdefKhPZQGXkcwhwst9U+W0DYoxL4vuZ1I44B3QlM+XDDalRSuQZKs26AbzBmHimWaRBhmDuBVrkW3BYBTF89rdngwz60c+RHFYKFo3SEleKR6PhZS2TcWwJ1tGMQ/MgDTMEHSO0xMddD8xwckjYMINu8ASM6HFdAHHKFZxzzrl82UhpcXADINAZFkOIE1a86gOprg4cHy5FHAEcbgnzIYKZdwQFAD1/EY5TliWS0HJTAACfZsIBHbg0eR7qud2rMaW8AqzefU4nbxpDrBir3FGYot1ECjsqNyjKvppp5C5X8wSLd7sY1axsFyqpvMK+mkfYo49XqnZUM1Iabq8hiaB9OKWqHdUn3rF1ZY1EPFa1Zu3I6D/21NS0O+vFZzmPtNVktAnyMaZoEEFeRqOueJ1xnfF/YGQZcG1TznziLmUsHK7JGM6CuJO0Kt89VpNxPNOve6nT9ULMPMbidD0Zdw6xmGxas8Gh+4eGZtSHGXl4zOk7MjquRc5ZWa6JAM6ABS2Se2bbxMx21rlzomckTL4x1r9DXevt5UzG0QCAigkJqpolI9LE6hBXwDx+n8YxEd90mknt42kgmrCVSuODuc5lRvgAPGFKtYHCf7eH5jdpxshHcl1LF7ZUlsGw4L7HbickFnau9zmyePsyM0PJIo/PrX8f9VibCUgxMUUevRmurhcK7k3FzGsu6cKn9//pLMffQ8tJyy7m8Iacfuzw8l+pCmIjJ3as8Shp8S/u09bYSbwaHgAAAABJRU5ErkJggg==',
    'martini': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAAA+CAAAAACt/QJHAAACdklEQVR42u3XvU4bQRQF4DOzP0RKGaVASkFBSguo0gWayMaAMfAIVHkL3iJKngKlSaQUhDLPkEg0kbCE0pl4f+bek2LXBoe1d9aOUnE776w/nbt7bc1g7cIplyx1F2vm8jUNli2aS0MJsHxJYL6vqy3ZBYCyGbU/sDOkkKS4RZ6OK77L4Y7Bm49P1JLp229PXcM84e2rdyvGqE16XxCinVAovFpv3tnLKwqFSRshEKI9olB4s4XYNqgYWzcUCkdthAAQojOi0HHQQhyEnhXEaA3oKBx1CgeI0EkodLxuNemrdU1HYVI4BgBC1zlfUSvBzVfjOwSGO88lUJv2P4d3LynEbkJhw9+KUpjsln2VExXlu+exWkqD1gKjNut/ivLpkUA3KSbTv4RJd/ycp6RUG0miVQ4QoZs2ySRMu4gqBx57DTKJpntVeQpp31ua5wAR9jM/STTbr+6rWSbRdK7jm6kuTyEd1Eqi2UGd4yP5OUCE3lxJNOv5OHWSvwOEcyTRrDd7fh5Kh3m1JJof+jtANEMSzQ99+xpn6ldIonm/SZ4i00NJNO83y1NKbloSdQs4QIijqUyi+VHTvsaZju9lEnXHi+T5W1rGAUKcOCn2G+KOF+trnOlEqKRSThbPU0pDUZXhkg4Q4wPznO8R19xoa9bV/gaAkdUlIWgAAEGdUw8Ve9T6PYrFP6pH6BF6hP4PFNb41hoAMNZOLmkD6O5vLEMGAJlmFYu1kNEXz8brbhUGWN2YHIF+/fQ+QVmcDWfv2IZnvg82wDapkyqPVPc+byPwemsGm8zMpMqLk8q4CePZ2YabfQZUug3f3ixOBzJDUhmcVjp/AP7qhmpcTDPoAAAAAElFTkSuQmCC',
    'magic-wand': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABACAAAAACc1W72AAAEYElEQVR42q2Yz2tcVRzFz/fdb2wSpJ2JabIw/QN0kRS6qjsLJlJcKVKhWbpTWosgtlkkjYJkJbFrN6VZpBOxINhiFkUILQgiCcSFFloXSiLppAapnbk/jos3k3kz7735keZuZua9dw+fe7/nnnvfAIkW4fO9vc8QIbdFGLj6wO/dPQsj+U8pzpPkeWjeEwYjayTJcBkqbYSWQ7UalnOFDEY3aAPpPOfaKClu0lrezBMyGFmnJZ1nsO2UOggZjK7Tkp4MDJazmUoiIn0SC0mfiEguD68/pMtjMvHHMq3lctOlVh7LaxjfipVmM9j7i4XicPEWreWt4nCxUOzP5rFcxAuY2K4zmRZ3zDzaKZd3yxWSrJR3y+WdRzNJPzV4FmFEMVFjmmlSUkwzo003wJM8RgDF+DYdg+OZpJKiVK2EEEKIFUIIIVSqpX2hZp64y8QWPW24neRWzLPinHU2kGSwzjpX4XxdqJUn7nPyt+AD/xyEJEo/tJYe2dpQzQJpHgDSh+t0gTvHakICAEJ9vQAYf+m0h7n/pfHAk7tOCADGj6yOO4XTry6awJpO5K99GCIvmycJJuxY+1yitVxqutjwc5LHYJGOrPLTFiuJUdV+LdFalrRfVY20+Hmh4WMxWIwH+9NgtD9pAAB6AHAEADq4/br70R/GXYt/JfKLF5zC6fpbTyNmxki8RFL+YXJoDZ710ewQVKx4a/1Kyj8kG0VL6Iy0LsiknzL806TUxJOtU/NTyj9NSqodeQAIdGpKIVk8daXOPA17ZvPESgsLnXniiphcnrh29J15MvIwreS74UGGf9LtMHhqOofNI6rmMHgkmRvPw4PC3I3pfKWueWTgHskredPVdb0MJlmp+q2BbKbu66U4521geagm1Jwnxo+kc6zenG5M/m38/u8QAdgP7KhZZ3S1nc4b2wmdVAb1ziOGAlNjMCqk0B/UPwDO0gY+rg1JtHceFi6+ChGOwQhe/MYCtHduHNQ/rW3+AP55kxVrrbWeJOni78+i569X0gQ95E/e0CR3P03yJH0oLHz0CkQ4dpqC6veJye4xD7PLf5A8FDWqR/QcbWB5WPvUqOl1fpJL4l3awHKxvmij7usVkVFujkWh6/UuAccCk12bsnbwfpfzE+HMz1ul4/XhpYJtruv5Gdsj+W09eFJR+4f3XdVL8Tar3pWP1gkEhbmlRPj7rngiPaLvBRtYPq6qkrEd6bPBLvwsITjsCQA+DgCEACgGjUDTX15j1LFePPX+SzwR508Vvy4+iZVcsssUXegwP0ZOPW26fW9AMvx0mTa0X1+Kr/mfa+RPhVPpbTEyX8yqZ6/5k72PXGlmSq33roZmQP2xMukbd1rzB6D8dSc83Nw7QUH1u43N0oV/hVnnRsUnjRnPPI9JS/7kv/B/XFfKOY9lGTJb6RKDI4PlRs75UPEObfC7R9udrQDFBy5+b8w7H4q8XKblSrv/cmqpsPqPf3B1IPfBCFO/V26PSs79/wG2gjgkSjF47wAAAABJRU5ErkJggg==',
    'list-bullets': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAAA6CAAAAAA2bEBRAAACaElEQVR42u2YO2gUURSGv3Nm1qCmsBCUqGweRGMhmMLCFyhoighqJ5jCQFCMvYqNIBa2xiZgqU0srAziCywkiCQSMAjBEDERMeILjBvYuTP3WOxu1sLmbqYzfzV3in/OPa//nCFi6/BctjjWh1CBEo4IYc/9bQDcHsQMUL/pRIeEsNjXx1PKls/mvFnm7DoRoPQsWCiyK8jw+TQGMJ9un1ev1vqm2UnozeQMn7yvsKY2QEzMDUuCLUqzd/Gm2tfNioCxy7QBX7erqx/LACyZhUfNyjrtfeVZZBJDeKg+lMmcPGfAEm9m5mxmrQiia55ZOBZ2ICOWOeecuUNEgNA8/C2Q5vejnYgUbp1VYPbCE/UAYmzcHHazxXlUxOg+2laaeFCKsqqzNAv1tYgXRCrejrK/3gcSeRBAFcw3EPRVrKKWeyCKF601gcaJpJqJ9cwWDcxs84ao19PHiksTd99q1SZtwLYoE1pGDgIkl4YqNomxtzWM5vvLRWX9uCVpmjpv/VU56nwR3Nc+HEeuXnMFAC8/O3+ICRvGO7LAApYoO8JMltXk6BQRMRetHGyRs1dxUZflqAvB2G9RsK9j69a8ElLn6nI0jSGMSXCnJZXJ/JydW/hpuXcAILl8czkh9xXDE1LUa19va+n1nRWXSF5Fm1cbWcX/Lkf5jDX5DVpi7O5pK42PrnT0k8LQOQVmB582PIz++ojWx+NkZeNxfgP7ZF2OeomI6beyD6TxiY1ql2pNjroRjF4f2o6Qgh3WQv3cBMC64OAD0qRfaluVyBwgTEl4i8v8+/xW0dyW43+t6yfbG1jX8/qB8AcQfHv1Rwkv7gAAAABJRU5ErkJggg==',
    'youtube-logo': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAAA4CAAAAAB7pOFaAAADjElEQVR42q1XTW9TVxA9M/faxgQhOS8QAnJCUiGFCCFU9SOhCuUHEFhTkCr2rZC6Y4EK/4BWKNvs2kpskNJVVxjUkgrRTVGIhEiwLXC+nCCUNLV9750u/Bwj1Hf9kpezfB6fN3fuzJl3CC0Qk3MAwD3H+vP5vsM9Bw/s35fi8GfX+PefjXery5VyufR6tRnI4mT77y0WWAC5EyMjw4O9AcMHV11amJudfbEOQCHkoiaNBbo/Pz860tMMFQcQaPs9zYeAQAAOH67Ozjz4cw1Q22kR0H3l3qKIiDMNY510gLOmYZyIyOK9K7n2sZC++UZEbPhjXDjTsCJSvpEOz0VBQcTsjKRNZkQKARFAnCpIbVcsIVdNHqSYoPGd1CURanIdGpQtWZuMyNr5DLGcyZO/bTqCafCMMD4Ti4SwGAPjE0JyfAymk+CkNIyT4O48EqdE6A/0QOAjEgvmGETBgB5SLjpSSANWdWRyakgPQTw8tV/eXjpuudPhBUOYFBPZ/G7jHBBMSXRICCOTfNTTHjT9MJ2qXvtqWRnpkNNRPuSr9RK7BqmfP53WZP3V7uGcL0A5QKwuXfx2o0NSOe7y3j4AwDDfHXuk4TwZHeBsjIZzTj87f8uxiQ7JciZW7xqW21/+rV1kUhlOx5sQJ/r3sR+ZXcTR0qzjDpRRm9cnihxRcs0qvuqQ/nX0RUTJmXcw+mIyi1MUcTjGHoFlB7Kja0euyf+/Wji+YCsxF2ZOROipt8k+uBfb9cP0gIuoqdH1fUKxSmC+mDztIvIRqnMtXjqOvi+cNtGyW9NbsbaEOTU5Ls7TvFu86ZHacHq0c988HjeetSXY0OveZmaA2PTfnYD1z9JbXvZl1Os4Jfbykwkjyi/+K1zxNc7EuXojmPrpsNWdbvaNLnoqJF2/NddR58l+pV969Igk83WsBUmY1/O+OBKLOELDdp6La9771zqGPgiqRV4rQZJKiKBUZXnuWTMx4fAcjKd7oGryFxiPoZLyKJoBKLOQ/PO4lCVWtTvxxS1qe97ZUntiIQoppr0wNQ8DonDf3ijv3mZVbqbbhg25q/dXdmP8Vu5fDZr617aih86Ojw4HrU+GphWlDxpYIO2lWp2befTHSsuKbptjcQC6Pxo5NTzYl/Orj6xXFuaezb5cA8D0vjlu2XUrAMC9x47nB/qOBAe7sul2s9r61ua76mKlWH71eskBAKn37Pp/vR0KQG5Yiz4AAAAASUVORK5CYII=',
    'bell-ringing': 'iVBORw0KGgoAAAANSUhEUgAAAEMAAABICAAAAACIZhdsAAAE+klEQVR42qWYb2iVVRzHv7/fOfPeuTm8d4Im6mYLCzEyFcWclFAioSiyF4VQb6QIhWY06A8I9aJMKrBeCUFQgpg0gkhtpuWLwEXQH8TUmk3xxWiuWClzz3PO+fbiuXfbo3fz3mffFxfuued8nu/vd/797gOMyWLORzcGd0ExlRS7/rr58RzYCr+JYuMlkmyHmQJh0E6SlzZC5U489pKOkX+74iPGze7zER25F7cbVuQP03uGUe4cY4ixZRkZY+zkaKD3PJxPQxSFM4wCfeBXMxOTatOPKX0Xmfkl6RkinimUIEn/0HxilbPwJn7jLQoBwwAUlzywaF6Tdf8OXL1w6W9AxQNCvLgv7w2c/XHTkIayZ2k8y5iM2bcOIoABsLSrZ5DjGuzpWgrAAKJYdSHpfrZRtBy2Hkvavp0LC6hCth+PSAYXJ3KBZHR8u0AVsGg+mQw4pqVEWXzAiIzZnYMBDLC1l2QysKzgYpK9W5F0qTvKmIz4YTIBBjsSaLdCAYO2btKnAGWMJ7vbYAAVOZoMeib52jrsPR1P1YlCFDuG6DwryzsO7YAKVO1JOnr/332iMDhBR8+LRShEsJ+MOblicj9EoCj8Rk/H0zBAB2MGN/IQDETNIVaIIh0RDxkVGDx40wXGfBbIXwyeji/AQowcYcS7KeIRGIHFc3T04VoRr9PT8RtYwOJgFQgy4sGk+wk6Or6DKyEEN7JEFBadVSHIiJ2wUGm76UII/egP0S2+BwODNS4OVTFC7FbDwGAfb0XhKp4n2V9UEc2fo2d18jyXVxGd3UdyN7D5k/dbITB4bcpJvX2KX4WBYNG7n24pbVyByvxhH6pmBD98j2hpsNJYq4RwT1MQVCsJTXsooFprWG5D81Co3gYZwlAzZOwcTTZeR7EGG4CEYkf58C4xAp4mahOfQkifpwtHWEsoZODIwpKD8ue6vJeabIjPr0sxgLWoORasxcR8BCyD1MgQLCslJLk0gm3JwGixyVSWYpldyMAozJ4Qi6CxAbWroQETfdTNyMAoDyoxVDLEonrbWs+i9FrPZWLkUjmdWfMSA4j6VE4bMzFmpXwU03uwKgUUUz7mZsrH3FROF2RiLJjAIFoyMVqSLGoS2b01LzFAcG+SRQUgLLTepTquXDG3FihlBtqKzOCDxTaUGYqV8BnS4bGiNB4g2pFN68tLUzDjctW3dfrmvjwDAiigWLmYmsGFcvGKBADB1kzpADy2la5tyfVlCoX0/CMnAsBgCx2zyXELDADF6WkwTie19YaMkSTRbICBmt7MNkjH71WBNdOwQXquhmIFA7IrcCUUiulJofhVZBoEkV8Arfupygq7kkb5g1XR8PB3TT59MySXYLpRDACEIJx4W8rgY+cVUKzqzTwrPfdDIYAGWb8kN36Qabz5yWAQ3rw+/kzhnL0Kr599biZsT/f7OWhI1WRjepSeMV9KtXUxpucjd75puPOPvbW2zjZcCT74aA3q65KWerQ7H3zoq7cp6RTvFl5hTM9rywFrrbXA6gF6xnx5yncS6Tmf1U9Pz+HdSYnV2HmDnp6XG1UqXjSVahP/RI8zEhR/fv3zP4Xlm1oRlN4+fsr4GgqcPXSeobyhXaB37KytXLLoIuNAH8dxHHuGmDUkY8xJxwDpfSAZvCcHOmov2gzmH7g+tiCvH5g/OWLyPWs8WrZtXDovNzpwvueLK5g8nf8DXhtHRRlgAAkAAAAASUVORK5CYII=',
    'trash': 'iVBORw0KGgoAAAANSUhEUgAAAEIAAABICAAAAABnpHxSAAACr0lEQVR42u1XPUhcQRD+ZvfxlDuMxEYJV5omCaJwYJuARVACiZVFGkllK4iQyiq9rWAnpE0MSJBAbKxEJQhpgq3IWagxgndvd74Up/H93PN+0iU33du38+3Mt/OzA2TEws5uVjxT4iubsxYWLYjFyDZzZHukFQyD8TM6r1l99Y5n4zBNEczgESPSRxnxZMSjQWOaurHCGukbueHJGlcyrkjqk0M/ihDK9y9VMLGvZ+IRhbh8eCy8y4gA03R0XO/N/utdp6PjKwRp9lIyTNJEC1c9QUp6rhacITmcPTbhi0hBAPlVMVHaWjWVi/uEFEXiGkQgxscWPOua1IwfvOaG9HF0qwG9jVEcuLqjYZjhTBjWt4SBi53pIYV3k6HE9vX3A9AjbRQzDwyA8/MYOmsbb7HGv5Q1cUxeSp0rzQl+AEx6qCLnfU7QNGgbiyoYXNjLSWuMdIQAMcbKguD5i16MjWn7dqjZ38fVp8/1wFpk1D6PERcBQAJaCVyxM0eKQeDoA3jAaWcQ6uCAzq7i7kztQmSrg0/dknrmFsucyLNgojgZICeCG6/SnG7sJhJHdjdODVuHUNkZnSrPqd6m5Fx5anRHNL/yLyVzxLsyQoOPdPVvxw8wIcreJ3NkCUGOFTQXhyayZu+mGRF7xkbm8GdDV3K4EAU1RoZRQoXtXCpbXuzmSBeiC9GF+EcgJDUlSIOpoVntFCD+svYGEErrELxXYgh9cnOu4LEiZKmPrUKI2uWBqpt5qfbmqT4946oDy1al1bZs+ezb1tDEbdWX4P2b46cl2tY7u2jpdZw/ASZyO3vO48CoSvJIz7xXdpA7bGZGx26O/HcQ7EyZMYiTziBO/kAotihtG0Lh19th1GKVNW1vMtMaV2NRL6aw3v54t14widIo8wfVdvSrB/NyXQx+A77TkQYcIOkmAAAAAElFTkSuQmCC',
    'vinyl-record': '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',
    'faders': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABCCAAAAADRHc/9AAADXElEQVR42u1Yv2scRxT+3pvdk8A/wCA4EPgfMNikSZeAXQlSGRSC7cq9TVzYKnWIlIorE9zGlYoIhbSuctjp3NgujF24jMgRg+Cwke52530uVne72p2705zsxnjKmZtv33vf972ZG6AYivW99w9bKqgNkc1+f1Oa85o+fL+3Dj067XCd9OzAob5wi2a8FVjo0JPXagsOf9ow9y9Q/7Ki67PMd+tfhuCFz4e2MwIar6uoqID1FKAqotqYJkRFxZVf/ETjCwZKpqwJgJGARAQIUHEMIBED4IvNpAcAJeOByLMOUEsBID2nBvh+fETK9m/fJwLgDBzw7VsAzJ/e7olFRiSPVqo/OwcAWD39QyRrau0r3kiOikKSNH+5bRoZUYuOcpRBQH0rWkeU8PQXYBHhRLXHFXsovrGJxmFkRKa9v51Kbajr9jRWkLx5qOzKVP70NiUyNcN/P56tN3zfn8z/NPf3Aw6cy/0SiHOK+1UBuKKBSYFbNJ9RFqowm90h1QxAjgEA5HlTRGI2UVVVIPtmZREivAQFljcAwv/TLTcKl3/CH7uzkW4M2Bz3xvpSubBL7l6QpuBe0uf8a3xk/89hlmVZZiRpWZZl2cD22yMvOGxxf59bjbO/DpQsMa3U45DExXbvMBfiPFPwPGalpkGpVuViAshs1lRmeVymmv4z9CNGNdRpqTHos/iz/91SVt9l6aA3LSgnleIlTgCYJXd+D5wwnYn9C4AUTkQOAINDV2my9Wpl8QgphUWm4PDydw4CLEMElzaExMHj52HapMLqE+Y5n5SewVrAU4PriYUumn5yPNb+hZmOS1X8lK0HSdlr5DisC9uLaDVMxaUyHEe647Ae7LZCLblYOOWPJcSwqcY15NrrN/dTlRM6xeEGSW40DoM6a4qLFmCN5bVp1Ya5vwo/O7Ng35FxBE6dqM4kjugdLGR1xTB9F9tGqL2OtJLaSIc/J7HVNPn1WWGRSpQHj59HA4HS7QbaUTwQQro1mwOoZLZqqhP0bHGk+xRA9KcWyuvh3ECi6f03r9fGZk3mNlXeuQts/rvl/Mki8rjq86Gt4qQREepM9Ovf9XmAjEYjQjYiA7daAY1WHlxjoG1JRXcCjzLb6pxuB55xdlRS2W5Gtr73IfYh6kPlIeoj8S+myCdsRaUAAAAASUVORK5CYII=',
    'dots-six-vertical': 'iVBORw0KGgoAAAANSUhEUgAAAC0AAABICAAAAABHSCOvAAAC00lEQVR42u2XPU8bQRCG3905qEJrK0HCio3cByoIQiABDR1SMAk9PwD4D0lNQ+sGkjSBBgthxEdNJEpkFMcyMUGWaILACO/HpLiYvfPZBNcw3d47d7u3M/PsLCAxkC2pu8JKEoSoEZIrhTtVyg5AAoSlGjMzc3W2hTshU/Xl2iIIWGTWltlq5pmIO2HGyYvAgNLGf1nby5gQIWchYpdW+7LR6g3W+d+IWfEyvJC3h2VWDVnzOs6tvR/aHGTIWyJn7z9m7bkXF4F5X4JD3oxXbm0CcamDqo7sSViWZbaNgeViZCXFoFyWG8JNLjbRtCfYcA9YfEOs0vjrOh91yyZv2f2d640dq8SA0VtWSmuluZJuWgggka6wVlorxbejAGHo2H853x9xBiT68758PAQSINM1Pf7anO7mIW00q6TF5ESaSvtbigzgPijRyoKyACCkYAg2aGMkGIIt49merBEA4YFB1C4PhCcYsiHTI3OQAAEy8fmxhP2x8/maWqQhmRfvp/pl+WCtSgaE2Qu/OE5GWtbOyIkvX7wDARnmujZGK74eblGXw9estDG6zpwBUlcNdiku9kSo2VNsIEHbP0msBqm5EKHmQpCaqyg5aiq72QRwwqZVjpolr9fNLUUfwlVv0SekA1ev7CiW8pzZYfEsQs0zR03mc7kt3OQiF6Fmzj2wYruTHbxKBqNz0yo6b2+C0Xl85Gd9asbnxxOmuLPeLqs+TKWovL9WJdNZxvrpLgHyRNtqIEC2lZ/tKVjHp2tHJzeZrumxpDnN77brCiYm0/TzYEuR6azjAEZrjW7m18PdTG0U/+2UjkKd0qcgNeci1JwLUvMjCtY4an6JUPOro6axBS/hgCNFKkLNlAjsYEJ64ZmbLSzLqqMm80WEg7+DclUeOmqy2Iswds+1olYcdtitd3YTCNwyMg/fMpZAgMRgtqTrhZVUmxtMaqVQ16XsICT+Arfupj/MJlgnAAAAAElFTkSuQmCC',
    'plus': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABICAAAAABwhuybAAABM0lEQVR42u2YPU4DMRCF33iniUgK9jCBCiVKkeRAnIIzUaUhFHCAtKk3RYqVyNiPIpjOXoG3AMmvGsnezz8z3hkNkJfDYtf3uwUcitRg05Nkv0FTwhGZHnkhLzxORYo2tKSRpHE5sKX80QUtrxZbSAEI4NfnwkGvjKQKqqAKqqAKqqDfSwFxkh79XsipppNfIBSN98kZhnM0z2a53O7V+cm8leT4/TVTC1Y3TWpBdq+9A7YHFuuwhTw8a8jkdYmXlJ9kK9nPTYtdZrqXD5URnE8bLyDfxcopJm+jXfZ47ndhcnebCcjH4AAE9/SSDsjTvncYKFbXsapdD5S/Cp97tDaL5kzV0o/WQwH6jDtCtILB6q+2giqogiqogv45KHZpKEUgoottnw7EH2iNjdas+0H78BMYZwmFL/Vx3gAAAABJRU5ErkJggg==',
    'arrows-clockwise': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABHCAAAAACB0F5OAAAE+ElEQVR42u1YTWxVRRT+5qc0LbzQhtAqtW6ARIwgxUaoKYk2JSqJLAATMeJGgxhocOHCLkjjCtiw7kZi0iYYVBLDAkoq0SgWMbSElIAQ8hKMsbzS2MZG4N2Z+Vzcn3ffffe9chV3fJub3DvzzXfPOXPmnBFIgVDOAU3rNqxd/WTzkjrh3Zst3Lo6cfl3ANqyfLCCE9JSpNBIC6x+tbezLfHhzyujpy8BysWppPMnVfIooGHXyAOStMY6R5LOWWMcSV7sawFUaZpEz/Hxs/tlBY0Ecgeuk/T8iXE445G8c7gdUNHwfSTJUw0VcuT7t0hTyRLAGvLuQC4QJbHOOc+aIg+XyxHY+CNpLGvAeeSN7b4ojUMsknS2kJAz4JXTOGuMMcZYl6A6thQa0Bhynv+ujOepUToTN4mNz479rjW81gkNjSH6RNQRjzYbv2w3KjSjhVLA34XC3APW5VpalmrAhkaWMM98/94XOi0IJbbOh+ykceTc2f6epxcFq7S+1HdymmQk2JAHUF9SVOLZUoxGWUue39MWhKdSQdwse3uEdDYyHz+BHE4QCdGYj3gMeaYXgNRKivC70grAphO+Wt+GPIgkkUJvyOMsJ7cBQonKLSiBV8ZIG3lvz2CCSGO39d9Y8uhiSIVUSAXVH9nAOU7TJRR1+18NZ3eUdkAKlMDmfMkrESLZdZd435gib3dAC9SCRtuFkMm5JJHEmjxJXl0FjQWgkDtXoUmU8krL3hfd+cE5ZWuyCAUos+TUZierjJBlj+pqAnztyrd26T+cUA7Supo80i7veUIA0pt4rYEC/xYSO6eqZJdMPApdjp4P89+IvmGxiiKZgUdY9RxV1ejKBFPlPYtZFFHZMZFK5YkL2ZwmVs3Q2Qo4zndmdX/HWNpBNd6NjDElHZ5flphEzE5kclqtHSSROcqFqJySNR4f4zH+d4hHF6sy0+vqiqQT65sr9vPdK2El/vDoHk8rXcc6smrqnE/PeTOrRDam79IPmAf8vFZxk4L76TW+db+qTMlK1+PRHFTV7GDFpFWZYinxSyY42um6MtqoylE+tTOj+3V5IN47NFfnAE6dm14gIP1qilUUWfdVRWn2kPWdKDeokz+8Ma8tYGsbWtnch93y4mChpDthG4/ncgtbWWPlBEnm15Q0RbvLhUwXViwQQ0Kj4zaLxtznpTpR1Wse890QqmZhu2M27BO6I/mBHk4zbDcNi/0Kqor3lcTio2Ff49l3IvWhjMEP6AVMlhx7GZBp/ZEAtk3G1uxNKPI4jIPxTownNgFQWoV5WEilJYDe04w1dvnGKE9HRBL90Uq0jhzZtSyQocIGcMWe835/GdpgS9JrHodQj4/Ke1YWTvZ1tQY2WNTe0z8yx1gb7nF+a4knCEijh3drmLc+azSR6/2eeq5Q+Kso6puWtzYi1meDVv/25s/aoFKRhkbntfgFgjNeLO3ZeOdvHEfbyyLX/+a5If9moekY6bmF7iKsoflUle+AgnUkizwE7Qfb9hsJqso07JE/dSFxOBxh0VjPubW+3YRCbuBujYsWZwyZ36uQjLKGUyTJfZH9FdB+5E6tG6SbHy9Ny9Fy/9nx4z3xzKKAlr5fguXjd1ok6X377uK0bCUC/5flQyEt8MLrveuaE6P/GB89cz15yxZWI0I5StjkpjIA2tZveHZlS1NDHb352ambk+NXZgChUpPeP9UX3A/QThWOAAAAAElFTkSuQmCC',
    'play': 'iVBORw0KGgoAAAANSUhEUgAAAD0AAABICAAAAABg5qJHAAAB4ElEQVR42sWYvW7UQBSFr+1FCCrooIM0FAgJIUgdRLs98ADkAXgAQotESgqoSUjoEP32oQVRIC1llBQkQsIUO3fuRxFF2mS99szcgq8/8tH4zP0ZaeTO7mE82Lon0kg+j44AaF9dkbrOFa8cEwxT+PlUZFTlqd8TALAAn27n2v9lxglRaTcuSZNj/1QLoPB1LDJKVzOPBdi6kWGfs8TI0fORNFWRGhT21lLtL6ixAO+uSVUXqSEa+8+Sfj6dBJjcTzi9bjWmzF5fHcwuy1CYPh6yv1SNBfg8kF16iEr74nJfdulF4du4x36/+iS7K0vtM0SMHC/NLsMo7D3s/nyCGlN4e70ruyQRjf11WbRPIgqTBwv2U9WYEjbP113SUZieq7sZ6o7skkVU2pdz2SWTs9nNVWMBPpxml3zm6i4lKHxZE6nK1FiANxfrQjVE5WNVIaWEC+sOtcl3h1pkVouHkTic//Cdmu+P/Y+0eJLquSWuG+qpDp7K5KqKnors6gYKk9XCTuTpgq4O7On+nsnDAmyXTj2eiSsq7UbhtOeaNBWmTwqnXFNmm6UTtme692wWrq3Gs1F5tjkLsH0zY5P0bbG+DXrHtb3f+uN5OZDxbwD+Fr1aNHJ39zAe7KyWvJj8A3D7wV88rFFuAAAAAElFTkSuQmCC',
    'x': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABICAAAAABwhuybAAAB30lEQVR42q2YS27CMBCG/zhFSrgb4hBIvQHtrtynrAqiEumSFdsuUJGq3gIh4Th/F+FR8vS441UUjT1fHHseP2KMNwe7nw1gIB4G0fOXPWzGiIEpSZKrRL6SQfpWzp4CIxaOLCzXqXQlgzSjLUhXcIRtkZMkT8yETAZJxhNJMi+2OPI8pEwG6Zr2MvuI6yOtiMkgyW7rMMeucCFM9zzOfWPCEKYKj+UTovl5wyRM9zy0XAxghpmYqcazTqOml30r1XhK5y2vRTzlBCFTh2MRU6dbAVOPU2+mXpeeTB4OvZi83HkYeW5Ar5n3L+kxFBySTlPRse0wFl6kVnPx1W6ZIL7YLVMCQk1z0IrEPM1McSznaWRaLhmWtCpMjnQMS6PV5JcHJtEaE0PTeo0pkKeNKaT0AQySjz+bTNIF8ACAiZIFb9vMnIskMh2OBYNASJ2ZZBqfprXZWr9f60BqXRGtS6sVRhoC20NIYNMKtVrBXysdaSVIrZStVURolTVahZZW6adVjGqVx1oFu1YLodXUaLVZWo2fXisaFLSqzocGyXtQGL1zf+I8wouOgDDBj9OQNIodch2RxerJPmpCVCmNuZzZP6Wxi1j3GlRnpqurWFfKh5+PCJMPB7N9ftiMEf8CfBIm8Oa1D9cAAAAASUVORK5CYII=',
    'minus': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAAAJCAAAAAC0gjVSAAAAVklEQVR42q3SQQ3AMAxDUSe9TwqBYRqzESiCjUi5dGoBtIoHIvkA3sUGrHZnKO/VAGtMqFm5r1UQbZ2HfCYShsgpHmcAgDqcCYwPfXXHoa1P2mrI+tEPbXAi5vR4zAQAAAAASUVORK5CYII=',
    'pencil-simple': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABICAAAAABwhuybAAACHUlEQVR42u3VvW7UQBQF4DNj7wOkh54fUdAk7xIoUu4+CpQoBaJIHmDzDClTpaSgSQGISDQhBUskz8w9FF7/hHjtO+MRVW7vT0fnyDYQcQZ4c7FxV+/3UGDGGVOckCT5+TnKdMea4ow+kOJ4/TJdsqZYsyJFSMcfyZI1ds2KJCmkT5assWs6UkQ2DOlSk0c8j17/oid9Uk/GFHUezyVwcFNL8Zls3ylL7DfSizip56xQAmVipl4/KyyAVKnda5unlSK3a/OQy+6ZLpN2u3av8HvVf6LXuEpqeqbnORYGg5Jiu9YhA49R3Jd6jRfq94sM/JAqNXttzw1K9XbP1Hl2S570/LI3vde4tH/DQDq+0/Q8numWgSJfo5xB6dWtCOm0/eySShz9CULeqfbaLZVYksIgl3F5/pVKrOiFdDxU7jUsLbZOxdOInh9KXZ51YROcRiqxbB1j4vrpSwuF48hJ6XjrVFxbY9Py1N+Cc6l/3oOOme6nk8iRPGqHXT8znbqpHY6yn3tO8l7dzd2rl2fmXsy212jPj3v9j71Mpp5hMznAaY69ABzm6AcALiXM3gsAcJcnD5Cl5zho3EGGveKg0X4iIDflIFMeJTTRsxrSOMiwlxZS9KOCnM5BpjyTkKpnBaR3kGGvaUjdDwCE+XvVdy2SIw/wadfHv9L3DAB48pNuIFPwPItygIPvw4lO1HvVV+Dpx28PGt9cvEWc8xdQwGoa1mcDFQAAAABJRU5ErkJggg==',
    'export': 'iVBORw0KGgoAAAANSUhEUgAAAD0AAABICAAAAABg5qJHAAACYUlEQVR42u3UvU4bQRQF4HPvjAsnRWhIQ5F0liJ+ngAhS8HGDRUVDU9AlYinSBXxDA4WAikdHSl4ANJQ0FClSOTColgv9sycFLb5cXYWdimiRL6SG89+c2Z27iwQLYu188H5GixKlMX6NT2v35fhFo2Ujo5pozi3aCT0JD2Twtyi2acnR7xZjFs0Jpj07BdKv5c85gXSJ3iy8kLcopne4TFPn8jvki8CyXBRJN1io09PDrhfp6dnfZ8D0rO/8Ti32EhH+AvW6ei4joMRTx/lEzxkW6RFR8eWaJvDp6QbtMbJB2LRpKNjE1Ym6S2YPFwf445q5VZXVDtjXo9zkeolHTngoYqaW21U9JAD0vGyKhLRitoo+ciI4p6Gijkapdeg0ey5Lm8cj60IHmiI2GO6G3bnotlQbCdkuyKKKQ0V2yaT7Wg0AEFtZxUQ/KEhwOpODZJ3ZApgvLYpPfpbp9vjQQVV+uyJCSMh5GpMj98vn7nU8vU8bQGIZreteg8PNdnNGQhYwHifvcu+MTDo+8hrNB4W4l+svM46ey58pVDevRJmDP/6ngih2L1idp0CAE4jo1e7UBs+fQCzjsmb1BhvfOp91sb17ec3H7HFoc+c2/EEBgYndJnjfsgtu0fVkmfNPbsoUrpVFrX6jGap/s1Onen/SguAzMv9FG0pIqzkzc9YhdCdh2K+G0L0mbim59nyy+Uz+vgjeduihB8LypwbnPtSgo5+5TTI/G9Hvp71+UzP9D+tn3O/qT2W9WRPv0koqYOcYinhMP7BjlcYMlkCNnssV71NwGCl87N4ePjZWYH5DcWLBuU2HbYUAAAAAElFTkSuQmCC',
    'download-simple': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABICAAAAABwhuybAAAB+0lEQVR42u2YTW7bMBCF3yOtIJKNFkkLdN9L9CY9TA9Q5KeLIEh6iOQO9k26cDYJUASIUbhuJOp1IdvxjyhS1laz0UASP82MRM6jgGajSW5ms5vEEN3M4lxlqXPYbhwifXLOuacUgZBMCJUmhjRJGrovCNLWoQMo1npQD+pBPagH+WxQ3zvevKVPcm8dD4Fo3MaQvHJybYy2pWJAcumx1s9/TwDgh/WN4uJvYxarE7Tfv45WpynzjgA0K7mKQn/uvjkp3KMvFbTL/Q6+GxGV/fq49S65V98Svz/PqXCNWNPnueUr/B3Jzu9N0Zx9Ye7mNlgjmtFEeVOBco1HMXKJGDaSck2GYNysaSLlmgxjJ1YTqQ2nidSO4ye15fhIAQ4ZSfJySAC0gGUMycdZE7IsKruGvLIMQHL2ML2oFfbbJG88JrmYPpwluPUsCzskbzwWPyTpFovCFcVjvbB/I/nrjOyxKFyxgKRSz6f1s8dgONFrWb5660OcPquUtASdeKahwWgsSWNfnYmTKBAM0qvp9Cr1fYfRILB6u/7LS9AguKmhmdc2sphOu9PmCHdgy67fafX6qAf1oO7ymOShf2G4Bcqlw0Br/VyBNtRva6v0MypNual+W6a21M84cLy32Or01wsA+G9Adg5HKuynL905IH/i6PrFqaO5l+uj/1oJMRNmGxosAAAAAElFTkSuQmCC',
    'music-notes-plus': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABICAAAAABwhuybAAAE7UlEQVR42qWYTWzURRjGn3dmWiyEKgWBKNGaYviQCEUQldYYFE2I8SBWD14kgYuRBLyIIfFiAiZEjSeNRr0YJEYjB1GDJFINUCAmHIxooYCCH0UoX1JtZ+Z9POx/2213/t3ddk7ddvf3fz+febbAeI/BYycGvpolBhM7Irf20fNTTBTksJZe46VGSPa6ygCMMI7KjYBRNwSuCqIaE78HIKwSVITMXNL26wdgCUEkq5UA4JigImTGkvb2xU3Aj4dtBACjADwCAMCTAAxdpUha21fe3QRAowwWIhLFNMDGRgCQGU6IeDUr+ahjRRXAjMXt7UuaAKiKoTk9zwsBo6t2NAuE9VMA8AoBxv0bk9EAuPnRV7+9SJLRByXJwL0whfm5yvKzN5GacOXqttZiJCYbOOIKBIAND0wdrBt6YFb/uLocZPT1F0dBijsBAIoe1EWh0AgAKAGhO5dYoeVD6ZSewP2FEAy2lWd2/tGyYrvwzMcxkTDl/NxrQgDCpS2Ajfdvjkaub/xHiND1Z2KHnqJPVJORj4sryRFr6JUXsxfGpJuWOMSmbLDVOOducFMBQJpcnXNWtHoRsPpwRyi0S0MIIWihXyGEEFmLmoi+M8/bsjhH9LQ6EJq+bol2hIzQjAMEE5u/aYnZJxQnxHr5/ZrkKl9HumuFYTpxR1GkDbaRf6/KDSUfpNEHz1eGlEdwz5O35PU4D6TRB5LsP7BARpTFoHqpJVWsGAweP9h55HRJo9SYqFWCipCB4we/P9oDQIY5gGppJhUh/pdDnYdPAoAjNb8kOSfCioH/+dB3R04SgIMypO5JUY4JsojdXZ1d3cykN6Svba1wHTHs2nekW7NIYt7TFPXzb9s7KMxrfyYP1hkZ00a07unx3AY3RmrSdJkaK6yMvrQGIS6oUOyQDHj09kVxgzWZiLyWsCiEE3U3GI+MVPBLtXu1QitHDbmrHRPjkIpPAGRjbLxvWfPUwd+OHfirVIxcrZzZm56dU/i574vtA2MWrYNe2TctpX0WHX+Q0XvvfSCv91I9PxlzsnPi2bIdwWa3KnXy5OGnuZo4m7YHM/QJsSyJ2tXCefDNYCXncjc1XLST3ka+GtRw93PtwmiqmWwpvcpTIraOVayIMaoAjDG5mU1fPtY3oaJ1UkXdZFwPCmtypOfOGykVQDai9Ym25pvQd3L/np/6c946E2orlBGLdsfi5Tzw3suMicl2WMuQcASeO4uT7cKGtxoQRAQk69cXnE+58+vPMQyXs+q4sPXdhgBnjYixjpE5FvIc09XrKea1nn60q06kJmg4y5gyu22wACDz/wtlf09tv8OHCb8T9dSk7J27U3YoAbJYkai255ZshJaW5ZUDgsWusmdGnmnMvkruSDU1CTJm1tlRJA18BNlwHU1VMK2QBssujyCFyBeKHFxgtakBFveeYfQxi8YzPj+89UkHm6/Zs3eSZAxBSR57CMNLkwPqbUzOsQFWvn+GJHlp33P1JRy5MD2x02q6F8akGxFRNLTMmRJ7T/UCtsT4JIsd+GWudtpiFGaEfpv9SG5oZy4oRjHWWSs6citTA6lxcG7tPiWxIp4fwdbsLhaULW2MV26v/R9V5TISPZ+uPSDAYitLs/Pk5vFZS4cN/5IhKqkxkP3rxmtRLRZ9NjAU0Od3jSevIgnLXus670PfD2+swPg4/wP0cW0OiVis3AAAAABJRU5ErkJggg==',
    'folder-plus': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAAA9CAAAAAAraXDpAAACW0lEQVR42u2XvW8TQRDF3+zuBQdRgPgDgCYdooICCVcRICWhpyFVKGioLEWiIQ1JQEoHfwCioaBIARJp+GpQKmoqPqogSAKJMPHdzKM4E2Jy57uLT0h8vMKWT+Pfzs6+3Z2Dx4n7K8ZfZV+ejMMLKujCOnM0U4l0/Ctjy8Ko8iZCedIDJqTGu2S0mHMVclo1y55YRZKYwNzyc2c9T7Hv8pA5JGF+OihLkUjGvL77+fiWKVkhJ5Ixb4VG6NUQJjqmtJizJUkkY85LJL1ChIkOuzkFgfTRDtAc/K4RPMa+0ciYs0V1Dg4I6Z9ChmEaDy/e3Q/xyTRnaH1ASQJnQoDyeS0rwG0eGwYAc+/6cfjh6e33DiwhLQpYaUKYFip7MNf9tv5F0mj1pBA1KAn36gERH+sBAXT1cCB1gfCPg8h6QCqiJZatxGjrOFhDRtTWyEirxLldsK8TLgDAApOCwKKMBIs+ivwiis7tUJiyKaD2Bxqyz9QUACx1I9WYXi17APn0IwBA8H6PhiRw53FMUJbXBDx0igKJzl1B7vLl+qeVFd3K9VNORpRPR9tph2LcPgCdDb85TKlWI9WeXZ+WHGZVt0jCqazoqapTA9G5sRSDwOtNAQ+MAILo7LWoarF/qgnv0SwMy/cRzQEw173Tu7+kuiHFA8CPNirtp/xfsmm3pyhl2tGijAyjqqqjsAHPbLP2ZKMx2c57Pyg05E69xZE67jXSwUTquCCtzNrW1bHhf6P1O0EbrGXd2u6l2OAY5Ss5/cKpH5Tj5DxwaYsDy64CHmcerdpAlI1nY/DfAXkCSDrpHGABAAAAAElFTkSuQmCC',
    'fast-forward': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAAAuCAAAAACuKwDcAAACG0lEQVR42r2Xz4uNYRTHz/u8byNCWSghWUlhYSNZKMpGYqFrcTdKVmzYWJANFiZRWFldUvIHSFbKwqTGgshMk6kpZWZqdtwy93nO+VjMNXPv++O+t+6T7/r0OU/nPM8530ecNCbay1+vJpIlUiYnu1rzuvhijySpDNJNAHh3SCQt5RyYA2DpiqvKJSIiDVTBAjq+UdJCYJJsmKZjWID3h8tzreiTKQABvp0sBmZyDg+Aefz4ppJcXS3TlXlobRPncqB75rsRAaZOiWTlINakys/zucBMHuFXIzw83Z7PVQRBgFd7+7rTD0KV+QtSWvQ+EBb4dS3tCcyBIMDrfWVFJ6cAH46sBRZAWOD39bFi0fMgzKP3N/8LLIIgwOTRwqEoSo2Z092il4Ewjz3cIqmrAYGH5zvFuQoQqPH9bH+DS0GosnBRJEsqQODh5W5JXA0IArzZL7KuCoQqS5d6bkIVCAu0b4xJ+rgCBAHeHlwtOtUKMHlMHlSCsMCfW+u7DR4AwjzcbhEG5vp8YuVQDJRSI/PwZKu4OhAW6lCq/GiKqwMNIw93JUFGl5E2o4DEki9xQCIdJ5EUB2RMxym2Zc1o7f9fFzLSEzEPdyI82gAfj48+RmINtqFG7eXaUavKYozhP8w6mq1fR2rMnBl9QcZa2ZFMRCxbE8loDWX9nu2osH7RzGiPPZ4ayR5HM+zRvhBOGhPtTs2nZqH+U/MXIfriDqNo/60AAAAASUVORK5CYII=',
    'magnifying-glass': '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',
    'eject': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABCCAAAAADRHc/9AAACmUlEQVR42u3Wu0sdQRQG8G8e3gTFR6MoQoheCGIawUYQQbATJI0gFlqFYJXCIlWsk9oqBCGk0famtRGRgMFK1EKNiSgkFiLEC0Z2Hl+Kq4mP+9jd2TLfH/DjzOyccxaoFgU9WTg25rgwqaGQOhpDX3iV9SHo9M6Uo3Oe9M7RTaWV6jBBb68rsp4TqEtXz5h1jn/jnB1LU5PGyKW/4ZDOX44klzQGi7zlkI7FwaSSRv/ZXYd0POtPJmn0ntDyXixPepNICvmjcg5peZSP/zIVOvfLO6TlfmdcSaJti4YVYrjVBhnPadmo7JCGGy1xJCka1qo5pOFag5C1ndxydYc0XM7VkoSUhVoOaViQUlR1FBYZsWYiLkKJqs5C7XpKNS1UkYTGfDyHNJyHFhWdt3Ed0vBNJUljjsbHhbzhXPm205hN4JDecLacpDFDm8AhveXMfakO0wkd0ltO3x3jGuPeJXRI7/z47Zo0Ro13TBznzehNSWP4Io1DOn8x/E/SGDhnKod0/DVwLWn0naZ1SMfTvpKk0POz0mCNE8sfPVCAQtdhiENaHnZBAR27YQ5pudsB1K/Hb9TKDbxer15NW43ASPvot9jLx1suVeNxIKI6ZBEjmYkDyj3vwxnvv8mP0oVDTn7Aw1VG1gfFRlx9ALSuMDgrrRDSqxeTT3IB54r2lt47KSAINCqItJ8LrggIAhBahF210AJXhYRJLP1WZRcR3LSlo0kPNMmAy/bngPRC+saXzx6HFGUPP80XJZDfDn+Q23mI5s9Po8DvT5vbGVSvx01OBEaZdiu+dmUyIb9nNiFFRhMyu5f9H4oBGWS0II+y2WtHcimbvbaE5h1GPqz3fcSdZqB7M3yMbHZDybNF396kQu754N3zE/kH1S2rKYDHISoAAAAASUVORK5CYII=',
    'subtitles': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAAAzCAAAAAARYxGZAAAB6UlEQVR42u1Xv2sUQRT+3szc5TA2iWAreNqKKawsBWuLnIGAoHXA/yDqn2BhYydYRDsb/4FIvEI4xCJFglxhwEqImBXXvXmfxe3tjTjerN5W4V6zzOO9b96Pb99jYNDrZ8o5RE/6PRhgmw3INrBO7+eF8Z7rMrhKg3lF5b38WEITkgvRjBgsgBZAC6AF0CkDcuHk1fHXCgCAPhlFEEYwarVSU+oOfRMBonx8lRHA6sZ5Cij64nAmiizf6gZXVrtJByul6uInVfpRLxnQykCrnVgBFdxExznnXAcPWYz4Fi4hHWyymPhXSQry6qafAFDU6GiOP1Mb6W6rVJ07UE+f30jitHZ1NPEPi/3u5QkBWb13mQJK9vQAs9annN24Ni120P6psnb7A8NwZU8IWfLsvwkJasJRzO+GRqJANRIaMzlaAxfg5HvZbJwLVygABW+OAWD5+lKU2UdrqYDkAT1Vv90sz2tHUWZvoW1nigM+0Bd8jJa11to2tqLMHrpEkbSNzyAwtHbs4oYxZnMnzZvuV1XPveq8wwiz1Tx7/p0zqCxy6VFXDdS8fnJMipy5c3c6kP6t/WObaPtDQnpJFalkZGlI2jizT9tey5vByc1+8p+vs5a4b7/cZu059lccmPvNvdcaeEFm/R7ML/HnbNNJZyT3AAAAAElFTkSuQmCC',
    'lifebuoy': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABICAAAAABwhuybAAAFlElEQVR42q1YS29VVRT+9uPyvO2lRJKCQYqioJUWZEScWECgwYkmMFA6YGCgRGhCqFj4AyY6caIJYUbCwDGCiQgqNJjysEVqQIHwCFAB7YOLD87e63PQ2/bce/e+t0TO6Haf1W+vtc9ea33rUwg9yogAs5uWL32xvm7mFDx+NDjw288/XfgT0Noz+C+hNe2BxevffG1uyYu757/5+jJgJAhV7g2QbTv2mCSd8yIkKeKdI8nHx9qygFHVcQwwZ+81kokTUrxLkiRJEueFFJeQvPJhHWCquzO98zbpnFBc4pl6fOKE4hx5/QNb5lTxn1rw1seNcFpDaADkb90eGPoXU2fVPzs/C8ArDRGLM53fQ0vUH4va/WQipPPko+P7Vs3V43vMXbXv+CPSO9In5CdT4+FZrOin96QXsmdHwyiAsdZaMwrYsKOHFE96zx9fgo3hbMozIcWRR9cB0Nao8dCVMlYDWHeEdEImfLA2jGTRQTrSkafXArC63EZbAGtOFexcWwjJYg+9kJ75XQY6Gr/RUDuGKKQXvl+OZLGTTkjP801QFW+JUVhyip4Uz82lSAYbCzjnEDvD9K7opiPFuzXF305j2d/ekxSf3zoZoG15LyS9/PECdDpLs5foSJJCbquGZNFOCknS8cyU1B03OMCkkAji2I5MJZwM2umkYJ7w04ngDNaN4xSQbGV/xnEoTl4fQ1J62q+SSk9xqeiUsdZaa8f9L8YhHXszWhVe7U45VBSdSX2S0d+ZEhyyEICCwqzLz7DoGlPM9i+s1x6oa25ckMPwjf6+QSjtrWv/3OuikiHq7ssPQcCiq9ihVHSthwbGlgYOrS+Pq3Deu2EBpWbeFM9ypHas7ybpRyukJ3lyNbaX49DLjRlKweK9whUqRhIeI/1ouR0ts548TJFyW8d3YaFxQgJABbfok9Hin3gyYkYnJ6AVFv1igz2BYkBqYOQhamoBUYoSzma6V65YbMg4G+kDolXfl99dG0bu+Tc2NUNixcVnNnwGHIm7zIEt43vYLQMVDL8CZv9Oib3uWQhljVJKGQss7IkhCQfq0BLZhZ5nc+nszSB3lj5iLC16OXwwbsH9t4dtMrGQ2OF37iPcy7xarpsiSU7decu69IqzNzt1jD4sxcmwu54XjS7tytpcjFn/oOcFmQ0EB33p9tT+YDg2hXk6FyMlJ1AWBnEi1qdn6WzQI6qR6+WbC26MKAY9mqnD5ZkYeRhaH3mI8HFP0XhKj07ChAu1NaH12prwt8FjnQ/6qljbgDJvNRbUMnikeKSHIwmNlvK9FVoieYAhfSd8ehptRkovpJg26PC3uaOvRoB84+bSMmZkc6OPAF3Frkht8P7e/OKGazH/nveRirPrqZWRyoWtYaKwqWqF7amVWnSU9dlUdOztWlk/fXr9yq5eRuNiwg7E2xG8VqQGhvPI5gBRCl6rWDuq1CBZ2iClQoPUGgeCl544AiNeWUURKqu8GPUtGEyoA9BxErEdq08Wk4ju1giJuDlDqSitaYcF1qdpTWuU1nTBViJazghR1/zqczkM37zYNwgYMSGi9WDxEPjk1K80ugLPCpPR9smTUS+Xp425+H/oMROuSxPtJyPs29OE/UCqQymdvVRIAGFlf8pGiEvZ9Nmnh5ptkxlqthaGGv/XsuKaOTZmOXZPbsw6R0+K48bS1jsx+J1aUn3wazpfwNkZGiH30AkpHNqhKo+iZle+gLMnPNSOD8en1lQajteeHrPriI3ZE+P6kfi4fnRsXM9vig/+TyIg9K+IfxWLXLGk0ZKWNFrGJQ1JyP25YpzJiCz/YFqpyNL/0eFKIstkZZ/bndOra1HVhahre+dUF6IK0lhNJWmsJiiNxcW61jUBse7Y0ZhYpyrJh83LmhbV12UzSPKDA1cu9PZVkA//AxinojrC3oBaAAAAAElFTkSuQmCC',
    'skip-back': 'iVBORw0KGgoAAAANSUhEUgAAADwAAABICAAAAACPJMl5AAAB9UlEQVR42u2YzUpWURSG37326VODioQvR06alV1EpbdhNatL+CqjgaOGWaDVXfTjNTTQJEQIEox+BhEY+AN2/PZ+G3ikPj0/6+yFM9f8YcMDZ633Peg83dp6fkYcdOM8hnure/mn2fMQzJGRT+B1rAemlkiS/HgZ+BNiCD9HoHlaBGOvyH4kY861CyAZuTmqgF0G3PnBEA5ezjlbwBebYQ9cWyT7LCaEdS3sPIZndtmP/De5EvbA1Mp/zx6MChbB2EtyP7I17DLg9nfGQLaGPTDxjtwnW8POY+jhzqAoLeyByQ/HRKlgEVx6USJKAbsMuPWtTFQz7IGJt+WimmDnMfSgSlQD7IGby5WiamERdBdqRNXALgOma0VVwx64+qZeVBXsPDr3txtEVcAeuLHUKKoUFkF3XiGqBHYZMP1VI+o47IErr3WijsIuQ6enFXUE7gLX9aIG4d8YbSNqEP51d6ONqMNxBIAoCMprNfDpEQAQIUiG00ZwCp/COjjGdDiKhESY2Lz3xTPhcfsyMK0h2wK0rV7j0redG+OhK7JI6om1HXdjrCiSX2KgMUapprR7ovHRGFxtkdkY1g/F7abVhKLJJRYUYzWylTJjHSyK6KPEIlpagT9byvdjQ+1fOYdnqT8c3o8Dnbntlr86Rnqre/nazFnIX8vDD4oiLEEEAAAAAElFTkSuQmCC',
    'skip-forward': 'iVBORw0KGgoAAAANSUhEUgAAADwAAABICAAAAACPJMl5AAAB5ElEQVR42u2Yy2oVQRCGa3riibiIGEjcZ+flIby9hpedeYTExFXcuDQIRn0Lb08RFRHBgKBEXYgQIScBPd1dn4s5MZ54Zqani7hK7T+q+WCq6h9xMrXyfvDz7cJxKQtJq8Idu7+9fa8nMvcGANaviJRpcCl3UViVk+8YKGiAx6fFuZTGcuJbjBp/yQqDqnOMfL0hMlEkwNNbKCAfYmRYAV6cT3h7IaeG8ID90sDucru4fZiRCvC6VVwdjHp41CKuFoaofLneKK4BBg/PzzW8vRFGAztLk7XimmEI8OpyXfM2GPXwcHa8uFYYovL52lhxCTB4eDZOXBKMBnZu/SsuDYYALy8dbJ4Kox7WZkbFJcOVuKsj4jrA4OHp2b/e3glGA/3F3h9x3WAIsH5xr3lXGPXwYCiuMwxR2azEZcDg4ckZkTILRgP9hZ5MFDlwJe6CyEwWXImblh9ZMETl483vKFAgnSuWok5EJAcWleo7yYL3yskRfAQfBqyaD0fnNBNWyk/zW4KI/M9hYBhDlgFoGL2GoW9ZN4ZFp4H+4mTeijUsd8NZoR7WZvMOGsMpVXP9Hvb5aDhcLSez4Vi3xARDQDFEI0so6xgHDwbR212CqCkCm8K3Kfabfjg4mbqzkfOro7/a+w06AA+zdqVK7gAAAABJRU5ErkJggg==',
    'stop': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABICAAAAABwhuybAAAAm0lEQVR42u3YsRGCUBCE4b17rwAzUyuC2C7sxhEaoQsaYQaJgVsDC3DGe+FuAd9s/MOAflqCfy+WqQcMXgem96oOjDzOyChxHhyBjntkD8XOrjxvcCRntKutF1oWAu1tkWe+FNFmDkGCBAkSJEiQIEGCBAkSJEiQoF9QoxJB39CAIjafGXkoOJf1HpYNNozyaJfGmsS6oTpa5cMPbxbu4z5sRdcAAAAASUVORK5CYII=',
    'pause': 'iVBORw0KGgoAAAANSUhEUgAAAEIAAABICAAAAABnpHxSAAAA5UlEQVR42u3YMQ7CMAyF4Rc3jKR3gGMylrsw9SoIBiSQmBATKxOhjhlQ1aLaLDDaUyT/+pTZIKTmlOVz8qlJIIzma7bYiza75dggLHdqtl8A9UFymWxKlmMKoRdCSEcjO9RoJKv8Q1aIPRGxkoeaZWlwZlZ3HW9D/40QwpY7NWM+Q/+DSJHbHD2BdJNihJlmsCbG4V1FM5sRfh4nnHDCCSeccMIJJ5xwwgknnHBiQjzNVcfDmzsze9KlFHVTyvU+nEDuVzO70IZY3TG1Usn7LZW0Zrb5xyHmD+cgQlor16b19ChlZS+6GMoEOqRZRAAAAABJRU5ErkJggg==',
    'gauge': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAAAxCAAAAABcq7CSAAAD+ElEQVR42o1WW4hWVRT+9t5r/pmpccqRkuyCjVA0lWhRFkg3CErJEYVgKo1ADCEbim7SS9A8xfTSgEjFmAY9ZFREA1k+BOowKV2ISBwYELGkbDChcS577f318M/lnP/f85+zHs85+zvrW99a39oGqbBWgebV993TdfP0xp8t4tqh5jO/nxz5dQqQGFEyrAPannj/lJKM7IUIehlJhtMfbG4HrC0FYxzQ1X+GJFXDTNwNEeyOM0GVJM8NrAVcCSgH3Hlgigw+kKRnFYieJINXMhxaB7iidCyWD0yTVZQ6IJLRk2FwZQE/B2w7R2okFwMiqeT4C7VJ5XAldHxy8HqlMwXstWNg6KYgiwGJ3j3cEyimsJBC3TDyqEoaSLT7+1vVmVLSil73zfOa+afN4Dz3RVs+XQAADWBYn1Q0+95UVw8kumOQMaFqK0XYkmhbaN9bWvdjQU9WrPkI/KkJwAi1/l30fAVSK8RDPgQmIvLok91DjMl3nj2o0W7l30zisAoxj6PeZ76LYfKurF7GNSVznz2rqgtMs6ikcnSJNRli/dnOXTyUR7b1jmWRPAcXWtzhQfpYCudzADdeiDmkjXNIxlZ+W5xYVsF4dqmpNOPDbPohjl1pDWABG3ferq64mxnx7EU7E9Ca0yl2vlRtP2Pa/4yhREKeb0Ngcdt/WWqM4eJyYwAIXi5VaeUx64xxTSdr6uDZBwGMaRkrk1AI/3bCQtBfW88Y/7oaBoItpSrt+RQcHB6rT1+5AwKLr6MvQ2w/BNZem6inxmOwwIrLLO6hwNNtzkLwVXJ69RYA20swi+rvhYPgxaQunr0APtUpnY0GBXoNAoc1UzmrmTs3rd9B8IdzWTNMRZDD70gwaP24OWY+oZufsfMwqKyvVCelZfP2NFLE+JrzJoru3ZV1RJqDX04RABiGL+dO7E2Xy3MTHBy25AqkHKjd9bPR7NYnzc3zPQisueGfnIdGrnaVubMGsrB+TLgGTBXol1ddgNWPlgWX2y7tYX4dudzBpSeiJpSfvAMWgj01yiuPXJEl9sAGYwDAoPXxzkSxVXbtE3Xh/qOwpmbhnToyXeVAfIvxXP8mRuMzCIxdMlr/NvvAI/r5CElTXGYtBAdSLR0WzhKNR8PHR+Dg8EyRZUUUeEcfBBarLoWiwUZj7zjunDHOHS8e7EZAMVyqmmJfCS9GQ2JPQ+DwcCyx9dAIZz8ExnacLePpaGCKo23WQHCo1JJBA1NcBwfBznLXAkwuSux1CCy6JrTMtWASqUElqTwMZ4yt/FhmWWk8gW6G5GhcWGEsHN4tQywEdgN7kh3ETXCwWMVQhhjfABy2Dk/Euktaf3WdX/UDC6WPE8Nb4f4HdiWVmPGAsKMAAAAASUVORK5CYII=',
}
