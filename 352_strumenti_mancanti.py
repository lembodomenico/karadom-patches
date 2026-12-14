# 352 - strumenti che mancano nel banco: presi dal banco di serie

_VER = 2
A_CALDO = True

import ctypes
import os
import threading

_STATO = {'serie': None, 'mancano': {}, 'detto': set()}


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


def _soncini():
    try:
        import os
        if os.environ.get('COMPUTERNAME', '').upper() == 'LAPTOP-G5440392':
            return True
        from moduli.licensing import load_license
        return '5B75-42E5-BAE6-CA6B' in ' '.join(str(v) for v in (load_license() or {}).values()).upper()
    except Exception:
        return False

def _escluso():
    try:
        from moduli.licensing import load_license
        d = load_license() or {}
        t = ' '.join(str(v) for v in d.values()).upper()
        return ('VANZINI' in t or any(x in t for x in ('3DCB-B3E0-C35B-FAED', '605C-14CE-1283-C667',
                                                        '1B25-7EF8-276F-092F', '013A-7810-D94B-9E58')))
    except Exception:
        return False


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_352', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


class _FONTEX(ctypes.Structure):
    _fields_ = [('font', ctypes.c_uint32), ('spreset', ctypes.c_int), ('sbank', ctypes.c_int),
                ('dpreset', ctypes.c_int), ('dbank', ctypes.c_int), ('dbanklsb', ctypes.c_int)]


def _banco_di_serie(BE):
    if _STATO['serie'] is not None:
        return _STATO['serie'] or None
    _STATO['serie'] = 0
    m = BE._lib.bassmidi
    dove = []
    for base in (getattr(BE._lib, '_dll_dir', None), os.path.dirname(os.path.abspath(BE.__file__))):
        if base:
            dove += [os.path.join(base, 'soundfonts'), os.path.join(os.path.dirname(base), 'soundfonts')]
    for d in dove:
        p = os.path.join(d, 'KaraDom Synth Driver.sf2')
        if os.path.exists(p):
            m.BASS_MIDI_FontInit.restype = ctypes.c_uint32
            m.BASS_MIDI_FontInit.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
            f = m.BASS_MIDI_FontInit(BE._path_bass(p), BE.BASS_UNICODE)
            if f:
                _STATO['serie'] = f
                return f
    return None


def _mancano(BE, font):
    if font in _STATO['mancano']:
        return _STATO['mancano'][font]
    m = BE._lib.bassmidi
    m.BASS_MIDI_FontGetPreset.restype = ctypes.c_char_p
    m.BASS_MIDI_FontGetPreset.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_int]
    l = [p for p in range(128) if not m.BASS_MIDI_FontGetPreset(font, p, 0)]
    _STATO['mancano'][font] = l
    return l


def _completa(self, BE):
    if not getattr(self, 'is_midi', True) or not self._font or not self._stream:
        return
    manca = _mancano(BE, self._font)
    if not manca:
        return
    serie = _banco_di_serie(BE)
    if not serie or serie == self._font:
        return
    voci = [_FONTEX(serie, p, 0, p, 0, 0) for p in manca] + [_FONTEX(self._font, -1, -1, -1, 0, 0)]
    arr = (_FONTEX * len(voci))(*voci)
    m = BE._lib.bassmidi
    m.BASS_MIDI_StreamSetFonts.restype = ctypes.c_bool
    m.BASS_MIDI_StreamSetFonts.argtypes = [ctypes.c_uint32, ctypes.c_void_p, ctypes.c_uint32]
    if m.BASS_MIDI_StreamSetFonts(self._stream, arr, len(voci) | 0x1000000):
        if self._font not in _STATO['detto']:
            _STATO['detto'].add(self._font)
            print('[352] strumenti assenti nel banco presi dal banco di serie: %s' % manca)

        def carica():
            try:
                m.BASS_MIDI_FontLoad.restype = ctypes.c_bool
                m.BASS_MIDI_FontLoad.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_int]
                for p in manca:
                    m.BASS_MIDI_FontLoad(serie, p, 0)
            except Exception:
                pass
        threading.Thread(target=carica, name='strumenti352', daemon=True).start()


def _apply_sf(self, *a, **k):
    ok = type(self)._o352_apply_sf(self, *a, **k)
    try:
        if ok and not _spenta():
            import moduli.bass_engine as BE
            _completa(self, BE)
    except Exception as e:
        print('[352] %s' % e)
    return ok


def apply():
    if (not _versione_5312() and not _soncini()) or _escluso():
        return False
    try:
        import moduli.bass_engine as BE
    except Exception as e:
        print('[352] %s' % e)
        return False
    E = getattr(BE, 'BassEngine', None)
    if E is None or not hasattr(E, '_apply_soundfont_to_stream'):
        print('[352] motore non trovato')
        return False
    if getattr(E, '_ver352', None) == 'sorgente':
        return True
    attuale = E.__dict__.get('_apply_soundfont_to_stream') or E._apply_soundfont_to_stream
    if getattr(attuale, '__name__', '') != '_apply_sf':
        E._o352_apply_sf = attuale
    E._apply_soundfont_to_stream = _apply_sf
    E._ver352 = _VER
    print('[352] strumenti mancanti dal banco di serie (v%d)' % _VER)
    return True
