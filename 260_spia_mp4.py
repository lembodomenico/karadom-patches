# 260 - spia mp4
_VER = 3


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_260', '1')) == '0'
    except Exception:
        return False


def _p(msg):
    try:
        print('[SPIA-MP4] ' + msg)
    except Exception:
        pass


def _pila():
    import traceback, os
    st = traceback.extract_stack()[:-2]
    return ' > '.join('%s:%d %s' % (os.path.basename(x.filename), x.lineno, x.name)
                      for x in st[-7:] if not x.filename.endswith('threading.py'))


# [05-12-2026] Utente: "applica tutte le patch anche agli altri con la versione 5.3.12": oltre ai PC del titolare
# vale per tutti i KaraDom 5.3.12.
def _versione_5312():
    for dove, come in (('moduli.versione', 'APP_VERSION'), ('moduli.ui', 'APP_VERSION'),
                       ('moduli.updater', 'CURRENT_VERSION')):
        try:
            v = str(getattr(__import__(dove, fromlist=[come]), come) or '')
            if v:
                return v == '5.3.12'
        except Exception:
            continue
    return False


def _titolare():
    return _titolare_licenza() or _versione_5312()


def _titolare_licenza():
    # [30-11-2026] patch solo per i PC del titolare (licenza Domenico Lembo)
    try:
        from moduli.licensing import load_license
        d = load_license() or {}
        return (str(d.get('nome', '')).strip().lower(),
                str(d.get('cognome', '')).strip().lower()) == ('domenico', 'lembo')
    except Exception:
        return False


