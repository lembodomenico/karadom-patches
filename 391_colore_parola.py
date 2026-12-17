# 391 - colore di una parola non cantata, scelto nell'editor dei TS

A_CALDO = True
_VER = 1

# [17-12-2026] Utente: "adesso nell'editor dei ts voglio un opzione che mi permetta di selezionare una parola e dargli
# un colore da non cantato diverso dagli altri" + "l'opzione, come tutte le altre opzioni le devi mettere a tutti i miei pc".
# - Editor dei TS: riquadro "Colore parola" (Colora... / Togli) sotto "Speciali". Si scelgono le righe: si colora la
#   PAROLA intera (tutte le sue sillabe). Le righe colorate si vedono del loro colore nella tabella.
# - SALVA: il colore va DENTRO l'MP3 (ID3 TXXX "KARADOM_COLORI", JSON [[ms, sillaba, colore], ...]): niente file accanto.
# - KaraDom: la parola, finche' NON e' cantata, ha il suo colore al posto del colore normale; cantata prende il colore
#   del cantato come le altre. Monitor principale e pubblico (Text di Tk) e sopra l'immagine di sfondo.
# Solo i PC del titolare. Spegnibile: patch_391=0.

import json

_CHIAVE = 'KARADOM_COLORI'
_ST = {'colori': [], 'file': None, 'ultimo': '#00E5FF'}


def _log(s):
    print('[391] ' + s)


def _cfg(k, d):
    try:
        from moduli.database import Database
        return str(Database.get_config(k, d)).strip()
    except Exception:
        return d


def _spenta():
    return _cfg('patch_391', '1') in ('0', 'no', 'off')


def _titolare():
    try:
        from moduli.licensing import load_license
        d = load_license() or {}
        return (str(d.get('nome', '')).strip().lower(),
                str(d.get('cognome', '')).strip().lower()) == ('domenico', 'lembo')
    except Exception:
        return False


def _norm(t):
    return str(t or '').replace('\r', '').strip().lower()


# ------------------------------------------------------------------ dentro l'MP3
def leggi_colori(path):
    """[[ms, sillaba, colore], ...] salvati nell'MP3 (vuoto se non ce ne sono)."""
    try:
        from mutagen.id3 import ID3
        tags = ID3(str(path))
        for fr in tags.getall('TXXX:' + _CHIAVE):
            v = json.loads(str(fr.text[0]))
            return [[int(a), str(b), str(c)] for a, b, c in v]
    except Exception:
        pass
    return []


def scrivi_colori(path, voci):
    from mutagen.id3 import ID3, TXXX
    tags = ID3(str(path))
    tags.delall('TXXX:' + _CHIAVE)
    if voci:
        tags.add(TXXX(encoding=3, desc=_CHIAVE, text=[json.dumps(voci, ensure_ascii=False)]))
    tags.save(str(path), v2_version=3, padding=lambda info: 0)


# ------------------------------------------------------------------ editor dei TS
def _parole(w, indici):
    """Gli indici delle righe allargati alla PAROLA intera: una parola finisce dove la sillaba dopo comincia con
    spazio o a capo."""
    e = w.sylt_entries
    out = set()
    for i in indici:
        a = i
        while a > 0 and not (e[a][0][:1] in (' ', '\n', '\r') or e[a - 1][0].endswith((' ', '\n', '\r'))):
            a -= 1
        z = i
        while z + 1 < len(e) and not (e[z + 1][0][:1] in (' ', '\n', '\r') or e[z][0].endswith((' ', '\n', '\r'))):
            z += 1
        out.update(range(a, z + 1))
    return sorted(j for j in out if e[j][0].strip())


def _colori_editor(w):
    return w.__dict__.setdefault('_c391', {})          # (ms, sillaba) -> colore


def _colora(w):
    from tkinter import colorchooser
    sel = [int(s) for s in w.tree.selection()]
    if not sel:
        w.status_var.set('Scegli prima la parola (una o piu\' righe)')
        return
    c = colorchooser.askcolor(color=_ST['ultimo'], title='Colore della parola non cantata', parent=w.root)
    if not c or not c[1]:
        return
    col = str(c[1]).upper()
    _ST['ultimo'] = col
    d = _colori_editor(w)
    righe = _parole(w, sel)
    for j in righe:
        t, ms = w.sylt_entries[j]
        d[(int(ms), _norm(t))] = col
    w.modified = True
    w._refresh_tree()
    w.status_var.set('Colore %s su %d sillabe: premi SALVA per scriverlo nel brano' % (col, len(righe)))


