# 304 - CDG disegnato dalla scheda video (come Karaoke 5): niente piu' fermi della finestra durante i CDG

_VER = 1
A_CALDO = True

# [05-12-2026] Prova su DOMMSI (Mariella Nava - Per Amore, MP3+CDG, due monitor): durante il CDG la finestra di
# KaraDom e' occupata al 55-72% e si ferma fino a 6 s (SPIA-FREEZE dentro show_cdg_frame -> PhotoImage.paste):
# ogni fotogramma veniva ingrandito a tutto schermo dal processore e ricopiato in Tk, due volte (principale e pubblico).
# Karaoke 5 lo fa fare alla scheda video. Ora anche KaraDom: il fotogramma piccolo del CDG (300x216) va al motore
# (KaraDom Engine, Direct3D) che lo ingrandisce sulla scheda video; Tk non disegna piu' niente.
# Se il motore non c'e' o non riesce a disegnare (3 tentativi), si torna al disegno di prima (Tk) da solo.
# Vale dalla 5.3.12 in poi. Spegnibile: patch_304=0.

import ctypes
import threading
import time


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_304', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _da_5312():
    for dove, come in (('moduli.versione', 'APP_VERSION'), ('moduli.ui', 'APP_VERSION'),
                       ('moduli.updater', 'CURRENT_VERSION')):
        try:
            v = str(getattr(__import__(dove, fromlist=[come]), come) or '')
            if v:
                return tuple(int(x) for x in v.strip().split('.')[:3] if x.isdigit()) >= (5, 3, 12)
        except Exception:
            continue
    return False


def _E():
    try:
        from moduli import karadom_engine as E
        return E
    except Exception:
        return None


def _sistema():
    try:
        import tkinter
        r = getattr(tkinter, '_default_root', None)
        return getattr(r, '_karadom_system', None) if r is not None else None
    except Exception:
        return None


def _log(m):
    E = _E()
    try:
        E._log('[304] %s' % m)
    except Exception:
        print('[304] %s' % m)


