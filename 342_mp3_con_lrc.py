# 342 - MP3 + LRC nella stessa cartella

_VER = 11
_INSIEME = 3
_ORA = set()
_BLOCCO = __import__('threading').Lock()
_FATTI = set()
_STATO = {}
_ARRIVI = {}
_VEDERE = []
_VISTA = [None]
_LIB = [None]
_GRIGIO = ('#3d4148', '#9aa0a8')
A_CALDO = True
_AUDIO = ('.mp3', '.wav', '.ogg', '.flac', '.m4a', '.wma', '.aac', '.opus', '.mp2')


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


def _versione_5312():
    return _versione_vera() and _chi_si()


def _versione_vera():
    for dove, come in (('moduli.versione', 'APP_VERSION'), ('moduli.ui', 'APP_VERSION'),
                       ('moduli.updater', 'CURRENT_VERSION')):
        try:
            v = str(getattr(__import__(dove, fromlist=[come]), come) or '')
            if v:
                return tuple(int(x) for x in v.strip().split('.')[:3] if x.isdigit()) >= (5, 3, 12)
        except Exception:
            continue
    return False


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_342', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _lrc_accanto(file_path):
    import os
    base = os.path.splitext(file_path)[0]
    for est in ('.lrc', '.LRC', '.Lrc'):
        if os.path.isfile(base + est):
            return base + est
    try:
        cart, nome = os.path.split(base)
        basso = nome.lower() + '.lrc'
        for f in os.listdir(cart or '.'):
            if f.lower() == basso:
                return os.path.join(cart, f)
    except Exception:
        pass
    return None


def _lrc_leggi(percorso):
    import re
    dati = open(percorso, 'rb').read()
    if dati[:2] in (b'\xff\xfe', b'\xfe\xff'):
        testo = dati.decode('utf-16', errors='replace')
    else:
        try:
            testo = dati.decode('utf-8-sig')
        except UnicodeDecodeError:
            testo = dati.decode('cp1252', errors='replace')
    tempo = re.compile(r'\[(\d{1,3}):(\d{1,2})(?:[.:](\d{1,3}))?\]')
    dentro = re.compile(r'<(\d{1,3}):(\d{1,2})(?:[.:](\d{1,3}))?>')
    etichetta = re.compile(r'^\[([A-Za-z#]+):(.*)\]\s*$')

    def ms(m):
        f = m.group(3) or '0'
        f = int(f) * (100 if len(f) == 1 else 10 if len(f) == 2 else 1)
        return (int(m.group(1)) * 60 + int(m.group(2))) * 1000 + f

    info, righe, ricco = {}, [], False
    for riga in testo.replace('\r\n', '\n').replace('\r', '\n').split('\n'):
        riga = riga.strip('\ufeff')
        if not riga.strip():
            continue
        e = etichetta.match(riga.strip())
        if e and not tempo.match(riga.strip()):
            info[e.group(1).lower()] = e.group(2).strip()
            continue
        tempi, pos = [], 0
        s = riga.lstrip()
        while True:
            m = tempo.match(s, pos)
            if not m:
                break
            tempi.append(ms(m))
            pos = m.end()
        if not tempi:
            continue
        resto = s[pos:]
        pezzi, ultimo, t_ultimo = [], 0, None
        for m in dentro.finditer(resto):
            prima = resto[ultimo:m.start()]
            if prima and (t_ultimo is not None or prima.strip()):
                pezzi.append((prima, t_ultimo))
            t_ultimo, ultimo = ms(m), m.end()
        coda = resto[ultimo:]
        if coda and (t_ultimo is not None or coda.strip()):
            pezzi.append((coda, t_ultimo))
        if any(t is not None for _, t in pezzi):
            ricco = True
        for t in tempi:
            righe.append((t, pezzi))
    righe.sort(key=lambda r: r[0])
    try:
        sposta = int(float(info.get('offset', '0') or 0))
    except Exception:
        sposta = 0
    return info, righe, ricco, sposta


