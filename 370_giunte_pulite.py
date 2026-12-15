# 370 - base devocalizzata: giunte senza scoppi, e quella gia' finita non si rifa' mentre suona

A_CALDO = True
_VER = 1
BORDO = 5120      # campioni in piu' guardati prima e dopo ogni pezzo
CODA = 2048       # campioni consegnati oltre la fine del pezzo
ENTRA = 1323      # 30 ms
ESCE = 700        # 16 ms: CODA - ESCE resta piu' lunga di ENTRA


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_370', '1')) == '0'
    except Exception:
        return False


def _chi_si():
    import os
    if (os.environ.get('COMPUTERNAME', '') or '').upper() == 'DOMMSI':
        return True
    try:
        from moduli.licensing import load_license
        d = load_license() or {}
        return (str(d.get('nome', '')).strip().lower(),
                str(d.get('cognome', '')).strip().lower()) == ('marco', 'corradini')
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
                return tuple(int(x) for x in v.split('.')[:3]) >= (5, 3, 12)
        except Exception:
            continue
    return False


def _devocalizza(dv):
    if '_o370_apri' not in dv.__dict__:
        dv._o370_apri, dv._o370_base = dv.apri, dv.base_del_pezzo

    def apri(modo=None, avviso=None):
        sess, win, lungo, sr = dv._o370_apri(modo, avviso)
        m = getattr(sess, 'mis', None)
        if isinstance(m, dict) and lungo > 8 * BORDO:
            m['lungo370'] = lungo
            dv.CODA = CODA
            lungo -= 2 * BORDO
        return sess, win, lungo, sr

    def base_del_pezzo(sess, win, pezzo, mix=None, a=None):
        m = getattr(sess, 'mis', None)
        lungo = m.get('lungo370') if isinstance(m, dict) else None
        n = pezzo.shape[1]
        if not lungo or n > lungo - 2 * BORDO:
            return dv._o370_base(sess, win, pezzo, mix, a)
        import numpy as np
        if mix is None or a is None:
            mix, a = pezzo, 0
        da, tot = int(a) - BORDO, mix.shape[1]
        x = mix[:, max(0, da):max(0, min(tot, da + lungo))]
        sx = max(0, -da)
        x = np.pad(x, ((0, 0), (sx, lungo - sx - x.shape[1]))).astype('float32')
        y = dv._o370_base(sess, win, x)
        return y[:, BORDO:BORDO + n + max(0, min(CODA, tot - int(a) - n))]
    dv.apri, dv.base_del_pezzo = apri, base_del_pezzo


def _voce_scrivi_pezzo(self, f, inizio, a, base, sr, sfuma_ms=30):
    """Entra sfumando da quello che c'era e ci torna sfumando: nessun gradino ne' davanti ne' dietro."""
    import numpy as np
    nuovo = np.clip(base.T, -1.0, 1.0).astype(np.float32)
    n = len(nuovo)

    def vecchio(da, quanti):
        f.seek(inizio + (a + da) * 4)
        g = f.read(quanti * 4)
        if len(g) != quanti * 4:
            return None
        return np.frombuffer(g, dtype='<i2').reshape(-1, 2).astype(np.float32) / 32767.0
    try:
        if n > ENTRA + ESCE:
            if a > 0:
                v = vecchio(0, ENTRA)
                if v is not None:
                    r = np.linspace(0.0, 1.0, ENTRA, dtype=np.float32)[:, None]
                    nuovo[:ENTRA] = v * (1.0 - r) + nuovo[:ENTRA] * r
            # il pezzo in fondo al brano finisce col file: dopo non c'e' niente da raccordare
            f.seek(inizio + (a + n) * 4)
            if len(f.read(4)) == 4:
                v = vecchio(n - ESCE, ESCE)
                if v is not None:
                    r = np.linspace(1.0, 0.0, ESCE, dtype=np.float32)[:, None]
                    nuovo[-ESCE:] = v * (1.0 - r) + nuovo[-ESCE:] * r
    except Exception as e:
        print('[370] giunta: %s' % e)
    f.seek(inizio + a * 4)
    f.write(np.rint(nuovo * 32767.0).astype('<i2').tobytes())
    f.flush()


