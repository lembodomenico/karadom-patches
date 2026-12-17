# 346 - Registratore: nel consiglio verde il mixer collegato davvero


_VER = 3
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


_VISTI = [None]


def _windows():
    """Gli ingressi che Windows ha adesso."""
    import ctypes
    from ctypes import wintypes as w

    class Caps(ctypes.Structure):
        _fields_ = [('m', w.WORD), ('p', w.WORD), ('v', w.UINT), ('n', w.WCHAR * 32), ('f', w.DWORD), ('c', w.WORD), ('r', w.WORD)]
    u = ctypes.WinDLL('winmm')
    u.waveInGetDevCapsW.argtypes = [ctypes.c_size_t, ctypes.c_void_p, w.UINT]
    out = []
    for i in range(u.waveInGetNumDevs()):
        c = Caps()
        if u.waveInGetDevCapsW(i, ctypes.byref(c), ctypes.sizeof(c)) == 0:
            out.append(c.n.strip())
    return tuple(sorted(out))


def _letti(sd):
    """Gli stessi ingressi come li ricorda KaraDom."""
    out = []
    for d in sd.query_devices():
        if d['max_input_channels'] > 0 and 'MME' in sd.query_hostapis(d['hostapi'])['name'] and 'Sound Mapper' not in d['name']:
            out.append(d['name'].strip()[:31].strip())
    return tuple(sorted(out))


def _cambiati(sd):
    ora = _windows()
    return ora != (_VISTI[0] if _VISTI[0] is not None else _letti(sd))


def _occupato(sd):
    import gc
    for o in gc.get_objects():
        try:
            if isinstance(o, sd._StreamBase) and not o.closed:
                return True
        except Exception:
            pass
    return False


def _rileggi(r):
    """Rifa' l'elenco degli ingressi. I dispositivi scelti restano quelli, anche se cambiano numero."""
    import sounddevice as sd
    from moduli.database import Database as D
    from moduli import registratore as MR
    from moduli import registratore_v2 as RV
    if r.is_recording:
        return False
    if getattr(r, 'is_monitoring', False):
        r._stop_monitor()
    if _occupato(sd):
        print('[346] ingressi in uso: elenco non riletto')
        return False

    def chi(i):
        try:
            d = sd.query_devices(int(str(i).split(':')[0]))
            return (d['name'], d['hostapi']) if d['max_input_channels'] > 0 else None
        except Exception:
            return None

    def dove(c):
        return next((i for i, d in enumerate(sd.query_devices()) if c and (d['name'], d['hostapi']) == c and d['max_input_channels'] > 0), None)

    def nome(c):
        return c[0].strip().lower()[:31].strip() if c else None
    salvato = str(D.get_config('rec_device', '') or '')
    dev, mic = chi(salvato) if salvato else None, chi(D.get_config('rec_mic', '') or 'x')
    if dev and salvato.split(':', 1)[-1].replace('\U0001f39b\ufe0f', '').strip().lower()[:20] != dev[0].strip().lower()[:20]:
        dev = None
    asio = bool(getattr(MR, 'ASIO_REC_AVAILABLE', False))
    try:
        c = RV.consiglio(sd, asio)
        automatico = dev is None or (c.get('device') is not None and nome(chi(c['device'])) == nome(dev))
        prima = c.get('testo')
    except Exception:
        automatico, prima = dev is None, None
    sd._terminate()
    sd._initialize()
    _VISTI[0] = _windows()
    i = dove(dev)
    D.set_config('rec_device', '%d: %s' % (i, dev[0]) if i is not None else '')
    j = dove(mic)
    D.set_config('rec_mic', '' if j is None else str(j))
    r.selected_device, r.selected_mic = i, j
    r.preferred_device = D.get_config('rec_device', '') or ''
    try:
        if automatico and RV.consiglio(sd, asio).get('testo') != prima:
            # nessuno aveva scelto a mano: si passa al consiglio nuovo
            D.set_config('rec_device', '')
            r.preferred_device = ''
    except Exception as e:
        print('[346] consiglio: %s' % e)
    print('[346] ingressi riletti: %s' % ', '.join(_VISTI[0]))
    return True


