# 311 - midi m-live: sillabe sulle note della melodia

_VER = 2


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


_VOC = set('AEIOUÀÁÈÉÌÍÒÓÙÚaeiouàáèéìíòóùú')
_LIQ = set('LRlr')


def _sillabe_parola(w):
    """Sillabe di una parola italiana (regole di base, come si canta)."""
    n = len(w)
    vi = [i for i, c in enumerate(w) if c in _VOC]
    if len(vi) <= 1:
        return [w]
    # nuclei: gruppi di vocali; iato solo tra a/e/o forti
    nuclei = []
    i = 0
    while i < n:
        if w[i] in _VOC:
            j = i + 1
            while j < n and w[j] in _VOC:
                a, b = w[j - 1].upper(), w[j].upper()
                if a in 'AEOÀÈÉÒÓ' and b in 'AEOÀÈÉÒÓ':
                    break
                j += 1
            nuclei.append((i, j))
            i = j
        else:
            i += 1
    if len(nuclei) <= 1:
        return [w]
    tagli = []
    for (a0, a1), (b0, b1) in zip(nuclei, nuclei[1:]):
        cons = w[a1:b0]
        k = len(cons)
        if k == 0:
            t = a1
        elif k == 1:
            t = a1
        else:
            c0, c1 = cons[0].upper(), cons[1].upper()
            if c0 == c1 or c0 in 'LMNR' and c1 not in 'H' and not (k >= 2 and c1 in 'LR' and c0 not in 'LMNR'):
                t = a1 + 1                       # doppie, l/m/n/r + consonante: si dividono
            elif c0 == 'S':
                t = a1                           # s impura va con la sillaba dopo
            elif c1 in 'LRH':
                t = a1                           # muta + liquida / ch gh
            else:
                t = a1 + 1
            # cons non alfabetiche (apostrofo) restano attaccate a sinistra
        tagli.append(t)
    out, p = [], 0
    for t in tagli:
        if t > p:
            out.append(w[p:t])
            p = t
    out.append(w[p:])
    return [s for s in out if s]


def _sillabe_riga(riga):
    """[(sillaba, fine_parola)] - l'apostrofo unisce le parole (ALL'EUROPA)."""
    res = []
    for parola in riga.split():
        pezzi = _sillabe_parola(parola) if any(c.isalpha() for c in parola) else [parola]
        # se un pezzo non ha vocali (es. "L'") si attacca al successivo
        fusi = []
        for s in pezzi:
            if fusi and not any(c in _VOC for c in fusi[-1]):
                fusi[-1] += s
            else:
                fusi.append(s)
        if len(fusi) > 1 and not any(c in _VOC for c in fusi[-1]):
            fusi[-2] += fusi.pop()
        for k, s in enumerate(fusi):
            res.append([s, k == len(fusi) - 1])
    return res


def _sinalefe(sill, quante):
    """Unisce fine parola vocale + inizio parola vocale (come si canta), fino a 'quante'."""
    i = 0
    while quante > 0 and i < len(sill) - 1:
        a, b = sill[i], sill[i + 1]
        if a[1] and a[0][-1:] in _VOC and b[0][:1] in _VOC:
            a[0] = a[0] + ' ' + b[0]
            a[1] = b[1]
            del sill[i + 1]
            quante -= 1
        else:
            i += 1
    return sill


