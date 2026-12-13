# 328 - playlist/cartelle gigantesche: la finestra non si ferma piu'

import os
import sys
import threading

_VER = 3
A_CALDO = True


_PRIMI = 300
_BLOCCO = 400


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


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_328', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _testo_brano(brano):
    if brano.get('brano_completo'):
        return brano['brano_completo']
    artista = brano.get('artista', '') or ''
    titolo = brano.get('titolo', '') or ''
    if artista and titolo:
        return '%s - %s' % (artista, titolo)
    return titolo or artista


def _mostra_brani_playlist(self, brani, playlist_nome):
    from moduli.i18n import _
    self._show_playlist_container()
    gen = getattr(self, '_v328_gen', 0) + 1
    self._v328_gen = gen
    self._pl_tree.delete(*self._pl_tree.get_children())
    self._pl_btn_canvas.delete('all')
    self._pl_data.clear()
    self._pl_rows.clear()
    self._pl_all_iids.clear()
    self._pl_btn_items.clear()
    if not brani:
        self._pl_tree.insert('', 'end', values=(_('Nessun brano in questa playlist'), '', ''))
        return
    h = self._pl_row_h
    brani = list(brani)
    tot = len(brani)

    def _metti(da, a):
        for idx in range(da, a):
            brano = brani[idx]
            disp = _testo_brano(brano)
            if not disp:
                continue
            ton = brano.get('tonalita', '0') or '0'
            ext = (brano.get('ext', '') or '').upper()
            iid = self._pl_tree.insert('', 'end', values=(disp.upper(), ton, ext))
            self._pl_data[iid] = {'path': brano.get('path', '') or '', 'display': disp,
                                  'brano_id': brano.get('id'), 'tonalita': ton, 'idx': idx,
                                  'row': len(self._pl_data)}
            sk = disp.lower()
            self._pl_rows.append({'iid': iid, 'search_key': sk,
                                  'search_words': sk.replace(' - ', ' ').split(), 'visible': True})
            self._pl_all_iids.append(iid)
        try:
            self._pl_btn_canvas.config(scrollregion=(0, 0, self._S(60), len(self._pl_data) * h))
        except Exception:
            pass

    def _calibra():
        try:
            ch = self._pl_tree.get_children()
            if ch:
                bb = self._pl_tree.bbox(ch[0])
                if bb and bb[1] > 0:
                    self._pl_btn_header.config(height=bb[1])
            self._pl_redraw_buttons()
        except Exception:
            pass

    def _resto(da):
        if getattr(self, '_v328_gen', 0) != gen:
            return
        a = min(tot, da + _BLOCCO)
        try:
            _metti(da, a)
        except Exception as e:
            print('[328] blocco:', e)
            return
        if a < tot:
            self.parent.after(1, lambda: _resto(a))
        else:
            print("[328] Playlist '%s': %d brani" % (playlist_nome, len(self._pl_data)))

    _metti(0, min(tot, _PRIMI))
    self.parent.after(50, _calibra)
    if tot > _PRIMI:
        self.parent.after(1, lambda: _resto(_PRIMI))
    else:
        print("[328] Playlist '%s': %d brani" % (playlist_nome, len(self._pl_data)))
    try:
        self._pl_snap_load_all()
    except Exception:
        pass


def _dall_indice(path, ext_ok):
    """Indice della 291 (MFT come Everything): C:\\KARAOKE in 1-2 s invece di ~14 s di os.walk.
    v3 della 291 (tutti i file, pc3.db): sys.kd_indice291.elenco_cartella. Prima: pc.db w_<disco>.
    None = non c'e', si legge il disco."""
    ind = getattr(sys, 'kd_indice291', None)
    if ind is not None and hasattr(ind, 'elenco_cartella'):
        l = ind.elenco_cartella(path, ext_ok)
        if l:
            out = []
            for fp in l:
                f = os.path.basename(fp)
                e = os.path.splitext(f)[1].lower()
                out.append({'path': fp, 'ext': e[1:].upper(), 'brano_completo': os.path.splitext(f)[0],
                            'tonalita': '0'})
            return out
    import sqlite3
    db = os.path.join(os.environ.get('LOCALAPPDATA') or os.path.expanduser('~'), 'KaraDom', 'elenchi', 'pc.db')
    p = os.path.normpath(str(path))
    if not os.path.isfile(db) or len(p) < 2 or p[1] != ':':
        return None
    pre = p.rstrip('\\/') + os.sep
    tb = 'w_' + p[0].upper()
    c = sqlite3.connect('file:%s?mode=ro' % db.replace('\\', '/'), uri=True, timeout=5, check_same_thread=False)
    try:
        if not c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (tb,)).fetchone():
            return None
        righe = c.execute('SELECT path FROM %s WHERE path>=? AND path<? ORDER BY path' % tb,
                          (pre, pre + '\uffff')).fetchall()
    finally:
        c.close()
    out = []
    for (fp,) in righe:
        f = os.path.basename(fp)
        e = os.path.splitext(f)[1].lower()
        if e in ext_ok:
            out.append({'path': fp, 'ext': e[1:].upper(), 'brano_completo': os.path.splitext(f)[0],
                        'tonalita': '0'})
    return out or None


