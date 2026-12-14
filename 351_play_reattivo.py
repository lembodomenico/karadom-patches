# 351 - play dalla scaletta reattivo

_VER = 2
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
        return str(Database.get_config('patch_351', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _play_brano(self, *a, **k):
    orig = type(self)._o351_play_brano
    if _spenta():
        return orig(self, *a, **k)
    w = getattr(self, 'parent', None)
    try:
        if getattr(self, 'slider_visible', False):
            self.toggle_slider()
        if w is None:
            raise RuntimeError
        vecchio = getattr(self, '_p351_dopo', None)
        if vecchio:
            try:
                w.after_cancel(vecchio)
            except Exception:
                pass

        def ora():
            self._p351_dopo = None
            orig(self, *a, **k)
        self._p351_dopo = w.after(15, ora)
        return True
    except Exception:
        return orig(self, *a, **k)


def apply():
    if not _versione_5312() or _escluso():
        return False
    try:
        from moduli import libreria as L
    except Exception as e:
        print('[351] modulo non trovato: %s' % e)
        return False
    C = getattr(L, 'LibreriaSlider', None)
    if C is None or 'play_brano' not in C.__dict__:
        print('[351] funzioni non trovate')
        return False
    if getattr(C, '_ver351', None) == 'sorgente':
        return True
    if '_o351_play_brano' not in C.__dict__:
        C._o351_play_brano = C.__dict__['play_brano']
    C.play_brano = _play_brano
    C._ver351 = _VER
    print('[351] play dalla scaletta reattivo (v%d)' % _VER)
    return True
