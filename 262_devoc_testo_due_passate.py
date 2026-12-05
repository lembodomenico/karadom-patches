# 262 - Devocalizza "due passate": chiede il TESTO e la percentuale non riparte da capo
# [24-11-2026] Utente: "la devoc e' partita, arrivata al 100% e ha ricominciato ... arriva alla fine e non
# mostra il testo". Con `devoc_modo` non scelto (= 'tutta') la 034 usa le DUE PASSATE (cori poi tutta):
#  - la barra arrivava al 100% con la prima e ripartiva da 0 con la seconda;
#  - il testo al volo lo chiedeva SOLO la strada del roformer (_voce_ibrido): qui mai.
# Ora: testo chiesto subito (audio originale) e, se serve, con la voce separata; dopo la prima passata il brano
# e' PRONTO e la seconda rifinisce senza toccare la percentuale.
_VER = 11

CODICE = 'def _voce_prepara_in_anticipo(self, brano_riga=None, quanto=None):\n    """Il brano deve PARTIRE gia\' pulito.\n\n    ⛔ QUESTO E\' IL CASO IMPORTANTE, non l\'altro: il tasto si preme PRIMA\n       di mandare la base. Dal vivo una base non si aggiusta mentre suona\n       — se il cantante ha gia\' attaccato e sotto si sente ancora la voce\n       originale, quel brano e\' da buttare.\n       Percio\' la preparazione comincia adesso, a musica ferma, e quando\n       si preme play il lavoro e\' gia\' avanti.\n\n    `brano_riga` / `quanto`: lo chiede UNA RIGA della scaletta. Si prepara\n    quel brano e basta, anche con un altro che suona, senza toccare ne\'\n    il brano che suona ne\' il livello della voce di tutto il programma.\n    """\n    riga = bool(brano_riga)\n    q = quanto if riga else getattr(self, \'voce_giu\', 0)\n    try:\n        q = int(q or 0)\n    except Exception:\n        q = 0\n    if q <= 0:\n        return\n    # ⛔ PRIMA quello che ci ha passato chi ha premuto il tasto: a base\n    #    ferma `current_file` e\' VUOTO (lo riempie `play`), e senza questo\n    #    non si preparava mai niente.\n    brano = brano_riga or getattr(self, \'_voce_brano_scelto\', None) or getattr(\n        self, \'current_file\', None)\n    if not brano:\n        self._voce_log(\'in anticipo: nessun brano scelto, aspetto\')\n        return\n    e_link = str(brano).lower().startswith((\'http://\', \'https://\'))\n    if not e_link and not os.path.exists(brano):\n        self._voce_log(\'in anticipo: il file non c\\\'e\\\' (%s)\' % brano[:80])\n        # la riga torna viola, invece di restare arancione per sempre\n        self._voce_nota(self._voce_chiave(brano) if riga else None, fallito=True)\n        return\n    self._voce_log(\'in anticipo: preparo %s\'\n                   % (brano[:70] if e_link else os.path.basename(brano)))\n    # ⛔⛔ SI AZZERA QUI, SUBITO, prima del thread. Lo stato "pronto" e\'\n    #     uno solo per tutto il programma e restava acceso dal brano di\n    #     PRIMA: armando il secondo, il tasto leggeva "pronto" e diceva\n    #     100% all\'istante, mentre il lavoro vero finiva tre minuti dopo.\n    #     VISTO NEL REGISTRO: PRONTA alle 12:09 (primo), secondo armato\n    #     alle 12:10 e subito verde, PRONTA vero alle 12:13.\n    #     Azzerarlo dentro il thread non basta: prima di arrivarci ci\n    #     sono il download e lo stacco dell\'audio, e il tasto guarda ogni\n    #     700 ms.\n    self._voce_pronto = False\n    self._voce_si_parte = False\n    self._voce_avanzamento = (0, 0)\n    turno = getattr(self, \'_voce_turno\', 0)\n    # ⭐ Il SEGNO, non il contatore: (chiave del brano, livello). E\' cio\'\n    #    che dice se il lavoro serve ancora. Il contatore si muove anche\n    #    quando non e\' cambiato niente di importante — `play` richiama\n    #    `set_voce` da solo — e guardando quello si ammazzava l\'operaio.\n    # ⭐ Per una riga il segno non c\'e\' (None = si va avanti comunque):\n    #    il suo lavoro non dipende da cio\' che suona\n    segno_mio = None if riga else getattr(self, \'_voce_turno_segno\', None)\n    chiave_mia = self._voce_chiave(brano) if riga else None\n    # lo stato di QUESTO brano, per la sua riga (vedi `_voce_nota`)\n    self._voce_nota(chiave_mia, av=(0, 0), vai=False, pronto=False,\n                    fallito=False)\n\n    def _lavora():\n        # ⛔ TUTTO DENTRO UNA RETE: questo gira in un thread, e li\' dentro\n        #    un errore NON SI VEDE — il lavoro si ferma a meta\' e nel\n        #    registro non compare niente. E\' successo: la traccia si\n        #    interrompeva dopo "video pronto" e non c\'era modo di sapere\n        #    perche\'. Adesso l\'errore finisce nel registro, per intero.\n        try:\n            _lavora_davvero()\n        except Exception as e:\n            import traceback\n            self._voce_log(\'in anticipo: ESPLOSO %s: %s\' % (type(e).__name__, e))\n            for r in traceback.format_exc().splitlines()[-6:]:\n                self._voce_log(\'       \' + r)\n        # ⚠️ se il lavoro e\' finito senza arrivare a "pronta" (file che\n        #    manca, download fallito...) la riga lo deve sapere, se no\n        #    resta arancione per sempre\n        try:\n            if chiave_mia and not self.__dict__.get(\'_voce_lavori\', {}).get(\n                    chiave_mia, {}).get(\'pronto\'):\n                self._voce_nota(chiave_mia, fallito=True)\n        except Exception:\n            pass\n\n    def _lavora_davvero():\n        sorgente = brano\n        if e_link:\n            # ⛔ UN LINK VA PRIMA SCARICATO, altrimenti non c\'e\' niente da\n            #    preparare e il tasto premuto prima non serve a nulla —\n            #    che e\' esattamente il caso importante.\n            #    `scarica_video` fa tutto: se il file c\'e\' gia\' lo riusa,\n            #    se il pre-scarico della scaletta e\' in corso lo ASPETTA\n            #    invece di avviarne un secondo.\n            try:\n                from . import youtube_local as yl\n                f, _t = yl.scarica_video(brano)\n            except Exception as e:\n                self._voce_log(\'in anticipo: non riesco a scaricare il video (%s)\' % e)\n                return\n            if not f or not os.path.exists(f):\n                self._voce_log(\'in anticipo: il video non e\\\' arrivato\')\n                return\n            if not riga and turno != getattr(self, \'_voce_turno\', 0):\n                return\n            self._voce_log(\'in anticipo: video pronto (%s)\' % os.path.basename(f))\n            sorgente = f\n        try:\n            # ⚠️ se e\' un video l\'audio va staccato. Si guarda\n            #    l\'estensione di `sorgente` — cioe\' del file VERO, che per\n            #    un link e\' quello appena scaricato: guardando il link non\n            #    ci sarebbe nessuna estensione e l\'audio non si\n            #    staccherebbe mai.\n            # ⚠️ E NON si guarda `engine.is_video`: a base ferma quello\n            #    parla ancora del brano di PRIMA.\n            est = os.path.splitext(sorgente)[1].lower()\n            if est in (\'.mp4\', \'.mkv\', \'.avi\', \'.mov\', \'.wmv\', \'.webm\', \'.flv\',\n                       \'.mpg\', \'.mpeg\', \'.m4v\'):\n                estratto = self._extract_video_audio(sorgente)\n                if estratto and os.path.exists(estratto):\n                    # ⛔ con un altro brano che suona NON si tocca: e\' il\n                    #    file da cui sta suonando LUI (lo usano il tono e\n                    #    lo stacco dell\'audio). Basta la memoria qui sotto.\n                    if not getattr(self, \'is_playing\', False):\n                        self._video_audio_extracted = estratto\n                    # si segna, cosi\' alla partenza non si rifa\' tutto\n                    _k = self._voce_chiave(brano)\n                    self._voce_audio_memo()[_k] = estratto\n                    self._voce_log(\'memoria: segno [%s] -> %s\'\n                                   % (_k, os.path.basename(estratto)))\n                    sorgente = estratto\n        except Exception as e:\n            self._voce_log(\'in anticipo: audio del video non estratto (%s)\' % e)\n        pronto = self._voce_prepara(sorgente, q, self._voce_chiave(brano))\n        if not pronto:\n            self._voce_log(\'in anticipo: audio non preparato\')\n            return\n        self._voce_log(\'in anticipo: pronto il ripiego, comincio col modello\')\n        # ⛔⛔ QUI IL MODELLO MORIVA, E IN SILENZIO. Il 10-09-2026 non ha\n        #    lavorato NEMMENO UNA VOLTA — zero righe \'modello:\' nel\n        #    registro, nemmeno un errore — e si sentiva solo il ripiego,\n        #    cioe\' il filtro, che svuota la musica e lascia il riverbero.\n        #\n        #    C\'era `if turno != self._voce_turno: return`, muto. Ma il\n        #    CONTATORE non e\' la domanda giusta: `play` richiama\n        #    `set_voce` da solo appena parte il brano, e con un video di\n        #    YouTube quella chiamata arriva mentre il file vero (l\'audio\n        #    estratto) sta prendendo il posto del link. Il contatore si\n        #    muove, e l\'operaio veniva ucciso un istante prima di iniziare.\n        #\n        # ⭐ La domanda giusta e\': **e\' ancora lo stesso brano, con la\n        #    voce ancora giu\'?** Se si\', si continua. `_voce_turno_segno`\n        #    e\' proprio la coppia (chiave del brano, livello).\n        if not self._voce_stesso_lavoro(segno_mio):\n            return\n        # ⭐ DUE PASSATE, E L\'ORDINE CONTA: prima \'cori\', poi \'tutta\'.\n        #    MISURATO su Tozzi: da solo \'tutta\' toglie 45,6 dB di voce;\n        #    \'cori\' e poi \'tutta\' ne toglie **54,1**, e la base resta la\n        #    stessa (8,3 contro 8,5). Nessun\'altra combinazione guadagna:\n        #      stesso modello due volte  45,6 -> 45,7  (niente)\n        #      \'tutta\' e poi \'cori\'      45,6 -> 45,6  (niente)\n        #    Quello che il primo ha tolto non c\'e\' piu\': il guadagno c\'e\'\n        #    solo se il secondo modello e\' DIVERSO e piu\' aggressivo.\n        #\n        # ⚠️ Costa il doppio: da ~3,25x del singolo si scende a ~1,6x il\n        #    tempo reale, che resta sopra la soglia per lavorare mentre il\n        #    brano suona. Su una macchina piu\' lenta puo\' non bastare: la\n        #    seconda passata parte solo se la prima ha rifatto il brano\n        #    INTERO, quindi al peggio si resta al risultato di prima.\n        #    Si spegne con `devoc_due_passate` = 0.\n        due = True\n        try:\n            from .database import Database\n            due = str(Database.get_config(\'devoc_due_passate\', \'1\')).strip() != \'0\'\n        except Exception:\n            pass\n        if not due:\n            self._voce_avanzamento = (0, 0)\n            self._voce_pronto = False\n            # ⭐ col roformer: testa col modello veloce, poi lui (vedi\n            #    `_voce_ibrido`), cosi\' si puo\' premere play subito\n            ibrido = False\n            try:\n                from . import devocalizza as _dvm\n                ibrido = _dvm.modo_scelto() == \'roformer\'\n            except Exception:\n                pass\n            if ibrido:\n                # il testo al volo solo per i VIDEO: le basi hanno il loro\n                _video = e_link or os.path.splitext(str(brano))[1].lower() in (\n                    \'.mp4\', \'.mkv\', \'.webm\', \'.avi\', \'.mov\', \'.wmv\', \'.flv\',\n                    \'.m4v\', \'.mpg\', \'.mpeg\')\n                self._voce_ibrido(pronto, sorgente, turno, chiave_mia=chiave_mia,\n                                  chiave_testo=self._voce_chiave(brano) if _video else None)\n            else:\n                self._voce_separa_avanti(pronto, sorgente, 0, turno,\n                                         chiave_mia=chiave_mia)\n            self._voce_pronto = True\n            self._voce_nota(chiave_mia, pronto=True, vai=True)\n            self._voce_log(\'PRONTA: il brano e- stato preparato\')\n            return\n        self._voce_avanzamento = (0, 0)\n        self._voce_pronto = False\n        # [262] TESTO AL VOLO anche con le due passate (prima lo chiedeva solo\n        #    la strada del roformer: utente, 24-11, "arriva alla fine e non\n        #    mostra il testo"). Come il roformer: SUBITO l\'audio originale\n        #    (se il brano e\' in archivio il testo torna in mezzo minuto).\n        _video = e_link or os.path.splitext(str(brano))[1].lower() in (\n            \'.mp4\', \'.mkv\', \'.webm\', \'.avi\', \'.mov\', \'.wmv\', \'.flv\',\n            \'.m4v\', \'.mpg\', \'.mpeg\')\n        chiave_testo = self._voce_chiave(brano) if _video else None\n        # [v10] DI NUOVO subito l\'audio ORIGINALE (utente: "ci mette veramente molto per il testo"): il server\n        #    con l\'originale ora guarda SOLO le basi d\'archivio (15-30 s, niente LRCLIB che teneva in coda la\n        #    voce per 2,5 minuti). Se l\'archivio ha il brano, il testo e\' pronto prima della fine della prima\n        #    passata; se no, dopo la prima passata parte la richiesta con la voce (CTC).\n        if chiave_testo and self._testo_acceso():\n            try:\n                self._testo_chiedi(chiave_testo, sorgente, pronto, originale=True)\n            except Exception as _et:\n                self._voce_log(\'testo: richiesta non partita (%s)\' % _et)\n        intero = self._voce_separa_avanti(pronto, sorgente, 0, turno,\n                                          modo=\'cori\', chiave_mia=chiave_mia)\n        if not intero:\n            self._voce_log(\'modello: la prima passata non ha coperto tutto, \'\n                           \'salto la seconda\')\n            return\n        if not self._voce_stesso_lavoro(segno_mio):\n            return\n        # [262] DOPO LA PRIMA PASSATA IL BRANO E\' PRONTO: la percentuale resta\n        #    al 100% ("e\' arrivata al 100% e ha ricominciato", utente 24-11).\n        #    La seconda passata e\' rifinitura, in silenzio.\n        self._voce_pronto = True\n        self._voce_si_parte = True\n        self._voce_avanzamento = (1, 1)\n        self._voce_nota(chiave_mia, pronto=True, vai=True, av=(1, 1), rifinitura=True)\n        self.__dict__[\'_voce_rifinitura_262\'] = True\n        self._voce_log(\'PRONTA: prima passata fatta, la seconda rifinisce in silenzio\')\n        # [262] l\'archivio non ha risposto col testo -> LAM con la voce separata.\n        #    ⛔ PRIMA si aspetta la risposta alla richiesta con l\'originale (al\n        #    massimo 90 s): mandarle insieme faceva lavorare il server due volte\n        #    sullo stesso brano (24-11: 4 richieste uguali, LAM rallentato).\n        if chiave_testo and self._testo_acceso():\n            _p = (self.__dict__.get(\'_testo_pronto\') or {}).get(chiave_testo) or {}\n            if not (_p.get(\'sillabe\') or _p.get(\'definitivo\')):\n                try:\n                    self._testo_chiedi(chiave_testo, sorgente, pronto)\n                except Exception as _et:\n                    self._voce_log(\'testo: richiesta non partita (%s)\' % _et)\n        try:\n            # ⛔ la seconda passata legge il file GIA\' RIPULITO, non l\'originale:\n            #    e\' proprio quello il punto.\n            self._voce_separa_avanti(pronto, pronto, 0, turno, modo=\'tutta\',\n                                     chiave_mia=chiave_mia)\n        finally:\n            self.__dict__[\'_voce_rifinitura_262\'] = False\n        self._voce_nota(chiave_mia, pronto=True, vai=True, av=(1, 1))\n        self._voce_log(\'PRONTA: il brano e- stato preparato per intero\')\n\n    threading.Thread(target=_lavora, daemon=True).start()\n\n\n'


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_262', '1')) == '0'
    except Exception:
        return False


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
    # [30-11-2026] patch solo per i PC del titolare (licenza Domenico Lembo)
    try:
        from moduli.licensing import load_license
        d = load_license() or {}
        return (str(d.get('nome', '')).strip().lower(),
                str(d.get('cognome', '')).strip().lower()) == ('domenico', 'lembo')
    except Exception:
        return False


