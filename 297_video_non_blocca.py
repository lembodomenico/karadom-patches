# 297 - KaraDom Engine: se il disegno del video si inceppa si ferma il video, NON KaraDom

_VER = 2

# [05-12-2026] Utente: "tende a bloccarsi" / "preferisco l'errore anziche' il blocco".
# Diario 04-12 20:25-20:37 (5.3.12, DOMMSI): schermi riordinati -> 2768 errori di disegno del motore, poi alle 20:35
# KaraDom "NON RISPONDE" fermo in tkraise (apertura di una finestra). Causa: la finestrella del video era creata dal
# filo del motore come figlia della finestra di KaraDom; Windows lega i due fili e, se il motore si inceppa, si ferma
# anche KaraDom (riprodotto: D:\Claude\patch297_motore\prova\legame.py).
# Ora la finestrella la crea il filo di KaraDom (che smaltisce sempre i suoi messaggi) e il motore ci disegna soltanto;
# spostamenti senza aspettare (SWP_ASYNCWINDOWPOS), chiusura con WM_CLOSE. Prova: motore fermo 12 s -> KaraDom
# risponde in 0,02 s (prova\nuovo_modo.py). Errori di disegno ripetuti: scritto UNA volta l'errore, il disegnatore
# si rifa' (max 1 volta ogni 3 s), dopo 5 tentativi falliti il video su quello schermo si spegne (errore, non blocco).
# Spegnibile: patch_297=0.

import sys
import time
import threading
import ctypes
import ctypes.wintypes as _wt

_PRONTE = {}            # madre -> finestrella creata dal filo della madre, in attesa che il motore la prenda
_LOCK = threading.Lock()


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_297', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _E():
    return sys.modules.get('moduli.karadom_engine')


_u32 = None


def _user32():
    global _u32
    if _u32 is None:
        u = ctypes.WinDLL('user32', use_last_error=True)
        u.GetWindowThreadProcessId.argtypes = [_wt.HWND, ctypes.c_void_p]
        u.GetWindowThreadProcessId.restype = _wt.DWORD
        u.PostMessageW.argtypes = [_wt.HWND, _wt.UINT, _wt.WPARAM, _wt.LPARAM]
        u.SetWindowPos.argtypes = [_wt.HWND, _wt.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, _wt.UINT]
        u.IsWindow.argtypes = [_wt.HWND]
        u.RedrawWindow.argtypes = [_wt.HWND, ctypes.c_void_p, ctypes.c_void_p, _wt.UINT]
        _u32 = u
    return _u32


def _mio_filo(hwnd):
    try:
        return _user32().GetWindowThreadProcessId(hwnd, None) == ctypes.windll.kernel32.GetCurrentThreadId()
    except Exception:
        return False


def _prepara(madre, rett=None):
    """Nel filo della finestra madre (KaraDom): crea qui la finestrella del video."""
    E = _E()
    try:
        madre = int(madre or 0)
        if not madre or not E.IS_WIN or not _mio_filo(madre):
            return
        if not E._registra_classe():
            return
        u = _user32()
        if rett:
            x, y, w, h = rett
        else:
            r = _wt.RECT()
            u.GetClientRect(madre, ctypes.byref(r))
            x, y, w, h = 0, 0, r.right, r.bottom
        WS = 0x40000000 | 0x10000000 | 0x08000000 | 0x04000000   # CHILD|VISIBLE|DISABLED|CLIPSIBLINGS
        f = E._user32.CreateWindowExW(0x4, E._CLASSE, 'KaraDom video', WS, x, y, max(1, w), max(1, h),
                                      madre, None, E._kernel32.GetModuleHandleW(None), None)
        if not f:
            return
        u.SetWindowPos(f, None, 0, 0, 0, 0, 0x1 | 0x2 | 0x10)             # sopra le altre figlie
        with _LOCK:
            vecchia = _PRONTE.pop(madre, None)
            _PRONTE[madre] = (f, (x, y, w, h))
        if vecchia:
            u.PostMessageW(vecchia[0], 0x10, 0, 0)
    except Exception as e:
        print('[297] finestrella: %s' % e)


