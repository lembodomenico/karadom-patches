# 386 - whatsapp gruppi

A_CALDO = True
_VER = 13

import re
import sys

_JS = r"""(()=>{if(window.__kd386_11)return;window.__kd386_11=1;
const tel=s=>/^[+\d][\d\s().-]{5,}$/.test(s),lett=s=>/\p{L}/u.test(s),pul=s=>(s||'').replace(/^~\s*/,'').trim();
const chi=e=>{if(e.button||!e.target||!e.target.closest)return null;const el=e.target.closest('[data-testid="author"]');if(!el)return null;
let t=pul(el.innerText||el.textContent);if(tel(t)){const w=el.parentElement&&el.parentElement.parentElement;for(const s of w?w.querySelectorAll('span'):[]){const q=pul(s.innerText);if(s!==el&&q&&lett(q)&&!tel(q)&&q.length<40){t=q;break}}}
return t||null};
for(const k of ['pointerdown','mousedown','pointerup','mouseup','click'])window.addEventListener(k,e=>{if(!e.isTrusted)return;const n=chi(e);if(!n)return;
e.stopImmediatePropagation();e.preventDefault();if(k==='click')chrome.webview.postMessage('karadom381:'+n)},true);
const esce=r=>{if(r.matches('.message-out')||r.querySelector('.message-out')||r.closest('.message-out'))return true;if(r.matches('.message-in')||r.querySelector('.message-in'))return false;
const c=r.querySelector('[data-testid="msg-container"]')||r,m=document.querySelector('#main [data-testid="conversation-panel-messages"]')||document.querySelector('#main');if(!m)return false;
const x=c.getBoundingClientRect(),y=m.getBoundingClientRect();return (x.left+x.right)/2>(y.left+y.right)/2+20};
const msg=(e,d)=>{if(e.button||!e.target||!e.target.closest)return null;const x=e.target;if(x.closest('[data-testid="author"],button,[role="button"],img,video,audio,input,[contenteditable="true"]'))return null;
const r=x.closest('[data-testid^="conv-msg-"],[role="row"],.message-in');if(!r||!r.closest('#main'))return null;const s=getSelection();if(!d&&s&&!s.isCollapsed&&String(s).trim())return null;
const g=document.createRange();g.kdmio=esce(r);let u=x.closest('[data-pre-plain-text]')||[...r.querySelectorAll('[data-pre-plain-text]')].find(p=>!p.closest('[role="button"]'));
if(!u){const t=[...r.querySelectorAll('.selectable-text,[data-testid="selectable-text"]')].filter(q=>!q.parentElement.closest('.selectable-text,[data-testid="selectable-text"]')&&!q.closest('[role="button"]'));u=t[0]}
if(u){if(!(u.innerText||'').trim())return null;g.selectNodeContents(u);return g}
const c=r.querySelector('[data-testid="msg-container"]')||r;if(!(c.innerText||'').trim())return null;g.selectNodeContents(c);const w=c.querySelector('[data-testid="sticker_like_msg_author_wrapper"]')||(c.querySelector('[data-testid="author"]')||{}).parentElement;
if(w&&c.contains(w))g.setStartAfter(w);return String(g).trim()?g:null};
const LET=/[\p{L}\p{N}'’]/u;window.__kddc=__DC__;
const parola=(e,g)=>{const c=document.caretRangeFromPoint&&document.caretRangeFromPoint(e.clientX,e.clientY);if(!c||c.startContainer.nodeType!==3)return null;const n=c.startContainer,t=n.data;
if(!g.intersectsNode(n))return null;let a=c.startOffset,b=a;if(!(LET.test(t[a]||'')||LET.test(t[a-1]||'')))return null;while(a>0&&LET.test(t[a-1]))a--;while(b<t.length&&LET.test(t[b]))b++;
if(a>=b)return null;const q=document.createRange();q.setStart(n,a);q.setEnd(n,b);if(![...q.getClientRects()].some(k=>e.clientX>=k.left-2&&e.clientX<=k.right+2&&e.clientY>=k.top-2&&e.clientY<=k.bottom+2))return null;
return {n,a,b,p:t.slice(a,b).replace(/^['’]+|['’]+$/g,'')}};
let tim=0,sparato=0;
window.addEventListener('mousedown',e=>{if(e.isTrusted&&e.detail>1&&msg(e,1))e.preventDefault()},true);
window.addEventListener('keydown',e=>{if(e.key==='F9'&&e.ctrlKey&&!e.altKey&&!e.shiftKey){e.preventDefault();e.stopImmediatePropagation();chrome.webview.postMessage('karadom386:tasto')}},true);
window.addEventListener('click',e=>{if(!e.isTrusted)return;const g=msg(e,e.detail>1);if(!g)return;e.stopImmediatePropagation();e.preventDefault();if(e.detail>1)return;
const w=parola(e,g);clearTimeout(tim);sparato=0;if(!w||!/\p{L}/u.test(w.p))return;tim=setTimeout(()=>{sparato=1;chrome.webview.postMessage('karadom386:uno:'+w.p)},(window.__kddc||500)+40)},true);
window.addEventListener('dblclick',e=>{if(!e.isTrusted)return;const g=msg(e,1);if(!g)return;e.stopImmediatePropagation();e.preventDefault();clearTimeout(tim);if(sparato)chrome.webview.postMessage('karadom386:annulla');sparato=0;
const w=parola(e,g);if(w)g.setStart(w.n,w.a);const s=getSelection();s.removeAllRanges();s.addRange(g);
chrome.webview.postMessage(g.kdmio?'karadom386:mio:'+String(g):'karadom386:cerca')},true)})()"""

