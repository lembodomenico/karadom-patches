# 347 - Convertitore video karaoke NUOVO: finestra moderna, MP3 e MIDI, stile delle demo YouTube e tante scelte
_VER = 6
A_CALDO = True

import os
import re
import math
import random
import threading

_P = 'cv347_'
_FONT = {'Bahnschrift': ('bahnschrift', 'bahnschrift'), 'Calibri': ('calibri', 'calibrib'),
         'Arial': ('arial', 'arialbd'), 'Segoe UI': ('segoeui', 'segoeuib'), 'Verdana': ('verdana', 'verdanab'),
         'Tahoma': ('tahoma', 'tahomabd'), 'Trebuchet MS': ('trebuc', 'trebucbd'), 'Georgia': ('georgia', 'georgiab'),
         'Impact': ('impact', 'impact'), 'Comic Sans MS': ('comic', 'comicbd')}


_LOOK = dict(font='Bahnschrift', grassetto='1', maiuscolo='1', righe='5', posizione='centro', ingrandisci='1',
             col_testo='#FFFFFF', col_cantato='#FFD21F', alone='1', col_alone='#39D0FF', col_bordo='#040A1E', bordo='5',
             sillabe='scandite', sfondo='notte', col_sfondo='#060C1C', col_sfondo2='#1A0B3A', stelle='1', luce='1',
             firma='1', cartello='0', banda='1', conto='0', pallino='0', barra='0', logo='1', miniatura='1',
             interlinea='100', allinea='centro', ombra='0', cantate='colorate', prossime='piene', cambio='scorre',
             velo='0', movimento='0', vignetta='0', particelle='nessuna', onda='0', logo_pos='adx', finale='0', entrata='karadom')

_BASE = dict(_LOOK, stile='notte', dim='100', sillaba_auto='1', intestazione='1', file_sfondo='', scuro='20', sfoca='0',
             formato='1080', fps='30', qualita='normale', durata='intero', audio='brano', anticipo='0', da='', a='',
             logo_file='', scritta='', entrata_file='', entrata_testo='', testo_finale='Grazie per aver cantato!', codifica='h264', dissolvenza='1',
             srt='0', lrc_out='0', tono='0', velocita='100', normalizza='0', abr='256', banco='', muto4='1')

_STILI = (
    ('notte', 'Notte KaraDom', 'come le demo su YouTube', dict(_LOOK)),
    ('foto', 'Notte con foto', "foto dell'artista da internet",
     dict(_LOOK, sfondo='foto', stelle='0', luce='0')),
    ('classico', 'Classico KaraDom', 'come il monitor: 7 righe e pallino',
     dict(_LOOK, font='Calibri', maiuscolo='0', righe='7', ingrandisci='0', col_cantato='#FF0000', alone='0',
          col_bordo='#000000', bordo='2', sfondo='colore', col_sfondo='#000000', stelle='0', luce='0', firma='0',
          pallino='1', miniatura='0', entrata='nessuna')),
    ('neon', 'Neon', 'rosa acceso, equalizzatore, conto alla rovescia',
     dict(_LOOK, font='Segoe UI', maiuscolo='0', righe='3', posizione='basso', col_cantato='#FF46B4',
          col_alone='#FF46B4', col_bordo='#14001E', sillabe='scorrevoli', sfondo='sfumatura', col_sfondo='#1C0830',
          col_sfondo2='#3A0A4A', banda='0', conto='1', barra='1', onda='1', prossime='sbiadite')),
    ('pagine', 'A pagine', 'righe ferme che cambiano a blocchi, sfondo blu',
     dict(_LOOK, font='Arial', maiuscolo='1', righe='4', ingrandisci='0', col_cantato='#FFFF00', alone='0',
          col_bordo='#000000', bordo='4', sfondo='sfumatura', col_sfondo='#001A66', col_sfondo2='#000814', stelle='0',
          luce='0', firma='1', cambio='pagine', ombra='1', cantate='bianche', vignetta='1')),
    ('festa', 'Festa', 'coriandoli, luci e titolo grande all\'inizio',
     dict(_LOOK, font='Bahnschrift', grassetto='1', maiuscolo='1', righe='4', col_cantato='#39FF14', col_alone='#39FF14',
          col_bordo='#000000', bordo='6', sfondo='sfumatura', col_sfondo='#3A0050', col_sfondo2='#00204A', stelle='0',
          particelle='coriandoli', cartello='1', onda='1', cambio='dissolvenza', finale='1', vignetta='1')),
)
_FORMATI = (('1080', 'YouTube Full HD 1920x1080', 1920, 1080), ('720', 'HD 1280x720 (piu\' leggero)', 1280, 720),
            ('4k', '4K 3840x2160 (lento)', 3840, 2160), ('vert', 'Verticale 1080x1920 (Shorts, Reels, TikTok)', 1080, 1920),
            ('quad', 'Quadrato 1080x1080 (Instagram, Facebook)', 1080, 1080))
_QUALITA = {'veloce': ('veryfast', '23'), 'normale': ('fast', '20'), 'alta': ('slow', '17')}


def _chi_si():
    import os
    if (os.environ.get('COMPUTERNAME', '') or '').upper() == 'LAPTOP-G5440392':
        return True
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
                return tuple(int(x) for x in v.strip().split('.')[:3] if x.isdigit()) >= (5, 3, 12)
        except Exception:
            continue
    return False


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_347', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _cfg(k, d=None):
    try:
        from moduli.database import Database
        v = Database.get_config(_P + k, None)
        return d if v is None else str(v)
    except Exception:
        return d


def _salva(k, v):
    try:
        from moduli.database import Database
        Database.set_config(_P + k, str(v))
    except Exception:
        pass


def _t(x):
    try:
        import moduli.convertitore as mc
        return getattr(mc, '_', lambda s: s)(x)
    except Exception:
        return x


def _cnw():
    return 0x08000000 if os.name == 'nt' else 0


def _rgb(h, dif='#FFFFFF'):
    h = str(h or dif).strip().lstrip('#')
    try:
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    except Exception:
        return _rgb(dif, '#FFFFFF')


def _radice():
    try:
        import moduli.convertitore as mc
        return os.path.dirname(os.path.dirname(os.path.abspath(mc.__file__)))
    except Exception:
        return os.getcwd()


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
    voci = [(i, s) for i, (s, _t) in enumerate(sill) if (s or '').strip()]
    if len(voci) < 4:
        return sill
    intere = 0
    for i, s in voci:
        prima = sill[i - 1][0] if i > 0 else '\n'
        dopo = sill[i + 1][0] if i + 1 < len(sill) else ' '
        if (s[:1].isspace() or not prima or prima[-1:].isspace()) and (s[-1:].isspace() or not dopo or dopo[:1].isspace()):
            intere += 1
    if intere < 0.85 * len(voci):
        return sill
    nuove = []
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
    if ''.join(x for x, _ in nuove) != ''.join(x for x, _ in sill):
        return sill
    return nuove


def _lrc(path):
    base = os.path.splitext(path)[0]
    for e in ('.lrc', '.LRC'):
        f = base + e
        if os.path.isfile(f):
            break
    else:
        return []
    try:
        testo = open(f, 'rb').read().decode('utf-8', 'replace')
    except Exception:
        return []
    ms = lambda m, s: int(round((int(m) * 60 + float(s)) * 1000))
    out = []
    for r in testo.splitlines():
        m = re.match(r'^\s*\[(\d+):(\d+(?:[.:]\d+)?)\](.*)$', r)
        if not m:
            continue
        t0 = ms(m.group(1), m.group(2).replace(':', '.'))
        resto = m.group(3)
        parole = list(re.finditer(r'<(\d+):(\d+(?:\.\d+)?)>([^<]*)', resto))
        if parole:
            for k, p in enumerate(parole):
                txt = p.group(3)
                if txt.strip():
                    out.append((('\n' if k == 0 and out else '') + txt, ms(p.group(1), p.group(2))))
        elif resto.strip():
            out.append((('\n' if out else '') + resto.strip(), t0))
    return out


def _tag(path):
    art = tit = ''
    cop = None
    try:
        from mutagen.id3 import ID3
        tg = ID3(path)
        if tg.get('TPE1'):
            art = str(tg.get('TPE1').text[0])
        if tg.get('TIT2'):
            tit = str(tg.get('TIT2').text[0])
        for k in tg.keys():
            if k.startswith('APIC'):
                cop = tg[k].data
                if getattr(tg[k], 'type', 0) == 3:
                    break
    except Exception:
        pass
    nome = os.path.splitext(os.path.basename(path))[0]
    nome = re.sub(r'\s*\((?:voce guida|base|karaoke)\)\s*', ' ', nome, flags=re.I)
    nome = re.sub(r'\s+by\s+\S+\s*$', '', nome, flags=re.I).strip()
    if ' - ' in nome:
        a, b = nome.split(' - ', 1)
    else:
        a, b = '', nome
    art, tit = (art or a).strip(), (tit or b).strip()
    tit = re.sub(r'\s+\d+$', '', tit)
    tit = re.sub(r'(?:\s+(?:m-?live|mlive|ok|ss|base|midi|kar|karaoke|mbase|mid))+\s*$', '', tit, flags=re.I).strip() or tit
    return art, tit, cop


def _durata(path):
    import subprocess
    try:
        r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of',
                            'default=noprint_wrappers=1:nokey=1', path], capture_output=True, text=True,
                           timeout=20, creationflags=_cnw())
        return float(r.stdout.strip())
    except Exception:
        return 0.0


def _midi(path):
    return os.path.splitext(path)[1].lower() in ('.mid', '.midi', '.kar')


def _guida_di(path):
    norm = lambda x: re.sub(r'[^a-z0-9]', '', x.lower())
    cartella, nome = os.path.split(path)
    cuore = re.sub(r'\s+by\s+\S+\s*$', '', os.path.splitext(nome)[0], flags=re.I)
    cuore = norm(re.sub(r'\((?:voce guida|base)\)', '', cuore, flags=re.I))
    if not cuore or 'voceguida' in norm(nome):
        return None
    try:
        for f in os.listdir(cartella):
            if f != nome and f.lower().endswith('.mp3') and 'voceguida' in norm(f) and cuore in norm(f):
                return os.path.join(cartella, f)
    except Exception:
        pass
    return None


def _leggi(path):
    import moduli.convertitore as mc
    art, tit, cop = _tag(path)
    if _midi(path):
        import moduli.midi_mp3_exporter as ME
        sill, acapo = [], False
        for t, ms in (ME._extract_sylt_items(path) or []):
            t = str(t)
            if t == '__BLANK__':
                acapo = True
                continue
            sill.append((('\n' + t.lstrip('\r\n')) if acapo else t, float(ms)))
            acapo = False
        dur = (max(ms for _t, ms in sill) / 1000.0 + 6) if sill else 0.0
        return dict(sill=sill, art=art, tit=tit, cop=None, dur=dur, guida=None, fonte='midi')
    sill = [(t, float(ms)) for t, ms in (mc.SYLTExtractor.extract_from_mp3(path) or [])]
    fonte = 'sylt'
    if not sill:
        sill = [(t, float(ms)) for t, ms in _lrc(path)]
        fonte = 'lrc' if sill else ''
    return dict(sill=sill, art=art, tit=tit, cop=cop, dur=_durata(path), guida=_guida_di(path), fonte=fonte)


def _banchi():
    import moduli.midi_mp3_exporter as ME
    out, visti = [], set()

    def metti(p, nome):
        if p and os.path.isfile(p) and os.path.normcase(os.path.abspath(p)) not in visti:
            visti.add(os.path.normcase(os.path.abspath(p)))
            out.append((p, nome))
    try:
        from moduli.database import Database
        b = Database.get_config('exp_banco_path', '') or ''
        metti(b, _t('Expander') + ': ' + os.path.splitext(os.path.basename(b))[0])
        b = Database.get_config('soundfont_path', '') or ''
        metti(b, os.path.splitext(os.path.basename(b))[0])
    except Exception:
        pass
    try:
        for cart in ME._cartelle_soundfont():
            try:
                for f in sorted(os.listdir(str(cart))):
                    if f.lower().endswith(('.sf2', '.sf3')):
                        metti(os.path.join(str(cart), f), os.path.splitext(f)[0])
            except Exception:
                pass
    except Exception:
        pass
    return out


def _midi_in_mp3(midi, mp3, prog, log, tieni, o=None):
    import moduli.midi_mp3_exporter as ME
    o = o or {}
    sf = ME._find_soundfont()
    soft = False
    scelto = o.get('banco') or ''
    try:
        from moduli.database import Database
        exp = Database.get_config('exp_banco_path', '') or ''
        if scelto and os.path.isfile(scelto):
            sf = scelto
            soft = bool(exp) and os.path.normcase(os.path.abspath(exp)) == os.path.normcase(os.path.abspath(scelto))
        elif ME._expander_software_attivo():
            if exp and os.path.isfile(exp):
                sf = exp
            soft = True
    except Exception:
        if scelto and os.path.isfile(scelto):
            sf = scelto
    if not sf:
        raise RuntimeError(_t("Nessun suono per il MIDI: scegli un SoundFont o l'expander nel Mixer"))
    muti = [3] if o.get('muto4') == '1' else []
    log('[347] MIDI: banco %s%s' % (os.path.basename(sf), ', canale 4 tolto' if muti else ''))
    ex = ME.MidiMp3Exporter(midi, mp3, sf, bitrate_kbps=320, enhance=True,
                            progress_callback=lambda v, t='': prog(v), log_callback=log, soft_fx=soft,
                            muted_channels=muti)
    tieni(ex)
    ex.run()


def _intestazione_via(righe, info):
    norm = lambda x: re.sub(r'[^a-z0-9]', '', x.lower())
    nomi = [norm(info.get('tit') or ''), norm(info.get('art') or '')]
    nomi = [n for n in nomi if len(n) >= 3]
    segni = re.compile(r'rights|reserved|\(c\)|\u00a9|copyright|m-?live|www\.|http|\.com\b|\.it\b|edizioni|'
                       r'arrangiat|realizzat|\bby\b.*\d|\d{4}.*\bby\b|\bsrl\b|\bs\.r\.l|publishing|\bltd\b|\binc\b|gmbh|'
                       r'\brecords\b|\bemi\b|universal music|sony music|warner|\bbmg\b|\bsugar\b|'
                       r'^\s*(?:sincro|sync|synchro|testo|base|arr\.?|midi|realizzazione)?\s*by\s+[\w.&\'-]+(?:\s+[\w.&\'-]+)?\s*$', re.I)
    tolte = 0
    while righe and tolte < 16:
        t = ''.join(x[0] for x in righe[0]).strip()
        n = norm(t)
        if not n:
            righe = righe[1:]
            continue
        tra = re.fullmatch(r'["\'\u201c\u201d\u00ab(\[].*["\'\u201c\u201d\u00bb)\]]', t) is not None
        virg = re.search(r'["\u201c\u201d\u00ab\u00bb()\[\]]', t) is not None
        dentro = virg and any((len(n) >= 4 and n in m) or (len(m) >= 4 and m in n) for m in nomi)
        presto = righe[0][0][1] < 2500
        muto = re.fullmatch(r'\(?\s*(?:instrumental|strumentale|intro|music|musica)\s*\)?', t, re.I) is not None
        if tra or dentro or presto or muto or segni.search(t):
            righe = righe[1:]
            tolte += 1
            continue
        break
    return righe


def _righe(ev, o, maxc, info=None):
    maiu = o['maiuscolo'] == '1'
    righe, cur = [], []
    for t, ms in ev:
        nuova = t.startswith(('\r', '\n'))
        t = t.replace('\r', '\n')
        if nuova and cur:
            righe.append(cur)
            cur = []
        pezzi = t.split('\n')
        for j, p in enumerate(pezzi):
            if j > 0 and cur:
                righe.append(cur)
                cur = []
            if p:
                cur.append([p.upper() if maiu else p, float(ms), None])
    if cur:
        righe.append(cur)
    tutte = [s for r in righe for s in r]
    for a, b in zip(tutte, tutte[1:]):
        a[2] = min(b[1], a[1] + 1500)
    if tutte:
        tutte[-1][2] = tutte[-1][1] + 800
    for s in tutte:
        if s[2] <= s[1]:
            s[2] = s[1] + 1
    vuota = lambda r: not re.sub(r'[-_=*~.\s]', '', ''.join(s[0] for s in r))
    if o.get('cartello') == '1' and info:
        righe = _intestazione_via(righe, info)
    if o['intestazione'] != '1':
        for i, r in enumerate(righe[:9]):
            if vuota(r) and ''.join(s[0] for s in r).strip():
                righe = righe[i + 1:]
                break
    out = []
    for r in righe:
        out += _spezza(r, maxc)
    return [r for r in out if not vuota(r)]


def _spezza(r, maxc):
    testo = ''.join(s[0] for s in r).strip()
    if len(testo) <= maxc and len(testo.split()) <= 6:
        return [r]
    tagli = [i for i in range(1, len(r)) if r[i - 1][0].endswith(' ') or r[i][0].startswith(' ')]
    if not tagli:
        return [r]
    lun = lambda a, b: len(''.join(s[0] for s in r[a:b]).strip())
    punt = [k for k in tagli if re.search(r'[,;:.!?]\s*$', ''.join(s[0] for s in r[:k]))
            and lun(0, k) <= maxc and lun(k, len(r)) <= maxc]
    i = min(punt or tagli, key=lambda k: max(lun(0, k), lun(k, len(r))))
    return _spezza(r[:i], maxc) + _spezza(r[i:], maxc)