def _aggancia(R):
    if R is None:
        return
    for n in ('_scan_devices', '_scan_devices_headless'):
        if '_o346' + n not in R.__dict__:
            setattr(R, '_o346' + n, getattr(R, n))
    o_scan, o_head = R.__dict__['_o346_scan_devices'], R.__dict__['_o346_scan_devices_headless']

    def prova(r, sempre=False):
        try:
            import sounddevice as sd
            if sempre or _cambiati(sd):
                _rileggi(r)
        except Exception as e:
            print('[346] rilettura: %s' % e)

    def guarda(r, fin):
        try:
            if r.window is not fin or not fin.winfo_exists():
                return
            import sounddevice as sd
            if not r.is_recording and not getattr(r, 'is_monitoring', False) and _cambiati(sd):
                if getattr(r, '_346_forse', None) == _windows():      # fermo da un giro: i driver hanno finito
                    r._346_forse = None
                    r._scan_devices()
                else:
                    r._346_forse = _windows()
        except Exception as e:
            print('[346] guarda: %s' % e)
        try:
            fin.after(1500, lambda: guarda(r, fin))
        except Exception:
            pass

    def _scan_devices(self):
        fin = getattr(self, 'window', None)
        gia = getattr(self, '_346_fin', None) is fin
        prova(self, gia)                  # a finestra aperta e' il tasto Aggiorna: si rilegge sempre
        r = o_scan(self)
        if fin is not None and not gia:
            self._346_fin = fin
            fin.after(1500, lambda: guarda(self, fin))
        return r

    def _scan_devices_headless(self):
        prova(self)
        try:
            _consigliato()
        except Exception as e:
            print('[346] senza finestra: %s' % e)
        self.preferred_device = _salvato()
        return o_head(self)

    def _consigliato():
        """Se non c'e' un ingresso scelto, vale il consiglio (prima tornava sul primo della lista)."""
        import sounddevice as sd
        from moduli.database import Database as D
        from moduli import registratore as MR
        from moduli import registratore_v2 as RV
        s = str(_salvato())
        try:
            d = sd.query_devices(int(s.split(':')[0]))
            if d['max_input_channels'] > 0 and d['name'].strip().lower()[:20] == s.split(':', 1)[1].replace('\U0001f39b\ufe0f', '').strip().lower()[:20]:
                return
        except Exception:
            pass
        c = RV.consiglio(sd, bool(getattr(MR, 'ASIO_REC_AVAILABLE', False)))
        if c.get('device') is not None:
            D.set_config('rec_device', '%d: %s' % (c['device'], sd.query_devices(c['device'])['name']))
            if c.get('multitraccia') is not None:
                D.set_config('rec_multitrack', 'true' if c['multitraccia'] else 'false')

    def _salvato():
        from moduli.database import Database
        return Database.get_config('rec_device', '') or ''
    R._scan_devices, R._scan_devices_headless = _scan_devices, _scan_devices_headless

    if '_o346_canali' not in R.__dict__:
        R._o346_canali = R._asio_channels_from_config
    o_can = R.__dict__['_o346_canali']

    def _asio_channels_from_config(self):
        """16 e 17 insieme (Main L/R del mixer) sono un file solo, stereo: mix."""
        L = o_can(self)
        if L and [16] in [c for _n, c in L] and [17] in [c for _n, c in L]:
            L = [(n, c) for n, c in L if c not in ([16], [17])] + [('mix', [16, 17])]
        return L
    R._asio_channels_from_config = _asio_channels_from_config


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
    try:
        from moduli import registratore as MR
        _aggancia(getattr(MR, 'Registratore', None))
    except Exception as e:
        print('[346] aggancio: %s' % e)
    RV._ver346 = _VER
    print('[346] Registratore: consiglio dal mixer collegato davvero (v%d)' % _VER)
    return True
