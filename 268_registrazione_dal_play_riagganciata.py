# 268 - registrazione sul cellulare e lista brani: aggancio rimesso in cima, START al play e STOP a stop/sfumata

import sys

_VER = 1

# [28-11-2026] Serata 27-11 sulla 5.3.12: il telefono non ha MAI ricevuto START (diretta.log vuoto fino alle 22:34,
# quando si e' tornati alla 5.3.11 e tutto ha ripreso). Causa: moduli/brani_utente si aggancia a play/load_file
# quando si carica system.py, poi la 034 (riporto) rimette play, load_file, stop e fade_out ORIGINALI e le 260/262
# ci si avvolgono sopra: il play di brani_utente esce dalla catena. La 252 vede _bu_ver == 6 e non fa niente.
# In piu' sulla 5.3.12 nessuno manda STOP a stop/sfumata (lo faceva il compilato vecchio).
# Qui: brani_utente torna IN CIMA alla catena di oggi (sotto restano 013/034/260/262), e stop/fade_out mandano STOP.


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_268', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _log(msg):
    try:
        print('[268] %s' % msg)
    except Exception:
        pass


def _fn(f):
    return getattr(f, '__func__', f)


def _di_bu(f):
    """La funzione e' scritta in brani_utente (sorgente, 205 o 252)?"""
    try:
        return 'brani_utente' in _fn(f).__code__.co_filename
    except Exception:
        return False


def _contiene(f, C, cerca, visti=None, prof=0):
    """True se nella catena sotto f c'e' una funzione di brani_utente con questo nome."""
    f = _fn(f)
    if visti is None:
        visti = set()
    if f is None or id(f) in visti or prof > 40 or not hasattr(f, '__code__'):
        return False
    visti.add(id(f))
    co = f.__code__
    if 'brani_utente' in co.co_filename and co.co_name == cerca:
        return True
    figli = []
    for c in (f.__closure__ or ()):
        try:
            v = c.cell_contents
        except Exception:
            continue
        if isinstance(v, dict):
            figli.extend(v.values())
        else:
            figli.append(v)
    figli.extend(f.__defaults__ or ())
    figli.extend((f.__kwdefaults__ or {}).values())
    for n in co.co_names:                          # es. C._devoc262_o_play
        if n.startswith('_') and n in C.__dict__:
            figli.append(C.__dict__[n])
    return any(callable(x) and _contiene(x, C, cerca, visti, prof + 1) for x in figli)


def _stop_al_telefono(C):
    for nome, motivo, sfuma in (('stop', 'stop', False), ('fade_out', 'fade', True)):
        f = C.__dict__.get(nome)
        if f is None or getattr(_fn(f), '_v268', False) or _contiene(f, C, 'fz'):
            continue
        orig = f

        def fz(self, *a, _o=orig, _m=motivo, _f=sfuma, **k):
            try:
                self._rec_live_fading = _f
                self._rec_live(False, _m)
            except Exception:
                pass
            return _o(self, *a, **k)
        fz._v268 = True
        setattr(C, nome, fz)


def apply():
    if _spenta():
        return False
    try:
        import moduli.system as SYS
        C = SYS.KaraokeMonitorSystem
    except Exception as e:
        _log('sistema non trovato: %s' % e)
        return False
    m = sys.modules.get('moduli.brani_utente')
    if m is None:
        try:
            import moduli.brani_utente as m
        except Exception as e:
            _log('brani_utente non trovato: %s' % e)
            return False
    if not hasattr(m, 'installa'):
        return False
    if getattr(C, '_v268', None) == _VER:
        return True
    gia = _di_bu(C.__dict__.get('play')) or _contiene(C.__dict__.get('play'), C, 'play')
    if not gia:
        # sotto brani_utente va la catena di OGGI (013/034/260/262), non quella vecchia salvata
        for n in ('play', 'load_file'):
            f = C.__dict__.get(n)
            if f is not None and not _di_bu(f) and not _contiene(f, C, n):
                setattr(C, '_bu_o_' + n, f)
        # _rec_live e _bridge_writer: se sono gia' quelli di brani_utente restano i loro originali (niente giri)
        for n in ('_rec_live', '_bridge_writer'):
            f = C.__dict__.get(n)
            if f is not None and not _di_bu(f):
                setattr(C, '_bu_o_' + n, f)
        C._bu_ver = None
        try:
            import moduli.sottofondo as SF
            SM = getattr(SF, 'SottoFondoManager', None)
        except Exception:
            SM = None
        try:
            import moduli.libreria as LIB
            L = getattr(LIB, 'LibreriaSlider', None)
        except Exception:
            L = None
        m.installa(C, SM, L)
    _stop_al_telefono(C)
    C._v268 = _VER
    _log('registrazione: START al play, STOP a stop/sfumata (aggancio %s)' % ('gia\' in cima' if gia else 'rimesso in cima'))
    return True


def revert():
    return False


try:
    apply()
except Exception as _e:
    print('patch 268: %s' % _e)
