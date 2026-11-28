# 279 - al sito e al pubblico va il titolo del brano che suona, mai quello del brano prima

_VER = 1

# [28-11-2026] Serata 27-11: alle 22:29 suonava "Lady Gaga - Always Remember Us This Way.mp3" (senza testo) e al sito
# (send_song_start) e' partito "Negramaro", il titolo del brano PRIMA. engine.title si scrive solo quando il file ha
# un testo dentro: un brano senza testo si teneva il titolo vecchio. Qui ogni lettura parte col titolo vuoto (allora
# il sistema usa il nome del file, come gia' previsto: `engine.title or Path(file).stem`).


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_279', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def apply():
    if _spenta():
        return False
    try:
        import moduli.engine as E
        C = E.KaraokeTextEngine
    except Exception:
        return False
    f = C.__dict__.get('extract')
    if f is None:
        return False
    if getattr(f, '_v279', None) == _VER:
        return True
    orig = f

    def extract(self, file_path, *a, **k):
        try:
            self.title = ''
            self.artist = ''
        except Exception:
            pass
        return orig(self, file_path, *a, **k)
    extract._v279 = _VER
    C.extract = extract
    print('[279] titolo del brano: si riparte da vuoto a ogni brano (niente titolo del brano prima)')
    return True


def revert():
    return False


try:
    apply()
except Exception as _e:
    print('patch 279: %s' % _e)
