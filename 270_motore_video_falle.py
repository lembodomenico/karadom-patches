# 270 - motore video: l'orologio lo da' l'audio (come K5) + falle chiuse (file vecchio, muto, senza finestra, orologio)

import threading
import time
import ctypes

_VER = 1

# [28-11-2026] Prove sul motore vero (C:\KARAOKE, file della serata 27-11):
#  1) OROLOGIO: adesso() era l'orologio del PC e l'audio lo rincorreva con silenzi, tagli e spinte. Ora, come K5
#     (FFmpeg + BASS, audio padrone), quando c'e' audio l'ora del brano e' cio' che BASS ha SUONATO davvero
#     (BASS_ChannelGetPosition: sul canale tempo da' gia' la posizione nel file, provato a 0,8 / 1 / 1,5),
#     smussata e mai all'indietro; l'orologio del PC solo senza audio, prima dell'audio o se l'audio si ferma.
#     Silenzio/taglio SOLO per i buchi veri del file (> 0,4 s fra un pezzo e l'altro).
#  2) FILE VECCHIO: un file di rete che non rispondeva, 15 s dopo metteva in ERRORE il brano nuovo -> la lettura
#     vecchia non comanda piu' il lettore (stato, fine, durata) se non e' piu' la sua.
#  3) MUTO: l'audio non si leggeva piu': coda video gonfiata a 3 s e, sugli MP3, letto tutto il file in 6 s ->
#     tolto il muto, SILENZIO fino alla fine. Ora col muto il volume va a 0 e il canale continua a girare.
#  4) SENZA FINESTRA (chiusa o non ancora data): la lettura si fermava, l'audio finiva e il brano non finiva
#     mai -> i fotogrammi gia' passati da piu' di 0,3 s si buttano se nessuno li disegna.
#  5) OROLOGIO letto a meta' mentre un altro filo lo cambia (TypeError) -> letture e scritture in ordine sicuro.
#  6) DOPPIO SALTO: il primo fotogramma del salto vecchio non cancella piu' un salto nuovo gia' chiesto.


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_270', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _log(msg):
    try:
        print('[270] %s' % msg)
    except Exception:
        pass


class _Guardia(object):
    """Il lettore visto dalla lettura: se la lettura non e' piu' quella in corso, non comanda niente."""
    __slots__ = ('_v', '_r')

    def __init__(self, lp, r):
        object.__setattr__(self, '_v', lp)
        object.__setattr__(self, '_r', r)

    def __getattr__(self, n):
        if n == '_muto':
            return False            # l'audio si legge sempre: col muto si abbassa il volume, non si salta
        return getattr(self._v, n)

    def __setattr__(self, n, v):
        setattr(self._v, n, v)

    def _sua(self):
        return self._v._rip is self._r and not self._r.fine.is_set()

    def _cambia_stato(self, s):
        if self._sua():
            return self._v._cambia_stato(s)

    def _finito(self):
        if self._sua():
            return self._v._finito()

    def _lunghezza_nota(self, ms):
        if self._sua():
            return self._v._lunghezza_nota(ms)


