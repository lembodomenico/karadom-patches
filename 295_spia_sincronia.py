# 295 - SPIA SINCRONIA (solo misura, non cambia niente): testo vs audio, monitor principale e pubblico

_VER = 1
A_CALDO = True

# [05-12-2026] Utente: "esiste l'oggettivita'... controlla scientificamente se [i monitor] sono programmati a regola d'arte".
# Ogni 10 s, mentre suona un brano BASS (mp3), scrive nel diario una riga [SPIA-SYNC]:
#  - orologio: cronometro del testo (bass_engine.get_position_ms = perf_counter dal play) MENO posizione vera di BASS
#    (BASS_ChannelGetPosition, cio' che esce dal buffer): + = testo AVANTI rispetto all'audio
#  - per monitor (main/pub): aggiornamenti al secondo, pausa piu' lunga fra due aggiornamenti, ritardo del tempo ricevuto
#    rispetto al cronometro nel momento in cui il monitor disegna (coda della finestra), durata del disegno,
#    sillabe accese sbagliate rispetto alla posizione vera
#  - una volta per brano: scheda audio, latenza dichiarata dalla scheda (BASS_GetInfo), buffer di BASS
# Spegnibile: patch_295=0.

import sys
import time
import threading
import ctypes

_ST = {}
_LOCK = threading.Lock()


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_295', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _sistema():
    try:
        import tkinter
        r = getattr(tkinter, '_default_root', None)
        return getattr(r, '_karadom_system', None) if r is not None else None
    except Exception:
        return None


def _bass():
    try:
        from moduli import bass_engine as B
        return B
    except Exception:
        return None


def _vero_ms(be):
    """Posizione vera di BASS (ms) e stato del canale."""
    try:
        return be._bass_position_ms(), be._get_channel_active()
    except Exception:
        return None, None


def _indice(data, t):
    if not data or t < data[0][1]:
        return -1
    lo, hi, r = 0, len(data) - 1, 0
    while lo <= hi:
        m = (lo + hi) // 2
        if data[m][1] <= t:
            r = m
            lo = m + 1
        else:
            hi = m - 1
    return r


def _avvolgi():
    try:
        from moduli import monitor as MM
    except Exception as e:
        print('[295] monitor non trovato: %s' % e)
        return False
    C = MM.KaraokeMonitor
    if getattr(C, '_ver295', None) == _VER:
        return True
    orig = C.__dict__.get('_o295_upd') or C.update_at_time
    C._o295_upd = orig

    def update_at_time(self, time_ms, _o=orig):
        a = time.perf_counter()
        r = _o(self, time_ms)
        b = time.perf_counter()
        try:
            s = _sistema()
            be = getattr(s, 'bass_engine', None) if s is not None else None
            if be is not None and getattr(s, 'is_bass_audio', False) and s.is_playing:
                ora = be.get_position_ms()
                tipo = getattr(self, 'monitor_type', '?')
                vero, _st = _vero_ms(be)
                sbagliata = 0
                if vero is not None and self.syllables_data:
                    giusto = _indice(self.syllables_data, vero)
                    if getattr(self, 'current_index', giusto) != giusto:
                        sbagliata = 1
                with _LOCK:
                    d = _ST.setdefault(tipo, {'n': 0, 'gap': 0.0, 'ult': None, 'rit': [], 'dis': [], 'sb': 0})
                    if d['ult'] is not None:
                        d['gap'] = max(d['gap'], a - d['ult'])
                    d['ult'] = a
                    d['n'] += 1
                    d['rit'].append(ora - time_ms)
                    d['dis'].append((b - a) * 1000.0)
                    d['sb'] += sbagliata
        except Exception:
            pass
        return r
    C.update_at_time = update_at_time
    C._ver295 = _VER
    return True


