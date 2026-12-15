# 341 - maschera Opzioni moderna

import sys

_VER = 3
A_CALDO = True

FONDO = '#14171d'
LATO = '#1a1e26'
CARTA = '#1e232c'
BORDO = '#2c333f'
TESTO = '#eef1f6'
TENUE = '#9aa4b2'
ACCENTO = '#3d8bfd'
CHIARO = '#8fb8ff'
SOPRA = '#262d3a'
SCELTA = '#2c3648'
CAMPO = '#0f1217'

_TASTI = (('#3d8bfd', '#ffffff'), ('#1faa6b', '#ffffff'), ('#e5484d', '#ffffff'), ('#f5a524', '#1a1205'),
          ('#8b5cf6', '#ffffff'), ('#394150', '#ffffff'))

_ICONE = ((('generale', 'general'), '\uE774'), (('monitor',), '\uE7F4'), (('sfondo', 'background'), '\uEB9F'),
          (('diretta', 'live'), '\uE93E'), (('audio',), '\uE767'), (('playlist',), '\uE8FD'),
          (('backup', 'database'), '\uE74E'), (('upgrade',), '\uE74A'), (('voto', 'vote'), '\uE734'),
          (('f10', 'export'), '\uE8B5'))


def _chi_si():
    import os
    if (os.environ.get('COMPUTERNAME', '') or '').upper() == 'LAPTOP-G5440392':
        return True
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


def _nome():
    try:
        import moduli.i18n as I
        if str(getattr(I, '_current_language', 'it') or 'it') != 'it':
            return 'Settings'
    except Exception:
        pass
    return 'Impostazioni'


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_341', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _tema():
    try:
        from moduli.theme import Theme
        t = Theme.get()
        if t.high_contrast:
            return t
    except Exception:
        pass
    return None


def _S(n):
    try:
        import moduli.opzioni as O
        return int(O.S(n))
    except Exception:
        return int(n)


def _rgb(w, c):
    try:
        r, g, b = w.winfo_rgb(c)
        return r // 257, g // 257, b // 257
    except Exception:
        return None


def _tinta(rgb):
    import colorsys
    return colorsys.rgb_to_hsv(rgb[0] / 255.0, rgb[1] / 255.0, rgb[2] / 255.0)


def _e_fondo(rgb):
    if rgb is None:
        return False
    h, s, v = _tinta(rgb)
    return v < 0.36


def _pulisci(t):
    t = str(t)
    while t and (ord(t[0]) > 0x2000 or t[0] in ' \t'):
        t = t[1:]
    return t.strip()


class _Caratteri(object):
    def __init__(self, win):
        import tkinter.font as tkfont
        self.tkfont = tkfont
        self.win = win
        fam = tkfont.families(win)
        self.fam = 'Segoe UI' if 'Segoe UI' in fam else None
        self.ico = 'Segoe MDL2 Assets' if 'Segoe MDL2 Assets' in fam else None
        self.ricorda = {}

    def come(self, w):
        if not self.fam:
            return None
        try:
            a = self.tkfont.Font(root=self.win, font=w.cget('font')).actual()
        except Exception:
            return None
        if str(a.get('family', '')).lower() not in ('arial', 'helvetica', 'segoe ui', 'tahoma', 'microsoft sans serif'):
            return None
        k = (a['size'], a['weight'], a['slant'], a['underline'])
        f = self.ricorda.get(k)
        if f is None:
            f = self.tkfont.Font(root=self.win, family=self.fam, size=a['size'], weight=a['weight'],
                                 slant=a['slant'], underline=a['underline'])
            self.ricorda[k] = f
        return f

    def fatto(self, size, weight='normal', family=None):
        k = ('x', size, weight, family)
        f = self.ricorda.get(k)
        if f is None:
            f = self.tkfont.Font(root=self.win, family=family or self.fam or 'Arial', size=size, weight=weight)
            self.ricorda[k] = f
        return f


