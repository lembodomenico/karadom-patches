# 287 - YouTube: nome, link e tonalita' scritti nella stessa riga non rompono piu' l'avvio

import re
import sys

_VER = 1
A_CALDO = True

# [28-11-2026] Serata 27-11 di Biccio (HP-G4, 5.3.11): nella riga della scaletta c'era
#   "ANDREA.   https://youtu.be/GfCultOND4c?si=mYXdzeZVgMspCvCH.      -2"
# Il play trovava il video (cerca il codice di 11 lettere), ma titolo e indirizzo partivano con la RIGA INTERA:
# server /info 500, poi yt-dlp 3 volte "is not a valid URL" -> quasi un minuto perso prima di partire, e il -2
# (la tonalita' voluta) non veniva usato. Qui:
#  1) youtube_local._url_da: se nel testo c'e' un video YouTube si usa SOLO https://www.youtube.com/watch?v=ID;
#  2) play_brano della libreria: se il testo ha un link YouTube e FINISCE con una tonalita' (-12..+12, es. "-2",
#     "+1") e la riga non ne ha gia' una, quella tonalita' si usa per il brano.
# Vale per 5.3.11 e 5.3.12. Spegnibile: patch_287=0.

_ID = re.compile(r'(?:v=|youtu\.be/|/embed/|/shorts/)([A-Za-z0-9_-]{11})')
_TON = re.compile(r'(?:^|\s)([+-]\d{1,2})\s*$')


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_287', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def pulisci(testo):
    """URL YouTube pulito se nel testo c'e' un video, altrimenti None."""
    m = _ID.search(str(testo or ''))
    return 'https://www.youtube.com/watch?v=%s' % m.group(1) if m else None


def tonalita_in_fondo(testo):
    s = str(testo or '')
    if not _ID.search(s):
        return None
    m = _TON.search(s)
    if not m:
        return None
    v = int(m.group(1))
    return v if -12 <= v <= 12 and v != 0 else None


def _vuota(t):
    try:
        if t is None:
            return True
        if hasattr(t, 'get'):
            t = t.get()
        return str(t).strip() in ('', '0', '+0', '-0', 'None')
    except Exception:
        return False


def apply():
    if _spenta():
        return False
    fatto = []
    try:
        import moduli.youtube_local as Y
        o = getattr(Y, '_o287_url_da', None) or Y._url_da
        Y._o287_url_da = o

        def _url_da(video_id_o_url):
            p = pulisci(video_id_o_url)
            return p if p else o(video_id_o_url)
        Y._url_da = _url_da
        fatto.append('indirizzo pulito')
    except Exception as e:
        print('[287] youtube_local: %s' % e)
    try:
        import moduli.libreria as LIB
        C = LIB.LibreriaSlider
        if not hasattr(C, '_o287_play_brano'):
            C._o287_play_brano = C.__dict__.get('play_brano') or C.play_brano
        o_play = C._o287_play_brano

        def play_brano(self, path, entry_ton=None, cantante="", brano="", tonalita=None, *a, **k):
            try:
                if tonalita is None and _vuota(entry_ton):
                    t = tonalita_in_fondo(brano) or tonalita_in_fondo(path)
                    if t is not None:
                        tonalita = t
                        print('[287] tonalita\' %+d presa dalla riga YouTube' % t)
                p = pulisci(path)
                if p and str(path).strip() != p and ('youtu' in str(path)):
                    path = p
            except Exception as e:
                print('[287] play_brano: %s' % e)
            return o_play(self, path, entry_ton, cantante, brano, tonalita, *a, **k)
        play_brano._v287 = _VER
        C.play_brano = play_brano
        fatto.append('tonalita\' dalla riga')
    except Exception as e:
        print('[287] libreria: %s' % e)
    if fatto:
        print('[287] YouTube: riga con nome/link/tonalita\' gestita (%s)' % ', '.join(fatto))
    return bool(fatto)


def revert():
    return False


try:
    apply()
except Exception as _e:
    print('patch 287: %s' % _e)