def _sistema(C):
    import os
    import time
    for n in ('_voce_prepara', '_voce_separa_avanti', '_voce_pulisci_temporanei'):
        if '_o370' + n not in C.__dict__:
            setattr(C, '_o370' + n, getattr(C, n))
    C._voce_scrivi_pezzo = _voce_scrivi_pezzo

    def _al_lavoro(self, p):
        p = os.path.abspath(str(p)).lower()
        return any(x[0] == p for x in list(self.__dict__.get('_voce_file_al_lavoro') or ()))

    def _voce_prepara(self, sorgente, quanto, chiave=None):
        p = C._o370_voce_prepara(self, sorgente, quanto, chiave)
        try:
            if p and not os.path.exists(p + '.giunte'):
                suona = getattr(getattr(self, 'bass_engine', None), 'current_file', None)
                libero = not _al_lavoro(self, p) and os.path.abspath(str(suona or '')).lower() != os.path.abspath(p).lower()
                if time.time() - os.path.getmtime(p) > 5 and libero:
                    # base fatta prima di questa patch: ha gli scoppi dentro, si rifa'
                    os.remove(p)
                    for s in ('', '.cori', '.tutta'):
                        if os.path.exists(p + '.completo' + s):
                            os.remove(p + '.completo' + s)
                    self._voce_log('[370] base di prima con gli scoppi: la rifaccio')
                    p = C._o370_voce_prepara(self, sorgente, quanto, chiave)
                    libero = True
                if p and libero:
                    open(p + '.giunte', 'wb').close()
        except Exception as e:
            print('[370] prepara: %s' % e)
        return p

    def _finito(p):
        if os.path.exists(p + '.completo') or os.path.exists(p + '.completo.tutta'):
            return True
        from moduli import devocalizza as dv
        return os.path.exists(p + '.completo.%s' % dv.modo_scelto())

    def _voce_separa_avanti(self, file_giu, sorgente, da_ms, turno, modo=None, marca=True, chiave_mia=None):
        if modo is None:
            try:
                segno = None if chiave_mia else getattr(self, '_voce_turno_segno', None)
                fermo = 0
                while not _finito(file_giu) and fermo < 6:
                    if _al_lavoro(self, file_giu):
                        if not fermo and not self.__dict__.get('_detto370'):
                            self._detto370 = True
                            self._voce_log('[370] questa base la sta gia- finendo un altro: aspetto')
                        fermo = 0
                    elif not self.__dict__.get('_detto370'):
                        break
                    else:
                        fermo += 1
                    time.sleep(0.5)
                    if not self._voce_stesso_lavoro(segno):
                        return None
                self._detto370 = False
                if _finito(file_giu):
                    self._voce_log('[370] base gia- finita: non la rifaccio')
                    self._voce_avanzamento = (1, 1)
                    self._voce_nota(chiave_mia, av=(1, 1))
                    return True
            except Exception as e:
                print('[370] lavoro: %s' % e)
        return C._o370_voce_separa_avanti(self, file_giu, sorgente, da_ms, turno, modo=modo, marca=marca,
                                          chiave_mia=chiave_mia)

    def _voce_pulisci_temporanei(self):
        import glob
        import tempfile
        segni = [p for s in ('completo*', 'giunte')
                 for p in glob.glob(os.path.join(tempfile.gettempdir(), 'kd_voce_*.wav.' + s))]
        r = C._o370_voce_pulisci_temporanei(self)
        for p in segni:
            # la base e' rimasta: resta anche il segno che e' finita
            if os.path.exists(p.rsplit('.wav.', 1)[0] + '.wav') and not os.path.exists(p):
                try:
                    with open(p, 'wb') as f:
                        f.write(b'fatto\n')
                except Exception:
                    pass
        return r
    C._voce_prepara = _voce_prepara
    C._voce_separa_avanti = _voce_separa_avanti
    C._voce_pulisci_temporanei = _voce_pulisci_temporanei


def apply():
    if _spenta() or not _versione_5312():
        return False
    import moduli.devocalizza as dv
    import moduli.system as ms
    C = ms.KaraokeMonitorSystem
    if getattr(C, '_ver370', None) == _VER:
        return True
    _devocalizza(dv)
    _sistema(C)
    C._ver370 = _VER
    print('[370] giunte pulite')
    return True


try:
    apply()
except Exception as _e:
    print('patch 370: %s' % _e)