def _tasto(w, rgb):
    if _tema() is not None:
        w.configure(relief='solid', bd=1, cursor='hand2')
        try:
            if int(str(w.cget('padx'))) < _S(14):
                w.configure(padx=_S(14))
            if int(str(w.cget('pady'))) < _S(6):
                w.configure(pady=_S(6))
        except Exception:
            pass
        return
    h, s, v = _tinta(rgb)
    if s < 0.25:
        if v > 0.85:
            return
        bg, fg = _TASTI[5]
    elif h < 0.04 or h > 0.93:
        bg, fg = _TASTI[2]
    elif h < 0.17:
        bg, fg = _TASTI[3]
    elif h < 0.47:
        bg, fg = _TASTI[1]
    elif h < 0.70:
        bg, fg = _TASTI[0]
    else:
        bg, fg = _TASTI[4]
    r, g, b = _rgb(w, bg)
    su = '#%02x%02x%02x' % (min(255, r + 26), min(255, g + 26), min(255, b + 26))
    w.configure(bg=bg, fg=fg, activebackground=su, activeforeground=fg, relief='flat', bd=0,
                highlightthickness=0, cursor='hand2')
    try:
        if int(str(w.cget('padx'))) < _S(14):
            w.configure(padx=_S(14))
        if int(str(w.cget('pady'))) < _S(6):
            w.configure(pady=_S(6))
    except Exception:
        pass
    if not getattr(w, '_e341', False):
        w._e341 = True
        w.bind('<Enter>', lambda e, w=w, su=su: str(w.cget('state')) != 'disabled' and w.configure(bg=su), add='+')
        w.bind('<Leave>', lambda e, w=w, bg=bg: w.configure(bg=bg), add='+')


def _veste(self, w, car, dentro, livello):
    import tkinter as tk
    T = _tema()
    for c in w.winfo_children():
        try:
            cls = c.winfo_class()
            carta = dentro
            if getattr(c, '_v341', None) != _VER:
                c._v341 = _VER
                if cls in ('Frame', 'Labelframe', 'Label', 'Checkbutton', 'Radiobutton', 'Canvas', 'Message', 'Scale'):
                    rgb = _rgb(c, c.cget('bg'))
                    if T is not None:
                        base = getattr(w, '_b341', None)
                        mio = c.cget('bg')
                        if cls in ('Frame', 'Labelframe') and not dentro and base is not None and _e_fondo(rgb) and str(mio).lower() != str(base).lower():
                            c._c341 = True
                            c.configure(highlightthickness=2, highlightbackground=T.win_fg, highlightcolor=T.win_fg, bd=0, relief='flat')
                        c._b341 = mio
                    elif _e_fondo(rgb):
                        base = getattr(w, '_b341', None)
                        mio = c.cget('bg')
                        if cls in ('Frame', 'Labelframe', 'Canvas') and not dentro and base is not None and str(mio).lower() != str(base).lower():
                            c.configure(bg=CARTA)
                            c._c341 = True
                            if cls != 'Canvas':
                                c.configure(highlightthickness=1, highlightbackground=BORDO, highlightcolor=BORDO, bd=0, relief='flat')
                        else:
                            c.configure(bg=CARTA if dentro else FONDO)
                        c._b341 = mio
                if cls in ('Label', 'Checkbutton', 'Radiobutton', 'Message', 'Labelframe'):
                    f = car.come(c)
                    if f is not None:
                        c.configure(font=f)
                    fg = _rgb(c, c.cget('fg')) if T is None else None
                    if fg is not None:
                        h, s, v = _tinta(fg)
                        if s > 0.45 and v > 0.5:
                            try:
                                peso = car.tkfont.Font(root=car.win, font=c.cget('font')).actual()
                            except Exception:
                                peso = {}
                            if peso.get('weight') == 'bold':
                                c.configure(fg=TESTO if not getattr(w, '_c341', False) and not dentro else CHIARO)
                        elif s < 0.2 and v < 0.62:
                            c.configure(fg=TENUE if v > 0.4 else '#768191')
                    if cls in ('Checkbutton', 'Radiobutton') and T is None:
                        bgc = c.cget('bg')
                        c.configure(activebackground=bgc, selectcolor=CAMPO, highlightthickness=0, cursor='hand2',
                                    activeforeground=c.cget('fg'))
                elif cls == 'Button':
                    f = car.come(c)
                    if f is not None:
                        c.configure(font=f)
                    rgb = _rgb(c, c.cget('bg'))
                    testo = str(c.cget('text'))
                    if not testo.strip():
                        c._s341 = c.cget('bg')
                    if rgb is not None and (testo.strip() or c.cget('image')):
                        if testo.strip():
                            _tasto(c, rgb)
                elif cls in ('Entry', 'Spinbox'):
                    f = car.come(c)
                    if f is not None:
                        c.configure(font=f)
                    if T is not None:
                        c.configure(relief='flat', bd=0, highlightthickness=2, highlightbackground=T.win_fg, highlightcolor=T.select_bg)
                        continue
                    c.configure(bg=CAMPO, fg=TESTO, insertbackground=TESTO, relief='flat', bd=0, highlightthickness=1,
                                highlightbackground='#39414f', highlightcolor=ACCENTO, disabledbackground='#191d24',
                                disabledforeground=TENUE, readonlybackground=CAMPO)
                    if cls == 'Spinbox':
                        c.configure(buttonbackground='#2a303b')
                elif cls == 'Text' or cls == 'Listbox':
                    if T is None and _e_fondo(_rgb(c, c.cget('bg'))):
                        c.configure(bg=CAMPO, relief='flat', bd=0, highlightthickness=1, highlightbackground='#39414f')
            carta = dentro or bool(getattr(c, '_c341', False))
            if cls in ('Frame', 'Labelframe', 'Canvas', 'TFrame'):
                _veste(self, c, car, carta, livello + 1)
        except Exception as e:
            print('[341] %s' % e)


