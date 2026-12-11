# 322 - dj bottone schermo

import importlib.abc
import sys
import threading
import time

_VER = 1
A_CALDO = True
_NOME = 'moduli.karadom_dj'
_MODULO = 'ICONE.update({\'schermo_0.svg\': \'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="40" viewBox="0 0 64 40"><g fill="none" stroke="#8A8A8A" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"><rect x="14" y="6" width="36" height="22" rx="2"/><path d="M32 28 v5 M24 34 h16"/></g><line x1="12" y1="36" x2="52" y2="4" stroke="#FF4D4D" stroke-width="3.2" stroke-linecap="round"/></svg>\', \'schermo_1.svg\': \'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="40" viewBox="0 0 64 40"><g fill="none" stroke="#000000" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"><rect x="14" y="6" width="36" height="22" rx="2"/><path d="M32 28 v5 M24 34 h16"/></g><path d="M28 12 l9 5 l-9 5 z" fill="#000000"/></svg>\'})\n_RIGA_BOTTONI = \'              <!-- KaraDom: bottoni a ICONE su una riga, al centro (KaraDomRigaBottoni v17) -->\\n              <WidgetGroup>\\n                <ObjectName>KaraDomRigaBottoni</ObjectName>\\n                <Layout>horizontal</Layout>\\n                <SizePolicy>me,f</SizePolicy>\\n                <Children>\\n                <WidgetGroup><Size>0min,1f</Size><SizePolicy>me,f</SizePolicy></WidgetGroup>\\n\' + _bottone(\'KaraDomSchermoBtn\', (\'schermo_0.svg\', \'schermo_1.svg\'), \'#8A8A8A\', \'[Skin],karadom_schermo\', "SCHERMO PUBBLICO: apre / chiude il video del DJ sul secondo schermo (clic = aperto / chiuso; all\'avvio e\' chiuso)", attivo=\'#2ECC71\') + _bottone(\'KaraDomSyncFadeBtn\', (\'syncfade.svg\', \'syncfade.svg\'), \'#FF9F1C\', \'[Skin],karadom_syncfade\', "SYNC FADE: passa all\'altro deck a tempo, dall\'inizio della battuta") + _bottone(\'KaraDomSyncBpmBtn\', (\'syncbpm_0.svg\', \'syncbpm_1.svg\'), \'#8A8A8A\', \'[Skin],karadom_syncbpm\', "SYNC BPM: il brano che entra prende la velocita\' di quello che suona (clic = si\' / no). Spento: ogni brano alla sua velocita\' e niente ritornelli", attivo=\'#FF9F1C\') + _bottone(\'KaraDomFineBtn\', tuple((\'fine_%d.svg\' % i for i in range(len(FINE_SCELTE)))), \'#FFFFFF\', \'[Skin],karadom_fine\', "FINE BRANO: a quanti secondi dalla fine parte la dissolvenza dell\'automix (clic = %s s)" % \' / \'.join((str(x) for x in FINE_SCELTE))) + _bottone(\'KaraDomRitornelliBtn\', (\'ritornelli_0.svg\', \'ritornelli_1.svg\'), \'#8A8A8A\', \'[Skin],karadom_ritornelli\', "RITORNELLI: durante l\'automix entra il ritornello del brano dopo (clic = si\' / no)", attivo=\'#B388FF\') + _bottone(\'KaraDomPercorsiBtn\', (\'percorsi.svg\', \'percorsi.svg\'), \'#4FC3F7\', \'[Skin],karadom_percorsi\', \'PERCORSI: brani spostati o rinominati? Cambia il percorso a uno o a tanti insieme (playlist, coda automix e cue restano)\') + \'                <WidgetGroup><Size>0min,1f</Size><SizePolicy>me,f</SizePolicy></WidgetGroup>\\n                </Children>\\n              </WidgetGroup>\\n\'\ndef sistema_skin():\n    cartella = os.path.join(DIP, \'skins\', \'KaraDom\')\n    if os.environ.get(\'KD_DJ_VIDEO\', \'\').strip().lower() != \'mpv\':\n        _riquadro_ospite()\n    try:\n        mixer = os.path.join(cartella, \'mixer.xml\')\n        s = open(mixer, encoding=\'utf-8\').read()\n        if \'KaraDomSyncFade\' not in s:\n            nuove = \'\'\n            for c in (1, 2):\n                nuove += _ETICHETTA % (\'KaraDomFileBpm%d\' % c, 3, \'[Channel%d],file_bpm\' % c)\n                nuove += _ETICHETTA % (\'KaraDomFase%d\' % c, 4, \'[Channel%d],beat_distance\' % c)\n                nuove += _ETICHETTA % (\'KaraDomQuant%d\' % c, 0, \'[Channel%d],quantize\' % c)\n            nuove += _ETICHETTA % (\'KaraDomAutoDJ\', 0, \'[AutoDJ],enabled\')\n            nuove += _ETICHETTA % (\'KaraDomSyncFade\', 0, \'[Skin],karadom_syncfade\')\n            segno = \'              <Template src="skins:KaraDom/mixer/mixer_2decks.xml"/>\'\n            fine_etichette = \'                </Children>\\n              </WidgetGroup>\\n\' + segno\n            if fine_etichette not in s:\n                registro(\'skin: punto delle etichette non trovato\')\n                return\n            s = s.replace(fine_etichette, nuove + fine_etichette, 1)\n            dopo_remix = \'              </PushButton>\\n\\n              <Template src="skins:KaraDom/mixer/mixer_4decks.xml"/>\'\n            if dopo_remix in s:\n                s = s.replace(dopo_remix, \'              </PushButton>\\n\' + _BOTTONE_SYNCFADE + \'\\n              <Template src="skins:KaraDom/mixer/mixer_4decks.xml"/>\', 1)\n            open(mixer, \'w\', encoding=\'utf-8\').write(s)\n            registro(\'skin: regia e SYNC FADE aggiunti\')\n        if \'KaraDomFine\' not in s:\n            segno = _ETICHETTA % (\'KaraDomSyncFade\', 0, \'[Skin],karadom_syncfade\')\n            dopo = \'              </PushButton>\\n\\n              <Template src="skins:KaraDom/mixer/mixer_4decks.xml"/>\'\n            if segno in s and dopo in s:\n                s = s.replace(segno, segno + _ETICHETTA % (\'KaraDomFine\', 0, \'[Skin],karadom_fine\'), 1)\n                s = s.replace(dopo, \'              </PushButton>\\n\' + _BOTTONE_FINE + \'\\n              <Template src="skins:KaraDom/mixer/mixer_4decks.xml"/>\', 1)\n                open(mixer, \'w\', encoding=\'utf-8\').write(s)\n                registro(\'skin: selettore FINE aggiunto\')\n        _scrivi_icone(cartella)\n        centrata = _centra_controlli(s)\n        if centrata != s:\n            s = centrata\n            open(mixer, \'w\', encoding=\'utf-8\').write(s)\n            registro(\'skin: controlli dei deck al centro\')\n        if \'KaraDomRigaBottoni\' in s and _RIGA_BOTTONI not in s:\n            a = s.find(\'              <!-- KaraDom: bottoni\')\n            b = s.find(\'              </WidgetGroup>\\n\', s.find(\'<ObjectName>KaraDomRitornelliBtn</ObjectName>\'))\n            if 0 <= a < b:\n                s = s[:a] + _RIGA_BOTTONI + s[b + len(\'              </WidgetGroup>\\n\'):]\n                open(mixer, \'w\', encoding=\'utf-8\').write(s)\n                registro(\'skin: riga dei bottoni aggiornata\')\n        if \'KaraDomRigaBottoni\' not in s:\n            a = s.find(\'              <!-- KaraDom: AUTOMIX grande e facile -->\')\n            b = s.find(\'<ObjectName>KaraDomFineBtn</ObjectName>\')\n            b = s.find(\'</PushButton>\', b) if b >= 0 else -1\n            segno = _ETICHETTA % (\'KaraDomFine\', 0, \'[Skin],karadom_fine\')\n            if 0 <= a < b and segno in s:\n                b = s.index(\'\\n\', b) + 1\n                s = s[:a] + _RIGA_BOTTONI + s[b:]\n                s = s.replace(segno, segno + _ETICHETTA % (\'KaraDomRitornelli\', 0, \'[Skin],karadom_ritornelli\'), 1)\n                open(mixer, \'w\', encoding=\'utf-8\').write(s)\n                registro(\'skin: bottoni su una riga + RITORNELLI\')\n            else:\n                registro(\'skin: punto dei bottoni non trovato\')\n        segno = _ETICHETTA % (\'KaraDomRitornelli\', 0, \'[Skin],karadom_ritornelli\')\n        if \'<ObjectName>KaraDomPercorsi</ObjectName>\' not in s and segno in s:\n            s = s.replace(segno, segno + _ETICHETTA % (\'KaraDomPercorsi\', 0, \'[Skin],karadom_percorsi\'), 1)\n            open(mixer, \'w\', encoding=\'utf-8\').write(s)\n            registro(\'skin: bottone PERCORSI\')\n        segno = _ETICHETTA % (\'KaraDomPercorsi\', 0, \'[Skin],karadom_percorsi\')\n        if \'<ObjectName>KaraDomSyncBpm</ObjectName>\' not in s and segno in s:\n            s = s.replace(segno, segno + _ETICHETTA % (\'KaraDomSyncBpm\', 0, \'[Skin],karadom_syncbpm\'), 1)\n            open(mixer, \'w\', encoding=\'utf-8\').write(s)\n            registro(\'skin: bottone SYNC BPM\')\n        segno = _ETICHETTA % (\'KaraDomSyncBpm\', 0, \'[Skin],karadom_syncbpm\')\n        if \'<ObjectName>KaraDomSchermo</ObjectName>\' not in s and segno in s:\n            s = s.replace(segno, segno + _ETICHETTA % (\'KaraDomSchermo\', 0, \'[Skin],karadom_schermo\'), 1)\n            open(mixer, \'w\', encoding=\'utf-8\').write(s)\n            registro(\'skin: bottone SCHERMO\')\n        sk = os.path.join(cartella, \'skin.xml\')\n        t = open(sk, encoding=\'utf-8\').read()\n        riga = \'      <attribute config_key="[Skin],karadom_remix">0</attribute>\\n\'\n        for chiave, valore, resta in ((\'karadom_syncfade\', 0, False), (\'karadom_fine\', FINE_PREDEFINITA, True), (\'karadom_ritornelli\', RITORNELLI_PREDEFINITO, True), (\'karadom_percorsi\', 0, False), (\'karadom_syncbpm\', SYNCBPM_PREDEFINITO, True), (\'karadom_schermo\', 0, False)):\n            if chiave not in t and riga in t:\n                t = t.replace(riga, riga + \'      <attribute %sconfig_key="[Skin],%s">%d</attribute>\\n\' % (\'persist="true" \' if resta else \'\', chiave, valore), 1)\n                open(sk, \'w\', encoding=\'utf-8\').write(t)\n    except Exception as e:\n        registro(\'skin\', e)\nVERSIONE_DJ = max(VERSIONE_DJ, 24)'
_STATO_LEGGI = "def _leggi(self, el, giro):\n    num = lambda k, base=0.0: self._num(el, k, base)\n    ora = time.time()\n    for i in (0, 1):\n        c = i + 1\n        d = self.deck[i]\n        if giro % 10 == 0:\n            durata = Riconosci.secondi(el['KaraDomDurata%d' % c].Name or '') or 0.0\n            chiave = (el['KaraDomTitolo%d' % c].Name, el['KaraDomArtista%d' % c].Name, durata)\n            if chiave != d['chiave']:\n                d['chiave'] = chiave\n                d['durata'] = durata\n                d['caricato'] = 1 if durata > 0 else 0\n                if durata > 0:\n                    d['nuovo'] = True\n        if giro % 2 == 0:\n            d['vol'] = num('KaraDomVolume%d' % c, 1.0)\n            d['vel'] = max(0.25, num('KaraDomVelocita%d' % c, 1.0) or 1.0)\n        play = 1 if num('KaraDomPlay%d' % c) >= 0.5 else 0\n        pos = max(0.0, num('KaraDomPosizione%d' % c) * d.get('durata', 0.0))\n        if pos != d.get('_letta') or play != d['play']:\n            d['_letta'] = pos\n            d['pos'] = pos\n            d['quando'] = ora\n        d['play'] = play\n        if 'KaraDomFase%d' % c in el:\n            d['fase'] = num('KaraDomFase%d' % c)\n            d['fase_pos'] = pos\n            if giro % 5 == 0:\n                d['fbpm'] = num('KaraDomFileBpm%d' % c)\n                d['quant'] = 1 if num('KaraDomQuant%d' % c, 1.0) >= 0.5 else 0\n    if giro % 2 == 0:\n        self.xf = num('KaraDomCross')\n        self.cross = (self.xf + 1.0) / 2.0\n    if 'KaraDomAutoDJ' in el:\n        self.automix = 1 if num('KaraDomAutoDJ') >= 0.5 else 0\n        if 'KaraDomFine' in el:\n            scelta = int(round(num('KaraDomFine', FINE_PREDEFINITA)))\n            self.fine_sec = FINE_SCELTE[min(len(FINE_SCELTE) - 1, max(0, scelta))]\n        if 'KaraDomRitornelli' in el:\n            self.ritornelli = 1 if num('KaraDomRitornelli', RITORNELLI_PREDEFINITO) >= 0.5 else 0\n        if 'KaraDomSyncBpm' in el:\n            self.syncbpm = 1 if num('KaraDomSyncBpm', SYNCBPM_PREDEFINITO) >= 0.5 else 0\n        if 'KaraDomSchermo' in el:\n            self.schermo = 1 if num('KaraDomSchermo', 0) >= 0.5 else 0\n        testo = (el['KaraDomSyncFade'].Name or '').strip()\n        if testo in ('0', '1'):\n            if self._syncfade is not None and testo != self._syncfade:\n                self.syncfade_premuto += 1\n                registro('SYNC FADE premuto', self._syncfade, '->', testo)\n            self._syncfade = testo\n    if 'KaraDomPercorsi' in el and giro % 2 == 0:\n        testo = (el['KaraDomPercorsi'].Name or '').strip()\n        if testo in ('0', '1'):\n            if self._percorsi is not None and testo != self._percorsi:\n                self.percorsi_premuto += 1\n            self._percorsi = testo\n    self.ultimo = ora"
_APP_PUBBLICO = "def _controlla_pubblico(self):\n    if not getattr(self.porta, 'schermo', 0):\n        if getattr(self, 'pubblico_kd', None) is not None:\n            registro('schermo pubblico: chiuso dal bottone (torna KaraDom)')\n            self.pubblico_kd.chiudi()\n            self.pubblico_kd = None\n        if self.pubblico is not None:\n            registro('schermo pubblico: chiuso dal bottone')\n            self.pubblico.chiudi()\n            self.pubblico = None\n        return\n    if self._monitor_karadom():\n        mon = []\n    else:\n        mon = [m for m in monitor() if not m[4]]\n    if mon:\n        x, y, w, h, _ = mon[0]\n        g = '%dx%d+%d+%d' % (w, h, x, y)\n        if self.pubblico is None:\n            registro('monitor pubblico: secondo schermo trovato', g)\n            self.pubblico = Uscita(self.root, g, sopra_a_tutto=True)\n            self.pubblico.visibile(True)\n        elif getattr(self.pubblico, 'geometria', None) != g:\n            registro('monitor pubblico: schermo cambiato', g)\n            self.pubblico.posiziona(g)\n    elif self.pubblico is not None:\n        registro('monitor pubblico: secondo schermo staccato')\n        self.pubblico.chiudi()\n        self.pubblico = None"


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


