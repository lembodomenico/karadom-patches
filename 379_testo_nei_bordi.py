# 379 - testo nei bordi

A_CALDO = True
_VER = 1
_FONTI = {}


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_379', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _chi_si():
    try:
        from moduli.licensing import load_license
        d = load_license() or {}
        return (str(d.get('nome', '')).strip().lower(),
                str(d.get('cognome', '')).strip().lower()) in (('domenico', 'lembo'), ('marco', 'corradini'))
    except Exception:
        return False


def _versione_5312():
    return _versione_vera() and _chi_si()


def _versione_vera():
    for dove, come in (('moduli.versione', 'APP_VERSION'), ('moduli.ui', 'APP_VERSION'), ('moduli.updater', 'CURRENT_VERSION')):
        try:
            v = str(getattr(__import__(dove, fromlist=[come]), come) or '')
            if v:
                return tuple(int(x) for x in v.strip().split('.')[:3] if x.isdigit()) >= (5, 3, 12)
        except Exception:
            continue
    return False


def _spezza(sillabe, largo, misura):
    """Le righe ancora troppo larghe vanno a capo allo spazio piu' vicino al centro, dovunque stia lo spazio."""
    testo = ''.join(s[0] for s in sillabe)
    car, da = list(testo), 0

    def riga(a, b):
        t = testo[a:b]
        if len(t.strip()) < 2 or misura(t.strip()) <= largo:
            return
        pieni = [i for i in range(a + 1, b - 1) if testo[i] == ' ' and testo[a:i].strip() and testo[i:b].strip()]
        if not pieni:
            return
        i = min(pieni, key=lambda q: abs(q - (a + b) / 2.0))
        car[i] = '\n'
        riga(a, i)
        riga(i + 1, b)
    for r in testo.split('\n'):
        riga(da, da + len(r))
        da += len(r) + 1
    nuovo = ''.join(car)
    if nuovo == testo:
        return sillabe
    fuori, p = [], 0
    for s in sillabe:
        n = len(s[0])
        fuori.append((nuovo[p:p + n], s[1]))
        p += n
    return fuori


def _monitor(M):
    C = M.KaraokeMonitor

    def originale(nome):
        k = '_o379_' + nome
        if k not in C.__dict__:
            setattr(C, k, getattr(C, nome))
        return C.__dict__[k]
    o_riwrap = originale('_rewrap_syllables')

    def _rewrap_syllables(self, syllables):
        r = o_riwrap(self, syllables)
        try:
            import tkinter.font as tkFont
            w = self.center_container.winfo_width()
            if w > 200:
                f = tkFont.Font(root=self, family=self.font_family, size=self.font_size, weight='bold')
                return _spezza(r, w - self.text_padx * 2 - 20, f.measure)
        except Exception as e:
            print('[379] a capo: %s' % e)
        return r

    def rifai(o):
        def nuovo(self, *a, **k):
            prima = getattr(self, 'full_text', None)
            r = o(self, *a, **k)
            try:
                if getattr(self, '_is_cleared', False) or not getattr(self, '_original_syllables', None):
                    return r
                if self.full_text == prima:
                    self._apply_line_shrink()       # stesse righe ma carattere diverso: i lati si ricontrollano
                self._bg_last_key = None
                if getattr(self, '_bg_active', False) and self.syllables_data:
                    self._bg_draw_lyrics(getattr(self, 'current_time_ms', 0))
            except Exception as e:
                print('[379] lati: %s' % e)
            return r
        return nuovo
    C._deferred_rewrap = rifai(originale('_deferred_rewrap'))
    C._do_rewrap = rifai(originale('_do_rewrap'))
    C._rewrap_syllables = _rewrap_syllables


