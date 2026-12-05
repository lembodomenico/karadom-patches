# 301 - Video finito: la finestra del video si nasconde (CDG e altro tornano visibili sotto)

_VER = 1
A_CALDO = True

# [05-12-2026] Utente: CDG nero su tutti e due i monitor ("e' un difetto").
# Prova su DOMMSI: MP4 (Hey Baby) e poi MP3+CDG (Mariella Nava - Per Amore): le finestre del video del KaraDom Engine
# (principale e pubblico) restano VISIBILI e nere sopra lo schermo; il CDG viene disegnato da Tk sotto e non si vede.
# Con VLC (5.3.11) allo stop la finestra del video spariva. Ora: allo stop (fotogramma nero) la finestra del video
# si nasconde; al primo fotogramma vero del brano dopo ricompare. ShowWindowAsync: non aspetta il filo di KaraDom.
# Vale dalla 5.3.12 in poi. Spegnibile: patch_301=0.

import ctypes


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_301', '1')).strip() in ('0', 'no', 'off')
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


_u32 = None


def _mostra(h, si):
    global _u32
    try:
        if _u32 is None:
            _u32 = ctypes.WinDLL('user32')
            _u32.ShowWindowAsync.argtypes = [ctypes.c_void_p, ctypes.c_int]
        _u32.ShowWindowAsync(h, 8 if si else 0)      # SW_SHOWNA / SW_HIDE
    except Exception:
        pass


def _disegna(self, fr, *a, **k):
    r = self._o301_disegna(fr, *a, **k)
    try:
        f = getattr(self, 'figlia', None)
        if f:
            if fr is None:
                if not getattr(self, '_nascosta301', False):
                    _mostra(f, False)
                    self._nascosta301 = True
            elif getattr(self, '_nascosta301', False):
                _mostra(f, True)
                self._nascosta301 = False
    except Exception:
        pass
    return r


def apply():
    if _spenta() or not _da_5312():
        return False
    try:
        from moduli import karadom_engine as E
    except Exception as e:
        print('[301] motore non trovato: %s' % e)
        return False
    if not getattr(E, 'IS_WIN', False):
        return False
    U = E._Uscita
    if getattr(U, '_ver301', None) != _VER:
        if '_o301_disegna' not in U.__dict__:
            U._o301_disegna = U.__dict__['disegna']
        U.disegna = _disegna
        U._ver301 = _VER
    print('[301] video finito: la sua finestra si nasconde (CDG e testo visibili sotto)')
    return True
