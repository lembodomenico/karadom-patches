# 280 - registrazione sul cellulare: torna il NOME di chi canta (riga della scaletta)

_VER = 1

# [28-11-2026] Sulla 5.3.11 il telefono riceveva START col nome della riga di scaletta (diretta.log: "START | play |
# PATTY | ..."), e la conversione lo scrive sul video. Sulla 5.3.12, anche con la 268, il nome non arriva piu':
# brani_utente aggancia LibreriaSlider.play_brano all'import, poi la 032 e la 034 rimettono play_brano ORIGINALE e
# 138/144/198/209 ci si avvolgono sopra (provato con apply_all: catena finale 209 -> 198 -> 144 -> 138 -> libreria, senza
# brani_utente). Qui brani_utente torna IN CIMA a play_brano, sopra la catena di oggi.


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_280', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _contiene(f, C, cerca, visti=None, prof=0):
    f = getattr(f, '__func__', f)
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
        figli.extend(v.values() if isinstance(v, dict) else [v])
    figli.extend(f.__defaults__ or ())
    figli.extend((f.__kwdefaults__ or {}).values())
    g = getattr(f, '__globals__', {})
    for n in co.co_names:
        if n.startswith('_') and n in C.__dict__:
            figli.append(C.__dict__[n])
        elif n in ('vera', '_orig', 'orig', 'o') and callable(g.get(n)):
            figli.append(g[n])
    return any(callable(x) and _contiene(x, C, cerca, visti, prof + 1) for x in figli)


def apply():
    if _spenta():
        return False
    import sys
    try:
        import moduli.libreria as LIB
        L = LIB.LibreriaSlider
    except Exception:
        return False
    m = sys.modules.get('moduli.brani_utente')
    if m is None:
        try:
            import moduli.brani_utente as m
        except Exception:
            return False
    if not hasattr(m, 'installa_libreria') or 'play_brano' not in L.__dict__:
        return False
    if getattr(L, '_v280', None) == _VER:
        return True
    f = L.__dict__['play_brano']
    if _contiene(f, L, 'play_brano'):
        L._v280 = _VER
        print('[280] nome di chi canta: aggancio gia\' al suo posto')
        return True
    L._bu_o_play_brano = f          # sotto brani_utente va la catena di OGGI
    L._bu_ver = None
    m.installa_libreria(L)
    L._v280 = _VER
    print('[280] registrazione: il telefono riceve di nuovo il nome di chi canta (riga della scaletta)')
    return True


def revert():
    return False


try:
    apply()
except Exception as _e:
    print('patch 280: %s' % _e)
