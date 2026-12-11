# 326 - DJ: KaraDom non aspetta piu' la finestra di Mixxx

import ctypes
import ctypes.wintypes as W
import sys
import threading
import time

_VER = 1
A_CALDO = True
_ATTESA_MS = 300

# [11-12-2026] Serata: aprendo il DJ KaraDom e' rimasto fermo 10,5 s (Windows: NON RISPONDE, monitor pubblico
# fermo). Radiografia 305: karadom_dj._lento > _sistema_finestra_mixxx. Ogni secondo la finestra di KaraDom
# manda a Mixxx SetWindowTextW e SendMessageW(WM_SETICON) e ASPETTA la risposta: se Mixxx e' occupato
# (avvio, carico brano, analisi) KaraDom si ferma con lui. Ora quei messaggi hanno un tetto di 0,3 s
# (SendMessageTimeout ABORTIFHUNG): se Mixxx non risponde si riprova al giro dopo, KaraDom non si ferma.


def _log(s):
    try:
        print('[326] %s' % s, flush=True)
    except Exception:
        pass


def _da_5312():
    for dove, come in (('moduli.versione', 'APP_VERSION'), ('moduli.ui', 'APP_VERSION'),
                       ('moduli.updater', 'CURRENT_VERSION')):
        try:
            v = str(getattr(__import__(dove, fromlist=[come]), come) or '')
            if v:
                p = tuple(int(x) for x in v.split('.')[:3])
                return p >= (5, 3, 12)
        except Exception:
            continue
    return False


_u = ctypes.WinDLL('user32', use_last_error=True)
_SMT = _u.SendMessageTimeoutW
_SMT.argtypes = [W.HWND, W.UINT, W.WPARAM, ctypes.c_void_p, W.UINT, W.UINT, ctypes.POINTER(ctypes.c_size_t)]
_SMT.restype = ctypes.c_size_t
_SMTO = 0x0002


class _User32Paziente(object):
    """Come user32, ma i messaggi alle finestre di un altro programma non aspettano piu' di 0,3 s."""
    _v326 = _VER

    def __init__(self, vero):
        self._vero = vero
        self._muta = {}          # finestra -> fino a quando non le si scrive (non rispondeva)

    def _manda(self, h, msg, wp, lp):
        ora = time.monotonic()
        if self._muta.get(h, 0) > ora:
            return 0
        r = ctypes.c_size_t(0)
        if not _SMT(h, msg, wp, lp, _SMTO, _ATTESA_MS, ctypes.byref(r)):
            if ctypes.get_last_error() in (1460, 0):          # tempo scaduto / finestra appesa
                self._muta[h] = ora + 5.0
            return 0
        return r.value or 1

    def __getattr__(self, nome):
        return getattr(self._vero, nome)

    def SendMessageW(self, h, msg, wp, lp):
        try:
            lp = ctypes.c_void_p(lp if isinstance(lp, int) else (lp.value if hasattr(lp, 'value') else None))
        except Exception:
            pass
        return self._manda(h, msg, wp, lp)

    def SetWindowTextW(self, h, testo):
        buf = ctypes.create_unicode_buffer(str(testo))
        return 1 if self._manda(h, 0x000C, 0, ctypes.cast(buf, ctypes.c_void_p)) else 0


def _sistema(KD):
    u = getattr(KD, 'u32', None)
    if u is None or getattr(u, '_v326', None) == _VER:
        return False
    vero = getattr(u, '_vero', u)
    KD.u32 = _User32Paziente(vero)
    _log('DJ: i messaggi a Mixxx non fermano piu\' KaraDom (tetto %d ms)' % _ATTESA_MS)
    return True


def apply():
    if sys.platform != 'win32' or not _da_5312():
        return False
    try:
        from moduli.database import Database
        if str(Database.get_config('patch_326', '1')).strip() in ('0', 'no', 'off'):
            return False
    except Exception:
        pass
    KD = sys.modules.get('moduli.karadom_dj')
    if KD is not None:
        _sistema(KD)
    if not getattr(sys, '_sorveglia326', False):
        sys._sorveglia326 = True

        def sorveglia():
            while True:
                time.sleep(1.0)
                try:
                    K = sys.modules.get('moduli.karadom_dj')
                    if K is not None:
                        _sistema(K)
                except Exception as e:
                    _log('non riuscita: %s' % e)
        threading.Thread(target=sorveglia, daemon=True, name='DJ-sorveglia-326').start()
    return True


def revert():
    return False
