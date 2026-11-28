# 267 - volumi di Windows (XR18) senza crolli + traccia dei crolli nativi

import sys
import threading

_VER = 1

# [28-11-2026] Crollo della 5.3.12 alle 22:33 del 27-11: KaraDom.exe, _ctypes.pyd, 0xc0000005, riga
# _ctypes.c 4343 = chiamata COM su un oggetto di Windows gia' distrutto. In KaraDom le chiamate COM le fa solo
# moduli/audio_windows.py (pycaw: profilo audio XR18, rilevazione del mixer ogni 5 s). Tutte le strade chiuse:
#  1) cast(dev.Activate(...), POINTER(I)) = DOPPIO RILASCIO dello stesso oggetto (riprodotto: access violation
#     in 2000 giri) -> QueryInterface, come fa pycaw;
#  2) rilevazione in un filo nuovo ogni 5 s senza CoInitialize (pycaw falliva in silenzio, oppure creava
#     oggetti in un filo senza COM) -> UN SOLO filo fisso con COM acceso, che crea e rilascia lui ogni oggetto;
#  3) applica/ripristina dal filo della finestra -> mandati al filo COM, la finestra non aspetta mai;
#  4) Windows audio bloccato (dispositivo che sparisce) -> attesa massima, poi si va avanti senza.
# In piu': traccia dei crolli nativi (faulthandler) in log\crash_nativo.log, per vedere la riga esatta se mai
# KaraDom crollasse ancora.

_STATO = {'q': None, 'th': None, 'traccia': None}


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_267', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _log(msg):
    try:
        print('[267] %s' % msg)
    except Exception:
        pass


# ----------------------------------------------------------------------------------------------------
#  traccia dei crolli nativi
# ----------------------------------------------------------------------------------------------------
def _traccia_crolli():
    if _STATO['traccia'] is not None:
        return
    import os
    import time
    import faulthandler
    cartelle = []
    try:
        cartelle.append(os.path.join(os.path.dirname(os.path.abspath(sys.executable)), 'log'))
    except Exception:
        pass
    cartelle.append(os.path.join(os.environ.get('LOCALAPPDATA') or os.path.expanduser('~'), 'KaraDom', 'log'))
    for d in cartelle:
        try:
            os.makedirs(d, exist_ok=True)
            p = os.path.join(d, 'crash_nativo.log')
            if os.path.exists(p) and os.path.getsize(p) > 2 * 1024 * 1024:
                os.replace(p, p + '.vecchio')
            f = open(p, 'a', encoding='utf-8')
            f.write('\n===== avvio %s =====\n' % time.strftime('%d/%m/%Y %H:%M:%S'))
            f.flush()
            faulthandler.enable(file=f, all_threads=True)
            _STATO['traccia'] = f            # il file resta aperto per tutta la vita del programma
            _log('traccia dei crolli nativi in %s' % p)
            return
        except Exception:
            continue


# ----------------------------------------------------------------------------------------------------
#  il filo COM: uno solo, sempre lo stesso
# ----------------------------------------------------------------------------------------------------
def _filo_com():
    q = _STATO['q']
    acceso = False
    try:
        import comtypes
        comtypes.CoInitializeEx(comtypes.COINIT_MULTITHREADED)
        acceso = True
    except Exception as e:
        _log('COM non acceso nel suo filo: %s' % e)
    while True:
        lavoro = q.get()
        if lavoro is None:
            break
        fn, a, ris, fatto = lavoro
        try:
            ris['v'] = fn(*a)
        except Exception as e:
            ris['e'] = e
        finally:
            fn = a = None              # ogni oggetto COM del lavoro muore QUI, nel filo che l'ha creato
            fatto.set()
    if acceso:
        try:
            import comtypes
            comtypes.CoUninitialize()
        except Exception:
            pass


def _esegui(fn, *a, attesa=4.0, aspetta=True):
    """Fa girare fn nel filo COM. aspetta=False: non aspetta (dal filo della finestra)."""
    import queue
    if _STATO['q'] is None:
        _STATO['q'] = queue.Queue()
    th = _STATO['th']
    if th is None or not th.is_alive():
        th = threading.Thread(target=_filo_com, daemon=True, name='COM-audio-267')
        _STATO['th'] = th
        th.start()
    q = _STATO['q']
    if q.qsize() > 4:                  # Windows audio bloccato: non si accumula lavoro
        return None
    ris, fatto = {}, threading.Event()
    q.put((fn, a, ris, fatto))
    if not aspetta:
        return None
    if not fatto.wait(attesa):
        return None
    if 'e' in ris:
        raise ris['e']
    return ris.get('v')


