# 359 - impostazioni overlay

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
        return str(Database.get_config('patch_359', '1')).strip() in ('0', 'no', 'off')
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
_LARGO, _ALTO = 620, 610
_PREDEF = {"enabled": False, "template": "Prossimi brani: [CANTANTE] - [BRANO]", "row_start": 1, "row_end": 5, "font_size": 50, "speed": 3,
           "color": "#FFD700", "background": "#00000080", "free_text": ""}


def _esa(c):
    """'#rrggbb' se e' un colore scritto bene, altrimenti None."""
    c = str(c or '').strip()
    try:
        if c.startswith('#') and len(c) in (7, 9):
            int(c[1:], 16)
            return c[:7]
    except ValueError:
        pass
    return None


class _Finestra(object):

    def __init__(self, parent, system, libreria):
        import json
        import os
        import tkinter as tk
        from moduli.database import Database
        from moduli.ui_scale import S
        self.parent, self.system, self.libreria = parent, system, libreria
        try:
            cfg = json.loads(Database.get_config('overlay_config', '') or '{}')
        except Exception:
            cfg = {}
        self.cfg = dict(_PREDEF, **cfg)
        alto = parent.winfo_toplevel().winfo_screenheight()
        self.u = min(S(1000) / 1000.0, (alto - 110) / float(_ALTO))
        self.foto, self.zone, self.su = {}, [], None
        self.hc = hc = _contrasto()
        self.k = dict(_BLU)
        if hc is not None:
            f, t = hc.get('window_bg', '#000000'), hc.get('window_text', '#ffffff')
            b = hc.get('button_text', t)
            self.k = dict(fondo=f, carta=f, linea=t, testo=t, spento=t, binario=f, tit=b, oro=b, verde=b)
        w = self.win = tk.Toplevel(parent)
        w.withdraw()
        w.title(_lingua('Impostazioni Overlay', 'Overlay settings'))
        try:
            if os.path.exists('img/icona.ico'):
                w.iconbitmap('img/icona.ico')
        except Exception:
            pass
        w.configure(bg=self.k['fondo'])
        w.resizable(False, False)
        self.cv = tk.Canvas(w, width=self.x(_LARGO), height=self.x(_ALTO), bg=self.k['fondo'], highlightthickness=0, bd=0)
        self.cv.pack()
        com = dict(bg=self.k['binario'], fg=self.k['testo'], insertbackground=self.k['testo'], relief='flat', bd=0, highlightthickness=0,
                   selectbackground='#1f6fe0' if hc is None else hc.get('highlight_bg', '#1aebff'),
                   selectforeground='#ffffff' if hc is None else hc.get('highlight_text', '#000000'))
        self.testo = tk.Text(self.cv, font=self.car(16), wrap='word', undo=True, **com)
        self.testo.insert('1.0', self.cfg['template'])
        self.campi = {}
        for n, anc in (('row_start', 'center'), ('row_end', 'center'), ('font_size', 'center'), ('speed', 'center'),
                       ('free_text', 'left'), ('color', 'left'), ('background', 'left')):
            e = self.campi[n] = tk.Entry(self.cv, font=self.car(16 if n != 'free_text' else 15), justify=anc, **com)
            e.insert(0, str(self.cfg.get(n, '')))
            if n in ('color', 'background'):
                e.bind('<KeyRelease>', lambda ev: self.disegna())
        self.disegna()
        self.cv.bind('<Motion>', self.muovi)
        self.cv.bind('<Leave>', lambda e: self.passa(None))
        self.cv.bind('<ButtonRelease-1>', self.clic)
        w.bind('<Escape>', lambda e: w.destroy())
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

    def numero(self, x, y, nome, minimo, massimo, passo):
        """Meno, valore, piu'."""
        e = self.campi[nome]

        def cambia(d):
            e.delete(0, 'end')
            e.insert(0, str(max(minimo, min(massimo, self.intero(nome) + d))))
        self.tasto(x, y, 34, 34, nome + '-', '', 'meno', '#38b6ff', lambda: cambia(-passo))
        self.casella(x + 38, y, 62, 34, e, 4)
        self.tasto(x + 104, y, 34, 34, nome + '+', '', 'piu', '#38b6ff', lambda: cambia(passo))

    def colore(self, x, y, w, nome):
        """Un quadretto col colore (apre la tavolozza) e il suo codice."""
        X, c = self.x, _esa(self.campi[nome].get())
        im = _tondo(X(34), X(34), X(7), c or self.k['binario'], self.k['testo'] if self.su != nome else self.k['tit'], X(2))
        if c is None:
            im.alpha_composite(_glifo('tavolozza', X(20), self.k['tit']), (X(7), X(7)))
        self.metti(x, y, im)
        self.zone.append((x, y, x + 34, y + 34, nome, lambda: self.scegli(nome)))
        self.casella(x + 40, y, w - 40, 34, self.campi[nome], 8)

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
        im.alpha_composite(_glifo('aa', X(22), k['oro'] if hc else '#ffffff'), (X(6), X(6)))
        self.metti(14, 10, im)
        self.scritta(60, 18, _lingua('Impostazioni Overlay', 'Overlay settings'), k['testo'], 18)
        self.scritta(60, 39, _lingua('La scritta che scorre sul monitor pubblico', 'The text scrolling on the public monitor'), k['tit'], 13)

        y = 68
        self.scheda(y, 172, 'testo', '#ffb340', _lingua('Testo scorrevole', 'Scrolling text'))
        self.casella(26, y + 38, L - 52, 86, self.testo, 10)
        self.scritta(28, y + 148, _lingua('Aggiungi:', 'Insert:'), k['spento'], 13.5)
        a = 40 + self.misura(_lingua('Aggiungi:', 'Insert:'), 13.5)
        self.tasto(a, y + 132, 128, 32, 'canta', _lingua('Cantante', 'Singer'), 'voce', '#ff66cc', lambda: self.aggiungi('[CANTANTE]'))
        self.tasto(a + 136, y + 132, 112, 32, 'brano', _lingua('Brano', 'Song'), 'note', '#35e07a', lambda: self.aggiungi('[BRANO]'))

        y += 180
        self.scheda(y, 54, 'righe', '#38b6ff', _lingua('Righe da mostrare', 'Rows to show'))
        self.scritta(268, y + 27, _lingua('Da', 'From'), k['testo'], 15, 'e')
        self.numero(276, y + 10, 'row_start', 1, 99, 1)
        self.scritta(446, y + 27, _lingua('A', 'To'), k['testo'], 15, 'e')
        self.numero(454, y + 10, 'row_end', 1, 99, 1)

        y += 62
        self.scheda(y, 96, 'fine', '#c99bff', _lingua('Testo libero finale', 'Closing text'))
        self.casella(26, y + 36, L - 52, 34, self.campi['free_text'], 10)
        self.scritta(28, y + 82, _lingua('Appare sempre alla fine, dopo tutte le righe della coda', 'Always shown last, after all the rows in the queue'), k['spento'], 12.5)

        y += 104
        self.scheda(y, 134, 'tavolozza', '#3dff7c', _lingua('Grafica', 'Look'))
        self.scritta(30, y + 55, _lingua('Grandezza', 'Size'), k['testo'], 15)
        self.numero(132, y + 38, 'font_size', 10, 300, 5)
        self.scritta(30, y + 99, _lingua('Velocit\xe0', 'Speed'), k['testo'], 15)
        self.numero(132, y + 82, 'speed', 0, 50, 1)
        self.scritta(30, y + 121, _lingua('0 = fermo', '0 = still'), k['spento'], 12)
        self.scritta(288, y + 55, _lingua('Testo', 'Text'), k['testo'], 15)
        self.colore(346, y + 38, 246, 'color')
        self.scritta(288, y + 99, _lingua('Sfondo', 'Back'), k['testo'], 15)
        self.colore(346, y + 82, 150, 'background')
        vuoto = self.trasparente()
        self.tasto(502, y + 82, 90, 34, 'vuoto', _lingua('Nessuno', 'None'), 'via', '#8f9bd0', self.senza, vuoto, 12)

        y += 144
        self.tasto(L - 156, y + 2, 142, 40, 'applica', _lingua('Applica', 'Apply'), 'ok', '#35e07a', self.applica, hc, 16)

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

    def intero(self, nome):
        try:
            return int(float(self.campi[nome].get().replace(',', '.')))
        except ValueError:
            return int(_PREDEF[nome])

    def aggiungi(self, s):
        if self.testo.tag_ranges('sel'):
            self.testo.delete('sel.first', 'sel.last')
        self.testo.insert('insert', s)
        self.testo.see('insert')
        self.testo.focus_set()

    def scrivi(self, nome, v):
        e = self.campi[nome]
        e.delete(0, 'end')
        e.insert(0, v)

    def trasparente(self):
        b = self.campi['background'].get().strip().lower()
        return b in ('trasparente', 'transparent', 'none') or (_esa(b) is not None and b[7:] == '00')

    def senza(self):
        """Sfondo si'/no: tornando indietro riprende il colore di prima."""
        if self.trasparente():
            b = self.campi['background'].get().strip()
            self.scrivi('background', getattr(self, 'prima', None) or _esa(b) or '#000000')
        else:
            self.prima = self.campi['background'].get().strip()
            self.scrivi('background', 'trasparente')

    def scegli(self, nome):
        from tkinter import colorchooser
        ora = self.campi[nome].get().strip()
        c = colorchooser.askcolor(color=_esa(ora) or '#FFFFFF', parent=self.win, title=_lingua('Scegli colore', 'Choose a colour'))
        if c and c[1]:
            coda = ora[7:] if _esa(ora) and len(ora) == 9 and ora[7:] != '00' else ''
            self.scrivi(nome, c[1].upper() + coda)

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

    def applica(self):
        import json
        from tkinter import messagebox
        import moduli.overlay_testo as ot
        from moduli.database import Database
        c = dict(self.cfg, enabled=True, template=self.testo.get('1.0', 'end-1c'), free_text=self.campi['free_text'].get().strip(),
                 color=self.campi['color'].get().strip(), background=self.campi['background'].get().strip())
        for n, minimo in (('row_start', 1), ('row_end', 1), ('font_size', 10), ('speed', 0)):
            c[n] = max(minimo, self.intero(n))
        c['row_end'] = max(c['row_end'], c['row_start'])
        if _esa(c['color']) is None:
            messagebox.showwarning(_lingua('Attenzione', 'Warning'), _lingua('Il colore del testo non \xe8 scritto bene.\n\nEsempio: #FFFFFF', 'The text colour is not valid.\n\nExample: #FFFFFF'), parent=self.win)
            return
        if _esa(c['background']) is None and not self.trasparente():
            messagebox.showwarning(_lingua('Attenzione', 'Warning'), _lingua('Il colore dello sfondo non \xe8 scritto bene.\n\nEsempio: #000000', 'The background colour is not valid.\n\nExample: #000000'), parent=self.win)
            return
        try:
            Database.set_config('overlay_config', json.dumps(c))
        except Exception as e:
            print('[359] %s' % e)
        pub = getattr(self.system, 'monitor_pubblico', None)
        s = self.system
        s._overlay_testo_config = c
        s._overlay_libreria = self.libreria
        if pub and pub.visible:
            pub.show_text_overlay(testo=ot._build_overlay_text(c, self.libreria), font_size=c['font_size'], speed=c['speed'],
                                  color=c['color'], background=c['background'])
        elif pub:
            # monitor chiuso: la scritta parte appena lo si apre
            ot._overlay_last_text = ''

            fatto = [1]

            def aperto(e):
                if e.widget is pub.window and fatto:
                    fatto.clear()
                    pub.window.after(600, lambda: ot.aggiorna_overlay_testo(s))
            pub.window.bind('<Map>', aperto, add='+')
        ot._avvia_refresh_overlay(self.parent, self.system)
        self.win.destroy()