def _aggiungi_sillabe(mid):
    import mido
    tr0 = mid.tracks
    # c'e' gia' testo a sillabe? allora non si tocca niente
    for t in tr0:
        for m in t:
            if m.type in ('lyrics', 'text') and not str(getattr(m, 'text', '')).startswith('@'):
                return False
    tpb = mid.ticks_per_beat
    eventi = []                                  # (tick, tipo, dato)
    for t in tr0:
        ab = 0
        for m in t:
            ab += m.time
            if m.type == 'sysex' and len(m.data) >= 5 and tuple(m.data[:3]) == (0x00, 0x20, 0x24):
                eventi.append((ab, 'sx', m.data[4], bytes(m.data[5:])))
            elif m.type == 'note_on' and m.velocity > 0:
                eventi.append((ab, 'on', m.channel, m.note))
            elif m.type == 'note_off' or (m.type == 'note_on' and m.velocity == 0):
                eventi.append((ab, 'off', m.channel, m.note))
    eventi.sort(key=lambda e: e[0])
    pagine, cur = [], None
    for ab, ti, a, b in eventi:
        if ti != 'sx':
            continue
        if a in (4, 5, 6, 7):
            txt = b.rstrip(b'\n').decode('latin-1', 'replace').strip()
            if cur is None:
                cur = [ab, []]
                pagine.append(cur)
            cur[1].append(txt)
        elif a == 8:
            cur = None
    if len(pagine) < 2:
        return False
    # note per canale (inizio, durata in tick)
    note = {c: [] for c in range(16)}
    aperte = {}
    for ab, ti, a, b in eventi:
        if ti == 'on':
            aperte[(a, b)] = len(note[a])
            note[a].append([ab, 0])
        elif ti == 'off' and (a, b) in aperte:
            k = aperte.pop((a, b))
            note[a][k][1] = ab - note[a][k][0]
    vere = [(t, ls) for t, ls in pagine
            if not any(x.startswith('"') for x in ls[:1])
            and not any(k in ' '.join(ls).lower() for k in ('www.', '(c)', 'songservice', 'by m-live'))]
    if not vere:
        return False
    fine = [vere[i + 1][0] if i + 1 < len(vere) else 10 ** 12 for i in range(len(vere))]
    sill_pag = [sum(len(_sillabe_riga(r)) for r in ls) for _, ls in vere]
    # canale della melodia: quello che per pagina ha tante note quante sillabe (di solito il 4)
    best, punti = None, None
    for c in (3,):                               # M-Live: la melodia e' SEMPRE il canale 4
        if len(note[c]) < 20:
            continue
        err = 0
        for (t0, _), t1, s in zip(vere, fine, sill_pag):
            nn = sum(1 for x in note[c] if t0 <= x[0] < t1)
            err += abs(nn - s)
        err = err / max(1, sum(sill_pag))
        if punti is None or err < punti:
            best, punti = c, err
    if best is None or punti > 0.35:
        print('[311] melodia non trovata (scarto %s): testo a righe come prima' % punti)
        return False
    nuova = mido.MidiTrack()
    lyr = []
    for pi, ((t0, righe), t1) in enumerate(zip(vere, fine)):
        nn = [x for x in note[best] if t0 <= x[0] < t1]
        sill = []
        for ri, r in enumerate(righe):
            s = _sillabe_riga(r)
            if s:
                s[0].append(True)           # prima sillaba della riga
            sill.extend(s)
        if not sill:
            continue
        if len(sill) > len(nn):
            sill = _sinalefe(sill, len(sill) - len(nn))
        if len(nn) > len(sill):          # note in piu' (melismi): via le piu' corte
            togli = sorted(range(1, len(nn)), key=lambda k: nn[k][1])[:len(nn) - len(sill)]
            nn = [x for k, x in enumerate(nn) if k not in set(togli)]
        tempi = []
        if nn:
            for k in range(len(sill)):
                if k < len(nn):
                    tempi.append(nn[k][0])
                else:                     # sillabe senza nota: dopo l'ultima, a passi corti
                    tempi.append(nn[-1][0] + (k - len(nn) + 1) * tpb // 4)
        else:                             # pagina senza melodia: righe distribuite come prima
            passo = (min(t1, t0 + 15 * tpb * 2) - t0) / max(1, len(sill))
            tempi = [int(t0 + k * passo) for k in range(len(sill))]
        prima = True
        for s, tk in zip(sill, tempi):
            inizio_riga = len(s) > 2 and s[2]
            if inizio_riga and not (pi == 0 and prima):
                if prima and pi > 0:
                    lyr.append((tk, '\n'))
                lyr.append((tk, '\r'))
            prima = False
            lyr.append((tk, s[0] + (' ' if s[1] else '')))
    lyr.sort(key=lambda x: x[0])
    ab = 0
    for tk, tx in lyr:
        nuova.append(mido.MetaMessage('lyrics', text=tx, time=max(0, tk - ab)))
        ab = max(ab, tk)
    mid.tracks.append(nuova)
    print('[311] M-Live: %d sillabe sulle note del canale %d' % (sum(1 for _, t in lyr if t not in ('\r', '\n')), best + 1))
    return True


import threading
_qui = threading.local()
_orig_apri = [None]


def _apri(p, *a, **k):
    mid = _orig_apri[0](p, *a, **k)
    if getattr(_qui, 'attivo', False):          # solo dentro extract_midi, solo in questo filo
        try:
            _aggiungi_sillabe(mid)
        except Exception as e:
            print('[311] sillabe non aggiunte: %s' % e)
    return mid


def _extract_midi(self, filepath):
    _qui.attivo = True
    try:
        return type(self)._o311_extract_midi(self, filepath)
    finally:
        _qui.attivo = False


def _load_file(self, file_path, *a, **k):
    ok = type(self)._o311_load_file(self, file_path, *a, **k)
    # canale 4 (melodia) muto anche se il MIDI parte prima che esista il mixer (doppio clic sul file)
    try:
        if ok and str(file_path).lower().endswith(('.mid', '.midi', '.kar')) and not getattr(self, 'mixer_ref', None):
            fs = getattr(self, 'fs', None)
            if fs is not None and hasattr(fs, 'set_channel_mute'):
                fs.set_channel_mute(3, True)
                print('[311] canale 4 muto (mixer non ancora aperto)')
    except Exception as e:
        print('[311] muto canale 4: %s' % e)
    return ok


def apply():
    if not _versione_5312():
        return False
    try:
        from moduli import engine as E
        import moduli.midi_riparo as R
        from moduli import system as S
    except Exception as e:
        print('[311] modulo non trovato: %s' % e)
        return False
    C = None
    for v in vars(E).values():
        if isinstance(v, type) and 'extract_midi' in v.__dict__:
            C = v
            break
    K = getattr(S, 'KaraokeMonitorSystem', None)
    if C is None or K is None or 'load_file' not in K.__dict__:
        print('[311] funzioni non trovate')
        return False
    if _orig_apri[0] is None:
        _orig_apri[0] = getattr(R, '_o311_apri', None) or R.apri
        R._o311_apri = _orig_apri[0]
    R.apri = _apri
    if getattr(C, '_ver311', None) != _VER:
        if '_o311_extract_midi' not in C.__dict__:
            C._o311_extract_midi = C.__dict__['extract_midi']
        C.extract_midi = _extract_midi
        C._ver311 = _VER
    if getattr(K, '_ver311', None) != _VER:
        if '_o311_load_file' not in K.__dict__:
            K._o311_load_file = K.__dict__['load_file']
        K.load_file = _load_file
        K._ver311 = _VER
    print('[311] M-Live a sillabe')
    return True
