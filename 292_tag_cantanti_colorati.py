# 292 - Tag dei cantanti colorati ([NOEMI], [FIORELLA MANNOIA], [INSIEME]...)

_VER = 2
A_CALDO = True

# [02-12-2026] Utente: "si possono mettere i tag colorati in automatico diversi ovviamente dal giallo e bianco e diversi
# tra loro?" + "giusto, non e' il brano ma KaraDom" + "ci vogliono colori a contrasto, ok proviamo, al limite torniamo
# indietro" + "mettila a me e basta, tutti i miei pc".
# KaraDom scriveva i tag come parole qualsiasi (bianco, poi colore del cantato). Ora ogni tag tra parentesi quadre prende
# un COLORE SUO, lo stesso per tutta la canzone, diverso per ogni cantante e per INSIEME:
#  - tavolozza viva a contrasto (ciano, fucsia, lime, arancio, lavanda, turchese), SALTATI i colori troppo vicini al
#    colore normale e al colore del cantato scelti nelle opzioni del monitor (bianco / giallo / rosso...)
#  - sopra l'immagine di sfondo: stesso bordino nero del testo (si legge anche su sfondi chiari)
#  - tre disegnatori: Text di Tk (monitor principale e pubblico), canvas sopra lo sfondo, KaraDom Engine (pubblico)
# v2 [02-12] utente: "hai colorato solo i tag, non avevi detto che avresti colorato anche le parole collegate" ->
# le righe di ogni cantante (dal suo tag al tag dopo), finche' NON cantate, hanno il colore del suo tag al posto del
# bianco; cantate prendono il colore del cantato come sempre (si vede dove si e'). Il tag resta sempre del suo colore.
# Solo i PC del titolare. Spegnibile: patch_292=0.

import bisect
import re

_TAG = re.compile(r'\[[^\]\n]{1,40}\]')
_TAVOLOZZA = ['#00E5FF', '#FF4FD8', '#7CFF4F', '#FFA726', '#B39DFF', '#1DE9B6', '#FF6E6E', '#4FC3F7']


def _cfg(k, d):
    try:
        from moduli.database import Database
        return str(Database.get_config(k, d)).strip()
    except Exception:
        return d


def _spenta():
    return _cfg('patch_292', '1') in ('0', 'no', 'off')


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


def _titolare():
    return _titolare_licenza() or _versione_5312()


def _titolare_licenza():
    # patch solo per i PC del titolare (licenza Domenico Lembo)
    try:
        from moduli.licensing import load_license
        d = load_license() or {}
        return (str(d.get('nome', '')).strip().lower(),
                str(d.get('cognome', '')).strip().lower()) == ('domenico', 'lembo')
    except Exception:
        return False


def _rgb(c):
    c = str(c or '').strip()
    if c.startswith('#') and len(c) == 7:
        try:
            return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))
        except Exception:
            pass
    return None


def _vicino(a, b):
    a, b = _rgb(a), _rgb(b)
    if not a or not b:
        return False
    return sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5 < 140


def _colori(mon, nomi):
    """{tag: colore}: un colore per tag, nell'ordine in cui compaiono, mai vicino ai colori del monitor."""
    evita = [getattr(mon, 'text_color_normal', '#FFFFFF'), getattr(mon, 'text_color_highlighted', '#FF0000')]
    buoni = [c for c in _TAVOLOZZA if not any(_vicino(c, e) for e in evita)] or list(_TAVOLOZZA)
    out = {}
    for n in nomi:
        if n not in out:
            out[n] = buoni[len(out) % len(buoni)]
    return out


def _mappa(mon, testo):
    """Calcola (una volta per testo) i tag presenti e i loro colori; li tiene sul monitor."""
    firma = (len(testo), hash(testo))
    if getattr(mon, '_t292_firma', None) == firma:
        return mon._t292_col
    nomi = [m.group(0).upper() for m in _TAG.finditer(testo)]
    mon._t292_col = _colori(mon, nomi)
    mon._t292_firma = firma
    return mon._t292_col


def _sezioni(mon, testo):
    """[(inizio in caratteri, colore)] dei tag in ordine: ogni riga prende il colore dell'ultimo tag prima di lei."""
    col = _mappa(mon, testo)
    return [(m.start(), col.get(m.group(0).upper())) for m in _TAG.finditer(testo)]


def _col_sezione(sez, pos):
    if not sez:
        return None
    i = bisect.bisect_right([a for a, _ in sez], pos) - 1
    return sez[i][1] if i >= 0 else None


