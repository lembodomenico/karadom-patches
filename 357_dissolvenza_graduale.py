# 357 - dissolvenza graduale

A_CALDO = True
_VER = 1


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
        return str(Database.get_config('patch_357', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _bass():
    import ctypes
    import moduli.bass_engine as be
    b = be._lib.bass
    leggi, scivola = b['BASS_ChannelGetAttribute'], b['BASS_ChannelSlideAttribute']     # copie mie: non cambio quelle di KaraDom
    leggi.argtypes = [ctypes.c_uint32, ctypes.c_uint32, ctypes.POINTER(ctypes.c_float)]
    scivola.argtypes = [ctypes.c_uint32, ctypes.c_uint32, ctypes.c_float, ctypes.c_uint32]
    return leggi, scivola


def _arma(e):
    """Da dove parte la dissolvenza: il volume che si sente adesso (l'expander software ne ha uno suo)."""
    import ctypes
    st, g = getattr(e, '_stream', 0), float(getattr(e, '_master_gain', 0) or 0)
    if not st or g <= 0 or getattr(e, '_g357', None):
        return False
    leggi, scivola = _bass()
    v = ctypes.c_float(-1.0)
    if not leggi(st, 2, ctypes.byref(v)) or v.value <= 0:
        return False
    e._g357 = (st, v.value / g, scivola)
    return True


def apply():
    if _spenta() or not _versione_5312():
        return False
    import moduli.bass_engine as be
    import moduli.system as sy
    E, S = be.BassEngine, sy.KaraokeMonitorSystem
    if getattr(S, '_ver357', None) == _VER:
        return True
    if '_o357_applica' not in E.__dict__:
        E._o357_applica = E._apply_volume
    if '_o357_fade' not in S.__dict__:
        S._o357_fade = S.fade_out

    def _apply_volume(self):
        q = getattr(self, '_g357', None)
        if q and q[0] == self._stream:
            # da un gradino al successivo si scivola, senza scatti
            if q[2](q[0], 2, max(0.0, min(1.0, self._master_gain * q[1])), 80):
                return None
        return self._o357_applica()

    def fade_out(self, *a, **k):
        miei = []
        try:
            for n in ('fs', 'bass_engine'):
                e = getattr(self, n, None)
                if isinstance(e, E) and _arma(e):
                    miei.append(e)
        except Exception as x:
            print('[357] %s' % x)
        try:
            return self._o357_fade(*a, **k)
        finally:
            for e in miei:
                e._g357 = None
    E._apply_volume, S.fade_out, S._ver357 = _apply_volume, fade_out, _VER
    print('[357] dissolvenza dal volume che si sente')
    return True


def revert():
    pass


try:
    apply()
except Exception as _e:
    print('patch 357: %s' % _e)