def _lrc_sillabe(righe, ricco, sposta):
    sill = []
    n = len(righe)
    for i, (t0, pezzi) in enumerate(righe):
        scritto = ''.join(p for p, _ in pezzi)
        if not scritto.strip():
            continue
        dopo = None
        for j in range(i + 1, n):
            if righe[j][0] > t0:
                dopo = righe[j][0]
                break
        segni = []
        if any(t is not None for _, t in pezzi):
            base = t0
            for p, t in pezzi:
                if t is None:
                    t = base
                base = t
                segni.append([p, t])
        elif ricco or len(scritto.split()) < 2:
            segni.append([scritto.strip(), t0])
        else:
            parole = scritto.split()
            lettere = sum(len(p) for p in parole) or 1
            dura = max(1200, lettere * 110)
            if dopo is not None:
                dura = min(dura, max(300, dopo - t0 - 150))
            passato = 0
            for k, p in enumerate(parole):
                segni.append([p + (' ' if k < len(parole) - 1 else ''), t0 + int(dura * passato / lettere)])
                passato += len(p)
        puliti, avanti = [], ''
        for p, t in segni:
            p = avanti + p
            corpo = p.rstrip(' ')
            avanti = p[len(corpo):]
            if corpo:
                puliti.append([corpo, t])
        if not puliti:
            continue
        puliti[0][0] = puliti[0][0].lstrip(' ')
        if sill:
            puliti[0][0] = '\n' + puliti[0][0]
        for p, t in puliti:
            sill.append((p, max(0, int(t) - sposta)))
    return sill


