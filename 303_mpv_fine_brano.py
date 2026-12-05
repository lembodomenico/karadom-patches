# 303 - CDG/KFN (audio MPV): la fine del brano viene vista (prima KaraDom restava "in riproduzione" a 00:00)

_VER = 1
A_CALDO = True

# [05-12-2026] Utente: "non sta andando" dopo un CDG finito. Prova su DOMMSI (Mariella Nava - Per Amore, MP3+CDG):
# arrivato alla fine, nel diario nessuno STOP, barra a 00:00, KaraDom ancora "in riproduzione" (niente AutoNext,
# niente patch a caldo). Misura su libmpv di KaraDom: a fine brano MPV va in attesa con time_pos/duration/eof_reached
# = None (non True). Il controllo di fine brano (system: eof, oppure idle + vicino alla fine) non scatta mai.
# Ora: un guardiano vede "MPV in attesa, posizione sparita, e l'ultima posizione vista era a meno di 3 s dalla fine"
# e fa la stessa fine brano dell'originale (stop + scaletta/AutoNext). Vale dalla 5.3.12 in poi. Spegnibile: patch_303=0.

import threading
import time


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_303', '1')).strip() in ('0', 'no', 'off')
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


def _sistema():
    try:
        import tkinter
        r = getattr(tkinter, '_default_root', None)
        return getattr(r, '_karadom_system', None) if r is not None else None
    except Exception:
        return None


def _leggi(m, k):
    try:
        return getattr(m, k)
    except Exception:
        return None


def _fine(s, gen):
    """Stessa fine brano del giro di riproduzione (nel filo della finestra)."""
    if gen != getattr(s, '_play_generation', None) or not s.is_playing:
        return
    try:
        print('Audio/MIDI finito (303: MPV a fine brano)')
    except Exception:
        pass
    s.is_playing = False
    for nome in ('_voce_fine_brano',):
        try:
            getattr(s, nome)()
        except Exception:
            pass
    try:
        s.web_sync.send_song_stop()
    except Exception:
        pass
    cb = getattr(s, 'on_playback_end', None)

    def pulizia():
        if gen != getattr(s, '_play_generation', None):
            return
        try:
            s._stop_quick_audio_recording_if_needed()
        except Exception:
            pass
        try:
            s.stop(quick=True)
        except Exception:
            pass
        if cb:
            try:
                cb()
            except Exception:
                pass
    s.master.after(50, pulizia)


def _giro(prendi_sistema=_sistema, pausa=0.25):
    ultimo = None          # (generazione, pos, dur)
    while True:
        time.sleep(pausa)
        try:
            if _spenta():
                continue
            s = prendi_sistema()
            if s is None or not getattr(s, 'is_playing', False) or getattr(s, 'is_paused', False):
                ultimo = None
                continue
            m = getattr(s, 'mpv_player', None)
            if m is None or not getattr(s, 'is_mpv_audio', False) or getattr(s, '_seeking', False):
                ultimo = None
                continue
            gen = getattr(s, '_play_generation', None)
            pos, dur = _leggi(m, 'time_pos'), _leggi(m, 'duration')
            if pos is not None and dur:
                ultimo = (gen, float(pos), float(dur))
                continue
            if ultimo is None or ultimo[0] != gen:
                continue
            if _leggi(m, 'idle_active') and ultimo[2] - ultimo[1] <= 3.0:
                ultimo = None
                s.master.after(0, lambda s=s, g=gen: _fine(s, g))
        except Exception as e:
            print('[303] %s' % e)
            time.sleep(2)


def apply():
    if _spenta() or not _da_5312():
        return False
    if not any(t.name == 'fine_mpv_303' for t in threading.enumerate()):
        threading.Thread(target=_giro, daemon=True, name='fine_mpv_303').start()
    print('[303] CDG/KFN: la fine del brano con MPV viene vista (stop e brano dopo)')
    return True