def _colora_tk(mon):
    """Text di Tk: un tag per cantante sopra 'highlighted'/'normal' (resta colorato prima e dopo il cantato)."""
    tw = getattr(mon, 'text_widget', None)
    if tw is None:
        return
    testo = tw.get('1.0', 'end-1c')
    firma = (len(testo), hash(testo))
    if getattr(mon, '_t292_tk', None) == firma:
        return
    mon._t292_tk = firma
    col = _mappa(mon, testo)
    for t in list(getattr(mon, '_t292_tags', []) or []):
        try:
            tw.tag_delete(t)
        except Exception:
            pass
    mon._t292_tags = []
    for i, (nome, c) in enumerate(col.items()):
        t = '_t292_%d' % i
        tw.tag_configure(t, foreground=c)
        mon._t292_tags.append(t)
    idx = {nome: '_t292_%d' % i for i, nome in enumerate(col)}
    # v2 sezioni: dal tag al tag dopo, colore del cantante SOTTO 'highlighted' (le parole cantate restano del cantato)
    sez_tags = []
    ms = list(_TAG.finditer(testo))
    for j, m in enumerate(ms):
        c = col.get(m.group(0).upper())
        if not c:
            continue
        fine = ms[j + 1].start() if j + 1 < len(ms) else len(testo)
        t = '_t292s_%d' % j
        tw.tag_configure(t, foreground=c)
        tw.tag_add(t, '1.0+%dc' % m.end(), '1.0+%dc' % fine)
        sez_tags.append(t)
    mon._t292_tags += sez_tags
    for t in sez_tags:
        try:
            tw.tag_raise(t, 'normal')
        except Exception:
            pass
    try:
        tw.tag_raise('highlighted')
    except Exception:
        pass
    for m in ms:
        t = idx.get(m.group(0).upper())
        if t:
            tw.tag_add(t, '1.0+%dc' % m.start(), '1.0+%dc' % m.end())
    for t in [x for x in mon._t292_tags if x.startswith('_t292_')]:
        try:
            tw.tag_raise(t)
        except Exception:
            pass


def apply():
    if not _titolare():
        return False
    if _spenta():
        return False
    import moduli.monitor as MM
    C = MM.KaraokeMonitor
    if getattr(C, '_t292_ver', None) == _VER:
        return True

    # 1) Text di Tk: dopo ogni aggiornamento, se il testo e' cambiato si ricolorano i tag
    if not hasattr(C, '_o292_update_display'):
        C._o292_update_display = C._update_display
    o_upd = C._o292_update_display

    def _update_display(self, *a, **k):
        r = o_upd(self, *a, **k)
        try:
            _colora_tk(self)
        except Exception as e:
            print('[292] tk: %s' % e)
        return r
    C._update_display = _update_display

    # anche appena caricato il testo (prima del play i tag sono gia' colorati)
    if not hasattr(C, '_o292_load_text'):
        C._o292_load_text = C.load_text
    o_load = C._o292_load_text

    def load_text(self, *a, **k):
        r = o_load(self, *a, **k)
        try:
            self._t292_tk = None
            _colora_tk(self)
        except Exception as e:
            print('[292] load: %s' % e)
        return r
    C.load_text = load_text

    # 2) canvas sopra l'immagine di sfondo: il pezzo di riga che e' un tag (o un suo pezzo) col colore del tag
    if hasattr(C, '_bg_text'):
        if not hasattr(C, '_o292_bg_text'):
            C._o292_bg_text = C._bg_text
        o_bg = C._o292_bg_text

        def _bg_text(self, c, x, y, s, fnt, fill):
            try:
                col = getattr(self, '_t292_col', None) or {}
                ss = str(s or '').strip().upper()
                if col and ss and (ss.startswith('[') or ss.endswith(']')):
                    for nome, cc in col.items():
                        if ss in nome:
                            fill = cc
                            break
                    else:
                        raise KeyError
                elif str(fill).lower() == str(getattr(self, '_t292_todo', '')).lower():
                    cs = (getattr(self, '_t292_ymap', None) or {}).get(y)
                    if cs:
                        fill = cs          # v2: parole non ancora cantate col colore del loro cantante
            except Exception:
                pass
            return o_bg(self, c, x, y, s, fnt, fill)
        C._bg_text = _bg_text

    # 2b) v2: prima di ridisegnare il canvas, per ogni riga visibile (y di dlineinfo) il colore della sua sezione
    if hasattr(C, '_bg_draw_lyrics'):
        if not hasattr(C, '_o292_bg_draw'):
            C._o292_bg_draw = C._bg_draw_lyrics
        o_bgd = C._o292_bg_draw

        def _bg_draw_lyrics(self, *a, **k):
            try:
                tw = self.text_widget
                testo = tw.get('1.0', 'end-1c')
                sez = _sezioni(self, testo)
                ym = {}
                if sez:
                    th = max(1, tw.winfo_height())
                    first = int(float(tw.index('@0,0')))
                    last = int(float(tw.index('@0,%d' % (th - 1))))
                    for L in range(first, last + 1):
                        di = tw.dlineinfo('%d.0' % L)
                        if di:
                            c_ = _col_sezione(sez, len(tw.get('1.0', '%d.0' % L)))
                            if c_:
                                ym[di[1]] = c_
                self._t292_ymap = ym
                self._t292_todo = tw.tag_cget('normal', 'foreground') or getattr(self, 'text_color_normal', '#FFFFFF')
            except Exception:
                self._t292_ymap = {}
            return o_bgd(self, *a, **k)
        C._bg_draw_lyrics = _bg_draw_lyrics

    # 3) KaraDom Engine (monitor pubblico): righe con un tag disegnate a pezzi di colore
    try:
        import moduli.testo_motore as TM
        L = TM.Lavagna
        if not hasattr(L, '_o292_riga'):
            L._o292_riga = L._riga
        o_riga = L._o292_riga

        def _riga(self, ren, M, i, k):
            try:
                r = M.righe[i]
                testo_tk = self.mon.text_widget.get('1.0', 'end-1c')
                col = _mappa(self.mon, testo_tk)
                cs = _col_sezione(_sezioni(self.mon, testo_tk), r.get('c0', 0))
                if not _TAG.search(r['t'] or '') and not cs:
                    return o_riga(self, ren, M, i, k)
                return _riga_colorata(self, ren, M, i, k, col, cs)
            except Exception as e:
                print('[292] motore: %s' % e)
                return o_riga(self, ren, M, i, k)
        L._riga = _riga
    except Exception as e:
        print('[292] motore non agganciato: %s' % e)

    C._t292_ver = _VER
    print('[292] tag dei cantanti colorati attivi')
    return True


