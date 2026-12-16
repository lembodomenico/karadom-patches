# 375 - monitor in finestra

A_CALDO = True
_VER = 6
_CHIAVE = 'monitor_main_modo_375'
_POSTO = 'monitor_main_finestra_375'
_PAUSA = 2.0


def _cfg(k, d=''):
    try:
        from moduli.database import Database
        return str(Database.get_config(k, d) or d)
    except Exception:
        return d


def _scrivi(k, v):
    from moduli.database import Database
    Database.set_config(k, v)


def _spenta():
    return _cfg('patch_375', '1').strip() in ('0', 'no', 'off')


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
                return tuple(int(x) for x in v.split('.')[:3]) >= (5, 3, 12)
        except Exception:
            continue
    return False


def _lingua(it, en):
    try:
        from moduli import i18n
        return en if getattr(i18n, '_current_language', 'it') == 'en' else it
    except Exception:
        return it


def _modo():
    m = _cfg(_CHIAVE, 'dentro')
    return m if m in ('finestra', 'spazio') and not _spenta() else 'dentro'


def _video_dentro(mon):
    # il video torna nei bordi del monitor, non piu' sotto le barre
    try:
        mon._video_sotto_barre(False)
    except Exception:
        pass
    p = getattr(mon, '_player_video', None)
    mon._margini_video = (0, 0)
    for nome, arg in (('video_margini', (0, 0)), ('video_riempi', (_cfg('video_riempi_principale', '0').strip() != '0',))):
        try:
            getattr(p, nome)(*arg)
        except Exception:
            pass


def _quota(root, parte, minimo):
    # misure in proporzione allo schermo, mai numeri fissi
    return max(minimo, int(root.winfo_screenheight() * parte))