def _font(nome, px, grassetto):
    from PIL import ImageFont
    cart = os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
    cp = _FONT.get(nome, ('arial', 'arialbd'))
    for f in (cp[1 if grassetto else 0], cp[0], 'arialbd', 'arial'):
        p = os.path.join(cart, f + '.ttf')
        if os.path.exists(p):
            try:
                ft = ImageFont.truetype(p, max(6, int(px)))
                if f == 'bahnschrift':
                    try:
                        ft.set_variation_by_axes([700 if grassetto else 400, 85 if grassetto else 100])
                    except Exception:
                        pass
                return ft
            except Exception:
                continue
    return ImageFont.load_default()


class _Riga(object):
    def __init__(self, sil, f, o, k, W):
        from PIL import Image, ImageDraw, ImageFilter
        self.W = W
        self.testo = ''.join(s[0] for s in sil)
        lead = len(self.testo) - len(self.testo.lstrip())
        self.testo = self.testo.strip()
        ingr = 0.15 if o['ingrandisci'] == '1' else 0.0
        maxw = W * (0.86 if o['allinea'] == 'sinistra' else 0.9) / (1 + ingr)
        px = f.size
        while f.getlength(self.testo) > maxw and px > 10:
            px -= 2
            f = _font(o['font'], px, o['grassetto'] == '1')
        bordo = max(0, int(round(float(o['bordo'] or 0) * k)))
        alone = o['alone'] == '1'
        pad = int(30 * k) + bordo + (int(42 * k) if alone else 0)
        self.w = int(f.getlength(self.testo)) + 2 * pad
        asc, desc = f.getmetrics()
        self.h = asc + desc + 2 * pad
        self.pad, self.asc = pad, asc
        org = (pad, pad)
        bordo_c = _rgb(o['col_bordo'], '#000000')

        def disegna(c, sb):
            im = Image.new('RGBA', (self.w, self.h), (0, 0, 0, 0))
            ImageDraw.Draw(im).text(org, self.testo, font=f, fill=c, stroke_width=sb, stroke_fill=bordo_c)
            return im
        self.bianca = disegna(_rgb(o['col_testo']), bordo)
        if o['ombra'] == '1':
            om = Image.new('RGBA', (self.w, self.h), (0, 0, 0, 0))
            dx = max(2, int(6 * k))
            ImageDraw.Draw(om).text((org[0] + dx, org[1] + dx), self.testo, font=f, fill=(0, 0, 0, 190),
                                    stroke_width=bordo, stroke_fill=(0, 0, 0, 190))
            om = om.filter(ImageFilter.GaussianBlur(max(1, 4 * k)))
            self.bianca = Image.alpha_composite(om, self.bianca)
        self.colorata = disegna(_rgb(o['col_cantato'], '#FFD21F'), bordo + (max(1, int(3 * k)) if alone else 0))
        self.glow = None
        if alone:
            gc = _rgb(o['col_alone'], '#39D0FF') + (210,)
            g = Image.new('RGBA', (self.w, self.h), (0, 0, 0, 0))
            ImageDraw.Draw(g).text(org, self.testo, font=f, fill=gc, stroke_width=bordo + max(1, int(9 * k)), stroke_fill=gc)
            g = g.filter(ImageFilter.GaussianBlur(max(1, 13 * k)))
            g.putalpha(g.getchannel('A').point(lambda v: min(255, int(v * 1.8))))
            self.glow = g
        X = lambda n: org[0] + f.getlength(self.testo[:max(0, min(n, len(self.testo)))])
        self.passi, self.centri = [], []
        kk = -lead
        for s in sil:
            txt, a, b = s[0], s[1], s[2]
            if txt.strip():
                ini = kk + (len(txt) - len(txt.lstrip()))
                x0, x1 = X(ini), X(kk + len(txt.rstrip()))
                self.passi.append((a, b, x0, x1))
                self.centri.append((a, (x0 + x1) / 2.0))
            kk += len(txt)
        self.passi.sort()
        self.xfine = max([x1 for _a, _b, _x0, x1 in self.passi] or [0])
        self.scorre = o['sillabe'] == 'scorrevoli'
        self.t0, self.t1 = sil[0][1], sil[-1][2]
        self._cache = {}

    def wipe(self, t):
        x = 0.0
        for a, b, x0, x1 in self.passi:
            if t < a:
                break
            if self.scorre and t < b:
                x = max(x, x0 + (x1 - x0) * (t - a) / max(1.0, b - a))
                break
            x = max(x, x1)
        return x

    def posa(self, img, cx, cy, t, alfa=1.0, scala=1.0, sx=None):
        from PIL import Image
        wx = int(self.wipe(t))
        chiave = (wx, round(scala, 3))
        lay = self._cache.get(chiave)
        if lay is None:
            lay = self.bianca.copy()
            if wx > 0:
                if self.glow is not None:
                    l2 = Image.new('RGBA', lay.size, (0, 0, 0, 0))
                    l2.paste(self.glow if wx >= self.xfine else self.glow.crop((0, 0, wx, self.h)), (0, 0))
                    lay = Image.alpha_composite(l2, lay)
                lay.alpha_composite(self.colorata.crop((0, 0, wx, self.h)), (0, 0))
            if abs(scala - 1.0) > 0.005:
                lay = lay.resize((max(1, int(lay.width * scala)), max(1, int(lay.height * scala))), Image.BICUBIC)
            if len(self._cache) > 6:
                self._cache.clear()
            self._cache[chiave] = lay
        x0 = int(sx - self.pad * scala) if sx is not None else int(cx - lay.width / 2)
        y0 = int(cy - lay.height / 2)
        if alfa < 0.999:
            lay = lay.copy()
            lay.putalpha(lay.getchannel('A').point(lambda v: int(v * alfa)))
        W, H = img.size
        a0, b0 = max(0, -x0), max(0, -y0)
        a1, b1 = min(lay.width, W - x0), min(lay.height, H - y0)
        if a1 > a0 and b1 > b0:
            img.alpha_composite(lay.crop((a0, b0, a1, b1)), (x0 + a0, y0 + b0))
        return x0, y0, lay.width / float(self.w)

