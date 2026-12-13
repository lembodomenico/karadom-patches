# 344 - Testo dei monitor: scorrimento continuo oppure righe alterne


_VER = 6
A_CALDO = True
_CHIAVE = 'pub_modo_righe_344'
_MODI = (('scorre', 0, "Scorrimento continuo: le righe salgono (com'e' adesso)"),
         ('alterne4', 4, "Righe alterne, 4 righe: mentre si cantano quelle in basso, in alto arrivano le prossime"),
         ('alterne6', 6, "Righe alterne, 6 righe: mentre si cantano quelle in basso, in alto arrivano le prossime"))
_VECCHI = {'pagine4': 'alterne4', 'pagine6': 'alterne6'}
_TIPI = ('pub', 'main')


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
        return str(Database.get_config('patch_344', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _modo():
    try:
        from moduli.database import Database
        v = str(Database.get_config(_CHIAVE, 'scorre') or 'scorre').strip()
    except Exception:
        v = 'scorre'
    v = _VECCHI.get(v, v)
    for m, n, _t in _MODI:
        if m == v:
            return m, n
    return 'scorre', 0


def _alterne(mon):
    return getattr(mon, 'monitor_type', '') in _TIPI and _modo()[0] != 'scorre'


def _imposta_righe(mon):

    if getattr(mon, 'monitor_type', '') != 'pub':
        return False
    if not hasattr(mon, '_n344_orig'):
        mon._n344_orig = mon.num_lines
    m, n = _modo()
    voluto = mon._n344_orig if m == 'scorre' else n
    if mon.num_lines == voluto:
        return False
    mon.num_lines = voluto
    try:
        h = getattr(mon, '_last_wrap_height', 0) or mon.center_container.winfo_height()
        mon._auto_resize_font(h)
    except Exception:
        pass
    mon._cached_total_dlines = 0
    mon._scroll_frac_cache = {}
    mon._current_scroll_line = -1
    mon._cached_scroll_index = -1
    return True


def _gruppi(mon, righe):


    def norm(x):
        return ' '.join(x.split()).upper()
    semplice = [None if not r.strip() else (k, k) for k, r in enumerate(righe)]
    try:
        orig = ''.join(s for s, _t in (getattr(mon, '_original_syllables', None) or []))
        vere = [norm(x) for x in orig.split('\n') if x.strip()]
    except Exception:
        return semplice
    if not vere:
        return semplice
    out, v, k = [], 0, 0
    while k < len(righe):
        if not righe[k].strip():
            out.append(None)
            k += 1
            continue
        if v >= len(vere):
            return semplice
        a, acc = k, norm(righe[k])
        while acc != vere[v] and k + 1 < len(righe) and righe[k + 1].strip() and len(acc) < len(vere[v]):
            k += 1
            acc = (acc + ' ' + norm(righe[k])).strip()
        if acc != vere[v]:
            return semplice
        out.append((a, k))
        v += 1
        k += 1
    return out


_VOC = set('AEIOUÀÁÈÉÌÍÒÓÙÚaeiouàáèéìíòóùú')


def _sillabe_parola(w):

    n = len(w)
    vi = [i for i, c in enumerate(w) if c in _VOC]
    if len(vi) <= 1:
        return [w]
    nuclei = []
    i = 0
    while i < n:
        if w[i] in _VOC:
            j = i + 1
            while j < n and w[j] in _VOC:
                a, b = w[j - 1].upper(), w[j].upper()
                if a in 'AEOÀÈÉÒÓ' and b in 'AEOÀÈÉÒÓ':
                    break
                j += 1
            nuclei.append((i, j))
            i = j
        else:
            i += 1
    if len(nuclei) <= 1:
        return [w]
    tagli = []
    for (a0, a1), (b0, b1) in zip(nuclei, nuclei[1:]):
        cons = w[a1:b0]
        k = len(cons)
        if k <= 1:
            t = a1
        else:
            c0, c1 = cons[0].upper(), cons[1].upper()
            if c0 == c1 or c0 in 'LMNR' and c1 not in 'H' and not (k >= 2 and c1 in 'LR' and c0 not in 'LMNR'):
                t = a1 + 1
            elif c0 == 'S':
                t = a1
            elif c1 in 'LRH':
                t = a1
            else:
                t = a1 + 1
        tagli.append(t)
    out, p = [], 0
    for t in tagli:
        if t > p:
            out.append(w[p:t])
            p = t
    out.append(w[p:])
    out = [x for x in out if x]
    fusi = []
    for x in out:
        if fusi and not any(c in _VOC for c in fusi[-1]):
            fusi[-1] += x
        else:
            fusi.append(x)
    if len(fusi) > 1 and not any(c in _VOC for c in fusi[-1]):
        fusi[-2] += fusi.pop()
    return fusi


def _pezzi(testo):

    import re
    out = []
    for m in re.finditer(r'(\s*)(\S+)(\s*)', testo):
        prima, parola, dopo = m.group(1), m.group(2), m.group(3)
        sil = _sillabe_parola(parola) if any(c.isalpha() for c in parola) else [parola]
        for k, x in enumerate(sil):
            pz = (prima if k == 0 else '') + x + (dopo if k == len(sil) - 1 else '')
            out.append((pz, max(1, sum(1 for c in x if c.isalnum()))))
    if not out:
        return [(testo, 1)]
    resto = testo[len(''.join(p for p, _ in out)):]
    if resto:
        out[-1] = (out[-1][0] + resto, out[-1][1])
    return out


def _sillaba(sill):

    try:
        voci = [(i, s) for i, (s, _t) in enumerate(sill) if (s or '').strip()]
        if len(voci) < 4:
            return sill
        intere = 0
        for k, (i, s) in enumerate(voci):
            prima = sill[i - 1][0] if i > 0 else '\n'
            dopo = sill[i + 1][0] if i + 1 < len(sill) else ' '
            ini = s[:1].isspace() or not prima or prima[-1:].isspace()
            fin = s[-1:].isspace() or not dopo or dopo[:1].isspace()
            if ini and fin:
                intere += 1
        if intere < 0.85 * len(voci):
            return sill
        nuove, fatte = [], 0
        for i, (s, t) in enumerate(sill):
            pz = _pezzi(s) if (s or '').strip() else [(s, 1)]
            if len(pz) <= 1:
                nuove.append((s, t))
                continue
            dopo = None
            for j in range(i + 1, len(sill)):
                if (sill[j][0] or '').strip() and float(sill[j][1]) > float(t):
                    dopo = float(sill[j][1])
                    break
            dura = 320.0 * len(pz)
            if dopo is not None:
                dura = min(dura, (dopo - float(t)) * 0.9)
            tot = float(sum(l for _p, l in pz)) or 1.0
            passato = 0
            for p_, l in pz:
                nuove.append((p_, float(t) + dura * passato / tot))
                passato += l
            fatte += 1
        if ''.join(x for x, _ in nuove) != ''.join(x for x, _ in sill):
            return sill
        print('[344] testo senza sillabe: sillabato da KaraDom (%d voci -> %d sillabe)' % (len(sill), len(nuove)))
        return nuove
    except Exception as e:
        print('[344] sillabe: %s' % e)
        return sill


def _meta(n):
    return n // 2, n - n // 2


def _tabella(mon):
    tw = mon.text_widget
    sd = mon.syllables_data
    n = max(2, int(mon.num_lines))
    chiave = (id(sd), len(sd), n, tw.index('end'))
    T = getattr(mon, '_t344', None)
    if T is not None and T['k'] == chiave:
        return T
    testo = tw.get('1.0', 'end-1c')
    righe = testo.split('\n')
    c0, pos = [], 0
    for r in righe:
        c0.append(pos)
        pos += len(r) + 1
    primo = {}
    riga = 0
    for s, ts in sd:
        for ch in s or '':
            if ch == '\n':
                riga += 1
            elif not ch.isspace() and riga not in primo:
                primo[riga] = float(ts)
    sopra, sotto = _meta(n)

    def posti(k):
        return sopra if k % 2 == 0 else sotto
    meta = [[]]
    for g in _gruppi(mon, righe):
        if g is None:
            continue
        pezzi = [g] if g[1] - g[0] + 1 <= min(sopra, sotto) else [(r, r) for r in range(g[0], g[1] + 1)]
        for a, b in pezzi:
            h = b - a + 1
            usati = sum(y - x + 1 for x, y in meta[-1])
            if meta[-1] and usati + h > posti(len(meta) - 1):
                meta.append([])
            meta[-1].append((a, b))
    inizio = []
    for gr in meta:
        t = [primo[r] for a, b in gr for r in range(a, b + 1) if r in primo]
        v = min(t) if t else float('inf')
        if inizio and v < inizio[-1]:
            v = inizio[-1]
        inizio.append(v)
    T = {'k': chiave, 'righe': righe, 'c0': c0, 'meta': meta, 'inizio': inizio, 'n': n}
    mon._t344 = T
    return T


def _si_vede(mon):
    try:
        if getattr(mon, '_is_cleared', False) or not mon.syllables_data:
            return False
        vc = getattr(mon, 'video_canvas', None)
        if vc is not None and vc.winfo_ismapped():
            return False
        return bool(mon.text_widget.winfo_ismapped())
    except Exception:
        return False


def _esci(mon):
    if not mon.__dict__.get('_a344_su'):
        return
    mon._a344_su = False
    mon._a344_key = None
    try:
        c = mon.background_canvas
        c.delete('bgtext')
        if getattr(mon, '_bg_active', False):
            mon._bg_last_key = None
        else:
            c.delete('bgimg')
            mon._bg_lower_canvas()
            try:
                from moduli.monitor import NIGHT_BLUE
                c.config(bg=NIGHT_BLUE)
            except Exception:
                pass
    except Exception:
        pass


def _font(mon, base, sz):
    import tkinter.font as tkfont
    cache = mon.__dict__.setdefault('_a344_fonti', {})
    k = (base.cget('family'), sz)
    f = cache.get(k)
    if f is None:
        f = tkfont.Font(root=mon, family=base.cget('family'), size=sz, weight='bold')
        cache[k] = f
    return f


def _disegna(mon, time_ms):
    import bisect
    if not _si_vede(mon):
        _esci(mon)
        return
    T = _tabella(mon)
    tw = mon.text_widget
    c = mon.background_canvas
    w, h = mon._bg_canvas_wh()
    ib = getattr(mon, '_wipe_last_ib', -1)
    if ib is None or ib < 0:
        try:
            cu = mon._ensure_cumul()
            ib = cu[mon.current_index] if 0 <= mon.current_index < len(cu) else 0
        except Exception:
            ib = 0
    cur = max(0, bisect.bisect_right(T['inizio'], float(time_ms)) - 1)
    if cur % 2 == 0:
        alto, basso = cur, cur + 1
    else:
        alto, basso = cur + 1, cur
    try:
        col_done = tw.tag_cget('highlighted', 'foreground') or mon.text_color_highlighted
        col_todo = tw.tag_cget('normal', 'foreground') or mon.text_color_normal
    except Exception:
        col_done, col_todo = '#FF0000', '#FFFFFF'
    fnt = tw.cget('font')
    key = (alto, basso, ib, w, h, T['k'], col_done, col_todo, str(fnt), getattr(mon, '_bg_active', False))
    if key == mon.__dict__.get('_a344_key') and mon.__dict__.get('_a344_su'):
        return
    mon._a344_key = key
    if not mon.__dict__.get('_a344_su'):
        mon._a344_su = True
        try:
            c.place(x=0, y=0, relwidth=1, relheight=1)
        except Exception:
            pass
        mon._bg_raise_canvas()
        try:
            if mon.logo_label is not None and mon.logo_label.winfo_ismapped():
                mon.logo_label.lift()
        except Exception:
            pass
    if getattr(mon, '_bg_active', False):
        mon._bg_render_image(w, h)
    else:
        c.delete('bgimg')
        try:
            c.config(bg=tw.cget('bg'))
        except Exception:
            pass
    c.delete('bgtext')
    base = mon._bg_font_for(fnt)
    if base is None:
        return
    n = T['n']
    sopra, sotto = _meta(n)
    alto_riga = h / float(n)
    larg_max = max(100, w - (int(getattr(mon, 'text_padx', 0) or 0) * 2 + 20))
    sz0 = base.cget('size')
    segno = -1 if sz0 < 0 else 1
    for qual, primo_posto, posti in ((alto, 0, sopra), (basso, sopra, sotto)):
        if qual >= len(T['meta']):
            continue
        k = 0
        for a, b in T['meta'][qual]:
            for r in range(a, b + 1):
                if k >= posti:
                    break
                testo = T['righe'][r]
                if testo.strip():
                    f = base
                    mw = base.measure(testo) or 1
                    if mw > larg_max:
                        f = _font(mon, base, segno * max(6, int(abs(sz0) * larg_max / float(mw))))
                    lw = f.measure(testo)
                    x = int((w - lw) / 2)
                    y = int((primo_posto + k + 0.5) * alto_riga - f.metrics('linespace') / 2.0)
                    split = max(0, min(len(testo), ib - T['c0'][r]))
                    fatto, resto = testo[:split], testo[split:]
                    xx = x
                    if fatto:
                        mon._bg_text(c, xx, y, fatto, f, col_done)
                        xx += f.measure(fatto)
                    if resto:
                        mon._bg_text(c, xx, y, resto, f, col_todo)
                k += 1
    try:
        c.tag_raise('bgtext')
        if getattr(mon, '_logo_canvas', False):
            mon._disegna_logo_canvas()
    except Exception:
        pass


def _motore_via(mon, alterne):

    if getattr(mon, 'monitor_type', '') != 'pub':
        return
    if alterne:
        if not mon.__dict__.get('_s344'):
            mon._s344 = True
            mon._s344_prima = bool(getattr(mon, '_testo_motore_spento', False))
            mon._testo_motore_spento = True
            print('[344] monitor pubblico a righe alterne: testo disegnato da KaraDom (motore spento)')
        lav = getattr(mon, '_lavagna', None)
        if lav is not None and getattr(lav, 'attiva', False):
            lav.attiva = False
    elif mon.__dict__.get('_s344'):
        mon._s344 = False
        mon._testo_motore_spento = mon.__dict__.get('_s344_prima', False)
        print('[344] monitor pubblico a scorrimento: testo di nuovo com\'era')


def _applica_a_tutti():
    import gc
    try:
        from moduli import monitor as MM
    except Exception:
        return
    for o in gc.get_objects():
        try:
            if isinstance(o, MM.KaraokeMonitor) and o.monitor_type in _TIPI:
                if _imposta_righe(o):
                    o._t344 = None
                    try:
                        if getattr(o, '_original_syllables', None):
                            o._do_rewrap()
                    except Exception:
                        pass
                    try:
                        o._apply_line_shrink()
                    except Exception:
                        pass
                o._a344_key = None
                _motore_via(o, _alterne(o))
                if _alterne(o):
                    _disegna(o, getattr(o, 'current_time_ms', 0) or 0)
                else:
                    _esci(o)
        except Exception as e:
            print('[344] %s' % e)


def _riquadro(self, notebook):
    import tkinter as tk
    from moduli.database import Database
    try:
        from moduli.ui_scale import S, F
    except Exception:
        S = lambda v: v
        F = lambda *a: a
    tab = notebook.nametowidget(notebook.tabs()[-1])
    salva = None
    for w in tab.pack_slaves():
        if isinstance(w, tk.Button):
            salva = w
    dove = {'before': salva} if salva is not None else {}
    tk.Label(tab, text="TESTO SUI MONITOR", bg='#1a1a2e', fg='#ff9900',
             font=F('Arial', 12, 'bold')).pack(pady=(S(20), S(8)), **dove)
    fr = tk.Frame(tab, bg='#252540', relief='flat', bd=1)
    fr.pack(fill='x', padx=S(40), pady=S(5), **dove)
    self._v344 = tk.StringVar(value=_modo()[0])

    def scegli():
        Database.set_config(_CHIAVE, self._v344.get())
        _applica_a_tutti()

    for m, _n, testo in _MODI:
        tk.Radiobutton(fr, text=testo, value=m, variable=self._v344, command=scegli,
                       bg='#252540', fg='#ffffff', selectcolor='#1a1a2e', activebackground='#252540',
                       activeforeground='#ffffff', font=F('Arial', 10), anchor='w').pack(fill='x', padx=S(15), pady=S(3))
    tk.Label(fr, text="4 o 6 righe sul monitor pubblico; il principale resta a 5 righe e segue la stessa scelta. Vale subito.",
             bg='#252540', fg='#666666', font=F('Arial', 9), anchor='w').pack(fill='x', padx=S(15), pady=(0, S(6)))


_NOMI = ('load_text', '_auto_resize_font', 'update_at_time', '_bg_draw_lyrics', 'clear', 'reset',
         'show_logo', 'show_cdg_frame', '_scroll_continuous', '_public_intro_padding_needed')


def apply():
    if _spenta() or not _versione_5312():
        return False
    import gc
    from moduli import monitor as MM
    C = MM.KaraokeMonitor
    if getattr(C, '_ver344', 0) == _VER:
        return True
    if getattr(C, '_ver344', 0):

        for nome in _NOMI:
            o = C.__dict__.get('_o344_' + nome)
            if o is not None:
                setattr(C, nome, o)
                delattr(C, '_o344_' + nome)
        for o in gc.get_objects():
            try:
                if isinstance(o, C):
                    o.text_widget.tag_remove('p344', '1.0', 'end')
                    o._t344 = None
                    o._p344_vista = None
            except Exception:
                pass
        try:
            from moduli import testo_motore as TM
            if getattr(TM, '_o344_condizioni', None) is not None:
                TM.condizioni = TM._o344_condizioni
        except Exception:
            pass
    for nome in _NOMI[:8]:
        setattr(C, '_o344_' + nome, getattr(C, nome))
    o_load = C._o344_load_text
    o_font = C._o344__auto_resize_font
    o_upd = C._o344_update_at_time
    o_bgd = C._o344__bg_draw_lyrics

    def load_text(self, *a, **k):
        try:
            _imposta_righe(self)
            self._t344 = None
            self._a344_key = None
        except Exception:
            pass
        try:
            tutti = getattr(self, 'monitor_type', '') in ('pub', 'main', 'preview')
            if tutti and len(a) >= 2 and a[1]:
                a = (a[0], _sillaba(list(a[1]))) + tuple(a[2:])
            elif tutti and k.get('syllables'):
                k['syllables'] = _sillaba(list(k['syllables']))
        except Exception as e:
            print('[344] sillabe: %s' % e)
        r = o_load(self, *a, **k)
        try:
            if _alterne(self):
                _disegna(self, 0)
        except Exception as e:
            print('[344] carica: %s' % e)
        return r

    def _auto_resize_font(self, container_height, *a, **k):


        try:
            if (getattr(self, 'monitor_type', '') == 'pub' and _alterne(self) and self.num_lines < 5
                    and not getattr(self, '_fixed_font_size', False) and container_height > 50):
                self.font_size = max(14, int(container_height / 5.0 * 0.6 / 1.4))
                self._fixed_font_size = True
                try:
                    return o_font(self, container_height, *a, **k)
                finally:
                    self._fixed_font_size = False
        except Exception:
            pass
        return o_font(self, container_height, *a, **k)

    def update_at_time(self, time_ms, *a, **k):
        al = False
        try:
            al = _alterne(self)
            _motore_via(self, al)
        except Exception:
            pass
        r = o_upd(self, time_ms, *a, **k)
        try:
            if al:
                t = max(0.0, float(time_ms) + float(getattr(self, 'lyrics_offset_ms', 0) or 0))
                _disegna(self, t)
            elif self.__dict__.get('_a344_su'):
                _esci(self)
        except Exception as e:
            print('[344] disegno: %s' % e)
        return r

    def _bg_draw_lyrics(self, *a, **k):
        try:
            if self.__dict__.get('_a344_su') and _alterne(self):
                return None
        except Exception:
            pass
        return o_bgd(self, *a, **k)

    def avvolgi(nome):
        o = getattr(C, '_o344_' + nome)

        def via(self, *a, **k):
            try:
                _esci(self)
            except Exception:
                pass
            return o(self, *a, **k)
        setattr(C, nome, via)

    C.load_text = load_text
    C._auto_resize_font = _auto_resize_font
    C.update_at_time = update_at_time
    C._bg_draw_lyrics = _bg_draw_lyrics
    for nome in ('clear', 'reset', 'show_logo', 'show_cdg_frame'):
        avvolgi(nome)

    try:
        from moduli.opzioni import OpzioniWindow as OW
        if not getattr(OW, '_o344_create_tab_monitor', None):
            OW._o344_create_tab_monitor = OW.create_tab_monitor
        o_tab = OW._o344_create_tab_monitor

        def create_tab_monitor(self, notebook, *a, **k):
            r = o_tab(self, notebook, *a, **k)
            try:
                _riquadro(self, notebook)
            except Exception as e:
                print('[344] opzioni: %s' % e)
            return r
        OW.create_tab_monitor = create_tab_monitor
    except Exception as e:
        print('[344] opzioni non agganciate: %s' % e)

    C._ver344 = _VER
    _applica_a_tutti()
    print('[344] Testo dei monitor: scorrimento o righe alterne (v%d, ora: %s)' % (_VER, _modo()[0]))
    return True
