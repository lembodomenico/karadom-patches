# 346 - Registratore: nel consiglio verde il mixer collegato davvero


_VER = 2
A_CALDO = True


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_346', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _asio(sd, d):
    try:
        return 'ASIO' in str(sd.query_hostapis(d['hostapi'])['name']).upper()
    except Exception:
        return False


class _SenzaAsio(object):

    def __init__(self, sd):
        self._sd = sd

    def query_devices(self, *a, **k):
        if a or k:
            return self._sd.query_devices(*a, **k)
        out = []
        for d in self._sd.query_devices():
            dd = dict(d)
            if _asio(self._sd, d):
                dd['max_input_channels'] = 0
            out.append(dd)
        return out

    def __getattr__(self, n):
        return getattr(self._sd, n)


def _pulito(nome):

    import re
    n = str(nome or '')
    m = re.search(r'\(@[^;]*;.*?;\((.*)\)\)\s*$', n, re.S)
    if m:
        n = n[:m.start()] + '(' + m.group(1) + ')'
    return ' '.join(n.split())


class _Nome(str):

    def __contains__(self, k):
        import re
        k = str(k)
        if not k:
            return True
        return re.search(r'(?<![a-z0-9])' + re.escape(k) + r'(?![a-z0-9])', str(self)) is not None

    def lower(self):
        return _Nome(str.lower(self))


def _chi_si():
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
    if _spenta():
        return False
    from moduli import registratore_v2 as RV
    if getattr(RV, '_ver346', 0) == _VER:
        return True
    if not getattr(RV, '_o346_consiglio', None):
        RV._o346_consiglio = RV.consiglio
    o = RV._o346_consiglio

    def consiglio(sd, asio_disponibile=False, *a, **k):
        vero = _SenzaAsio(sd)
        c = o(vero, asio_disponibile, *a, **k)
        try:
            testo = str(c.get('testo') or '')
            nome = None
            if c.get('multitraccia') and c.get('device') is not None:
                nome = _pulito(sd.query_devices(c['device']).get('name'))

                c0 = o(sd, asio_disponibile, *a, **k)
                if c0.get('multitraccia') and c0.get('device') is not None:
                    c['device'] = c0['device']
            if nome:
                for vecchio in ('Mixer digitale X-AIR', 'X-AIR digital mixer'):
                    if testo.startswith(vecchio):
                        testo = vecchio.replace('X-AIR', 'X-AIR (%s)' % nome, 1) + testo[len(vecchio):]
                        break
                c['testo'] = testo
        except Exception as e:
            print('[346] nome: %s' % e)
        return c

    if not getattr(RV, '_o346_ingressi', None):
        RV._o346_ingressi = RV._ingressi
    oi = RV._o346_ingressi

    def _ingressi(sd, *a, **k):
        L = [(i, _pulito(n), api) for i, n, api in oi(sd, *a, **k)]


        out = []
        for i, n, api in L:
            l = n.lower()
            if len(n) <= 31 and any(len(m) > len(n) and m.lower().startswith(l) for _j, m, _a in L):
                continue
            out.append((i, _Nome(n), api))
        return out

    RV._ingressi = _ingressi
    RV.consiglio = consiglio
    RV._ver346 = _VER
    print('[346] Registratore: consiglio dal mixer collegato davvero (v%d)' % _VER)
    return True