class CdgSchermo:
    """Finestrella del motore sopra la tela del CDG: disegna il fotogramma 300x216 ingrandito dalla scheda video."""

    def __init__(self, hwnd):
        self.E = _E()
        self.hwnd = int(hwnd)
        self.u = None
        self.tex = None
        self.dati = None           # (id, bytes RGBA, w, h)
        self.mostrato = -1
        self.attiva = True
        self.morta = False
        self.nascosta = False
        self.errori = 0
        self.t_err = 0.0
        self.presentati = 0
        sch = self.E._lo_schermo() if self.E else None
        if sch is None:
            raise RuntimeError('schermo del motore non disponibile')
        self.sch = sch
        sch.chiedi(lambda: sch.lettori.append(self))

    # filo di Tk
    def metti(self, pil, n=[0]):
        im = pil if pil.mode == 'RGBA' else pil.convert('RGBA')
        n[0] += 1
        self.dati = (n[0], im.tobytes(), im.width, im.height)
        self.attiva = True
        self.sch.sveglia.set()

    def chiudi(self):
        self.attiva = False
        self.morta = True
        self.sch.sveglia.set()

    # filo del motore
    def _butta(self):
        lib = self.E._sdl.lib
        try:
            if self.tex:
                lib.SDL_DestroyTexture(self.tex)
        except Exception:
            pass
        self.tex = None
        self.mostrato = -1
        u, self.u = self.u, None
        if u is not None:
            try:
                u.distruggi()
            except Exception:
                pass

    def _disegna_ora(self):
        try:
            return self._disegna()
        except Exception as e:
            self.errori += 1
            if self.errori == 1 or self.errori % 200 == 0:
                _log('errore disegno CDG (%d): %s' % (self.errori, e))
            ora = time.monotonic()
            if ora - self.t_err >= 1.0:
                self.t_err = ora
                self._tent = getattr(self, '_tent', 0) + 1
                self._butta()
                if self._tent > 3:
                    _log('CDG: la scheda video non disegna, si torna al disegno di prima')
                    self.morta = True
            return 0.05

    def _disegna(self):
        E = self.E
        lib = E._sdl.lib
        if self.morta:
            self._butta()
            try:
                self.sch.lettori.remove(self)
            except ValueError:
                pass
            return None
        s = _sistema()
        suona = s is None or (getattr(s, 'is_cdg', False) and getattr(s, 'is_playing', False))
        if not self.attiva or not suona or self.dati is None:
            if not suona:
                self.dati = None                         # brano finito: il prossimo CDG non mostra il vecchio
            if self.u is not None and not self.nascosta:
                E._user32.ShowWindow(self.u.figlia, 0)
                self.nascosta = True
                self.mostrato = -1
            return 0.05
        if self.u is None:
            u = E._Uscita(self.hwnd)
            if not u.crea():
                self.morta = True
                return None
            self.u = u
            self.nascosta = False
        if self.nascosta:
            E._user32.ShowWindow(self.u.figlia, 8)          # SW_SHOWNA
            self.nascosta = False
        u = self.u
        if not u.viva():
            self.morta = True
            return None
        cambio = u.segui_misura() or False
        n, b, w, h = self.dati
        W, H = ctypes.c_int(), ctypes.c_int()
        lib.SDL_GetRendererOutputSize(u.ren, ctypes.byref(W), ctypes.byref(H))
        if n == self.mostrato and (W.value, H.value) == getattr(self, '_wh', None):
            return 0.05
        if self.tex is None or getattr(self, '_tex_wh', None) != (w, h):
            if self.tex:
                lib.SDL_DestroyTexture(self.tex)
            self.tex = lib.SDL_CreateTexture(u.ren, E._SDL.PIXELFORMAT_ABGR8888, 1, w, h)   # STREAMING
            self._tex_wh = (w, h)
            if not self.tex:
                raise RuntimeError('texture CDG non creata: %s' % E._sdl.errore())
        if n != self.mostrato:
            lib.SDL_UpdateTexture(self.tex, None, b, w * 4)
        lib.SDL_SetRenderDrawColor(u.ren, 0, 0, 0, 255)
        lib.SDL_RenderClear(u.ren)
        dst = E._adatta(w, h, W.value, H.value)
        lib.SDL_RenderCopy(u.ren, self.tex, None, ctypes.byref(dst))
        if u.foto_richiesta:
            u._salva_foto(u.foto_richiesta)
            u.foto_richiesta = None
        lib.SDL_RenderPresent(u.ren)
        self.mostrato = n
        self._wh = (W.value, H.value)
        self.presentati += 1
        self.errori = 0
        self._tent = 0
        return 0.05


def show_cdg_frame(self, pil_image):
    """CDG alla scheda video (patch 304); se non si puo', il disegno di prima."""
    if getattr(self, '_cdg304_no', False):
        return self._o304_show(pil_image)
    try:
        if self.text_widget.winfo_viewable() or not self.video_canvas.winfo_ismapped():
            self._o304_show(pil_image)           # cambio di disposizione testo -> tela (una volta)
        c = getattr(self, '_cdg304', None)
        if c is not None and c.morta:
            self._cdg304_no = True
            self._cdg304 = None
            return self._o304_show(pil_image)
        if c is None:
            c = self._cdg304 = CdgSchermo(self.video_canvas.winfo_id())
            _log('CDG disegnato dalla scheda video su %s' % getattr(self, 'monitor_type', '?'))
        c.metti(pil_image)
    except Exception as e:
        _log('CDG alla scheda video non possibile: %s' % e)
        self._cdg304_no = True
        return self._o304_show(pil_image)


def apply():
    if _spenta() or not _da_5312():
        return False
    E = _E()
    if E is None or not getattr(E, 'IS_WIN', False):
        return False
    try:
        from moduli import monitor as M
    except Exception as e:
        print('[304] monitor non trovato: %s' % e)
        return False
    C = M.KaraokeMonitor
    if getattr(C, '_ver304', None) != _VER:
        if '_o304_show' not in C.__dict__:
            C._o304_show = C.__dict__['show_cdg_frame']
        C.show_cdg_frame = show_cdg_frame
        C._ver304 = _VER
    print('[304] CDG disegnato dalla scheda video (come Karaoke 5)')
    return True