_SCELTO = r"""const tel=s=>/^[+\d][\d\s().-]{5,}$/.test(s),pul=s=>(s||'').replace(/^~\s*/,'').trim(),gruppo=!!document.querySelector('#main [data-testid="author"]');
const s=getSelection();let a='';if(s.rangeCount&&!s.isCollapsed){let n=s.getRangeAt(0).startContainer;n=n.nodeType===1?n:n.parentElement;
const riga=n&&n.closest('[data-testid^="conv-msg-"],[role="row"],.message-in');const r=n&&(n.closest('[data-pre-plain-text]')||(riga||n).querySelector('[data-pre-plain-text]'));
if(!(riga&&riga.querySelector('.message-out'))&&!(r&&r.closest('.message-out'))){const m=r&&/\]\s*([^]*?):\s*$/.exec(r.getAttribute('data-pre-plain-text')||'');
if(m)a=m[1].trim();const u=riga&&riga.querySelector('[data-testid="author"]');if(u&&(!a||tel(a))){let q=pul(u.innerText);
if(tel(q)){const w=u.parentElement&&u.parentElement.parentElement;for(const x of w?w.querySelectorAll('span'):[]){const z=pul(x.innerText);if(x!==u&&z&&/\p{L}/u.test(z)&&!tel(z)&&z.length<40){q=z;break}}}if(q)a=q}}}
return JSON.stringify({testo:s.toString(),autore:a,chat:gruppo&&s.rangeCount&&!s.isCollapsed?'':nome()})})()"""


def _modulo381():
    try:
        import moduli.glow_button as gb
        C = getattr(gb.GlowButton._draw, '__globals__', {}).get('_Centro')
        if C is None or getattr(C, '_ver381', 0) < 12:
            return None
        # premi puo' essere avvolta da altre patch (es. 388): si cerca quella della 381 fra le salvate
        for k, f in list(C.__dict__.items()):
            g = getattr(f, '__globals__', None)
            if (k == 'premi' or k.startswith('_o')) and g and g.get('_JS_CLICK') and g.get('_Pannello'):
                return g
    except Exception:
        pass
    return None


def _ganci(g):
    Web, Pan = g['_Web'], g['_Pannello']
    om = Web.__dict__.get('_o386_m') or Web._messaggio
    Web._o386_m = om

    def _messaggio(self, a, b):
        try:
            m = g['_testo_com'](b, 5)
            if m == 'karadom386:cerca':
                return self.notizie.put(('cerca386', None))
            if m == 'karadom386:tasto':
                return self.notizie.put(('tasto386', None))
            if m == 'karadom386:annulla':
                return self.notizie.put(('annulla386', None))
            if m.startswith('karadom386:uno:'):
                return self.notizie.put(('uno386', m[15:]))
            if m.startswith('karadom386:mio:'):
                return self.notizie.put(('mio386', m[15:]))
        except Exception:
            pass
        return om(self, a, b)
    Web._messaggio = _messaggio
    on = Pan.__dict__.get('_o386_n') or Pan._notizia
    Pan._o386_n = on

    def _notizia(self, cosa, v):
        if cosa == 'uno386':
            import time
            e = self.lib.entry_cantante
            self._kd386_prima = (time.time(), e.get(), str(e.cget('fg')))
            return self._cantante(v)
        if cosa == 'tasto386':
            return self.nascondi()
        if cosa == 'annulla386':
            return _rimetti(self)
        if cosa == 'cerca386':
            self._kd386 = True
            return self.prendi('brano')
        if cosa == 'mio386':
            return _prenota(g, self, v or '', '')
        if cosa == 'brano':
            self._kd386 = False
            return _prenota(g, self, v.get('testo') or '', v.get('autore') or v.get('chat') or '')
        return on(self, cosa, v)
    Pan._notizia = _notizia

    oi = Pan.__dict__.get('_o386_i') or Pan.__init__
    Pan._o386_i = oi

    def __init__(self, lib):
        oi(self, lib)
        try:
            for b in self.testa.winfo_children():
                if b.winfo_class() == 'Button' and str(b.cget('text')) not in ('È il cantante', 'Is the singer'):
                    b.pack_forget()                   # resta solo il bottone del cantante (chat privata: nome della chat)
        except Exception:
            pass
    Pan.__init__ = __init__

    ov = Pan.__dict__.get('_o386_v') or Pan.invito
    Pan._o386_v = ov

    def invito(self):
        self.di(g['_t']('1 clic sul nome o su una parola = cantante  ·  2 clic sul titolo = cerca il brano  ·  Ctrl+F9 chiude', '1 click on the name or a word = singer  ·  2 clicks on the title = search the song  ·  Ctrl+F9 closes'))
    Pan.invito = invito


