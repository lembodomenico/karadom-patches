# 349 - MIDI: la misura segue i cambi nel brano

_VER = 3
A_CALDO = True



def _versione_5312():
    for dove, come in (('moduli.versione', 'APP_VERSION'), ('moduli.ui', 'APP_VERSION'),
                       ('moduli.updater', 'CURRENT_VERSION')):
        try:
            v = str(getattr(__import__(dove, fromlist=[come]), come) or '')
            if v:
                return tuple(int(x) for x in v.strip().split('.')[:3] if x.isdigit()) >= (5, 3, 12)
        except Exception:
            continue
    return False


def _escluso():
    try:
        from moduli.licensing import load_license
        d = load_license() or {}
        t = ' '.join(str(v) for v in d.values()).upper()
        return ('VANZINI' in t or any(x in t for x in ('3DCB-B3E0-C35B-FAED', '605C-14CE-1283-C667',
                                                        '1B25-7EF8-276F-092F', '013A-7810-D94B-9E58')))
    except Exception:
        return False


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_349', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _mappa_misure(mid):
    import math
    tpq = mid.ticks_per_beat or 480
    tempi, mis = {}, {}
    for tr in mid.tracks:
        ab = 0
        for m in tr:
            ab += m.time
            if m.type == 'set_tempo' and m.tempo > 0:
                tempi[ab] = m.tempo
            elif m.type == 'time_signature' and m.numerator > 0 and m.denominator > 0:
                mis[ab] = (m.numerator, m.denominator)
    if 0 not in tempi:
        tempi[0] = 500000
    if 0 not in mis:
        mis[0] = (4, 4)
    tm, ms, pt, pu = [], 0.0, 0, tempi[0]
    for t in sorted(tempi):
        ms += (t - pt) * pu / 1000.0 / tpq
        tm.append((ms, t, tempi[t]))
        pt, pu = t, tempi[t]
    tk = sorted(mis)
    out, bat = [], 0
    for i, t in enumerate(tk):
        n, d = mis[t]
        lb = tpq * 4.0 / d
        out.append((t, n, d, bat, lb))
        if i + 1 < len(tk):
            bat += max(1, int(math.ceil((tk[i + 1] - t) / (lb * n) - 1e-9)))
    return {'tpq': tpq, 'tempi': tm, 'ms': [x[0] for x in tm], 'misure': out, 'tk': tk}


def battuta_al_tempo(mp, ms):
    import bisect
    i = max(0, bisect.bisect_right(mp['ms'], ms) - 1)
    m0, t0, u = mp['tempi'][i]
    tick = t0 + (ms - m0) * 1000.0 * mp['tpq'] / u + 1e-6
    j = max(0, bisect.bisect_right(mp['tk'], tick) - 1)
    t, n, d, bat, lb = mp['misure'][j]
    q = max(0.0, (tick - t) / lb)
    return bat + int(q // n) + 1, int(q % n) + 1, n, d


_ULTIMO = {}


def _apri_ricorda(p, *a, **k):
    mid = _apri_ricorda._prima(p, *a, **k)
    _ULTIMO['p'], _ULTIMO['mid'] = p, mid
    return mid


def _extract(self, file_path):
    self._misure349 = None
    return type(self)._o349_extract(self, file_path)


def _extract_midi(self, filepath):
    ok = type(self)._o349_extract_midi(self, filepath)
    try:
        if not _spenta():
            import moduli.midi_riparo as R
            u = _ULTIMO.get('mid') if _ULTIMO.get('p') == filepath else None
            mp = _mappa_misure(u if u is not None else (getattr(R, '_o311_apri', None) or R.apri)(filepath))
            _ULTIMO.clear()
            self._misure349 = mp
            self.time_signature_num, self.time_signature_den = mp['misure'][0][1], mp['misure'][0][2]
            if len(mp['misure']) > 1:
                print('[349] misura che cambia: %d cambi, si parte in %d/%d' % (len(mp['misure']) - 1, mp['misure'][0][1], mp['misure'][0][2]))
    except Exception as e:
        self._misure349 = None
        print('[349] %s' % e)
    return ok


def _load_text(self, full_text, syllables, engine=None, *a, **k):
    self._mis349 = getattr(engine, '_misure349', None) if engine is not None else None
    self._sig349 = None
    r = type(self)._o349_load_text(self, full_text, syllables, engine, *a, **k)
    try:
        mp = self._mis349
        if mp:
            self.signature_label.config(text='%d / %d' % (mp['misure'][0][1], mp['misure'][0][2]))
    except Exception:
        pass
    return r


def _update_info_bar(self, time_ms):
    type(self)._o349_update_info_bar(self, time_ms)
    mp = getattr(self, '_mis349', None)
    if not mp:
        return
    try:
        bar, beat, n, d = battuta_al_tempo(mp, time_ms)
        self.current_label.config(text='%d : %d' % (bar, beat))
        if self._sig349 != (n, d):
            self._sig349 = (n, d)
            self.signature_label.config(text='%d / %d' % (n, d))
    except Exception:
        pass


def apply():
    if not _versione_5312() or _escluso():
        return False
    try:
        from moduli import engine as E
        from moduli import monitor as M
    except Exception as e:
        print('[349] modulo non trovato: %s' % e)
        return False
    if hasattr(E, '_mappa_misure'):
        return True
    C = None
    for v in vars(E).values():
        if isinstance(v, type) and 'extract_midi' in v.__dict__ and 'extract' in v.__dict__:
            C = v
            break
    K = getattr(M, 'KaraokeMonitor', None)
    if C is None or K is None or '_update_info_bar' not in K.__dict__ or 'load_text' not in K.__dict__:
        print('[349] funzioni non trovate')
        return False
    for cls, nomi in ((C, (('extract', _extract), ('extract_midi', _extract_midi))),
                      (K, (('load_text', _load_text), ('_update_info_bar', _update_info_bar)))):
        for nome, nuova in nomi:
            if '_o349_' + nome.lstrip('_') not in cls.__dict__:
                setattr(cls, '_o349_' + nome.lstrip('_'), cls.__dict__[nome])
            setattr(cls, nome, nuova)
    try:
        import moduli.midi_riparo as R
        if getattr(R.apri, '__name__', '') != '_apri_ricorda':
            _apri_ricorda._prima = R.apri
            R.apri = _apri_ricorda
    except Exception as e:
        print('[349] %s' % e)
    print('[349] MIDI: la misura segue i cambi nel brano (v%d)' % _VER)
    return True
