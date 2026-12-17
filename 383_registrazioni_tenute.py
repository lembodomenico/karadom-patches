# 383 - registrazioni tenute

A_CALDO = True
_VER = 1


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_383', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _versione_5312():
    for dove, come in (('moduli.versione', 'APP_VERSION'), ('moduli.ui', 'APP_VERSION'),
                       ('moduli.updater', 'CURRENT_VERSION')):
        try:
            v = str(getattr(__import__(dove, fromlist=[come]), come) or '')
            if v:
                return tuple(int(x) for x in v.split('.')[:3]) >= (5, 3, 12)
        except Exception:
            continue
    return False


def _metti_da_parte(cartella, base):
    import os
    import re
    import time
    testa = (base + '_') if base else ''
    for f in os.listdir(cartella):
        if not f.startswith(testa) or not re.fullmatch(r'(voce|mix|base|in\d+)\.wav', f[len(testa):], re.I):
            continue
        p = os.path.join(cartella, f)
        try:
            if os.path.getsize(p) < 1000:
                continue
            nome = '%s (%s)' % (f[:-4], time.strftime('%d-%m %H.%M.%S', time.localtime(os.path.getmtime(p))))
            q, i = os.path.join(cartella, nome + '.wav'), 2
            while os.path.exists(q):
                q, i = os.path.join(cartella, '%s %d.wav' % (nome, i)), i + 1
            os.rename(p, q)
            print('[383] presa di prima tenuta: %s' % os.path.basename(q))
        except Exception as e:
            print('[383] %s: %s' % (f, e))



def _titolare_1712():
    """Solo i PC del titolare: licenza firmata intestata a Domenico Lembo."""
    try:
        from moduli.licensing import load_license
        d = load_license() or {}
        return (str(d.get('nome', '')).strip().lower(), str(d.get('cognome', '')).strip().lower()) == ('domenico', 'lembo')
    except Exception:
        return False


def apply():
    if not _titolare_1712():
        return False
    if _spenta() or not _versione_5312():
        return False
    import moduli.registratore as M
    R = getattr(M, 'RegistratoreASIO', None)
    if R is None:
        return False
    vero = getattr(R.start, '_vero383', R.start)

    def start(self, output_folder, base_name, *a, **k):
        try:
            _metti_da_parte(output_folder, base_name)
        except Exception as e:
            print('[383] %s' % e)
        return vero(self, output_folder, base_name, *a, **k)
    start._vero383 = vero
    R.start = start
    print('[383] registrazioni tenute (v%d)' % _VER)
    return True


def revert():
    return False


try:
    apply()
except Exception as _e:
    print('patch 383: %s' % _e)