def _crea(self):
    """_Uscita.crea (filo del motore): usa la finestrella fatta dal filo di KaraDom, se c'e'."""
    E = _E()
    with _LOCK:
        p = _PRONTE.pop(self.parent, None)
    if not p or not E.IS_WIN or not _user32().IsWindow(p[0]):
        return self._o297_crea()
    f, (x, y, w, h) = p
    self.dpi = E._dpi_come(self.parent)
    self.figlia = f
    self._figlia_altrui = True
    self.dim = (w, h)
    self._pos = (x, y)
    self.win = E._sdl.lib.SDL_CreateWindowFrom(ctypes.c_void_p(f))
    if not self.win:
        E._log('SDL_CreateWindowFrom: %s' % E._sdl.errore())
        self.distruggi()
        return False
    # i messaggi della finestrella li riceve il filo di KaraDom: NON devono passare da SDL (toccherebbe il
    # disegnatore da quel filo mentre il motore disegna = crash). Procedura di Windows e basta; la misura
    # la passa il motore a SDL dal suo filo (segui_misura).
    try:
        u = _user32()
        u.SetWindowLongPtrW.argtypes = [_wt.HWND, ctypes.c_int, ctypes.c_void_p]
        u.SetWindowLongPtrW.restype = ctypes.c_void_p
        self._proc297 = u.SetWindowLongPtrW(f, -4, ctypes.cast(u.DefWindowProcW, ctypes.c_void_p).value)
    except Exception as e:
        E._log('297 procedura: %s' % e)
    ok = self._crea_renderer()
    if ok:
        E._log('finestra video del filo di KaraDom: un inceppo del disegno non blocca KaraDom (297)')
    return ok


class _WINDOWPOS(ctypes.Structure):
    _fields_ = [('hwnd', _wt.HWND), ('hwndInsertAfter', _wt.HWND), ('x', ctypes.c_int), ('y', ctypes.c_int),
                ('cx', ctypes.c_int), ('cy', ctypes.c_int), ('flags', _wt.UINT)]


def _segui_misura(self):
    if not getattr(self, '_figlia_altrui', False):
        return self._o297_segui()
    E = _E()
    u = _user32()
    E._dpi_usa(getattr(self, 'dpi', None))
    x, y, w, h = self._zona()
    if (w, h) != self.dim or (x, y) != getattr(self, '_pos', (0, 0)):
        self.dim, self._pos = (w, h), (x, y)
        # SWP_NOZORDER|SWP_NOACTIVATE|SWP_ASYNCWINDOWPOS: non si aspetta il filo di KaraDom
        u.SetWindowPos(self.figlia, None, x, y, max(1, w), max(1, h), 0x4 | 0x10 | 0x4000)
    # quando la finestrella ha davvero la misura nuova, lo si dice a SDL da QUESTO filo (la sua procedura
    # chiamata qui), cosi' il disegnatore si adegua nel filo che disegna
    r = _wt.RECT()
    u.GetClientRect(self.figlia, ctypes.byref(r))
    vista = (r.right, r.bottom)
    if vista != getattr(self, '_vista297', None) and getattr(self, '_proc297', None):
        self._vista297 = vista
        wp = _WINDOWPOS(self.figlia, None, x, y, r.right, r.bottom, 0x4 | 0x10)
        c = u.CallWindowProcW
        c.argtypes = [ctypes.c_void_p, _wt.HWND, _wt.UINT, _wt.WPARAM, ctypes.c_void_p]
        c.restype = ctypes.c_ssize_t
        c(self._proc297, self.figlia, 0x0047, 0, ctypes.byref(wp))     # WM_WINDOWPOSCHANGED
        c(self._proc297, self.figlia, 0x0005, 0, (r.bottom << 16) | (r.right & 0xFFFF))   # WM_SIZE


def _distruggi(self):
    if not getattr(self, '_figlia_altrui', False):
        return self._o297_distruggi()
    f, self.figlia = self.figlia, None          # la finestrella non e' nostra: niente DestroyWindow da qui
    try:
        self._o297_distruggi()                  # texture, disegnatore, finestra SDL
    finally:
        u = _user32()
        if f and u.IsWindow(f):
            u.PostMessageW(f, 0x10, 0, 0)       # WM_CLOSE: la chiude il filo di KaraDom
        if u.IsWindow(self.parent):
            u.RedrawWindow(self.parent, None, None, 0x1 | 0x4 | 0x80)   # senza UPDATENOW: non si aspetta


def _rifai_disegnatore(self):
    E = _E()
    lib = E._sdl.lib
    try:
        m = getattr(self, '_marchio', None)
        if m is not None and m[1]:
            lib.SDL_DestroyTexture(m[1])
        self._marchio = None
        for st in getattr(self, '_strati', {}).values():
            if st.get('tex'):
                lib.SDL_DestroyTexture(st['tex'])
        self._strati = {}
        if self.tex:
            lib.SDL_DestroyTexture(self.tex)
        if self.ren:
            lib.SDL_DestroyRenderer(self.ren)
    except Exception:
        pass
    self.tex = self.ren = None
    self.tex_fmt, self.tex_wh, self.ultimo_id = None, (0, 0), -1
    return self._crea_renderer()


