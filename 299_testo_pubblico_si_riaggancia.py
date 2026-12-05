# 299 - Testo del monitor pubblico (disegnato dal motore): dopo un cambio di schermi si riaggancia da solo

_VER = 1
A_CALDO = True

# [05-12-2026] Utente: "sul monitor secondario vedo il testo di un brano che non c'entra niente".
# Diario DOMMSI: 11:39 e 11:43 "Recovery display topology" (schermi cambiati), dal brano delle 11:47 il motore da'
# 'disegno: access violation reading 0x28' ~30 volte al secondo (3983 in 2 minuti): la superficie di disegno del testo
# era nata sullo schermo di prima e non vale piu'; il secondario resta fermo sull'ultima immagine (brano vecchio,
# misura vecchia). Ieri 20:25 stesso difetto, poi KaraDom "non risponde".
# Ora: al primo errore la superficie del testo si rifa' da capo (finestra + disegnatore sullo schermo nuovo);
# se dopo 3 tentativi non va, il testo del pubblico torna disegnato come nella 5.3.11 (niente schermo fermo).
# Video (MP4, YouTube, pubblico specchio della 298): la 297 rifaceva solo il disegnatore sulla stessa finestra SDL;
# dal 2o tentativo ora si rifa' anche la finestra SDL sullo schermo nuovo (stessa finestrella di Windows).
# CDG e testo MP3/MIDI/KAR: stesso orologio del principale (gia' cosi'), superficie rifatta come sopra.
# Vale dalla 5.3.12 in poi (utente: "fallo per tutti, dalla 12 in poi").
# Spegnibile: patch_299=0.

import time


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_299', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _versione_5312():
    """Vero dalla 5.3.12 in poi."""
    for dove, come in (('moduli.versione', 'APP_VERSION'), ('moduli.ui', 'APP_VERSION'),
                       ('moduli.updater', 'CURRENT_VERSION')):
        try:
            v = str(getattr(__import__(dove, fromlist=[come]), come) or '')
            if v:
                n = tuple(int(x) for x in v.strip().split('.')[:3] if x.isdigit())
                return n >= (5, 3, 12)
        except Exception:
            continue
    return False


def _log(m):
    try:
        from moduli import testo_motore as T
        T._log(m)
    except Exception:
        print('[TESTO-MOTORE] %s' % m)


def _butta_superficie(self):
    try:
        self._svuota()
    except Exception:
        pass
    u, self.u = self.u, None
    self.nascosta = True
    if u is not None:
        try:
            u.distruggi()
        except Exception:
            pass


def _disegna_ora(self):
    try:
        r = self._o299_disegna()
        if self.u is not None and not self.morta:
            if getattr(self, '_tent299', 0):
                _log('superficie del testo rifatta: il pubblico disegna di nuovo (299)')
            self._tent299 = 0
        return r
    except Exception as e:
        tot = getattr(self, '_tot299', 0) + 1
        self._tot299 = tot
        if tot == 1 or tot % 200 == 0:
            _log('ERRORE disegno del testo (%d): %s' % (tot, e))
        ora = time.monotonic()
        if ora - getattr(self, '_t299', 0) < 1.0:
            return 0.05
        self._t299 = ora
        self._tent299 = getattr(self, '_tent299', 0) + 1
        _butta_superficie(self)
        if self._tent299 > 3:
            # non si riaggancia: il testo del pubblico torna a Tk (come la 5.3.11)
            self.attiva = False
            self.morta = True
            try:
                self.mon._testo_motore_spento = True
            except Exception:
                pass
            _log('testo del pubblico: superficie non rifatta dopo 3 tentativi, torna al disegno della 5.3.11 (299)')
            try:
                self.sch.lettori.remove(self)
            except Exception:
                pass
            return None
        _log('schermi cambiati? superficie del testo buttata, si rifa\' (tentativo %d) (299)' % self._tent299)
        return 0.05


def _crea_renderer(self):
    """_Uscita._crea_renderer: se e' un rifacimento dopo errori (297), dal 2o si rifa' anche la finestra SDL."""
    try:
        if getattr(self, '_tent297', 0) >= 2 and self.win and self.figlia:
            from moduli import karadom_engine as E
            lib = E._sdl.lib
            try:
                lib.SDL_DestroyWindow(self.win)
            except Exception:
                pass
            self.win = lib.SDL_CreateWindowFrom(E.ctypes.c_void_p(self.figlia))
            E._log('finestra SDL del video rifatta sullo schermo nuovo: %s (299)' % ('ok' if self.win else E._sdl.errore()))
            if not self.win:
                return False
    except Exception as e:
        _log('299 finestra video: %s' % e)
    return self._o299_crea_renderer()


def apply():
    if _spenta() or not _versione_5312():
        return False
    try:
        from moduli import testo_motore as T
    except Exception as e:
        print('[299] testo del motore non trovato: %s' % e)
        return False
    L = getattr(T, 'Lavagna', None)
    if L is None:
        return False
    if getattr(L, '_ver299', None) != _VER:
        if '_o299_disegna' not in L.__dict__:
            L._o299_disegna = L.__dict__['_disegna_ora']
        L._disegna_ora = _disegna_ora
        L._ver299 = _VER
    try:
        from moduli import karadom_engine as KE
        U = KE._Uscita
        if getattr(U, '_ver299', None) != _VER:
            if '_o299_crea_renderer' not in U.__dict__:
                U._o299_crea_renderer = U.__dict__['_crea_renderer']
            U._crea_renderer = _crea_renderer
            U._ver299 = _VER
    except Exception as e:
        print('[299] video: %s' % e)
    print('[299] testo del pubblico: dopo un cambio di schermi si riaggancia da solo (anche il video)')
    return True