def _allinea(tab, margine):
    import tkinter as tk
    try:
        figli = tab.pack_slaves()
    except Exception:
        figli = []
    for c in tab.winfo_children():
        try:
            if c.winfo_manager() == 'place':
                inf = c.place_info()
                if str(inf.get('anchor', '')) == 'center' or str(inf.get('relx', '0')) not in ('0', '0.0'):
                    c.place_forget()
                    c.pack(anchor='nw', fill='x', padx=margine, pady=(margine, 0))
                    figli.append(c)
        except Exception:
            pass
    primo = True
    for c in figli:
        try:
            if getattr(c, '_a341', None) == _VER:
                primo = False
                continue
            c._a341 = _VER
            cls = c.winfo_class()
            inf = c.pack_info()
            lato = str(inf.get('side', 'top'))
            if lato not in ('top', 'bottom'):
                continue
            largo = str(inf.get('fill', 'none')) in ('x', 'both')
            if cls in ('Frame', 'Labelframe'):
                carta = bool(getattr(c, '_c341', False))
                if carta:
                    c.pack_configure(fill='x', padx=margine, anchor='w', expand=False)
                    _allinea_dentro(c, _S(16))
                elif str(inf.get('expand', '0')) in ('1', 'True', 'true') and _solo_scatole(c):
                    c.pack_configure(fill='x', padx=0, anchor='nw', expand=False)
                    _allinea(c, margine)
                    primo = False
                    continue
                elif largo:
                    c.pack_configure(fill='x', padx=margine, anchor='w')
                else:
                    c.pack_configure(anchor='w', padx=margine)
                    _allinea_dentro(c, 0)
            elif cls in ('Label', 'Message'):
                c.pack_configure(anchor='w', padx=margine)
                c.configure(anchor='w', justify='left')
            elif cls in ('TSeparator',):
                c.pack_configure(fill='x', padx=margine)
            else:
                c.pack_configure(anchor='w', padx=margine)
            if primo:
                pady = inf.get('pady', 0)
                try:
                    sotto = pady[1] if isinstance(pady, (tuple, list)) else int(str(pady).split()[-1])
                except Exception:
                    sotto = 0
                c.pack_configure(pady=(margine, int(sotto)))
                primo = False
        except Exception as e:
            print('[341] %s' % e)


def _solo_scatole(f):
    try:
        for c in f.winfo_children():
            if c.winfo_class() not in ('Frame', 'Labelframe', 'Label', 'Button', 'Checkbutton', 'Radiobutton', 'Message'):
                return False
        return True
    except Exception:
        return False


def _allinea_dentro(f, margine):
    try:
        for c in f.pack_slaves():
            inf = c.pack_info()
            if str(inf.get('side', 'top')) in ('top', 'bottom') and str(inf.get('fill', 'none')) == 'none':
                c.pack_configure(anchor='w')
                if margine:
                    px = inf.get('padx', 0)
                    try:
                        sx = int(px[0]) if isinstance(px, (tuple, list)) else int(str(px).split()[0])
                    except Exception:
                        sx = 0
                    if sx < margine:
                        c.pack_configure(padx=(margine, margine))
                if c.winfo_class() in ('Label', 'Message'):
                    c.configure(anchor='w', justify='left')
    except Exception:
        pass


