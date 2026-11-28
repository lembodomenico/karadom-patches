# 281 - scaletta: il giro dei cantanti torna a funzionare (il cantante nuovo entra nel giro in corso)

_VER = 1

# [28-11-2026] Serata 27-11: sulla 5.3.12 il giro della scaletta non e' mai scattato (nessun "[GIRO] ... messo al
# posto" fino alle 22:35; dopo, sulla 5.3.11, si'). moduli/giro_scaletta aggancia LibreriaSlider.crea_riga quando si
# carica libreria.py, poi la 034 (riporto) rimette il crea_riga ORIGINALE: il cantante nuovo finiva in fondo invece
# di entrare nel giro in corso. Qui l'aggancio torna in cima alla catena di oggi.


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_281', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _fn(f):
    return getattr(f, '__func__', f)


def _contiene(f, C, visti=None, prof=0):
    """True se nella catena sotto f c'e' gia' il crea_riga del giro."""
    f = _fn(f)
    if visti is None:
        visti = set()
    if f is None or id(f) in visti or prof > 40 or not hasattr(f, '__code__'):
        return False
    visti.add(id(f))
    co = f.__code__
    if ('giro_scaletta' in co.co_filename or getattr(f, '_v281', False)) and co.co_name == 'crea_riga':
        return True
    figli = []
    for c in (f.__closure__ or ()):
        try:
            v = c.cell_contents
        except Exception:
            continue
        figli.extend(v.values() if isinstance(v, dict) else [v])
    figli.extend(f.__defaults__ or ())
    figli.extend((f.__kwdefaults__ or {}).values())
    for n in co.co_names:
        if n.startswith('_') and n in C.__dict__:
            figli.append(C.__dict__[n])
    return any(callable(x) and _contiene(x, C, visti, prof + 1) for x in figli)


def apply():
    if _spenta():
        return False
    try:
        import moduli.libreria as LIB
        C = LIB.LibreriaSlider
        import moduli.giro_scaletta as G
    except Exception:
        return False
    if not hasattr(G, 'colloca') or 'crea_riga' not in C.__dict__:
        return False
    if getattr(C, '_v281', None) == _VER:
        return True
    f = C.__dict__['crea_riga']
    if _contiene(f, C):
        C._v281 = _VER
        print('[281] giro della scaletta: aggancio gia\' al suo posto')
        return True
    o_crea = f

    def crea_riga(self, cantante, brano, tonalita, path, from_playlist=False, salta_dedup=False, *a, **k):
        prima = len(getattr(self, 'righe', []) or [])
        r = o_crea(self, cantante, brano, tonalita, path, from_playlist, salta_dedup, *a, **k)
        if not from_playlist and not getattr(self, '_batch_loading', False):
            try:
                G.colloca(self, prima)
            except Exception as e:
                print('[GIRO] %s' % e)
        return r
    crea_riga._v281 = True
    C.crea_riga = crea_riga
    C._v281 = _VER
    print('[281] giro della scaletta: il cantante nuovo entra di nuovo nel giro in corso')
    return True


def revert():
    return False


try:
    apply()
except Exception as _e:
    print('patch 281: %s' % _e)