# ----------------------------------------------------------------------------------------------------
#  le funzioni nuove di audio_windows (girano SOLO nel filo COM)
# ----------------------------------------------------------------------------------------------------
def _installa(aw):
    import comtypes

    def _nomi_pycaw():
        out = []
        en = comtypes.CoCreateInstance(aw.CLSID_MMDeviceEnumerator, aw.IMMDeviceEnumerator,
                                       comtypes.CLSCTX_INPROC_SERVER)
        col = en.EnumAudioEndpoints(aw._E_RENDER, aw._DEVICE_ACTIVE)
        for i in range(col.GetCount()):
            dev = col.Item(i)
            nm = aw._friendly_name(dev)
            if nm:
                out.append(nm)
            dev = None
        col = en = None
        return out

    def _sessioni(dev):
        """[(e' suoni di sistema, ISimpleAudioVolume)] senza cast: QueryInterface conta il riferimento."""
        out = []
        iface = dev.Activate(aw.IAudioSessionManager2._iid_, comtypes.CLSCTX_ALL, None)
        mgr = iface.QueryInterface(aw.IAudioSessionManager2)
        iface = None
        en = mgr.GetSessionEnumerator()
        for i in range(en.GetCount()):
            try:
                ctl = en.GetSession(i)
                ctl2 = ctl.QueryInterface(aw.IAudioSessionControl2)
                is_sys = (ctl2.IsSystemSoundsSession() == 0)
                vol = ctl2.QueryInterface(aw.ISimpleAudioVolume)
                out.append((is_sys, vol))
                ctl = ctl2 = None
            except Exception:
                continue
        en = mgr = None
        return out

    def _applica():
        dev, nome = aw._device_target()
        try:
            iface = dev.Activate(aw.IAudioEndpointVolume._iid_, comtypes.CLSCTX_ALL, None)
            ep = iface.QueryInterface(aw.IAudioEndpointVolume)
            iface = None
            ep.SetMute(0, None)
            ep.SetMasterVolumeLevelScalar(1.0, None)
            ep = None
        except Exception as e:
            print(f"[audio_windows] master volume: {e}")
        for is_sys, vol in _sessioni(dev):
            if is_sys:
                if aw._orig_sys_mute is None:
                    try:
                        aw._orig_sys_mute = bool(vol.GetMute())
                    except Exception:
                        aw._orig_sys_mute = False
                try:
                    vol.SetMute(1, None)
                    vol.SetMasterVolume(0.0, None)
                except Exception:
                    pass
            else:
                try:
                    vol.SetMute(0, None)
                    vol.SetMasterVolume(1.0, None)
                except Exception:
                    pass
        dev = None
        if not aw._attivo:
            print(f"🔊 Profilo audio XR18 applicato su '{nome}' (app 100%, suoni di sistema azzerati)")
        aw._attivo = True
        return True

    def _ripristina():
        dev, _nome = aw._device_target()
        for is_sys, vol in _sessioni(dev):
            if not is_sys:
                continue
            try:
                vol.SetMute(1 if aw._orig_sys_mute else 0, None)
                if not aw._orig_sys_mute:
                    vol.SetMasterVolume(1.0, None)
            except Exception:
                pass
        dev = None
        print("🔊 Suoni di sistema ripristinati (XR18 scollegato)")

    def _nomi_tutti(attesa):
        nomi = list(aw._waveout_names())
        if aw._DISPONIBILE:
            try:
                nomi += _esegui(_nomi_pycaw, attesa=attesa) or []
            except Exception:
                pass
        return nomi

    def rileva_mixer_usb():
        if not aw._WIN:
            return None
        nomi = _nomi_tutti(4.0)
        blob = (" | ".join(nomi) + " | " + aw._usb_pnp_blob()).lower()
        for modello, chiavi in aw._MIXER_DIGITALI:
            if any(k in blob for k in chiavi):
                return {'modello': modello, 'digitale': True}
        if aw._BEHRINGER_VID in blob:
            return {'modello': 'Behringer/Midas', 'digitale': True}
        return None

    def xr18_collegato():
        if not aw._WIN:
            return None
        nomi = _nomi_tutti(1.0)
        trovato = any(h in n.lower() for n in nomi for h in aw._XR18_HINTS)
        if not trovato and not aw._nomi_loggati and nomi:
            print(f"[audio_windows] XR18 non riconosciuto. Dispositivi riproduzione: {nomi}")
            aw._nomi_loggati = True
        return trovato

    def applica_per_xr18():
        if not aw._DISPONIBILE:
            return False

        def lavoro():
            try:
                return _applica()
            except Exception as e:
                print(f"[audio_windows] applica_per_xr18: {e}")
                return False
        _esegui(lavoro, aspetta=False)          # la finestra non aspetta Windows
        return True

    def ripristina():
        if not aw._DISPONIBILE or not aw._attivo:
            return

        def lavoro():
            try:
                _ripristina()
            except Exception as e:
                print(f"[audio_windows] ripristina: {e}")
            finally:
                aw._attivo = False
                aw._orig_sys_mute = None
        _esegui(lavoro, aspetta=False)

    for nome, fn in (('rileva_mixer_usb', rileva_mixer_usb), ('xr18_collegato', xr18_collegato),
                     ('applica_per_xr18', applica_per_xr18), ('ripristina', ripristina)):
        if not hasattr(aw, '_o267_' + nome) and hasattr(aw, nome):
            setattr(aw, '_o267_' + nome, getattr(aw, nome))
        setattr(aw, nome, fn)
    aw._sessioni_267 = lambda dev: _sessioni(dev)       # per le prove
    aw._esegui_267 = _esegui
    aw._ver267 = _VER


def apply():
    if _spenta():
        return False
    try:
        _traccia_crolli()
    except Exception as e:
        _log('traccia crolli: %s' % e)
    if sys.platform != 'win32':
        return True
    try:
        import moduli.audio_windows as aw
    except Exception:
        return False
    if not getattr(aw, '_DISPONIBILE', False):
        return True
    if getattr(aw, '_ver267', None) == _VER:
        return True
    for n in ('_device_target', '_friendly_name', '_waveout_names', '_usb_pnp_blob', '_MIXER_DIGITALI',
              '_BEHRINGER_VID', '_XR18_HINTS', 'IAudioSessionManager2', 'IAudioEndpointVolume'):
        if not hasattr(aw, n):
            _log('audio_windows senza %s: non tocco niente' % n)
            return False
    _installa(aw)
    _log('volumi di Windows dal filo COM unico, senza doppi rilasci')
    return True


def revert():
    return False


try:
    apply()
except Exception as _e:
    print('patch 267: %s' % _e)