def _metodo(codice, g):
    ns = {}
    exec(codice, g, ns)
    return next(iter(ns.values()))


def _applica(m, a_caldo=False):
    if getattr(m, '_kd322', 0) >= _VER:
        return
    g = m.__dict__
    exec(_MODULO, g)
    m.Stato._leggi = _metodo(_STATO_LEGGI, g)
    m.App._controlla_pubblico = _metodo(_APP_PUBBLICO, g)
    A = m.App
    if getattr(A, '_kd322_init', None) is None:
        A._kd322_init = A.__init__

        def __init__(self, *a, **k):
            A._kd322_init(self, *a, **k)
            if getattr(self, 'pubblico', None) is not None and not getattr(getattr(self, 'porta', None), 'schermo', 0):
                try:
                    self.pubblico.chiudi()
                except Exception:
                    pass
                self.pubblico = None
        A.__init__ = __init__
    if a_caldo:
        aperta = getattr(m, '_APERTA', None)
        if aperta is not None and not getattr(aperta, '_chiusa', False):
            porta = getattr(aperta, 'porta', None)
            if porta is not None and not hasattr(porta, 'schermo'):
                porta.schermo = 1
    m._kd322 = _VER
    print('[322] KaraDom DJ: bottone SCHERMO, VERSIONE_DJ=%s, a caldo=%s' % (m.VERSIONE_DJ, a_caldo))