def _lrc_scarto(voce, sr, tempi_ms, largo_s=60.0):
    import numpy as np
    passo = 0.01
    n = int(sr * passo)
    m = len(voce) // n
    dur_ms = m * 10
    tempi = [t for t in tempi_ms if 0 <= t < dur_ms]
    if m < 3000 or len(tempi) < 25:
        return None
    e = np.sqrt((np.asarray(voce[:m * n], dtype=np.float32).reshape(m, n) ** 2).mean(1) + 1e-12)
    liv = 20 * np.log10(e + 1e-6)
    tetto = np.percentile(liv, 95)
    liv = np.maximum(liv, tetto - 45)
    att = np.concatenate([np.zeros(3), np.maximum(0, liv[3:] - liv[:-3])])
    canta = (liv > tetto - 22).astype(np.float32)
    imp = np.zeros(m, dtype=np.float32)
    occ = np.zeros(m, dtype=np.float32)
    ts = sorted(tempi)
    for i, t in enumerate(ts):
        a = int(t // 10)
        if a < m:
            imp[a] += 1
        fine = ts[i + 1] if i + 1 < len(ts) else t + 800
        b = int(min(fine, t + 1500) // 10)
        occ[a:min(b, m)] = 1
    k = np.exp(-0.5 * (np.arange(-12, 13) / 4.0) ** 2)
    att = np.convolve(att, k, 'same')
    imp = np.convolve(imp, k, 'same')
    L = int(largo_s / passo)
    N = 1
    while N < m + L + 1:
        N *= 2

    def corr(x, y):
        x = x - x.mean()
        y = y - y.mean()
        c = np.fft.irfft(np.fft.rfft(x, N) * np.conj(np.fft.rfft(y, N)), N)
        c = np.concatenate([c[-L:], c[:L + 1]])
        s = c.std() or 1.0
        return (c - c.mean()) / s
    ca = corr(att, imp)
    co = corr(canta, occ)
    tot = ca + co
    j = int(np.argmax(tot))
    lontano = tot.copy()
    lontano[max(0, j - 45):j + 46] = -1e9
    distacco = float(tot[j] - lontano.max())
    forza = float(tot[j])
    a0 = max(0, j - 40)
    j = a0 + int(np.argmax(ca[a0:j + 41]))
    return (j - L) * 10, forza, distacco


_IN_MISURA = set()
_APP = [None]
_VISTI = set()
_CODA = []
_OPERAIO = []
_UNO_ALLA_VOLTA = __import__('threading').Lock()


def _scarti_dove():
    import os
    return os.path.join(os.environ.get('LOCALAPPDATA') or os.path.expanduser('~'), 'KaraDom', 'lrc_scarti.json')


def _scarto_chiave(audio, lrc):
    import os
    a = os.stat(audio)
    l = os.stat(lrc)
    return '%s|%d|%d|%d|%d' % (os.path.abspath(audio).lower(), a.st_size, int(a.st_mtime), l.st_size, int(l.st_mtime))


def _scarti_leggi():
    import json
    try:
        with open(_scarti_dove(), encoding='utf-8') as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def _scarto_salva(chiave, ms):
    import json
    import os
    d = _scarti_leggi()
    d[chiave] = int(ms)
    try:
        os.makedirs(os.path.dirname(_scarti_dove()), exist_ok=True)
        tmp = _scarti_dove() + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(d, f)
        os.replace(tmp, _scarti_dove())
    except Exception as e:
        print('[342] scarto non salvato: %s' % e)


def _app_di(engine):
    import gc
    try:
        for d in gc.get_referrers(engine):
            if isinstance(d, dict) and d.get('engine') is engine and 'monitor' in d:
                for o in gc.get_referrers(d):
                    if getattr(o, '__dict__', None) is d:
                        return o
    except Exception:
        pass
    return None


def _applica_vivo(engine, audio):
    import os
    try:
        if engine is None:
            return
        app = _APP[0] or _app_di(engine)
        if app is None:
            return
        cf = getattr(app, 'current_file', None)
        if not cf or os.path.abspath(str(cf)).lower() != os.path.abspath(audio).lower():
            return
        if getattr(engine, '_lrc342', None) != os.path.abspath(audio).lower():
            return

        def fai():
            try:
                cf2 = getattr(app, 'current_file', None)
                if not cf2 or os.path.abspath(str(cf2)).lower() != os.path.abspath(audio).lower():
                    return
                if not extract_lrc(engine, audio):
                    return
                if engine.full_text:
                    engine._split_long_lines()
                app.monitor.load_text(engine.full_text, engine.syllables_data, engine, audio)
                pub = getattr(app, 'monitor_pubblico', None)
                if pub:
                    pub.monitor_frame.load_text(engine.full_text, engine.syllables_data, engine, os.path.basename(audio))
                print('[342] testo spostato sul brano che suona')
            except Exception as e:
                print('[342] spostamento a brano avviato non riuscito: %s' % e)
        app.master.after(0, fai)
    except Exception as e:
        print('[342] %s' % e)


def _misura(engine, audio, chiave, tempi):
    with _UNO_ALLA_VOLTA:
        _misura_ora(engine, audio, chiave, tempi)


def _misura_ora(engine, audio, chiave, tempi):
    import time
    try:
        import numpy as np
        from moduli import devocalizza as dv
        if not dv.pronto():
            print('[342] scarto LRC non misurato: il modello della voce non e- sul PC')
            return
        app = _APP[0] or _app_di(engine)
        if app is not None and app.__dict__.get('_voce_file_al_lavoro'):
            print('[342] scarto LRC: rimandato, la devocalizzazione sta lavorando')
            return
        t0 = time.time()
        modo = dv.modo_scelto()
        if (dv.tutti_i_modelli().get(modo) or {}).get('tipo') == 'roformer':
            modo = dv.PREDEFINITO
        sess, win, CH, SR = dv.apri(modo)
        mix = dv._leggi_audio(audio)
        ts = sorted(tempi)
        da = max(0.0, ts[min(8, len(ts) - 1)] / 1000.0 - 25.0)
        a0 = int(da * SR)
        fino = min(mix.shape[1], a0 + int(120 * SR))
        voce = np.zeros(max(0, fino - a0), dtype=np.float32)
        for a in range(a0, fino, CH):
            pez = mix[:, a:a + CH]
            vero = pez.shape[1]
            if vero < CH:
                pez = np.pad(pez, ((0, 0), (0, CH - vero)))
            b = dv.base_del_pezzo(sess, win, pez, mix, a)[:, :vero]
            n = min(vero, fino - a, b.shape[1])
            voce[a - a0:a - a0 + n] = (mix[:, a:a + n] - b[:, :n]).mean(0)
        r = _lrc_scarto(voce[::5], SR // 5, [t - da * 1000.0 for t in ts], largo_s=20.0)
        if not r or r[1] < 5.0 or r[2] < 0.8:
            print('[342] scarto LRC: misura incerta (%s), testo lasciato com-e- (%.0f s)' % (r, time.time() - t0))
            _scarto_salva(chiave, 0)
            return
        scarto = r[0] - 110
        if abs(scarto) < 150:
            scarto = 0
        _scarto_salva(chiave, scarto)
        print('[342] scarto LRC misurato: %+d ms (forza %.1f, distacco %.1f, %.0f s)' % (scarto, r[1], r[2], time.time() - t0))
        if scarto:
            _applica_vivo(engine if engine is not None else getattr(_APP[0], 'engine', None), audio)
    except Exception as e:
        print('[342] scarto LRC non misurato: %s' % e)
    finally:
        _IN_MISURA.discard(chiave)


def extract_lrc(self, file_path):
    try:
        percorso = _lrc_accanto(file_path)
        if not percorso:
            return False
        info, righe, ricco, sposta = _lrc_leggi(percorso)
        chiave = noto = None
        try:
            chiave = _scarto_chiave(file_path, percorso)
            noto = _scarti_leggi().get(chiave)
        except Exception:
            pass
        sill = _lrc_sillabe(righe, ricco, sposta - (noto or 0))
        if not sill:
            print('❌ LRC: nessuna riga con i tempi in %s' % percorso)
            return False
        sill = [(s, max(0, t)) for s, t in sill]
        try:
            import os
            self._lrc342 = os.path.abspath(file_path).lower()
            if noto is None and chiave and chiave not in _IN_MISURA and len(sill) >= 25:
                import threading
                _IN_MISURA.add(chiave)
                threading.Thread(target=_misura, args=(self, file_path, chiave, [t for _s, t in sill]),
                                 daemon=True, name='lrc342').start()
            elif noto:
                print('[342] LRC spostato di %+d ms (misura salvata)' % noto)
        except Exception as e:
            print('[342] %s' % e)
        sill = self._adjust_first_lines(sill)
        sill = self._remove_initial_silence(sill)
        sill = self._add_instrumental_breaks(sill)
        self.syllables_data = sill
        self.full_text = ''.join(s for s, t in sill)
        self.is_video = False
        dura = self._get_audio_duration_ms(file_path, getattr(self, '_cached_file_data', None))
        self.total_duration_ms = dura if dura > 0 else sill[-1][1]
        titolo = (info.get('ti') or '').strip()
        if not titolo:
            for riga in self.full_text.split('\n')[:10]:
                riga = riga.strip()
                if riga and 'RIGHTS' not in riga.upper() and '(' not in riga:
                    titolo = riga
                    break
        if titolo:
            self.title = titolo[:50]
        print('✅ LRC: %d sillabe, %d righe (%s)' % (len(sill), len(righe), 'tempi per parola' if ricco else 'tempi per riga'))
        return True
    except Exception as e:
        print('❌ LRC: %s' % e)
        return False


def _chiave_testo(percorso):
    import os
    app = _APP[0]
    try:
        if app is not None:
            return app._voce_chiave(percorso)
    except Exception:
        pass
    return os.path.abspath(percorso).lower()


def _archivio_file(percorso):
    import hashlib
    import os
    d = os.path.join(os.environ.get('LOCALAPPDATA') or os.path.expanduser('~'), 'KaraDom', 'testi_al_volo')
    return os.path.join(d, hashlib.sha1(str(_chiave_testo(percorso)).encode('utf-8')).hexdigest()[:16] + '.json')


def _archivio_sillabe(percorso):
    import json
    import os
    try:
        cf = _archivio_file(percorso)
        if not os.path.exists(cf):
            return [], ''
        with open(cf, encoding='utf-8') as f:
            esito = json.load(f)
        if esito.get('esito') not in ('sillabe', 'righe') or int(esito.get('v') or 0) < 4:
            return [], ''
        from moduli.system import KaraokeMonitorSystem as S
        return S._testo_sillabe(None, esito), str(esito.get('titolo') or '')
    except Exception as e:
        print('[342] archivio: %s' % e)
        return [], ''


def extract_archivio(self, file_path):
    try:
        sill, titolo = _archivio_sillabe(file_path)
        if len(sill) < 10:
            return False
        sill = self._adjust_first_lines(sill)
        sill = self._remove_initial_silence(sill)
        sill = self._add_instrumental_breaks(sill)
        self.syllables_data = sill
        self.full_text = ''.join(s for s, t in sill)
        self.is_video = False
        dura = self._get_audio_duration_ms(file_path, getattr(self, '_cached_file_data', None))
        self.total_duration_ms = dura if dura > 0 else sill[-1][1]
        if titolo:
            self.title = titolo.upper()[:50]
        print('✅ Testo dall-archivio: %d sillabe' % len(sill))
        return True
    except Exception as e:
        print('❌ Testo dall-archivio: %s' % e)
        return False


def _gia_chiesto(percorso):
    import json
    import os
    import time
    cf = _archivio_file(percorso)
    try:
        with open(cf, encoding='utf-8') as f:
            esito = json.load(f).get('esito')
        return esito in ('sillabe', 'righe') or (os.path.getmtime(cf) > 1797435780 and time.time() - os.path.getmtime(cf) < 86400)
    except Exception:
        return False


def _mostra_vivo(percorso):
    import os
    app = _APP[0]
    if app is None:
        return
    mio = os.path.abspath(percorso).lower()

    def fai():
        try:
            e = app.engine
            cf = getattr(app, 'current_file', None)
            if not cf or os.path.abspath(str(cf)).lower() != mio:
                return
            if getattr(e, 'is_video', False) or getattr(e, 'syllables_data', None):
                return
            if not extract_archivio(e, percorso):
                return
            if e.full_text:
                e._split_long_lines()
            app.monitor.load_text(e.full_text, e.syllables_data, e, percorso)
            pub = getattr(app, 'monitor_pubblico', None)
            if pub:
                pub.monitor_frame.load_text(e.full_text, e.syllables_data, e, os.path.basename(percorso))
            print('[342] testo arrivato: lo mostro sul brano che suona')
        except Exception as x:
            print('[342] testo a brano avviato: %s' % x)
    app.master.after(0, fai)


def _subito(percorso):
    import os
    k = os.path.abspath(percorso).lower()
    if k in _ORA or k in _FATTI:
        return
    for i in range(len(_CODA) - 1, -1, -1):
        if os.path.abspath(_CODA[i]).lower() == k:
            del _CODA[i]
    _VISTI.add(percorso.lower())
    _CODA.insert(0, percorso)
    _chiama_operai()


def _dentro(percorso):
    try:
        from mutagen.id3 import ID3
        d = ID3(percorso)
        v = []
        for k in ('TPE1', 'TIT2'):
            f = d.get(k)
            s = ' '.join(str(x) for x in (getattr(f, 'text', None) or []))
            v.append(' '.join(s.replace('\x00', ' ').split()).strip(' -_'))
        a, t = v
        if not a and ' - ' in t:
            a, t = [x.strip() for x in t.split(' - ', 1)]
        if len(a) >= 2 and len(t) >= 2 and not a.isdigit():
            return a, t
    except Exception:
        pass
    return '', ''


def _archivio_chiedi(percorso):
    import os
    import struct
    import tempfile
    app = _APP[0]
    try:
        if app is None or not app._testo_acceso():
            return
        if _gia_chiesto(percorso):
            return
        chiave = _chiave_testo(percorso)
        wav = os.path.join(tempfile.gettempdir(), 'kd_lrc342_vuoto.wav')
        if not os.path.exists(wav):
            with open(wav, 'wb') as f:
                f.write(b'RIFF' + struct.pack('<I', 36) + b'WAVEfmt ' + struct.pack('<IHHIIHH', 16, 1, 2, 44100, 176400, 4, 16) + b'data' + struct.pack('<I', 0))
        nome = os.path.splitext(os.path.basename(percorso))[0]
        artista, titolo = _dentro(percorso)
        if artista and titolo:
            print('[342] dentro il file: %s - %s' % (artista[:50], titolo[:60]))
        else:
            artista, titolo = app._testo_artista_titolo(nome)
        print('[342] %s: senza testo e senza LRC, chiedo all-archivio' % nome[:60])
        app._testo_chiedi_ora(chiave, percorso, wav, artista, titolo, nome, True)
        if ((app.__dict__.get('_testo_pronto') or {}).get(chiave) or {}).get('esito') in ('sillabe', 'righe', 'niente'):
            return
        if app.__dict__.get('_voce_file_al_lavoro'):
            return
        import numpy as np
        from moduli import devocalizza as dv
        if not dv.pronto():
            return
        print('[342] %s: non e- in archivio, separo la voce e chiedo il testo' % nome[:60])
        modo = dv.modo_scelto()
        if (dv.tutti_i_modelli().get(modo) or {}).get('tipo') == 'roformer':
            modo = dv.PREDEFINITO
        with _UNO_ALLA_VOLTA:
            sess, win, CH, SR = dv.apri(modo)
            mix = dv._leggi_audio(percorso)
            tot = mix.shape[1]
            base = np.zeros((tot, 2), dtype='<i2')
            for a in range(0, tot, CH):
                pez = mix[:, a:a + CH]
                vero = pez.shape[1]
                if vero < CH:
                    pez = np.pad(pez, ((0, 0), (0, CH - vero)))
                bb = dv.base_del_pezzo(sess, win, pez, mix, a)[:, :vero]
                n = min(vero, bb.shape[1])
                base[a:a + n] = (np.clip(bb[:, :n], -1, 1) * 32767).astype('<i2').T
        wb = os.path.join(tempfile.gettempdir(), 'kd_lrc342_base_%d.wav' % __import__('threading').get_ident())
        dati = base.tobytes()
        with open(wb, 'wb') as f:
            f.write(b'RIFF' + struct.pack('<I', 36 + len(dati)) + b'WAVEfmt ' + struct.pack('<IHHIIHH', 16, 1, 2, SR, SR * 4, 4, 16) + b'data' + struct.pack('<I', len(dati)))
            f.write(dati)
        app._testo_chiedi_ora(chiave, percorso, wb, artista, titolo, nome, False)
        try:
            os.remove(wb)
        except Exception:
            pass
    except Exception as e:
        print('[342] archivio non chiesto: %s' % e)


def _prepara(percorso):
    import os
    try:
        from moduli.engine import KaraokeTextEngine as K
        if os.path.splitext(percorso)[1].lower() not in _AUDIO or not os.path.isfile(percorso):
            return
        if os.path.isfile(os.path.splitext(percorso)[0] + '.cdg'):
            return
        lrc = _lrc_accanto(percorso)
        e = K.__new__(K)
        K.__init__(e)
        orig = K.__dict__.get('_o342_extract') or K.extract
        try:
            orig(e, percorso)
        except Exception:
            pass
        if getattr(e, 'syllables_data', None) or getattr(e, 'is_video', False):
            return
        if lrc:
            chiave = _scarto_chiave(percorso, lrc)
            if chiave in _IN_MISURA or _scarti_leggi().get(chiave) is not None:
                return
            info, righe, ricco, sposta = _lrc_leggi(lrc)
            sill = _lrc_sillabe(righe, ricco, sposta)
            if len(sill) >= 25:
                print('[342] %s in scaletta: misuro lo scarto dell-LRC' % os.path.basename(percorso)[:60])
                _IN_MISURA.add(chiave)
                _misura(None, percorso, chiave, [max(0, t) for _s, t in sill])
            return
        _archivio_chiedi(percorso)
    except Exception as e:
        print('[342] preparazione: %s' % e)


def _chiama_operai():
    import threading
    with _BLOCCO:
        while len(_OPERAIO) < _INSIEME:
            t = threading.Thread(target=_operaio, daemon=True, name='lrc342_scaletta%d' % (len(_OPERAIO) + 1))
            _OPERAIO.append(t)
            t.start()


def _operaio():
    import os
    import threading
    import time
    vuoto = 0
    while vuoto < 60:
        p = None
        with _BLOCCO:
            if _CODA:
                p = _CODA.pop(0)
                k = os.path.abspath(p).lower()
                if k in _ORA:
                    continue
                _ORA.add(k)
        if p is None:
            vuoto += 1
            time.sleep(1)
            continue
        vuoto = 0
        try:
            _prepara(p)
        finally:
            _ORA.discard(k)
            _FATTI.add(k)
        _mostra_vivo(p)
        try:
            lib = _LIB[0]
            if lib is not None:
                lib.parent.after(0, lambda lib=lib: _colora(lib))
        except Exception:
            pass
    with _BLOCCO:
        me = threading.current_thread()
        if me in _OPERAIO:
            _OPERAIO.remove(me)


def _ha_testo(percorso):
    import os
    from moduli.engine import KaraokeTextEngine as K
    if os.path.isfile(os.path.splitext(percorso)[0] + '.cdg') or _lrc_accanto(percorso):
        return True
    e = K.__new__(K)
    K.__init__(e)
    orig = K.__dict__.get('_o342_extract') or K.extract
    try:
        orig(e, percorso)
    except Exception:
        return True
    if getattr(e, 'is_video', False):
        return True
    return bool(getattr(e, 'syllables_data', None))


def _guarda():
    import os
    import time
    fermo = 0
    while fermo < 20:
        if not _VEDERE:
            fermo += 1
            time.sleep(0.5)
            continue
        fermo = 0
        p = _VEDERE.pop(0)
        try:
            if os.path.isfile(p):
                _STATO[p.lower()] = _ha_testo(p)
                lib = _LIB[0]
                if not _STATO[p.lower()] and lib is not None:
                    lib.parent.after(0, lambda: _colora(lib))
        except Exception as e:
            print('[342] %s: %s' % (os.path.basename(p)[:50], e))
    _VISTA[0] = None


def _arrivato(percorso):
    import json
    import os
    cf = _archivio_file(percorso)
    try:
        k = (cf, os.path.getmtime(cf))
    except Exception:
        return False
    if k not in _ARRIVI:
        try:
            with open(cf, encoding='utf-8') as f:
                _ARRIVI[k] = json.load(f).get('esito') in ('sillabe', 'righe')
        except Exception:
            return False
    return _ARRIVI[k]


def _foto_grigia(cv, im):
    g = getattr(cv.create_text, '__globals__', {})
    fai, tieni = g.get('_foto_tipo'), g.get('_tieni_foto')
    if fai is None or tieni is None:
        return
    nome = cv.itemcget(im, 'image')
    f = fai(cv, 'SENZA', int(cv.tk.call('image', 'width', nome)), int(cv.tk.call('image', 'height', nome)))
    tieni(cv, f)
    cv.itemconfig(im, image=f)


def _colora(lib):
    try:
        cv = lib._sc_cv
        cv.delete('nota342')
        for r in list(getattr(lib, 'righe', None) or []):
            p, iid = r.get('path'), r.get('iid')
            if not iid or not isinstance(p, str) or _STATO.get(p.lower()) is not False:
                continue
            for it in cv.find_withtag('txt_ext_%s' % iid):
                cv.itemconfig(it, fill=_GRIGIO[1])
            foto = cv.find_withtag('g353t_%s' % iid)
            for it in cv.find_withtag('g335t'):
                if 'g335_%s' % iid in cv.gettags(it):
                    cv.itemconfig(it, fill='' if foto else _GRIGIO[0])
            if foto:
                _foto_grigia(cv, foto[0])
            if _arrivato(p):
                b = None
                for it in cv.find_withtag('g335t'):
                    if 'g335_%s' % iid in cv.gettags(it):
                        b = cv.bbox(it)
                b = b or cv.bbox('txt_ext_%s' % iid)
                if b:
                    cv.create_text(b[2] + lib._S(4), (b[1] + b[3]) // 2, text='\u266a', anchor='w', fill='#2ee66b',
                                   font=lib._F('Segoe UI Symbol', 14, 'bold'), tags=(iid, 'nota342'))
    except Exception:
        pass


def _scaletta_vista(lib):
    _LIB[0] = lib
    _scaletta_nuovi(lib)
    _caricato()
    _colora(lib)


def _caricato():
    import os
    try:
        app = _APP[0]
        cf = getattr(app, 'current_file', None)
        e = getattr(app, 'engine', None)
        if (isinstance(cf, str) and e is not None and os.path.splitext(cf)[1].lower() in _AUDIO
                and not getattr(e, 'is_video', False) and not getattr(e, 'syllables_data', None)):
            _subito(cf)
    except Exception as x:
        print('[342] %s' % x)


def _scaletta_nuovi(lib):
    import os
    import threading
    try:
        _APP[0] = getattr(lib, 'system', None) or _APP[0]
        prima = not _VISTI
        for r in list(getattr(lib, 'righe', None) or []):
            p = r.get('path') if isinstance(r, dict) else None
            if not isinstance(p, str) or not p or p.lower() in _VISTI:
                continue
            _VISTI.add(p.lower())
            if p.lower().startswith(('http://', 'https://')):
                continue
            if os.path.splitext(p)[1].lower() not in _AUDIO:
                continue
            _VEDERE.append(p)
            if prima:
                _CODA.append(p)
            else:
                _CODA.insert(0, p)
        if _VEDERE and _VISTA[0] is None:
            t = threading.Thread(target=_guarda, daemon=True, name='vista342')
            _VISTA[0] = t
            t.start()
        if _CODA:
            _chiama_operai()
    except Exception as e:
        print('[342] scaletta: %s' % e)


def _prova_lrc(self, file_path):
    import os
    try:
        if getattr(self, 'is_video', False) or getattr(self, 'syllables_data', None):
            return
        fp = getattr(self, '_current_file_path', None) or file_path
        if not isinstance(fp, str) or os.path.splitext(fp)[1].lower() not in _AUDIO:
            return
        if _lrc_accanto(fp):
            if extract_lrc(self, fp) and self.full_text:
                self._split_long_lines()
            return
        if extract_archivio(self, fp):
            if self.full_text:
                self._split_long_lines()
            return
        app = _APP[0] or _app_di(self)
        if app is not None and getattr(app, 'engine', None) is self:
            _APP[0] = app
            _subito(fp)
    except Exception as e:
        print('[342] %s' % e)


def apply():
    if _spenta() or not _versione_5312():
        return False
    try:
        from moduli.engine import KaraokeTextEngine as K
    except Exception:
        return False
    if hasattr(K, 'extract_lrc') and not getattr(K, '_g342', False):
        return True
    if getattr(K, '_ver342', None) == _VER:
        return True
    if '_o342_extract' not in K.__dict__:
        K._o342_extract = K.extract

    def extract(self, file_path):
        r = K._o342_extract(self, file_path)
        if r and getattr(K, '_ver342', None) is not None:
            _prova_lrc(self, file_path)
        return r

    extract._p342 = True
    if getattr(K.extract, '_p342', False) or not getattr(K, '_g342', False):
        K.extract = extract
        K._g342 = True
    mio = globals()
    for vecchio in list(vars(K).values()):
        try:
            g = getattr(vecchio, '__globals__', None)
            if getattr(vecchio, '_p342', False) and g is not None and g is not mio:
                g.update(dict((k, v) for k, v in mio.items() if not k.startswith('__')))
        except Exception as e:
            print('[342] %s' % e)
    K._ver342 = _VER
    try:
        from moduli.libreria import LibreriaSlider as Lb
        if '_o342_redraw' not in Lb.__dict__:
            Lb._o342_redraw = Lb._sc_redraw_all

        def _sc_redraw_all(self, *a, **k):
            r = Lb._o342_redraw(self, *a, **k)
            _scaletta_vista(self)
            return r

        _sc_redraw_all._p342 = True
        if getattr(Lb._sc_redraw_all, '_p342', False) or not getattr(Lb, '_g342', False):
            Lb._sc_redraw_all = _sc_redraw_all
            Lb._g342 = True
        if '_o342_salva' not in Lb.__dict__:
            Lb._o342_salva = Lb.salva_righe

            def salva_righe(self, *a, **k):
                r = Lb._o342_salva(self, *a, **k)
                _scaletta_vista(self)
                return r

            salva_righe._p342 = True
            Lb.salva_righe = salva_righe
        for vecchio in list(vars(Lb).values()):
            g = getattr(vecchio, '__globals__', None)
            if getattr(vecchio, '_p342', False) and g is not None and g is not mio:
                g.update(dict((k, v) for k, v in mio.items() if not k.startswith('__')))
    except Exception as e:
        print('[342] scaletta non agganciata: %s' % e)
    try:
        import gc
        from moduli.libreria import LibreriaSlider as Lb
        for o in gc.get_objects():
            if type(o) is Lb and getattr(o, 'righe', None):
                o.parent.after(1500, lambda o=o: _scaletta_vista(o))
                break
    except Exception as e:
        print('[342] %s' % e)
    print('[342] MP3 + LRC nella stessa cartella (v%d)' % _VER)
    return True