def _leggi_cartella(path):
    from moduli import riporto_141 as R
    ext_ok = getattr(R, '_PL_EXT', set())
    try:
        t = __import__('time').perf_counter()
        da = _dall_indice(path, ext_ok)
        if da is not None:
            print('[328] %s: %d brani dall indice in %.2f s' % (path, len(da), __import__('time').perf_counter() - t))
            return da
    except Exception as e:
        print('[328] indice:', e)
    out = []
    for r, d, files in os.walk(path):
        for f in sorted(files):
            e = os.path.splitext(f)[1].lower()
            if e in ext_ok:
                out.append({'path': os.path.join(r, f), 'ext': e[1:].upper(),
                            'brano_completo': os.path.splitext(f)[0], 'tonalita': '0'})
    return out


def _pl_on_select(self, event=None):
    try:
        tv = self.playlist_listbox
        sel = tv.selection()
        if not sel:
            return
        iid = sel[0]
        if iid.isdigit():
            self._v328_cart = getattr(self, '_v328_cart', 0) + 1
            self.on_playlist_select(None)
            return
        v = tv.item(iid)['values']
        p = str(v[0]) if v else ''
        if not p or not os.path.isdir(p):
            return
        n = getattr(self, '_v328_cart', 0) + 1
        self._v328_cart = n
        nome = os.path.basename(p)
        try:
            from moduli.i18n import _
            self._show_playlist_container()
            self._v328_gen = getattr(self, '_v328_gen', 0) + 1
            self._pl_tree.delete(*self._pl_tree.get_children())
            self._pl_btn_canvas.delete('all')
            self._pl_data.clear()
            self._pl_rows.clear()
            self._pl_all_iids.clear()
            self._pl_tree.insert('', 'end', values=(_('Caricamento...'), '', ''))
        except Exception:
            pass
        esito = {}

        def _filo():
            try:
                esito['brani'] = _leggi_cartella(p)
            except Exception as e:
                esito['errore'] = e
                esito['brani'] = []

        threading.Thread(target=_filo, daemon=True, name='328-cartella').start()

        def _aspetta():
            if getattr(self, '_v328_cart', 0) != n:
                return
            if 'brani' not in esito:
                self.parent.after(60, _aspetta)
                return
            if 'errore' in esito:
                print('[328] lista:', esito['errore'])
            self._pl_mostra_con_ui(esito['brani'], nome)

        self.parent.after(30, _aspetta)
    except Exception as e:
        print('[328] select:', e)


def _k(p):
    p = os.path.normcase(os.path.normpath(str(p or '')))
    return p.rstrip('\\/') if len(p) > 3 else p


def _dentro(figlio, padre):
    if figlio == padre:
        return True
    if not padre.endswith(os.sep):
        padre += os.sep
    return figlio.startswith(padre)


def _pl_cartella_madre(self, idx):
    """Come la 141, ma MAI un disco intero (KARADOM 12-12: 3 brani in cartelle diverse di C: -> C:\\ ->
    sotto la playlist tutte le cartelle del disco, clic su C:\\KARAOKE = 340.236 brani). Al posto del disco:
    il preferito che contiene piu' brani della playlist (come la 320); se nessuno, niente sottocartelle."""
    madre = _orig_madre(self, idx)
    if not madre:
        return madre
    if os.path.dirname(_k(madre)) != _k(madre):
        return madre
    try:
        from moduli.database import Database
        pl = self.playlist_data_filtered[idx]
        if pl.get('tipo') == 'standalone':
            brani = Database.get_playlist_standalone_brani(pl['id'])
        else:
            brani = self._leggi_f10list(pl.get('path', ''))
        prefs = [(p.get('path'), _k(p.get('path'))) for p in (Database.get_preferiti() or []) if p.get('path')]
        prefs = [(v, kp) for v, kp in prefs if os.path.dirname(kp) != kp]
        conta = {}
        for b in (brani or []):
            kb = _k(b.get('path', '') if isinstance(b, dict) else '')
            for vero, kp in prefs:
                if kb and _dentro(kb, kp):
                    conta[vero] = conta.get(vero, 0) + 1
                    break
        if conta:
            scelta = max(conta.items(), key=lambda x: x[1])[0]
            if os.path.isdir(scelta):
                print('[328] playlist: niente %s, albero da %s' % (madre, scelta))
                return scelta
    except Exception as e:
        print('[328] madre:', e)
    print('[328] playlist: niente %s, nessuna sottocartella' % madre)
    return None