class _Gancio322(importlib.abc.MetaPathFinder):
    ver = _VER

    def find_spec(self, nome, path=None, target=None):
        if nome != _NOME:
            return None
        spec = None
        for f in list(sys.meta_path):
            if f is self or isinstance(f, _Gancio322) or getattr(type(f), '__name__', '') == '_Gancio322':
                continue
            trova = getattr(f, 'find_spec', None)
            if trova is None:
                continue
            try:
                spec = trova(nome, path, target)
            except Exception:
                spec = None
            if spec is not None and spec.loader is not None:
                break
        if spec is None or spec.loader is None or not hasattr(spec.loader, 'exec_module'):
            return None
        vero = spec.loader

        class _Carica(importlib.abc.Loader):
            def create_module(self, sp):
                c = getattr(vero, 'create_module', None)
                return c(sp) if c else None

            def exec_module(self, mod):
                vero.exec_module(mod)
                try:
                    _applica(mod)
                except Exception as e:
                    print('[322] applica: %s' % e)
        spec.loader = _Carica()
        return spec


def _sorvegliante():
    fine = time.time() + 7 * 86400
    while time.time() < fine:
        m = sys.modules.get(_NOME)
        if m is not None and getattr(m, '_kd322', 0) < _VER and hasattr(m, 'App'):
            try:
                _applica(m, a_caldo=True)
            except Exception as e:
                print('[322] sorvegliante: %s' % e)
            return
        if m is not None and getattr(m, '_kd322', 0) >= _VER:
            return
        time.sleep(0.5)


def apply():
    if getattr(sys, '_dj322', 0) >= _VER:
        return True
    if not _versione_5312():
        print('[322] KaraDom prima della 5.3.12: niente')
        return True
    m = sys.modules.get(_NOME)
    if m is not None and hasattr(m, 'App'):
        _applica(m, a_caldo=True)
    else:
        sys.meta_path[:] = [f for f in sys.meta_path if getattr(type(f), '__name__', '') != '_Gancio322']
        sys.meta_path.insert(0, _Gancio322())
        threading.Thread(target=_sorvegliante, name='dj322', daemon=True).start()
    sys._dj322 = _VER
    return True