def _protetto(nome):
    def fn(self, *a, **k):
        if getattr(self, '_spento297', False) or self.ren is None:
            return None
        try:
            r = getattr(self, nome)(*a, **k)
            self._err297 = 0
            return r
        except Exception as e:
            E = _E()
            n = getattr(self, '_err297', 0) + 1
            self._err297 = n
            tot = getattr(self, '_tot297', 0) + 1
            self._tot297 = tot
            if tot == 1 or tot % 200 == 0:
                E._log('ERRORE disegno video (%d): %s' % (tot, e))
            if time.monotonic() - getattr(self, '_rifatto297', 0) >= 3.0:
                self._rifatto297 = time.monotonic()
                self._tent297 = getattr(self, '_tent297', 0) + 1
                if self._tent297 > 5:
                    self._spento297 = True
                    self.morta = True
                    E._log('ERRORE: video spento su questo schermo dopo 5 tentativi; KaraDom continua (297)')
                    return None
                ok = _rifai_disegnatore(self)
                E._log('disegnatore rifatto dopo un errore (tentativo %d): %s' % (self._tent297, 'ok' if ok else 'no'))
            return None
    return fn


def _imposta_finestra(self, h):
    if int(h or 0) != self._hwnd:
        _prepara(h)
    return self._o297_imposta(h)


def _misc_init(self, madre, rett=None):
    _prepara(madre, tuple(rett) if rett else None)
    return self._o297_init(madre, rett)


def _in_cima(self):
    u = self._uscita
    if u is not None and getattr(u, '_figlia_altrui', False):
        try:
            _user32().SetWindowPos(u.figlia, None, 0, 0, 0, 0, 0x1 | 0x2 | 0x10 | 0x4000)
        except Exception:
            pass
        return
    return self._o297_in_cima()


def _metti(C, nome, nuova, salva):
    if salva not in C.__dict__:
        setattr(C, salva, C.__dict__[nome])
    setattr(C, nome, nuova)


# [05-12-2026] Utente: "applica tutte le patch anche agli altri con la versione 5.3.12": oltre ai PC del titolare
# vale per tutti i KaraDom 5.3.12.
def _versione_5312():
    for dove, come in (('moduli.versione', 'APP_VERSION'), ('moduli.ui', 'APP_VERSION'),
                       ('moduli.updater', 'CURRENT_VERSION')):
        try:
            v = str(getattr(__import__(dove, fromlist=[come]), come) or '')
            if v:
                return tuple(int(x) for x in v.strip().split('.')[:3] if x.isdigit()) >= (5, 3, 12)
        except Exception:
            continue
    return False


def apply():
    if not _versione_5312():
        return False                 # solo KaraDom 5.3.12
    if _spenta():
        return False
    E = _E()
    if E is None:
        try:
            from moduli import karadom_engine as E
        except Exception as e:
            print('[297] motore non trovato: %s' % e)
            return False
    if not getattr(E, 'IS_WIN', False):
        return False
    U = E._Uscita
    if getattr(U, '_ver297', None) != _VER:
        _metti(U, 'crea', _crea, '_o297_crea')
        _metti(U, 'segui_misura', _segui_misura, '_o297_segui')
        _metti(U, 'distruggi', _distruggi, '_o297_distruggi')
        _metti(U, 'disegna', _protetto('_o297_disegna'), '_o297_disegna')
        _metti(U, 'disegna_strati', _protetto('_o297_strati'), '_o297_strati')
        U._ver297 = _VER
    M = E.MediaPlayer
    if getattr(M, '_ver297', None) != _VER:
        _metti(M, '_imposta_finestra', _imposta_finestra, '_o297_imposta')
        M._ver297 = _VER
    X = getattr(E, 'Miscelatore', None)
    if X is not None and getattr(X, '_ver297', None) != _VER:
        _metti(X, '__init__', _misc_init, '_o297_init')
        _metti(X, 'in_cima', _in_cima, '_o297_in_cima')
        X._ver297 = _VER
    print('[297] video: finestrella del filo di KaraDom, un inceppo del disegno non blocca KaraDom')
    return True

# [05-12-2026] Utente: 'fallo per tutti, dalla 12 in poi': vale dalla 5.3.12 in poi.
