A_CALDO = True
_VER = 1


def _chi_si():
    """PC del titolare e di Marco Corradini (licenza firmata)."""
    import os
    if (os.environ.get('COMPUTERNAME', '') or '').upper() == 'LAPTOP-G5440392':
        return True
    try:
        from moduli.licensing import load_license
        d = load_license() or {}
        return (str(d.get('nome', '')).strip().lower(),
                str(d.get('cognome', '')).strip().lower()) in (('domenico', 'lembo'), ('marco', 'corradini'))
    except Exception:
        return False


def apply():
    if not _chi_si():
        return False
    from moduli.database import Database as D
    if str(D.get_config('p398_fatto', '') or '') == str(_VER):
        return True
    D.set_config('exp_sw_vol', '100')
    D.set_config('exp_sw_vol_utente', '100')
    D.set_config('p398_fatto', str(_VER))
    print('[398] volume expander software al 100%')
    return True


try:
    apply()
except Exception as _e:
    print('patch 398: %s' % _e)
