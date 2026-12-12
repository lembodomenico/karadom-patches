# 320 - playlist senza tutto il disco

import os
import sys

_VER = 1
A_CALDO = True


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


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_320', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _k(p):
    p = os.path.normcase(os.path.normpath(str(p or '')))
    return p.rstrip('\\/') if len(p) > 3 else p


def _dentro(figlio, padre):
    if figlio == padre:
        return True
    if not padre.endswith(os.sep):
        padre += os.sep
    return figlio.startswith(padre)


def _preferiti():
    try:
        from moduli.database import Database
    except Exception:
        try:
            from moduli import libreria
            Database = libreria.Database
        except Exception:
            return []
    try:
        return [p.get('path') for p in (Database.get_preferiti() or []) if p.get('path')]
    except Exception:
        return []


def _scegli(self, cartella):
    kc = _k(cartella)
    prefs = [(p, _k(p)) for p in _preferiti()]
    if any(_dentro(kc, kp) for _, kp in prefs):
        return None
    conta = {}
    for b in (getattr(self, 'brani_playlist_correnti', None) or []):
        p = b.get('path', '') if isinstance(b, dict) else ''
        if not p:
            continue
        kb = _k(p)
        for vero, kp in prefs:
            if _dentro(kb, kp):
                conta[vero] = conta.get(vero, 0) + 1
                break
    if conta:
        return max(conta.items(), key=lambda x: x[1])[0]
    sotto = [vero for vero, kp in prefs if _dentro(kp, kc)]
    if sotto:
        return sotto[0]
    return ''


def _da_playlist(self):
    if getattr(self, '_pl320', False):
        return True
    try:
        f = sys._getframe(2)
    except Exception:
        return False
    for _ in range(6):
        if f is None:
            break
        if f.f_code.co_name == 'on_playlist_select' or '140' in os.path.basename(f.f_code.co_filename):
            return True
        f = f.f_back
    return False


def apply():
    if not _versione_5312() or _spenta():
        return False
    import moduli.libreria as lib
    C = getattr(lib, 'LibreriaSlider', None)
    if C is None or not hasattr(C, 'carica_brani') or not hasattr(C, 'on_playlist_select'):
        return False
    if getattr(C, '_ver320', None) == _VER:
        return True
    car0 = getattr(C, '_o320_carica', None) or C.carica_brani
    sel0 = getattr(C, '_o320_select', None) or C.on_playlist_select
    C._o320_carica, C._o320_select = car0, sel0

    def on_playlist_select(self, *a, **k):
        self._pl320 = True
        self._pa320 = getattr(self, 'percorso_attivo', None)
        try:
            return sel0(self, *a, **k)
        finally:
            self._pl320 = False

    def carica_brani(self, cartella, forza=False, *a, **k):
        if not forza and _da_playlist(self):
            try:
                nuova = _scegli(self, cartella)
            except Exception as e:
                nuova = None
                print('[320] %s' % e)
            if nuova is not None:
                if _k(getattr(self, 'percorso_attivo', '')) == _k(cartella):
                    self.percorso_attivo = nuova or getattr(self, '_pa320', None) or self.percorso_attivo
                print('[320] playlist: niente %s, carico %s' % (cartella, nuova or 'niente'))
                if not nuova:
                    return None
                cartella = nuova
        return car0(self, cartella, forza, *a, **k)

    C.on_playlist_select = on_playlist_select
    C.carica_brani = carica_brani
    C._ver320 = _VER
    print('[320] playlist: si carica il preferito dei suoi brani, mai un disco intero')
    return True


def revert():
    try:
        import moduli.libreria as lib
        C = lib.LibreriaSlider
        if getattr(C, '_o320_carica', None):
            C.carica_brani = C._o320_carica
            C.on_playlist_select = C._o320_select
            C._ver320 = None
            return True
    except Exception:
        pass
    return False


try:
    apply()
except Exception as _e:
    print('patch 320: %s' % _e)