def _info_scheda():
    B = _bass()
    try:
        lib = B._lib.bass

        class INFO(ctypes.Structure):
            _fields_ = [(n, ctypes.c_uint) for n in ('flags', 'hwsize', 'hwfree', 'freesam', 'free3d', 'minrate',
                                                      'maxrate')] + [('eax', ctypes.c_int)] + \
                       [(n, ctypes.c_uint) for n in ('minbuf', 'dsver', 'latency', 'initflags', 'speakers', 'freq')]

        class DI(ctypes.Structure):
            _fields_ = [('name', ctypes.c_char_p), ('driver', ctypes.c_char_p), ('flags', ctypes.c_uint)]
        inf = INFO()
        lib.BASS_GetInfo(ctypes.byref(inf))
        lib.BASS_GetDevice.restype = ctypes.c_uint
        dev = lib.BASS_GetDevice()
        di = DI()
        lib.BASS_GetDeviceInfo(dev, ctypes.byref(di))
        lib.BASS_GetConfig.restype = ctypes.c_uint
        nome = (di.name or b'?').decode('mbcs', 'replace')
        return 'scheda "%s" latenza dichiarata %d ms, buffer BASS %d ms, aggiornamento %d ms, freq %d' % (
            nome, inf.latency, lib.BASS_GetConfig(0), lib.BASS_GetConfig(1), inf.freq)
    except Exception as e:
        return 'scheda: non letta (%s)' % e


def _stat(v):
    if not v:
        return '-'
    v = sorted(v)
    return 'medio %+.0f p95 %+.0f max %+.0f' % (sum(v) / len(v), v[int(len(v) * 0.95)], v[-1])


def _giro():
    ultimo_file = None
    oro = []
    stalli = 0
    t_rip = time.monotonic()
    while True:
        time.sleep(1.0)
        try:
            s = _sistema()
            be = getattr(s, 'bass_engine', None) if s is not None else None
            if be is None or not getattr(s, 'is_bass_audio', False) or not s.is_playing or s.is_paused:
                continue
            f = getattr(s, 'current_file', None) or getattr(getattr(s, 'engine', None), 'file_path', None)
            if f != ultimo_file:
                ultimo_file = f
                oro, stalli = [], 0
                with _LOCK:
                    _ST.clear()
                print('[SPIA-SYNC] brano %s | %s' % (str(f).replace('\\', '/').split('/')[-1], _info_scheda()))
                t_rip = time.monotonic()
            crono = be.get_position_ms()
            vero, st = _vero_ms(be)
            if vero is not None and vero > 0:
                oro.append(crono - vero)
            if st == 2:            # BASS_ACTIVE_STALLED: l'audio si e' inceppato
                stalli += 1
            if time.monotonic() - t_rip >= 10:
                t_rip = time.monotonic()
                with _LOCK:
                    parti = []
                    for tipo in ('main', 'pub'):
                        d = _ST.get(tipo)
                        if not d or not d['n']:
                            continue
                        parti.append('%s: %.0f agg/s, pausa max %.0f ms, ritardo tempo ricevuto %s ms, disegno %s ms, '
                                     'sillabe sbagliate %d/%d' % (tipo, d['n'] / 10.0, d['gap'] * 1000, _stat(d['rit']),
                                                                 _stat(d['dis']), d['sb'], d['n']))
                        d.update(n=0, gap=0.0, rit=[], dis=[], sb=0)
                print('[SPIA-SYNC] pos %.1f s | orologio testo-audio %s ms, inceppamenti %d | %s' % (
                    (vero or 0) / 1000.0, _stat(oro[-10:]), stalli, ' | '.join(parti) or 'nessun monitor aggiornato'))
        except Exception as e:
            print('[SPIA-SYNC] errore: %s' % e)
            time.sleep(5)


# [05-12-2026] Utente: "applica tutte le patch anche agli altri con la versione 5.3.12": oltre ai PC del titolare
# vale per tutti i KaraDom 5.3.12.
def _versione_5312():
    for dove, come in (('moduli.versione', 'APP_VERSION'), ('moduli.ui', 'APP_VERSION'),
                       ('moduli.updater', 'CURRENT_VERSION')):
        try:
            v = str(getattr(__import__(dove, fromlist=[come]), come) or '')
            if v:
                return v == '5.3.12'
        except Exception:
            continue
    return False


def apply():
    if not _versione_5312():
        return False                 # solo KaraDom 5.3.12
    if _spenta():
        return False
    if not _avvolgi():
        return False
    if not any(t.name == 'spia_sync_295' for t in threading.enumerate()):
        threading.Thread(target=_giro, daemon=True, name='spia_sync_295').start()
    print('[295] spia sincronia accesa (solo misura)')
    return True