def _togli(w):
    sel = [int(s) for s in w.tree.selection()]
    if not sel:
        w.status_var.set('Scegli prima la parola (una o piu\' righe)')
        return
    d = _colori_editor(w)
    n = 0
    for j in _parole(w, sel):
        t, ms = w.sylt_entries[j]
        n += d.pop((int(ms), _norm(t)), None) is not None
    w.modified = True
    w._refresh_tree()
    w.status_var.set('Colore tolto da %d sillabe: premi SALVA' % n)


def _segna_tabella(w):
    d = _colori_editor(w)
    if not d:
        return
    fatti = set()
    for i, (t, ms) in enumerate(w.sylt_entries):
        col = d.get((int(ms), _norm(t)))
        if not col:
            continue
        tag = 'c391_' + col[1:]
        if tag not in fatti:
            w.tree.tag_configure(tag, foreground=col)
            fatti.add(tag)
        try:
            w.tree.item(str(i), tags=tuple(w.tree.item(str(i), 'tags') or ()) + (tag,))
        except Exception:
            pass


def _aggancia_editor():
    import moduli.karaoke_editor as KE
    K = KE.KaraokeTimestampEditor
    if getattr(K, '_c391_ver', None) == _VER:
        return True
    load0 = K.__dict__.get('_o391_load') or K.load_file
    save0 = K.__dict__.get('_o391_save') or K._save_sylt
    tree0 = K.__dict__.get('_o391_tree') or K._refresh_tree
    K._o391_load, K._o391_save, K._o391_tree = load0, save0, tree0

    def load_file(self, filepath, *a, **k):
        r = load0(self, filepath, *a, **k)
        try:
            d = self.__dict__['_c391'] = {}
            for ms, t, col in leggi_colori(filepath):
                d[(int(ms), _norm(t))] = col
            if d:
                self._refresh_tree()
                _log('editor: %d sillabe colorate in %s' % (len(d), filepath))
        except Exception as e:
            _log('editor carica: %s' % e)
        return r

    def _save_sylt(self, filepath, *a, **k):
        r = save0(self, filepath, *a, **k)
        d = _colori_editor(self)
        voci = []
        for t, ms in self.sylt_entries:
            col = d.get((int(ms), _norm(t)))
            if col:
                voci.append([int(ms), t, col])
        try:
            if voci or leggi_colori(filepath):
                scrivi_colori(filepath, voci)
                _log('salvati %d colori in %s' % (len(voci), filepath))
        except Exception as e:
            _log('salva colori: %s' % e)
        return r

    def _refresh_tree(self, *a, **k):
        r = tree0(self, *a, **k)
        try:
            _segna_tabella(self)
        except Exception as e:
            _log('tabella: %s' % e)
        return r

    K.load_file, K._save_sylt, K._refresh_tree = load_file, _save_sylt, _refresh_tree
    K._c391_ver = _VER
    return True


def _aggancia_maschera():
    """Il riquadro "Colore parola" nella colonna destra dell'editor nello stile nuovo (sotto "Speciali")."""
    E = None
    try:
        import moduli.editor_moderno as EM
        E = getattr(EM, '_Editor', None)
    except Exception:
        pass
    if E is None:                                   # sul compilato la 364 e' una patch: si cerca la sua classe
        import gc
        for o in gc.get_objects():
            try:
                if isinstance(o, type) and o.__name__ == '_Editor' and 'destra' in o.__dict__ and 'sinistra' in o.__dict__:
                    E = o
            except Exception:
                pass
    if E is None:
        _log('maschera dell\'editor non trovata')
        return False
    if getattr(E, '_c391_ver', None) == _VER:
        return True
    destra0 = E.__dict__.get('_o391_destra') or E.destra
    E._o391_destra = destra0

    def destra(self, x, y, D):
        r = destra0(self, x, y, D)
        try:
            w, xi, wi = self.w, x + 12, D - 24
            y2 = y + 90 + 250 + 170
            self.carta(x, y2, D, 82, 'penna', '#00E5FF', 'Colore parola')
            self.coppia(xi, y2 + 38, wi, 34, [('c391', 'Colora…', 'penna', '#00E5FF', lambda: _colora(w), False),
                                              ('c391via', 'Togli', 'via', '#8f9bd0', lambda: _togli(w), False)])
        except Exception as e:
            _log('maschera: %s' % e)
        return r
    E.destra = destra
    E._c391_ver = _VER
    return True


