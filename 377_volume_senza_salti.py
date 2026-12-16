# 377 - volume senza salti

A_CALDO = True
_VER = 1


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_377', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _chi_si():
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
    for dove, come in (('moduli.versione', 'APP_VERSION'), ('moduli.ui', 'APP_VERSION'), ('moduli.updater', 'CURRENT_VERSION')):
        try:
            v = str(getattr(__import__(dove, fromlist=[come]), come) or '')
            if v:
                return tuple(int(x) for x in v.strip().split('.')[:3] if x.isdigit()) >= (5, 3, 12)
        except Exception:
            continue
    return False


def _vol_expander():
    """Il volume che la 122 da' all'expander software."""
    from moduli.database import Database

    def n(k, d):
        try:
            return max(0, min(100, int(float(Database.get_config(k, d)))))
        except Exception:
            return int(d)
    return n('exp_sw_vol', '100') / 100.0 * (1.0 - max(0.0, (n('exp_sw_bass', '75') - 50) / 50.0) * 0.12)


def apply():
    if _spenta() or not _versione_5312():
        return False
    import threading
    import time
    import moduli.bass_engine as be
    import moduli.system as sy
    import moduli.expander_midi as ex
    import moduli.karadom_engine as ke
    E, S, P = be.BassEngine, sy.KaraokeMonitorSystem, ke.MediaPlayer
    if getattr(S, '_ver377', None) == _VER:
        return True

    def originale(K, nome):
        k = '_o377_' + nome
        if k not in K.__dict__:
            setattr(K, k, getattr(K, nome))
        return K.__dict__[k]

    stato = {'sfuma': False, 'filo': None, 'video': None}
    o_fade, o_play, o_vol = originale(S, 'fade_out'), originale(S, 'play'), originale(S, 'set_volume')
    o_load, o_parte, o_applica = originale(E, 'load'), originale(E, 'play'), originale(E, '_apply_volume')
    o_metti = originale(P, 'audio_set_volume')
    d = ex.__dict__.get('_exp_soft_dsp')
    o_dsp = getattr(d, '_o377', d)

    def fade_out(self, *a, **k):
        if getattr(self, 'is_playing', False):
            stato['sfuma'] = True
        stato['video'] = getattr(self.engine, 'vlc_player', None)
        stato['filo'] = threading.current_thread()
        try:
            return o_fade(self, *a, **k)
        finally:
            stato['filo'] = stato['video'] = None

    def load(self, *a, **k):
        if stato['filo'] is not None:
            # 'togli voce' cambia il file mentre si sfuma: si continua dal volume a cui si era arrivati
            g = self._master_gain
            r = o_load(self, *a, **k)
            self._master_gain, self._fade_lock = g, True
            return r
        stato['sfuma'] = False
        r = o_load(self, *a, **k)
        self._nuovo377 = bool(r)
        return r

    def parte(self, *a, **k):
        if stato['filo'] is None:
            stato['sfuma'] = False
        self._avvio377 = bool(getattr(self, '_nuovo377', False) and getattr(self, 'is_midi', False)
                              and getattr(self, '_exp_soft_active', False) and getattr(E, '_bassi122', False))
        self._nuovo377 = False
        try:
            if self._avvio377:
                self._apply_volume()
            return o_parte(self, *a, **k)
        finally:
            self._avvio377 = False

    def _apply_volume(self):
        if getattr(self, '_avvio377', False) and self._stream:
            self._set_attribute(self._stream, 2, _vol_expander())
            return None
        return o_applica(self)

    if o_dsp is not None:
        def dsp(*a, **k):
            # durante la dissolvenza il volume lo tiene la dissolvenza; al prossimo brano si riapplica tutto
            # e le regolazioni dell'expander valgono solo per i MIDI, non per gli MP3
            if stato['sfuma'] or not getattr(be.get_bass_engine(), 'is_midi', False):
                return None
            return o_dsp(*a, **k)
        dsp._o377 = o_dsp
        ex._exp_soft_dsp = dsp

    def play(self, *a, **k):
        r = o_play(self, *a, **k)
        try:
            p = self.engine.vlc_player if self.engine.is_video else None
            if p is not None:
                p._partito377 = time.monotonic()
        except Exception:
            pass
        return r

    def set_volume(self, *a, **k):
        p = getattr(self.engine, 'vlc_player', None)
        if p is not None:
            p._gradini377 = p._partito377 = 0
        return o_vol(self, *a, **k)

    def audio_set_volume(self, v):
        # il tasto del prossimo brano azzerava il video gia' partito e lo rialzava a gradini
        if stato['video'] is self and threading.current_thread() is not stato['filo'] and v > self._volume:
            return 0
        ora = time.monotonic()
        dal_filo = threading.current_thread() is not threading.main_thread()
        if v == 0 and not dal_filo and ora - getattr(self, '_partito377', 0) < 0.5:
            self._partito377, self._gradini377 = 0, ora + 15
            return 0
        if dal_filo and ora < getattr(self, '_gradini377', 0) and v in range(10, 101, 10):
            if v == 100:
                self._gradini377 = 0
            return 0
        return o_metti(self, v)

    S.fade_out, S.play, S.set_volume = fade_out, play, set_volume
    E.load, E.play, E._apply_volume = load, parte, _apply_volume
    P.audio_set_volume = audio_set_volume
    S._ver377 = _VER
    print('[377] volume senza salti')
    return True


def revert():
    pass


try:
    apply()
except Exception as _e:
    print('patch 377: %s' % _e)
