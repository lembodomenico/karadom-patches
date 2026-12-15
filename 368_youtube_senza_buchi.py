# 368 - YouTube: scorta in memoria (niente audio a singhiozzo) e testo al volo piu' svelto

A_CALDO = True
_VER = 1

import os
import threading
import time


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_368', '1')) == '0'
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
    for dove, come in (('moduli.versione', 'APP_VERSION'), ('moduli.ui', 'APP_VERSION'),
                       ('moduli.updater', 'CURRENT_VERSION')):
        try:
            v = str(getattr(__import__(dove, fromlist=[come]), come) or '')
            if v:
                return tuple(int(x) for x in v.split('.')[:3]) >= (5, 3, 12)
        except Exception:
            continue
    return False


def _log(t):
    try:
        print('[368] %s' % t)
    except Exception:
        pass


# ---------------------------------------------------------------- la scorta
_PEZZO = 64 * 1024
_AVANTI = 64 * 1024 * 1024       # quanto si scarica oltre il punto che suona
_TENUTI = 160 * 1024 * 1024      # oltre, si butta quello gia' passato
_FILI = 3


class _Rete(object):
    """Il video di YouTube letto dalla memoria: piu' fili lo scaricano avanti a pezzi, chi suona non aspetta."""

    def __init__(self, url, fine):
        import http.client
        import re
        import urllib.parse
        import urllib.request
        self.fine = fine
        self.rq = {'User-Agent': 'Mozilla/5.0', 'Accept': '*/*', 'Accept-Encoding': 'identity'}
        r = urllib.request.urlopen(urllib.request.Request(
            url, headers=dict(self.rq, Range='bytes=0-%d' % (_PEZZO - 1))), timeout=12)
        try:
            m = re.match(r'bytes 0-\d+/(\d+)', r.headers.get('Content-Range') or '')
            tipo = (r.headers.get('Content-Type') or '').lower()
            if r.status != 206 or not m or 'mpegurl' in tipo or 'text/' in tipo:
                raise ValueError('niente pezzi (%s %s)' % (r.status, tipo))
            primo = r.read()
            self.url = r.geturl()
        finally:
            r.close()
        self.totale = int(m.group(1))
        if len(primo) != min(_PEZZO, self.totale):
            raise ValueError('primo pezzo a meta\'')
        self.http = http.client
        self.u = urllib.parse.urlsplit(self.url)
        self.pos = 0
        self.quanti = (self.totale + _PEZZO - 1) // _PEZZO
        self.pezzi = {0: primo}
        self.presi = set()
        self.cv = threading.Condition()
        self.guasto = None
        self.durata = 0.0
        self.fili = [threading.Thread(target=self._scarica, daemon=True, name='yt368-%d' % i)
                     for i in range(_FILI)]
        for f in self.fili:
            f.start()

    def _prossimo(self):
        qui = self.pos // _PEZZO
        for n in range(qui, min(self.quanti, qui + _AVANTI // _PEZZO)):
            if n not in self.pezzi and n not in self.presi:
                # vicino al punto che suona: pezzi piccoli, arrivano prima; lontano: otto per volta
                k = 1
                while n - qui > 16 and k < 8 and n + k < self.quanti and n + k not in self.pezzi \
                        and n + k not in self.presi:
                    k += 1
                return n, k
        return None

    def _scarica(self):
        con = None
        male = 0
        while not self.fine.is_set() and not self.guasto:
            with self.cv:
                n = self._prossimo()
                if n is None:
                    self.cv.wait(0.25)
                    continue
                n, k = n
                self.presi.update(range(n, n + k))
            d = None
            try:
                if con is None:
                    K = self.http.HTTPSConnection if self.u.scheme == 'https' else self.http.HTTPConnection
                    con = K(self.u.netloc, timeout=10)
                con.request('GET', (self.u.path or '/') + ('?' + self.u.query if self.u.query else ''),
                            headers=dict(self.rq, Range='bytes=%d-%d'
                                         % (n * _PEZZO, min(self.totale, (n + k) * _PEZZO) - 1)))
                r = con.getresponse()
                if r.status != 206:
                    raise IOError('risposta %s' % r.status)
                for q in range(n, n + k):
                    d = r.read(min(_PEZZO, self.totale - q * _PEZZO))
                    if len(d) != min(_PEZZO, self.totale - q * _PEZZO):
                        raise IOError('pezzo a meta\'')
                    self._arrivato(q, d)
                    if self.fine.is_set() or self.guasto:
                        break
                r.read(0)
                male = 0
                if not r.isclosed():
                    con.close()
                    con = None
            except Exception as e:
                d = None
                male += 1
                try:
                    con.close()
                except Exception:
                    pass
                con = None
                if male >= 12:
                    self.guasto = str(e)
            with self.cv:
                self.presi.difference_update(range(n, n + k))
                self.cv.notify_all()
            if d is None:
                self.fine.wait(min(3.0, 0.25 * male))
        try:
            con.close()
        except Exception:
            pass

    def _arrivato(self, n, d):
        with self.cv:
            self.pezzi[n] = d
            self.presi.discard(n)
            if len(self.pezzi) * _PEZZO > _TENUTI:
                qui = self.pos // _PEZZO
                for v in sorted(self.pezzi):
                    if 16 <= v < qui - 32:
                        del self.pezzi[v]
                        if len(self.pezzi) * _PEZZO <= _TENUTI:
                            break
            self.cv.notify_all()

    # quello che chiede chi legge il video
    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, a, da=0):
        with self.cv:
            p = a if da == 0 else (self.pos + a if da == 1 else self.totale + a)
            self.pos = max(0, min(self.totale, p))
            self.cv.notify_all()
            return self.pos

    def read(self, quanti=-1):
        if quanti is None or quanti < 0:
            quanti = self.totale - self.pos
        fuori = b''
        with self.cv:
            while quanti > 0 and self.pos < self.totale:
                n, i = divmod(self.pos, _PEZZO)
                d = self.pezzi.get(n)
                if d is None:
                    if fuori:
                        break
                    if self.fine.is_set():
                        raise IOError('chiuso')
                    if self.guasto:
                        raise IOError('la rete non risponde (%s)' % self.guasto)
                    self.cv.wait(0.2)
                    continue
                x = d[i:i + quanti]
                fuori += x
                quanti -= len(x)
                self.pos += len(x)
            self.cv.notify_all()
        return fuori

    def avanti(self):
        """Secondi di brano gia' scaricati oltre il punto letto."""
        with self.cv:
            n = self.pos // _PEZZO
            while n in self.pezzi:
                n += 1
            if n >= self.quanti:
                return 1e9
            return max(0, n * _PEZZO - self.pos) * self.durata / float(self.totale or 1)


_LOCALI = {}            # indirizzo del flusso -> lo stesso video gia' sul disco


def _motore(KE):
    R = KE._Riproduzione
    if '_o368_lavora' not in R.__dict__:
        R._o368_lavora = R._lavora
    vera = R._o368_lavora

    def _lavora(self):
        mrl = str(self.mrl or '')
        if not mrl.lower().startswith(('http://', 'https://')):
            return vera(self)
        import av
        rete = cont = None
        qui = _LOCALI.get(mrl)
        try:
            if qui and os.path.exists(qui):
                cont = av.open(qui)
                _log('lo stesso video e- gia- sul disco: suono quello (%s)' % os.path.basename(qui))
            elif '.m3u8' in mrl.lower():
                return vera(self)
            else:
                rete = _Rete(mrl, self.fine)
                cont = av.open(rete)
        except Exception as e:
            if self.fine.is_set():
                return
            _log('scorta non possibile (%s): leggo come prima' % str(e)[:90])
            if rete is not None:
                rete.guasto = 'lasciato'
            return vera(self)
        try:
            if rete is not None:
                rete.durata = float(cont.duration or 0) / 1e6
                threading.Thread(target=_aspetta_scorta, args=(KE, self, rete), daemon=True,
                                 name='yt368-scorta').start()
            self._leggi(cont)
        except Exception as e:
            if not self.fine.is_set():
                self.errore = str(e)
                KE._log('lettura: %s' % e)
                self.lp._cambia_stato(KE.State.Error)
        finally:
            if rete is not None:
                rete.guasto = rete.guasto or 'finito'
            try:
                cont.close()
            except Exception:
                pass
            self._chiudi_audio()
    R._lavora = _lavora
    R._ver368 = _VER


def _aspetta_scorta(KE, r, rete):
    """Se i dati non arrivano: UNA pausa sola finche' ce n'e' abbastanza, mai fermo-parti-fermo-parti."""
    fermo = False
    da = 0.0
    while not r.fine.is_set():
        time.sleep(0.015)
        try:
            c = r.canale
            lp = getattr(r.lp, '_v', r.lp)
            if not c or r.in_pausa or r.salto is not None or not r.primo_pronto.is_set() or lp._muto:
                if fermo and c and not r.in_pausa and r.primo_pronto.is_set():
                    r._riparti_orologio(r.base_media)
                    KE._bass.b.BASS_ChannelPlay(c, False)
                fermo = False
                continue
            if not fermo:
                if r.letto_tutto or r._in_coda_audio() > 0.12 or rete.avanti() > 1.0:
                    continue
                t = r.adesso()
                KE._bass.b.BASS_ChannelPause(c)
                with r.lock:
                    r.base_muro = None
                    r.base_media = t
                    r._k_ancora = None
                fermo, da = True, time.time()
                _log('la rete e- lenta: aspetto di avere una scorta (a %.1f s)' % t)
            elif r.letto_tutto or (rete.avanti() >= 3.0 and r._in_coda_audio() >= 0.35):
                fermo = False
                r._riparti_orologio(r.base_media)
                KE._bass.b.BASS_ChannelPlay(c, False)
                _log('scorta fatta in %.1f s, riparto' % (time.time() - da))
        except Exception:
            pass


# ---------------------------------------------------------------- KaraDom
def _di_chi(self, url):
    """Il codice del video di questo flusso (solo se sicuro), o ''."""
    try:
        from moduli import youtube_local as yl
        for vid, x in list(yl._url_pronti.items()):
            if x and x[0] == url:
                return vid
        k = self._voce_chiave(getattr(self, '_voce_brano_scelto', None))
        if str(k).startswith('yt:'):
            return k[3:]
    except Exception:
        pass
    return ''


def _sul_disco(url, vid):
    """Il video gia' scaricato, se dura quanto il flusso (cosi' non si scambia mai brano)."""
    import re
    try:
        from moduli import youtube_local as yl
        p = yl.file_in_cache(vid) if vid else None
        m = re.search(r'[?&]dur=([\d.]+)', url)
        if not p or not m:
            return None
        import av
        with av.open(p) as c:
            if c.streams.video and c.streams.audio and abs(c.duration / 1e6 - float(m.group(1))) < 0.7:
                return p
    except Exception:
        pass
    return None


def _karadom(C):
    def tieni(nome):
        if '_o368' + nome not in C.__dict__:
            setattr(C, '_o368' + nome, getattr(C, nome))
        return getattr(C, '_o368' + nome)

    o_load = tieni('load_file')

    def load_file(self, file_path, *a, **k):
        s = str(file_path or '')
        self._suona368 = ('', '')
        try:
            if 'googlevideo.com' in s:
                vid = _di_chi(self, s)
                self._suona368 = (s, 'yt:' + vid if vid else '')
                p = _sul_disco(s, vid)
                _LOCALI.clear()
                if p:
                    _LOCALI[s] = p
            elif s:
                self._suona368 = (s, self._voce_chiave(s))
        except Exception:
            pass
        return o_load(self, file_path, *a, **k)
    C.load_file = load_file

    o_estrai = tieni('_extract_video_audio')

    def _extract_video_audio(self, video_path, *a, **k):
        return o_estrai(self, _LOCALI.get(str(video_path), video_path), *a, **k)
    C._extract_video_audio = _extract_video_audio

    # titolo e canale: la strada corta (mezzo secondo) al posto di yt-dlp (da 10 a 90 s)
    if hasattr(C, '_testo_dati_youtube'):
        # la 262 ci aggiunge la licenza: si cambia quello che sta SOTTO di lei
        sotto = '_devoc262_o_yt' if hasattr(C, '_devoc262_o_yt') else '_testo_dati_youtube'

        def dati(self, chiave):
            vid = str(chiave)[3:] if str(chiave).startswith('yt:') else ''
            if not vid:
                return {}
            memo = self.__dict__.setdefault('_yt368', {})
            if vid not in memo:
                import json
                import urllib.request
                d = {'yt_artista': '', 'yt_brano': '', 'yt_canale': '', 'yt_titolo': ''}
                try:
                    with urllib.request.urlopen(urllib.request.Request(
                            'https://www.youtube.com/oembed?format=json&url=https://www.youtube.com/watch?v=' + vid,
                            headers={'User-Agent': 'Mozilla/5.0'}), timeout=5) as r:
                        j = json.loads(r.read().decode('utf-8'))
                    d['yt_titolo'] = str(j.get('title') or '')
                    d['yt_canale'] = str(j.get('author_name') or '')
                    memo[vid] = d
                except Exception:
                    try:
                        from moduli import youtube_local as yl
                        d['yt_titolo'] = yl.titolo_in_cache(vid) or ''
                    except Exception:
                        pass
                    return d
            return dict(memo[vid])
        setattr(C, sotto, dati)

    # il testo arrivato a brano partito si mette subito
    if hasattr(C, '_testo_tieni'):
        o_tieni = tieni('_testo_tieni')

        def _testo_tieni(self, chiave, esito, file_giu, da=''):
            r = o_tieni(self, chiave, esito, file_giu, da)
            try:
                if (self.__dict__.get('_testo_pronto') or {}).get(chiave, {}).get('sillabe'):
                    self.master.after(0, lambda: _testo_ora(self, chiave))
            except Exception:
                pass
            return r
        C._testo_tieni = _testo_tieni

    # il video (e il testo che ci sta sopra) resta attaccato all'audio che si sente
    if hasattr(C, '_audio_video_su_bass'):
        o_bass = tieni('_audio_video_su_bass')

        def _audio_video_su_bass(self, *a, **k):
            r = o_bass(self, *a, **k)
            if r:
                g = self._giro368 = self.__dict__.get('_giro368', 0) + 1
                try:
                    self.master.after(1500, lambda: _attaccato(self, g, 0))
                except Exception:
                    pass
            return r
        C._audio_video_su_bass = _audio_video_su_bass
    C._ver368 = _VER


def _testo_ora(self, chiave):
    """Il brano sta gia' suonando: il testo compare adesso, senza ricaricare niente."""
    try:
        cf, mia = self.__dict__.get('_suona368') or ('', '')
        if (not mia or mia != chiave or not getattr(self, 'is_playing', False) or not getattr(self, 'voce_giu', 0)
                or str(getattr(self, 'current_file', '')) != cf or not getattr(self.engine, 'is_video', False)
                or getattr(self, '_testo_ass_uri', None) or self._testo_modo() != 'sopra'):
            return
        scelto = getattr(self, '_voce_brano_scelto', None)
        try:
            if mia.startswith('yt:'):
                self._voce_brano_scelto = 'https://www.youtube.com/watch?v=' + mia[3:]
            self._testo_scambio(cf)
        finally:
            self._voce_brano_scelto = scelto
        self._testo_nome_mostrato = None
        if getattr(self, '_testo_sottotitolo', None):
            self._testo_innesta()
            self._testo_sottotitolo_pubblico()
            self._voce_log('testo: arrivato a brano partito, messo subito')
    except Exception as e:
        _log('testo a brano partito: %s' % e)


def _attaccato(self, giro, extra, prima=None):
    """Comanda l'audio: se il video resta indietro o va avanti di piu' di 120 ms si rimette al passo."""
    if giro != self.__dict__.get('_giro368'):
        return
    quando = 2000
    try:
        be = getattr(self, 'bass_engine', None)
        vp = getattr(self.engine, 'vlc_player', None)
        if not (getattr(self, 'is_playing', False) or getattr(self, 'is_paused', False)) \
                or not getattr(self, 'is_bass_audio', False) or not getattr(self.engine, 'is_video', False) \
                or be is None or vp is None:
            return
        if not getattr(self, 'is_paused', False) and not getattr(self, '_seeking', False) \
                and float(getattr(self, 'current_speed', 1.0) or 1.0) == 1.0:
            audio, video = int(be.get_position_ms() or 0), int(vp.get_time() or 0)
            s = audio - video
            if prima is not None:                    # quanto e' costato il salto di prima: lo si conta
                extra = max(0, min(1200, extra + s))
            prima = None
            if audio > 0 and video > 0 and abs(s) > 120:
                for p in (vp, getattr(self.engine, 'vlc_player_pubblico', None)):
                    if p is not None:
                        p.set_time(audio + extra)
                self._voce_log('video riagganciato all-audio: era %+d ms' % -s)
                prima = s
    except Exception as e:
        _log('aggancio: %s' % e)
    try:
        self.master.after(quando, lambda: _attaccato(self, giro, extra, prima))
    except Exception:
        pass


def apply():
    if _spenta() or not _versione_5312():
        return False
    try:
        import moduli.karadom_engine as KE
        if getattr(KE._Riproduzione, '_ver368', None) != _VER:
            _motore(KE)
    except Exception as e:
        _log('motore: %s' % e)
    import moduli.system as ms
    C = ms.KaraokeMonitorSystem
    if getattr(C, '_ver368', None) != _VER:
        _karadom(C)
    _log('attiva')
    return True


try:
    apply()
except Exception as _e:
    print('patch 368: %s' % _e)
