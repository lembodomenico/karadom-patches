# 272 - ogni brano MP3 su BASS lasciava aperto il suo file e la sua memoria

_VER = 1

# [28-11-2026] bass_engine._load_audio: BASS_FX_TempoCreate(decode, BASS_SAMPLE_FLOAT) SENZA BASS_FX_FREESOURCE.
# Quando il brano dopo libera il flusso (BASS_StreamFree sul flusso tempo), il flusso che legge il file resta vivo:
# un file aperto + i suoi buffer per OGNI brano caricato, fino alla chiusura di KaraDom. Qui il flusso tempo nasce
# con FREESOURCE: liberando lui si libera anche il lettore del file.

_FREESOURCE = 0x10000


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_272', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def apply():
    if _spenta():
        return False
    try:
        import moduli.bass_engine as BE
    except Exception:
        return False
    C = BE.BassEngine
    if getattr(C, '_v272', None) == _VER:
        return True
    orig = C._load_audio

    def _load_audio(self, file_path):
        fx = getattr(BE._lib, 'bass_fx', None)
        if not fx:
            return orig(self, file_path)
        vera = fx.BASS_FX_TempoCreate

        class _Fx(object):
            def __getattr__(s, n):
                return getattr(fx, n)

            @staticmethod
            def BASS_FX_TempoCreate(chan, flags):
                return vera(chan, flags | _FREESOURCE)
        BE._lib.bass_fx = _Fx()
        try:
            return orig(self, file_path)
        finally:
            BE._lib.bass_fx = fx
    C._load_audio = _load_audio
    C._v272 = _VER
    print('[272] BASS: il file del brano si chiude insieme al brano')
    return True


def revert():
    return False


try:
    apply()
except Exception as _e:
    print('patch 272: %s' % _e)