_orig_madre = None


def _pl_redraw_buttons(self):
    """Bottoni ≡ + ✕ SOLO per le righe visibili (la 141 chiedeva bbox di ogni riga: con 340.000 righe ferma)."""
    if not hasattr(self, '_pl_btn_canvas'):
        return
    cv = self._pl_btn_canvas
    tr = self._pl_tree
    cv.delete('all')
    bw = self._S(28)
    _px0, _px1, _px2 = self._S(2), self._S(32), self._S(62)
    try:
        y_offset = tr.winfo_rooty() - cv.winfo_rooty()
    except Exception:
        y_offset = 0
    try:
        iid = tr.identify_row(self._S(30))
        if not iid:
            ch = tr.get_children()
            iid = ch[0] if ch else ''
        while iid and tr.parent(iid):
            iid = tr.parent(iid)
    except Exception:
        iid = ''
    giri = 0
    visto = False
    while iid and giri < 400:
        giri += 1
        try:
            bbox = tr.bbox(iid)
        except Exception:
            bbox = None
        if not bbox:
            if visto:
                break
        elif self._pl_data.get(iid):
            visto = True
            y_top = bbox[1] + y_offset
            row_h = bbox[3]
            y_mid = y_top + row_h // 2
            for px, col, txt, tag, fs, fg in (
                    (_px0, '#333333', '≡', 'btn_drag_%s', 12, '#888888'),
                    (_px1, '#0078D7', '+', 'btn_add_%s', 12, 'white'),
                    (_px2, '#dc3545', '✕', 'btn_del_%s', 11, 'white')):
                cv.create_rectangle(px, y_top, px + bw, y_top + row_h, fill=col, outline='',
                                    tags=(tag % iid, 'btn'))
                cv.create_text(px + bw // 2, y_mid, text=txt, fill=fg,
                               font=self._F('Segoe UI', fs, 'bold'), tags=(tag % iid, 'btn'))
        try:
            iid = tr.next(iid)
        except Exception:
            break
    try:
        canvas_h = cv.winfo_height()
        if canvas_h < 2:
            canvas_h = 500
        cv.config(scrollregion=(0, 0, self._S(95), canvas_h))
        cv.yview_moveto(0)
    except Exception:
        pass


def _rilega_aperte(C):
    """A caldo: la 141 ha gia' legato <<TreeviewSelect>> al metodo VECCHIO (bound method preso al bind):
    sulle librerie gia' aperte si rilega al nuovo."""
    import gc
    n = 0
    for o in gc.get_objects():
        try:
            if isinstance(o, C):
                tv = getattr(o, 'playlist_listbox', None)
                if tv is not None and hasattr(tv, 'selection'):
                    tv.bind('<<TreeviewSelect>>', o._pl_on_select)
                    n += 1
        except Exception:
            pass
    return n


def apply():
    if _spenta():
        return False
    if not _versione_5312():
        return True
    if getattr(sys, '_v328', None) == _VER:
        return True
    try:
        import moduli.libreria as lib
        C = getattr(lib, 'LibreriaSlider', None)
        if C is None:
            return False
        if not hasattr(C, '_v328_orig_mostra'):
            C._v328_orig_mostra = C._mostra_brani_playlist
            C._v328_orig_select = getattr(C, '_pl_on_select', None)
        global _orig_madre
        if hasattr(C, '_pl_cartella_madre'):
            if not hasattr(C, '_v328_orig_madre'):
                C._v328_orig_madre = C._pl_cartella_madre
                C._v328_orig_redraw = getattr(C, '_pl_redraw_buttons', None)
            _orig_madre = C._v328_orig_madre
            C._pl_cartella_madre = _pl_cartella_madre
            C._pl_redraw_buttons = _pl_redraw_buttons
        C._mostra_brani_playlist = _mostra_brani_playlist
        C._pl_on_select = _pl_on_select
        try:
            _rilega_aperte(C)
        except Exception as e:
            print('[328] rilega:', e)
        sys._v328 = _VER
        print('[328] playlist e cartelle giganti senza fermare la finestra')
        return True
    except Exception as e:
        print('[328] hook:', e)
        return False


def revert():
    try:
        import moduli.libreria as lib
        C = lib.LibreriaSlider
        if hasattr(C, '_v328_orig_mostra'):
            C._mostra_brani_playlist = C._v328_orig_mostra
            if C._v328_orig_select is not None:
                C._pl_on_select = C._v328_orig_select
        if hasattr(C, '_v328_orig_madre'):
            C._pl_cartella_madre = C._v328_orig_madre
            if C._v328_orig_redraw is not None:
                C._pl_redraw_buttons = C._v328_orig_redraw
        sys._v328 = None
        return True
    except Exception:
        return False