def apply():
    if not _titolare():
        return False
    if _spenta():
        return False
    import threading, time
    try:
        from moduli import system as S
    except Exception:
        import moduli.system as S
    C = S.KaraokeMonitorSystem
    if getattr(C, '_spia260', None) == _VER:
        return True
    stato = {'sys': None, 'gen': 0, 't0': 0.0, 'vlc': None}

    def _rel():
        return '%+.2fs' % (time.time() - stato['t0']) if stato['t0'] else '?'

    try:
        try:
            from moduli import vlc
        except Exception:
            import vlc
        MP = vlc.MediaPlayer
        if not hasattr(MP, '_spia260_mute'):
            MP._spia260_mute = MP.audio_set_mute

        def audio_set_mute(self, status, _o=MP._spia260_mute):
            try:
                s = stato['sys']
                if s is not None and getattr(s.engine, 'vlc_player', None) is self:
                    _p('%s VLC audio_set_mute(%s) | bass=%s pitch_attivo=%s tono=%s | da: %s'
                       % (_rel(), bool(status), getattr(s, 'is_bass_audio', '?'),
                          getattr(s, '_video_pitch_active', '?'), getattr(s, 'current_pitch', '?'), _pila()))
            except Exception:
                pass
            return _o(self, status)
        MP.audio_set_mute = audio_set_mute

        def _spia_metodo(nome):
            o = getattr(MP, '_spia260_' + nome, None) or getattr(MP, nome, None)
            if o is None:
                return
            setattr(MP, '_spia260_' + nome, o)

            def w(self, *a, _o=o, _n=nome):
                try:
                    s = stato['sys']
                    if s is not None and stato['t0'] and time.time() - stato['t0'] < 4 \
                            and getattr(s.engine, 'vlc_player', None) is self:
                        _p('%s VLC %s%s | muto prima=%s | da: %s' % (_rel(), _n, a, self.audio_get_mute(), _pila()))
                except Exception:
                    pass
                return _o(self, *a)
            setattr(MP, nome, w)
        for _n in ('play', 'stop', 'pause', 'set_pause', 'set_time', 'set_position', 'set_rate', 'set_media',
                   'audio_set_volume', 'audio_set_track', 'audio_output_set', 'audio_output_device_set',
                   'set_equalizer', 'audio_set_channel', 'audio_set_delay', 'video_set_spu', 'set_hwnd'):
            _spia_metodo(_n)
    except Exception as e:
        _p('aggancio VLC non riuscito: %s' % e)

    def _foto(s):
        e = s.engine
        v = getattr(e, 'vlc_player', None)
        mute = vol = vt = -9
        if v is not None:
            try:
                mute = v.audio_get_mute()
                vol = v.audio_get_volume()
                vt = v.get_time()
            except Exception:
                pass
        bpos = -1
        bat = '-'
        b = getattr(s, 'bass_engine', None)
        if b is not None and getattr(s, 'is_bass_audio', False):
            try:
                bpos = b.get_position_ms()
                bat = b.is_active() if hasattr(b, 'is_active') else '?'
            except Exception:
                pass
        return {'tono': getattr(s, 'current_pitch', '?'), 'bass': bool(getattr(s, 'is_bass_audio', False)),
                'pitch_attivo': bool(getattr(s, '_video_pitch_active', False)),
                'mpv': bool(getattr(s, 'is_mpv_audio', False)), 'vlc_muto': mute, 'vlc_vol': vol,
                'suona': bool(getattr(s, 'is_playing', False)), 'player': id(v) % 100000}, vt, bpos

    def _guardia(s, gen):
        prima = None
        allarme = False
        t_pos = 0.0
        while stato['gen'] == gen:
            try:
                if not getattr(s.engine, 'is_video', False):
                    break
                f, vt, bpos = _foto(s)
                if f != prima:
                    _p('%s stato: %s' % (_rel(), ', '.join('%s=%s' % kv for kv in f.items())))
                    prima = f
                doppio = (f['bass'] or f['pitch_attivo'] or f['mpv']) and f['vlc_muto'] == 0 and f['vlc_vol'] > 0
                if doppio and not allarme:
                    _p('%s ⚠ DOPPIO AUDIO: VLC suona l\'originale MENTRE BASS/MPV suona a tono %s (vol VLC %s)'
                       % (_rel(), f['tono'], f['vlc_vol']))
                elif allarme and not doppio:
                    _p('%s doppio audio finito' % _rel())
                allarme = doppio
                ora = time.time()
                if ora - t_pos >= 5 and f['suona']:
                    t_pos = ora
                    _p('%s posizione video %d ms, BASS %d ms, scarto %s ms'
                       % (_rel(), vt, bpos, (bpos - vt) if bpos >= 0 and vt >= 0 else '-'))
                if not f['suona'] and ora - stato['t0'] > 5:
                    break
            except Exception as e:
                _p('errore guardia: %s' % e)
            time.sleep(0.05 if time.time() - stato['t0'] < 10 else 0.25)

    def _avvia(s, come):
        stato['sys'] = s
        stato['gen'] += 1
        e = s.engine
        try:
            v = e.vlc_player
            em = v.event_manager()
            try:
                from moduli import vlc as _vlc
            except Exception:
                import vlc as _vlc
            for _n in ('MediaPlayerMuted', 'MediaPlayerUnmuted', 'MediaPlayerESAdded', 'MediaPlayerESDeleted',
                       'MediaPlayerAudioDevice', 'MediaPlayerPlaying', 'MediaPlayerStopped', 'MediaPlayerVout'):
                em.event_attach(getattr(_vlc.EventType, _n), lambda ev, _n=_n: _p('%s evento VLC %s' % (_rel(), _n)))
        except Exception as ex:
            _p('eventi VLC non agganciati: %s' % ex)
        _p('%s PLAY (%s) file=%s tono=%s video=%s' % (_rel(), come, getattr(e, 'current_file', None) or getattr(s, 'current_file', '?'),
                                                    getattr(s, 'current_pitch', '?'), getattr(e, 'is_video', '?')))
        threading.Thread(target=_guardia, args=(s, stato['gen']), name='spia_mp4_260', daemon=True).start()

    def _avvolgi(nome, dopo):
        o = getattr(C, '_spia260_o_' + nome, None) or getattr(C, nome, None)
        if o is None:
            return
        setattr(C, '_spia260_o_' + nome, o)

        def w(self, *a, **k):
            if nome in ('play', 'load_file'):
                stato['sys'] = self
                stato['t0'] = time.time()
            r = o(self, *a, **k)
            try:
                dopo(self, a, k, r)
            except Exception as ex:
                _p('errore %s: %s' % (nome, ex))
            return r
        setattr(C, nome, w)

    def _dopo_play(self, a, k, r):
        if getattr(self.engine, 'is_video', False):
            _avvia(self, 'play tonalita=%s' % (a[0] if a else k.get('tonalita')))

    def _dopo_load(self, a, k, r):
        stato['sys'] = self
        _p('load_file %s tonalita=%s -> %s | tono ora=%s video=%s'
           % (a[0] if a else k.get('file_path'), a[1] if len(a) > 1 else k.get('tonalita', 0), r,
              getattr(self, 'current_pitch', '?'), getattr(self.engine, 'is_video', '?')))

    def _dopo_pitch(self, a, k, r):
        if getattr(self.engine, 'is_video', False):
            _p('%s set_pitch(%s) bass=%s pitch_attivo=%s' % (_rel(), a[0] if a else k, getattr(self, 'is_bass_audio', '?'),
                                                           getattr(self, '_video_pitch_active', '?')))

    def _dopo_su_bass(self, a, k, r):
        _p('%s audio del video passato a BASS (tono %s) -> %s' % (_rel(), getattr(self, 'current_pitch', '?'), r))

    def _dopo_stop(self, a, k, r):
        if stato['sys'] is self and stato['t0']:
            _p('%s STOP' % _rel())
            stato['gen'] += 1

    _avvolgi('play', _dopo_play)
    _avvolgi('load_file', _dopo_load)
    _avvolgi('set_pitch', _dopo_pitch)
    _avvolgi('_audio_video_su_bass', _dopo_su_bass)
    _avvolgi('_activate_video_mpv_audio', lambda s, a, k, r: _p('%s _activate_video_mpv_audio' % _rel()))
    _avvolgi('_deactivate_video_mpv_audio', lambda s, a, k, r: _p('%s _deactivate_video_mpv_audio' % _rel()))
    _avvolgi('stop', _dopo_stop)
    C._spia260 = _VER
    _p('spia attiva')
    return True


def revert():
    pass


try:
    apply()
except Exception as _e:
    _p('non avviata: %s' % _e)
