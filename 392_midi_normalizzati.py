# 392 - MIDI nella normalizzazione

A_CALDO = True
_VER = 3

import ctypes
import math
import os
import re
import subprocess
import threading

_MIDI = ('.mid', '.midi', '.kar', '.rmi')
_MAX_SEC = 600


def _log(s):
    try:
        print('[392] ' + s)
    except Exception:
        pass


def _chi_si():
    return True


def _versione_vera():
    for dove, come in (('moduli.versione', 'APP_VERSION'), ('moduli.ui', 'APP_VERSION'),
                       ('moduli.updater', 'CURRENT_VERSION')):
        try:
            v = str(getattr(__import__(dove, fromlist=[come]), come) or '')
            if v:
                return tuple(int(x) for x in v.split('.')[:3]) >= (5, 3, 12)
        except Exception:
            continue
    return False


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_392', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _attiva():
    try:
        from moduli.database import Database
        return Database.get_config('normalizzazione_attiva', '0') == '1'
    except Exception:
        return False


_LIV = []


def _target():
    """I MIDI vanno dove vanno gli MP3 al 100%: la mediana degli MP3 misurati su questo PC."""
    if _LIV:
        return _LIV[0]
    v = -11.0
    try:
        from moduli.database import Database
        import sqlite3
        c = sqlite3.connect(Database.DB_PATH, timeout=5)
        try:
            m = sorted(r[0] for r in c.execute(
                "select lufs from volume_cache where lufs > -60 and lower(path) like '%.mp3'"))
        finally:
            c.close()
        if len(m) >= 50:
            v = m[len(m) // 2]
    except Exception:
        pass
    v = max(-14.0, min(-9.0, float(v)))
    _LIV.append(v)
    _log('livello MP3 al 100%%: %.1f LUFS, i MIDI vanno li\'' % v)
    return v


def _e_midi(p):
    return str(p).lower().endswith(_MIDI)


def _banco():
    try:
        from moduli import bass_engine as be
        e = be.get_bass_engine()
        p = getattr(e, '_soundfont_path', None)
        if p:
            return os.path.basename(p)
    except Exception:
        pass
    try:
        from moduli.database import Database
        return os.path.basename(Database.get_config('soundfont_path', '') or '') or 'nessuno'
    except Exception:
        return 'nessuno'


def chiave(p):
    """Un MIDI suona come il banco che lo suona: la cache tiene file + banco."""
    return '%s|banco=%s|liv=mp3' % (p, _banco()) if _e_midi(p) and '|banco=' not in str(p) else p


# ------------------------------------------------------------------ misura

def _ffmpeg():
    try:
        from moduli.normalizzazione import _get_ffmpeg_path
        return _get_ffmpeg_path()
    except Exception:
        return 'ffmpeg'


def misura_midi(path, font=None):
    """(LUFS integrato, picco dBFS) del MIDI suonato col banco, oppure (None, None)."""
    from moduli import bass_engine as be
    L = be._lib
    if not L.bassmidi:
        return None, None
    e = be.get_bass_engine()
    if not e.initialized and not e.initialize():
        return None, None
    font = font or getattr(e, '_font', 0)
    if not font:
        try:
            sf = e._find_soundfont()
            if sf and e._load_soundfont(sf):
                font = e._font
        except Exception:
            pass
    if not font:
        return None, None
    m, b = L.bassmidi, L.bass
    m.BASS_MIDI_StreamCreateFile.restype = ctypes.c_uint32
    m.BASS_MIDI_StreamCreateFile.argtypes = [ctypes.c_byte, ctypes.c_void_p, ctypes.c_uint64, ctypes.c_uint64,
                                            ctypes.c_uint32, ctypes.c_uint32]
    DEC = 0x200000
    h = m.BASS_MIDI_StreamCreateFile(0, be._path_bass(path), 0, 0, DEC | be.BASS_SAMPLE_FLOAT | be.BASS_UNICODE, 48000)
    if not h:
        h = m.BASS_MIDI_StreamCreateFile(0, be._path_bass_ansi(path), 0, 0, DEC | be.BASS_SAMPLE_FLOAT, 48000)
    if not h:
        return None, None
    try:
        m.BASS_MIDI_StreamSetFonts.restype = ctypes.c_bool
        m.BASS_MIDI_StreamSetFonts.argtypes = [ctypes.c_uint32, ctypes.c_void_p, ctypes.c_uint32]
        fc = be.BASS_MIDI_FONT(font=font, preset=-1, bank=0)
        m.BASS_MIDI_StreamSetFonts(h, ctypes.byref(fc), 1)
        b.BASS_ChannelGetData.restype = ctypes.c_uint32
        b.BASS_ChannelGetData.argtypes = [ctypes.c_uint32, ctypes.c_void_p, ctypes.c_uint32]
        cmd = [_ffmpeg(), '-hide_banner', '-nostats', '-f', 'f32le', '-ar', '48000', '-ac', '2', '-i', '-',
               '-af', 'ebur128=peak=true', '-f', 'null', '-']
        pr = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                              creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        err = []
        t = threading.Thread(target=lambda: err.append(pr.stderr.read()), daemon=True)
        t.start()
        buf = (ctypes.c_float * 96000)()
        tot, lim = 0, 48000 * 2 * 4 * _MAX_SEC
        try:
            while tot < lim:
                n = b.BASS_ChannelGetData(h, buf, ctypes.sizeof(buf))
                if n == 0xFFFFFFFF or n == 0:
                    break
                pr.stdin.write(ctypes.string_at(buf, n))
                tot += n
        finally:
            try:
                pr.stdin.close()
            except Exception:
                pass
        pr.wait(timeout=120)
        t.join(5)
        testo = (err[0] if err else b'').decode('utf-8', 'replace')
        i = re.findall(r'I:\s+(-?[\d.]+) LUFS', testo)
        pk = re.findall(r'Peak:\s+(-?[\d.]+) dBFS', testo)
        if tot < 48000 * 8 * 3 or not i:
            return None, None
        return float(i[-1]), (float(pk[-1]) if pk else None)
    finally:
        b.BASS_StreamFree.argtypes = [ctypes.c_uint32]
        b.BASS_StreamFree(h)


def guadagno_per(lufs):
    try:
        from moduli.normalizzazione import calcola_gain
        return calcola_gain(lufs, target=_target())
    except Exception:
        if lufs is None or lufs < -60 or lufs >= _target():
            return 1.0
        return 10 ** (min(20.0, _target() - lufs) / 20.0)


# ------------------------------------------------------------------ guadagno sullo stream (con limitatore)

DSPPROC = ctypes.CFUNCTYPE(None, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_void_p)
_W = 240                        # 5 ms a 48 kHz: anticipo e rampa
_SOGLIA = 10 ** (-1.5 / 20.0)   # picco campione -1,5 dB (picco vero ~ -1)
_STATO = {}                     # stream -> {'g', 'gt', 'y', 'r'}
_RAMPA = 2.5 * 48000            # campioni per salire da 1 al guadagno (misura a brano partito)
_CB = []


def _limita(st, x):
    """x: blocco interleaved stereo float32 (vista sul buffer di BASS), scritto al posto suo."""
    import numpy as np
    W = _W
    fr = x.reshape(-1, 2)
    n = fr.shape[0]
    g0, gt = float(st['g']), float(st['gt'])
    if g0 != gt:
        passo = (gt - 1.0) / _RAMPA
        k = np.minimum(g0 + passo * np.arange(1, n + 1, dtype=np.float32), gt) if passo > 0 else np.full(n, gt, np.float32)
        st['g'] = np.float32(k[-1])
        y = fr * k[:, None].astype(np.float32)
    else:
        y = fr * st['g']
    req = np.minimum(1.0, _SOGLIA / np.maximum(np.abs(y).max(axis=1), 1e-9)).astype(np.float32)
    Y = np.concatenate((st['y'], y))
    R = np.concatenate((st['r'], req))
    m = np.lib.stride_tricks.sliding_window_view(R, W).min(axis=1)          # N + W - 1
    c = np.concatenate(([0.0], np.cumsum(m, dtype=np.float64)))
    g = ((c[W:W + n] - c[0:n]) / W).astype(np.float32)                       # media di m[j .. j+W-1]
    fr[:] = Y[W - 1:W - 1 + n] * g[:, None]
    st['y'] = Y[-(2 * W - 2):]
    st['r'] = R[-(2 * W - 2):]


def _cb(handle, channel, buffer, length, user):
    try:
        st = _STATO.get(channel)
        if st is None or not buffer or length < 8:
            return
        import numpy as np
        x = np.ctypeslib.as_array((ctypes.c_float * (length // 4)).from_address(buffer))
        _limita(st, x)
    except Exception as e:
        if not _CB[1:]:
            _CB.append(1)
            _log('limitatore: %s' % e)


def metti_guadagno(stream, gain, piano=False):
    """Guadagno + limitatore con anticipo sullo stream (prima del volume di KaraDom). True se messo."""
    from moduli import bass_engine as be
    if not stream or gain <= 1.05:
        return False
    stream &= 0xFFFFFFFF
    import numpy as np
    b = be._lib.bass
    b.BASS_ChannelSetDSP.restype = ctypes.c_uint32
    b.BASS_ChannelSetDSP.argtypes = [ctypes.c_uint32, DSPPROC, ctypes.c_void_p, ctypes.c_int]
    if not _CB:
        _CB.append(DSPPROC(_cb))
    for k in [k for k in _STATO if k != stream]:
        _STATO.pop(k, None)
    nuovo = stream not in _STATO
    gt = np.float32(min(10.0, gain))
    _STATO[stream] = {'g': np.float32(1.0) if piano else gt, 'gt': gt, 'y': np.zeros((2 * _W - 2, 2), np.float32),
                      'r': np.ones(2 * _W - 2, np.float32)}
    if nuovo and not b.BASS_ChannelSetDSP(stream, _CB[0], None, 50):
        _STATO.pop(stream, None)
        _log('limitatore non messo (err %s)' % b.BASS_ErrorGetCode())
        return False
    return True


# ------------------------------------------------------------------ agganci

def _aggancia_cache():
    from moduli.database import Database as D
    if getattr(D, '_p392', None) == _VER:
        return True
    og = getattr(D, '_p392_get', None) or D.__dict__['get_volume_gain'].__func__
    os_ = getattr(D, '_p392_set', None) or D.__dict__['set_volume_gain'].__func__
    D._p392_get, D._p392_set = og, os_

    def get_volume_gain(cls, path):
        return og(cls, chiave(path))

    def set_volume_gain(cls, path, lufs, gain):
        return os_(cls, chiave(path), lufs, gain)

    D.get_volume_gain = classmethod(get_volume_gain)
    D.set_volume_gain = classmethod(set_volume_gain)
    D._p392 = _VER
    return True


def _aggancia_scansione():
    from moduli import normalizzazione as N
    if getattr(N, '_p392', None) == _VER:
        return True
    oa = getattr(N, '_p392_analizza', None) or N.analizza_lufs
    N._p392_analizza = oa

    def analizza_lufs(file_path):
        if _e_midi(file_path):
            lufs, pk = misura_midi(file_path)
            return lufs, ({'input_i': lufs, 'input_tp': pk, 'midi': True} if lufs is not None else None)
        return oa(file_path)

    N.analizza_lufs = analizza_lufs
    for c in vars(N).values():
        try:
            if isinstance(c, type) and isinstance(getattr(c, 'ESTENSIONI', None), set):
                c.ESTENSIONI = set(c.ESTENSIONI) | set(_MIDI)
        except Exception:
            pass
    N._p392 = _VER
    return True


def _applica_a(e, path):
    """Guadagno dalla cache (o misura di fondo) sul MIDI appena caricato in BassEngine."""
    if _spenta() or not _attiva():
        return
    from moduli.database import Database
    g = Database.get_volume_gain(path)
    if g is not None:
        if metti_guadagno(e._stream, g):
            _log('%s: +%.1f dB (cache, banco %s)' % (os.path.basename(path), 20 * math.log10(g), _banco()))
        return
    stream, font = e._stream, e._font

    def fondo():
        try:
            lufs, pk = misura_midi(path, font)
            if lufs is None:
                _log('%s: misura non riuscita' % os.path.basename(path))
                return
            g2 = guadagno_per(lufs)
            Database.set_volume_gain(path, lufs, g2)
            ok = e._stream == stream and getattr(e, 'current_file', None) == path and metti_guadagno(stream, g2, piano=True)
            _log('%s: %.1f LUFS picco %s -> guadagno %.2f %s' % (os.path.basename(path), lufs, pk, g2,
                                                               'messo' if ok else '(dal prossimo caricamento)'))
        except Exception as ex:
            _log('misura %s: %s' % (os.path.basename(path), ex))

    threading.Thread(target=fondo, daemon=True, name='kd392_misura').start()


def _aggancia_motore():
    from moduli import bass_engine as be
    C = be.BassEngine
    if getattr(C, '_p392', None) == _VER:
        return True
    ol = getattr(C, '_p392_load_midi', None) or C._load_midi
    C._p392_load_midi = ol

    def _load_midi(self, file_path):
        r = ol(self, file_path)
        try:
            if self._stream:
                _applica_a(self, str(file_path))
        except Exception as ex:
            _log('aggancio: %s' % ex)
        return r

    C._load_midi = _load_midi
    C._p392 = _VER
    return True


def _aggancia_sistema():
    """Per i MIDI il guadagno sta nello stream: quello del volume (tetto 100%) resta 1, niente doppio."""
    from moduli import system as S
    C = None
    for v in vars(S).values():
        if isinstance(v, type) and hasattr(v, 'load_file') and hasattr(v, 'set_volume'):
            C = v
            break
    if C is None:
        return False
    if getattr(C, '_p392', None) == _VER:
        return True
    ol = getattr(C, '_p392_load_file', None) or C.load_file
    C._p392_load_file = ol

    def load_file(self, file_path, *a, **k):
        r = ol(self, file_path, *a, **k)
        try:
            if _e_midi(file_path) and getattr(self, 'normalization_gain', 1.0) != 1.0:
                self.normalization_gain = 1.0
                self.set_volume(getattr(self, '_user_volume', 1.0))
        except Exception:
            pass
        return r

    C.load_file = load_file
    C._p392 = _VER
    return True


def apply():
    if _spenta() or not _versione_vera() or not _chi_si():
        return False
    ok = True
    for f in (_aggancia_cache, _aggancia_scansione, _aggancia_motore, _aggancia_sistema):
        try:
            ok = f() and ok
        except Exception as e:
            ok = False
            _log('%s: %s' % (f.__name__, e))
    _log('MIDI nella normalizzazione attivo (v%d)' % _VER)
    return ok