def _installa(KE):
    R = KE._Riproduzione
    B = KE._Bass
    BPS = float(B.BPS)

    class _Pigro(object):
        """BASS preso al momento (si carica al primo brano, non all'avvio)."""
        fatto = False

        def __getattr__(self, n):
            lib = KE._bass.b
            if not _Pigro.fatto and lib is not None:
                lib.BASS_ChannelGetPosition.restype = ctypes.c_uint64
                lib.BASS_ChannelGetPosition.argtypes = [ctypes.c_uint32, ctypes.c_uint32]
                lib.BASS_ChannelIsActive.restype = ctypes.c_uint32
                lib.BASS_ChannelIsActive.argtypes = [ctypes.c_uint32]
                _Pigro.fatto = True
            return getattr(lib, n)
    b = _Pigro()
    NIENTE = 0xFFFFFFFFFFFFFFFF

    o_init = R.__init__
    o_apri = R._apri_audio
    o_chiudi = R._chiudi_audio
    o_svuota = R._svuota_audio

    def __init__(self, lettore, *a, **k):
        o_init(self, lettore, *a, **k)
        self.lp = _Guardia(lettore, self)
        self._k_ancora = None          # (ora del brano, perf_counter): l'orologio smussato
        self._k_ultimo = -1e9          # ultima ora data (mai all'indietro)
        self._k_inizio = None          # ora del brano del primo campione nel canale
        self._k_dopo = None            # ora del brano subito dopo l'ultimo campione spinto
        self._k_corr = 0               # silenzi/tagli fatti (solo buchi veri)
        self._k_gen = self.salto_gen   # salto che la lettura sta servendo

    def _vero(self):
        lp = self.lp
        return lp._v if isinstance(lp, _Guardia) else lp

    # ---- orologio ----
    def _sentito(self):
        """Ora del brano che BASS ha suonato davvero, o None (niente audio che gira)."""
        c = self.canale
        t0 = self.__dict__.get('_k_inizio')
        if not c or t0 is None or not self.primo_pronto.is_set():
            return None
        try:
            if b.BASS_ChannelIsActive(c) != 1:          # 1 = sta suonando; 2 = senza dati; 3 = in pausa
                return None
            p = b.BASS_ChannelGetPosition(c, 0)
        except Exception:
            return None
        if p == NIENTE:
            return None
        return t0 + p / BPS

    def adesso(self):
        for _ in range(3):
            bm = self.base_muro
            med = self.base_media
            if self.base_muro is bm:
                break
        if bm is None or self.in_pausa:
            return med
        ora = time.perf_counter()
        rate = self.rate
        an = self.__dict__.get('_k_ancora')
        pc = (an[0] + (ora - an[1]) * rate) if an is not None else (med + (ora - bm) * rate)
        a = _sentito(self)
        if a is not None:
            err = a - pc
            if an is None or abs(err) > 0.2:
                self._k_ancora = (a, ora)
                pc = a
            elif abs(err) > 0.004:                       # piccoli scarti: si rientra piano (non si vede)
                self._k_ancora = (an[0] + err * 0.25, an[1])
                pc += err * 0.25
        v = pc
        u = self.__dict__.get('_k_ultimo', -1e9)
        if u - 1.0 < v < u:
            v = u                                        # mai all'indietro (salvo i salti veri)
        self._k_ultimo = v
        return v

    def _riparti_orologio(self, t):
        self._diff_storia.clear()
        self.base_muro = None
        self._k_ancora = None
        self._k_ultimo = -1e9
        self.base_media = t
        self.base_muro = time.perf_counter() if not self.in_pausa else None

    def pausa(self, si):
        if si == self.in_pausa:
            return
        t = self.adesso()
        if si:
            self.base_muro = None
            self.base_media = t
            self.in_pausa = True
            self._k_ancora = None
            if self.canale:
                b.BASS_ChannelPause(self.canale)
        else:
            self.in_pausa = False
            if self.primo_pronto.is_set() and self.salto is None:
                self._riparti_orologio(t)
            if self.canale:
                b.BASS_ChannelPlay(self.canale, False)

    def salta(self, sec):
        with self.lock:
            self.base_muro = None
            self._k_ancora = None
            self._k_ultimo = -1e9
            self.salto = max(0.0, sec)
            self.salto_gen += 1
            self.base_media = self.salto

    # ---- audio ----
    def _apri_audio(self):
        self._k_inizio = self._k_dopo = None
        self._k_ancora = None
        return o_apri(self)

    def _chiudi_audio(self):
        self._k_inizio = self._k_dopo = None
        return o_chiudi(self)

    def _svuota_audio(self):
        self._k_gen = self.salto_gen
        return o_svuota(self)

    def _volume(self):
        if self.canale:
            lp = _vero(self)
            v = 0.0 if lp._muto else lp._volume / 100.0
            b.BASS_ChannelSetAttribute(self.canale, B.ATTRIB_VOL, float(v))

    def _spingi_audio(self, af, t):
        """L'audio va a BASS cosi' com'e': e' lui l'orologio. Silenzio/taglio solo per i buchi veri del file."""
        n = af.samples
        if n <= 0:
            return
        src = self.sorgente or self.canale
        if not src:
            return
        ptr = af.planes[0].buffer_ptr
        salta = 0
        dopo = self._k_dopo
        if dopo is None or self._k_inizio is None:
            self._k_inizio = t
        else:
            buco = t - dopo
            if buco > 0.4:                               # nel file manca audio: silenzio della stessa durata
                sil = int(buco * B.RATE)
                if sil > 0:
                    z = (ctypes.c_float * (sil * 2))()
                    b.BASS_StreamPutData(src, z, sil * 8)
                    self._k_corr += 1
            elif buco < -0.4:                            # pezzo che si sovrappone: si toglie la parte doppia
                salta = min(n, int(-buco * B.RATE))
                self._k_corr += 1
        if salta < n:
            b.BASS_StreamPutData(src, ctypes.c_void_p(ptr + salta * 8), (n - salta) * 8)
        fine = t + n / float(B.RATE)
        self._k_dopo = fine if dopo is None else max(fine, dopo)
        self.t_fine_audio = self._k_dopo

    # ---- video ----
    def _primo_g(self, t, gen):
        if self.primo_pronto.is_set():
            return
        with self.lock:
            if gen is not None and gen != self.salto_gen:
                return                                   # e' gia' stato chiesto un salto nuovo: si serve quello
            self.salto = None
            self.base_muro = None
            self.base_media = t
            self.primo_pronto.set()
        if not self.in_pausa and self.lp._vuole_suonare:
            self._riparti_orologio(t)
            if self.canale:
                b.BASS_ChannelPlay(self.canale, False)
            self.lp._cambia_stato(KE.State.Playing)

    def _primo(self, t):
        return _primo_g(self, t, self.__dict__.get('_k_gen'))

    def _butta_vecchi(self):
        """Fotogrammi gia' passati da piu' di 0,3 s che nessuno ha disegnato (finestra chiusa / mai data)."""
        if not self.primo_pronto.is_set() or self.in_pausa:
            return
        lim = self.adesso() - 0.3
        while self.video:
            try:
                if self.video[0].t >= lim:
                    break
                self.ultima_foto = self.video.popleft()
            except IndexError:
                break

    def _metti_video(self, foto, gen):
        giri = 0
        while len(self.video) >= self.CODA_VIDEO and not self.fine.is_set():
            if self.salto_gen != gen:
                return
            if self.canale and self.primo_pronto.is_set() and not self.in_pausa \
                    and len(self.video) < self._coda_max() and self._in_coda_audio() < 0.5:
                break
            giri += 1
            if giri % 25 == 0:
                _butta_vecchi(self)
            time.sleep(0.004)
        self.video.append(foto)
        self.ultima_t = foto.t
        if not self.primo_pronto.is_set():
            _primo_g(self, foto.t, gen)
        if KE._schermo is not None:
            KE._schermo.sveglia.set()

    def _fine_lettura(self):
        """File finito: si aspetta che passino l'ultimo fotogramma e l'audio (anche se nessuno disegna)."""
        if not self.primo_pronto.is_set():
            self._primo(self.base_media)
        fine_t = max(self.ultima_t + (1.0 / self.fps if self.fps else 0.04),
                     self.durata_ms / 1000.0 if self.durata_ms else 0)
        while not self.fine.is_set():
            if self.salto is not None:
                self.letto_tutto = False
                return
            _butta_vecchi(self)
            if self.adesso() >= fine_t - 0.02 and not self.video and                     (not self.canale or self._in_coda_audio() < 0.05):
                self.lp._finito()
                self.fine.set()
                return
            time.sleep(0.02)

    o_foto = R.foto_da_mostrare

    def foto_da_mostrare(self):
        try:
            return o_foto(self)
        except IndexError:                               # tolto da un altro filo fra il controllo e il prelievo
            return self.ultima_foto, 0.005

    for nome, fn in (('__init__', __init__), ('adesso', adesso), ('_riparti_orologio', _riparti_orologio),
                     ('pausa', pausa), ('salta', salta), ('_apri_audio', _apri_audio),
                     ('_chiudi_audio', _chiudi_audio), ('_svuota_audio', _svuota_audio), ('_volume', _volume),
                     ('_spingi_audio', _spingi_audio), ('_primo', _primo), ('_metti_video', _metti_video), ('_fine_lettura', _fine_lettura),
                     ('foto_da_mostrare', foto_da_mostrare)):
        if not hasattr(R, '_o270_' + nome):
            setattr(R, '_o270_' + nome, R.__dict__.get(nome))
        setattr(R, nome, fn)
    R._sentito = _sentito
    R._ver270 = _VER


def apply():
    if _spenta():
        return False
    try:
        import moduli.karadom_engine as KE
    except Exception:
        return True                     # niente motore nuovo su questo compilato
    R = getattr(KE, '_Riproduzione', None)
    if R is None:
        return True
    if getattr(R, '_ver270', None) == _VER:
        return True
    servono = ('adesso', '_riparti_orologio', 'pausa', 'salta', '_apri_audio', '_chiudi_audio', '_svuota_audio',
               '_volume', '_spingi_audio', '_primo', '_metti_video', 'foto_da_mostrare', '_in_coda_audio',
               '_coda_max', '_fine_lettura')
    for n in servono:
        if not hasattr(R, n):
            _log('motore senza %s: non tocco niente' % n)
            return False
    for n in ('_Bass', '_bass', 'State'):
        if not hasattr(KE, n):
            _log('motore senza %s: non tocco niente' % n)
            return False
    _installa(KE)
    _log('motore video: orologio dall\'audio, muto senza perdere l\'audio, file vecchi e finestre chiuse innocui')
    return True


def revert():
    return False


try:
    apply()
except Exception as _e:
    print('patch 270: %s' % _e)
