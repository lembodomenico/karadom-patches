# 316 - numeri in scaletta

import json
import os

_VER = 4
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


def _file():
    d = os.path.join(os.environ.get('LOCALAPPDATA', os.path.expanduser('~')), 'KaraDom', 'dati')
    try:
        os.makedirs(d, exist_ok=True)
    except Exception:
        pass
    return os.path.join(d, 'scaletta_numeri.json')


def _stato(self):
    st = getattr(self, '_n316', None)
    if st is None:
        st = {'iid': {}, 'nomi': {}, 'max': 0, 'visto': False, 'salvato': None}
        try:
            with open(_file(), 'r', encoding='utf-8') as f:
                d = json.load(f)
            st['nomi'] = {str(k): int(v) for k, v in (d.get('nomi') or {}).items()}
            st['max'] = int(d.get('max') or 0)
        except Exception:
            pass
        self._n316 = st
    return st


def _salva(st):
    d = {'nomi': st['nomi'], 'max': st['max']}
    if d == st['salvato']:
        return
    try:
        t = _file()
        with open(t + '.tmp', 'w', encoding='utf-8') as f:
            json.dump(d, f, ensure_ascii=False)
        os.replace(t + '.tmp', t)
        st['salvato'] = {'nomi': dict(st['nomi']), 'max': st['max']}
    except Exception:
        pass


def _azzera(self):
    st = _stato(self)
    st['iid'].clear()
    st['nomi'] = {}
    st['max'] = 0
    st['visto'] = False
    _salva(st)


def _numera(self):
    st = _stato(self)
    righe = getattr(self, 'righe', None) or []
    if not righe:
        if st['visto'] and not getattr(self, '_batch_loading', False):
            _azzera(self)
        return st
    st['visto'] = True
    vivi = [r.get('iid') for r in righe if r.get('iid')]
    for k in list(st['iid']):
        if k not in vivi:
            del st['iid'][k]
    for iid in vivi:
        if iid in st['iid']:
            continue
        try:
            nome = (self._sc_row_data.get(iid, {}).get('cantante') or '').strip().upper()
        except Exception:
            nome = ''
        usati = set(st['iid'].values())
        n = st['nomi'].get(nome) if nome else None
        if not n or n in usati:
            n = max([st['max']] + list(usati)) + 1
        st['iid'][iid] = n
        st['max'] = max(st['max'], n)
    nomi = {}
    for r in righe:
        iid = r.get('iid')
        if iid in st['iid']:
            try:
                nome = (self._sc_row_data.get(iid, {}).get('cantante') or '').strip().upper()
            except Exception:
                nome = ''
            if nome:
                nomi[nome] = st['iid'][iid]
    st['nomi'] = nomi
    _salva(st)
    return st


def _larghezza(self):
    return self._S(34)


def _disegna(self, spostati=False):
    try:
        cv = self._sc_cv
    except Exception:
        return
    try:
        st = _numera(self)
        w = _larghezza(self)
        h = self._sc_row_h
        font = self._F('Arial', 16, 'bold')
        cv.delete('n316')
        for idx, r in enumerate(getattr(self, 'righe', None) or []):
            iid = r.get('iid')
            if not iid or iid not in st['iid']:
                continue
            if not spostati:
                for tag in ('btn_drag_', 'btn_add_', 'btn_openpl_', 'btn_del_', 'btn_rot_', 'txt_cantante_'):
                    for it in cv.find_withtag(tag + iid):
                        if 'n316s' not in cv.gettags(it):
                            cv.move(it, w, 0)
                            cv.addtag_withtag('n316s', it)
            if not cv.find_withtag('bg_' + iid):
                continue
            y = idx * h + h // 2
            cv.create_text(self._S(4) + w // 2, y, text=str(st['iid'][iid]), fill='#ffffff',
                           font=font, anchor='center', tags=(iid, 'n316'))
        try:
            sr = [float(x) for x in str(cv.cget('scrollregion')).split()]
            cw = int(sr[2]) if len(sr) == 4 else max(cv.winfo_width(), 900)
        except Exception:
            cw = max(cv.winfo_width(), 900)
        n = len(getattr(self, 'righe', None) or [])
        cv.config(scrollregion=(0, 0, cw, n * h + self._S(30)))
    except Exception as e:
        print('[316] %s' % e)
    _intestazione(self)


def _intestazione(self):
    try:
        hc = self._sc_header
        w = _larghezza(self)
        from moduli.i18n import _ as tr
        scritta = tr('Cantante')
        for it in hc.find_all():
            if hc.type(it) == 'text' and hc.itemcget(it, 'text') == scritta and 'n316s' not in hc.gettags(it):
                hc.move(it, w, 0)
                hc.addtag_withtag('n316s', it)
        if not getattr(self, '_n316_hb', False):
            hc.bind('<Configure>', lambda e, s=self: s._sc_header.after_idle(lambda: _intestazione(s)), add='+')
            self._n316_hb = True
    except Exception:
        pass


