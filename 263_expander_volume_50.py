# 263 - Expander Software: volume 50% di base, e la scelta dell'utente resta
# [24-11-2026] Utente: "per l'expander metti di default il volume a 50%". La 179 riscrive exp_sw_vol=100 a OGNI
# avvio: il volume tornava sempre al 100% anche dopo averlo abbassato. Questa (che parte dopo la 179) rimette la
# scelta dell'utente (exp_sw_vol_utente) o, se non ha mai scelto, il 50%. Da qui in poi ogni volta che il volume
# viene salvato (finestra Expander MIDI -> Applica) si ricorda anche come scelta dell'utente.
_VER = 1


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_263', '1')) == '0'
    except Exception:
        return False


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


def _titolare():
    return _titolare_licenza() or _versione_5312()


def _titolare_licenza():
    # [30-11-2026] patch solo per i PC del titolare (licenza Domenico Lembo)
    try:
        from moduli.licensing import load_license
        d = load_license() or {}
        return (str(d.get('nome', '')).strip().lower(),
                str(d.get('cognome', '')).strip().lower()) == ('domenico', 'lembo')
    except Exception:
        return False


def apply():
    if not _titolare():
        return False
    if _spenta():
        return False
    from moduli.database import Database as D
    scelto = str(D.get_config('exp_sw_vol_utente', '') or '').strip()
    D.set_config('exp_sw_vol', scelto if scelto.isdigit() else '50')
    if getattr(D, '_vol263', None) == _VER:
        return True
    if not hasattr(D, '_vol263_o_set'):
        D._vol263_o_set = D.__dict__['set_config']
    orig = D._vol263_o_set
    fn = orig.__func__ if isinstance(orig, (classmethod, staticmethod)) else orig

    def set_config(*a, **k):
        # forme possibili: set_config(chiave, valore) come staticmethod / classmethod
        args = a[1:] if a and isinstance(a[0], type) else a
        r = fn(*a, **k)
        try:
            if args and str(args[0]) == 'exp_sw_vol' and len(args) > 1:
                fn(*((a[0],) if a and isinstance(a[0], type) else ()), 'exp_sw_vol_utente', str(args[1]))
        except Exception:
            pass
        return r
    if isinstance(orig, classmethod):
        D.set_config = classmethod(set_config)
    else:
        D.set_config = staticmethod(set_config)
    D._vol263 = _VER
    return True


try:
    apply()
except Exception as _e:
    print('patch 263: %s' % _e)
