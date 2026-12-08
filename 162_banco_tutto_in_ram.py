# 162 - banco midi in ram solo quando serve

import ctypes
import threading

_VER = 2
A_CALDO = True


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_162', '1')) == '0'
    except Exception:
        return False


def _compatta(font):
    try:
        import moduli.bass_engine as BE
        m = BE._lib.bassmidi
        if not m or not font:
            return
        m.BASS_MIDI_FontCompact.restype = ctypes.c_bool
        m.BASS_MIDI_FontCompact.argtypes = [ctypes.c_uint32]
        m.BASS_MIDI_FontCompact(font)
    except Exception as e:
        print('[RAM162] compatta:', e)


def apply():
    if _spenta():
        return False
    try:
        import moduli.bass_engine as BE
    except Exception as e:
        print('[RAM162] bass_engine assente:', e)
        return False
    Eng = getattr(BE, 'BassEngine', None)
    if Eng is None:
        return False
    if getattr(Eng, '_ram162v', 0) >= _VER:
        return True
    # versione 1 gia' agganciata: il suo caricamento di tutto il banco diventa nullo
    vecchio = getattr(Eng, '_load_soundfont', None)
    g = getattr(vecchio, '__globals__', None)
    if getattr(Eng, '_ram162', False) and isinstance(g, dict) and '_carica_tutto' in g:
        g['_carica_tutto'] = lambda *a, **k: None
    vero_free = Eng._free_stream

    def _free_stream(self, *a, **k):
        r = vero_free(self, *a, **k)
        if not _spenta():
            _compatta(getattr(self, '_font', 0))
        return r

    Eng._free_stream = _free_stream
    Eng._ram162 = True
    Eng._ram162v = _VER
    try:
        eng = BE.get_bass_engine() if hasattr(BE, 'get_bass_engine') else None
        if eng is not None and getattr(eng, '_font', 0) and not (getattr(eng, 'is_midi', False) and getattr(eng, '_stream', 0)):
            threading.Thread(target=_compatta, args=(eng._font,), name='ram_162', daemon=True).start()
    except Exception:
        pass
    return True


def revert():
    pass


try:
    apply()
except Exception as _e:
    print('patch 162: %s' % _e)