def _sopra_il_video(KE, S):
    import threading
    A = KE._AssKaraoke

    def originale(K, nome):
        k = '_o379_' + nome
        if k not in K.__dict__:
            setattr(K, k, getattr(K, nome))
        return K.__dict__[k]
    o_ass, o_leggi, o_disegna = originale(S, '_testo_ass'), originale(A, '_leggi'), originale(A, 'disegna')

    def _testo_ass(self, sillabe, righe=False, n_righe=5, larg=1280, alt=720):
        t = o_ass(self, sillabe, righe=righe, n_righe=n_righe, larg=larg, alt=alt)
        n = max(_FONTI, default=0) + 1
        _FONTI[n] = (self, list(sillabe), righe, n_righe)
        for k in sorted(_FONTI)[:-12]:
            _FONTI.pop(k, None)
        return t + '; kd379 %d\n' % n

    def _leggi(self, testo):
        o_leggi(self, testo)
        fine = testo.rstrip().rsplit('\n', 1)[-1]
        if fine.startswith('; kd379 '):
            self._fonte379 = _FONTI.get(int(fine[8:]))
        # una riga di lettere larghe puo' superare il conto fatto a numero di lettere
        visti = {}
        for ev in self.eventi:
            if ev.get('velo') is not None or not ev.get('testo'):
                continue
            st = self.stili.get(ev['stile'], {})
            fs = ev['fs'] or st.get('fs', 40)
            k = (ev['testo'], fs)
            if k not in visti:
                w = self._font_di(fs).getlength(ev['testo']) + 2 * st.get('bordo', 2)
                visti[k] = fs if w <= self.resx * 0.97 else max(8, int(fs * self.resx * 0.97 / w))
            ev['fs'] = visti[k]

    def prepara(self, w, h):
        try:
            chi, sillabe, righe, n = self._fonte379
            b = A.__new__(A)
            b.ok, b.eventi, b.stili, b.resx, b.resy, b.cache = False, [], {}, w, h, {}
            b._font, b._fonts = self._font, {}
            b._leggi(o_ass(chi, sillabe, righe=righe, n_righe=n, larg=w, alt=h))
            self._pagina379 = (w, h, b)
        except Exception as e:
            print('[379] pagina: %s' % e)
            self._fonte379 = None
        finally:
            self._lavora379 = False

    def disegna(self, ren, t_ms, dst):
        p = getattr(self, '_pagina379', None)
        if p is not None:
            self._pagina379 = None
            if p[2].eventi:
                self.resx, self.resy, self.stili, self.eventi = p[2].resx, p[2].resy, p[2].stili, p[2].eventi
        if dst.w < 40 or dst.h < 40 or abs(dst.w * self.resy / float(dst.h * self.resx) - 1) <= 0.02:
            return o_disegna(self, ren, t_ms, dst)
        # la misura e' cambiata: si reimpagina in sottofondo, intanto la pagina vecchia resta intera nei bordi
        if getattr(self, '_fonte379', None) and not getattr(self, '_lavora379', False) and dst.w >= 320 and dst.h >= 200:
            self._lavora379 = True
            threading.Thread(target=prepara, args=(self, dst.w, dst.h), name='pagina379', daemon=True).start()
        k = min(dst.w / float(self.resx), dst.h / float(self.resy))
        w, h = int(self.resx * k), int(self.resy * k)
        return o_disegna(self, ren, t_ms, KE._Rect(dst.x + (dst.w - w) // 2, dst.y + (dst.h - h) // 2, w, h))
    S._testo_ass = _testo_ass
    A._leggi, A.disegna = _leggi, disegna


def apply():
    if _spenta() or not _versione_5312():
        return False
    import moduli.monitor as M
    import moduli.karadom_engine as KE
    import moduli.system as SY
    C = M.KaraokeMonitor
    if getattr(C, '_ver379', None) == _VER:
        return True
    _monitor(M)
    _sopra_il_video(KE, SY.KaraokeMonitorSystem)
    C._ver379 = _VER
    print('[379] testo nei bordi')
    return True


def revert():
    pass


try:
    apply()
except Exception as _e:
    print('patch 379: %s' % _e)