_RX_MOD = re.compile(r'\s*(?:modificato|modificado|modifié|edited|bearbeitet)?\s*\d{1,2}[:.]\d{2}(?:\s*[ap]\.?m\.?)?\s*$', re.I)
_RX_MOD2 = re.compile(r'(?:modificato|modificado|modifié|edited|bearbeitet)\s*$', re.I)


def _pulisci(t):
    t = ' '.join(r for r in (_RX_MOD2.sub('', _RX_MOD.sub('', r)).strip() for r in (t or '').splitlines()) if r)
    for _ in range(2):
        t = _RX_MOD2.sub('', _RX_MOD.sub('', t)).strip()
    return t


def _rimetti(p):
    import time
    t = getattr(p, '_kd386_prima', None)
    p._kd386_prima = None
    if t and time.time() - t[0] < 2.5:
        e = p.lib.entry_cantante
        e.delete(0, 'end')
        e.insert(0, t[1])
        e.config(fg=t[2])


def _dc():
    try:
        import ctypes
        return max(200, min(1500, int(ctypes.windll.user32.GetDoubleClickTime())))
    except Exception:
        return 500


def _prenota(g, p, testo, autore):
    t = _pulisci(g['_leggi'](_pulisci(testo) if '\n' not in (testo or '') else testo)[1])
    s = g['_da_cercare'](t)
    if not s.strip():
        return p.di(g['_t']('In questo messaggio non c\'è testo', 'This message has no text'), True)
    chi = g['_nome'](autore)
    if chi and g['_ha_lettere'](chi) and p._vuoto('entry_cantante'):
        p._campo('entry_cantante', chi)
    p._campo('entry_filtro', s)
    p.lib._debounce_suggerimenti()
    p.di(g['_t']('Cerco: %s  —  scegli il brano qui sotto e premi Aggiungi', 'Searching: %s  —  choose the song below and press Add') % s)
    p.lib.entry_filtro.focus_force()


def _tasto(g):
    import tkinter as tk
    r = getattr(tk, '_default_root', None)
    if r is None or getattr(r, '_kd386_tasto', False):
        return
    r._kd386_tasto = True

    def fa(e=None):
        try:
            g['_premi'](r)
        except Exception as x:
            print('[386] %s' % x)
        return 'break'
    r.bind_all('<Control-F9>', fa, add='+')
    C = g.get('_Centro')
    fr = C.__dict__.get('_frase') if C is not None else None
    if fr is not None and not getattr(fr, '_kd386', False):
        def _frase(self, nome):
            return 'WhatsApp (Ctrl+F9)' if nome == 'whatsapp' else fr(self, nome)
        _frase._kd386 = True
        C._o386_f = fr
        C._frase = _frase


def _titolare_1712():
    """PC del titolare e di Marco Corradini (licenza firmata)."""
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

def apply():
    if not _titolare_1712():
        return False
    g = _modulo381()
    if g is None:
        return False
    if g.get('_ver386') == _VER:
        return True
    base = g.get('_o386_click') or g['_JS_CLICK']
    g['_o386_click'] = base
    g['_JS_CLICK'] = base + ';' + _JS.replace('__DC__', str(_dc()))
    g['_o386_scelto'] = g.get('_o386_scelto') or g['_JS_SCELTO']
    g['_JS_SCELTO'] = '(()=>{' + g['_JS_NOME'] + _SCELTO
    _ganci(g)
    try:
        _tasto(g)
    except Exception:
        pass
    g['_ver386'] = _VER
    try:
        import tkinter as tk
        r = getattr(tk, '_default_root', None)
        lib = getattr(getattr(r, '_karadom_system', None), 'libreria', None)
        if lib is not None and lib.__dict__.get('_wa381') is not None:
            g['_cambia_pannello']()
    except Exception:
        pass
    return True


def revert():
    g = _modulo381()
    if g is not None and g.get('_o386_click'):
        g['_JS_CLICK'] = g.pop('_o386_click')
        if g.get('_o386_scelto'):
            g['_JS_SCELTO'] = g.pop('_o386_scelto')
        for C, k, n in ((g['_Web'], '_o386_m', '_messaggio'), (g['_Pannello'], '_o386_n', '_notizia'), (g['_Pannello'], '_o386_i', '__init__'), (g['_Pannello'], '_o386_v', 'invito')):
            if k in C.__dict__:
                setattr(C, n, C.__dict__[k])
                delattr(C, k)
        g.pop('_ver386', None)
    return True