def open_overlay_config(parent, system, libreria):
    f = _APERTA['win']
    try:
        if f is not None and f.win.winfo_exists():
            f.win.deiconify()
            f.win.lift()
            f.win.focus_force()
            return
    except Exception:
        pass
    _APERTA['win'] = _Finestra(parent, system, libreria)


class _Porta(object):
    """KaraDom gia' aperto tiene la funzione vecchia: crede che la finestra ci sia e la porta davanti, e qui si apre la nuova."""

    def winfo_exists(self):
        return True

    def focus_force(self):
        pass

    def lift(self):
        import gc
        import tkinter as tk
        import moduli.libreria as ml
        import moduli.system as ms
        s = l = None
        for o in gc.get_objects():
            if type(o) is ms.KaraokeMonitorSystem:
                s = o
            elif type(o) is ml.LibreriaSlider:
                l = o
        open_overlay_config(tk._default_root, s, l)


def apply():
    if _spenta() or not _versione_5312():
        return False
    import moduli.overlay_testo as ot
    if getattr(ot, '_ver359', None) == _VER:
        return True
    ot.open_overlay_config, ot._overlay_text_window, ot._ver359 = open_overlay_config, _Porta(), _VER
    print('[359] impostazioni overlay')
    return True


def revert():
    pass