class _SfondoVideo(object):
    def __init__(self, path, W, H, fps, scuro):
        import subprocess
        self.W, self.H, self.scuro = W, H, scuro
        vf = 'scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,fps=%d' % (W, H, W, H, fps)
        self.p = subprocess.Popen(['ffmpeg', '-v', 'error', '-stream_loop', '-1', '-i', path, '-an', '-vf', vf,
                                   '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE,
                                  stdin=subprocess.DEVNULL, creationflags=_cnw() | 0x00004000)
        self.ultimo = None

    def leggi(self):
        from PIL import Image
        import numpy as np
        n = self.W * self.H * 3
        b = self.p.stdout.read(n)
        if len(b) == n:
            a = np.frombuffer(b, np.uint8).reshape(self.H, self.W, 3)
            if self.scuro > 0:
                a = (a.astype(np.float32) * (1 - self.scuro)).astype(np.uint8)
            self.ultimo = Image.fromarray(a).convert('RGBA')
        if self.ultimo is None:
            self.ultimo = Image.new('RGBA', (self.W, self.H), (0, 0, 0, 255))
        return self.ultimo.copy()

    def chiudi(self):
        try:
            self.p.kill()
        except Exception:
            pass


def _riempi(im, W, H, alto=False):
    from PIL import Image
    r = max(W / float(im.width), H / float(im.height))
    im = im.resize((int(im.width * r + 1), int(im.height * r + 1)), Image.LANCZOS)
    x0 = (im.width - W) // 2
    y0 = max(0, (im.height - H) // 6) if alto else (im.height - H) // 2
    return im.crop((x0, y0, x0 + W, y0 + H))


def _foto_artista(artista, log=print):
    import json as _j
    import io
    import time as _tm
    import urllib.request
    import urllib.parse
    import urllib.error
    from PIL import Image
    if not (artista or '').strip():
        return None
    cart = os.path.join(os.environ.get('LOCALAPPDATA', os.path.expanduser('~')), 'KaraDom', 'foto_artisti')
    os.makedirs(cart, exist_ok=True)
    nome = re.sub(r'[\\/:*?"<>|]', '_', artista.strip())
    f = os.path.join(cart, nome + '.jpg')
    if os.path.exists(f):
        return f
    if os.path.exists(f + '.nessuna'):
        return None
    UA = {'User-Agent': 'KaraDomVideo/1.0'}

    def scarica(u, prove=4):
        for k in range(prove):
            try:
                _tm.sleep(0.5)
                return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30).read()
            except urllib.error.HTTPError as er:
                if er.code != 429 or k == prove - 1:
                    raise
                _tm.sleep(5 * (k + 1))
    api = lambda u: _j.loads(scarica(u))
    MUSICA = {'Q177220', 'Q639669', 'Q488205', 'Q2252262', 'Q36834', 'Q855091', 'Q753110', 'Q183945', 'Q1259917',
              'Q130857', 'Q386854', 'Q2643890', 'Q1198887', 'Q584301', 'Q158852', 'Q1075651', 'Q806349'}
    GRUPPI = {'Q215380', 'Q2088357', 'Q5741069', 'Q9212979', 'Q281643', 'Q641066', 'Q56816954'}
    url = None
    try:
        q = urllib.parse.quote(artista)
        d = api('https://www.wikidata.org/w/api.php?action=wbsearchentities&search=%s&language=it&uselang=it'
                '&type=item&limit=10&format=json' % q)
        ids = [x['id'] for x in d.get('search', [])]
        if ids:
            e = api('https://www.wikidata.org/w/api.php?action=wbgetentities&ids=%s&props=claims&format=json'
                    % '|'.join(ids))['entities']
            for i in ids:
                c = e[i].get('claims', {})

                def v(k):
                    s = set()
                    for x in c.get(k, []):
                        val = x['mainsnak'].get('datavalue', {}).get('value')
                        if isinstance(val, dict) and val.get('id'):
                            s.add(val['id'])
                    return s
                if not (v('P106') & MUSICA or v('P31') & GRUPPI):
                    continue
                img = [x['mainsnak'].get('datavalue', {}).get('value') for x in c.get('P18', [])]
                img = [x for x in img if isinstance(x, str) and x.lower().endswith(('.jpg', '.jpeg', '.png'))]
                if img:
                    d2 = api('https://commons.wikimedia.org/w/api.php?action=query&titles=%s&prop=imageinfo'
                             '&iiprop=url|size&iiurlwidth=1920&format=json' % urllib.parse.quote('File:' + img[0]))
                    ii = list(d2['query']['pages'].values())[0]['imageinfo'][0]
                    url = ii.get('thumburl') or ii['url']
                break
        if not url:
            d = api('https://it.wikipedia.org/w/api.php?action=query&titles=%s&prop=pageimages&piprop=original'
                    '&redirects=1&format=json' % q)
            for pg in d.get('query', {}).get('pages', {}).values():
                o = pg.get('original')
                if o and o['width'] >= 300 and o['source'].lower().split('?')[0].endswith(('.jpg', '.jpeg', '.png')):
                    url = o['source']
        if not url:
            open(f + '.nessuna', 'w').close()
            return None
        Image.open(io.BytesIO(scarica(url))).convert('RGB').save(f, quality=92)
        return f
    except Exception as e:
        log('[347] foto artista: %s' % str(e)[:120])
        return None


def _fai_sfondo(o, W, H, info, fps, log=print):
    from PIL import Image, ImageFilter
    import numpy as np
    tipo = o['sfondo']
    scuro = max(0.0, min(0.9, float(o['scuro'] or 0) / 100.0))
    sfoca = max(0.0, float(o['sfoca'] or 0))
    im, foto = None, False
    if tipo == 'file':
        f = o['file_sfondo']
        if f and os.path.isfile(f):
            if os.path.splitext(f)[1].lower() in ('.mp4', '.mov', '.mkv', '.webm', '.avi', '.m4v', '.wmv'):
                return None, _SfondoVideo(f, W, H, fps, scuro), True
            try:
                im = _riempi(Image.open(f).convert('RGB'), W, H)
                foto = True
            except Exception:
                im = None
    elif tipo == 'copertina' and info.get('cop'):
        try:
            import io
            c = Image.open(io.BytesIO(info['cop'])).convert('RGB')
            im = _riempi(c, W, H).filter(ImageFilter.GaussianBlur(max(2, 22 * H / 1080.0)))
            scuro = max(scuro, 0.35)
            foto = True
        except Exception:
            im = None
    elif tipo == 'foto':
        fa = _foto_artista(info.get('art', ''), log)
        if fa:
            im = _riempi(Image.open(fa).convert('RGB'), W, H, alto=True)
            im = Image.blend(Image.blend(Image.new(im.mode, im.size, 0), im, 0.80), Image.new('RGB', (W, H), (6, 12, 40)), 0.15)
            foto = True
    if im is not None:
        if sfoca > 0:
            im = im.filter(ImageFilter.GaussianBlur(sfoca * H / 1080.0))
        if scuro > 0:
            im = Image.blend(Image.new(im.mode, im.size, 0), im, 1 - scuro)
        return im.convert('RGBA'), None, foto
    if tipo == 'colore':
        return Image.new('RGBA', (W, H), _rgb(o['col_sfondo'], '#000000') + (255,)), None, False
    c = _rgb(o['col_sfondo'], '#060C1C') if tipo == 'notte' else (6, 12, 28)
    g = np.linspace(0, 1, H)[:, None] * np.ones((1, W))
    if tipo == 'sfumatura':
        c2 = _rgb(o.get('col_sfondo2'), '#1A0B3A')
        c = _rgb(o['col_sfondo'], '#060C1C')
        a = np.dstack([c[j] + (c2[j] - c[j]) * g for j in range(3)])
        return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGBA'), None, False
    a = np.dstack([c[0] + 14 * g, c[1] + 10 * g, c[2] + 60 * g])
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGBA'), None, False


def _audio_rms(path, ss=0.0, dur=None):
    import subprocess
    import numpy as np
    try:
        cmd = ['ffmpeg', '-v', 'error']
        if ss:
            cmd += ['-ss', '%.3f' % ss]
        if dur:
            cmd += ['-t', '%.3f' % dur]
        cmd += ['-i', path, '-ac', '1', '-ar', '12000', '-f', 's16le', '-']
        r = subprocess.run(cmd, capture_output=True, creationflags=_cnw(), timeout=180)
        return np.frombuffer(r.stdout, np.int16).astype(np.float32) / 32768.0
    except Exception:
        return None


class _Video(object):
    def __init__(self, o, ev, info, W, H, fps, log=print, audio=None):
        from PIL import Image, ImageDraw, ImageFilter
        import numpy as np
        o = dict(o)
        self.o, self.W, self.H, self.fps, self.audio = o, W, H, fps, audio
        self.vel = max(0.5, min(2.0, float(o.get('velocita') or 100) / 100.0))
        verticale = H > W * 1.05
        quadro = abs(H - W) <= W * 0.05
        maxc = 20 if verticale else (24 if quadro else 32)
        base = min(W / 1920.0, H / 1080.0)
        self.k = k = base
        fp = 118 * base * (32.0 / maxc if (verticale or quadro) else 1.0) * max(0.5, min(1.6, float(o['dim'] or 100) / 100.0))
        if o['font'] != 'Bahnschrift':
            fp *= 0.92
        self.N = n = max(1, int(o['righe'] or 5))
        passo = fp * 1.34 * max(0.7, min(1.8, float(o['interlinea'] or 100) / 100.0))
        spazio = H * (0.78 if o['firma'] == '1' else 0.86)
        if n * passo > spazio:
            r = spazio / (n * passo)
            passo *= r
            fp *= r
        self.passo = passo
        if o['posizione'] == 'centro' or o['cambio'] == 'pagine':
            self.centro = n // 2
            self.y0 = H / 2.0 - ((n - 1) / 2.0 - self.centro) * passo
        else:
            self.centro = max(0, n - 2)
            self.y0 = H * (0.76 if o['onda'] == '1' else 0.84) - (n - 1 - self.centro) * passo
        self.ingr = 0.15 if o['ingrandisci'] == '1' and o['cambio'] != 'pagine' else 0.0
        f = _font(o['font'], fp, o['grassetto'] == '1')
        self.righe = [_Riga(r, f, o, k, W) for r in _righe(ev, o, maxc, info)]
        self.cambi = []
        for i in range(1, len(self.righe)):
            fine = self.righe[i - 1].t1 + 400
            self.cambi.append(min(max(fine, self.righe[i].t0 - 1200), self.righe[i].t0 - 150))
        self.ts = sorted(s[0] for r in self.righe for s in r.passi)
        bg, self.vbg, foto = _fai_sfondo(o, W, H, info, fps, log)
        if foto and o['firma'] == '1' and bg is not None:
            y, x = np.mgrid[0:H, 0:W].astype(np.float32)
            om = np.clip(1.15 - np.sqrt((x / (1100.0 * base)) ** 2 + (y / (260.0 * base)) ** 2), 0, 1) ** 0.8 * 0.85
            a = np.asarray(bg.convert('RGB')).astype(np.float32) * (1 - om[..., None]) + np.array([4, 10, 30], np.float32) * om[..., None]
            bg = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGBA')
        if o['sfondo'] in ('foto', 'copertina') and not foto:
            o['stelle'] = o['luce'] = '1'
        self.vign = None
        if o['vignetta'] == '1':
            y, x = np.mgrid[0:H, 0:W].astype(np.float32)
            d = np.sqrt(((x - W / 2.0) / (W / 2.0)) ** 2 + ((y - H / 2.0) / (H / 2.0)) ** 2)
            al = (np.clip(d - 0.55, 0, 1) / 0.85) ** 1.6 * 210
            v = np.zeros((H, W, 4), np.uint8)
            v[..., 3] = np.clip(al, 0, 255).astype(np.uint8)
            self.vign = Image.fromarray(v, 'RGBA')
        self.bg_grande = None
        if bg is not None and o['movimento'] == '1':
            self.bg_grande = bg.resize((int(W * 1.1) + 2, int(H * 1.1) + 2), Image.BICUBIC)
            if self.vign is not None:
                pass
        elif bg is not None and self.vign is not None:
            bg = Image.alpha_composite(bg, self.vign)
            self.vign = None
        self.bg = bg
        random.seed(4)
        self.stelle = [(random.randint(0, W), random.randint(0, H), max(1, int(random.choice([1, 1, 2, 2, 3]) * max(0.5, base))),
                        random.uniform(0, 6.28), random.uniform(0.6, 2.2)) for _ in range(int(260 * W * H / (1920.0 * 1080)) + 40)] \
            if o['stelle'] == '1' else []
        random.seed(9)
        np_ = int(70 * W * H / (1920.0 * 1080)) + 20
        colori = [(255, 70, 180), (57, 208, 255), (255, 210, 31), (57, 255, 20), (168, 85, 247), (255, 138, 0)]
        self.part = [(random.uniform(0, W), random.uniform(0, H + 40), random.uniform(40, 140) * base,
                      random.uniform(3, 9) * base, random.uniform(0, 6.28), random.choice(colori))
                     for _ in range(np_)] if o['particelle'] in ('neve', 'bolle', 'coriandoli') else []
        self.luce = None
        if o['luce'] == '1':
            L = int(1000 * base)
            lc = _rgb(o['col_alone'], '#39D0FF') if o['alone'] == '1' else (80, 170, 255)
            luce = Image.new('RGBA', (L, L), (0, 0, 0, 0))
            ld = ImageDraw.Draw(luce)
            ld.ellipse((L * 0.08, L * 0.08, L * 0.92, L * 0.92), outline=lc + (130,), width=max(2, int(6 * base)))
            ld.ellipse((L * 0.12, L * 0.12, L * 0.88, L * 0.88), fill=(int(lc[0] * 0.5), int(lc[1] * 0.5), int(lc[2] * 0.8), 70))
            self.luce = luce.filter(ImageFilter.GaussianBlur(max(2, 30 * base)))
            self._luci = {}
        self.lv = 0.0
        self.eq = None
        self.velo = None
        if o['velo'] == '1' and self.righe:
            vw = int(W * 0.94)
            vh = int(n * passo + passo * 0.35)
            v = Image.new('RGBA', (vw, vh), (0, 0, 0, 0))
            ImageDraw.Draw(v).rounded_rectangle((0, 0, vw - 1, vh - 1), int(28 * base), fill=(0, 0, 0, 120))
            self.velo = v.filter(ImageFilter.GaussianBlur(max(1, 6 * base)))
        self.firma = None
        art, tit = (info.get('art') or '').strip(), (info.get('tit') or '').strip()
        celeste = _rgb(o['col_alone'], '#39D0FF') if o['alone'] == '1' else (57, 208, 255)
        if o['firma'] == '1' and (art or tit):
            fa, ft = _font('Bahnschrift', 44 * base, True), _font('Bahnschrift', 58 * base, True)
            self.firma = Image.new('RGBA', (int(W * 0.7), int(150 * base) + 4), (0, 0, 0, 0))
            fd = ImageDraw.Draw(self.firma)
            fd.text((44 * base, 22 * base), art.upper(), font=fa, fill=celeste)
            fd.text((44 * base, 72 * base), tit.upper(), font=ft, fill='white')
        self.cartello = None
        if o['cartello'] == '1' and (art or tit) and self.righe:
            cw, ch = int(W * 0.94), int(H * 0.5)
            cimg = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
            cd = ImageDraw.Draw(cimg)
            ftc = _font('Bahnschrift', 150 * base, True)
            while ftc.getlength(tit.upper()) > cw * 0.95 and ftc.size > 20:
                ftc = _font('Bahnschrift', ftc.size - 4, True)
            fac = _font('Bahnschrift', 64 * base, True)
            cd.text((cw / 2, ch * 0.42), tit.upper(), font=ftc, fill=_rgb(o['col_cantato'], '#FFD21F'), anchor='mm',
                    stroke_width=max(2, int(8 * base)), stroke_fill=_rgb(o['col_bordo'], '#000000'))
            cd.text((cw / 2, ch * 0.78), art.upper(), font=fac, fill='white', anchor='mm',
                    stroke_width=max(1, int(4 * base)), stroke_fill=_rgb(o['col_bordo'], '#000000'))
            self.cartello = cimg
        self.logo = None
        if o['logo'] == '1':
            try:
                lf = o.get('logo_file') or ''
                if not (lf and os.path.isfile(lf)):
                    lf = os.path.join(_radice(), 'img', 'logo_stage.png')
                lg = Image.open(lf).convert('RGBA')
                lw = max(20, int(220 * min(W, H * 16 / 9.0) / 1920.0))
                lh = max(1, int(lg.height * lw / float(lg.width)))
                if lh > 140 * base:
                    lh = int(140 * base)
                    lw = max(1, int(lg.width * lh / float(lg.height)))
                self.logo = lg.resize((lw, lh), Image.LANCZOS)
            except Exception:
                self.logo = None
        self.scritta = None
        sc = (o.get('scritta') or '').strip()
        if sc:
            fs = _font('Bahnschrift', 40 * base, True)
            sw = int(fs.getlength(sc)) + int(40 * base)
            sim = Image.new('RGBA', (min(W, sw), int(70 * base) + 4), (0, 0, 0, 0))
            ImageDraw.Draw(sim).text((sim.width / 2, sim.height / 2), sc, font=fs, fill='white', anchor='mm',
                                     stroke_width=max(1, int(3 * base)), stroke_fill=_rgb(o['col_bordo'], '#000000'))
            self.scritta = sim
        self.fine_canto = (self.righe[-1].t1 + 1500) if self.righe else None
        self.finale = None
        if o['finale'] == '1' and self.righe:
            fw, fh = int(W * 0.94), int(H * 0.6)
            fim = Image.new('RGBA', (fw, fh), (0, 0, 0, 0))
            fd = ImageDraw.Draw(fim)
            tf = (o.get('testo_finale') or '').strip() or 'Grazie per aver cantato!'
            ff = _font('Bahnschrift', 120 * base, True)
            while ff.getlength(tf) > fw * 0.95 and ff.size > 20:
                ff = _font('Bahnschrift', ff.size - 4, True)
            fd.text((fw / 2, fh * 0.38), tf, font=ff, fill=_rgb(o['col_cantato'], '#FFD21F'), anchor='mm',
                    stroke_width=max(2, int(7 * base)), stroke_fill=_rgb(o['col_bordo'], '#000000'))
            sotto = ' - '.join(x for x in (art, tit) if x)
            if sotto:
                fd.text((fw / 2, fh * 0.66), sotto.upper(), font=_font('Bahnschrift', 56 * base, True), fill='white',
                        anchor='mm', stroke_width=max(1, int(3 * base)), stroke_fill=_rgb(o['col_bordo'], '#000000'))
            self.finale = fim

    def corrente(self, t):
        c = 0
        for i, tc in enumerate(self.cambi):
            if t >= tc:
                c = i + 1
            else:
                break
        p = 1.0
        if c > 0:
            p = min(1.0, (t - self.cambi[c - 1]) / 350.0)
            p = 1 - (1 - p) ** 3
        return c, p

    def _rms(self, t):
        import numpy as np
        if self.audio is None or not len(self.audio):
            return 0.25 + 0.15 * math.sin(t * 2.0)
        i = int(t * self.vel * 12000)
        seg = self.audio[max(0, i - 600):i + 600]
        return float(np.sqrt(np.mean(seg ** 2))) if len(seg) else 0.0

    def _posti(self, ms):
        N, ce, R = self.N, self.centro, self.righe
        c, p = self.corrente(ms)
        out = []
        modo = self.o['cambio']
        if modo == 'pagine':
            pag = c // N
            a = 1.0
            if c > 0 and c % N == 0 and p < 1.0:
                for i in range(N):
                    kk = (pag - 1) * N + i
                    if 0 <= kk < len(R):
                        out.append((kk, i, 1.0 - p, 1.0))
                a = p
            for i in range(N):
                kk = pag * N + i
                if kk < len(R):
                    out.append((kk, i, a, 1.0))
            return c, out
        scala = lambda pos: 1.0 + self.ingr * max(0.0, 1.0 - abs(pos - ce)) if self.ingr else 1.0
        if modo == 'dissolvenza':
            for stato, alfa in ((c, p), (c - 1, 1.0 - p)):
                if stato < 0 or alfa <= 0.01:
                    continue
                for kk in range(stato - ce, stato - ce + N):
                    if 0 <= kk < len(R):
                        pos = kk - stato + ce
                        out.append((kk, pos, alfa, scala(pos)))
            return c, out
        for kk in range(max(0, c - ce - 1), min(len(R), c - ce + N + 1)):
            pos = kk - c + (1 - p) + ce
            if pos < -1 or pos > N:
                continue
            al = 1.0 if 0 <= pos <= N - 1 else max(0.0, 1 - abs(pos - (0 if pos < 0 else N - 1)))
            if al > 0.02:
                out.append((kk, pos, al, scala(pos)))
        return c, out

    def _y(self, pos):
        if self.o['cambio'] == 'pagine':
            return self.H / 2.0 - ((self.N - 1) / 2.0 - pos) * self.passo
        return self.y0 + (pos - self.centro) * self.passo

    def fondo(self, ms):
        from PIL import ImageDraw
        W, H, k, o = self.W, self.H, self.k, self.o
        t = ms / 1000.0
        if self.vbg is not None:
            img = self.vbg.leggi()
        elif self.bg_grande is not None:
            bw, bh = self.bg_grande.size
            x = int((math.sin(t * 2 * math.pi / 40.0) + 1) / 2 * (bw - W))
            y = int((math.cos(t * 2 * math.pi / 55.0) + 1) / 2 * (bh - H))
            img = self.bg_grande.crop((x, y, x + W, y + H))
        else:
            img = self.bg.copy()
        if self.vign is not None:
            img.alpha_composite(self.vign)
        d = ImageDraw.Draw(img)
        for x, y, r, ph, sp in self.stelle:
            a = int(140 + 115 * math.sin(ph + t * sp))
            d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, a))
        if self.part:
            tipo = o['particelle']
            for x0, y0, sp, r, ph, col in self.part:
                x = x0 + math.sin(t * 0.8 + ph) * 25 * k
                if tipo == 'bolle':
                    y = H + 20 - ((y0 + sp * t) % (H + 40))
                    d.ellipse((x - r * 1.6, y - r * 1.6, x + r * 1.6, y + r * 1.6), outline=(255, 255, 255, 150),
                              width=max(1, int(2 * k)))
                elif tipo == 'neve':
                    y = (y0 + sp * t) % (H + 40) - 20
                    d.ellipse((x - r * 0.6, y - r * 0.6, x + r * 0.6, y + r * 0.6), fill=(255, 255, 255, 210))
                else:
                    y = (y0 + sp * 1.6 * t) % (H + 40) - 20
                    lw = abs(math.sin(t * 3 + ph)) * r * 1.3 + 1
                    d.rectangle((x - lw, y - r * 0.5, x + lw, y + r * 0.5), fill=col + (230,))
        if self.luce is not None:
            self.lv = 0.85 * self.lv + 0.15 * min(1.0, self._rms(t) * 6)
            s = int(self.luce.width * (0.92 + 0.16 * self.lv)) // 4 * 4
            l = self._luci.get(s)
            if l is None:
                l = self.luce.resize((s, s))
                if len(self._luci) > 40:
                    self._luci.clear()
                self._luci[s] = l
            img.alpha_composite(l, (W // 2 - s // 2, H // 2 - s // 2 - int(20 * k)))
        return img

    def fotogramma(self, ms):
        from PIL import ImageDraw
        W, H, k, o = self.W, self.H, self.k, self.o
        t = ms / 1000.0
        img = self.fondo(ms)
        if o['onda'] == '1':
            self._equalizzatore(img, t)
        alfa_t = 1.0
        if self.cartello is not None:
            primo = self.righe[0].t0
            alfa_t = max(0.0, min(1.0, (ms - (primo - 2600)) / 500.0))
            ac = 1.0 - alfa_t
            if ac > 0.01:
                img.alpha_composite(self._sfuma(self.cartello, ac), ((W - self.cartello.width) // 2, (H - self.cartello.height) // 2))
        af = 0.0
        if self.finale is not None and self.fine_canto is not None:
            af = max(0.0, min(1.0, (ms - self.fine_canto) / 800.0))
            alfa_t *= 1.0 - af
        if alfa_t > 0.01 and self.righe:
            c, posti = self._posti(ms)
            if self.velo is not None:
                yc = self._y((self.N - 1) / 2.0)
                img.alpha_composite(self._sfuma(self.velo, alfa_t), ((W - self.velo.width) // 2, int(yc - self.velo.height / 2)))
            for kk, pos, al, sc in posti:
                r = self.righe[kk]
                tdis = ms
                if kk < c:
                    cant = o['cantate']
                    if cant == 'spariscono':
                        continue
                    if cant == 'bianche':
                        tdis = -1e12
                    elif cant == 'sbiadite':
                        al *= 0.4
                elif kk > c and o['prossime'] == 'sbiadite':
                    al *= 0.55
                cy = self._y(pos)
                sx = W * 0.06 if o['allinea'] == 'sinistra' else None
                x0, y0, sca = r.posa(img, W / 2.0, cy, tdis, al * alfa_t, sc, sx)
                if kk == c and abs(pos - (self.centro if o['cambio'] != 'pagine' else pos)) < 0.5 and al > 0.5:
                    if o['pallino'] == '1':
                        self._pallino(img, r, x0, y0, sca, ms)
                    if o['conto'] == '1':
                        self._conto(img, kk, cy, ms)
        if af > 0.01:
            img.alpha_composite(self._sfuma(self.finale, af), ((W - self.finale.width) // 2, (H - self.finale.height) // 2))
        if o['banda'] == '1':
            self._banda(img, ms)
        basso = H
        if o['barra'] == '1' and self.ts:
            fine = self.righe[-1].t1 if self.righe else 1
            q = max(0.0, min(1.0, ms / max(1.0, fine)))
            d = ImageDraw.Draw(img)
            m, y = int(120 * k), H - int(40 * k)
            d.rounded_rectangle((m, y, W - m, y + max(3, int(8 * k))), max(1, int(4 * k)), fill=(255, 255, 255, 70))
            if q > 0:
                d.rounded_rectangle((m, y, m + int((W - 2 * m) * q), y + max(3, int(8 * k))), max(1, int(4 * k)),
                                    fill=_rgb(o['col_cantato']))
            basso = y - int(10 * k)
        if self.scritta is not None:
            img.alpha_composite(self.scritta, ((W - self.scritta.width) // 2, basso - self.scritta.height - int(12 * k)))
        if self.firma is not None:
            img.alpha_composite(self.firma, (0, 0))
        if self.logo is not None:
            pos = o.get('logo_pos') or 'adx'
            lx = int(38 * k) if pos in ('asx', 'bsx') else W - self.logo.width - int(38 * k)
            ly = int(22 * k) if pos in ('adx', 'asx') else H - self.logo.height - int(30 * k)
            img.alpha_composite(self.logo, (lx, ly))
        return img

    @staticmethod
    def _sfuma(im, a):
        if a >= 0.999:
            return im
        c = im.copy()
        c.putalpha(c.getchannel('A').point(lambda v: int(v * a)))
        return c

    def _equalizzatore(self, img, t):
        from PIL import ImageDraw
        import numpy as np
        W, H, k = self.W, self.H, self.k
        nb = 48
        if self.audio is None or not len(self.audio):
            v = np.array([0.35 + 0.25 * math.sin(t * 3 + i * 0.5) for i in range(nb)])
        else:
            i = int(t * self.vel * 12000)
            seg = self.audio[max(0, i - 1024):i + 1024]
            if len(seg) < 2048:
                seg = np.pad(seg, (0, 2048 - len(seg)))
            spet = np.abs(np.fft.rfft(seg * np.hanning(len(seg))))
            bordi = np.unique(np.logspace(np.log10(3), np.log10(len(spet) - 1), nb + 1).astype(int))
            v = np.array([spet[a:max(a + 1, b)].mean() for a, b in zip(bordi[:-1], bordi[1:])])
            v = np.clip((20 * np.log10(v + 1e-6) + 10) / 50.0, 0, 1)
            if len(v) < nb:
                v = np.pad(v, (0, nb - len(v)))
        self.eq = v if self.eq is None else np.maximum(v, self.eq * 0.82)
        d = ImageDraw.Draw(img)
        larg = W * 0.8
        bw = larg / nb
        x0 = (W - larg) / 2.0
        hmax = H * 0.10
        yb = H - int((64 if self.o['barra'] == '1' else 18) * k)
        col = _rgb(self.o['col_cantato'])
        for j, q in enumerate(self.eq):
            h = max(2, q * hmax)
            x = x0 + j * bw
            d.rounded_rectangle((x + bw * 0.18, yb - h, x + bw * 0.82, yb), max(1, int(3 * k)), fill=col + (170,))

    def _pallino(self, img, riga, x0, y0, sca, ms):
        from PIL import ImageDraw
        cc = riga.centri
        if not cc:
            return
        j = 0
        for i, (tt, _x) in enumerate(cc):
            if ms >= tt:
                j = i
        xa = cc[j][1]
        salto = 0.0
        if ms >= cc[j][0] and j + 1 < len(cc):
            q = (ms - cc[j][0]) / max(1.0, cc[j + 1][0] - cc[j][0])
            q = max(0.0, min(1.0, q))
            xa = cc[j][1] + (cc[j + 1][1] - cc[j][1]) * q
            salto = math.sin(q * math.pi)
        elif ms < cc[0][0]:
            xa = cc[0][1]
        r = max(3, int(17 * self.k * sca))
        x = x0 + xa * sca
        y = y0 + riga.pad * sca - r - salto * self.passo * 0.28
        ImageDraw.Draw(img).ellipse((x - r, y - r, x + r, y + r), fill=_rgb(self.o['col_cantato']) + (255,),
                                    outline=_rgb(self.o['col_bordo'], '#000000'), width=max(1, int(2 * self.k)))

    def _conto(self, img, kk, cy, ms):
        from PIL import ImageDraw
        r = self.righe[kk]
        prima = self.righe[kk - 1].t1 if kk else -1e9
        if r.t0 - prima > 4000 and r.t0 - 3000 <= ms < r.t0:
            rest = (r.t0 - ms) / 1000.0
            d = ImageDraw.Draw(img)
            rr = max(4, int(14 * self.k))
            y = cy - self.passo * 0.62
            for j in range(3):
                cx = self.W / 2.0 - 60 * self.k + j * 60 * self.k
                d.ellipse((cx - rr, y - rr, cx + rr, y + rr), fill=_rgb(self.o['col_cantato']) + (255,) if rest > j else (255, 255, 255, 90))

    def _in_pausa(self, ms):
        from bisect import bisect_right
        ts = self.ts
        if not ts:
            return False
        if ms < ts[0]:
            a, b = 0.0, ts[0]
        else:
            j = bisect_right(ts, ms) - 1
            if j + 1 >= len(ts):
                return False
            a, b = ts[j], ts[j + 1]
        return b - a > 1000 and a <= ms < b

    def _banda(self, img, ms):
        from bisect import bisect_right
        from PIL import ImageDraw
        if not self._in_pausa(ms):
            return
        ts = self.ts
        if ms < ts[0]:
            a, b = 0.0, ts[0]
        else:
            j = bisect_right(ts, ms) - 1
            a, b = ts[j], ts[j + 1]
        resto = 1.0 - min(1.0, max(0.0, (ms - a) / (b - a)))
        k, W = self.k, self.W
        bh, bw, bb = max(6, int(45 * k)), max(20, int(300 * k)), max(4, int(35 * k))
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, W, bh - 1), fill=(0, 0, 0, 255))
        x0, y0 = (W - bw) // 2, (bh - bb) // 2
        d.rectangle((x0, y0, x0 + bw - 1, y0 + bb - 1), fill=(0x33, 0x33, 0x33, 255))
        wg = int(bw * resto)
        if wg > 0:
            d.rectangle((x0, y0, x0 + wg - 1, y0 + bb - 1), fill=(255, 255, 0, 255))

    def chiudi(self):
        if self.vbg is not None:
            self.vbg.chiudi()


def _miniatura(o, art, tit, out, guida):
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    import numpy as np
    MW, MH = 1280, 720
    g = np.linspace(0, 1, MH)[:, None] * np.ones((1, MW))
    img = Image.fromarray(np.dstack([6 + 14 * g, 12 + 10 * g, 28 + 60 * g]).astype(np.uint8)).convert('RGBA')
    d = ImageDraw.Draw(img)
    random.seed(len(tit))
    for _ in range(170):
        x, y, r = random.randint(0, MW), random.randint(0, MH), random.choice([1, 1, 2, 2, 3])
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, random.randint(110, 255)))
    luce = Image.new('RGBA', (MW, MH), (0, 0, 0, 0))
    ld = ImageDraw.Draw(luce)
    ld.ellipse((MW - 600, 60, MW + 100, 760), fill=(40, 110, 230, 110))
    ld.ellipse((-220, 330, 380, 930), fill=(255, 200, 40, 45))
    img.alpha_composite(luce.filter(ImageFilter.GaussianBlur(60)))
    d = ImageDraw.Draw(img)
    gialla = _rgb(o['col_cantato'], '#FFD21F')
    celeste = _rgb(o['col_alone'], '#39D0FF')

    def adatta(testo, px, larg):
        f = _font('Bahnschrift', px, True)
        while f.getlength(testo) > larg and f.size > 40:
            f = _font('Bahnschrift', f.size - 4, True)
        return f
    fk = _font('Bahnschrift', 64, True)
    w = d.textlength('KARAOKE', font=fk)
    d.rounded_rectangle((48, 44, 48 + w + 56, 136), 18, fill=(230, 30, 45))
    d.text((76, 90), 'KARAOKE', font=fk, fill='white', anchor='lm')
    a = art.upper()
    if a:
        d.text((60, 232), a, font=adatta(a, 84, MW - 440), fill='white', anchor='ls', stroke_width=4, stroke_fill=(4, 10, 30))
    p = tit.upper().split()
    righe = [tit.upper()]
    if len(tit) > 16 and len(p) > 1:
        i = min(range(1, len(p)), key=lambda q: abs(len(' '.join(p[:q])) - len(' '.join(p[q:]))))
        righe = [' '.join(p[:i]), ' '.join(p[i:])]
    px0 = 230 if len(righe) == 1 else 150
    ft = min((adatta(r, px0, MW - 420) for r in righe), key=lambda f: f.size)
    alone = Image.new('RGBA', (MW, MH), (0, 0, 0, 0))
    ad = ImageDraw.Draw(alone)
    y = 262
    for r in righe:
        ad.text((58, y), r, font=ft, fill=celeste + (230,), stroke_width=16, stroke_fill=celeste + (230,))
        y += int(ft.size * 1.02)
    img.alpha_composite(alone.filter(ImageFilter.GaussianBlur(16)))
    d = ImageDraw.Draw(img)
    y = 262
    for r in righe:
        d.text((58, y), r, font=ft, fill=gialla, stroke_width=8, stroke_fill=(4, 10, 30))
        y += int(ft.size * 1.02)
    ff = _font('Bahnschrift', 50, True)
    fascia = 'CON TESTO  +  VOCE GUIDA' if guida else 'CON TESTO'
    w = d.textlength(fascia, font=ff)
    d.rounded_rectangle((52, MH - 118, 52 + w + 60, MH - 40), 39, fill=celeste)
    d.text((82, MH - 79), fascia, font=ff, fill=(4, 10, 30), anchor='lm')
    try:
        mic = Image.new('RGBA', (420, 420), (0, 0, 0, 0))
        ImageDraw.Draw(mic).text((210, 210), '\U0001F3A4', font=ImageFont.truetype(
            os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts', 'seguiemj.ttf'), 109), embedded_color=True, anchor='mm')
        bb = mic.getbbox()
        if bb:
            mic = mic.crop(bb)
            q = 330.0 / max(mic.size)
            mic = mic.resize((int(mic.width * q), int(mic.height * q)), Image.LANCZOS)
            gl = Image.new('RGBA', (MW, MH), (0, 0, 0, 0))
            ImageDraw.Draw(gl).ellipse((MW - 400, 120, MW - 40, 480), fill=gialla + (120,))
            img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(50)))
            img.alpha_composite(mic, (MW - 220 - mic.width // 2, 300 - mic.height // 2))
    except Exception:
        pass
    try:
        m = Image.open(os.path.join(_radice(), 'img', 'logo_stage.png')).convert('RGBA')
        m = m.resize((300, int(m.height * 300 / float(m.width))), Image.LANCZOS)
        img.alpha_composite(m, (MW - 336, MH - m.height - 48))
    except Exception:
        pass
    img.convert('RGB').save(out, quality=90)
    return out


_ENT_URL = 'https://raw.githubusercontent.com/lembodomenico/karadom-patches/main/risorse/entrata_karadom_1.zip'
_ENT_SHA = 'f2bb0170026835aff0d9aa5e42d04b9f40df735f30d7a42dd2230fb71d42d4bf'


def _ent_dir():
    return os.path.join(os.environ.get('LOCALAPPDATA') or os.path.expanduser('~'), 'KaraDom')


def _entrata_karadom(log=print):
    base = _ent_dir()
    mp4, strati = os.path.join(base, 'entrata_karadom.mp4'), os.path.join(base, 'entrata_strati')
    if os.path.isfile(mp4) and os.path.isfile(os.path.join(strati, 'indice.json')):
        return mp4, strati
    import hashlib
    import shutil
    import tempfile
    import urllib.request
    import zipfile
    try:
        dati = urllib.request.urlopen(_ENT_URL, timeout=120).read()
        if hashlib.sha256(dati).hexdigest() != _ENT_SHA:
            log('[347] entrata: impronta sbagliata')
            return None, None
        os.makedirs(base, exist_ok=True)
        tmp = tempfile.mkdtemp(prefix='entrata_', dir=base)
        zp = os.path.join(tmp, 'e.zip')
        open(zp, 'wb').write(dati)
        with zipfile.ZipFile(zp) as z:
            z.extractall(tmp)
        open(os.path.join(tmp, 'entrata_strati', 'versione.txt'), 'w').write(_ENT_SHA)
        if os.path.isdir(strati):
            shutil.rmtree(strati, ignore_errors=True)
        os.replace(os.path.join(tmp, 'entrata_strati'), strati)
        os.replace(os.path.join(tmp, 'entrata_karadom.mp4'), mp4)
        shutil.rmtree(tmp, ignore_errors=True)
        return mp4, strati
    except Exception as e:
        log('[347] entrata non scaricata: %s' % e)
        return None, None


def _ha_audio(path):
    import subprocess
    try:
        r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a', '-show_entries', 'stream=index', '-of', 'csv=p=0',
                            path], capture_output=True, text=True, timeout=30, creationflags=_cnw())
        return bool(r.stdout.strip())
    except Exception:
        return False


class _LettoreVideo(object):
    def __init__(self, path, W, H, fps):
        import subprocess
        self.W, self.H = W, H
        vf = ('scale=%d:%d:force_original_aspect_ratio=decrease,pad=%d:%d:(ow-iw)/2:(oh-ih)/2:color=black,fps=%d,setsar=1'
              % (W, H, W, H, fps))
        self.p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', path, '-an', '-vf', vf, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                                  stdout=subprocess.PIPE, stdin=subprocess.DEVNULL, creationflags=_cnw() | 0x00004000)
        self.ultimo = None

    def leggi(self):
        from PIL import Image
        import numpy as np
        n = self.W * self.H * 3
        b = self.p.stdout.read(n)
        if len(b) == n:
            self.ultimo = Image.fromarray(np.frombuffer(b, np.uint8).reshape(self.H, self.W, 3)).convert('RGBA')
        if self.ultimo is None:
            self.ultimo = Image.new('RGBA', (self.W, self.H), (0, 0, 0, 255))
        return self.ultimo.copy()

    def chiudi(self):
        try:
            self.p.kill()
        except Exception:
            pass


class _Entrata(object):
    def __init__(self, o, vid, W, H, fps, log=print):
        self.o, self.vid, self.W, self.H, self.fps = o, vid, W, H, fps
        self.tipo = o.get('entrata') or 'nessuna'
        self.lettore = None
        self.strati = None
        self.audio = None
        self.durata = 0.0
        f = (o.get('entrata_file') or '').strip()
        if self.tipo == 'karadom':
            mp4, sd = _entrata_karadom(log)
            if not mp4:
                self.tipo = 'nessuna'
                return
            demo = os.path.join(_ent_dir(), 'entrata_demo.mp4')
            largo = abs(W / float(H) - 16 / 9.0) < 0.02
            if largo and os.path.isfile(demo):
                mp4 = demo
            self.audio = ('file', mp4)
            self.durata = _durata(mp4) or 6.2
            if largo:
                self.lettore = _LettoreVideo(mp4, W, H, fps)
            else:
                import json
                self.sd = sd
                self.strati = json.load(open(os.path.join(sd, 'indice.json')))
                self._cache = {}
        elif self.tipo == 'video' and f and os.path.isfile(f):
            self.durata = _durata(f) or 0.0
            if self.durata <= 0:
                self.tipo = 'nessuna'
                return
            self.lettore = _LettoreVideo(f, W, H, fps)
            self.audio = ('file', f) if _ha_audio(f) else ('muto', None)
        elif self.tipo == 'logo' and f and os.path.isfile(f):
            from PIL import Image, ImageDraw, ImageFilter
            k = min(W / 1920.0, H / 1080.0)
            lg = Image.open(f).convert('RGBA')
            bb = lg.getbbox()
            if bb:
                lg = lg.crop(bb)
            q = min(W * 0.6 / lg.width, H * 0.42 / lg.height)
            self.logo = lg.resize((max(1, int(lg.width * q)), max(1, int(lg.height * q))), Image.LANCZOS)
            gl = Image.new('RGBA', (self.logo.width + int(120 * k), self.logo.height + int(120 * k)), (0, 0, 0, 0))
            col = _rgb(o.get('col_alone'), '#39D0FF')
            sag = Image.new('RGBA', self.logo.size, col + (255,))
            sag.putalpha(self.logo.getchannel('A'))
            gl.alpha_composite(sag, (int(60 * k), int(60 * k)))
            self.glow = gl.filter(ImageFilter.GaussianBlur(max(2, 26 * k)))
            self.scritta = None
            tx = (o.get('entrata_testo') or '').strip()
            if tx:
                ft = _font('Bahnschrift', 64 * k, True)
                while ft.getlength(tx) > W * 0.9 and ft.size > 14:
                    ft = _font('Bahnschrift', ft.size - 3, True)
                sc = Image.new('RGBA', (int(W * 0.94), int(110 * k) + 4), (0, 0, 0, 0))
                ImageDraw.Draw(sc).text((sc.width / 2, sc.height / 2), tx, font=ft, fill='white', anchor='mm',
                                        stroke_width=max(1, int(3 * k)), stroke_fill=(0, 0, 0))
                self.scritta = sc
            self.durata = 4.5
            self.audio = ('suono', None)
        else:
            self.tipo = 'nessuna'

    def __len__(self):
        return int(round(self.durata * self.fps)) if self.tipo != 'nessuna' else 0

    def ingresso_audio(self):
        tipo, f = self.audio or ('muto', None)
        if tipo == 'file':
            return ['-i', f]
        if tipo == 'suono':
            e = ('0.22*sin(2*PI*523*t)*exp(-2.6*t)+0.16*sin(2*PI*784*(t-0.35))*exp(-2.4*(t-0.35))*gt(t,0.35)'
                 '+0.14*sin(2*PI*1046*(t-0.7))*exp(-2.0*(t-0.7))*gt(t,0.7)')
            return ['-f', 'lavfi', '-t', '%.3f' % self.durata, '-i', "aevalsrc='%s|%s':s=48000" % (e, e)]
        return ['-f', 'lavfi', '-t', '%.3f' % self.durata, '-i', 'anullsrc=r=48000:cl=stereo']

    def fotogramma(self, i):
        t = i / float(self.fps)
        if self.lettore is not None:
            return self.lettore.leggi()
        img = self.vid.fondo(t * 1000.0)
        if self.strati is not None:
            from PIL import Image
            n = min(len(self.strati['fotogrammi']) - 1, int(t * self.strati.get('fps', 30)))
            j, x, y = self.strati['fotogrammi'][n]
            if x is not None:
                q = min(self.W / float(self.strati['w']), self.H / float(self.strati['h']))
                lay = Image.open(os.path.join(self.sd, '%03d.png' % j)).convert('RGBA')
                if abs(q - 1) > 0.01:
                    lay = lay.resize((max(1, int(lay.width * q)), max(1, int(lay.height * q))), Image.BICUBIC)
                ox = (self.W - self.strati['w'] * q) / 2.0
                oy = (self.H - self.strati['h'] * q) / 2.0
                img.alpha_composite(lay, (int(ox + x * q), int(oy + y * q)))
            return img
        from PIL import Image
        p = min(1.0, t / 0.9)
        sc = 1 - (1 - p) ** 3 * 0.6 if p < 1 else 1.0
        sc *= 1 + 0.02 * math.sin(t * 2.2)
        al = min(1.0, t / 0.5) * (1.0 - max(0.0, min(1.0, (t - (self.durata - 0.7)) / 0.7)))
        cx, cy = self.W / 2.0, self.H / 2.0 - (self.H * 0.06 if self.scritta is not None else 0)
        for im in (self.glow, self.logo):
            w, h = max(1, int(im.width * sc)), max(1, int(im.height * sc))
            l = im.resize((w, h), Image.BICUBIC) if abs(sc - 1) > 0.003 else im
            img.alpha_composite(_Video._sfuma(l, al), (int(cx - w / 2), int(cy - h / 2)))
        if self.scritta is not None:
            a2 = max(0.0, min(1.0, (t - 0.9) / 0.6)) * al
            if a2 > 0.01:
                img.alpha_composite(_Video._sfuma(self.scritta, a2),
                                    ((self.W - self.scritta.width) // 2, int(cy + self.logo.height / 2 + self.H * 0.04)))
        return img

    def chiudi(self):
        if self.lettore is not None:
            self.lettore.chiudi()


def _formato(o):
    for c, _n, w, h in _FORMATI:
        if c == o['formato']:
            return w, h
    return 1920, 1080


def _finestra_demo(sill, dur):
    if dur < 75:
        return 0.0, dur
    inizi = [ms / 1000.0 for t, ms in sill if t.startswith(('\n', '\r'))] or [ms / 1000.0 for _t, ms in sill]
    meta = dur * 0.38
    cand = [x for x in inizi if x >= meta and x + 60 <= dur]
    s = (cand[0] - 1.5) if cand else max(0.0, min(dur - 60, meta))
    return max(0.0, s), 60.0


def _secondi(x):
    x = str(x or '').strip().replace(',', '.')
    if not x:
        return None
    try:
        if ':' in x:
            m, s = x.split(':', 1)
            return int(m) * 60 + float(s)
        return float(x)
    except Exception:
        return None


def _ha_rubberband():
    import subprocess
    if '_rb' not in _ha_rubberband.__dict__:
        try:
            r = subprocess.run(['ffmpeg', '-hide_banner', '-filters'], capture_output=True, text=True, timeout=15,
                               creationflags=_cnw())
            _ha_rubberband._rb = ' rubberband ' in r.stdout
        except Exception:
            _ha_rubberband._rb = False
    return _ha_rubberband._rb


def _filtri_audio(o, durata_out, sfuma):
    f = []
    tono = int(float(o.get('tono') or 0))
    vel = max(0.5, min(2.0, float(o.get('velocita') or 100) / 100.0))
    if tono or abs(vel - 1.0) > 0.001:
        r = 2.0 ** (tono / 12.0)
        if _ha_rubberband():
            f.append('rubberband=pitch=%.6f:tempo=%.6f:formant=preserved' % (r, vel))
        else:
            if tono:
                f += ['aresample=48000', 'asetrate=%d' % int(round(48000 * r)), 'aresample=48000', 'atempo=%.6f' % (1.0 / r)]
            if abs(vel - 1.0) > 0.001:
                f.append('atempo=%.6f' % vel)
    if o.get('normalizza') == '1':
        f.append('loudnorm=I=-14:TP=-1.5:LRA=11')
    if sfuma:
        f.append('afade=t=in:d=1.5')
        f.append('afade=t=out:st=%.2f:d=3' % max(0.0, durata_out - 3))
    return f


def _ms_srt(ms):
    ms = max(0, int(ms))
    return '%02d:%02d:%02d,%03d' % (ms // 3600000, ms // 60000 % 60, ms // 1000 % 60, ms % 1000)


def _scrivi_testi(vid, uscita, o, sposta=0.0):
    fatti = []
    righe = vid.righe
    if o.get('srt') == '1' and righe:
        out = []
        for i, r in enumerate(righe):
            ini = max(0.0, r.t0 - 400) + sposta
            fine = r.t1 + 300 + sposta
            if i + 1 < len(righe):
                fine = min(fine, righe[i + 1].t0 - 450 + sposta)
            fine = max(fine, ini + 500)
            out.append('%d\n%s --> %s\n%s\n' % (i + 1, _ms_srt(ini), _ms_srt(fine), r.testo))
        f = os.path.splitext(uscita)[0] + '.srt'
        open(f, 'w', encoding='utf-8').write('\n'.join(out))
        fatti.append(f)
    if o.get('lrc_out') == '1' and righe:
        out = []
        for r in righe:
            ms = max(0, int(r.t0 + sposta))
            out.append('[%02d:%02d.%02d]%s' % (ms // 60000, ms // 1000 % 60, ms % 1000 // 10, r.testo))
        f = os.path.splitext(uscita)[0] + '.lrc'
        open(f, 'w', encoding='utf-8').write('\n'.join(out) + '\n')
        fatti.append(f)
    return fatti


def _prepara_sillabe(o, sill):
    sill = sorted(sill, key=lambda x: x[1])
    if o['sillaba_auto'] == '1':
        sill = _sillaba(sill)
    ant = float(o.get('anticipo') or 0)
    if ant:
        sill = [(t, max(0.0, ms - ant)) for t, ms in sill]
    return sill


def _produci(o, sorgente, cartella, prog, log, fermo, registra, suona):
    import subprocess
    import tempfile
    import time as _tm
    try:
        import ctypes
        ctypes.windll.kernel32.SetThreadPriority(ctypes.windll.kernel32.GetCurrentThread(), -1)
    except Exception:
        pass
    os.makedirs(cartella, exist_ok=True)
    nome = os.path.splitext(os.path.basename(sorgente))[0]
    td = tempfile.mkdtemp(prefix='karadom_video_')
    vid = None
    try:
        audio = sorgente
        if _midi(sorgente):
            prog(1, _t('Creo l\'audio del MIDI...'))
            audio = os.path.join(td, 'midi.mp3')
            _midi_in_mp3(sorgente, audio, lambda v: prog(1 + 24 * v / 100.0, _t('Creo l\'audio del MIDI...')),
                         log, registra, o)
            if fermo():
                raise RuntimeError('annullata')
            info = _leggi(audio)
            a2, t2, _c = _tag(sorgente)
            info['art'], info['tit'] = a2, t2
            if not info['sill']:
                raise RuntimeError(_t('Nel MIDI non c\'e\' testo sincronizzato'))
        else:
            info = _leggi(sorgente)
            if not info['sill']:
                raise RuntimeError(_t('Nel file non c\'e\' testo sincronizzato (SYLT o LRC accanto)'))
            if o['audio'] == 'guida' and info.get('guida'):
                audio = info['guida']
        sill = _prepara_sillabe(o, info['sill'])
        dur = info['dur'] or (sill[-1][1] / 1000.0 + 6)
        ss, durv = 0.0, dur
        sfuma = False
        if o['durata'] == 'demo':
            ss, durv = _finestra_demo(sill, dur)
            sfuma = True
        elif o['durata'] == 'tratto':
            da, a = _secondi(o.get('da')), _secondi(o.get('a'))
            ss = max(0.0, min(dur - 1, da or 0.0))
            fine = min(dur, a) if a and a > ss else dur
            durv = max(1.0, fine - ss)
            sfuma = ss > 0 or fine < dur
        if ss or durv < dur:
            sill = [(t, ms - ss * 1000) for t, ms in sill if ss * 1000 <= ms < (ss + durv) * 1000]
            if sill:
                sill[0] = (sill[0][0].lstrip('\r\n'), sill[0][1])
        vel = max(0.5, min(2.0, float(o.get('velocita') or 100) / 100.0))
        if abs(vel - 1.0) > 0.001:
            sill = [(t, ms / vel) for t, ms in sill]
        durout = durv / vel
        W, H = _formato(o)
        fps = 60 if o['fps'] == '60' else 30
        prog(26, _t('Preparo la grafica...'))
        rms = _audio_rms(audio, ss, durv) if (o['luce'] == '1' or o['onda'] == '1') else None
        vid = _Video(o, sill, info, W, H, fps, log, rms)
        if o.get('entrata', 'nessuna') != 'nessuna':
            prog(26, _t('Preparo l\'entrata...'))
        ent = _Entrata(o, vid, W, H, fps, log)
        ne = len(ent)
        dent = ne / float(fps)
        suff = {'demo': ' - demo', 'tratto': ' - tratto'}.get(o['durata'], '')
        uscita = os.path.join(cartella, '%s%s - video karaoke.mp4' % (nome, suff))
        preset, crf = _QUALITA.get(o['qualita'], _QUALITA['normale'])
        cmd = ['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', '%dx%d' % (W, H), '-r', str(fps),
               '-i', '-']
        if ss:
            cmd += ['-ss', '%.3f' % ss]
        cmd += ['-t', '%.3f' % durv, '-i', audio]
        if ne:
            cmd += ent.ingresso_audio()
        if o.get('codifica') == 'h265':
            cmd += ['-c:v', 'libx265', '-preset', preset, '-crf', str(int(crf) + 5), '-tag:v', 'hvc1']
        else:
            cmd += ['-c:v', 'libx264', '-preset', preset, '-crf', crf]
        cmd += ['-pix_fmt', 'yuv420p', '-g', str(fps * 2)]
        if o.get('dissolvenza') == '1':
            cmd += ['-vf', 'fade=t=in:st=0:d=0.8,fade=t=out:st=%.2f:d=1.5' % max(0.0, durout + dent - 1.5)]
        af = _filtri_audio(o, durout, sfuma)
        if ne:
            st = 'aresample=48000,aformat=sample_rates=48000:channel_layouts=stereo'
            fc = '[1:a]%s[s];[2:a]atrim=0:%.3f,apad=whole_dur=%.3f,%s[e];[e][s]concat=n=2:v=0:a=1[a]' % (
                ','.join(af + [st]), dent, dent, st)
            cmd += ['-filter_complex', fc, '-map', '0:v', '-map', '[a]']
        else:
            cmd += ['-map', '0:v', '-map', '1:a']
            if af:
                cmd += ['-af', ','.join(af)]
        abr = str(o.get('abr') or '256')
        cmd += ['-c:a', 'aac', '-b:a', (abr if abr.endswith('k') else abr + 'k'), '-shortest', '-movflags', '+faststart', uscita]
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE, creationflags=_cnw() | 0x00004000)
        n = int(durout * fps) + ne
        t0 = _tm.time()
        try:
            for fr in range(n):
                if fermo():
                    raise RuntimeError('annullata')
                im = ent.fotogramma(fr) if fr < ne else vid.fotogramma((fr - ne) * 1000.0 / fps)
                p.stdin.write(im.tobytes())
                if fr % fps == 0:
                    pass_s = _tm.time() - t0
                    resto = pass_s / max(1, fr) * (n - fr) if fr else 0
                    prog(27 + 72.0 * fr / max(1, n), _t('Disegno il video...'), fr / float(fps), durout + dent, resto)
                if suona():
                    _tm.sleep(0.03)
            p.stdin.close()
        except Exception as e:
            try:
                p.kill()
            except Exception:
                pass
            err = ''
            try:
                err = p.stderr.read().decode('utf-8', 'replace').strip()[-300:]
            except Exception:
                pass
            try:
                os.remove(uscita)
            except Exception:
                pass
            if str(e) != 'annullata' and err:
                raise RuntimeError('ffmpeg: %s' % err)
            raise
        err = p.stderr.read().decode('utf-8', 'replace') if p.stderr else ''
        if p.wait() != 0:
            raise RuntimeError('ffmpeg: %s' % err.strip()[-300:])
        extra = []
        if o['miniatura'] == '1':
            try:
                extra.append(_miniatura(o, info.get('art', ''), info.get('tit', '') or nome, os.path.splitext(uscita)[0] + '.jpg',
                                        o['audio'] == 'guida' and bool(info.get('guida'))))
            except Exception as e:
                log('[347] miniatura: %s' % e)
        try:
            extra += _scrivi_testi(vid, uscita, o, dent * 1000.0)
        except Exception as e:
            log('[347] sottotitoli: %s' % e)
        return uscita, extra
    finally:
        if vid is not None:
            vid.chiudi()
        try:
            ent.chiudi()
        except Exception:
            pass
        import shutil
        shutil.rmtree(td, ignore_errors=True)


def _pal():
    try:
        from moduli.theme import Theme
        th = Theme.get()
        if th.high_contrast:
            g = lambda n, d: getattr(th, n, d) or d
            fg, bg = g('win_fg', '#ffffff'), g('win_bg', '#000000')
            return dict(hc=True, bg=bg, barra=bg, card=bg, bordo=fg, bordo2=2, testo=fg, dim=g('win_fg_dim', fg), campo=g('ctrl_bg', bg),
                        campo_fg=g('ctrl_fg', fg), sel=g('select_bg', fg), sel_fg=g('select_fg', bg), verde=fg, rosso=fg,
                        blu=fg, viola=fg, grigio=g('win_fg_dim', fg), btn_fg=bg, giallo=fg)
    except Exception:
        pass
    return dict(hc=False, bg='#14171d', barra='#0f1216', card='#1e232c', bordo='#2c3340', bordo2=1, testo='#e6e9ef',
                dim='#9aa4b2', campo='#12151a', campo_fg='#e6e9ef', sel='#1e90ff', sel_fg='#ffffff', verde='#16c060',
                rosso='#ff2e4c', blu='#1e90ff', viola='#a855f7', grigio='#475569', btn_fg='#ffffff', giallo='#ffd21f')


def _chiaro(h, q=0.18):
    r, g, b = _rgb(h, '#808080')
    return '#%02x%02x%02x' % tuple(int(min(255, c + (255 - c) * q)) for c in (r, g, b))


class _Finestra(object):
    def __init__(self, conv):
        import tkinter as tk
        import moduli.convertitore as mc
        self.cv = conv
        self.tk = tk
        self.S, self.F = mc.S, mc.F
        self.C = _pal()
        self.win = conv.window
        self.o = {}
        for k, d in _BASE.items():
            self.o[k] = _cfg(k, d)
        if not _cfg('cartella', ''):
            self.o['cartella'] = mc.Database.get_config('converter_output', os.path.expanduser('~/Video_Karaoke'))
        else:
            self.o['cartella'] = _cfg('cartella', '')
        self.vars = {}
        self.info = None
        self.sorgente = _cfg('ultimo', '') or ''
        self._anteprima_job = None
        self._anteprima_gen = 0
        self._blocco = threading.Lock()
        self._video_prev = None
        self._chiave_prev = None
        self._foto = None
        self.lavora = False
        self._fermo = False
        self._exporter = None
        self._costruisci()

    def _f(self, n, peso='normal'):
        return self.F('Segoe UI', n, peso)

    def _btn(self, parent, testo, colore, cmd, grande=False):
        tk, C, S = self.tk, self.C, self.S
        fg = C['btn_fg']
        b = tk.Label(parent, text=testo, bg=colore, fg=fg, font=self._f(13 if grande else 10, 'bold'),
                     padx=S(22 if grande else 12), pady=S(10 if grande else 5), cursor='hand2')
        b._col = colore
        b._on = True
        b.bind('<Button-1>', lambda e: b._on and cmd())
        b.bind('<Enter>', lambda e: b._on and b.config(bg=_chiaro(b._col) if not C['hc'] else C['sel']))
        b.bind('<Leave>', lambda e: b.config(bg=b._col if b._on else C['grigio']))
        return b

    def _attivo(self, b, si):
        b._on = bool(si)
        b.config(bg=b._col if si else self.C['grigio'], cursor='hand2' if si else 'arrow')

    def _card(self, parent, titolo=None, icona=None):
        tk, C, S = self.tk, self.C, self.S
        fr = tk.Frame(parent, bg=C['card'], highlightthickness=C['bordo2'], highlightbackground=C['bordo'])
        if titolo:
            t = tk.Frame(fr, bg=C['card'])
            t.pack(fill='x', padx=S(14), pady=(S(10), S(4)))
            if icona:
                tk.Label(t, text=icona, bg=C['card'], fg=C['sel'] if not C['hc'] else C['testo'],
                         font=self.F('Segoe MDL2 Assets', 12)).pack(side='left', padx=(0, S(8)))
            tk.Label(t, text=titolo, bg=C['card'], fg=C['testo'], font=self._f(12, 'bold')).pack(side='left')
        dentro = tk.Frame(fr, bg=C['card'])
        dentro.pack(fill='both', expand=True, padx=S(14), pady=(S(2), S(12)))
        return fr, dentro

    def _riga(self, parent, etichetta, largh=13):
        tk, C, S = self.tk, self.C, self.S
        r = tk.Frame(parent, bg=C['card'])
        r.pack(fill='x', pady=S(4))
        tk.Label(r, text=etichetta, bg=C['card'], fg=C['dim'], font=self._f(10), width=largh, anchor='w').pack(side='left')
        return r

    def _cambia(self, k, v, preset=False):
        self.o[k] = str(v)
        _salva(k, v)
        if not preset and k in _LOOK and k != 'miniatura':
            if self.o['stile'] != 'su_misura':
                self.o['stile'] = 'su_misura'
                _salva('stile', 'su_misura')
                self._disegna_stili()
        self._anteprima_dopo()

    def _menu(self, parent, k, voci, cmd=None, largh=26):
        tk, C, S = self.tk, self.C, self.S
        testo = dict(voci).get(self.o[k], voci[0][1])
        mb = tk.Menubutton(parent, text=testo + '   \u25BE', bg=C['campo'], fg=C['campo_fg'], activebackground=C['campo'],
                           activeforeground=C['campo_fg'], relief='flat', font=self._f(10), anchor='w', width=largh,
                           highlightthickness=1, highlightbackground=C['bordo'], padx=S(8), pady=S(3), cursor='hand2')
        m = tk.Menu(mb, tearoff=0, bg=C['campo'], fg=C['campo_fg'], activebackground=C['sel'], activeforeground=C['sel_fg'],
                    font=self._f(10), relief='flat', bd=0)
        for v, t in voci:
            def scegli(v=v, t=t):
                mb.config(text=t + '   \u25BE')
                self._cambia(k, v)
                if cmd:
                    cmd()
            m.add_command(label=t, command=scegli)
        mb.config(menu=m)
        mb._voci = voci
        self.vars[k] = ('menu', mb)
        return mb

    def _spunta(self, parent, k, testo, cmd=None):
        tk, C, S = self.tk, self.C, self.S
        f = tk.Frame(parent, bg=C['card'], cursor='hand2')
        box = tk.Canvas(f, width=S(18), height=S(18), bg=C['card'], highlightthickness=0)
        box.pack(side='left')
        lab = tk.Label(f, text=testo, bg=C['card'], fg=C['testo'], font=self._f(10))
        lab.pack(side='left', padx=(S(6), 0))

        def ridisegna():
            box.delete('all')
            on = self.o[k] == '1'
            s = S(18)
            if on:
                box.create_rectangle(1, 1, s - 1, s - 1, fill=C['sel'], outline=C['sel'] if not C['hc'] else C['testo'], width=2)
                box.create_line(s * 0.25, s * 0.52, s * 0.43, s * 0.7, s * 0.76, s * 0.3, fill=C['sel_fg'], width=max(2, S(2)))
            else:
                box.create_rectangle(1, 1, s - 1, s - 1, outline=C['dim'], width=2)

        def clic(e=None):
            self._cambia(k, '0' if self.o[k] == '1' else '1')
            ridisegna()
            if cmd:
                cmd()
        for w in (f, box, lab):
            w.bind('<Button-1>', clic)
        ridisegna()
        self.vars[k] = ('spunta', ridisegna)
        return f

    def _seg(self, parent, k, voci, cmd=None):
        tk, C, S = self.tk, self.C, self.S
        f = tk.Frame(parent, bg=C['bordo'], padx=1, pady=1)
        bt = {}

        def ridisegna():
            for v, b in bt.items():
                on = self.o[k] == v
                b.config(bg=C['sel'] if on else C['campo'], fg=C['sel_fg'] if on else C['campo_fg'])
        for v, t in voci:
            b = tk.Label(f, text=t, font=self._f(10, 'bold'), padx=S(12), pady=S(4), cursor='hand2')
            b.pack(side='left', padx=(0, 1))

            def clic(e=None, v=v):
                self._cambia(k, v)
                ridisegna()
                if cmd:
                    cmd()
            b.bind('<Button-1>', clic)
            bt[v] = b
        ridisegna()
        self.vars[k] = ('seg', ridisegna)
        return f

    def _colore(self, parent, k, campioni):
        tk, C, S = self.tk, self.C, self.S
        f = tk.Frame(parent, bg=C['card'])
        caselle = []

        def ridisegna():
            for c, w in caselle:
                on = c.upper() == self.o[k].upper()
                w.config(highlightbackground=C['testo'] if on else C['card'], highlightthickness=2)
            altro.config(bg=self.o[k] if self.o[k].upper() not in [c.upper() for c in campioni] else C['campo'])
        for c in campioni:
            w = tk.Frame(f, bg=c, width=S(22), height=S(22), cursor='hand2', highlightthickness=2)
            w.pack(side='left', padx=(0, S(5)))
            w.bind('<Button-1>', lambda e, c=c: (self._cambia(k, c), ridisegna()))
            caselle.append((c, w))
        altro = tk.Label(f, text='\u2026', bg=C['campo'], fg=C['campo_fg'], font=self._f(10, 'bold'), width=3,
                         cursor='hand2', highlightthickness=1, highlightbackground=C['bordo'])
        altro.pack(side='left', padx=(S(2), 0))

        def scegli(e=None):
            from tkinter import colorchooser
            r = colorchooser.askcolor(color=self.o[k], parent=self.win)
            if r and r[1]:
                self._cambia(k, r[1].upper())
                ridisegna()
        altro.bind('<Button-1>', scegli)
        ridisegna()
        self.vars[k] = ('colore', ridisegna)
        return f

    def _cursore(self, parent, k, da, a, passo=1, cmd=None, fmt='%d'):
        tk, C, S = self.tk, self.C, self.S
        f = tk.Frame(parent, bg=C['card'])
        lab = tk.Label(f, text='', bg=C['card'], fg=C['testo'], font=self._f(10, 'bold'), width=7)
        sc = tk.Scale(f, from_=da, to=a, resolution=passo, orient='horizontal', showvalue=False, length=S(200),
                      bg=C['sel'], fg=C['testo'], troughcolor=C['campo'], highlightthickness=0, bd=0,
                      activebackground=C['sel'], sliderrelief='flat', sliderlength=S(16), width=S(10))
        try:
            sc.set(float(self.o[k]))
        except Exception:
            sc.set(da)
        lab.config(text=fmt % float(sc.get()))

        def mosso(v):
            lab.config(text=fmt % float(v))
            val = ('%g' % float(v))
            if val != self.o[k]:
                self._cambia(k, val)
                if cmd:
                    cmd()
        sc.config(command=mosso)
        sc.pack(side='left')
        lab.pack(side='left', padx=(S(6), 0))
        self.vars[k] = ('scala', sc)
        return f

    def _costruisci(self):
        tk, C, S = self.tk, self.C, self.S
        w = self.win
        for c in w.winfo_children():
            c.destroy()
        w.configure(bg=C['bg'])
        barra = tk.Frame(w, bg=C['barra'])
        barra.pack(fill='x')
        tk.Label(barra, text='\uE714', bg=C['barra'], fg=C['sel'] if not C['hc'] else C['testo'],
                 font=self.F('Segoe MDL2 Assets', 20)).pack(side='left', padx=(S(20), S(12)), pady=S(12))
        tt = tk.Frame(barra, bg=C['barra'])
        tt.pack(side='left', pady=S(8))
        tk.Label(tt, text=_t('Convertitore video karaoke'), bg=C['barra'], fg=C['testo'], font=self._f(17, 'bold')).pack(anchor='w')
        tk.Label(tt, text=_t('MP3 o MIDI con il testo  \u2192  video MP4 per YouTube, social e monitor'), bg=C['barra'],
                 fg=C['dim'], font=self._f(10)).pack(anchor='w')
        corpo = tk.Frame(w, bg=C['bg'])
        corpo.pack(fill='both', expand=True, padx=S(16), pady=S(14))
        sx = tk.Frame(corpo, bg=C['bg'])
        sx.pack(side='left', fill='both', expand=True)
        tk.Frame(sx, bg=C['bg'], width=S(680), height=0).pack(side='bottom')
        dx = tk.Frame(corpo, bg=C['bg'])
        dx.pack(side='left', fill='y', padx=(S(14), 0))

        fr, d = self._card(sx, _t('Brano'), '\uE8D6')
        fr.pack(fill='x')
        r = tk.Frame(d, bg=C['card'])
        r.pack(fill='x')
        self.e_file = tk.Entry(r, bg=C['campo'], fg=C['campo_fg'], insertbackground=C['campo_fg'], relief='flat',
                               font=self._f(10), highlightthickness=1, highlightbackground=C['bordo'], highlightcolor=C['sel'])
        self.e_file.pack(side='left', fill='x', expand=True, ipady=S(5))
        self.e_file.insert(0, self.sorgente)
        self.e_file.bind('<Return>', lambda e: self._carica(self.e_file.get().strip()))
        self._btn(r, _t('Sfoglia'), C['blu'], self._sfoglia).pack(side='left', padx=(S(8), 0))
        self.l_info = tk.Label(d, text=_t('Scegli un MP3 con il testo sincronizzato (SYLT o LRC) oppure un MIDI/KAR'),
                               bg=C['card'], fg=C['dim'], font=self._f(10), anchor='w', justify='left')
        self.l_info.pack(fill='x', pady=(S(6), 0))

        sch = tk.Frame(sx, bg=C['bg'])
        sch.pack(fill='x', pady=(S(12), 0))
        self.pagine = {}
        self.tasti_sch = {}
        self.contenitore = tk.Frame(sx, bg=C['bg'])
        self.contenitore.pack(fill='both', expand=True)
        for chiave, nome in (('stile', _t('Stile')), ('testo', _t('Testo')), ('righe', _t('Righe')), ('sfondo', _t('Sfondo')),
                             ('scritte', _t('Scritte')), ('video', _t('Video')), ('audio', _t('Audio'))):
            b = tk.Label(sch, text=nome, font=self.F('Segoe UI', 11, 'bold'), padx=S(12), pady=S(7),
                         cursor='hand2', bg=C['bg'], fg=C['dim'])
            b.pack(side='left', padx=(0, S(4)))
            b.bind('<Button-1>', lambda e, c=chiave: self._pagina(c))
            self.tasti_sch[chiave] = b
        self._pag_stile()
        self._pag_testo()
        self._pag_righe()
        self._pag_sfondo()
        self._pag_scritte()
        self._pag_video()
        self._pag_audio()
        self._pagina(_cfg('pagina', 'stile') or 'stile')

        fr, d = self._card(dx, _t('Anteprima'), '\uE7B3')
        fr.pack(fill='x')
        self.PW, self.PH = S(560), S(315)
        self.cv_prev = tk.Canvas(d, width=self.PW, height=self.PH, bg='#000000', highlightthickness=1,
                                 highlightbackground=C['bordo'])
        self.cv_prev.pack()
        r = tk.Frame(d, bg=C['card'])
        r.pack(fill='x', pady=(S(8), 0))
        self.l_tempo = tk.Label(r, text='00:00', bg=C['card'], fg=C['testo'], font=self._f(10, 'bold'), width=6)
        self.sc_tempo = tk.Scale(r, from_=0, to=100, orient='horizontal', showvalue=False, bg=C['sel'],
                                 troughcolor=C['campo'], highlightthickness=0, bd=0, activebackground=C['sel'],
                                 sliderrelief='flat', sliderlength=S(16), width=S(10), command=lambda v: self._anteprima_dopo(150))
        self.sc_tempo.pack(side='left', fill='x', expand=True)
        self.l_tempo.pack(side='left', padx=(S(8), 0))

        fr, d = self._card(dx, _t('Esporta'), '\uE74E')
        fr.pack(fill='x', pady=(S(12), 0))
        r = tk.Frame(d, bg=C['card'])
        r.pack(fill='x')
        tk.Label(r, text=_t('Cartella'), bg=C['card'], fg=C['dim'], font=self._f(10), width=9, anchor='w').pack(side='left')
        self.e_cart = tk.Entry(r, bg=C['campo'], fg=C['campo_fg'], insertbackground=C['campo_fg'], relief='flat',
                               font=self._f(10), highlightthickness=1, highlightbackground=C['bordo'], highlightcolor=C['sel'])
        self.e_cart.pack(side='left', fill='x', expand=True, ipady=S(4))
        self.e_cart.insert(0, self.o['cartella'])
        self.e_cart.bind('<FocusOut>', lambda e: self._cambia('cartella', self.e_cart.get().strip()))
        self._btn(r, '\u2026', C['grigio'], self._scegli_cartella).pack(side='left', padx=(S(6), 0))
        self.l_uscita = tk.Label(d, text='', bg=C['card'], fg=C['dim'], font=self._f(9), anchor='w', justify='left')
        self.l_uscita.pack(fill='x', pady=(S(4), 0))
        self.cv_bar = tk.Canvas(d, height=S(12), bg=C['campo'], highlightthickness=1, highlightbackground=C['bordo'])
        self.cv_bar.pack(fill='x', pady=(S(10), S(4)))
        r = tk.Frame(d, bg=C['card'])
        r.pack(fill='x')
        self.l_perc = tk.Label(r, text='', bg=C['card'], fg=C['giallo'] if not C['hc'] else C['testo'], font=self._f(12, 'bold'))
        self.l_perc.pack(side='left')
        self.l_stato = tk.Label(r, text=_t('Pronto'), bg=C['card'], fg=C['dim'], font=self._f(10))
        self.l_stato.pack(side='left', padx=(S(10), 0))
        self.l_resto = tk.Label(r, text='', bg=C['card'], fg=C['dim'], font=self._f(10))
        self.l_resto.pack(side='right')
        bt = tk.Frame(dx, bg=C['bg'])
        bt.pack(fill='x', pady=(S(14), 0))
        self.b_vai = self._btn(bt, _t('GENERA VIDEO'), C['verde'], self._genera, grande=True)
        self.b_vai.pack(side='left')
        self.b_stop = self._btn(bt, _t('Annulla'), C['rosso'], self._annulla, grande=True)
        self.b_stop.pack(side='left', padx=(S(10), 0))
        self._attivo(self.b_stop, False)
        self._btn(bt, _t('Apri cartella'), C['blu'], self._apri_cartella, grande=True).pack(side='right')
        self.cv.btn_convert = self.b_vai
        self.cv.btn_cancel = self.b_stop
        self.win.protocol('WM_DELETE_WINDOW', self._chiudi)
        self._barra(0)
        self._nome_uscita()
        if self.sorgente and os.path.isfile(self.sorgente):
            self.win.after(200, lambda: self._carica(self.sorgente))
        else:
            self._anteprima_dopo(300)

    def _pagina(self, c):
        C = self.C
        if c not in self.pagine:
            c = 'stile'
        for k, p in self.pagine.items():
            p.pack_forget()
        self.pagine[c].pack(fill='both', expand=True)
        for k, b in self.tasti_sch.items():
            on = k == c
            b.config(bg=C['card'] if on else C['bg'], fg=C['testo'] if on else C['dim'],
                     highlightthickness=C['bordo2'] if on else 0, highlightbackground=C['bordo'])
        _salva('pagina', c)

    def _disegna_stili(self):
        C = self.C
        for cod, (t, l1, l2) in self.tess.items():
            on = cod == self.o['stile']
            bg = C['sel'] if on else C['campo']
            t.config(bg=bg, highlightbackground=C['sel'] if on else C['bordo'])
            l1.config(bg=bg, fg=C['sel_fg'] if on else C['testo'])
            l2.config(bg=bg, fg=C['sel_fg'] if on else C['dim'])
        self.l_su_misura.config(text=_t('Stile su misura: hai cambiato qualche scelta') if self.o['stile'] == 'su_misura' else '')

    def _usa_stile(self, cod):
        for c, _n, _nt, v in _STILI:
            if c == cod:
                for k, val in v.items():
                    self._cambia(k, val, preset=True)
                break
        self._cambia('stile', cod, preset=True)
        self._disegna_stili()
        self._aggiorna_widget()

    def _aggiorna_widget(self):
        for k, (tipo, w) in self.vars.items():
            try:
                if tipo == 'menu':
                    w.config(text=dict(w._voci).get(self.o[k], w._voci[0][1]) + '   \u25BE')
                elif tipo == 'scala':
                    w.set(float(self.o[k]))
                elif tipo == 'campo':
                    w.delete(0, 'end')
                    w.insert(0, self.o[k])
                else:
                    w()
            except Exception:
                pass
        self._mostra_sfondo()
        self._mostra_entrata()

    def _campo(self, parent, k, largh=12):
        tk, C, S = self.tk, self.C, self.S
        e = tk.Entry(parent, bg=C['campo'], fg=C['campo_fg'], insertbackground=C['campo_fg'], relief='flat', width=largh,
                     font=self._f(10), highlightthickness=1, highlightbackground=C['bordo'], highlightcolor=C['sel'])
        e.insert(0, self.o.get(k, ''))
        e.bind('<KeyRelease>', lambda ev: self._cambia(k, e.get().strip()) if e.get().strip() != self.o.get(k, '') else None)
        e.bind('<FocusOut>', lambda ev: self._cambia(k, e.get().strip()) if e.get().strip() != self.o.get(k, '') else None)
        self.vars[k] = ('campo', e)
        return e

    def _pag_stile(self):
        tk, C, S = self.tk, self.C, self.S
        fr, d = self._card(self.contenitore)
        self.pagine['stile'] = fr
        tk.Label(d, text=_t('Stili pronti: si parte da uno e si cambia quello che si vuole nelle altre schede'),
                 bg=C['card'], fg=C['dim'], font=self._f(10), anchor='w').pack(fill='x', pady=(S(4), S(8)))
        g = tk.Frame(d, bg=C['card'])
        g.pack(fill='x')
        self.tess = {}
        for i, (cod, nome, nota, _v) in enumerate(_STILI):
            t = tk.Frame(g, bg=C['campo'], highlightthickness=2, cursor='hand2')
            t.grid(row=i // 2, column=i % 2, sticky='nsew', padx=(0 if i % 2 == 0 else S(5), S(5) if i % 2 == 0 else 0), pady=S(4))
            l1 = tk.Label(t, text=nome, bg=C['campo'], fg=C['testo'], font=self._f(12, 'bold'), anchor='w')
            l1.pack(fill='x', padx=S(12), pady=(S(8), 0))
            l2 = tk.Label(t, text=nota, bg=C['campo'], fg=C['dim'], font=self._f(9), anchor='w')
            l2.pack(fill='x', padx=S(12), pady=(0, S(8)))
            for wdg in (t, l1, l2):
                wdg.bind('<Button-1>', lambda e, c=cod: self._usa_stile(c))
            self.tess[cod] = (t, l1, l2)
        g.columnconfigure(0, weight=1, uniform='s')
        g.columnconfigure(1, weight=1, uniform='s')
        self.l_su_misura = tk.Label(d, text='', bg=C['card'], fg=C['giallo'] if not C['hc'] else C['testo'], font=self._f(10, 'bold'), anchor='w')
        self.l_su_misura.pack(fill='x', pady=(S(6), 0))
        r = self._riga(d, _t('Durata'))
        self._seg(r, 'durata', (('intero', _t('Brano intero')), ('demo', _t('Un minuto (demo)')), ('tratto', _t('Un tratto'))),
                  self._mostra_tratto).pack(side='left')
        self.r_tratto = self._riga(d, _t('Tratto'))
        tk.Label(self.r_tratto, text=_t('da'), bg=C['card'], fg=C['dim'], font=self._f(10)).pack(side='left')
        self._campo(self.r_tratto, 'da', 7).pack(side='left', padx=(S(6), S(10)), ipady=S(3))
        tk.Label(self.r_tratto, text=_t('a'), bg=C['card'], fg=C['dim'], font=self._f(10)).pack(side='left')
        self._campo(self.r_tratto, 'a', 7).pack(side='left', padx=(S(6), S(10)), ipady=S(3))
        tk.Label(self.r_tratto, text=_t('(minuti:secondi, es. 1:20)'), bg=C['card'], fg=C['dim'], font=self._f(9)).pack(side='left')
        self.l_dopo_tratto = tk.Frame(d, bg=C['card'])
        self.l_dopo_tratto.pack(fill='x')
        self._mostra_tratto()
        self._disegna_stili()

    def _mostra_tratto(self):
        self.r_tratto.pack_forget()
        if self.o['durata'] == 'tratto':
            self.r_tratto.pack(fill='x', pady=self.S(4), before=self.l_dopo_tratto)
        try:
            self._nome_uscita()
        except Exception:
            pass

    def _pag_testo(self):
        tk, C, S = self.tk, self.C, self.S
        fr, d = self._card(self.contenitore)
        self.pagine['testo'] = fr
        r = self._riga(d, _t('Carattere'))
        self._menu(r, 'font', [(n, n) for n in _FONT], largh=16).pack(side='left')
        self._spunta(r, 'grassetto', _t('Grassetto')).pack(side='left', padx=(S(14), 0))
        self._spunta(r, 'maiuscolo', _t('Maiuscolo')).pack(side='left', padx=(S(14), 0))
        r = self._riga(d, _t('Grandezza'))
        self._cursore(r, 'dim', 60, 150, 5, fmt='%d%%').pack(side='left')
        r = self._riga(d, _t('Allineamento'))
        self._seg(r, 'allinea', (('centro', _t('Al centro')), ('sinistra', _t('A sinistra')))).pack(side='left')
        self._spunta(r, 'ombra', _t('Ombra sotto il testo')).pack(side='left', padx=(S(14), 0))
        r = self._riga(d, _t('Testo'))
        self._colore(r, 'col_testo', ('#FFFFFF', '#FFF3C4', '#D6F1FF', '#FFFF00', '#C0C0C0')).pack(side='left')
        r = self._riga(d, _t('Cantato'))
        self._colore(r, 'col_cantato', ('#FFD21F', '#FF0000', '#FF46B4', '#00E5FF', '#39FF14', '#FF8A00')).pack(side='left')
        r = self._riga(d, _t('Alone'))
        self._spunta(r, 'alone', '').pack(side='left', padx=(0, S(8)))
        self._colore(r, 'col_alone', ('#39D0FF', '#FF46B4', '#FFD21F', '#A855F7', '#FFFFFF')).pack(side='left')
        r = self._riga(d, _t('Bordo'))
        self._colore(r, 'col_bordo', ('#040A1E', '#000000', '#14001E', '#3A0000')).pack(side='left')
        self._cursore(r, 'bordo', 0, 12, 1, fmt='%d px').pack(side='left', padx=(S(10), 0))
        r = self._riga(d, _t('Sillabe'))
        self._seg(r, 'sillabe', (('scandite', _t('Scandite')), ('scorrevoli', _t('A riempimento')))).pack(side='left')
        self._spunta(r, 'sillaba_auto', _t('Sillaba le parole intere')).pack(side='left', padx=(S(14), 0))
        r = self._riga(d, _t('Anticipo'))
        self._cursore(r, 'anticipo', -500, 500, 50, fmt='%+d ms').pack(side='left')
        tk.Label(r, text=_t('(+ = il colore arriva prima)'), bg=C['card'], fg=C['dim'], font=self._f(9)).pack(side='left', padx=(S(8), 0))

    def _pag_righe(self):
        tk, C, S = self.tk, self.C, self.S
        fr, d = self._card(self.contenitore)
        self.pagine['righe'] = fr
        r = self._riga(d, _t('Righe'))
        self._seg(r, 'righe', [(str(n), str(n)) for n in (2, 3, 4, 5, 6, 7)]).pack(side='left')
        r = self._riga(d, _t('Cambio righe'))
        self._seg(r, 'cambio', (('scorre', _t('Scorrono')), ('dissolvenza', _t('Dissolvenza')), ('pagine', _t('A pagine')))).pack(side='left')
        r = self._riga(d, _t('Riga cantata'))
        self._seg(r, 'posizione', (('centro', _t('Al centro')), ('basso', _t('In basso')))).pack(side='left')
        self._spunta(r, 'ingrandisci', _t('Piu\' grande')).pack(side='left', padx=(S(14), 0))
        r = self._riga(d, _t('Gia\' cantate'))
        self._seg(r, 'cantate', (('colorate', _t('Colorate')), ('bianche', _t('Tornano bianche')), ('sbiadite', _t('Sbiadite')),
                                 ('spariscono', _t('Spariscono')))).pack(side='left')
        r = self._riga(d, _t('Prossime'))
        self._seg(r, 'prossime', (('piene', _t('Piene')), ('sbiadite', _t('Sbiadite')))).pack(side='left')
        r = self._riga(d, _t('Interlinea'))
        self._cursore(r, 'interlinea', 70, 160, 5, fmt='%d%%').pack(side='left')
        r = self._riga(d, _t('Dietro il testo'))
        self._spunta(r, 'velo', _t('Velo scuro per leggere meglio sulle foto')).pack(side='left')
        r = self._riga(d, _t('Intestazione'))
        self._spunta(r, 'intestazione', _t('Mostra le righe iniziali del file (titolo, autore, BY...)')).pack(side='left')

    def _pag_sfondo(self):
        tk, C, S = self.tk, self.C, self.S
        fr, d = self._card(self.contenitore)
        self.pagine['sfondo'] = fr
        r = self._riga(d, _t('Sfondo'))
        self._menu(r, 'sfondo', (('notte', _t('Notte KaraDom (sfumatura blu)')), ('sfumatura', _t('Sfumatura di due colori')),
                                 ('colore', _t('Tinta unita')), ('file', _t('Immagine o video scelti')),
                                 ('copertina', _t('Copertina del brano (MP3)')), ('foto', _t('Foto dell\'artista da internet'))),
                   self._mostra_sfondo, largh=30).pack(side='left')
        self.r_col = self._riga(d, _t('Colore'))
        self._colore(self.r_col, 'col_sfondo', ('#060C1C', '#000000', '#1C0830', '#001A66', '#0B2A1A', '#2A0B0B', '#3A0050')).pack(side='left')
        self.r_col2 = self._riga(d, _t('Secondo colore'))
        self._colore(self.r_col2, 'col_sfondo2', ('#1A0B3A', '#000814', '#3A0A4A', '#00204A', '#0B3A2A', '#4A1A0B', '#000000')).pack(side='left')
        self.r_file = self._riga(d, _t('File'))
        self.e_sf = tk.Entry(self.r_file, bg=C['campo'], fg=C['campo_fg'], insertbackground=C['campo_fg'], relief='flat',
                             font=self._f(10), highlightthickness=1, highlightbackground=C['bordo'])
        self.e_sf.pack(side='left', fill='x', expand=True, ipady=S(4))
        self.e_sf.insert(0, self.o['file_sfondo'])
        self.e_sf.bind('<FocusOut>', lambda e: self._cambia('file_sfondo', self.e_sf.get().strip()))
        self._btn(self.r_file, _t('Sfoglia'), C['blu'], self._scegli_sfondo).pack(side='left', padx=(S(6), 0))
        self.r_scuro = self._riga(d, _t('Scurisci'))
        self._cursore(self.r_scuro, 'scuro', 0, 80, 5, fmt='%d%%').pack(side='left')
        self.r_sfoca = self._riga(d, _t('Sfoca'))
        self._cursore(self.r_sfoca, 'sfoca', 0, 30, 1, fmt='%d').pack(side='left')
        self.l_sf_nota = tk.Label(d, text='', bg=C['card'], fg=C['dim'], font=self._f(9), anchor='w', justify='left')
        self.l_sf_nota.pack(fill='x')
        tk.Frame(d, bg=C['bordo'], height=1).pack(fill='x', pady=S(8))
        r = self._riga(d, _t('Particelle'))
        self._seg(r, 'particelle', (('nessuna', _t('Nessuna')), ('neve', _t('Neve')), ('bolle', _t('Bolle')),
                                    ('coriandoli', _t('Coriandoli')))).pack(side='left')
        g = tk.Frame(d, bg=C['card'])
        g.pack(fill='x', pady=(S(6), 0))
        voci = (('stelle', _t('Stelle che brillano')), ('luce', _t('Luce che respira con la musica')),
                ('onda', _t('Equalizzatore della musica in basso')), ('movimento', _t('Immagine che si muove piano')),
                ('vignetta', _t('Bordi scuriti (vignettatura)')))
        for i, (k, t) in enumerate(voci):
            self._spunta(g, k, t).grid(row=i // 2, column=i % 2, sticky='w', pady=S(3), padx=(0, S(18)))
        self._mostra_sfondo()

    def _mostra_sfondo(self):
        s = self.o['sfondo']
        for rr in (self.r_col, self.r_col2, self.r_file, self.r_scuro, self.r_sfoca):
            rr.pack_forget()
        dopo = self.l_sf_nota
        if s in ('notte', 'colore', 'sfumatura'):
            self.r_col.pack(fill='x', pady=self.S(4), before=dopo)
        if s == 'sfumatura':
            self.r_col2.pack(fill='x', pady=self.S(4), before=dopo)
        if s == 'file':
            self.r_file.pack(fill='x', pady=self.S(4), before=dopo)
        if s in ('file', 'copertina'):
            self.r_scuro.pack(fill='x', pady=self.S(4), before=dopo)
            self.r_sfoca.pack(fill='x', pady=self.S(4), before=dopo)
        note = {'foto': _t('Serve internet: la foto si cerca su Wikidata/Wikipedia e si tiene per le volte dopo.'),
                'copertina': _t('L\'immagine messa dentro l\'MP3; se non c\'e\' resta lo sfondo Notte.'),
                'file': _t('Immagine (jpg, png) o video (mp4, mov...) che gira in loop.')}
        self.l_sf_nota.config(text=note.get(s, ''))

    def _pag_scritte(self):
        tk, C, S = self.tk, self.C, self.S
        fr, d = self._card(self.contenitore)
        self.pagine['scritte'] = fr
        g = tk.Frame(d, bg=C['card'])
        g.pack(fill='x', pady=(S(4), 0))
        voci = (('firma', _t('Artista e titolo in alto')), ('cartello', _t('Titolo grande all\'inizio')),
                ('banda', _t('Banda gialla nelle pause')), ('conto', _t('Conto alla rovescia (3 pallini)')),
                ('pallino', _t('Pallino sulle sillabe')), ('barra', _t('Barra di avanzamento in basso')),
                ('finale', _t('Schermata finale')))
        for i, (k, t) in enumerate(voci):
            self._spunta(g, k, t).grid(row=i // 2, column=i % 2, sticky='w', pady=S(3), padx=(0, S(18)))
        r = self._riga(d, _t('Testo finale'))
        self._campo(r, 'testo_finale', 40).pack(side='left', fill='x', expand=True, ipady=S(3))
        tk.Frame(d, bg=C['bordo'], height=1).pack(fill='x', pady=S(8))
        r = self._riga(d, _t('Marchio'))
        self._spunta(r, 'logo', '').pack(side='left', padx=(0, S(8)))
        self._seg(r, 'logo_pos', (('adx', _t('Alto destra')), ('asx', _t('Alto sinistra')), ('bdx', _t('Basso destra')),
                                  ('bsx', _t('Basso sinistra')))).pack(side='left')
        r = self._riga(d, _t('Logo tuo'))
        self.e_logo = self._campo(r, 'logo_file', 30)
        self.e_logo.pack(side='left', fill='x', expand=True, ipady=S(3))
        self._btn(r, _t('Sfoglia'), C['blu'], self._scegli_logo).pack(side='left', padx=(S(6), 0))
        tk.Label(d, text=_t('Vuoto = marchio KaraDom. Meglio un PNG con lo sfondo trasparente.'), bg=C['card'], fg=C['dim'],
                 font=self._f(9), anchor='w').pack(fill='x')
        r = self._riga(d, _t('Scritta in basso'))
        self._campo(r, 'scritta', 40).pack(side='left', fill='x', expand=True, ipady=S(3))
        tk.Label(d, text=_t('Per esempio il nome del locale, il sito o la serata.'), bg=C['card'], fg=C['dim'],
                 font=self._f(9), anchor='w').pack(fill='x')

    def _pag_video(self):
        tk, C, S = self.tk, self.C, self.S
        fr, d = self._card(self.contenitore)
        self.pagine['video'] = fr
        r = self._riga(d, _t('Formato'))
        self._menu(r, 'formato', [(c, n) for c, n, _w, _h in _FORMATI], self._prev_misura, largh=34).pack(side='left')
        r = self._riga(d, _t('Fotogrammi'))
        self._seg(r, 'fps', (('30', _t('30 al secondo')), ('60', _t('60 (piu\' fluido)')))).pack(side='left')
        r = self._riga(d, _t('Qualita\''))
        self._seg(r, 'qualita', (('veloce', _t('Veloce')), ('normale', _t('Normale')), ('alta', _t('Alta')))).pack(side='left')
        r = self._riga(d, _t('Codifica'))
        self._seg(r, 'codifica', (('h264', _t('H.264 (va ovunque)')), ('h265', _t('H.265 (file piu\' leggero)')))).pack(side='left')
        r = self._riga(d, _t('Inizio e fine'))
        self._spunta(r, 'dissolvenza', _t('Dissolvenza dal nero e verso il nero')).pack(side='left')
        r = self._riga(d, _t('Entrata'))
        self._seg(r, 'entrata', (('nessuna', _t('Nessuna')), ('karadom', _t('KaraDom (come le demo)')), ('logo', _t('Il tuo logo')),
                                 ('video', _t('Il tuo video'))), self._mostra_entrata).pack(side='left')
        self.r_ent_file = self._riga(d, _t('File'))
        self.e_ent = self._campo(self.r_ent_file, 'entrata_file', 30)
        self.e_ent.pack(side='left', fill='x', expand=True, ipady=S(3))
        self._btn(self.r_ent_file, _t('Sfoglia'), C['blu'], self._scegli_entrata).pack(side='left', padx=(S(6), 0))
        self.r_ent_testo = self._riga(d, _t('Scritta sotto'))
        self._campo(self.r_ent_testo, 'entrata_testo', 40).pack(side='left', fill='x', expand=True, ipady=S(3))
        self.l_ent_nota = tk.Label(d, text='', bg=C['card'], fg=C['dim'], font=self._f(9), anchor='w', justify='left')
        self.l_ent_nota.pack(fill='x')
        self._mostra_entrata()
        tk.Frame(d, bg=C['bordo'], height=1).pack(fill='x', pady=S(8))
        r = self._riga(d, _t('Insieme al video'))
        self._spunta(r, 'miniatura', _t('Miniatura (.jpg)')).pack(side='left')
        self._spunta(r, 'srt', _t('Sottotitoli (.srt)')).pack(side='left', padx=(S(14), 0))
        self._spunta(r, 'lrc_out', _t('Testo coi tempi (.lrc)')).pack(side='left', padx=(S(14), 0))

    def _pag_audio(self):
        tk, C, S = self.tk, self.C, self.S
        fr, d = self._card(self.contenitore)
        self.pagine['audio'] = fr
        r = self._riga(d, _t('Audio'))
        self._seg(r, 'audio', (('brano', _t('Il brano scelto')), ('guida', _t('Voce Guida accanto')))).pack(side='left')
        self.l_guida = tk.Label(d, text='', bg=C['card'], fg=C['dim'], font=self._f(9), anchor='w')
        self.l_guida.pack(fill='x')
        r = self._riga(d, _t('Tonalita\''))
        self._cursore(r, 'tono', -6, 6, 1, fmt='%+d').pack(side='left')
        tk.Label(r, text=_t('semitoni (la voce resta naturale)'), bg=C['card'], fg=C['dim'], font=self._f(9)).pack(side='left', padx=(S(8), 0))
        r = self._riga(d, _t('Velocita\''))
        self._cursore(r, 'velocita', 80, 120, 1, fmt='%d%%').pack(side='left')
        tk.Label(r, text=_t('il testo segue la nuova velocita\''), bg=C['card'], fg=C['dim'], font=self._f(9)).pack(side='left', padx=(S(8), 0))
        r = self._riga(d, _t('Volume'))
        self._spunta(r, 'normalizza', _t('Volume come piace a YouTube (-14 LUFS)')).pack(side='left')
        r = self._riga(d, _t('Qualita\' audio'))
        self._seg(r, 'abr', (('192', '192 kbps'), ('256', '256 kbps'), ('320', '320 kbps'))).pack(side='left')
        tk.Frame(d, bg=C['bordo'], height=1).pack(fill='x', pady=S(8))
        tk.Label(d, text=_t('Solo per i MIDI'), bg=C['card'], fg=C['dim'], font=self._f(9, 'bold'), anchor='w').pack(fill='x')
        r = self._riga(d, _t('Banco suoni'))
        voci = [('', _t('Come nel Mixer'))] + _banchi()
        if self.o.get('banco') and self.o['banco'] not in dict(voci):
            voci.append((self.o['banco'], os.path.splitext(os.path.basename(self.o['banco']))[0]))
        self.m_banco = self._menu(r, 'banco', voci, largh=30)
        self.m_banco.pack(side='left')
        self._btn(r, _t('Sfoglia'), C['blu'], self._scegli_banco).pack(side='left', padx=(S(6), 0))
        r = self._riga(d, _t('Canale 4'))
        self._spunta(r, 'muto4', _t('Togli il canale 4 (la melodia che fa da guida)')).pack(side='left')

    def _scegli_banco(self):
        from tkinter import filedialog
        f = filedialog.askopenfilename(parent=self.win, filetypes=[(_t('Banco suoni'), '*.sf2 *.sf3'), (_t('Tutti'), '*.*')])
        if f:
            nome = os.path.splitext(os.path.basename(f))[0]
            mb = self.m_banco
            if f not in dict(mb._voci):
                mb._voci = list(mb._voci) + [(f, nome)]

                def scegli(v=f, t=nome):
                    mb.config(text=t + '   \u25BE')
                    self._cambia('banco', v)
                mb.nametowidget(mb['menu']).add_command(label=nome, command=scegli)
            mb.config(text=nome + '   \u25BE')
            self._cambia('banco', f)

    def _mostra_entrata(self):
        s = self.o.get('entrata', 'nessuna')
        for rr in (self.r_ent_file, self.r_ent_testo):
            rr.pack_forget()
        if s in ('logo', 'video'):
            self.r_ent_file.pack(fill='x', pady=self.S(4), before=self.l_ent_nota)
        if s == 'logo':
            self.r_ent_testo.pack(fill='x', pady=self.S(4), before=self.l_ent_nota)
        note = {'karadom': _t('L\'animazione col suono delle demo YouTube (6 s) prima del brano.'),
                'logo': _t('La tua immagine (meglio PNG trasparente) entra animata con un suono, 4,5 s.'),
                'video': _t('Una sigla tua (mp4, mov...): va in testa cosi\' com\'e\', con il suo audio.')}
        self.l_ent_nota.config(text=note.get(s, ''))

    def _scegli_entrata(self):
        from tkinter import filedialog
        if self.o.get('entrata') == 'video':
            tipi = [(_t('Video'), '*.mp4 *.mov *.mkv *.webm *.avi *.m4v *.wmv')]
        else:
            tipi = [(_t('Immagini'), '*.png *.jpg *.jpeg *.webp *.bmp')]
        f = filedialog.askopenfilename(parent=self.win, filetypes=tipi)
        if f:
            self.e_ent.delete(0, 'end')
            self.e_ent.insert(0, f)
            self._cambia('entrata_file', f)

    def _scegli_logo(self):
        from tkinter import filedialog
        f = filedialog.askopenfilename(parent=self.win, filetypes=[(_t('Immagini'), '*.png *.jpg *.jpeg *.webp *.bmp')])
        if f:
            self.e_logo.delete(0, 'end')
            self.e_logo.insert(0, f)
            self._cambia('logo_file', f)

    def _sfoglia(self):
        from tkinter import filedialog
        f = filedialog.askopenfilename(parent=self.win, filetypes=[
            (_t('Karaoke MP3 o MIDI'), '*.mp3 *.mid *.midi *.kar'), ('MP3', '*.mp3'), ('MIDI', '*.mid *.midi *.kar'),
            (_t('Tutti'), '*.*')], initialdir=os.path.dirname(self.sorgente) if self.sorgente else None)
        if f:
            self.e_file.delete(0, 'end')
            self.e_file.insert(0, f)
            self._carica(f)

    def _carica(self, f):
        if not f or not os.path.isfile(f):
            return
        self.sorgente = f
        _salva('ultimo', f)
        self.l_info.config(text=_t('Leggo il brano...'), fg=self.C['dim'])
        self._nome_uscita()

        def lavoro():
            try:
                info = _leggi(f)
            except Exception as e:
                info = dict(errore=str(e))
            self.win.after(0, lambda: self._caricato(f, info))
        threading.Thread(target=lavoro, daemon=True).start()

    def _caricato(self, f, info):
        C = self.C
        if f != self.sorgente:
            return
        if info.get('errore') or not info.get('sill'):
            self.info = None
            self.l_info.config(text='\u26A0  ' + (info.get('errore') or _t('Nessun testo sincronizzato nel file')),
                               fg=C['giallo'] if not C['hc'] else C['testo'])
            self._anteprima_dopo(50)
            return
        self.info = info
        fonte = {'sylt': _t('testo SYLT'), 'lrc': _t('testo dal file LRC'), 'midi': (_t('MIDI: audio col banco') + ' ' + os.path.splitext(os.path.basename(self.o['banco']))[0])
                 if self.o.get('banco') else _t('MIDI: audio con i suoni del Mixer')}
        dur = info.get('dur') or 0
        testo = '\u2714  %s  \u00B7  %d %s  \u00B7  %d:%02d  \u00B7  %s' % (
            (' - '.join(x for x in (info.get('art'), info.get('tit')) if x) or os.path.basename(f)),
            len(info['sill']), _t('sillabe'), int(dur) // 60, int(dur) % 60, fonte.get(info.get('fonte'), ''))
        self.l_info.config(text=testo, fg=C['verde'] if not C['hc'] else C['testo'])
        self.l_guida.config(text=(_t('Voce Guida trovata: ') + os.path.basename(info['guida'])) if info.get('guida')
                            else _t('Nessuna Voce Guida accanto al brano: si usa il brano scelto'))
        self.sc_tempo.config(to=max(1, int(dur)))
        primo = next((ms for t, ms in info['sill'] if t.strip() and ms > 0), 0) / 1000.0
        self.sc_tempo.set(min(int(dur * 0.4), int(primo + 25)) if dur > 60 else int(primo + 2))
        self._chiave_prev = None
        self._anteprima_dopo(50)

    def _scegli_sfondo(self):
        from tkinter import filedialog
        f = filedialog.askopenfilename(parent=self.win, filetypes=[
            (_t('Immagini o video'), '*.jpg *.jpeg *.png *.bmp *.webp *.mp4 *.mov *.mkv *.webm *.avi *.m4v *.wmv')])
        if f:
            self.e_sf.delete(0, 'end')
            self.e_sf.insert(0, f)
            self._cambia('file_sfondo', f)

    def _scegli_cartella(self):
        from tkinter import filedialog
        f = filedialog.askdirectory(parent=self.win, initialdir=self.o['cartella'] or None)
        if f:
            self.e_cart.delete(0, 'end')
            self.e_cart.insert(0, f)
            self._cambia('cartella', f)
            self._nome_uscita()

    def _apri_cartella(self):
        c = self.e_cart.get().strip() or self.o['cartella']
        try:
            os.makedirs(c, exist_ok=True)
            os.startfile(c)
        except Exception:
            pass

    def _nome_uscita(self):
        if not self.sorgente:
            self.l_uscita.config(text='')
            return
        n = os.path.splitext(os.path.basename(self.sorgente))[0]
        suff = {'demo': ' - demo', 'tratto': ' - tratto'}.get(self.o['durata'], '')
        self.l_uscita.config(text=_t('Uscita: ') + '%s%s - video karaoke.mp4' % (n, suff))

    def _barra(self, q):
        c = self.cv_bar
        c.delete('all')
        w = max(1, c.winfo_width())
        h = max(1, c.winfo_height())
        if q > 0:
            c.create_rectangle(0, 0, int(w * min(1.0, q / 100.0)), h, fill=self.C['verde'], width=0)

    def _prog(self, v, testo, cur=None, tot=None, resto=None):
        def fai():
            try:
                self._barra(v)
                self.l_perc.config(text='%d%%' % int(v))
                self.l_stato.config(text=testo)
                if resto is not None and resto > 0:
                    self.l_resto.config(text=_t('mancano ~%d:%02d') % (int(resto) // 60, int(resto) % 60))
                elif cur is not None and tot:
                    self.l_resto.config(text='%d:%02d / %d:%02d' % (int(cur) // 60, int(cur) % 60, int(tot) // 60, int(tot) % 60))
            except Exception:
                pass
        try:
            self.win.after(0, fai)
        except Exception:
            pass

    def _genera(self):
        import moduli.convertitore as mc
        if self.lavora:
            return
        f = self.e_file.get().strip()
        if not f or not os.path.isfile(f):
            mc.messagebox.showwarning(_t('Attenzione'), _t('Scegli prima un brano MP3 o MIDI'), parent=self.win)
            return
        if f != self.sorgente:
            self._carica(f)
        self._cambia('cartella', self.e_cart.get().strip() or self.o['cartella'])
        self._cambia('file_sfondo', self.e_sf.get().strip())
        o = dict(self.o)
        self.lavora = True
        self._fermo = False
        self.cv.is_converting = True
        self._attivo(self.b_vai, False)
        self._attivo(self.b_stop, True)
        self._prog(0, _t('Avvio...'))
        sistema = getattr(self.cv, 'system', None)

        def suona():
            try:
                return bool(getattr(sistema, 'is_playing', False))
            except Exception:
                return False

        def lavoro():
            try:
                out, mini = _produci(o, f, o['cartella'], self._prog, lambda m: print(m), lambda: self._fermo,
                                     lambda ex: setattr(self, '_exporter', ex), suona)
                self.win.after(0, lambda: self._finito(out, mini, None))
            except Exception as e:
                self.win.after(0, lambda m=str(e): self._finito(None, None, m))
        threading.Thread(target=lavoro, daemon=True).start()

    def _finito(self, out, mini, errore):
        import moduli.convertitore as mc
        self.lavora = False
        self.cv.is_converting = False
        self._exporter = None
        try:
            self._attivo(self.b_vai, True)
            self._attivo(self.b_stop, False)
        except Exception:
            return
        if errore:
            if errore == 'annullata':
                self._prog(0, _t('Conversione annullata'))
                self.l_resto.config(text='')
                return
            self._prog(0, '\u274C ' + errore[:90])
            mc.messagebox.showerror(_t('Errore'), errore, parent=self.win)
            return
        self._prog(100, '\u2714 ' + _t('Video pronto'))
        self.l_resto.config(text='')
        testo = _t('Video karaoke creato!') + '\n\n' + out
        if mini:
            testo += '\n\n' + _t('Insieme al video:') + '\n' + '\n'.join(os.path.basename(x) for x in mini if x)
        mc.messagebox.showinfo(_t('Successo'), testo, parent=self.win)

    def _annulla(self):
        self._fermo = True
        ex = self._exporter
        if ex is not None:
            try:
                ex.cancel()
            except Exception:
                pass
        self._prog(0, _t('Annullamento...'))

    def _chiudi(self):
        self._fermo = True
        try:
            self.cv.window.destroy()
        except Exception:
            pass

    def _prev_misura(self):
        self._chiave_prev = None
        self._anteprima_dopo(50)

    def _anteprima_dopo(self, ms=400):
        try:
            if self._anteprima_job:
                self.win.after_cancel(self._anteprima_job)
            self._anteprima_job = self.win.after(ms, self._anteprima)
        except Exception:
            pass

    def _anteprima(self):
        self._anteprima_job = None
        try:
            t = float(self.sc_tempo.get())
            self.l_tempo.config(text='%d:%02d' % (int(t) // 60, int(t) % 60))
        except Exception:
            t = 0.0
        W, H = _formato(self.o)
        q = min(self.PW / float(W), self.PH / float(H))
        pw, ph = max(2, int(W * q)) // 2 * 2, max(2, int(H * q)) // 2 * 2
        o = dict(self.o)
        info = self.info or dict(sill=[('\nCOSI\' SARA\' ', 0.0), ('IL ', 600.0), ('TUO ', 900.0), ('VI', 1200.0), ('DEO', 1500.0),
                                       ('\nSCEGLI ', 2400.0), ('UN ', 2900.0), ('BRA', 3200.0), ('NO', 3500.0)],
                                 art='KaraDom', tit=_t('Anteprima'), cop=None, dur=10, guida=None)
        if not self.info:
            t = 1.3
        chiave = (tuple(sorted((k, v) for k, v in o.items() if k not in (
            'cartella', 'miniatura', 'qualita', 'fps', 'audio', 'durata', 'stile', 'srt', 'lrc_out', 'codifica', 'dissolvenza',
            'abr', 'normalizza', 'tono', 'da', 'a', 'pagina', 'entrata', 'entrata_file', 'entrata_testo'))), pw, ph, id(self.info))
        self._anteprima_gen += 1
        gen = self._anteprima_gen

        def lavoro():
            with self._blocco:
                if gen != self._anteprima_gen:
                    return
                self._lavoro_prev(chiave, info, o, pw, ph, t, gen)
        threading.Thread(target=lavoro, daemon=True).start()

    def _lavoro_prev(self, chiave, info, o, pw, ph, t, gen):
            try:
                if self._chiave_prev != chiave or self._video_prev is None:
                    if self._video_prev is not None:
                        self._video_prev.chiudi()
                    sill = _prepara_sillabe(o, info['sill'])
                    vel = max(0.5, min(2.0, float(o.get('velocita') or 100) / 100.0))
                    if abs(vel - 1.0) > 0.001:
                        sill = [(tx, ms / vel) for tx, ms in sill]
                    self._video_prev = _Video(dict(o), sill, info, pw, ph, 30, lambda m: None, None)
                    self._chiave_prev = chiave
                if gen != self._anteprima_gen:
                    return
                v = self._video_prev
                t = t / v.vel
                for dt in (-1600, -1000, -500, -200):
                    v.fotogramma(max(0.0, t * 1000 + dt))
                im = v.fotogramma(t * 1000).convert('RGB')
                self.win.after(0, lambda: self._mostra(im, gen))
            except Exception as e:
                print('[347] anteprima: %s' % e)

    def _mostra(self, im, gen):
        if gen != self._anteprima_gen:
            return
        try:
            from PIL import ImageTk
            self._foto = ImageTk.PhotoImage(im)
            c = self.cv_prev
            c.delete('all')
            c.create_image(self.PW // 2, self.PH // 2, image=self._foto)
        except Exception as e:
            print('[347] anteprima: %s' % e)


def _show(self):
    import tkinter as tk
    import moduli.convertitore as mc
    if not mc.FFMPEG_AVAILABLE:
        mc.messagebox.showerror(_t('Errore'), _t('FFmpeg non trovato!'), parent=self.parent)
        return
    if not mc.PIL_AVAILABLE:
        mc.messagebox.showerror(_t('Errore'), _t('Pillow non installato!'), parent=self.parent)
        return
    if self.window is not None:
        try:
            if self.window.winfo_exists():
                self.window.deiconify()
                self.window.lift()
                return
        except Exception:
            pass
    self.window = tk.Toplevel(self.parent)
    self.window.withdraw()
    self.window.title(_t('Convertitore video karaoke'))
    try:
        self.window.iconbitmap(os.path.join(_radice(), 'img', 'icona.ico'))
    except Exception:
        pass
    self._f347 = _Finestra(self)
    self.window.update_idletasks()
    w, h = self.window.winfo_reqwidth(), self.window.winfo_reqheight()
    sw, sh = self.window.winfo_screenwidth(), self.window.winfo_screenheight()
    w, h = min(w, int(sw * 0.96)), min(h, int(sh * 0.92))
    self.window.geometry('%dx%d+%d+%d' % (w, h, max(0, (sw - w) // 2), max(0, (sh - h) // 2 - 30)))
    self.window.minsize(min(w, mc.S(900)), min(h, mc.S(560)))
    self.window.deiconify()
    try:
        self.window.lift()
        self.window.focus_force()
    except Exception:
        pass


def apply():
    if _spenta() or not _versione_5312():
        return False
    import moduli.convertitore as mc
    C = mc.ConvertitoreKaraoke
    if getattr(C, '_ver347', 0) == _VER:
        return True
    if not getattr(C, '_o347_show', None):
        C._o347_show = C.show
    C.show = _show
    C._ver347 = _VER
    print('[347] convertitore video nuovo: MP3 e MIDI, stili delle demo (v%d)' % _VER)
    return True
