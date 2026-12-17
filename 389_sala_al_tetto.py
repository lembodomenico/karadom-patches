# 389 - sala al tetto

A_CALDO = True
_VER = 2

# La regia (242 v43) teneva la base sotto -13 LUFS-M solo abbassandola: i brani forti venivano tagliati di 6-7 dB e
# nessuno li riportava su, quindi in sala tutto risultava basso. Qui il cursore della musica in sala (canali della base,
# es. Volume 15/16) va dove serve perche' il punto piu' forte del brano arrivi AL tetto sul Main: in su e in giu'.
# Le mandate della musica a cuffie e spia partono prima del cursore: restano come sono (se fossero dopo, la 242 le
# compensa). Cursore mosso a mano durante il brano = per quel brano non si tocca piu'. Fra -20 e +6 dB.
# Solo sui PC del titolare, solo con AUTO acceso. patch_389=0 la spegne.

import math
import threading
import time

SU_MAX = 6.0          # dB: piu' su di cosi' il cursore non va
GIU_MIN = -20.0
SU_PASSO = 0.5        # dB per giro (giro ogni 0,5 s): in su piano


def _titolare():
    try:
        from moduli.licensing import load_license
        d = load_license() or {}
        return (str(d.get('nome', '')).strip().lower(), str(d.get('cognome', '')).strip().lower()) == ('domenico', 'lembo')
    except Exception:
        return False


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_389', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


_CHIAVI = ('_TETTI', '_tetto', 'Mixer', '_ip_mixer', 'canali_base', 'db_fader', '_fader', 'auto_acceso', '_log', 'TETTO_MARGINE')


def _regia():
    """Le cose della 242 gia' in memoria: si cerca la sua funzione del tetto fra quelle caricate."""
    import gc
    for f in gc.get_objects():
        try:
            if type(f).__name__ == 'function' and f.__name__ in ('_tetto_giro', '_tetto_metti'):
                g = f.__globals__
                if all(k in g for k in _CHIAVI) and g.get('_TETTI') is not None:
                    return g
        except Exception:
            pass
    return None


def voluto(m, ora, lr, tetto, margine):
    """Dove mettere il cursore: punto piu' forte del brano (gia' con l'abbassamento della 242) al tetto sul Main."""
    return max(GIU_MIN, min(SU_MAX, tetto - margine - (m + ora) - lr))


def _giro(g, gen):
    st = g['_ST389']
    m, ip, brano, messo, mano, detto = None, None, None, {}, False, None
    while st['vivo'] == gen:
        time.sleep(0.5)
        try:
            if _spenta():
                continue
            s = next((x for x in list(g['_TETTI'].values()) if x.get('m') is not None and not x.get('attesa')), None)
            t = g['_tetto']()
            if s is None or t is None or not s.get('auto') or not g['auto_acceso']():
                continue
            if s is not brano:                                  # brano nuovo: si riparte da capo
                brano, messo, mano, detto = s, {}, False, None
            if mano:
                continue
            nuovo = g['_ip_mixer']()
            if not nuovo:
                continue
            if nuovo != ip or m is None:
                if m is not None:
                    m.chiudi()
                m, ip = g['Mixer'](nuovo), nuovo
            base = g['canali_base'](m)
            if not base:
                continue
            lr = m.get('/lr/mix/fader')
            lr = g['db_fader'](lr) if lr is not None else 0.0
            meta = voluto(s['m'], s.get('ora', 0.0), lr, t, g['TETTO_MARGINE'])
            for c in base:
                b = '/ch/%02d' % c
                f = m.get(b + '/mix/fader')
                if f is None:
                    continue
                ora = g['db_fader'](f)
                if c in messo and abs(ora - messo[c]) > 1.0:    # l'ha spostato l'utente
                    mano = True
                    g['_log']('%s | sala: cursore %d spostato a mano (%+.1f): per questo brano lo lascio a te'
                              % (s.get('nome', ''), c, ora))
                    break
                if abs(meta - ora) < 0.1:
                    messo[c] = ora
                    continue
                dopo = meta if meta < ora else min(meta, ora + SU_PASSO)
                g['_fader'](m, b, dopo, ora)
                messo[c] = dopo
            if not mano and detto != round(meta, 1):
                detto = round(meta, 1)
                g['_log']('%s | sala: punto piu\' forte %.1f LUFS-M, base %+.1f dB -> cursore musica %+.1f dB (tetto %.1f sul Main)'
                          % (s.get('nome', ''), s['m'], s.get('ora', 0.0), meta, t))
        except Exception as e:
            try:
                g['_log']('sala: %s' % e)
            except Exception:
                pass
            m = None


def apply():
    if _spenta() or not _titolare():
        return False
    g = _regia()
    if g is None:                                     # la regia puo' agganciarsi dopo: si aspetta fino a 3 minuti
        def aspetta():
            for _ in range(180):
                time.sleep(1)
                if _regia() is not None:
                    return _parti(_regia())
        threading.Thread(target=aspetta, daemon=True, name='regia389attesa').start()
        return True
    return _parti(g)


def _parti(g):
    st = g.setdefault('_ST389', {'vivo': 0})
    st['vivo'] += 1                                   # un giro solo: quello vecchio si ferma
    threading.Thread(target=_giro, args=(g, st['vivo']), daemon=True, name='regia389sala').start()
    g['_log']('sala al tetto attiva (v%d): il cursore della musica porta il punto piu\' forte a %s LUFS-M sul Main, in su e in giu\''
              % (_VER, g['_tetto']()))
    return True


if __name__.startswith('moduli.'):
    try:
        apply()
    except Exception as _e:
        print('patch 389: %s' % _e)
