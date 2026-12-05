# 294 - AutoNext della playlist: passa al brano dopo solo quando quello in corso e' FINITO DAVVERO

_VER = 1

# [05-12-2026] Utente: "nell'autoplay partono i brani senza che quello precedente finisca".
# Causa (diario 05-12 07:52:51 -> 07:52:58, playlist '00 - PIANOBAR'): il giro dell'AutoNext guardava
# system.is_playing ogni 0,2 s. Quando un brano parte (anche a mano) KaraDom fa stop(quick) e poi play
# ~0,1 s dopo: in quel buco is_playing e' False, il giro lo prendeva per "brano finito", contava la
# pausa (7 s) e faceva partire il brano dopo quello selezionato -> Ligabue partito, Alice 7,1 s dopo.
# Inoltre ogni accensione del tasto "A" faceva partire un altro giro senza fermare bene il vecchio:
# due giri = due avanzamenti.
# Ora: un solo giro vivo (gettone), "finito" = niente in riproduzione, in pausa o in caricamento per
# 1,5 s di fila; se durante il conto alla rovescia parte un brano (a mano) non si avanza e si segue quello.
# Spegnibile: patch_294=0.

import sys
import time
import threading

_FERMO_S = 1.5


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_294', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _attivo(s):
    """Il sistema sta suonando, e' in pausa o sta caricando un brano."""
    try:
        return bool(s.is_playing or s.is_paused or getattr(s, '_loading_new_file', False))
    except Exception:
        return False


def _trova_fn():
    m = sys.modules.get('moduli.libreria_playlist_mixin')
    return getattr(m, '_pl_trova', None) if m is not None else None


def _pl_autonext_loop(self):
    """Giro dell'AutoNext (patch 294): avanza solo a brano finito davvero."""
    mio = object()
    self._pl_autonext_gettone = mio
    stop = self._pl_autonext_stop
    pausa_ev = self._pl_autonext_pause_event

    def vivo():
        return not stop.is_set() and getattr(self, '_pl_autonext_gettone', None) is mio

    def aspetta_pausa():
        while pausa_ev.is_set() and vivo():
            time.sleep(0.1)

    def countdown(testo):
        try:
            self.parent.after(0, lambda t=testo: self._pl_countdown.config(text=t))
        except Exception:
            pass

    s = self.system
    while vivo():
        aspetta_pausa()
        if not vivo():
            break
        if not _attivo(s):
            time.sleep(0.3)
            continue
        # sta suonando: aspetta che sia fermo davvero (1,5 s di fila, non il buco fra stop e play)
        fermo_da = None
        while vivo():
            aspetta_pausa()
            if _attivo(s):
                fermo_da = None
                time.sleep(0.2)
                continue
            if fermo_da is None:
                fermo_da = time.monotonic()
            elif time.monotonic() - fermo_da >= _FERMO_S:
                break
            time.sleep(0.1)
        if not vivo():
            break
        print('[294] brano finito: AutoNext conta la pausa')
        # pausa col conto alla rovescia; se intanto parte un brano (a mano) si segue quello
        partito = False
        try:
            pausa = int(self._pl_pausa_var.get())
        except Exception:
            pausa = 0
        pausa = max(0, pausa - int(_FERMO_S))
        for sec in range(pausa, 0, -1):
            if not vivo():
                break
            while pausa_ev.is_set() and vivo():
                countdown('⏸')
                time.sleep(0.1)
            if _attivo(s):
                partito = True
                break
            countdown('%ds' % sec)
            for _i in range(10):
                if not vivo() or _attivo(s):
                    break
                time.sleep(0.1)
        countdown('')
        if not vivo():
            break
        if partito or _attivo(s):
            print('[294] partito un brano durante la pausa: AutoNext non avanza, segue quello')
            continue
        fatto = threading.Event()

        def _advance():
            try:
                if not vivo() or _attivo(s):
                    return
                trova = _trova_fn()
                sel = self._pl_tree.selection()
                children = list(self._pl_tree.get_children())
                next_idx = children.index(sel[0]) + 1 if (sel and sel[0] in children) else 0
                if next_idx < len(children):
                    next_iid = children[next_idx]
                    data = self._pl_data.get(next_iid)
                    if data and data.get('path') and (trova is None or trova(data)):
                        values = self._pl_tree.item(next_iid, 'values')
                        try:
                            ton = int(values[1] if len(values) > 1 else '0')
                        except Exception:
                            ton = 0
                        self._pl_tree.selection_set(next_iid)
                        self._pl_tree.see(next_iid)
                        self._pl_apply_snapshot(next_iid)   # snapshot mixer PRIMA del play
                        print('[294] AutoNext -> %s' % data.get('display', next_iid))
                        self.play_brano(data['path'], None, self.playlist_nome_corrente,
                                        data['display'], ton)
                    else:
                        self._pl_toggle_autonext()          # fine playlist
                else:
                    self._pl_toggle_autonext()              # fine playlist
            except Exception as e:
                print('[294] AutoNext errore: %s' % e)
            finally:
                fatto.set()
        try:
            self.parent.after(0, _advance)
        except Exception:
            break
        # aspetta che il brano nuovo sia partito prima di rimettersi a guardare
        fatto.wait(10)
        t0 = time.monotonic()
        while vivo() and not _attivo(s) and time.monotonic() - t0 < 10:
            time.sleep(0.1)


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


def apply():
    if not _versione_5312():
        return False                 # solo KaraDom 5.3.12
    if _spenta():
        return False
    try:
        from moduli import libreria_playlist_mixin as M
    except Exception as e:
        print('[294] mixin non trovato: %s' % e)
        return False
    classi = [M.LibreriaPlaylistMixin]
    try:
        from moduli import libreria as L
        if '_pl_autonext_loop' in getattr(L, 'LibreriaSlider').__dict__:
            classi.append(L.LibreriaSlider)
    except Exception:
        pass
    for C in classi:
        if getattr(C, '_ver294', None) != _VER:
            if '_o294_loop' not in C.__dict__ and '_pl_autonext_loop' in C.__dict__:
                C._o294_loop = C.__dict__['_pl_autonext_loop']
            C._pl_autonext_loop = _pl_autonext_loop
            C._ver294 = _VER
    print('[294] AutoNext: avanza solo a brano finito davvero (fermo %.1f s), un solo giro' % _FERMO_S)
    return True
