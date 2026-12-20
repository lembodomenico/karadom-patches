# 374 - partenza pulita

A_CALDO = True
_VER = 1


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_374', '1')) == '0'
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


def _base_pronta(self):
    import hashlib
    import os
    import tempfile
    q = int(getattr(self, 'voce_giu', 0) or 0)
    if q <= 0:
        return None
    try:
        from moduli import devocalizza as dv
        firma = '%s|%.4f' % (dv.modo_scelto(), dv.quanto_abbassare())
    except Exception:
        firma = '?'
    for rif in (getattr(self, '_voce_brano_scelto', None), getattr(self, 'current_file', None)):
        if not rif:
            continue
        k = self._voce_chiave(rif)
        n = hashlib.sha1(('%s|%d|%s' % (k, q, firma)).encode('utf-8', 'replace')).hexdigest()[:16]
        p = os.path.join(tempfile.gettempdir(), 'kd_voce_%s.wav' % n)
        if os.path.exists(p) and os.path.getsize(p) > 1000 and (
                str(k).startswith('yt:') or self._voce_stessa_durata(p)):
            return p
    return None


def _zitto(self):
    vp = getattr(self.engine, 'vlc_player', None)
    if vp is None or self.__dict__.get('_zitto374') is vp:
        return
    _libera(self)
    vero = vp.audio_set_mute
    vero(True)
    try:
        vp.audio_set_mute = lambda m: vero(True) if m else None
        self._zitto374 = vp
    except Exception:
        pass


def _libera(self):
    vp = self.__dict__.pop('_zitto374', None)
    if vp is not None:
        try:
            del vp.audio_set_mute
        except Exception:
            pass



def _titolare_1712():
    """PC del titolare e di Marco Corradini (licenza firmata)."""
    try:
        from moduli.licensing import load_license
        d = load_license() or {}
        return (str(d.get('nome', '')).strip().lower(), str(d.get('cognome', '')).strip().lower()) in (('domenico', 'lembo'), ('marco', 'corradini'))
    except Exception:
        return False


def apply():
    if not _titolare_1712():
        return False
    if _spenta() or not _versione_5312():
        return False
    import time
    import moduli.system as ms
    C = ms.KaraokeMonitorSystem
    if getattr(C, '_ver374', None) == _VER:
        return True
    for n in ('_activate_video_mpv_audio', '_finish_activate_video_mpv', '_voce_muta_video', '_voce_chiave',
              '_voce_stessa_durata'):
        if not hasattr(C, n):
            return False
    if '_o374_attiva' not in C.__dict__:
        C._o374_attiva = C._activate_video_mpv_audio
        C._o374_finisci = C._finish_activate_video_mpv
        C._o374_muta = C._voce_muta_video

    def _voce_muta_video(self, muto):
        if not muto:
            _libera(self)
        return C._o374_muta(self, muto)

    def _finish_activate_video_mpv(self):
        _libera(self)
        return C._o374_finisci(self)

    def _attacca(self, vp, base, da):
        if self.__dict__.get('_parte374') is not vp:
            return
        try:
            if getattr(self.engine, 'vlc_player', None) is not vp or getattr(self, 'is_bass_audio', False):
                self._parte374 = None
                return
            attesa = time.time() - da
            if attesa > 0.2 and not getattr(self, 'is_playing', False) and not getattr(self, 'is_paused', False):
                self._parte374 = None
                _libera(self)
                return
            if not getattr(self, 'is_playing', False) or int(vp.get_time() or 0) <= 0:
                if attesa < 4:
                    self.master.after(8, lambda: _attacca(self, vp, base, da))
                    return
                self._parte374 = None
                C._o374_attiva(self)
                return
            self._parte374 = None
            prima = getattr(self, '_video_audio_extracted', None)
            self._video_audio_extracted = base
            try:
                self._finish_activate_video_mpv()
            finally:
                self._video_audio_extracted = prima
            self._voce_log('partenza: base attaccata a %d ms' % int(vp.get_time() or 0))
        except Exception as e:
            self._parte374 = None
            self._voce_log('partenza: %s' % e)
            C._o374_attiva(self)

    def _activate_video_mpv_audio(self):
        try:
            if (int(getattr(self, 'voce_giu', 0) or 0) > 0 and getattr(self.engine, 'is_video', False)
                    and not getattr(self, 'is_bass_audio', False) and not getattr(self, 'is_mpv_audio', False)):
                vp = getattr(self.engine, 'vlc_player', None)
                if vp is not None and self.__dict__.get('_parte374') is vp:
                    return
                base = _base_pronta(self)
                if vp is not None:
                    _zitto(self)
                    if base:
                        self._parte374 = vp
                        _attacca(self, vp, base, time.time())
                        return
        except Exception as e:
            self._parte374 = None
            self._voce_log('partenza: %s' % e)
        return C._o374_attiva(self)

    C._voce_muta_video = _voce_muta_video
    C._finish_activate_video_mpv = _finish_activate_video_mpv
    C._activate_video_mpv_audio = _activate_video_mpv_audio
    C._ver374 = _VER
    print('[374] partenza pulita')
    return True


try:
    apply()
except Exception as _e:
    print('patch 374: %s' % _e)
