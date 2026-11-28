# 269 - la fine di un brano vecchio arrivata in ritardo non ferma piu' il brano nuovo

_VER = 1

# [28-11-2026] bass_engine._poll_loop, a fine brano, chiama on_playback_end = master.after(0, _on_bass_audio_end).
# Se in quel momento la finestra e' occupata (si sta caricando il brano dopo), la chiamata parte DOPO che il brano
# nuovo e' gia' partito su BASS: _on_bass_audio_end vede is_bass_audio e is_playing veri e ferma il brano NUOVO
# (fine voce guida, stop al sito, fine registrazione rapida, on_playback_end). Qui: se BASS sta suonando davvero
# (motore acceso e canale in riproduzione), la fine e' di un brano vecchio e si ignora.


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_269', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _suona_davvero(be):
    if be is None or not getattr(be, 'is_playing', False) or getattr(be, 'is_paused', False):
        return False
    try:
        return be._get_channel_active() in (1, 2)        # in riproduzione o in attesa di dati
    except Exception:
        return False


def apply():
    if _spenta():
        return False
    try:
        import moduli.system as SYS
        C = SYS.KaraokeMonitorSystem
    except Exception:
        return False
    f = C.__dict__.get('_on_bass_audio_end')
    if f is None:
        return False
    if getattr(f, '_v269', None) == _VER:
        return True
    orig = f

    def _on_bass_audio_end(self, *a, **k):
        try:
            if _suona_davvero(getattr(self, 'bass_engine', None)):
                print('[269] fine di un brano vecchio arrivata in ritardo: il brano nuovo continua')
                return None
        except Exception:
            pass
        return orig(self, *a, **k)
    _on_bass_audio_end._v269 = _VER
    C._on_bass_audio_end = _on_bass_audio_end
    print('[269] fine brano: niente piu\' stop del brano nuovo per una fine arrivata in ritardo')
    return True


def revert():
    return False


try:
    apply()
except Exception as _e:
    print('patch 269: %s' % _e)
