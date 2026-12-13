# 348 - Durata del brano sempre scritta nella barra in basso (anche per i video)


_VER = 1
A_CALDO = True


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
        return str(Database.get_config('patch_348', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _durata_ms(s):
    for fonte in (lambda: s.engine.total_duration_ms, lambda: s.monitor.total_duration_ms):
        try:
            d = int(fonte() or 0)
            if d > 0:
                return d
        except Exception:
            pass
    for nome in ('vlc_player',):
        try:
            p = getattr(s.engine, nome, None)
            if p is not None:
                d = int(p.get_length() or 0)
                if d > 0:
                    return d
        except Exception:
            pass
    try:
        m = getattr(s, 'mpv_player', None)
        if m is not None and getattr(s, 'is_mpv_audio', False):
            d = float(m.duration or 0)
            if d > 0:
                return int(d * 1000)
    except Exception:
        pass
    return 0


def _scrivi(s):
    try:
        if not getattr(s, 'is_playing', False):
            return
        ref = getattr(s, 'info_brano_ref', None) or {}
        lab = ref.get('duration')
        if lab is None:
            return
        testo = str(lab.cget('text') or '').strip()
        if testo not in ('', '00:00', '--:--', '0:00'):
            return
        d = _durata_ms(s)
        if d <= 0:
            return
        sec = int(d / 1000)
        lab.config(text='%02d:%02d' % (sec // 60, sec % 60))
        print('[348] durata scritta nella barra: %02d:%02d' % (sec // 60, sec % 60))
    except Exception as e:
        print('[348] %s' % e)


def apply():
    if _spenta() or not _versione_5312():
        return False
    from moduli import system as SY
    C = SY.KaraokeMonitorSystem
    if getattr(C, '_ver348', 0) == _VER:
        return True
    if not getattr(C, '_o348_play', None):
        C._o348_play = C.play
    o = C._o348_play

    def play(self, *a, **k):
        r = o(self, *a, **k)
        try:
            for ms in (400, 1200, 3000):
                self.master.after(ms, lambda: _scrivi(self))
        except Exception:
            pass
        return r

    C.play = play
    C._ver348 = _VER
    print('[348] durata del brano sempre nella barra in basso (v%d)' % _VER)
    return True