def _riga_colorata(self, ren, M, i, k, col, cs=None):
    """Come Lavagna._riga, ma i pezzi tra [ ] col colore del loro tag (nella riga normale e in quella cantata)."""
    import math
    import moduli.testo_motore as TM
    r = M.righe[i]
    px = max(6, int(round(r['px'] * k)))
    chiave = (id(M), i, px)
    c = self.tex.get(chiave)
    if c is not None:
        return c
    from PIL import Image, ImageDraw
    f = self._font(px)
    testo = r['t']
    bordo = max(1, int(round(k))) if M.contorno else 0
    L = int(math.ceil(f.getlength(testo))) + 2 + 2 * bordo
    asc, disc = f.getmetrics()
    Hh = asc + disc + 2 + 2 * bordo
    out = {'w': L, 'h': Hh, 'asc': asc, 'b': bordo, 'x': {}}
    pezzi = []
    p = 0
    for m in _TAG.finditer(testo):
        if m.start() > p:
            pezzi.append((p, testo[p:m.start()], None))
        pezzi.append((m.start(), m.group(0), col.get(m.group(0).upper())))
        p = m.end()
    if p < len(testo):
        pezzi.append((p, testo[p:], None))
    for nome, base in (('tn', TM._rgb(cs or M.col_n)), ('th', TM._rgb(M.col_h))):
        im = Image.new('RGBA', (L, Hh), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        if bordo:
            for dx, dy in ((-bordo, 0), (bordo, 0), (0, -bordo), (0, bordo)):
                d.text((1 + bordo + dx, 1 + bordo + dy), testo, font=f, fill=(0, 0, 0, 255))
        for a, s, cc in pezzi:
            x0 = 1 + bordo + f.getlength(testo[:a])
            fill = (TM._rgb(cc) if cc else base) + (255,)
            d.text((x0, 1 + bordo), s, font=f, fill=fill)
        out[nome] = self._texture(ren, chiave, im)
    out['f'] = f
    if len(self.tex) > 200:
        for kk in list(self.tex)[:100]:
            v = self.tex.pop(kk)
            for t in (v.get('tn'), v.get('th')):
                if t:
                    self.E._sdl.lib.SDL_DestroyTexture(t)
    self.tex[chiave] = out
    return out