def apply():
    if not _titolare():
        return False
    if _spenta():
        return False
    import moduli.system as ms
    C = ms.KaraokeMonitorSystem
    if getattr(C, '_devoc262', None) == _VER:
        return True
    if not hasattr(C, '_voce_prepara_in_anticipo'):
        return False                     # senza la 034 non c'e' niente da sistemare
    sp = ms.__dict__
    exec(compile(CODICE, '<patch_262>', 'exec'), sp)
    C._voce_prepara_in_anticipo = sp['_voce_prepara_in_anticipo']

    # la percentuale del tasto in alto non torna indietro durante la rifinitura
    def _get(self):
        return self.__dict__.get('_voce_av_262', (0, 0))

    def _set(self, v):
        if self.__dict__.get('_voce_rifinitura_262'):
            return
        self.__dict__['_voce_av_262'] = v
    if not isinstance(C.__dict__.get('_voce_avanzamento'), property):
        C._voce_avanzamento = property(_get, _set)

    # e neanche quella della riga
    if not hasattr(C, '_devoc262_o_nota'):
        C._devoc262_o_nota = C._voce_nota

    def _voce_nota(self, chiave, **campi):
        st = (self.__dict__.get('_voce_lavori') or {}).get(chiave) if chiave else None
        if st is not None and (campi.get('pronto') is False or campi.get('fallito')):
            # un lavoro NUOVO sulla stessa riga (o fallito): niente piu' rifinitura
            st.pop('rifinitura', None)
        elif st is not None and st.get('rifinitura') and 'av' in campi                 and not campi.get('rifinitura') and campi['av'] != (1, 1):
            campi = dict(campi)
            campi.pop('av')
            if not campi:
                return
        return C._devoc262_o_nota(self, chiave, **campi)
    C._voce_nota = _voce_nota

    # mai due richieste UGUALI (stesso brano, stesso tipo di audio) in viaggio insieme
    if not hasattr(C, '_devoc262_o_chiedi_ora'):
        C._devoc262_o_chiedi_ora = C._testo_chiedi_ora

    def _testo_chiedi_ora(self, chiave, sorgente, file_giu, artista, titolo, nome='',
                          originale=False, testo_dato=''):
        volo = self.__dict__.setdefault('_testo_in_volo_262', set())
        k = (chiave, bool(originale))
        if k in volo:
            self._voce_log('testo: la stessa richiesta e- gia- in viaggio, non la ripeto')
            return None
        volo.add(k)
        try:
            return C._devoc262_o_chiedi_ora(self, chiave, sorgente, file_giu, artista, titolo,
                                            nome, originale, testo_dato)
        finally:
            volo.discard(k)
    C._testo_chiedi_ora = _testo_chiedi_ora

    # [v3] l'INIZIO IN PIU' del video (il server lo misura col CTC): si tiene accanto al testo, e il tasto
    # SALTA INTRO lo usa SOLO A RICHIESTA (utente 24-11: "questa cosa andrebbe fatta on demand")
    if not hasattr(C, '_devoc262_o_tieni'):
        C._devoc262_o_tieni = C._testo_tieni

    def _testo_tieni(self, chiave, esito, file_giu, da=''):
        r = C._devoc262_o_tieni(self, chiave, esito, file_giu, da)
        try:
            t = float((esito or {}).get('taglio') or 0)
            p = (self.__dict__.get('_testo_pronto') or {}).get(chiave)
            if p is not None and p.get('sillabe') and t > 1.5:
                p['taglio'] = t
                self._voce_log('testo: il video ha %.1f s in piu- all-inizio (tasto SALTA INTRO)' % t)
        except Exception:
            pass
        return r
    C._testo_tieni = _testo_tieni

    def intro_da_saltare(self):
        """Secondi da saltare del brano che suona (0 = niente)."""
        try:
            pronti = self.__dict__.get('_testo_pronto') or {}
            cf = getattr(self, '_testo_nome_mostrato', None) or getattr(self, 'current_file', None)
            chiavi = [self._voce_chiave(cf)]
            if str(cf or '').lower().startswith(('http://', 'https://')):
                chiavi += [self._voce_chiave(getattr(self, '_voce_brano_scelto', None))]
            for k in chiavi:
                p = pronti.get(k) if k else None
                if p and p.get('taglio'):
                    return float(p['taglio'])
        except Exception:
            pass
        return 0.0

    def salta_intro(self):
        """A RICHIESTA: si va a un secondo prima che cominci il canto."""
        t = self.intro_da_saltare()
        if t <= 1.5 or not getattr(self, 'is_playing', False):
            return False
        dove = int((t - 1.0) * 1000)
        if self.get_current_position_ms() >= dove:
            return False
        self._voce_log('testo: SALTA INTRO -> %.1f s' % (dove / 1000.0))
        self.seek_to(dove)
        return True
    C.intro_da_saltare = intro_da_saltare
    C.salta_intro = salta_intro

    # [v4] DA SOLO (utente 24-11: "niente tasto, lo deve fare da solo"): alla PARTENZA del brano, se il video
    # ha un inizio in piu' misurato, si salta a un secondo prima del canto. Solo alla partenza (posizione
    # vicino a zero): ripresa dopo la pausa e salti fatti a mano restano come sono.
    if not hasattr(C, '_devoc262_o_play'):
        C._devoc262_o_play = C.play

    def play(self, *a, **k):
        r = C._devoc262_o_play(self, *a, **k)
        try:
            gen = getattr(self, '_play_generation', 0)

            def _guarda(n=0):
                try:
                    if getattr(self, '_play_generation', 0) != gen or not getattr(self, 'is_playing', False):
                        return
                    pos = self.get_current_position_ms()
                    if pos > 3000:
                        return                       # non e' una partenza: si lascia stare
                    if self.intro_da_saltare() > 1.5:
                        self.salta_intro()
                    elif n < 6:
                        self.master.after(500, lambda: _guarda(n + 1))
                except Exception:
                    pass
            self.master.after(600, _guarda)
        except Exception:
            pass
        return r
    C.play = play

    # [v5] SALTI SU UN VIDEO COL SUO AUDIO SU BASS/MPV (voce giu', tonalita'): `seek_to` spostava SOLO il video,
    # l'audio restava dov'era. Visto il 24-11 col salto dell'inizio: video a 12,2 s, BASS da 0 -> 11,6 s di
    # sfasamento per tutto il brano ("ha completamente cannato l'allineamento"). Vale anche per la barra.
    if not hasattr(C, '_devoc262_o_seek'):
        C._devoc262_o_seek = C.seek_to

    def seek_to(self, position_ms):
        r = C._devoc262_o_seek(self, position_ms)
        try:
            if getattr(self.engine, 'is_video', False) and (self.is_playing or self.is_paused):
                pos = max(0, int(position_ms))
                if getattr(self, 'is_bass_audio', False) and getattr(self, 'bass_engine', None):
                    self.bass_engine.seek_ms(pos)
                    self._voce_log('salto: anche l-audio del video (BASS) a %.1f s' % (pos / 1000.0))
                elif getattr(self, 'is_mpv_audio', False) and getattr(self, 'mpv_player', None):
                    self.mpv_player.seek(pos / 1000.0, 'absolute')
                    self._voce_log('salto: anche l-audio del video (MPV) a %.1f s' % (pos / 1000.0))
        except Exception as e:
            try:
                self._voce_log('salto: audio del video NON spostato (%s)' % e)
            except Exception:
                pass
        return r
    C.seek_to = seek_to

    # [v7] il BY dei crediti = chi sta usando KaraDom (utente 24-11: "il by va popolato secondo chi sta
    # riproducendo, nel mio caso DOM"): col testo si manda il SERIALE della licenza di questo PC, il server
    # ne legge il soprannome (licenses.alias). Va come campo in piu' della richiesta.
    if not hasattr(C, '_devoc262_o_yt'):
        C._devoc262_o_yt = C._testo_dati_youtube

    def _testo_dati_youtube(self, chiave):
        d = dict(C._devoc262_o_yt(self, chiave) or {})
        try:
            from moduli import licensing as _lic
            ser = str((_lic.load_license() or {}).get('serial') or '').strip()
            if ser:
                d['licenza_serial'] = ser
        except Exception:
            pass
        return d
    C._testo_dati_youtube = _testo_dati_youtube

    # [v8] utente 24-11: "dopo aver devocalizzato, ogni video che invio dopo carica il testo della base
    # devocalizzata" (Concato e Mina col testo di Gianna). `_testo_scambio` cercava il testo anche col brano
    # scelto per ultimo e con cio' che suonava: servono solo per lo STREAMING (nessun nome di file). Per un
    # file il testo deve essere proprio di quel file.
    if not hasattr(C, '_devoc262_o_scambio'):
        C._devoc262_o_scambio = C._testo_scambio

    def _testo_scambio(self, file_path):
        s = str(file_path or '')
        if s.lower().startswith(('http://', 'https://')):
            # [v10] STREAMING: si cerca solo col brano scelto in scaletta (Mina remaster partita col testo
            #    dell'altro video di Mina: veniva da "cio' che suonava prima")
            try:
                ks = self._voce_chiave(getattr(self, '_voce_brano_scelto', None))
            except Exception:
                ks = None
            if ks:
                pronti = self.__dict__.get('_testo_pronto') or {}
                if not (pronti.get(ks) or {}).get('sillabe'):
                    self._testo_da_innestare = None
                    self._testo_sottotitolo = None
                    self._testo_nome_mostrato = None
                    return file_path
                salva = self._voce_chiave_di_cio_che_suona
                self._voce_chiave_di_cio_che_suona = lambda *a, **k: ks
                try:
                    return C._devoc262_o_scambio(self, file_path)
                finally:
                    try:
                        del self._voce_chiave_di_cio_che_suona
                    except Exception:
                        self._voce_chiave_di_cio_che_suona = salva
        if not s.lower().startswith(('http://', 'https://')):
            try:
                k = self._voce_chiave(file_path)
            except Exception:
                k = None
            pronti = self.__dict__.get('_testo_pronto') or {}
            if not (k and (pronti.get(k) or {}).get('sillabe')):
                self._testo_da_innestare = None
                self._testo_sottotitolo = None
                self._testo_nome_mostrato = None
                return file_path
        return C._devoc262_o_scambio(self, file_path)
    C._testo_scambio = _testo_scambio

    # [v9] utente 24-11: "Mina non devoc, cmq continua a partire il video precedente" (registro: Bocelli
    # mandato con l'INVIO del file, la base cercata con ['yt:_XAJNSyUWkE', bocelli] -> partita la base
    # devocalizzata di Gianna). `_voce_brano_scelto` restava quello della riga di prima. Caricando un FILE che
    # non e' il brano scelto, il brano scelto si dimentica (gli streaming lo usano: per loro resta).
    if not hasattr(C, '_devoc262_o_load'):
        C._devoc262_o_load = C.load_file

    def load_file(self, file_path, *a, **k):
        try:
            import os
            s = str(file_path or '')
            scelto = getattr(self, '_voce_brano_scelto', None)
            if scelto and not s.lower().startswith(('http://', 'https://')):
                if self._voce_chiave(file_path) != self._voce_chiave(scelto):
                    self._voce_log('carico %s: non e- il brano scelto in scaletta, dimentico quello vecchio'
                                   % os.path.basename(s)[:60])
                    self._voce_brano_scelto = None
        except Exception:
            pass
        return C._devoc262_o_load(self, file_path, *a, **k)
    C.load_file = load_file

    # [v11] utente 24-11: "devi fare attenzione alla grandezza del font, deve adattarsi allo schermo". Il testo
    # sopra il video si impaginava sulla misura del VIDEO (480x360...) e poi si ingrandiva: su uno schermo largo
    # usciva piccolo e con righe corte. Col KaraDom Engine il testo copre la parte VISIBILE del monitor: si
    # impagina su quella (stessa regola del monitor: carattere = 60% dell'altezza di una riga, parole per riga
    # secondo la larghezza vera).
    if not hasattr(C, '_devoc262_o_misura'):
        C._devoc262_o_misura = C._testo_misura_video

    def _testo_misura_video(self, percorso):
        try:
            from moduli import vlc as _v
            mon = getattr(self, 'monitor', None)
            if getattr(_v, 'MOTORE', '') == 'kd' and mon is not None:
                cc = getattr(mon, 'center_container', None) or mon
                w, h = int(cc.winfo_width()), int(cc.winfo_height())
                if w >= 320 and h >= 200:
                    self._voce_log('testo: impagino sulla parte visibile del monitor %dx%d' % (w, h))
                    return w, h
        except Exception:
            pass
        return C._devoc262_o_misura(self, percorso)
    C._testo_misura_video = _testo_misura_video
    C._devoc262 = _VER
    return True
