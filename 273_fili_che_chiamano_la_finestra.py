# 273 - i fili di passaggio che chiamano la finestra (after) non lasciano piu' maniglie aperte

import threading

_VER = 1

# [28-11-2026] Serata 27-11 sulla 5.3.12: maniglie 859 -> 2732 in 1,5 h, e crescono anche a riposo (~1 ogni 5 s).
# Causa provata: OGNI filo nuovo che chiama root.after(...) fa nascere in Tcl i dati del filo, con una maniglia
# Event che non si chiude mai (Tcl la libera solo alla fine dei SUOI fili, non di quelli di Python).
# Prova: 200 fili con root.after -> +200 maniglie Event; 200 fili senza -> +0.
# Chi lo fa: la rilevazione del mixer ogni 5 s (ui.py _sync_poll_mixer: filo nuovo + root.after(0, ...)) e gli
# altri lavori in sottofondo che rimandano il risultato alla finestra.
# Qui: after/after_idle chiamati da un filo che non e' quello della finestra NON toccano Tcl: vanno in una fila
# che il filo della finestra svuota ogni 20 ms. Stessa cosa per l'utente, niente maniglie perse.

_STATO = {'fila': None, 'giro': False, 'filo': None, 'n': 0, 'veri': {}}


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_273', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def apply():
    if _spenta():
        return False
    import tkinter
    import queue
    M = tkinter.Misc
    if getattr(M, '_v273', None) == _VER:
        return True
    o_after = getattr(M, '_o273_after', None) or M.after
    o_idle = getattr(M, '_o273_after_idle', None) or M.after_idle
    o_cancel = getattr(M, '_o273_after_cancel', None) or M.after_cancel
    M._o273_after, M._o273_after_idle, M._o273_after_cancel = o_after, o_idle, o_cancel
    _STATO['fila'] = queue.Queue()
    _STATO['filo'] = threading.main_thread().ident
    fila = _STATO['fila']
    veri = _STATO['veri']          # gettone -> id vero di Tcl (o None se annullato prima)

    def _svuota(w):
        try:
            for _ in range(500):
                try:
                    g, wid, ms, func, args = fila.get_nowait()
                except queue.Empty:
                    break
                if ms == 'annulla':                        # after_cancel chiesto da un filo
                    vero = veri.pop(g, None)
                    if vero:
                        try:
                            o_cancel(wid, vero)
                        except Exception:
                            pass
                    else:
                        veri[g] = None
                    continue
                if g in veri and veri[g] is None:          # annullato prima di partire
                    veri.pop(g, None)
                    continue

                def _chiama(_g=g, _f=func, _a=args):
                    veri.pop(_g, None)
                    return _f(*_a)
                try:
                    veri[g] = o_idle(wid, _chiama) if ms == 'idle' else o_after(wid, ms, _chiama)
                except Exception:
                    veri.pop(g, None)
        finally:
            try:
                o_after(w, 20, lambda: _svuota(w))
            except Exception:
                _STATO['giro'] = False

    def _avvia(w):
        if not _STATO['giro']:
            _STATO['giro'] = True
            try:
                o_after(w, 20, lambda: _svuota(w))
            except Exception:
                _STATO['giro'] = False

    def _da_fuori():
        return threading.get_ident() != _STATO['filo']

    def _metti(w, ms, func, args):
        _STATO['n'] += 1
        g = 'after#273-%d' % _STATO['n']
        fila.put((g, w, ms, func, args))
        return g

    def after(self, ms, func=None, *args):
        if func is None or not _da_fuori() or not _STATO['giro']:
            if not _da_fuori():
                _avvia(self)
            return o_after(self, ms, func, *args)
        return _metti(self, ms, func, args)

    def after_idle(self, func, *args):
        if not _da_fuori() or not _STATO['giro']:
            if not _da_fuori():
                _avvia(self)
            return o_idle(self, func, *args)
        return _metti(self, 'idle', func, args)

    def after_cancel(self, id):
        if _da_fuori() and _STATO['giro']:
            fila.put((id, self, 'annulla', None, ()))
            return
        if isinstance(id, str) and id.startswith('after#273-'):
            vero = veri.get(id)
            if vero is None:
                veri[id] = None                 # non ancora partito: si salta
                return
            veri.pop(id, None)
            return o_cancel(self, vero)
        return o_cancel(self, id)

    M.after, M.after_idle, M.after_cancel = after, after_idle, after_cancel
    M._v273 = _VER
    try:
        r = tkinter._default_root
        if r is not None and not _da_fuori():
            _avvia(r)
    except Exception:
        pass
    print('[273] i fili di passaggio non lasciano piu\' maniglie aperte nella finestra')
    return True


def revert():
    return False


try:
    apply()
except Exception as _e:
    print('patch 273: %s' % _e)
