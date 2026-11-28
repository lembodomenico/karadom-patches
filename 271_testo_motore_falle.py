# 271 - testo karaoke del motore: niente righe di brani vecchi, font giusto, niente Tk dal filo del disegno,
#        testo sopra il video che non usa immagini di una finestra gia' chiusa

import threading

_VER = 1

# [28-11-2026] Falle trovate in moduli/testo_motore.py e moduli/karadom_engine.py (_AssKaraoke):
#  1) Lavagna._riga: le immagini delle righe stanno in cache con chiave (id(M), riga, px). Il modello M cambia a
#     ogni brano (e a ogni cambio di misura): quello vecchio muore e il suo indirizzo viene RIUSATO da un modello
#     nuovo -> la riga N del brano nuovo prende l'immagine della riga N di un brano vecchio (testo sbagliato a
#     schermo). La cache si svuotava solo a 200 voci: righe di brani vecchi tenute nella scheda video.
#     -> al cambio di modello si buttano le immagini del modello di prima (filo del disegno).
#  2) Lavagna._font: cache per sola misura -> cambiando famiglia del font restava il font di prima. E leggeva
#     self.M (puo' essere gia' il modello nuovo) invece del modello che si sta disegnando.
#     -> cache per (file del font, misura), file del modello che si disegna.
#  3) _rgb: per un colore non '#rrggbb' chiamava Tk dal filo del disegno (si ferma se la finestra e' occupata).
#     -> colore risolto con PIL; Tk solo dal filo di Tk; i colori del modello risolti quando lo si costruisce.
#  4) _AssKaraoke (testo sopra il video): le immagini delle righe restano in cache quando la finestra del video
#     viene rifatta (set_hwnd, monitor riaperto): il disegnatore vecchio muore con le sue immagini, la cache tiene
#     indirizzi morti e li usa sul disegnatore nuovo. -> le immagini si buttano PRIMA che muoia il disegnatore,
#     e se cambia disegnatore si rifanno.


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_271', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _log(m):
    try:
        print('[271] %s' % m)
    except Exception:
        pass


_COL = {}


def _rgb(c):
    c = str(c).strip()
    if c.startswith('#') and len(c) == 7:
        try:
            return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))
        except ValueError:
            pass
    v = _COL.get(c)
    if v is not None:
        return v
    try:
        from PIL import ImageColor
        v = tuple(ImageColor.getrgb(c)[:3])
    except Exception:
        v = None
    if v is None and threading.current_thread() is threading.main_thread():
        try:
            import tkinter
            r = tkinter._default_root.winfo_rgb(c)
            v = tuple(x // 256 for x in r)
        except Exception:
            v = None
    if v is None:
        return (255, 255, 255)
    _COL[c] = v
    return v


def _esa(c, tw=None):
    """Colore -> '#rrggbb' (dal filo di Tk: puo' usare Tk)."""
    s = str(c or '').strip()
    if s.startswith('#') and len(s) == 7:
        return s
    try:
        r = tw.winfo_rgb(s) if tw is not None else None
        if r:
            v = tuple(x // 256 for x in r)
            _COL[s] = v
            return '#%02x%02x%02x' % v
    except Exception:
        pass
    return '#%02x%02x%02x' % _rgb(s)


def _installa_testo(T):
    L = T.Lavagna
    o_modello = T.costruisci_modello

    def costruisci_modello(mon, sistema):
        M = o_modello(mon, sistema)
        if M is not None:
            tw = getattr(mon, 'text_widget', None)
            for n in ('col_n', 'col_h', 'fondo'):
                try:
                    setattr(M, n, _esa(getattr(M, n), tw))
                except Exception:
                    pass
        return M

    def _cambio(self, M):
        if getattr(self, '_m271', None) is not M:
            if self.tex or self.sfondo:
                self._svuota()
            self._m271 = M                 # tenuto vivo: il suo indirizzo non puo' passare a un altro modello
        self._ff271 = getattr(M, 'font_file', None)

    o_riga = L._riga
    o_sfondo = L._disegna_sfondo

    def _riga(self, ren, M, i, k):
        _cambio(self, M)
        return o_riga(self, ren, M, i, k)

    def _disegna_sfondo(self, ren, M, W, H):
        _cambio(self, M)
        return o_sfondo(self, ren, M, W, H)

    def _font(self, px):
        ff = getattr(self, '_ff271', None) or self.M.font_file
        f = self.fonts.get((ff, px))
        if f is None:
            from PIL import ImageFont
            f = ImageFont.truetype(ff, px)
            if len(self.fonts) > 60:
                self.fonts.clear()
            self.fonts[(ff, px)] = f
        return f

    T._o271_costruisci_modello = o_modello
    T.costruisci_modello = costruisci_modello
    T._o271_rgb = T._rgb
    T._rgb = _rgb
    L._o271_riga, L._o271_disegna_sfondo, L._o271_font = o_riga, o_sfondo, L._font
    L._riga, L._disegna_sfondo, L._font = _riga, _disegna_sfondo, _font


def _installa_ass(E):
    import weakref
    A, U = E._AssKaraoke, E._Uscita
    vivi = weakref.WeakSet()
    o_imm, o_lib, o_dis = A._immagini, A.libera, U.distruggi

    def _immagini(self, ren, ev, scala):
        prima = getattr(self, '_ren271', None)
        if prima is not None and prima != ren:
            o_lib(self)                    # immagini di un altro disegnatore: si rifanno su questo
        self._ren271 = ren
        vivi.add(self)
        return o_imm(self, ren, ev, scala)

    def libera(self):
        try:
            return o_lib(self)
        finally:
            self._ren271 = None

    def distruggi(self):
        ren = getattr(self, 'ren', None)
        if ren:
            for a in list(vivi):
                try:
                    if getattr(a, '_ren271', None) == ren:
                        o_lib(a)           # PRIMA che muoia il disegnatore, finche' le immagini sono valide
                        a._ren271 = None
                except Exception:
                    pass
        return o_dis(self)

    A._o271_immagini, A._o271_libera, U._o271_distruggi = o_imm, o_lib, o_dis
    A._immagini, A.libera, U.distruggi = _immagini, libera, distruggi
    E._vivi271 = vivi


def apply():
    if _spenta():
        return False
    fatte = []
    try:
        import moduli.testo_motore as T
        if getattr(T, '_ver271', None) != _VER:
            L = getattr(T, 'Lavagna', None)
            if L is not None and all(hasattr(L, n) for n in ('_riga', '_disegna_sfondo', '_font', '_svuota')) \
                    and hasattr(T, 'costruisci_modello') and hasattr(T, '_rgb'):
                _installa_testo(T)
                T._ver271 = _VER
                fatte.append('testo')
            else:
                _log('testo_motore diverso: non tocco niente')
    except Exception as e:
        _log('testo: %s' % e)
    try:
        import moduli.karadom_engine as E
        if getattr(E, '_ver271', None) != _VER:
            if hasattr(E, '_AssKaraoke') and hasattr(E, '_Uscita') and \
                    all(hasattr(E._AssKaraoke, n) for n in ('_immagini', 'libera')) and hasattr(E._Uscita, 'distruggi'):
                _installa_ass(E)
                E._ver271 = _VER
                fatte.append('testo sopra il video')
            else:
                _log('motore diverso: non tocco niente')
    except Exception as e:
        _log('motore: %s' % e)
    if fatte:
        _log('righe e font giusti a ogni brano, niente immagini vecchie (%s)' % ', '.join(fatte))
    return True


def revert():
    return False


try:
    apply()
except Exception as _e:
    print('patch 271: %s' % _e)