# ------------------------------------------------------------------ KaraDom: il colore sul monitor
def _intervalli(mon):
    """[(da, a, colore)] in caratteri del testo del monitor, per le sillabe colorate del brano caricato."""
    col = _ST.get('colori') or []
    sd = getattr(mon, 'syllables_data', None) or []
    if not col or not sd:
        return []
    voci = {}
    for ms, t, c in col:
        voci.setdefault(_norm(t), []).append((int(ms), c))
    out, pos = [], 0
    for s in sd:
        testo, ms = s[0], s[1]
        n = len(testo)
        cand = voci.get(_norm(testo))
        if cand:
            for m0, c in cand:
                if abs(int(round(ms)) - m0) <= 3:
                    a = pos + (len(testo) - len(testo.lstrip()))
                    out.append((a, pos + len(testo.rstrip()), c))
                    break
        pos += n
    return out


def _colora_tk(mon):
    tw = getattr(mon, 'text_widget', None)
    if tw is None:
        return
    firma = (id(getattr(mon, 'syllables_data', None)), len(getattr(mon, 'syllables_data', None) or []),
             len(tw.get('1.0', 'end-1c')), id(_ST.get('colori')))
    if getattr(mon, '_c391_firma', None) == firma:
        return
    mon._c391_firma = firma
    for t in list(getattr(mon, '_c391_tags', []) or []):
        try:
            tw.tag_delete(t)
        except Exception:
            pass
    mon._c391_tags = []
    iv = _intervalli(mon)
    mon._c391_iv = iv
    for i, (a, z, c) in enumerate(iv):
        t = '_c391_%d' % i
        tw.tag_configure(t, foreground=c)
        tw.tag_add(t, '1.0+%dc' % a, '1.0+%dc' % z)
        mon._c391_tags.append(t)
    testo = tw.get('1.0', 'end-1c')
    if iv:
        for t in mon._c391_tags:
            try:
                tw.tag_raise(t)                         # sopra 'normal' e sopra le righe dei cantanti (292)
            except Exception:
                pass
        try:
            tw.tag_raise('highlighted')                 # cantata: colore del cantato come le altre
        except Exception:
            pass
        for t in tw.tag_names():
            if t.startswith('_t292_'):                  # i nomi dei cantanti restano del loro colore (292)
                try:
                    tw.tag_raise(t)
                except Exception:
                    pass
        for t, (a, z, c) in zip(mon._c391_tags, iv):    # un TAG colorato da te: sempre del tuo colore, anche cantato
            if _e_tag(testo[a:z]):
                try:
                    tw.tag_raise(t)
                except Exception:
                    pass
    _tag_dei_cantanti(mon, tw, testo)


def _e_tag(t):
    """Un tag di qualsiasi tipo: [RIT] (CORO) {PARLATO} <INSIEME>..."""
    t = str(t or '').strip()
    return len(t) >= 2 and (t[0], t[-1]) in (('[', ']'), ('(', ')'), ('{', '}'), ('<', '>'))


def _tag_dei_cantanti(mon, tw, testo):
    """[tag] colorato nell'editor: il suo colore prende il posto di quello automatico della 292, per il tag e per le
    righe del suo cantante, su tutti i disegnatori (la 292 legge i colori da mon._t292_col)."""
    import re
    tuoi = {}
    for ms, t, c in _ST.get('colori') or []:
        tt = str(t).strip()
        if _e_tag(tt) and tt[0] == '[':                 # quelli tra [ ] li colora anche la 292
            tuoi[tt.upper()] = c
    col = getattr(mon, '_t292_col', None)
    if not tuoi or not isinstance(col, dict):
        return
    for nome in list(col):
        if nome in tuoi:
            col[nome] = tuoi[nome]
    for i, nome in enumerate(col):
        if nome in tuoi:
            try:
                tw.tag_configure('_t292_%d' % i, foreground=tuoi[nome])
            except Exception:
                pass
    for j, m in enumerate(re.finditer(r'\[[^\]\n]{1,40}\]', testo)):
        c = tuoi.get(m.group(0).upper())
        if c:
            try:
                tw.tag_configure('_t292s_%d' % j, foreground=c)
            except Exception:
                pass


def _pezzi(iv, a0, s, fill):
    """s comincia al carattere a0: lo spezza nei tratti di colore diverso."""
    out, i = [], 0
    while i < len(s):
        p = a0 + i
        c = next((c for a, z, c in iv if a <= p < z), None)
        j = i + 1
        while j < len(s) and next((c2 for a, z, c2 in iv if a <= a0 + j < z), None) == c:
            j += 1
        out.append((s[i:j], c or fill))
        i = j
    return out


