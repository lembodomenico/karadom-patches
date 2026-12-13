# 345 - Immagine overlay sempre attiva finche' non la si toglie


_VER = 2
A_CALDO = True


_PC_IN_PIU = ('LAPTOP-G5440392',)


_LICENZE_SI = (('domenico', 'lembo'), ('marco', 'corradini'))


def _versione_5312():
    import os
    if (os.environ.get('COMPUTERNAME', '') or '').upper() in _PC_IN_PIU:
        return True
    try:
        from moduli.licensing import load_license
        d = load_license() or {}
        return (str(d.get('nome', '')).strip().lower(),
                str(d.get('cognome', '')).strip().lower()) in _LICENZE_SI
    except Exception:
        return False


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_345', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _cfg():
    import json
    from moduli.database import Database
    try:
        v = Database.get_config('image_overlay_config', '') or ''
        return json.loads(v) if v else {}
    except Exception:
        return {}


def _scrivi_attiva(si):
    import json
    from moduli.database import Database
    c = _cfg()
    if bool(c.get('enabled')) == bool(si):
        return
    c['enabled'] = bool(si)
    Database.set_config('image_overlay_config', json.dumps(c))
    print('[345] immagine overlay %s (resta cosi\' anche dopo il riavvio)' % ('attiva' if si else 'tolta'))


def _da_mettere():
    import os
    c = _cfg()
    p = str(c.get('image_path') or '').strip()
    if not c.get('enabled') or not p or not os.path.isfile(p):
        return None
    try:
        sz = max(0.2, min(1.0, float(c.get('size_frac', 1.0))))
    except Exception:
        sz = 1.0
    return p, sz


def _suona(sistema):
    return bool(getattr(sistema, 'is_playing', False) or getattr(sistema, 'is_paused', False))


def _rimetti(mp):

    x = _da_mettere()
    if x is None or mp is None or not getattr(mp, 'visible', False):
        return False
    p, sz = x
    if _suona(getattr(mp, 'system', None)):

        mp._image_overlay_path = p
        mp._image_overlay_size = sz
        mp.image_overlay_enabled = True
        try:
            il = getattr(mp, 'image_label', None)
            if il is not None and il.winfo_ismapped():
                mp.hide_image_overlay()
        except Exception:
            pass
        print('[345] immagine overlay attiva: compare a fine brano')
        return True
    if (getattr(mp, 'image_overlay_enabled', False) and getattr(mp, '_image_overlay_path', None) == p
            and getattr(mp, '_image_overlay_size', None) == sz):
        return True
    mp._i345 = True
    try:
        mp.show_image_overlay(p, sz)
    finally:
        mp._i345 = False
    print('[345] immagine overlay rimessa da sola: %s' % p)
    return True


def _accendi_tasto():

    import gc
    try:
        from moduli import monitor as MM
    except Exception:
        return
    for o in gc.get_objects():
        try:
            if not (isinstance(o, MM.KaraokeMonitor) and o.monitor_type == 'main' and hasattr(o, '_ovf_active')):
                continue
            btn = None
            for w in o.buttons_frame.winfo_children():
                try:
                    if str(w.cget('text')) == 'OVF':
                        btn = w
                except Exception:
                    pass
            o._ovf_active = True
            if btn is None or getattr(o, '_ovf_blinking', False):
                continue
            o._ovf_blinking = True

            def lampeggia(o=o, btn=btn, stato=[False]):
                try:
                    if not getattr(o, '_ovf_blinking', False) or not btn.winfo_exists():
                        return
                    stato[0] = not stato[0]
                    if stato[0]:
                        btn.configure(fg_color="#ce93d8", text_color="#000000")
                    else:
                        btn.configure(fg_color="#9c27b0", text_color="white")
                    btn.after(500, lampeggia)
                except Exception:
                    pass
            lampeggia()
        except Exception:
            pass


def _all_avvio(prova=[0]):
    try:
        if _da_mettere() is None:
            return
        import gc
        from moduli import karaoke_monitor as KM
        fatto = False
        for o in gc.get_objects():
            try:
                if isinstance(o, KM.MonitorPubblico) and _rimetti(o):
                    fatto = True
            except Exception:
                pass
        _accendi_tasto()
        if not fatto:
            print('[345] immagine overlay attiva: compare appena si apre il monitor pubblico')
    except Exception as e:
        print('[345] avvio: %s' % e)


def apply():
    if _spenta() or not _versione_5312():
        return False
    from moduli import karaoke_monitor as KM
    C = KM.MonitorPubblico
    if getattr(C, '_ver345', 0) == _VER:
        return True
    for nome in ('show', 'close_image_overlay', 'show_image_overlay'):
        if not C.__dict__.get('_o345_' + nome):
            setattr(C, '_o345_' + nome, getattr(C, nome))
    o_show = C._o345_show
    o_close = C._o345_close_image_overlay
    o_img = C._o345_show_image_overlay

    def show(self, *a, **k):
        r = o_show(self, *a, **k)
        try:

            self.window.after(1100, lambda: (_rimetti(self), _accendi_tasto() if _da_mettere() else None))
        except Exception as e:
            print('[345] show: %s' % e)
        return r

    def close_image_overlay(self, *a, **k):
        r = o_close(self, *a, **k)
        try:
            _scrivi_attiva(False)
        except Exception as e:
            print('[345] togli: %s' % e)
        return r

    def show_image_overlay(self, *a, **k):
        r = o_img(self, *a, **k)
        try:
            if not getattr(self, '_i345', False) and getattr(self, 'image_overlay_enabled', False):
                _scrivi_attiva(True)
        except Exception as e:
            print('[345] metti: %s' % e)
        return r

    C.show = show
    C.close_image_overlay = close_image_overlay
    C.show_image_overlay = show_image_overlay

    from moduli import monitor as MM
    M = MM.KaraokeMonitor
    if not M.__dict__.get('_o345_setup_toolbar_buttons'):
        M._o345_setup_toolbar_buttons = M.setup_toolbar_buttons
    o_tasti = M._o345_setup_toolbar_buttons

    def setup_toolbar_buttons(self, *a, **k):
        r = o_tasti(self, *a, **k)
        try:
            if getattr(self, 'monitor_type', '') == 'main' and _da_mettere() is not None:
                self.after(1500, _all_avvio)
        except Exception as e:
            print('[345] tasti: %s' % e)
        return r
    M.setup_toolbar_buttons = setup_toolbar_buttons
    C._ver345 = _VER
    try:
        import tkinter as tk
        r = tk._default_root
        if r is not None and _da_mettere() is not None:
            r.after(1500, _all_avvio)
    except Exception:
        pass
    print('[345] immagine overlay: resta attiva finche\' non la si toglie (v%d)' % _VER)
    return True