def _ruota(fr):
    import av
    import numpy as np
    g = int(round(float(getattr(fr, 'rotation', 0) or 0))) % 360
    if g not in (90, 180, 270):
        return fr
    a = fr.to_ndarray(format='yuv420p')
    h, w = fr.height // 2 * 2, fr.width // 2 * 2
    if (h, w) != (fr.height, fr.width):
        fr = fr.reformat(width=w, height=h, format='yuv420p')
        a = fr.to_ndarray()
    q = h * w // 4
    b = a.reshape(-1)
    piani = [b[:h * w].reshape(h, w), b[h * w:h * w + q].reshape(h // 2, w // 2), b[h * w + q:].reshape(h // 2, w // 2)]
    piani = [np.rot90(p, g // 90) for p in piani]
    hh, ww = piani[0].shape
    n = av.VideoFrame.from_ndarray(np.concatenate([p.reshape(-1) for p in piani]).reshape(hh * 3 // 2, ww), format='yuv420p')
    n.colorspace, n.color_range = fr.colorspace, fr.color_range
    return n


def _sar(v):
    try:
        x = float(v.sample_aspect_ratio or v.codec_context.sample_aspect_ratio or 1)
        return x if 0.4 < x < 2.6 else 1.0
    except Exception:
        return 1.0


def _motore():
    """Il motore video tiene conto dei pixel non quadrati (DVD, MPG) e dei video girati del telefono."""
    from moduli import karadom_engine as E
    R, F = E._Riproduzione, E._Foto
    for K, n in ((R, '_leggi'), (R, '_metti_in_ordine'), (F, '__init__')):
        if '_o375_' + n not in K.__dict__:
            setattr(K, '_o375_' + n, getattr(K, n))
    o_l, o_m, o_f = R._o375__leggi, R._o375__metti_in_ordine, F._o375___init__

    def _leggi(self, cont):
        try:
            self._sar375 = _sar(cont.streams.video[0]) if cont.streams.video else 1.0
        except Exception:
            self._sar375 = 1.0
        return o_l(self, cont)

    def _metti_in_ordine(self, foto, *a, **k):
        try:
            x = getattr(self, '_sar375', 1.0)
            if x != 1.0 and foto is not None and foto.sar == 1.0:
                foto.sar = x
        except Exception:
            pass
        return o_m(self, foto, *a, **k)

    def __init__(self, frame, t):
        if getattr(frame, 'rotation', 0):
            try:
                frame = _ruota(frame)
            except Exception as e:
                print('[375] girato: %s' % e)
        o_f(self, frame, t)
    R._leggi, R._metti_in_ordine, F.__init__ = _leggi, _metti_in_ordine, __init__

    import time
    U = E._Uscita
    if '_o375_segui' not in U.__dict__:
        U._o375_segui = U.segui_misura
    o_s = U._o375_segui

    def segui_misura(self):
        # in pausa il fotogramma si ridisegna quando la finestrella ha davvero la misura nuova
        r = o_s(self)
        ora = time.monotonic()
        m = (self.dim, getattr(self, '_vista297', None))
        if m != getattr(self, '_m375', None):
            self._m375, self._fino375 = m, ora + 0.6
        if ora < getattr(self, '_fino375', 0):
            self._dim_vista = None
        return r
    U.segui_misura = segui_misura


def _proporzione(percorso):
    try:
        import av
        c = av.open(str(percorso))
        try:
            s = c.streams.video[0]
            v = s.codec_context
            dar = v.width * _sar(s) / v.height
            if str(percorso).lower().endswith(('.mp4', '.mov', '.m4v', '.3gp')):
                if int(getattr(next(c.decode(video=0)), 'rotation', 0) or 0) % 180:
                    dar = 1 / dar
            return dar
        finally:
            c.close()
    except Exception:
        return 0


def _tutto(mon, dar):
    """Vero se, allargato sotto le barre, quel video perderebbe le parole (4:3, verticali, molto larghi)."""
    if not dar:
        return False
    r = mon.winfo_toplevel()
    l, a = r.winfo_width(), r.winfo_height() - max(0, mon.winfo_y())
    return dar < 1.7 or (a > 100 and l / a < dar - 0.02)


def _rivaluta(mon):
    # finestra di KaraDom cambiata (altro schermo, altra risoluzione): si rifa' il conto
    mon._riv375 = None
    try:
        if mon.video_canvas.winfo_manager() != 'pack' or _attivo(mon) is not None or getattr(mon, '_expanded', False):
            return
        ora = _tutto(mon, getattr(mon, '_dar375', 0))
        if ora != getattr(mon, '_intero375', False):
            mon._intero375 = ora
            if ora:
                _video_dentro(mon)
            else:
                _video_come_prima(mon)
    except Exception as e:
        print('[375] misura: %s' % e)


def _segui(mon):
    if getattr(mon, '_segue375', None) == _VER:
        return
    mon._segue375 = _VER

    def cambiata(e):
        if e.widget is mon and mon._segue375 == _VER:
            if getattr(mon, '_riv375', None):
                mon.after_cancel(mon._riv375)
            mon._riv375 = mon.after(250, lambda: _rivaluta(mon))
    mon.bind('<Configure>', cambiata, add='+')


def _guarda_rete(mon, player, prove=0):
    # video in rete: la misura si sa solo quando parte
    try:
        if player is not getattr(mon, '_player_video', None) or prove > 150:
            return
        w, h = player.video_get_size()[:2]
        if not (w and h):
            mon.after(100, lambda: _guarda_rete(mon, player, prove + 1))
            return
        mon._dar375 = w / h
        if _tutto(mon, w / h):
            mon._intero375 = True
            if getattr(mon, '_sotto_barre_attivo', False):
                _video_dentro(mon)
    except Exception as e:
        print('[375] misura: %s' % e)


def _video_come_prima(mon):
    try:
        if mon.video_canvas.winfo_manager() == 'pack':
            p = getattr(mon, '_player_video', None)
            mon._video_sotto_barre(True)
            if getattr(mon, '_sotto_barre_attivo', False) and p is not None:
                p.video_riempi(True)
    except Exception:
        pass


_FINTO = [False]
_TASTO = [None]
_VELOCI = ('key_space', 'key_play_start', 'key_sampler')
_PRENOTA = ('_sc_space_preview', '_pl_space_preview')


def _suona(s):
    return bool(getattr(s, 'is_playing', False) or getattr(s, 'is_paused', False))


def _tasti(prove=0):
    """Col brano in corso e la scaletta aperta accanto al monitor i tasti rapidi fanno come a scaletta chiusa."""
    import gc
    import tkinter as tk
    root = getattr(tk, '_default_root', None)
    if root is None:
        return
    trovati = {}
    for o in gc.get_objects():
        try:
            if type(o) is tk.CallWrapper:
                f = getattr(o.func, '_o375', o.func)
                n = getattr(f, '__name__', '')
                if n in _VELOCI or n in _PRENOTA:
                    trovati.setdefault(n, []).append((o, f))
        except Exception:
            pass
    if 'key_space' not in trovati:
        if prove < 20:
            root.after(1500, lambda: _tasti(prove + 1))
        return
    pausa = trovati['key_space'][0][1]

    def libreria():
        s = getattr(root, '_karadom_system', None)
        if not _suona(s) or not any(_attivo(m) for m in _principali()):
            return None
        l = getattr(s, 'libreria', None)
        return l if getattr(l, 'slider_visible', False) else None

    def come_chiusa(f, l, a):
        _FINTO[0], l.slider_visible = True, False
        try:
            return f(*a)
        finally:
            _FINTO[0], l.slider_visible = False, True

    def veste(f, n):
        def fa(*a):
            l = libreria()
            if l is None:
                return f(*a)
            if n in _PRENOTA:
                come_chiusa(pausa, l, a)
                return 'break'
            return come_chiusa(f, l, a)
        fa._o375 = f
        return fa
    for n, v in trovati.items():
        for o, f in v:
            o.func = veste(f, n)
    print('[375] tasti rapidi: %s' % ', '.join(sorted(trovati)))


def _tasto_inizio(e=None):
    import tkinter as tk
    f = next((x for x in map(_finestra, _principali()) if x is not None), None)
    _TASTO[0] = str(f.cc) if f is not None else None
    if f is not None:
        tk._default_root.after_idle(_tasto_fine)


def _tasto_fine(e=None):
    _TASTO[0] = None


class _Niente:
    def __getattr__(self, n):
        return lambda *a, **k: None


class _Spazio:
    """Il monitor sta fra la banda in alto e quella in basso, e cede il posto alla scaletta."""

    tipo = 'spazio'

    def __init__(self, mon):
        self.mon, self.root, self.viva = mon, mon.winfo_toplevel(), True
        self.dopo = None
        self.lib = self._scaletta()
        self.alta = self.lib.slider_height
        _video_dentro(mon)
        # il monitor prende il posto che c'e' e non ne chiede: se no spingeva fuori la banda dei comandi
        self.propaga = mon.pack_propagate()
        self.alto_prima = mon.cget('height')
        mon.pack_propagate(False)
        mon.configure(height=60)
        import tkinter as tk
        self.riga = tk.Frame(self.root, bg=mon.center_container.cget('bg'))
        self.b = [(w, ev, w.bind(ev, self._presto, add='+')) for w, ev in (
            (self.lib.slider_frame, '<Map>'), (self.lib.slider_frame, '<Unmap>'),
            (self.lib.slider_frame, '<Configure>'), (mon, '<Configure>'))]
        self.metti()

    def _scaletta(self):
        l = getattr(getattr(self.root, '_karadom_system', None), 'libreria', None)
        if getattr(l, 'slider_frame', None) is not None:
            return l
        import gc
        from moduli.libreria import LibreriaSlider
        return next(o for o in gc.get_objects() if isinstance(o, LibreriaSlider) and o.slider_frame.winfo_exists())

    def _presto(self, e=None):
        if self.viva and self.dopo is None and (e is None or e.widget in (self.mon, self.lib.slider_frame)):
            self.dopo = self.root.after_idle(self.metti)

    def _sotto(self):
        p = self.mon.pack_info().get('pady', 0)
        p = p if isinstance(p, (tuple, list)) else str(p).split()
        return int(str(p[-1]))

    def metti(self):
        self.dopo = None
        mon, lib = self.mon, self.lib
        try:
            if not self.viva or mon.winfo_manager() != 'pack':
                return
            self.root.update_idletasks()
            ora = self._sotto()
            serve = 0
            if (lib.slider_visible or _FINTO[0]) and not getattr(mon, '_expanded', False):
                fondo = mon.winfo_y() + mon.winfo_height() + ora
                cima = mon.winfo_y() + mon.info_bar.winfo_height() + _quota(self.root, 0.176, 120)
                su = lib.slider_frame.winfo_y() - 15
                if su < cima and lib.slider_height > 200:
                    # la scaletta non puo' mangiarsi il monitor: si ferma dove il testo si legge ancora
                    lib.slider_height = max(200, lib.slider_height - (cima - su))
                    lib.slider_frame.place_configure(height=lib.slider_height)
                    self.root.update_idletasks()
                    lib._posiziona_grip_tab()
                    su = lib.slider_frame.winfo_y() - 15
                serve = max(0, min(fondo - su, fondo - mon.winfo_y() - mon.info_bar.winfo_height() - _quota(self.root, 0.06, 40)))
            if abs(serve - ora) > 1:
                mon.pack_configure(pady=(0, serve))
                self.root.update_idletasks()
            if serve:
                self.riga.place(x=0, y=mon.winfo_y() + mon.winfo_height(), relwidth=1, height=serve)
                self.riga.lower(lib.slider_frame)
            else:
                self.riga.place_forget()
        except Exception as e:
            print('[375] spazio: %s' % e)

    def via(self):
        self.viva = False
        if self.dopo:
            self.root.after_cancel(self.dopo)
        for w, ev, b in self.b:
            _slega(w, ev, b)
        try:
            self.riga.destroy()
            self.mon.configure(height=self.alto_prima)
            self.mon.pack_propagate(bool(self.propaga) if self.propaga is not None else True)
            if self.mon.winfo_manager() == 'pack':
                self.mon.pack_configure(pady=0)
            h = int(_cfg('slider_height', str(self.alta)))
            if h != self.lib.slider_height:
                self.lib.slider_height = h
                if self.lib.slider_visible:
                    self.lib.slider_frame.place_configure(height=h)
                    self.root.update_idletasks()
                    self.lib._posiziona_grip_tab()
        except Exception as e:
            print('[375] spazio via: %s' % e)
        self.root.update_idletasks()
        _video_come_prima(self.mon)


def _slega(w, ev, b):
    try:
        # solo il mio aggancio: gli altri restano
        s = w.tk.call('bind', w, ev)
        w.tk.call('bind', w, ev, '\n'.join(r for r in str(s).split('\n') if b not in r))
    except Exception:
        pass


class _Finestra:
    """Il riquadro del monitor principale staccato in una finestra sua."""

    tipo = 'finestra'

    def __init__(self, mon):
        self.mon = mon
        self.cc = mon.center_container
        self.root = mon.winfo_toplevel()
        self.vista = False
        self.chiusa = False
        self.piena = False
        self.fermo_da = None
        self.salva_id = None
        self.giro_id = None
        self.viva = True
        _video_dentro(mon)
        self.info = dict(self.cc.pack_info())
        self.info.pop('in', None)
        self.cc.pack_forget()
        self._dietro()
        self._etichette()
        w = self.w
        w('manage', self.cc)
        w('withdraw', self.cc)
        w('title', self.cc, 'KaraDom - Monitor')
        w('minsize', self.cc, _quota(self.root, 0.28, 280), _quota(self.root, 0.16, 160))
        w('protocol', self.cc, 'WM_DELETE_WINDOW', self.root.register(self._x))
        for ico in (getattr(__import__('sys'), 'executable', ''), 'img/icona.ico'):
            try:
                import os
                if ico.endswith('.ico') or os.path.basename(ico).lower().startswith('karadom'):
                    w('iconbitmap', self.cc, os.path.abspath(ico))
                    break
            except Exception:
                pass
        self.b_conf = self.cc.bind('<Configure>', self._mossa, add='+')
        self.b_esc = self.cc.bind('<Escape>', self._esc, add='+')
        self._giro()

    def w(self, *a):
        return self.root.tk.call('wm', *a)

    def _etichette(self):
        # staccato, il riquadro farebbe da finestra per chi ci sta dentro: i clic arriverebbero due volte e i
        # tasti rapidi di KaraDom non arriverebbero piu'
        self.tag = []
        self.root.bind_class('Prima375', '<KeyPress>', _tasto_inizio)
        self.root.bind_class('Dopo375', '<KeyPress>', _tasto_fine)

        def giu(x):
            t = x.bindtags()
            self.tag.append((x, t))
            x.bindtags(('Prima375',) + tuple(t) + ('Dopo375',))
            for c in x.winfo_children():
                if c.winfo_class() not in ('Toplevel', 'Menu'):
                    giu(c)
        giu(self.cc)

    def _dietro(self):
        """Nella maschera principale resta lo sfondo scelto, col logo, qualunque cosa faccia la finestra."""
        import tkinter as tk
        self.fondo = tk.Canvas(self.mon, bg=self.cc.cget('bg'), highlightthickness=0, bd=0, width=10, height=10)
        self.fondo.pack(expand=True, fill='both')
        self.visto = None
        self.fondo.bind('<Configure>', lambda e: self._sfondo())

    def _sfondo(self):
        mon, c = self.mon, self.fondo
        try:
            w, h = c.winfo_width(), c.winfo_height()
            if w < 20 or h < 20:
                return
            src, tinta, pieno = getattr(mon, '_bg_src', None), getattr(mon, '_bg_solid', None), getattr(mon, '_bg_fullscreen', True)
            chiave = (w, h, id(src), tinta, pieno, id(getattr(mon, 'logo_photo', None)))
            if chiave == self.visto:
                return
            from PIL import Image, ImageTk
            blu = self.cc.cget('bg')
            c.delete('all')
            c.configure(bg=tinta or blu)
            self.img_fondo = None
            if src is not None:
                k = (max if pieno else min)(w / src.width, h / src.height)
                im = src.resize((max(1, int(src.width * k)), max(1, int(src.height * k))), Image.LANCZOS)
                self.img_fondo = ImageTk.PhotoImage(im)
                c.create_image(w // 2, h // 2, image=self.img_fondo)
            logo = getattr(mon, 'logo_photo', None)
            largo = logo.width() if logo is not None else 0
            if (src is not None or tinta) and largo:
                if getattr(self, 'logo_tr', None) is None:
                    im = Image.open('img/logo_stage.png').convert('RGBA')
                    self.logo_tr = ImageTk.PhotoImage(im.resize((largo, max(1, int(im.height * largo / im.width))), Image.LANCZOS))
                logo = self.logo_tr
            if logo is not None:
                c.create_image(w // 2, h // 2, image=logo)
            self.visto = chiave
        except Exception as e:
            print('[375] sfondo: %s' % e)

    def _schermi(self):
        import ctypes
        u = ctypes.windll.user32
        return [u.GetSystemMetrics(i) for i in (76, 77, 78, 79)]

    def _geometria(self):
        import re
        m = re.match(r'^(\d+)x(\d+)([+-]-?\d+)([+-]-?\d+)(?:@(\d+)x(\d+))?$', _cfg(_POSTO))
        if m:
            l, a = int(m.group(1)), int(m.group(2))
            x, y = int(m.group(3).replace('+-', '-')), int(m.group(4).replace('+-', '-'))
            sl, sa = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
            if m.group(5) and (int(m.group(5)), int(m.group(6))) != (sl, sa):
                # risoluzione cambiata: stessa parte di schermo di prima
                kx, ky = sl / int(m.group(5)), sa / int(m.group(6))
                l, a, x, y = int(l * kx), int(a * ky), int(x * kx), int(y * ky)
            X, Y, L, A = self._schermi()
            l, a = min(l, L), min(a, A)
            if X - 8 <= x + l // 2 < X + L and Y - 8 <= y < Y + A - 60:
                return '%dx%d+%d+%d' % (l, a, x, y)
        # la prima volta: sopra la scaletta, dove non copre niente
        self.root.update_idletasks()
        f = self.fondo
        x0, y0, l0 = f.winfo_rootx(), f.winfo_rooty(), f.winfo_width()
        sotto = y0 + f.winfo_height()
        for c in self.root.winfo_children():
            try:
                if c.winfo_manager() == 'place' and c.winfo_ismapped() and c.winfo_width() > l0 * 0.8 and c.winfo_rooty() > y0:
                    sotto = min(sotto, c.winfo_rooty())
            except Exception:
                pass
        a = max(_quota(self.root, 0.28, 200), sotto - y0 - _quota(self.root, 0.043, 34))
        l = min(int(a * 16 / 9), max(320, l0))
        a = min(a, int(l * 9 / 16))
        return '%dx%d+%d+%d' % (l, a, x0 + max(0, (l0 - l) // 2), y0 + 2)

    def apri(self):
        if self.vista or not self.viva:
            return
        self.vista, self.chiusa, self.fermo_da = True, False, None
        try:
            fuoco = self.root.focus_get()
        except Exception:
            fuoco = None
        g = self._geometria()
        self.w('transient', self.cc, self.root)
        self.w('geometry', self.cc, g)
        self.w('deiconify', self.cc)
        self.cc.update_idletasks()
        self.w('geometry', self.cc, g)
        if fuoco is not None:
            # i tasti rapidi e la scrittura restano dov'erano
            self.root.after(80, lambda: self._fuoco(fuoco))

    def _fuoco(self, f):
        try:
            if f.winfo_exists():
                f.focus_force()
        except Exception:
            pass

    def nascondi(self):
        if not self.vista:
            return
        if self.piena:
            self.mon.toggle_expanded()
        self._salva()
        self.vista = False
        self.w('withdraw', self.cc)

    def _x(self):
        self.chiusa = True
        self.nascondi()

    def _esc(self, _e=None):
        if self.piena:
            self.mon.toggle_expanded()
            return 'break'

    def _logo(self, intero=False):
        # in finestra il logo piccolo coprirebbe la fine della prima riga: resta solo a schermo intero
        self.logo_id = None
        lab, base = getattr(self.mon, 'logo_label_small', None), getattr(self.mon, 'logo_photo_small', None)
        if lab is None or base is None:
            return
        try:
            if intero or self.piena:
                lab.configure(image=base)
            else:
                import tkinter as tk
                if getattr(self, 'vuota', None) is None:
                    self.vuota = tk.PhotoImage(master=self.root, width=1, height=1)
                lab.configure(image=self.vuota)
        except Exception as e:
            print('[375] logo: %s' % e)

    def _mossa(self, e):
        if e.widget is not self.cc or not self.vista:
            return
        if getattr(self, 'logo_id', None):
            self.root.after_cancel(self.logo_id)
        self.logo_id = self.root.after(120, self._logo)
        if self.piena:
            return
        if self.salva_id:
            self.root.after_cancel(self.salva_id)
        self.salva_id = self.root.after(500, self._salva)

    def _salva(self):
        if self.salva_id:
            self.root.after_cancel(self.salva_id)
            self.salva_id = None
        try:
            if self.vista and not self.piena and self.w('state', self.cc) == 'normal':
                g = str(self.w('geometry', self.cc))
                g += '@%dx%d' % (self.root.winfo_screenwidth(), self.root.winfo_screenheight())
                if g != _cfg(_POSTO) and self.cc.winfo_width() >= 200:
                    _scrivi(_POSTO, g)
        except Exception as e:
            print('[375] posto: %s' % e)

    def schermo(self, si):
        """Doppio click: schermo intero e ritorno alla misura di prima."""
        if si:
            self._salva()
            self.prima = str(self.w('geometry', self.cc))
            self.piena = True
            self.w('transient', self.cc, '')
            self.w('attributes', self.cc, '-fullscreen', 1)
            self.cc.focus_force()
        else:
            self.w('attributes', self.cc, '-fullscreen', 0)
            self.w('transient', self.cc, self.root)
            self.w('geometry', self.cc, self.prima)
            self.w('deiconify', self.cc)
            self.w('geometry', self.cc, self.prima)
            self.cc.update_idletasks()
            self.piena = False
            self._fuoco(self.root)

    def _fuoco_in_casa(self):
        # un clic sul testo lo farebbe passare per un campo dove si scrive: i tasti rapidi si spegnerebbero
        try:
            f = self.root.focus_get()
            if f is not None and f is not self.cc and str(f).startswith(str(self.cc) + '.'):
                self.cc.focus_set()
        except KeyError:
            pass

    def _giro(self):
        import time
        if not self.viva:
            return
        try:
            self._fuoco_in_casa()
            self._sfondo()
            s = getattr(self.root, '_karadom_system', None)
            suona = bool(getattr(s, 'is_playing', False) or getattr(s, 'is_paused', False))
            if suona:
                self.fermo_da = None
                if not self.vista and not self.chiusa:
                    self.apri()
            else:
                self.chiusa = False
                if self.vista:
                    ora = time.monotonic()
                    self.fermo_da = self.fermo_da or ora
                    if ora - self.fermo_da > _PAUSA:
                        self.nascondi()
            self.giro_id = self.root.after(200, self._giro)
        except Exception as e:
            print('[375] %s' % e)
            try:
                self.giro_id = self.root.after(1000, self._giro)
            except Exception:
                pass

    def via(self):
        """Il monitor torna al suo posto dentro KaraDom."""
        self.nascondi()
        self.viva = False
        if self.giro_id:
            self.root.after_cancel(self.giro_id)
        _slega(self.cc, '<Configure>', self.b_conf)
        _slega(self.cc, '<Escape>', self.b_esc)
        if getattr(self, 'logo_id', None):
            self.root.after_cancel(self.logo_id)
        self._logo(True)
        for x, t in self.tag:
            try:
                x.bindtags(t)
            except Exception:
                pass
        self.w('forget', self.cc)
        self.fondo.destroy()
        self.cc.pack(**self.info)
        self.mon.update_idletasks()
        _video_come_prima(self.mon)


def _principali():
    import tkinter as tk
    from moduli.monitor import KaraokeMonitor as C
    r = getattr(tk, '_default_root', None)
    if r is None:
        return []
    return [w for w in r.winfo_children() if isinstance(w, C) and getattr(w, 'monitor_type', '') == 'main']


def _attivo(mon):
    f = getattr(mon, '_f375', None)
    return f if f is not None and f.viva else None


def _finestra(mon):
    f = _attivo(mon)
    return f if getattr(f, 'tipo', '') == 'finestra' else None


def _sistema():
    """Mette il monitor come dice l'impostazione, subito."""
    modo = _modo()
    for mon in _principali():
        f = _attivo(mon)
        if (f.tipo if f is not None else 'dentro') == modo:
            continue
        if getattr(mon, '_expanded', False):
            mon.toggle_expanded()
        if f is not None:
            mon._f375 = None
            f.via()
        if modo != 'dentro':
            mon._f375 = (_Finestra if modo == 'finestra' else _Spazio)(mon)
            _tasti()


def _avvio(prove=0):
    import tkinter as tk
    r = getattr(tk, '_default_root', None)
    if _modo() == 'dentro' or r is None:
        return
    m = _principali()
    if m and m[0].winfo_ismapped() and getattr(r, '_karadom_system', None) is not None:
        _sistema()
    elif prove < 600:
        r.after(200, lambda: _avvio(prove + 1))


def _scelta(self, notebook):
    import tkinter as tk
    from moduli.ui_scale import S, F
    fr = self.btn_colore_normale_main.master.master
    row = tk.Frame(fr, bg='#252540')
    row.pack(fill='x', padx=S(15), pady=S(6))
    tk.Label(row, text=_lingua('Come si vede:', 'Display:'), bg='#252540', fg='#cccccc', font=F('Arial', 10),
             width=18, anchor='w').pack(side='left')
    self._v375 = tk.StringVar(value=_modo())

    def scegli():
        _scrivi(_CHIAVE, self._v375.get())
        try:
            _sistema()
        except Exception as e:
            print('[375] cambio: %s' % e)
        try:
            self._riporta_in_primo_piano()
        except Exception:
            pass
    for v, t in (('dentro', _lingua('Dentro KaraDom', 'Inside KaraDom')),
                 ('spazio', _lingua('Dentro, sopra la scaletta', 'Inside, above the list')),
                 ('finestra', _lingua('In una finestra, col Play', 'In a window, on Play'))):
        tk.Radiobutton(row, text=t, value=v, variable=self._v375, command=scegli, bg='#252540', fg='#ffffff',
                       selectcolor='#1a1a2e', activebackground='#252540', activeforeground='#ffffff',
                       font=F('Arial', 10), anchor='w').pack(side='left', padx=S(8))


def apply():
    if _spenta() or not _versione_5312():
        return False
    from moduli import monitor as MM
    from moduli import libreria as L
    from moduli import system as SY
    from moduli.opzioni import OpzioniWindow as OW
    C, B, S = MM.KaraokeMonitor, L.LibreriaSlider, SY.KaraokeMonitorSystem
    if getattr(C, '_ver375', 0) == _VER:
        return True

    def originale(K, nome):
        k = '_o375_' + nome
        if k not in K.__dict__:
            setattr(K, k, getattr(K, nome))
        return K.__dict__[k]

    o_esp = originale(C, 'toggle_expanded')
    o_init = originale(C, '__init__')
    o_tab = originale(OW, 'create_tab_monitor')
    o_tog = originale(B, 'toggle_slider')
    o_pb = originale(B, 'play_brano')

    def toggle_expanded(self, *a, **k):
        f = _finestra(self)
        if f is None:
            f = _attivo(self)
            if f is None:
                return o_esp(self, *a, **k)
            # schermo intero dal modo sopra la scaletta: al ritorno la scaletta si riapre se c'era
            if not getattr(self, '_expanded', False):
                f.riapri = bool(f.lib.slider_visible)
                self.pack_configure(pady=0)
            r = o_esp(self, *a, **k)
            if not self._expanded and getattr(f, 'riapri', False) and not f.lib.slider_visible:
                f.lib.toggle_slider()
            f._presto()
            return r
        if not f.vista:
            return None
        barra, fuori = self.info_bar, self.on_double_click
        self.info_bar, self.on_double_click = _Niente(), f.schermo
        try:
            return o_esp(self, *a, **k)
        finally:
            self.info_bar, self.on_double_click = barra, fuori

    def __init__(self, *a, **k):
        o_init(self, *a, **k)
        if getattr(self, 'monitor_type', '') == 'main' and _modo() != 'dentro':
            self.after(300, _avvio)

    def create_tab_monitor(self, notebook, *a, **k):
        r = o_tab(self, notebook, *a, **k)
        try:
            _scelta(self, notebook)
        except Exception as e:
            print('[375] opzioni: %s' % e)
        return r

    def aperta():
        return any(_attivo(m) for m in _principali())

    def toggle_slider(self, *a, **k):
        # con la scaletta accanto al monitor il Play non chiude la scaletta: la chiude solo chi la preme
        if _FINTO[0]:
            return None
        if getattr(self, 'slider_visible', False) and (getattr(self, '_p375', 0) or getattr(S, '_ora375', False)) and aperta():
            # i tasti rapidi tornano a KaraDom come quando la scaletta si chiude; chi sta scrivendo mentre va l'automatico continua
            try:
                w = self.parent.focus_get()
                if not (getattr(self, '_pl_autonext', False) and w is not None and w.winfo_class() in ('Entry', 'TEntry', 'Text')):
                    self.parent.focus_set()
            except Exception:
                pass
            return None
        return o_tog(self, *a, **k)

    def play_brano(self, *a, **k):
        self._p375 = getattr(self, '_p375', 0) + 1
        try:
            return o_pb(self, *a, **k)
        finally:
            self._p375 -= 1

    def avvia(nome):
        o = originale(S, nome)

        def parte(self, *a, **k):
            try:
                import threading
                if threading.current_thread() is threading.main_thread():
                    for m in _principali():
                        f = _attivo(m)
                        if f is not None:
                            if f.tipo == 'finestra':
                                f.apri()
                            S._ora375 = True
                            f.root.after(1, lambda: setattr(S, '_ora375', False))
            except Exception as e:
                print('[375] play: %s' % e)
            return o(self, *a, **k)
        setattr(S, nome, parte)

    # mentre arriva un tasto, il monitor staccato conta come dentro KaraDom
    import tkinter as tk
    o_top = originale(tk.Misc, 'winfo_toplevel')

    def winfo_toplevel(self):
        w = o_top(self)
        return tk._default_root if _TASTO[0] is not None and str(w) == _TASTO[0] else w
    tk.Misc.winfo_toplevel = winfo_toplevel

    C.toggle_expanded, C.__init__ = toggle_expanded, __init__
    OW.create_tab_monitor = create_tab_monitor
    B.toggle_slider, B.play_brano = toggle_slider, play_brano
    o_sb = originale(C, '_video_sotto_barre')

    def _video_sotto_barre(self, si):
        f = _attivo(self)
        if (f is not None and f.tipo == 'spazio') or getattr(self, '_intero375', False):
            si = False
        return o_sb(self, si)
    C._video_sotto_barre = _video_sotto_barre

    from moduli.engine import KaraokeTextEngine as T
    o_lv = originale(T, '_load_video')

    def _load_video(self, filepath, *a, **k):
        mon = getattr(self, 'monitor_ui', None)
        rete = str(filepath).lower().startswith(('http://', 'https://'))
        if mon is not None:
            try:
                mon._dar375 = 0 if rete else _proporzione(filepath)
                mon._intero375 = _tutto(mon, mon._dar375)
                _segui(mon)
            except Exception as e:
                print('[375] misura: %s' % e)
        x = o_lv(self, filepath, *a, **k)
        if x and mon is not None and rete:
            _guarda_rete(mon, self.vlc_player)
        return x
    T._load_video = _load_video
    try:
        _motore()
    except Exception as e:
        print('[375] motore: %s' % e)
    avvia('play')
    avvia('restart')
    C._ver375 = _VER
    try:
        for m in _principali():
            f = _attivo(m)
            if f is not None:
                m._f375 = None
                f.via()
        _avvio()
        import tkinter as tk
        if getattr(getattr(tk, '_default_root', None), '_karadom_system', None) is not None:
            _tasti()
    except Exception as e:
        print('[375] avvio: %s' % e)
    print('[375] Monitor principale: %s (v%d)' % (_modo(), _VER))
    return True
