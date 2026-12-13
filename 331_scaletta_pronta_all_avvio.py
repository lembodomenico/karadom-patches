# 331 - scaletta pronta gia' all'avvio di KaraDom: la prima apertura e' immediata (solo velocita', grafica invariata)

import sys

_VER = 2
A_CALDO = False


_SP = [0.0, False]


def _spenta():
    """Interruttore patch_331=0, letto al massimo ogni 10 s (non a ogni riga disegnata)."""
    import time
    if time.monotonic() - _SP[0] < 10.0:
        return _SP[1]
    _SP[0] = time.monotonic()
    try:
        from moduli.database import Database
        _SP[1] = str(Database.get_config('patch_331', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        _SP[1] = False
    return _SP[1]


def _da_5312():
    for dove, come in (('moduli.versione', 'APP_VERSION'), ('moduli.ui', 'APP_VERSION'),
                       ('moduli.updater', 'CURRENT_VERSION')):
        try:
            v = str(getattr(__import__(dove, fromlist=[come]), come) or '')
            if v:
                return tuple(int(x) for x in v.split('.')[:3]) >= (5, 3, 12)
        except Exception:
            continue
    return False


_FONT = {}


_LARGHE = {}


def _metti(C, n, f, sigla):
    """[12-12-2026] Aggancio sicuro, anche a caldo. Crollo vero sul PC del titolare alle 17:59 (RecursionError
    a ogni ridisegno della scaletta): la 316 riapplicata a caldo trovo' in cima la 330 e la prese per
    "l'originale" -> 316 -> 330 -> 329 -> 316 all'infinito. Regola: si rimette in cima SOLO se in cima ci siamo
    gia' noi (o se e' il primo aggancio); se sopra c'e' un'altra patch non si tocca niente (la versione nuova
    vale dal prossimo avvio) e l'originale resta SEMPRE quello salvato al primo aggancio."""
    marca = '_p' + sigla
    ora = getattr(C, n)
    if getattr(ora, marca, None) is None and getattr(C, '_g' + sigla + '_' + n, False):
        print('[%s] %s: sopra c\'e\' un\'altra patch, la versione nuova vale dal prossimo avvio' % (sigla, n))
        return False
    try:
        setattr(f, marca, True)
    except Exception:
        pass
    try:
        f._p316 = 2
        f._estranea316 = True
    except Exception:
        pass
    setattr(C, n, f)
    setattr(C, '_g' + sigla + '_' + n, True)
    return True


def _prepara(self):
    """[12-12-2026] Utente: "l'apertura della scaletta e' ancora troppo lenta". Le righe si preparano alla
    larghezza VERA mentre la scaletta e' chiusa: il riquadro si mette per un attimo FUORI dallo schermo (sotto il
    bordo della finestra, invisibile), si ridisegna e si toglie. Quando poi si preme, la misura e' gia' quella
    giusta: niente da ridisegnare, si apre subito."""
    try:
        if getattr(self, 'slider_visible', False) or _spenta():
            return
        sf = getattr(self, 'slider_frame', None)
        cv = getattr(self, '_sc_cv', None)
        if sf is None or cv is None:
            return
        sf.place(relx=0, rely=1.0, relwidth=1.0, height=self.slider_height, anchor='nw', y=4000)
        try:
            sf.update_idletasks()
            w, h = cv.winfo_width(), cv.winfo_height()
            if w > 1 and abs(w - getattr(self, '_g331_cw', 0)) > 5:
                pend = getattr(self, '_sc_resize_after', None)
                if pend:
                    try:
                        cv.after_cancel(pend)
                    except Exception:
                        pass
                    self._sc_resize_after = None
                self._sc_last_size = (w, h)
                self._sc_redraw_all()
            else:
                self._sc_last_size = (w, h)
        finally:
            if not getattr(self, 'slider_visible', False):
                sf.place_forget()
    except Exception as e:
        print('[331] prepara: %s' % e)


def _prepara_presto(self):
    """[12-12-2026] Utente: "il calcolo del ridisegno lo devi far fare mentre si apre karadom".
    Si prepara SUBITO durante l'avvio (appena la scaletta nasce) e di nuovo nell'istante in cui la finestra
    prende la sua misura vera (es. ingrandita a tutto schermo): quando KaraDom compare e' gia' tutto pronto."""
    try:
        top = self.parent.winfo_toplevel()
        stato = {'w': 0, 'dopo': None}
        try:
            top.update_idletasks()
        except Exception:
            pass
        _prepara(self)

        def cambia(e):
            if e.widget is not top or abs(e.width - stato['w']) < 6:
                return
            primo = stato['w'] == 0
            stato['w'] = e.width
            if stato['dopo']:
                try:
                    top.after_cancel(stato['dopo'])
                except Exception:
                    pass
            stato['dopo'] = top.after_idle(lambda: _prepara(self)) if primo else top.after(150, lambda: _prepara(self))
        top.bind('<Configure>', cambia, add='+')
    except Exception:
        pass


_IN_CORSO = {}


def _voce_brano(path):
    import os
    nome = os.path.basename(path)
    nome_lower = nome.lower()
    senza, est = os.path.splitext(nome_lower)
    ext = est[1:] if est else ''
    if ' - ' in senza:
        davanti, _sep, dietro = senza.partition(' - ')
        parole = davanti.split() + dietro.split()
    else:
        parole = senza.split()
    if ext:
        parole.append(ext)
    return {'nome': nome, 'path': path, 'tokens': senza.split(),
            'nome_lower': nome_lower, 'ext': ext, 'parole': parole}


def _ricostruisci_elenchi(self, brani, cartella, cache, chiave):
    import os
    import re
    import threading
    import time as _t
    voglio = _IN_CORSO.get(chiave)
    if voglio is not None:
        voglio[1].append(self)
        return
    attesi = [self]
    _IN_CORSO[chiave] = (brani, attesi)
    parola = re.compile("[a-zA-Z0-9\u00e0\u00e8\u00e9\u00ec\u00f2\u00f3\u00f9]+")

    def lavora():
        nuovi, indice = [], {}
        try:
            pezzo = _t.perf_counter()
            for n, path in enumerate(brani):
                if not n & 63 and _t.perf_counter() - pezzo > 0.004:
                    _t.sleep(0.004)
                    pezzo = _t.perf_counter()
                nuovi.append(_voce_brano(path))
                indice[path] = parola.findall(os.path.splitext(os.path.basename(path))[0].lower())
        finally:
            _IN_CORSO.pop(chiave, None)

        def _assegna():
            for lib in attesi:
                lib.brani_completi = brani
                lib.brani_pc = nuovi
                lib.indice_preferiti = indice
            cache[chiave] = (brani, nuovi, indice)
            print("\u2705 %d brani pronti, ricerca gia' indicizzata (331: senza fermare la finestra)" % len(brani))

        try:
            self.parent.after(0, _assegna)
        except Exception:
            _assegna()

    threading.Thread(target=lavora, name='brani331', daemon=True).start()


def _avvolgi():
    from moduli import libreria as L
    C = L.LibreriaSlider
    if getattr(C, '_ver331', None) == _VER:
        return True
    for n in ('_sc_redraw_all', 'create_slider', 'toggle_slider'):
        if not hasattr(C, n):
            print('[331] manca %s: non tocco niente' % n)
            return False
    orig = {n: (C.__dict__.get('_o331_' + n) or getattr(C, n)) for n in ('_sc_redraw_all', 'create_slider', 'toggle_slider')}
    for n, f in orig.items():
        setattr(C, '_o331_' + n, f)

    def _sc_redraw_all(self, *a, **k):
        try:
            self._g331_cw = self._sc_cv.winfo_width()
        except Exception:
            pass
        return orig['_sc_redraw_all'](self, *a, **k)

    def create_slider(self, *a, **k):
        r = orig['create_slider'](self, *a, **k)
        try:
            if not _spenta():
                _prepara_presto(self)
        except Exception as e:
            print('[331] avvio: %s' % e)
        return r

    def toggle_slider(self, *a, **k):
        """Se all'apertura la larghezza fosse comunque cambiata (es. finestra spostata su un altro schermo),
        si ridisegna SUBITO una volta, invece di mostrare le righe storte e rifarle 250 ms dopo."""
        r = orig['toggle_slider'](self, *a, **k)
        try:
            if getattr(self, 'slider_visible', False) and not _spenta():
                cv = self._sc_cv
                cv.update_idletasks()
                w, h = cv.winfo_width(), cv.winfo_height()
                if w > 1 and abs(w - getattr(self, '_g331_cw', 0)) > 5:
                    pend = getattr(self, '_sc_resize_after', None)
                    if pend:
                        try:
                            cv.after_cancel(pend)
                        except Exception:
                            pass
                        self._sc_resize_after = None
                    self._sc_last_size = (w, h)
                    self._sc_redraw_all()
        except Exception as e:
            print('[331] apertura: %s' % e)
        return r

    if hasattr(C, '_ricostruisci_elenchi'):
        if '_o331_ricostruisci' not in C.__dict__:
            C._o331_ricostruisci = C._ricostruisci_elenchi
        C._ricostruisci_elenchi = _ricostruisci_elenchi
    _metti(C, '_sc_redraw_all', _sc_redraw_all, '331')
    _metti(C, 'create_slider', create_slider, '331')
    _metti(C, 'toggle_slider', toggle_slider, '331')
    C._ver331 = _VER
    return True


def apply():
    if _spenta() or not _da_5312():
        return False
    try:
        ok = _avvolgi()
    except Exception as e:
        print('[331] %s' % e)
        return False
    if ok:
        print('[331] scaletta preparata durante l avvio, brani caricati senza fermare la finestra')
    return ok


def revert():
    return False
