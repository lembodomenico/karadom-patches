# 326 - # 326 - DJ: KaraDom non aspetta piu' la finestra di Mixxx

import ctypes
import ctypes.wintypes as W
import sys
import threading
import time

_VER = 2
A_CALDO = True
_ATTESA_MS = 300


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
    _v326 = _VER

    def __init__(self, vero):
        self._vero = vero
        self._muta = {}

    def _manda(self, h, msg, wp, lp):
        ora = time.monotonic()
        if self._muta.get(h, 0) > ora:
            return 0
        r = ctypes.c_size_t(0)
        if not _SMT(h, msg, wp, lp, _SMTO, _ATTESA_MS, ctypes.byref(r)):
            if ctypes.get_last_error() in (1460, 0):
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


def _icone_subito(self, pid):
    KD = sys.modules.get('moduli.karadom_dj')
    vero = getattr(KD.u32, '_vero', KD.u32)
    IMG, LR = 1, 0x10
    icone = (vero.LoadImageW(None, KD.ICONA, IMG, 16, 16, LR), vero.LoadImageW(None, KD.ICONA, IMG, 48, 48, LR))
    posta = _u.PostMessageW
    posta.argtypes = [W.HWND, W.UINT, W.WPARAM, ctypes.c_void_p]
    classe, nomi, mandata = set(), set(), {}
    fine = time.time() + 40
    while time.time() < fine:
        try:
            ora = time.time()
            for h, nome in KD.finestre_mixxx(pid, tutte=True):
                if h not in classe:
                    classe.add(h)
                    try:
                        KD.id_applicazione(h)
                    except Exception:
                        pass
                    vero.SetClassLongPtrW(h, -14, icone[1])
                    vero.SetClassLongPtrW(h, -34, icone[0])
                if not _u.IsWindowVisible(h):
                    continue
                r = ctypes.c_size_t(0)
                ok = _SMT(h, 0x7F, 1, None, _SMTO, 30, ctypes.byref(r))
                if (not ok or r.value != icone[1]) and ora - mandata.get(h, 0) > 0.2:
                    mandata[h] = ora
                    posta(h, 0x80, 0, icone[0])
                    posta(h, 0x80, 1, icone[1])
                if h not in nomi and (nome == 'Mixxx' or nome.endswith('Mixxx')):
                    nomi.add(h)
                    t = KD.TITOLO if nome == 'Mixxx' else nome.replace('Mixxx', KD.TITOLO)
                    buf = ctypes.create_unicode_buffer(t)
                    _SMT(h, 0x000C, 0, ctypes.cast(buf, ctypes.c_void_p), _SMTO, 200, ctypes.byref(r))
        except Exception as e:
            _log('icona: %s' % e)
        time.sleep(0.02)

def _sistema(KD):
    u = getattr(KD, 'u32', None)
    if u is None or getattr(u, '_v326', None) == _VER:
        return False
    vero = getattr(u, '_vero', u)
    KD.u32 = _User32Paziente(vero)
    _log('DJ: i messaggi a Mixxx non fermano piu\' KaraDom (tetto %d ms)' % _ATTESA_MS)
    try:
        if _chi_si() and getattr(KD, 'App', None) is not None and hasattr(KD.App, '_icone_subito'):
            KD.App._icone_subito = _icone_subito
            _log('DJ: icona KaraDom anche quando Mixxx mostra la finestra (v%d)' % _VER)
    except Exception as e:
        _log('icona non agganciata: %s' % e)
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