def _aggancia_monitor():
    import moduli.monitor as MM
    C = MM.KaraokeMonitor
    if getattr(C, '_c391_ver', None) == _VER:
        return True
    upd0 = C.__dict__.get('_o391_upd') or C._update_display
    C._o391_upd = upd0

    def _update_display(self, *a, **k):
        r = upd0(self, *a, **k)
        try:
            _colora_tk(self)
        except Exception as e:
            _log('tk: %s' % e)
        return r
    C._update_display = _update_display

    load0 = C.__dict__.get('_o391_load') or C.load_text
    C._o391_load = load0

    def load_text(self, *a, **k):
        r = load0(self, *a, **k)
        try:
            self._c391_firma = None
            _colora_tk(self)
        except Exception as e:
            _log('load: %s' % e)
        return r
    C.load_text = load_text

    if hasattr(C, '_bg_draw_lyrics') and hasattr(C, '_bg_text'):
        bgd0 = C.__dict__.get('_o391_bgd') or C._bg_draw_lyrics
        bgt0 = C.__dict__.get('_o391_bgt') or C._bg_text
        C._o391_bgd, C._o391_bgt = bgd0, bgt0

        def _bg_draw_lyrics(self, *a, **k):
            self._c391_righe = {}
            try:
                iv = getattr(self, '_c391_iv', None)
                if iv:
                    tw = self.text_widget
                    th = max(1, tw.winfo_height())
                    first = int(float(tw.index('@0,0')))
                    last = int(float(tw.index('@0,%d' % (th - 1))))
                    for L in range(first, last + 1):
                        di = tw.dlineinfo('%d.0' % L)
                        if di:
                            self._c391_righe[di[1]] = (len(tw.get('1.0', '%d.0' % L)), tw.get('%d.0' % L, '%d.end' % L))
                    self._c391_todo = (tw.tag_cget('normal', 'foreground') or getattr(self, 'text_color_normal', '#FFFFFF')).lower()
            except Exception:
                self._c391_righe = {}
            return bgd0(self, *a, **k)

        def _bg_text(self, c, x, y, s, fnt, fill):
            try:
                riga = (getattr(self, '_c391_righe', None) or {}).get(y)
                iv = getattr(self, '_c391_iv', None)
                if riga and iv and str(fill).lower() == getattr(self, '_c391_todo', '') and riga[1].endswith(s):
                    a0 = riga[0] + len(riga[1]) - len(s)
                    pezzi = _pezzi(iv, a0, s, fill)
                    if len(pezzi) > 1 or pezzi[0][1] != fill:
                        xx = x
                        for p, col in pezzi:
                            bgt0(self, c, xx, y, p, fnt, col)
                            xx += fnt.measure(p)
                        return None
            except Exception as e:
                _log('sfondo: %s' % e)
            return bgt0(self, c, x, y, s, fnt, fill)
        C._bg_draw_lyrics, C._bg_text = _bg_draw_lyrics, _bg_text

    C._c391_ver = _VER
    return True


def _aggancia_sistema():
    """A ogni brano caricato si leggono i colori dal suo MP3."""
    import moduli.system as ms
    S = ms.KaraokeMonitorSystem
    if getattr(S, '_c391_ver', None) == _VER:
        return True
    load0 = S.__dict__.get('_o391_load') or S.load_file
    S._o391_load = load0

    def load_file(self, *a, **k):
        try:
            a2 = list(a)
            path = a2[0] if a2 else k.get('file_path')
            if path and not getattr(self, '_bu_carica_sottofondo', False) and not k.get('solo_audio'):
                p = str(path)
                _ST['colori'] = leggi_colori(p) if p.lower().endswith('.mp3') else []
                _ST['file'] = p
                if _ST['colori']:
                    _log('%d sillabe colorate in %s' % (len(_ST['colori']), p))
        except Exception as e:
            _log('brano: %s' % e)
        return load0(self, *a, **k)
    S.load_file = load_file
    S._c391_ver = _VER
    return True


def apply():
    if not _titolare() or _spenta():
        return False
    ok = True
    for f in (_aggancia_editor, _aggancia_maschera, _aggancia_monitor, _aggancia_sistema):
        try:
            ok = f() and ok
        except Exception as e:
            ok = False
            _log('%s: %s' % (f.__name__, e))
    _log('colore delle parole attivo (v%d)' % _VER)
    return ok