_PREF = ('btn_drag_', 'btn_add_', 'btn_openpl_', 'btn_del_', 'btn_rot_', 'txt_cantante_')


def _intercetta(self, fn, *a, **k):
    """[12-12-2026] Utente: "ottimizza". Prima i tasti e il cantante di OGNI riga venivano disegnati e poi spostati
    uno per uno (18 ms su 60 righe a ogni ridisegno). Ora, durante il disegno, nascono gia' spostati di _larghezza:
    stesso risultato, nessun comando in piu'."""
    cv = getattr(self, '_sc_cv', None)
    if cv is None:
        return fn(*a, **k)
    w = _larghezza(self)
    prima_r = cv.__dict__.get('create_rectangle')
    prima_t = cv.__dict__.get('create_text')
    pr, pt = cv.create_rectangle, cv.create_text

    def sposta(c, o):
        tags = o.get('tags') or ()
        if tags and len(c) >= 2 and any(isinstance(t, str) and t.startswith(_PREF) for t in tags):
            o['tags'] = tuple(tags) + ('n316s',)
            c = list(c)
            c[0] += w
            if len(c) >= 4:
                c[2] += w
        return c

    cv.create_rectangle = lambda *c, **o: pr(*sposta(c, o), **o)
    cv.create_text = lambda *c, **o: pt(*sposta(c, o), **o)
    try:
        return fn(*a, **k)
    finally:
        for nome, prima in (('create_rectangle', prima_r), ('create_text', prima_t)):
            if prima is None:
                try:
                    delattr(cv, nome)
                except Exception:
                    pass
            else:
                setattr(cv, nome, prima)


def _crea_riga(self, *a, **k):
    r = _intercetta(self, self._o316_crea_riga, *a, **k)
    if not getattr(self, '_batch_loading', False):
        _disegna(self, True)
    return r


def _sc_redraw_all(self, *a, **k):
    r = _intercetta(self, self._o316__sc_redraw_all, *a, **k)
    _disegna(self, True)
    return r


def _a_mano(nome):
    def f(self, *a, **k):
        r = getattr(self, '_o316_' + nome)(*a, **k)
        try:
            _disegna(self)
        except Exception:
            pass
        return r
    return f


def _salva_righe(self, *a, **k):
    r = self._o316_salva_righe(*a, **k)
    try:
        if not (getattr(self, 'righe', None) or []):
            _numera(self)
    except Exception:
        pass
    return r


def _metti(C, n, f, sigla):
    """[12-12-2026] Aggancio sicuro, anche a caldo. Crollo vero sul PC del titolare alle 17:59 (RecursionError
    a ogni ridisegno della scaletta): la 316 riapplicata a caldo trovo' in cima la 330 e la prese per
    "l'originale" -> 316 -> 330 -> 329 -> 316 all'infinito. Regola: si rimette in cima SOLO se in cima ci siamo
    gia' noi (o se e' il primo aggancio); se sopra c'e' un'altra patch non si tocca niente (la versione nuova
    vale dal prossimo avvio) e l'originale resta SEMPRE quello salvato al primo aggancio."""
    marca = '_p' + sigla
    ora = getattr(C, n)
    nostra = getattr(ora, marca, None) is not None and not getattr(ora, '_estranea316', False)
    if not nostra and getattr(C, '_g' + sigla + '_' + n, False):
        print('[%s] %s: sopra c\'e\' un\'altra patch, la versione nuova vale dal prossimo avvio' % (sigla, n))
        return False
    try:
        setattr(f, marca, True)
    except Exception:
        pass
    setattr(C, n, f)
    setattr(C, '_g' + sigla + '_' + n, True)
    return True


def apply():
    if not _versione_5312():
        return False
    try:
        from moduli import libreria as L
    except Exception as e:
        print('[316] modulo non trovato: %s' % e)
        return False
    C = getattr(L, 'LibreriaSlider', None)
    if C is None:
        return False
    agganci = [('crea_riga', _crea_riga), ('_sc_redraw_all', _sc_redraw_all), ('salva_righe', _salva_righe)]
    agganci += [(n, _a_mano(n)) for n in ('_sc_drag_motion', '_sc_move_selected_up', '_sc_move_selected_down')
                if hasattr(C, n)]
    if getattr(C, '_ver316', None) == _VER:
        return True
    for n, f in agganci:
        if '_o316_' + n not in C.__dict__:
            ora = getattr(C, n)
            if getattr(ora, '_p316', None) is not None:
                continue
            setattr(C, '_o316_' + n, ora)
            setattr(C, '_g316_' + n, False)
        elif not getattr(C, '_g316_' + n, None) and (getattr(getattr(C, n), '_p316', None) is None
                                                      or getattr(getattr(C, n), '_estranea316', False)):
            setattr(C, '_g316_' + n, True)
        _metti(C, n, f, '316')
    C._ver316 = _VER
    return True
