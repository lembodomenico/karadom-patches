# 288 - Monitor pubblico aperto a brano gia' partito: il testo scorre come sul principale

_VER = 5
A_CALDO = True

# [29-11-2026] Utente: "se mentre suono un brano apro il monitor pubblico, pur essendo sullo stesso schermo fisico
# dovrebbe scorrere le parole come in quello principale, invece rimane fermo".
# Causa: show() copia il testo nel pubblico SUBITO dopo deiconify, quando la finestra non e' ancora disegnata
# (impaginazione su misure finte), e rifa' l'impaginazione sulle misure vere (_riadatta_layout) SOLO nel caso
# fullscreen su un secondo monitor. In finestra (un solo schermo) il testo restava impaginato "da nascosto" e lo
# scorrimento non si muoveva. Qui: dopo show(), quando la finestra e' disegnata, impaginazione vera + risincronizzo
# col punto del brano, in TUTTI i casi. Vale per 5.3.11 e 5.3.12. Spegnibile: patch_288=0.
# v2 [29-11 14:10] misurato con la spia 290: il testo del pubblico lo disegna il KaraDom Engine (testo_motore.Lavagna),
# che tra un aggiornamento e l'altro STIMA il tempo in avanti (fino a +45 ms) mentre il principale usa il tempo vero:
# al cambio di sillaba il pubblico si accendeva qualche centesimo prima. Ora il motore usa lo STESSO tempo del
# principale (niente stima in avanti); lo scorrimento resta fluido (ha il suo ammorbidimento).
# v3 [29-11 14:25] la spia mostra che anche a tempo identico il motore accendeva UNA sillaba in piu' (120 vs 119):
# il principale ha le sue regole d'accensione (es. ritardo sulla prima sillaba di riga). Ora il motore accende
# ESATTAMENTE la sillaba del monitor pubblico Tk (current_index, che segue le stesse regole del principale).
# v4 [29-11 14:05] con la v3 l'utente: 'il pubblico ora non si muove' -> tolta la copia della sillaba, torna il
# tempo della v2 (stesso tempo del principale, niente stima in avanti) finche' la spia 290 non dice il perche'.
# v5 [29-11 14:12] dalle prove: si blocca alla PRIMA apertura dopo l'avvio (13:28, 14:02, 14:08), scorre se lo si chiude
# e riapre (13:56: seconda apertura). La lavagna del motore nasce agganciata alla finestra non ancora pronta. Dopo
# l'apertura + allineamento la lavagna si chiude e si rifa' da capo (= il 'chiudi e riapri', fatto da KaraDom).


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_288', '1')).strip() in ('0', 'no', 'off')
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
    import moduli.karaoke_monitor as KM
    C = KM.MonitorPubblico
    if not hasattr(C, '_o288_show'):
        C._o288_show = C.__dict__.get('show') or C.show
    o = C._o288_show

    def show(self, *a, **k):
        r = o(self, *a, **k)

        def _dopo(prova=[0]):
            try:
                if not getattr(self, 'visible', False):
                    return
                self.window.update_idletasks()
                # finestra non ancora disegnata: riprovo fra poco (max ~2 s)
                if self.window.winfo_width() < 50 and prova[0] < 10:
                    prova[0] += 1
                    self.window.after(200, _dopo)
                    return
                self._riadatta_layout()
                s = self.system
                if getattr(s, 'is_playing', False) or getattr(s, 'is_paused', False):
                    self._sincronizza_con_principale()
                # v5: lavagna del motore rifatta da capo sulla finestra ormai pronta
                try:
                    mf = self.monitor_frame
                    lav = getattr(mf, '_lavagna', None)
                    if lav is not None:
                        lav.chiudi()
                        mf._lavagna = None
                        print('[288] lavagna del motore rifatta sulla finestra pronta')
                except Exception as e:
                    print('[288] lavagna: %s' % e)
                print('[288] monitor pubblico riallineato al brano (%dx%d)'
                      % (self.window.winfo_width(), self.window.winfo_height()))
            except Exception as e:
                print('[288] %s' % e)
        try:
            self.window.after(700, _dopo)
        except Exception:
            pass
        return r

    C.show = show
    try:
        import moduli.testo_motore as TM
        L = TM.Lavagna
        if not hasattr(L, '_o288_tempo'):
            L._o288_tempo = L._tempo

        def _tempo(self, M):
            s = self.sistema
            t = float(getattr(s, 'current_time_ms', 0) or 0)
            return max(0.0, t + M.offset_pub + M.offset)
        L._tempo = _tempo
        print('[288] testo pubblico del motore: stesso tempo del principale (v4)')
    except Exception as e:
        print('[288] motore testo non presente (%s): solo impaginazione' % e)
    print('[288] monitor pubblico: impaginazione vera all\'apertura')
    return True