_GLIFI = {
    'aa': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAAAwCAAAAACX92M3AAAEmklEQVR42qWWW4jVVRTGv32ZmdJkpqRJrabpYuFkhSSlpOAkYgRlWkRToJZgIjSBPiTSTJenIBiyBx+MwAgJKswwvCRRA1laoKEYjko1auqYUyPjhePee3097H0u/3MZwVlv/8M+a3977W/99gIqQuOx3bl/14/VCqMKre8bopCfQY8ukcFG5iiOM2FGJUjdcTEI6eWr0SUy6KEjSXFT1SgyKdX8nwhJOm4cjSSL7iiIIpfvUvraBTWejoJIx3XXLsnidfqYhyLnJyh1rYKu/0NCSkTHd2BrL1Uj7GKxNAoKQlJkoKnqYmVsLJ62pnoyZQ9K/mQkPVdVk2QAQN3Q1FhX+AIyCU1YuDkYQPSWh1qhIOp422WwbDNQz547veWmBhk68evO3qCUVLr6Z/GkBNfcRUfSc1m5JA0s2V8Uzf2LUXG3BnMZSDp+jpZhETLI73XZKmlM3EGK80FEgneB3NlSnknjW3qSITyssD5Jei4jSavbjtCFEkXB8eT0bCajHpFA0nM7rJqcEyG97M24W2Mrc8yG4+DUDHIMvqQjGTgHxmBT+phXsp1GqwtCkt4FCc6nTEfG6VLVbU5Iev4IDaOm+Sjvu5LdNKZIdFhejpDkFb6fEfRxKstTMIDBN7FgMqMoSamGw8x5R257bf6MOcu3koGkhOHWUqBdilX5zSgABrMZJZUCzuDxyyQHn07f7f1pUVcF0Dxfivek0UtfATiNaRt2rrsbxlprrcW956JNfioHWpCjDdE5Bk/SVwIuFqw+/qLHoIuOFJ4rB5rnyrxxtN4nvhJw2pgGABgTe20WA0n6MqAF+Xtc3soWHUlSFnAGmPDyp/tODv5zdNd7s2amGywDmuPagpOVqu+TUAE4g1s/GCza8XiyeRZowqFbrDUp6vXKlL0EcAYdZ0jvQhAJ3hUMlQWaY3e2/Y4yZAFn8BZZ/Hv0EUnGnYJdTQAwVw49WkIX43vvIaBC8ys91kdidb8dlEX5LRbkLkzIF1aLIH+NUSotjHLE+UKvFY+WgJbejtIoMHcZLKDUjafi21BcXZooD7TakQBn8UZ8PT3Prnt25pwV24pnKAXaCBEBp8whCSQDv5gYizL/NIvXnwda2akyx/OyV2mNKT6C5mvAGmOsxQNDRUPmgVYrhAlwDXiGsWfuzPuqHu+m/1poaVtAC4BhWLHKW9cEAMSaXYLxIEB9+E+VeivoXV06WVHJaustIHrJdhMqBy9ueiIYGGmfsecqE1prHmg1VhQBhwW1jwZbANqLqFNVwuCHBLgH1f0jFFs1D0V+9NVXn4cN5qdn8xPUV1z/qeL1v5kELa81wmj9SwLcZKzNGPLVUkM2noyC+sfWGncsFiU0fIjxtVtkTSrlqhFmqjjsiJxvwaKaTXtChBQ501h7/rJYnCR1KXTTV+1LUOKS2oKg1HXHJJAufISGcrD5xB/00dHLhZtHGjstVjJH5tiJOoOOATLE2TD4WCfPfsy7SJKdIw7CSo89QAoPNikFg0k9A0VF328ghfI80L777IGlVxmoNVq2XLi09Xbo+BxNWrH52AVxA3t62oHOftf3Av4HMZBTJxiBIhcAAAAASUVORK5CYII=',
    'testo': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABCCAAAAADRHc/9AAABdElEQVR42u2YsUoDQRCG/73dw0psbHwCFQuDCLG3sQxYKoiNz2GewNpKkVgY8REULCwCNtr4CBJiCGeERG93xkoJ3l5wb9dGdsqD/W5nZv9/2IVErd0l9gjqtmuQQCNj78gaEKudGS0FfIKNeq/L4xWj/DgQiUkXxGAOnhwAjEyQPwYAWDDCRIIIiqD/CFIl302JlBmyxAK4RINT5OmwI0quWkMu/kOI2d1tspfD5pyaW+XFOGdtW2NNjUX9XhkrRur1jnVLwbr2t6lVKXaw9pd5dqgDGSUSJRIlElgicdJGUARNdSMVBoMszI5I3No92/UGmY43lNUfXW+Qo50HC8jI8cjFprh/d/Qoiyu0ujkYOCX3liOhn1OENJ+mrrWWSWEcGeImRCLcojjXNH/so+IrwCQn594mqh5RmuQ8LVfmoE/0zbmer87BBedf7TpJy6bfb2JpyDkxaeZDCC/lbb0wM/PrHvwebSQWz55N73INfo7yCRf7KHHaeHl8AAAAAElFTkSuQmCC',
    'voce': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABICAAAAABwhuybAAAENElEQVR42p2YXWhcRRTHz5k7+WgbSBPjB60Rv1qCIlhQsJX69eCLoqC+WZUKQmkoCtqCNfjetCgK9kGLphbELxQsGNASqW1IqyJUSPChqA82fpEsbdrudmfm/H3Yze69uzP3zmae7/3f3//MnDPnXKaIpdgR3b71ntvWDfRSZXF+dubEr0RahDpbCdHwK9NlpNbF46PXEiXciQwT3fTOeQDOOgEAcdYB+O+NG4lUJzpqTwkwNZHlJdYCpdd7KYnW4f5JwGRU6loG+Plu0tHx2YIrHpm6VHl7NJPqmYBBYFlgbwwTJ0xM9GFYSSxejXPHxCpXyeC5IndMfVuYVIGSs5VN+aeAk+QYvujmIiWLX3pyT2ZCu1HB0WIlg7E8c4qHl5xU8VVXkZK4petZ5QAdhAGqEUwGb4Z3TtH6JREApphJpDQUBNK0p/5eBJPBzpwc+0ns8mNFTFZOhJ1tbL4TwVTeEHS2HTaFXsDk8EJQ6GD6lSImi/eD1qZSRIVMDqeDZXEOLv1oPpPgXEhozTlIyxbnMl0KCa1daBEqYHIhoYHFVqF8pqDQVaU2oVymkDXu+iMb7HwmwZ+h3b9lUTx3R4jJ4VSgOOoZD1CYyeJQ4FzvzxzHQiaH5/017ZG8wtrOJLh8s7fIrvtHXEjIx2RlyhcgTd+EjAWYjDf5Ne0NG/MyOVkY9AVoqzOSK9TKZDDeXvyVGvgdDgUrzVR1rnRd23XEmj7LDZCHqYKX2y9ITTvTAZIIpgkc04rbAnRnxUrzcoCVIiaizb3EbamxerYZIBcXp1q/2mrsUNOYwdH773jpkuQxdRMTt7ciCT3d1KniMBHRizmhr+LLVYp9tWPDhUYTbDBBSmu9UcIRlyu419PQcNJ1qvF5gwlSTJo2B0MlBvi230Ok6UDDmMEHpJhY0dd+a2It8O9u3R5nSujRRl/uGjpHMkDiREScNRbA3/vWe/YrUzssjjd0sgW12TRM7bg6O9TUk42VPXyNawTuACnLLEe22VQyWn1xoR+olP6a+2HmN6JEnK92jDU/7vCQ6tEtPM7h5MiqwYG1a7iWlOwvrve5VGrgEyLilvKO8a7lMGgd6D1ZDWauMcFHDz/5fVrHYP4xYsXMzDk9tabPs7ss2dg6weQw6cJ5UdNoa3G1zqYbNvcaRYxTCW2qhMsFxOLsA6RUxCy1ejYnMx3w8VDUJJWpHZ5aUR6lqClR07bcue7MXbFT+a0XnIQnzXf7Ysff7ulggAxKz1D08LsrpOMcTo508LNhLtAvWGB/V/RUT0QmVP7mH+/ojwVVvLYEkzdE5ER6/Si+ptONxUe5vp5oO0VicPbBmJxoWeOotubEp0OdRLmRsm9lmAzKuzq2VcvZtFJHOeFVkuXD817fCmw1lN6GdYBYnH92RbaaSvtqzr4bWaGtRvGnp6YvV8/soBXbov8BA9kat3QXIhEAAAAASUVORK5CYII=',
    'note': 'iVBORw0KGgoAAAANSUhEUgAAAEMAAABICAAAAACIZhdsAAAD5ElEQVR42s2XT2hcVRTGv3PvyzQBIaFB/APF5m9NlEqwSZoQR9GNIEjBnbiJoIsi6q4guHBRkAriyrUrCVSLCBbJRk2TDjQjqG1SC1prJGhtRGjSNJl37/lcvEwSM/dN3ptx4V0Nb973O+fcd8655wL5l5jIAkB09OSny5XzD0pevRh6AFHf6BMj/QWAMi0N6FsGjhdHegWA0ogayavvHyuO9gkATyMCAJQc+gMDx4vHegWAw5Y++T+jvvDwWHGkF7vtZ2JU9a2DYxPDPaixvx9jx//x4nA3AHiISXk39NAk+rZHxiaOdafbr8cwCrQOjhdHHgIAJ2n26zCEjz4z8XhXNn14Gbwek2TsPLMtqQ2k6ycTmzz2o9rgDhvfktPzmqUUNMuAoHlG3hU1oVXCNsNQ0pom/Kjql0vygpr8DCUjA2C5PDN39faJ3Iyq/aXybOnKGiC2PVcsVfu/lWfmFtYBWKGJfWZGVX+jPFtauJPo1e/kUZRR/+v8zMWFDQBWlD5zfpCKyAC4Xp4tLa7v2M+cY56RGOCXSzMXr26G7e/LsMDP5QulxY36+joMymdfln6s7K9PZ1Bw8vdM+rp12xFF4p2ymdrPqP+v+sf/hRE1MkolhaINM8T46ue2tjGGUS/Do/2d/ONy6Vpjfljf8uorjyW/3YUzmlYnT9Ir2R/a7ghD86TGcRzHjuQSSTKXH9Y9N3WPMyYRUc2h3LFY/9S5gt9WiN0aCXPkh+H9UwVva0/VHAzRM/c521SeGj/4okb75LqISN2qeMlq3Vw3RhWAMZLWdDyeTpkqoi0bqmhpk7sVhQmHJ2zvTok8Sj4ajj4/0d1h/r7+zRffr6UwDrbX++4YOOuqQ577+DXVQJ4a9HpqaCz0ACwmV8nYeVXvYjJ5s5ZxaD3MWAUsTpHx9hN1yYt7GYLWJQYmVuU1Y/3ku25X2YgNbz7txhUydCBfMnrkw2y3KcHnErxgfAKc2xXIrlVT+4KDt3zNhni9XMBQHNyoQP+I8AYre1+LeQJ4jy4jQ6yZ3gvZ5EewmKfPyIBI53es7HJbK5w+YAQrzBoLYHDvV2Sc7Ir6mDzbBgHilEtJsJ8aRO+skvTOKclbbyZtKMhQup5ggRmg5/QPmyR5Z/6tByACQFY6A1cNyu2+P4XhIwrSdbiDf91YAmzSKIJ76rloU3vRdk5HW8bN1wgnsE/r+OrE2CiyBq6qDOaY57OwOU6NQK47fmvzDBVy5K7fsyMas5jLDYtJ/jscrfDtXIiaHkSn/CAnArB4eY10Xkn1jvSnYPNeLWExMLWx7cb5kYaGNAsMnZ67GbuV8vvjyB3IP02IfheHE8yXAAAAAElFTkSuQmCC',
    'righe': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABICAAAAABwhuybAAADs0lEQVR42uVYz2tUVxT+zj3vJZnRxgZto9CAThfWhYu66lIQCkHQhVQoZKSVinYr0oW6KFjFRf+AtouKCw3tohRBN90UWnFTWkJ0IRiN1qLSVltIJsl795zTRWbmvZkkL/Pem0XBs5lf933ce75zvvPNhcPwubuRlYjo7rlhOKA2ZaVjqgZsumORloPRyO5s4rOH4pBQKojjrZ7u7YBD2VA8oChEPyIm6/7KUOik3cdSIRIrABR0whijgWrZHak4vn38rZ2fxFpgT0k1eLPpo4MAcMp87mJC6v300UGAiXm0YVoUSHXh2ADABBBG/k6ANCtWAfJ2Eo4JAAgjz1tAmn1Gn0A1WTNuXGETdJcV8cIirZF5sqHKavQTiNh3ESGnv51bk0HaePgCE3Wy5u0EAHCQPpq3U+twnvCbJLtx8o2xE7e2gNpAavOjzLR2MI/Ot7KZpn9+zhZfLQqUVLZJdYPMpRuWpFoXySBNpF4VWpFsNuPOHnZ6AeskW12bwzRL9OLNFwQbmRmx1tby0796J2qlkvGzOOoRiDhTB7jnHaFnuXToU7w8QNbxUnyKYGiAAQxUVkCvS2nHjkiqEyIiE5VWB5lQVqQmYGf9m8mZSbx/PpGrnltk5arUgCyikOnp1pb0PArZvSNVAznXFING7S9oFuVb7lebOhF0NfuyIilRKfrV8eyt+6i9swPqlhXy86yHBfWq8EogdU/PfDMPYMPh89vUFVZIddMHZsEEE2y/tru5pFf6kVLyZ2NY9qUUYuyJSK6RnQB5O4YQQBAACHGkSWxeE2FqTzYmXJEbnDXJY2tc4nBn5mBgfHicCUZLP2dVUAb9DrWhxQFamvga+DLwhIcF9Yhk20VES7suxohgBTQp1WZ287Ov/jG77hzAuGxxUQ8pZmby+2twIApn8iU7XdlOzMD1P1nA/r3acvH3qpBdMhLbaQSAo9f/0HwF2Vn/wjf2swAsN8ab3VjIRKh7/AEZEPiz4z4orpDqZS8YYOxTrwU9ZDpB2Pwwikp4SG/XwQC54V9ahZUDiD9tJ4gfjy/A4HT7Kz/89O9OGMngs5uWWcwf7xfXJWxm8u6PLO1F9Uvk8iS7DST83aHAN20aCPH3B4WL0G+YClpz2gNh8OtBK+QhCXt8GFr7k98DyuMhU5rt6+k1dZ+rZ1MtYoRrv7Vx3j4AyzUkqchf83UnbdrucN4LEvvfmdG4Pzixe6RaHkb1kZt0Uh5I3GTfrsb6dlnH7vlV3TrMZfI888VHT91/M18Z6QuNKwMAAAAASUVORK5CYII=',
    'fine': 'iVBORw0KGgoAAAANSUhEUgAAAEUAAABICAAAAACFeGcrAAAFBklEQVR42t2XS2xVVRSG/7X3prZUKMXyhlSCvDWNPEUjRgigURhoRTQxOJAEDSZGY4wkJEYT4sgBCYYYjNE4UBuJ4MBHEBsGUFAgURAKkvBQQottsTQUevZev4Nzeh/tvb33tsQY9+AO7r3nO2uv9e9/rS0AALEemLDk/ntrx1Si+68LvxxuOgMYUaL4ZYGKdV+1MmNd2//GLABWSoC4jc0k1QclSQ0+kOz5eo0FXHEcI1h6mPReM2NRH5E89mI1YM3Az1sBLOQdZRSYvQKpPpAX35o8IEcEgAHGfkf17LeCVzJ4su296YC1eTNat0iAGScZ9WfcPE8yCqRGZNcH9wCSK9EOo3aRh2ajiT39GMq28as+7SR9wun54mEAtg/IGNT9yuB5BAzMQWmvAmq3nEs4nuSBDTUAXAok1gIbOxmRgSBzUkZbB1S9fLKXo2TLzhUVAIxz1joLYOG3TGLIR6mGiAMqNhyPcxx//L599ZgklmHLPgvsVYfk0jilY1qHEGI9ytdtmg+qBRiMAdqONJ3uKJtS98AsIKQqlz+WePeAeaKRjF8bMnSlGTItQIk5WL5be9WtPvLeR9kyLUhJjuSinR0kPXOvYijxEZj40vfXOCQKYCyAKc93U4dCAcRZ2LbcFFe0C9GLqc5jNqYES4QG3AJKfqe6JZSsvDD2fCmZnaYwGJM6F2otWTqFah2unDrXesOMnFB71/B2FadafAHJWNqtO1aO7v1y3GNvLpREahmKQXX7wKpr2TwOgFjnnLOCssCjW2b3aWsFKOHGjomZtipS00ry5u7HDWCLpHjuz+6Bgup2+ojkT8+59L7yU+KaRsb5viUxjkEXfHKoXoM1RalOcpZDrNEwr2Hvg0FNnq6WDBUF3mKs6vL9ny/QIDnaPoOR4k6AMYFrDzUso6fNBqkX23weTPTiuS+b1jeNnuTBjROAyraoxwfVEHyk5NV3R3xDn6pRAUrs9x0NT8/qyvjy9Nu1QCN90S4lFspR9fV/1t89b2pNpfR0XPy58WAPhnntf6YHLiaDjNj3LTCsTEI3ADgNRGkUQKz4kVcRogiAFapP5cGV5CMSvFAAMOR3qSJd4F9wTBEDEhARNYOkGOOZPkzXB0UxNlLMnTd30qgy7bpy4cSlwVBEdeYza+rS+/AGUjKlZ87mJ8uBQAgAQlzpsRgsPlIOb8SCpIgAlJIpgioE4xDoJJaUDKpGhEUwFmht6R4+bowDAkwx4YhkZhcKi4NfNp7phFTNfGjF4hGANwUjslHUp6vtWZoAAWDS+j1dyY0i/3BkHGpOaSAVye/NqwFxRgQi1hkAU1871jugpil3SKpnGQs8cjY2s7ir+Z1V2e1UrAHMo7uiTI6yrQIuXhbAtA/JQIbQGTvmgcwWmI4XqNvRRUYJR7Vzcepv9r73O6mBDIGvC4Fgf1gpOYYtMVRM37S+CqnShzMnmi/9HSrGz1g4J57gveMr23K6d/aAWrv1Eun7D8xRfJn7YxVsAUrMqXn1t+QpDT5KT/DBkw0T4VCQEnNuW7tXyRAFzbjkKnn8qTijhSmID+f8bReTp6Moigt3+IXyROLFUJK758jV24929sbS2bR1CXpLG9fox2VGC9/eA4Dxd04ee7u90XL+7GUANpkZijcShRjxly+nw2NqFi/FjhgASUyQSj/4fsTwX78H/P8oTiFkD2RomI+p5LOwQ6NUfnS9bfNQN/YP37ttAvv8OPkAAAAASUVORK5CYII=',
    'tavolozza': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABFCAAAAADMGP9FAAAFAUlEQVR42q1YXYhVVRT+1t77znBhGH8SdYxAJTRGm0mRMg2itITRlFASH0JMJAhBKGOCHuytF18kFIqIzJzooQcJ09QwJDX7YbR0VLCUSgd10vGqXeeevdfXw3Xm3nPvPTPnyqyH87DP3t9e39rrb29BLREbCIyb/fis6S1jso7Rnf6/Lp4+dXYAsAi1l9QaMwGYtWRx+5T4uL9wdN/3/wJWiRQiFhi34YgnyeBDUFVVDd4Hkrz+2QsAbAocC0za8jfJyCsrJESe5Im1GYgZWZ1sZy/pq1GKoj6Qv60B3LA4Buj4nYwSUO7r5clDc4ZVyqFpx0gw96HuvTOMpRzaTjIEphBP7mtJouew4hYjphONeHFebSSHDaRnaomYW1ILyWFjSlolegPLq5Ec1jPhyDWE2j8CC0srkSw6NAHHD32qkfTu0/GzM3jsloaEbfPd3Xkm/ex9BKbcn7OnkjblzunA9J0JSJ7HM1bKDLQ94dw9dwMiwO6EjSJuLZGzWJzgzqr5qeIAJ1Pzqgn+9Owgkpjs+URiPff1lp5EcmcajQAGsLppRkiKGysCACKJE3zrRrUAYGTijQpH0RK1QisyIhm0FkrUKiaH6xNEADi8HyfmQykDeO43AGD2D87RqJhIyu29BQ4QTOiL2TGQhdK2gQcWNDUtODBoISVZYMxeQXubIXDYFDv6wIPLprV39peQePkySzj9ne3Tlh2MIXm+Bgcx3erLB3cBAOYO2c0rOThDw425AIBd5dbw+gMMMKecmOrVZmSMacTm0tTSBM/NaDQmg+arsVXRTBi8JGUVL8iRnI1UI7NXhw5chmLA6l4TqUY2dyS2ynXAYFG8SN42AgDMK6rKIKF5Fn34drzKvgjT0lYevgZtCgEsZzitqsKibgYtINCKVXPHoyPuX4ErYZ0FDteKGs/DgHUWK+MBo1yEd+MLVHOrBWjpqh1agV0tgKzOxUPYs1O61sTjjIKTPc0Lx2nt+qfm5tFc6xNgjHewX8iPT1UsIQ2AxCgOFoCKVMD/5CZVdjYiqmISq6il0piq5miyG1OjAzAjtT3VMlYGGjAaUpBgRgWIowMDqCmMDlBk7oCjQAx3zY3qUe99qBeq3/xTqZGKc85qnRpdc+efZ4X5c192j1n6DKUuoAt4PR6dgWdnAsCbDHW1Sm9jXjz4w702NDjn8Ek93ZuGhcj+Ub635yE4ANY8SU2NE3i+weSPU8vJXjIAQL3qJbVfKL4tGHxdnhIED2sxKT9kU5uboh8CGNtXRkL17qNosC6DD9LbqMBtsHDYUV5pA3+eAgDr0ne4BR7LGhGjs7tNGTs1vZ92j122nEjFjCrm2Io+IWDxVYxFqNG6FO9FUZX4QHJ7tliarLT7eG2JfORrHHFNubZ7AWCKV1EbPl4f7Ij5hgdO9Fc4BHN/nukr3UyNmXR9JNMGnpmfUAxMedv/6gi3oqAXJ8PVECsVF4iu4ZE8VyFNkRDTfG44/1NezkoqbzBovTlM3vA8NqJXFU2ltmdVQYbJiv+lBEJw370SjCYmwL60QPBuz8t545OmnUb6zOuw8ErC2QXOT/WKMYQ07WjNa63XX2w9pQAWDVtrvR8U2FGPQkWDLequghrgR3XiAGLR+FZv8V4z9ELDbzL1MRt89Zn43hWSPiipIZCfN0IeoB8QC4x/48SQRufW4oFwAIgD5Lltv94M9y7tWdcEkwrnf2jySj5qXECRAAAAAElFTkSuQmCC',
    'meno': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAAAJCAAAAAC0gjVSAAAAVklEQVR42q3SQQ3AMAxDUSe9TwqBYRqzESiCjUi5dGoBtIoHIvkA3sUGrHZnKO/VAGtMqFm5r1UQbZ2HfCYShsgpHmcAgDqcCYwPfXXHoa1P2mrI+tEPbXAi5vR4zAQAAAAASUVORK5CYII=',
    'piu': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABICAAAAABwhuybAAABM0lEQVR42u2YPU4DMRCF33iniUgK9jCBCiVKkeRAnIIzUaUhFHCAtKk3RYqVyNiPIpjOXoG3AMmvGsnezz8z3hkNkJfDYtf3uwUcitRg05Nkv0FTwhGZHnkhLzxORYo2tKSRpHE5sKX80QUtrxZbSAEI4NfnwkGvjKQKqqAKqqAKqqDfSwFxkh79XsipppNfIBSN98kZhnM0z2a53O7V+cm8leT4/TVTC1Y3TWpBdq+9A7YHFuuwhTw8a8jkdYmXlJ9kK9nPTYtdZrqXD5URnE8bLyDfxcopJm+jXfZ47ndhcnebCcjH4AAE9/SSDsjTvncYKFbXsapdD5S/Cp97tDaL5kzV0o/WQwH6jDtCtILB6q+2giqogiqogv45KHZpKEUgoottnw7EH2iNjdas+0H78BMYZwmFL/Vx3gAAAABJRU5ErkJggg==',
    'ok': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABICAAAAABwhuybAAAEM0lEQVR42q2Y3W8UVRjGn3PObIWyQJa4TTFRDFYlUUqXRoMhRjFYNHBBTOAGeiN+JoYmRGzChbcm6D2GkOh/4JVCYhMSvDGaFISS9EuikOK2tKxKoWTnnPfxotO6nY+dmS3vxV7M7Pzmfc5557wfCnGmjAiwqbuy/dnO0ro21O/XqhPXLl+9C2jtGPtI3DXtgOffenPn5tCNv4Z/vDAGGIlFRb0Biv1DdZK01omQpIizliTrQ/1FwKh0jgHKp26Q9K0wZGJ9kpOflQCT7s7ak1OkjVKWWJb84xMvxSkNHBghfccm5nzyl9cAnczxsOEs6QtTTHzyy8eS5XnovU7nmMGc48/PwUviHJ6nz4zmc7YvnuRhgLTMbJa2P47kYZBOmMOc8P0oycNx2lwcUhyPhkkGh3JzSHF278q90+hZyLZdYXVzzzTGk9LF0Tzr3Ljiv7Y1xLjBuez7Ho6Cr/4XZ7CvVQ7Fyu4lktJrxsW1CKLllYJWwc5/2rJDJC0/XowBpUozrTtEOpnaoBQ0DD8qO42WTbsnPqABlFp3czUOkU7+bFdKGx58UvI4xPDJr+WpgzTQuCg21/cVCV0rF6GBrnqOb8yRt2sMPyD1LmjsL7jMspyuvrNt2xdKQpcL+wH8kP0rs7z9AgB8F3rE8ntg0zQlO+dFFFSb924ogIXVkrejAyqjLlPtG/F80G6N5P2OHl2By8qZ7hvxLIy/9UOGMpFTFd2N7JxrnoVxWy48zoiI7fiJLtv6THfDAwy2jEd3x/ESfs+01pYzPQFnIuaoEE5iNg4kEuFUljkx0SKcxcPY969MKZZ3Ksm6SJILcHH8+r9scNTyzs4muhZXKQbk+HXX5mP/LG+C5WxvM10B6GFU13kAeOXvgNTAGU/+mhaii+3zPdOmCti96JPj3EtpuiicjW6/z89RADy8eo9uJSfRH+FkNCBFpjphAA+vz7POuy+n66LjJXwbue84XF4kvXGPc7tSdZG0/AYnoi+yy6S+sV3pukhansCe2IR+uQwDaLRDp+oiSdkTf7D5gU864Ew0T8XCainhqF0iqQy6gqMWA7FvW1KXRRd9DiAxHfkcLqOgC6m6gnSUnCB9DncAeDrVnyBBejiS8E/L8aOVY7fSs5XlEXjNigjX8Nu0iLjZrpSmuX8mnDmXqwMHl15giDrzwPBRFFozJaWgQVM7neBSJhN1uma4+mLUydiaoBhdVXlMn/saC+1VFOznGroRpYujdK3VxqNFrR5BU+Me9KxskltssywPhVvklho/y+NxLeRgTpJYDsY3tXmbYw4ktdn52vX5w8mNf54BwvXeJA7gYWPmkcbZjcmcHEOWkQNNhyxZxz5TJ9emz6LSB1E3TpXTB1HBaGx9s9HY+tjRWPKw7u29McO6ofNJwzrVbHy4o6e7q7NULMCfr1Unr175rcn48D/grQ4KoNwoUwAAAABJRU5ErkJggg==',
    'via': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABICAAAAABwhuybAAAD4UlEQVR42q1Yz28VVRT+7r3zkB8PyCNpgia6sepKrHQDmCAkKJqwYAMb7FKjiaEJEZuwrwUKIS2LJwSrK+Af8EdiExLdGE0UEZKilShJYyXVbgqYd+89n4s3TV/nzsybeZ2zmtw773vnnnPuN+d8CmmmjAiwbcfLLz63vbFpHVoPF+d/++WnW/8CWnum/iRtTXvghTde2/lkYuOvH7/+6i5gJBUq9AaoD023SNI5L0KSIt45kmxND9UBo7rjGKDv1D2S1gkTJs6SnP2wAZju7mw4OUe6EGUZy5F/vB91cUoDh26T1jPHvCW/fxXQ2TgRtlwmrbCLiSXHn8g+XoTBO/SeBcx7fvc8oiyco0u0LGiWC6+nI0UYJh0Lm6MbSkOKMEIvLGFe+HaIFOE4XSkcUjzfSiIZHCmNQ4p3B1bnTmPgcbF0JU/3z7Od9aR0faZMnDsj/sO6jho3uFI878kqOLdyOIODveJQnLyyjKT0+l/F9whEx5s1reLMf9CzQyQd32vXgFKNB707RHqZ26IUNAzf7fMBJXiKD8vfC4NV7Z96hwZQatP90CEhyWDVZ7j050altOHhpyXpkKhLu/dd04l/9/ravt2XIEmX5JnDNNC4IS6IXxMARldxnFiOAsDHQek6uQEN9LdCkudOUzMRxjqzaTmGyNTMIMP3W/0AhsPce+7RBirC6ZU9y9OIFIzeE4bKchjAF+Etc7yOSEEZjC8jWY7DKKgI19Pe/xzY9nfoKj1HY6TzbSTL8zHOaEruhPMN7M8o149ipAu0pOWFGGcsnSVkP06k71ieiZEm2GpxIsY5k36ZHE/gswwiWg6KwUXyYvw4nnEpHT/Ftxn12mYaBWUwNRU/nMu63J7f4HdKJme1A6MAtRKudFbiLBYygWjboWlDGUxkk41wAf/l8ugklGpzDSZzSesxfD4jf1LTAKBrU/nk5zWqssqOVlmwK0t/ZQVZ6IpMFrgilV3aLBoZK0sjlRFbZVRbHflX9Tmq7AMZ4Vh4aM/mrr1Xk+uOV/fuaoYnczyGqJIm4v5GpTTNw6aSYNzylJBidFpbA1HNR4ZVNFoPGkpBg2bxbOhScRN1dtFw7c2ol7vr42Z0Te0xLQ92NtpraNivdEwjStdn6HvrjWfqWlUw1PhHA6uH5B7HLMcjyRG5p8HP8XjaCDlSEkkcR9KH2rLDMYezxuxy4/rS0ezBv4yAcGcwCweIsLWwpHF5azZOCZHl9qFckaWo7DN3ckN3Laq7EHXvVF93ISqWxjbnSWObU6WxbLHuzQMpYt30l1lincqTD18a2NG/vVGvwS4tzs/euvlzjnz4P2aTSU4Rfi38AAAAAElFTkSuQmCC',
}


try:
    apply()
except Exception as _e:
    print('patch 359: %s' % _e)