class _Lato(object):
    def __init__(self, self_opz, nb, car):
        import tkinter as tk
        self.nb = nb
        self.car = car
        win = self_opz.window
        self.f = car.fatto(12)
        self.fb = car.fatto(12, 'bold')
        self.ft = car.fatto(17, 'bold')
        self.fi = car.fatto(13, family=car.ico) if car.ico else None
        self.riga = int(self.f.metrics('linespace') * 2.15)
        nomi = [_pulisci(nb.tab(i, 'text')) for i in nb.tabs()]
        larg = max([self.fb.measure(n) for n in nomi] + [self.ft.measure(_nome())]) + self.riga + _S(56)
        self.W = max(larg, _S(215))
        T = _tema()
        self.K = dict(lato=LATO, bordo=BORDO, testo=TESTO, voce='#c9d0da', tenue=TENUE, scelta=SCELTA, sopra=SOPRA, accento=ACCENTO, chiaro=CHIARO, su=TESTO) if T is None else dict(lato=T.win_bg, bordo=T.win_fg, testo=T.win_fg, voce=T.win_fg, tenue=T.win_fg, scelta=T.select_bg, sopra=T.select_bg, accento=T.select_fg, chiaro=T.select_fg, su=T.select_fg)
        K = self.K
        self.cv = cv = tk.Canvas(win, width=self.W, bg=K['lato'], highlightthickness=0, bd=0)
        cv._v341 = _VER
        cv.pack(side='left', fill='y', before=nb)
        self.linea = tk.Frame(win, bg=K['bordo'], width=1 if T is None else 2)
        self.linea._v341 = _VER
        self.linea.pack(side='left', fill='y', before=nb)
        self.sopra = -1
        cv.bind('<Motion>', self._muovi)
        cv.bind('<Leave>', lambda e: self._su(-1))
        cv.bind('<Button-1>', self._clic)
        nb.bind('<<NotebookTabChanged>>', lambda e: self.disegna(), add='+')
        self.disegna()

    def _zona(self, y):
        n = (y - self.y0) // self.riga
        return int(n) if y >= self.y0 and 0 <= n < len(self.nb.tabs()) else -1

    def _muovi(self, e):
        self._su(self._zona(e.y))

    def _su(self, n):
        if n != self.sopra:
            self.sopra = n
            self.disegna()

    def _clic(self, e):
        n = self._zona(e.y)
        if n >= 0:
            try:
                if str(self.nb.tab(n, 'state')) != 'disabled':
                    self.nb.select(n)
            except Exception:
                pass

    def disegna(self):
        cv, nb, K = self.cv, self.nb, self.K
        cv.configure(bg=K['lato'])
        cv.delete('all')
        m = _S(18)
        cv.create_text(m + _S(4), _S(34), text=_nome(), font=self.ft, fill=K['testo'], anchor='w')
        self.y0 = _S(74)
        try:
            scelto = nb.index(nb.select())
        except Exception:
            scelto = -1
        for n, i in enumerate(nb.tabs()):
            nome = _pulisci(nb.tab(i, 'text'))
            try:
                nascosta = str(nb.tab(i, 'state')) == 'hidden'
            except Exception:
                nascosta = False
            y = self.y0 + n * self.riga
            if nascosta:
                continue
            if n == scelto or n == self.sopra:
                r = max(5, self.riga // 5)
                x0, y0, x1, y1 = _S(10), y + 2, self.W - _S(10), y + self.riga - 2
                p = (x0 + r, y0, x1 - r, y0, x1, y0, x1, y0 + r, x1, y1 - r, x1, y1, x1 - r, y1, x0 + r, y1,
                     x0, y1, x0, y1 - r, x0, y0 + r, x0, y0)
                cv.create_polygon(p, smooth=True, fill=K['scelta'] if n == scelto else K['sopra'], outline='')
                if n == scelto:
                    q = self.riga // 4
                    cv.create_rectangle(x0, y + q, x0 + 3, y + self.riga - q, fill=K['accento'], outline='')
            x = m + _S(8)
            if self.fi:
                segno = '\uE713'
                basso = nome.lower()
                for chiavi, s in _ICONE:
                    if any(k in basso for k in chiavi):
                        segno = s
                        break
                cv.create_text(x + self.riga // 4, y + self.riga // 2, text=segno, font=self.fi,
                               fill=K['chiaro'] if n == scelto else (K['su'] if n == self.sopra and K['su'] != TESTO else K['tenue']))
                x += self.riga // 2 + _S(14)
            cv.create_text(x, y + self.riga // 2, text=nome, anchor='w', font=self.fb if n == scelto else self.f,
                           fill=K['su'] if (n == scelto or (n == self.sopra and K['su'] != TESTO)) else K['voce'])


def _bordi(w, T):
    try:
        for c in w.winfo_children():
            if getattr(c, '_c341', False):
                c.configure(highlightthickness=2, highlightbackground=T.win_fg, highlightcolor=T.win_fg)
            if c.winfo_class() == 'Button':
                if str(c.cget('text')).strip():
                    c.configure(bg=T.win_fg, fg=T.win_bg, activebackground=T.select_bg, activeforeground=T.select_fg,
                                relief='flat', bd=0)
                elif getattr(c, '_s341', None):
                    c.configure(bg=c._s341, activebackground=c._s341)
            _bordi(c, T)
    except Exception:
        pass


def _moderna(self):
    import tkinter.ttk as ttk
    win = getattr(self, 'window', None)
    nb = getattr(self, '_notebook', None)
    if win is None or nb is None or getattr(win, '_m341', None) == _VER:
        return
    T = _tema()
    win._m341 = _VER
    car = _Caratteri(win)
    win.configure(bg=FONDO if T is None else T.win_bg)
    st = ttk.Style(win)
    try:
        st.layout('KD341.TNotebook.Tab', [])
        st.layout('KD341.TNotebook', [])
        st.configure('KD341.TNotebook', background=FONDO if T is None else T.win_bg, borderwidth=0, tabmargins=0, padding=0)
        nb.configure(style='KD341.TNotebook')
    except Exception as e:
        print('[341] %s' % e)
    try:
        nb.pack_configure(padx=0, pady=0)
    except Exception:
        pass
    self._lato341 = _Lato(self, nb, car)

    def schede():
        for i in nb.tabs():
            try:
                tab = nb.nametowidget(i)
                if getattr(tab, '_b341', None) is None:
                    tab._b341 = tab.cget('bg')
                    tab.configure(bg=FONDO if T is None else T.win_bg)
                _veste(self, tab, car, False, 0)
                _allinea(tab, _S(30))
                if T is not None and getattr(tab, '_t341', None) != len(tab.winfo_children()):
                    tab._t341 = len(tab.winfo_children())
                    T._apply_recursive(tab)
                    _bordi(tab, T)
            except Exception as e:
                print('[341] %s' % e)
    schede()
    self._schede341 = schede

    def cambio(_e=None):
        try:
            win.after(60, schede)
            win.after(600, schede)
        except Exception:
            pass
    nb.bind('<<NotebookTabChanged>>', cambio, add='+')
    if T is not None:
        def dopo():
            try:
                self._lato341.linea.configure(bg=T.win_fg)
                self._lato341.disegna()
                for i in nb.tabs():
                    _bordi(nb.nametowidget(i), T)
            except Exception:
                pass
        win.after(250, dopo)
    try:
        win.update_idletasks()
        g = win.geometry().split('+')[0].split('x')
        larga, alta = int(g[0]), int(g[1])
        if larga < 300:
            larga, alta = max(win.winfo_width(), _S(1050)), max(win.winfo_height(), _S(800))
        nuova = min(larga + self._lato341.W, win.winfo_screenwidth() - _S(40))
        x = max(0, (win.winfo_screenwidth() - nuova) // 2)
        win.geometry('%dx%d+%d+%d' % (nuova, alta, x, max(0, win.winfo_y())))
    except Exception as e:
        print('[341] %s' % e)


def apply():
    if _spenta() or not _versione_5312():
        return False
    try:
        import moduli.opzioni as O
    except Exception:
        return False
    C = getattr(O, 'OpzioniWindow', None)
    if C is None:
        return False
    if getattr(C, '_ver341', None) == _VER:
        return True
    nome = '_allarga_per_i_tab' if hasattr(C, '_allarga_per_i_tab') else 'create_widgets'
    if '_o341' not in C.__dict__:
        C._o341 = getattr(C, nome)
        C._n341 = nome

    def avvolto(self, *a, **k):
        r = C._o341(self, *a, **k)
        try:
            if getattr(C, '_ver341', None) is not None:
                _moderna(self)
        except Exception as e:
            print('[341] %s' % e)
        return r

    avvolto._p341 = True
    nome = C._n341
    if getattr(getattr(C, nome), '_p341', False) or not getattr(C, '_g341', False):
        setattr(C, nome, avvolto)
        C._g341 = True
    mio = globals()
    for vecchio in list(vars(C).values()):
        try:
            g = getattr(vecchio, '__globals__', None)
            if getattr(vecchio, '_p341', False) and g is not None and g is not mio:
                g.update(dict((k, v) for k, v in mio.items() if not k.startswith('__')))
        except Exception as e:
            print('[341] %s' % e)
    C._ver341 = _VER
    print('[341] maschera Opzioni moderna (v%d)' % _VER)
    return True
