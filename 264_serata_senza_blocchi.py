# 264 - serata senza blocchi
import base64
import os
import sys
import threading
import time

_VER = 3
_SRC_INS = "ZGVmIGluc2VyaXNjaV9icmFubyhzZWxmLCB0cmVlX3RvcCwgdHJlZV9ib3R0b20sIGxhYmVsX3RvcCwgbGFiZWxfYm90dG9tKToKICAgICMgWzI0LTExLTIwMjZdIFN0ZXNzYSBsb2dpY2EgZGkgcHJpbWEsIG1hIGxlIGNoaWFtYXRlIGRpIHJldGUgKHRpdG9sbyBZb3VUdWJlLAogICAgIyBtYXJrX2luc2VydGVkLCBzZXRfYmFzZSkgZ2lyYW5vIGluIHNvdHRvZm9uZG86IGNvbiBJbnRlcm5ldCBsZW50YSBsYSBmaW5lc3RyYQogICAgIyBub24gcmVzdGEgcGl1JyBmZXJtYSBmaW5vIGEgMzAgcy4gVW4gc2Vjb25kbyBjbGljIG1lbnRyZSBsYXZvcmEgdmllbmUgaWdub3JhdG8uCiAgICBpZiBnZXRhdHRyKHNlbGYsICdfaW5zX2luX2NvcnNvJywgRmFsc2UpOgogICAgICAgIHJldHVybgogICAgc2VsX3RvcCA9IHRyZWVfdG9wLnNlbGVjdGlvbigpCiAgICBzZWxfYm90ID0gdHJlZV9ib3R0b20uc2VsZWN0aW9uKCkKCiAgICBpZiBub3Qgc2VsX3RvcCBvciBub3Qgc2VsX2JvdDoKICAgICAgICBzZWxmLl9tc2dfd2FybmluZygiQXR0ZW56aW9uZSIsICJTZWxlemlvbmEgcmljaGllc3RhIGUgYnJhbm8hIikKICAgICAgICByZXR1cm4KCiAgICB2X3RvcCA9IHRyZWVfdG9wLml0ZW0oc2VsX3RvcFswXSwgInZhbHVlcyIpCiAgICB2X2JvdCA9IHRyZWVfYm90dG9tLml0ZW0oc2VsX2JvdFswXSwgInZhbHVlcyIpCgogICAgaWRfcmVtb3RvID0gdl90b3BbMF0KICAgIGNhbnRhbnRlID0gc3RyKHZfdG9wWzFdKS5zdHJpcCgpLnVwcGVyKCkKICAgIHRvbmFsaXRhID0gc3RyKHZfdG9wWzRdKS5zdHJpcCgpCiAgICBjb2RpY2VfZGV2ID0gc3RyKHZfdG9wWzVdKS5zdHJpcCgpIGlmIGxlbih2X3RvcCkgPiA1IGVsc2UgJycKICAgIGJyYW5vX3JpY2hpZXN0byA9IHN0cih2X3RvcFsyXSkuc3RyaXAoKQogICAgcmlnYV90b3AgPSBzZWxfdG9wWzBdCgogICAgIyDinIUgTG9jYWxlOiBub21lIGZpbGUgZSBwZXJjb3JzbyBkYWxsYSBwYXJ0ZSBCQVNTQSAoZmlsZSB0cm92YXRvKSDigJQgY29tZSBvcmlnaW5hbGUKICAgIHRpdG9sb19yYXcgPSBzdHIodl9ib3RbMF0pLnN0cmlwKCkKICAgIHBlcmNvcnNvID0gc3RyKHZfYm90WzNdKS5zdHJpcCgpCiAgICAjIOKchSBzZSBpbCBmaWxlIGxvY2FsZSBub24gaGEgcGVyY29yc28sIHVzbyBxdWVsbG8gZGVsbGEgcmljaGllc3RhIChib29raW5nIGRhbCBjYXRhbG9nbykKICAgIGlmIG5vdCBwZXJjb3JzbzoKICAgICAgICBwZXJjb3JzbyA9IChnZXRhdHRyKHNlbGYsICdfcmVxX3BlcmMnLCB7fSkgb3Ige30pLmdldChpZF9yZW1vdG8sICcnKQoKICAgIHNlbGYuX2luc19pbl9jb3JzbyA9IFRydWUKCiAgICBkZWYgX3NibG9jY2EoKToKICAgICAgICBzZWxmLl9pbnNfaW5fY29yc28gPSBGYWxzZQoKICAgIGRlZiBfdWkoZm4pOgogICAgICAgIHRyeToKICAgICAgICAgICAgaWYgc2VsZi5maW5lc3RyYSBhbmQgc2VsZi5maW5lc3RyYS53aW5mb19leGlzdHMoKToKICAgICAgICAgICAgICAgIHNlbGYuZmluZXN0cmEuYWZ0ZXIoMCwgZm4pCiAgICAgICAgICAgICAgICByZXR1cm4KICAgICAgICBleGNlcHQgRXhjZXB0aW9uOgogICAgICAgICAgICBwYXNzCiAgICAgICAgX3NibG9jY2EoKQoKICAgIGRlZiBfcGFzc28xX3RpdG9sbygpOgogICAgICAgICMgTElOSyBZb3VUdWJlOiBpbiBzY2FsZXR0YSB2YSBBUlRJU1RBL0JSQU5PIChldGljaGV0dGEpLCBsJ1VSTCDDqCBpbCBwZXJjb3Jzby4KICAgICAgICB0cnk6CiAgICAgICAgICAgIGlmIF9pc19saW5rKHRpdG9sb19yYXcpIG9yIF9pc19saW5rKHBlcmNvcnNvKToKICAgICAgICAgICAgICAgIHVybCA9IHBlcmNvcnNvIGlmIF9pc19saW5rKHBlcmNvcnNvKSBlbHNlIF9lc3RyYWlfdXJsKHRpdG9sb19yYXcpCiAgICAgICAgICAgICAgICBsYWJlbCA9ICcnIGlmIF9pc19saW5rKHRpdG9sb19yYXcpIGVsc2UgdGl0b2xvX3JhdwogICAgICAgICAgICAgICAgaWYgbm90IGxhYmVsOgogICAgICAgICAgICAgICAgICAgIGxhYmVsID0gX3RpdG9sb195b3V0dWJlKHVybCkgICAjIGxpbmsgIm51ZG8iOiByaXNvbHZvIGlsIHRpdG9sbyBjb21lIGlsIGNhbXBvIGJyYW5vCiAgICAgICAgICAgICAgICB0aXRvbG8sIHBlcmMgPSAobGFiZWwgaWYgbGFiZWwgZWxzZSB1cmwpLCB1cmwKICAgICAgICAgICAgZWxzZToKICAgICAgICAgICAgICAgIHRpdG9sbywgcGVyYyA9IHRpdG9sb19yYXcudXBwZXIoKSwgcGVyY29yc28KICAgICAgICBleGNlcHQgRXhjZXB0aW9uOgogICAgICAgICAgICB0aXRvbG8sIHBlcmMgPSB0aXRvbG9fcmF3LnVwcGVyKCksIHBlcmNvcnNvCiAgICAgICAgX3VpKGxhbWJkYTogX3Bhc3NvMl9zY2FsZXR0YSh0aXRvbG8sIHBlcmMpKQoKICAgIGRlZiBfcGFzc28yX3NjYWxldHRhKHRpdG9sbywgcGVyYyk6CiAgICAgICAgcHJpbnQoZiLwn5OlIEluc2VyaW1lbnRvIHJlbW90bzoge2NhbnRhbnRlfSAtIHt0aXRvbG99IC0gVG9uOnt0b25hbGl0YX0gLSBQYXRoOntwZXJjfSIpCiAgICAgICAgdHJ5OgogICAgICAgICAgICBpZiBzZWxmLmxpYnJlcmlhOgogICAgICAgICAgICAgICAgc2VsZi5saWJyZXJpYS5jcmVhX3JpZ2EoY2FudGFudGUsIHRpdG9sbywgdG9uYWxpdGEsIHBlcmMpCiAgICAgICAgICAgICAgICBzZWxmLmxpYnJlcmlhLnNhbHZhX3JpZ2hlKCkKICAgICAgICAgICAgICAgIHByaW50KGYi4pyFIFJpZ2EgY3JlYXRhIGluIGxpYnJlcmlhIikKICAgICAgICAgICAgZWxzZToKICAgICAgICAgICAgICAgIHByaW50KGYi4p2MIEVSUk9SRTogbGlicmVyaWEgbm9uIGRpc3BvbmliaWxlIikKICAgICAgICAgICAgICAgIF9zYmxvY2NhKCkKICAgICAgICAgICAgICAgIHNlbGYuX21zZ19lcnJvcigiRXJyb3JlIiwgIkxpYnJlcmlhIG5vbiBkaXNwb25pYmlsZSEiKQogICAgICAgICAgICAgICAgcmV0dXJuCiAgICAgICAgZXhjZXB0IEV4Y2VwdGlvbiBhcyBlOgogICAgICAgICAgICBfc2Jsb2NjYSgpCiAgICAgICAgICAgIHByaW50KGYi4p2MIEVSUk9SRSBJTlNFUklNRU5UTzoge2V9IikKICAgICAgICAgICAgc2VsZi5fbXNnX2Vycm9yKCJFcnJvcmUiLCBmIkltcG9zc2liaWxlIGluc2VyaXJlOiB7ZX0iKQogICAgICAgICAgICByZXR1cm4KICAgICAgICB0aHJlYWRpbmcuVGhyZWFkKHRhcmdldD1fcGFzc28zX3JldGUsIGFyZ3M9KHRpdG9sbywgcGVyYyksIGRhZW1vbj1UcnVlLAogICAgICAgICAgICAgICAgICAgICAgICAgbmFtZT0nUmljaGllc3RhSW5zZXJpdGEnKS5zdGFydCgpCgogICAgZGVmIF9wYXNzbzNfcmV0ZSh0aXRvbG8sIHBlcmMpOgogICAgICAgIGVycm9yZSA9IE5vbmUKICAgICAgICB0cnk6CiAgICAgICAgICAgIGZyb20gLnJlcXVlc3RzX2FwaV9jbGllbnQgaW1wb3J0IGFwaV9jYWxsCiAgICAgICAgICAgIHJlc3AgPSBhcGlfY2FsbCgnbWFya19pbnNlcnRlZCcsIGlkcz1baWRfcmVtb3RvXSkKICAgICAgICAgICAgaWYgbm90IChpc2luc3RhbmNlKHJlc3AsIGRpY3QpIGFuZCByZXNwLmdldCgnb2snKSk6CiAgICAgICAgICAgICAgICByYWlzZSBFeGNlcHRpb24oKHJlc3Agb3Ige30pLmdldCgnZXJyb3InLCAncmV0ZScpIGlmIGlzaW5zdGFuY2UocmVzcCwgZGljdCkgZWxzZSAncmV0ZScpCiAgICAgICAgICAgICMgU2FsdmEgbGEgQkFTRSBzY2VsdGEgZGFsbCdhbmltYXRvcmUgbmVsbGEgcGxheWxpc3QgKHN0b3JpY286IGJyYW5vIGRlbAogICAgICAgICAgICAjIGNhbnRhbnRlICsgYmFzZSBhc3NvY2lhdGEgZGEgbWUpLCBwZXIgcG90ZXJsYSByaWNoaWFtYXJlIGNvbCBib3R0b25lIFBsYXlsaXN0LgogICAgICAgICAgICB0cnk6CiAgICAgICAgICAgICAgICBpZiBjb2RpY2VfZGV2OgogICAgICAgICAgICAgICAgICAgIGFwaV9jYWxsKCdzZXRfYmFzZScsIGNvZGljZT1jb2RpY2VfZGV2LCBicmFubz1icmFub19yaWNoaWVzdG8sCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgYmFzZV90aXRvbG89dGl0b2xvLCBiYXNlX3BlcmNvcnNvPXBlcmMsIGJhc2VfdG9uYWxpdGE9dG9uYWxpdGEpCiAgICAgICAgICAgIGV4Y2VwdCBFeGNlcHRpb24gYXMgX2U6CiAgICAgICAgICAgICAgICBwcmludChmIltwbGF5bGlzdCBzZXRfYmFzZV0ge19lfSIpCiAgICAgICAgZXhjZXB0IEV4Y2VwdGlvbiBhcyBlOgogICAgICAgICAgICBlcnJvcmUgPSBlCiAgICAgICAgX3VpKGxhbWJkYTogX3Bhc3NvNF9maW5lKGVycm9yZSkpCgogICAgZGVmIF9wYXNzbzRfZmluZShlcnJvcmUpOgogICAgICAgIF9zYmxvY2NhKCkKICAgICAgICBpZiBlcnJvcmUgaXMgbm90IE5vbmU6CiAgICAgICAgICAgIHByaW50KGYi4p2MIEVSUk9SRSBJTlNFUklNRU5UTzoge2Vycm9yZX0iKQogICAgICAgICAgICBzZWxmLl9tc2dfZXJyb3IoIkVycm9yZSIsIGYiSW1wb3NzaWJpbGUgaW5zZXJpcmU6IHtlcnJvcmV9IikKICAgICAgICAgICAgcmV0dXJuCiAgICAgICAgdHJ5OgogICAgICAgICAgICBpZiB0cmVlX3RvcC5leGlzdHMocmlnYV90b3ApOgogICAgICAgICAgICAgICAgdHJlZV90b3AuZGVsZXRlKHJpZ2FfdG9wKQogICAgICAgICAgICB0cmVlX2JvdHRvbS5kZWxldGUoKnRyZWVfYm90dG9tLmdldF9jaGlsZHJlbigpKQogICAgICAgICAgICBsYWJlbF90b3AuY29uZmlnKHRleHQ9ZiLwn5OLIFJJQ0hJRVNURSBJTiBBUlJJVk8gKHtsZW4odHJlZV90b3AuZ2V0X2NoaWxkcmVuKCkpfSkiKQogICAgICAgICAgICBsYWJlbF9ib3R0b20uY29uZmlnKHRleHQ9IuKchSBJTlNFUklUTyBJTiBDT0RBIikKICAgICAgICBleGNlcHQgRXhjZXB0aW9uOgogICAgICAgICAgICBwYXNzCiAgICAgICAgc2VsZi5fbXNnX2luZm8oIuKchSBTdWNjZXNzbyIsICJCcmFubyBpbnNlcml0byBuZWxsYSBjb2RhISIpCgogICAgdGhyZWFkaW5nLlRocmVhZCh0YXJnZXQ9X3Bhc3NvMV90aXRvbG8sIGRhZW1vbj1UcnVlLCBuYW1lPSdSaWNoaWVzdGFUaXRvbG8nKS5zdGFydCgpCg=="
_SRC_REC = "ZGVmIF9zdG9wX3JlY29yZGluZ19hc2lvKHNlbGYpOgogICAgIiIiRmVybWEgbGEgcmVnaXN0cmF6aW9uZSBtdWx0aXRyYWNjaWEgQVNJTyBlIHNhbHZhIGkgZmlsZS4KCiAgICBbMjQtMTEtMjAyNl0gTG8gc3RvcCAoYXR0ZXNhIGRlbGxvIHNjcml0dG9yZSwgcHVsaXppYSBkZWkgZmlsZSBtdXRpLCBub3JtYWxpenphemlvbmUKICAgIGRpIG9nbmkgdHJhY2NpYSkgZG9wbyBvcmUgZGkgbXVsdGl0cmFjY2lhIGR1cmEgbWludXRpOiBzaSBmYSBpbiBzb3R0b2ZvbmRvLCBsYSBmaW5lc3RyYQogICAgcmVzdGEgbGliZXJhLiBTdGVzc2EgbG9naWNhIGRpIHByaW1hOyBSRUMgcmVzdGEgc3BlbnRvIGZpbmNoZScgaWwgc2FsdmF0YWdnaW8gZmluaXNjZS4KICAgICIiIgogICAgc2VsZi5pc19yZWNvcmRpbmcgPSBGYWxzZQogICAgc2VsZi5fdXNpbmdfYXNpbyA9IEZhbHNlCiAgICByZWMgPSBzZWxmLl9hc2lvX3JlYwoKICAgIGRlZiBfZmluZXN0cmFfdml2YSgpOgogICAgICAgIHRyeToKICAgICAgICAgICAgcmV0dXJuIGJvb2woc2VsZi53aW5kb3cgYW5kIHNlbGYud2luZG93LndpbmZvX2V4aXN0cygpKQogICAgICAgIGV4Y2VwdCBFeGNlcHRpb246CiAgICAgICAgICAgIHJldHVybiBGYWxzZQoKICAgIGlmIF9maW5lc3RyYV92aXZhKCkgYW5kIGhhc2F0dHIoc2VsZiwgJ2J0bl9yZWMnKToKICAgICAgICB0cnk6CiAgICAgICAgICAgIHNlbGYuYnRuX3JlYy5jb25maWcodGV4dD0i4o+6IFJFQyIsIGJnPScjZGMzNTQ1Jywgc3RhdGU9J2Rpc2FibGVkJykKICAgICAgICAgICAgaWYgaGFzYXR0cihzZWxmLCAnc3RhdHVzX2xhYmVsJyk6CiAgICAgICAgICAgICAgICBzZWxmLnN0YXR1c19sYWJlbC5jb25maWcodGV4dD1fKCLwn5K+IFNhbHZhdGFnZ2lvIGluIGNvcnNvLi4uIiksIGZnPScjZmZjMTA3JykKICAgICAgICBleGNlcHQgRXhjZXB0aW9uOgogICAgICAgICAgICBwYXNzCgogICAgZGVmIF9maW5lKHBhdGhzKToKICAgICAgICBzZWxmLl9hc2lvX3JlYyA9IE5vbmUKICAgICAgICBzZWxmLl9sYXN0X3NhdmVkX3BhdGhzID0gcGF0aHMKICAgICAgICBpZiBwYXRoczoKICAgICAgICAgICAgc2VsZi5fbGFzdF9zYXZlZF9wYXRoID0gcGF0aHNbMF0KICAgICAgICBpZiBfZmluZXN0cmFfdml2YSgpIGFuZCBoYXNhdHRyKHNlbGYsICdidG5fcmVjJyk6CiAgICAgICAgICAgIHNlbGYuYnRuX3JlYy5jb25maWcodGV4dD0i4o+6IFJFQyIsIGJnPScjZGMzNTQ1Jywgc3RhdGU9J25vcm1hbCcpCiAgICAgICAgICAgIGlmIGhhc2F0dHIoc2VsZiwgJ3N0YXR1c19sYWJlbCcpOgogICAgICAgICAgICAgICAgbmFtZXMgPSAiLCAiLmpvaW4ob3MucGF0aC5iYXNlbmFtZShwKSBmb3IgcCBpbiBwYXRocykgaWYgcGF0aHMgZWxzZSAi4oCUIgogICAgICAgICAgICAgICAgc2VsZi5zdGF0dXNfbGFiZWwuY29uZmlnKHRleHQ9Xygi4pyFIFNhbHZhdGU6IHtufSIpLmZvcm1hdChuPW5hbWVzKSwgZmc9JyMwMGZmMDAnKQoKICAgIGRlZiBfc2FsdmEoKToKICAgICAgICBwYXRocyA9IFtdCiAgICAgICAgdHJ5OgogICAgICAgICAgICBpZiByZWM6CiAgICAgICAgICAgICAgICBwYXRocyA9IHJlYy5zdG9wKCkKICAgICAgICBleGNlcHQgRXhjZXB0aW9uIGFzIGU6CiAgICAgICAgICAgIHByaW50KGYi4p2MIFN0b3AgcmVnaXN0cmF6aW9uZSBBU0lPOiB7ZX0iKQogICAgICAgIHRyeToKICAgICAgICAgICAgdGtfcm9vdCA9IHNlbGYud2luZG93IGlmIF9maW5lc3RyYV92aXZhKCkgZWxzZSBzZWxmLnBhcmVudAogICAgICAgICAgICB0a19yb290LmFmdGVyKDAsIGxhbWJkYTogX2ZpbmUocGF0aHMpKQogICAgICAgIGV4Y2VwdCBFeGNlcHRpb246CiAgICAgICAgICAgIF9maW5lKHBhdGhzKQoKICAgIHRocmVhZGluZy5UaHJlYWQodGFyZ2V0PV9zYWx2YSwgZGFlbW9uPVRydWUsIG5hbWU9J1N0b3BSZWNBU0lPJykuc3RhcnQoKQo="
_SRC_DAVANTI = "IyAtKi0gY29kaW5nOiB1dGYtOCAtKi0KIiIiTGUgZmluZXN0cmUgZGkgbWVzc2FnZ2lvIChtZXNzYWdlYm94LCBzY2VnbGkgZmlsZS9jYXJ0ZWxsYSkgc2VtcHJlIERBVkFOVEkuCgpbMjQtMTEtMjAyNl0gRGFpIHJlZ2lzdHJpIGRlbGxlIHNlcmF0ZTogdW4gbWVzc2FnZ2lvIGNoZSBhc3BldHRhIHVuIGNsaWMgbWEgcmVzdGEgZGlldHJvCmlsIG1vbml0b3IgcHViYmxpY28gKHNlbXByZSBpbiBwcmltbyBwaWFubykgZmEgc2VtYnJhcmUgS2FyYURvbSBibG9jY2F0by4gUXVpIG5vbiBjYW1iaWEKbmllbnRlIGRlbCBtZXNzYWdnaW8gKHN0ZXNzbyB0ZXN0bywgc3Rlc3NpIGJvdHRvbmksIHN0ZXNzYSBmaW5lc3RyYSBtYWRyZSwgc3Rlc3NhIHJpc3Bvc3RhKToKYXBwZW5hIGNvbXBhcmUgbG8gc2kgcG9ydGEgaW4gcHJpbW8gcGlhbm8uIFNvbG8gV2luZG93cy4KIiIiCmltcG9ydCBvcwppbXBvcnQgc3lzCmltcG9ydCB0aHJlYWRpbmcKaW1wb3J0IHRpbWUKCl9WRVIgPSAxCgoKZGVmIF9wb3J0YV9kYXZhbnRpKHRpZCwgcHJpbWEsIGR1cmF0YT0zLjApOgogICAgdHJ5OgogICAgICAgIGltcG9ydCBjdHlwZXMKICAgICAgICBmcm9tIGN0eXBlcyBpbXBvcnQgd2ludHlwZXMKICAgICAgICB1ID0gY3R5cGVzLldpbkRMTCgndXNlcjMyJywgdXNlX2xhc3RfZXJyb3I9VHJ1ZSkKICAgICAgICB1LlNldFdpbmRvd1Bvcy5hcmd0eXBlcyA9IFt3aW50eXBlcy5IV05ELCB3aW50eXBlcy5IV05ELCBjdHlwZXMuY19pbnQsIGN0eXBlcy5jX2ludCwKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBjdHlwZXMuY19pbnQsIGN0eXBlcy5jX2ludCwgY3R5cGVzLmNfdWludF0KICAgICAgICBQUk9DID0gY3R5cGVzLldJTkZVTkNUWVBFKHdpbnR5cGVzLkJPT0wsIHdpbnR5cGVzLkhXTkQsIHdpbnR5cGVzLkxQQVJBTSkKICAgICAgICBmaW5lID0gdGltZS50aW1lKCkgKyBkdXJhdGEKICAgICAgICB3aGlsZSB0aW1lLnRpbWUoKSA8IGZpbmU6CiAgICAgICAgICAgIHRyb3ZhdGUgPSBbXQoKICAgICAgICAgICAgZGVmIGNiKGgsIF9sKToKICAgICAgICAgICAgICAgIGlmIHUuSXNXaW5kb3dWaXNpYmxlKGgpOgogICAgICAgICAgICAgICAgICAgIGMgPSBjdHlwZXMuY3JlYXRlX3VuaWNvZGVfYnVmZmVyKDY0KQogICAgICAgICAgICAgICAgICAgIHUuR2V0Q2xhc3NOYW1lVyhoLCBjLCA2NCkKICAgICAgICAgICAgICAgICAgICBpZiBjLnZhbHVlID09ICcjMzI3NzAnOgogICAgICAgICAgICAgICAgICAgICAgICB0cm92YXRlLmFwcGVuZChoKQogICAgICAgICAgICAgICAgcmV0dXJuIFRydWUKICAgICAgICAgICAgdS5FbnVtVGhyZWFkV2luZG93cyh0aWQsIFBST0MoY2IpLCAwKQogICAgICAgICAgICBudW92ZSA9IFtoIGZvciBoIGluIHRyb3ZhdGUgaWYgaCBub3QgaW4gcHJpbWFdCiAgICAgICAgICAgIGlmIG51b3ZlOgogICAgICAgICAgICAgICAgZm9yIGggaW4gbnVvdmU6CiAgICAgICAgICAgICAgICAgICAgIyBIV05EX1RPUE1PU1QsIHNlbnphIHNwb3N0YXJlIG5lJyByaWRpbWVuc2lvbmFyZSAoTk9TSVpFfE5PTU9WRXxTSE9XV0lORE9XKQogICAgICAgICAgICAgICAgICAgIHUuU2V0V2luZG93UG9zKGgsIHdpbnR5cGVzLkhXTkQoLTEpLCAwLCAwLCAwLCAwLCAweDAwMDEgfCAweDAwMDIgfCAweDAwNDApCiAgICAgICAgICAgICAgICAgICAgdS5TZXRGb3JlZ3JvdW5kV2luZG93KGgpCiAgICAgICAgICAgICAgICByZXR1cm4KICAgICAgICAgICAgdGltZS5zbGVlcCgwLjA1KQogICAgZXhjZXB0IEV4Y2VwdGlvbjoKICAgICAgICBwYXNzCgoKZGVmIF9kaWFsb2doaV9vcmEodGlkKToKICAgIHRyeToKICAgICAgICBpbXBvcnQgY3R5cGVzCiAgICAgICAgZnJvbSBjdHlwZXMgaW1wb3J0IHdpbnR5cGVzCiAgICAgICAgdSA9IGN0eXBlcy5XaW5ETEwoJ3VzZXIzMicsIHVzZV9sYXN0X2Vycm9yPVRydWUpCiAgICAgICAgUFJPQyA9IGN0eXBlcy5XSU5GVU5DVFlQRSh3aW50eXBlcy5CT09MLCB3aW50eXBlcy5IV05ELCB3aW50eXBlcy5MUEFSQU0pCiAgICAgICAgb3V0ID0gc2V0KCkKCiAgICAgICAgZGVmIGNiKGgsIF9sKToKICAgICAgICAgICAgYyA9IGN0eXBlcy5jcmVhdGVfdW5pY29kZV9idWZmZXIoNjQpCiAgICAgICAgICAgIHUuR2V0Q2xhc3NOYW1lVyhoLCBjLCA2NCkKICAgICAgICAgICAgaWYgYy52YWx1ZSA9PSAnIzMyNzcwJzoKICAgICAgICAgICAgICAgIG91dC5hZGQoaCkKICAgICAgICAgICAgcmV0dXJuIFRydWUKICAgICAgICB1LkVudW1UaHJlYWRXaW5kb3dzKHRpZCwgUFJPQyhjYiksIDApCiAgICAgICAgcmV0dXJuIG91dAogICAgZXhjZXB0IEV4Y2VwdGlvbjoKICAgICAgICByZXR1cm4gc2V0KCkKCgpkZWYgaW5zdGFsbGEoKToKICAgIGlmIG5vdCBzeXMucGxhdGZvcm0uc3RhcnRzd2l0aCgnd2luJyk6CiAgICAgICAgcmV0dXJuIEZhbHNlCiAgICBpbXBvcnQgdGtpbnRlci5jb21tb25kaWFsb2cgYXMgY2QKICAgIEQgPSBjZC5EaWFsb2cKICAgIGlmIGdldGF0dHIoRCwgJ19kYXZhbnRpX3ZlcicsIE5vbmUpID09IF9WRVI6CiAgICAgICAgcmV0dXJuIFRydWUKICAgIG8gPSBnZXRhdHRyKEQsICdfZGF2YW50aV9vX3Nob3cnLCBOb25lKSBvciBELnNob3cKICAgIEQuX2RhdmFudGlfb19zaG93ID0gbwoKICAgIGRlZiBzaG93KHNlbGYsICoqb3B0aW9ucyk6CiAgICAgICAgdHJ5OgogICAgICAgICAgICBpbXBvcnQgY3R5cGVzCiAgICAgICAgICAgIHRpZCA9IGN0eXBlcy5XaW5ETEwoJ2tlcm5lbDMyJykuR2V0Q3VycmVudFRocmVhZElkKCkKICAgICAgICAgICAgcHJpbWEgPSBfZGlhbG9naGlfb3JhKHRpZCkKICAgICAgICAgICAgdGhyZWFkaW5nLlRocmVhZCh0YXJnZXQ9X3BvcnRhX2RhdmFudGksIGFyZ3M9KHRpZCwgcHJpbWEpLCBkYWVtb249VHJ1ZSwKICAgICAgICAgICAgICAgICAgICAgICAgICAgICBuYW1lPSdNZXNzYWdnaW9EYXZhbnRpJykuc3RhcnQoKQogICAgICAgIGV4Y2VwdCBFeGNlcHRpb246CiAgICAgICAgICAgIHBhc3MKICAgICAgICByZXR1cm4gbyhzZWxmLCAqKm9wdGlvbnMpCiAgICBELnNob3cgPSBzaG93CiAgICBELl9kYXZhbnRpX3ZlciA9IF9WRVIKICAgIHJldHVybiBUcnVlCg=="
_SRC_LOGO = "ZGVmIF9iZ19kcmF3X2lkbGUoc2VsZik6CiAgICBpZiBub3Qgc2VsZi5fYmdfYWN0aXZlOgogICAgICAgIHByaW50KGYi8J+WvCBbYmc6e3NlbGYubW9uaXRvcl90eXBlfV0gaWRsZSBTQUxUQVRPIChiZ19hY3RpdmU9RmFsc2UpIikKICAgICAgICByZXR1cm4KICAgIHcsIGggPSBzZWxmLl9iZ19jYW52YXNfd2goKQogICAgc2VsZi5fYmdfcmVuZGVyX2ltYWdlKHcsIGgpCiAgICBzZWxmLl9iZ19yYWlzZV9jYW52YXMoKQogICAgYyA9IHNlbGYuYmFja2dyb3VuZF9jYW52YXMKICAgIGMuZGVsZXRlKCdiZ3RleHQnKTsgYy5kZWxldGUoJ2JnbG9nbycpCiAgICBpZiBzZWxmLl9iZ19sb2dvX3NyYyBpcyBub3QgTm9uZToKICAgICAgICB0cnk6CiAgICAgICAgICAgIGZyb20gUElMIGltcG9ydCBJbWFnZVRrCiAgICAgICAgICAgICMgU1RFU1NBIG1pc3VyYSBkZWwgbG9nbyBncmFuZGUgb3JpZ2luYWxlIChsb2dvX2xhYmVsKTogbWF4X3dpZHRoID0gUyg2MDApCiAgICAgICAgICAgIGx3ID0gbWluKFMoNjAwKSwgc2VsZi5fYmdfbG9nb19zcmMud2lkdGgpCiAgICAgICAgICAgIHIgPSBsdyAvIHNlbGYuX2JnX2xvZ29fc3JjLndpZHRoCiAgICAgICAgICAgIGxoID0gbWF4KDEsIGludChzZWxmLl9iZ19sb2dvX3NyYy5oZWlnaHQgKiByKSkKICAgICAgICAgICAgIyBbMjQtMTEtMjAyNl0gaWwgbG9nbyBwcm9udG8gc2kgdGllbmU6IHByaW1hIHNpIHJpZmFjZXZhIChMQU5DWk9TICsgUGhvdG9JbWFnZSkKICAgICAgICAgICAgIyBhIG9nbmkgZmluZSBicmFuby9yZXNldCBzdWxsYSBmaW5lc3RyYSwgZmlubyBhIDEsNyBzIG5lbGxlIHNlcmF0ZS4KICAgICAgICAgICAgY2hpYXZlID0gKGlkKHNlbGYuX2JnX2xvZ29fc3JjKSwgbHcsIGxoKQogICAgICAgICAgICBpZiBnZXRhdHRyKHNlbGYsICdfYmdfbG9nb19jaGlhdmUnLCBOb25lKSAhPSBjaGlhdmUgb3Igc2VsZi5fYmdfbG9nb19waG90byBpcyBOb25lOgogICAgICAgICAgICAgICAgbGltID0gc2VsZi5fYmdfbG9nb19zcmMucmVzaXplKChtYXgoMSwgbHcpLCBsaCksIF9nZXRfcGlsKCkuUmVzYW1wbGluZy5MQU5DWk9TKQogICAgICAgICAgICAgICAgc2VsZi5fYmdfbG9nb19waG90byA9IEltYWdlVGsuUGhvdG9JbWFnZShsaW0pCiAgICAgICAgICAgICAgICBzZWxmLl9iZ19sb2dvX2NoaWF2ZSA9IGNoaWF2ZQogICAgICAgICAgICBjLmNyZWF0ZV9pbWFnZSh3IC8vIDIsIGggLy8gMiwgYW5jaG9yPSdjZW50ZXInLAogICAgICAgICAgICAgICAgICAgICAgICAgICBpbWFnZT1zZWxmLl9iZ19sb2dvX3Bob3RvLCB0YWdzPSdiZ2xvZ28nKQogICAgICAgIGV4Y2VwdCBFeGNlcHRpb246CiAgICAgICAgICAgIHBhc3MK"
_SRC_SAMP = "ZGVmIGxvYWRfZnJvbV9kYXRhYmFzZShzZWxmKToKICAgIGZyb20gLmRhdGFiYXNlIGltcG9ydCBEYXRhYmFzZQogICAgIyDinIUgUmlwcmlzdGluYSBmYWRlIG1hc3RlcgogICAgZmFkZV92YWwgPSBEYXRhYmFzZS5nZXRfY29uZmlnKCJzYW1wbGVyX2ZhZGUiLCAiMSIpCiAgICBzZWxmLmZhZGVfbWFzdGVyLnNldChmYWRlX3ZhbCA9PSAiMSIpCgogICAgIyBbMjQtMTEtMjAyNl0gaSBzdW9uaSAoTVAzIGFuY2hlIGRhIDExIE1CKSBzaSBkZWNvZGlmaWNhbm8gaW4gc290dG9mb25kbzogcHJpbWEKICAgICMgYmxvY2NhdmFubyBsJ2F2dmlvIH4zLDYgcy4gTm9taSBlIHZvbHVtaSBjb21wYWlvbm8gc3ViaXRvIGNvbWUgcHJpbWE7IHNlIHNpIHByZW1lCiAgICAjIHVuIGJhbmsgcHJpbWEgY2hlIGlsIHN1byBzdW9ubyBzaWEgcHJvbnRvLCBwbGF5X2JhbmsgbG8gY2FyaWNhIGFsIG1vbWVudG8uCiAgICBkYV9jYXJpY2FyZSA9IFtdCiAgICBmb3IgaSBpbiByYW5nZSgxMCk6CiAgICAgICAgIyBGaWxlIGF1ZGlvCiAgICAgICAgZmlsZV9wYXRoID0gRGF0YWJhc2UuZ2V0X2NvbmZpZyhmInNhbXBsZXJfYmFua197aSsxfSIsICIiKQogICAgICAgIGlmIGZpbGVfcGF0aCBhbmQgb3MucGF0aC5leGlzdHMoZmlsZV9wYXRoKToKICAgICAgICAgICAgdHJ5OgogICAgICAgICAgICAgICAgc2VsZi5iYW5rc19kYXRhW2ldWydmaWxlX3BhdGgnXSA9IGZpbGVfcGF0aAogICAgICAgICAgICAgICAgZGFfY2FyaWNhcmUuYXBwZW5kKChpLCBmaWxlX3BhdGgpKQogICAgICAgICAgICAgICAgZmlsZW5hbWUgPSBvcy5wYXRoLmJhc2VuYW1lKGZpbGVfcGF0aCkKICAgICAgICAgICAgICAgIGRpc3BsYXkgPSBmaWxlbmFtZSBpZiBsZW4oZmlsZW5hbWUpIDw9IDE2IGVsc2UgZmlsZW5hbWVbOjEzXSArICIuLi4iCiAgICAgICAgICAgICAgICBzZWxmLmJhbmtzX2RhdGFbaV1bJ2xhYmVsJ10uY29uZmlnKHRleHQ9ZGlzcGxheSwgZmc9JyMwMGZmMDAnKQogICAgICAgICAgICAgICAgc2VsZi5iYW5rc19kYXRhW2ldWyd0b29sdGlwJ10udXBkYXRlKGZpbGVuYW1lKQogICAgICAgICAgICAgICAgc2VsZi5iYW5rc19kYXRhW2ldWydidXR0b25fdG9vbHRpcCddLnVwZGF0ZShmaWxlbmFtZSkKICAgICAgICAgICAgICAgIHNlbGYuYmFua3NfZGF0YVtpXVsndm9sdW1lX3Rvb2x0aXAnXS51cGRhdGUoZmlsZW5hbWUpCiAgICAgICAgICAgIGV4Y2VwdCBFeGNlcHRpb24gYXMgZToKICAgICAgICAgICAgICAgIHByaW50KGYiXHUyNmEwXHVmZTBmIEJhbmsge2krMX06IHtlfSIpCgogICAgICAgICMg4pyFIFJpcHJpc3RpbmEgdm9sdW1lCiAgICAgICAgc2F2ZWRfdm9sID0gRGF0YWJhc2UuZ2V0X2NvbmZpZyhmInNhbXBsZXJfdm9sX3tpKzF9IiwgIjUwIikKICAgICAgICB0cnk6CiAgICAgICAgICAgIHZvbF9pbnQgPSBpbnQoc2F2ZWRfdm9sKQogICAgICAgICAgICBzZWxmLmJhbmtzX2RhdGFbaV1bJ3ZvbHVtZV9zbGlkZXInXS5zZXQodm9sX2ludCkKICAgICAgICAgICAgc2VsZi5iYW5rc19kYXRhW2ldWydjdXJyZW50X3ZvbHVtZSddID0gdm9sX2ludCAvIDEwMC4wCiAgICAgICAgICAgIHNlbGYuYmFua3NfZGF0YVtpXVsndm9sX251bSddLmNvbmZpZyh0ZXh0PXN0cih2b2xfaW50KSkKICAgICAgICBleGNlcHQ6CiAgICAgICAgICAgIHBhc3MKCiAgICBkZWYgX2NhcmljYShlbGVuY289ZGFfY2FyaWNhcmUpOgogICAgICAgIGZvciBpLCBmcCBpbiBlbGVuY286CiAgICAgICAgICAgIHRyeToKICAgICAgICAgICAgICAgIGlmIHNlbGYuYmFua3NfZGF0YVtpXVsnc291bmQnXSBpcyBOb25lIGFuZCBzZWxmLmJhbmtzX2RhdGFbaV1bJ2ZpbGVfcGF0aCddID09IGZwOgogICAgICAgICAgICAgICAgICAgIHNuZCA9IHB5Z2FtZS5taXhlci5Tb3VuZChmcCkKICAgICAgICAgICAgICAgICAgICBpZiBzZWxmLmJhbmtzX2RhdGFbaV1bJ2ZpbGVfcGF0aCddID09IGZwIGFuZCBzZWxmLmJhbmtzX2RhdGFbaV1bJ3NvdW5kJ10gaXMgTm9uZToKICAgICAgICAgICAgICAgICAgICAgICAgc2VsZi5iYW5rc19kYXRhW2ldWydzb3VuZCddID0gc25kCiAgICAgICAgICAgIGV4Y2VwdCBFeGNlcHRpb24gYXMgZToKICAgICAgICAgICAgICAgIHByaW50KGYi4pqg77iPIEJhbmsge2krMX06IHtlfSIpCiAgICBpZiBkYV9jYXJpY2FyZToKICAgICAgICB0aHJlYWRpbmcuVGhyZWFkKHRhcmdldD1fY2FyaWNhLCBkYWVtb249VHJ1ZSwgbmFtZT0nU2FtcGxlclN1b25pJykuc3RhcnQoKQoKZGVmIHBsYXlfYmFuayhzZWxmLCBpZHgpOgogICAgYmFuayA9IHNlbGYuYmFua3NfZGF0YVtpZHhdCiAgICBpZiBub3QgYmFua1snc291bmQnXSBhbmQgYmFuay5nZXQoJ2ZpbGVfcGF0aCcpIGFuZCBvcy5wYXRoLmV4aXN0cyhiYW5rWydmaWxlX3BhdGgnXSk6CiAgICAgICAgdHJ5OgogICAgICAgICAgICBiYW5rWydzb3VuZCddID0gcHlnYW1lLm1peGVyLlNvdW5kKGJhbmtbJ2ZpbGVfcGF0aCddKSAgICMgbm9uIGFuY29yYSBwcm9udG86IHN1Yml0bwogICAgICAgIGV4Y2VwdCBFeGNlcHRpb24gYXMgZToKICAgICAgICAgICAgcHJpbnQoZiLimqDvuI8gQmFuayB7aWR4KzF9OiB7ZX0iKQogICAgaWYgbm90IGJhbmtbJ3NvdW5kJ106CiAgICAgICAgcmV0dXJuCiAgICB0cnk6CiAgICAgICAgZm9yIGkgaW4gcmFuZ2UoMTApOgogICAgICAgICAgICBpZiBpID09IGlkeDoKICAgICAgICAgICAgICAgIGNvbnRpbnVlCiAgICAgICAgICAgIG90aGVyID0gc2VsZi5iYW5rc19kYXRhW2ldCiAgICAgICAgICAgIGlmIG90aGVyWydjaGFubmVsJ10uZ2V0X2J1c3koKToKICAgICAgICAgICAgICAgIGlmIHNlbGYuZmFkZV9tYXN0ZXIuZ2V0KCk6CiAgICAgICAgICAgICAgICAgICAgb3RoZXJbJ2NoYW5uZWwnXS5mYWRlb3V0KDYwMCkKICAgICAgICAgICAgICAgIGVsc2U6CiAgICAgICAgICAgICAgICAgICAgb3RoZXJbJ2NoYW5uZWwnXS5zdG9wKCkKICAgICAgICBiYW5rWydjaGFubmVsJ10uc2V0X3ZvbHVtZShiYW5rWydjdXJyZW50X3ZvbHVtZSddKQogICAgICAgIGJhbmtbJ2NoYW5uZWwnXS5wbGF5KGJhbmtbJ3NvdW5kJ10pCiAgICBleGNlcHQgRXhjZXB0aW9uIGFzIGU6CiAgICAgICAgcHJpbnQoZiJFcnJvcmUgQmFuayB7aWR4KzF9OiB7ZX0iKQo="
_SRC_LIC = "R1JBWklBX09GRkxJTkVfR0lPUk5JID0gNwoKCmRlZiBfZ3JhemlhX29mZmxpbmUobW90aXZvKToKICAgICIiIlsyNC0xMS0yMDI2XSBQcmltYTogc2VuemEgSW50ZXJuZXQgdW4gZmlsZSBsaWNlbnphIE5PTiBmaXJtYXRvLCBvIHVuYSBsaWNlbnphIGNvcGlhdGEgc3UKICAgIHVuIGFsdHJvIFBDLCB2YWxldmFubyBQRVIgU0VNUFJFIChiYXN0YXZhIGJsb2NjYXJlIGthcmFkb20uaXQpLiBPcmEgbGEgZ3JhemlhIHNlbnphIHJldGUKICAgIGR1cmEgR1JBWklBX09GRkxJTkVfR0lPUk5JIGRhbCBwcmltbyBhdnZpbyBpbiBjdWkgc2VydmU7IGFwcGVuYSBjJ2UnIHJldGUgbGEgbGljZW56YSBzaQogICAgZmlybWEgLyBtaWdyYSBlIGxhIGdyYXppYSBub24gc2VydmUgcGl1Jy4gSWwgZ2lvcm5vIGQnaW5pemlvIHNpIHRpZW5lIGluIGR1ZSBwb3N0aQogICAgKHJlZ2lzdHJvIGRpIFdpbmRvd3MgZSBmaWxlIGFjY2FudG8gYWxsYSBsaWNlbnphKSBlIHZhbGUgaWwgcGl1JyB2ZWNjaGlvLiIiIgogICAgYWRlc3NvID0gdGltZS50aW1lKCkKICAgIGNoaWF2ZSA9ICdncmF6aWFfJyArIGhhc2hsaWIuc2hhMjU2KG1vdGl2by5lbmNvZGUoKSkuaGV4ZGlnZXN0KClbOjhdCiAgICBsZXR0aSA9IFtdCiAgICB0cnk6CiAgICAgICAgaW1wb3J0IHdpbnJlZwogICAgICAgIHdpdGggd2lucmVnLkNyZWF0ZUtleSh3aW5yZWcuSEtFWV9DVVJSRU5UX1VTRVIsIHInU29mdHdhcmVcS2FyYURvbScpIGFzIGs6CiAgICAgICAgICAgIHRyeToKICAgICAgICAgICAgICAgIGxldHRpLmFwcGVuZChmbG9hdCh3aW5yZWcuUXVlcnlWYWx1ZUV4KGssIGNoaWF2ZSlbMF0pKQogICAgICAgICAgICBleGNlcHQgRXhjZXB0aW9uOgogICAgICAgICAgICAgICAgcGFzcwogICAgZXhjZXB0IEV4Y2VwdGlvbjoKICAgICAgICBwYXNzCiAgICBmID0gX2dldF9iYXNlX2ludGVybmFsX3BhdGgoKSAvICgnXyVzLmRhdCcgJSBjaGlhdmUpCiAgICB0cnk6CiAgICAgICAgbGV0dGkuYXBwZW5kKGZsb2F0KGYucmVhZF90ZXh0KCkuc3RyaXAoKSkpCiAgICBleGNlcHQgRXhjZXB0aW9uOgogICAgICAgIHBhc3MKICAgIGluaXppbyA9IG1pbihbeCBmb3IgeCBpbiBsZXR0aSBpZiAwIDwgeCA8PSBhZGVzc28gKyA4NjQwMF0gb3IgW2FkZXNzb10pCiAgICB0cnk6CiAgICAgICAgaW1wb3J0IHdpbnJlZwogICAgICAgIHdpdGggd2lucmVnLkNyZWF0ZUtleSh3aW5yZWcuSEtFWV9DVVJSRU5UX1VTRVIsIHInU29mdHdhcmVcS2FyYURvbScpIGFzIGs6CiAgICAgICAgICAgIHdpbnJlZy5TZXRWYWx1ZUV4KGssIGNoaWF2ZSwgMCwgd2lucmVnLlJFR19TWiwgcmVwcihpbml6aW8pKQogICAgZXhjZXB0IEV4Y2VwdGlvbjoKICAgICAgICBwYXNzCiAgICB0cnk6CiAgICAgICAgZi53cml0ZV90ZXh0KHJlcHIoaW5pemlvKSkKICAgIGV4Y2VwdCBFeGNlcHRpb246CiAgICAgICAgcGFzcwogICAgZ2lvcm5pID0gKGFkZXNzbyAtIGluaXppbykgLyA4NjQwMC4wCiAgICBpZiBnaW9ybmkgPiBHUkFaSUFfT0ZGTElORV9HSU9STkk6CiAgICAgICAgcHJpbnQoIkdyYXppYSBzZW56YSBJbnRlcm5ldCBmaW5pdGEgKCVzLCAlLjBmIGdpb3JuaSk6IHNlcnZlIGxhIHJldGUgdW5hIHZvbHRhIiAlIChtb3Rpdm8sIGdpb3JuaSkpCiAgICAgICAgcmV0dXJuIEZhbHNlCiAgICBwcmludCgiR3JhemlhIHNlbnphIEludGVybmV0ICglcyk6IGdpb3JubyAlLjFmIGRpICVkIiAlIChtb3Rpdm8sIGdpb3JuaSwgR1JBWklBX09GRkxJTkVfR0lPUk5JKSkKICAgIHJldHVybiBUcnVlCgoK"
_SRC_REC_LIC = "IyAtKi0gY29kaW5nOiB1dGYtOCAtKi0KIiIiU1RBUlQvU1RPUCBkZWxsYSByZWdpc3RyYXppb25lIGRlbGxhIGRpcmV0dGEgKHJlY19jbWQucGhwKSBhdXRvcml6emF0aSBjb24gbGEgTElDRU5aQS4KClsyNC0xMS0yMDI2XSBQcmltYSBvZ25pIGNvbWFuZG8gcG9ydGF2YSB1bmEgY2hpYXZlIGZpc3NhIHNjcml0dGEgbmVsIHByb2dyYW1tYSAoY2hpdW5xdWUgbGEgbGVnZ2V2YQpkYWxsJ2V4ZSBwb3RldmEgYXZ2aWFyZSBvIGZlcm1hcmUgbGUgcmVnaXN0cmF6aW9uaSkuIE9yYSwgcXVhbmRvIHVuYSByaWNoaWVzdGEgYSByZWNfY21kLnBocApjb250aWVuZSBsYSBjaGlhdmUsIGxhIHNpIHRvZ2xpZSBlIHNpIG1hbmRhbm8gKG5lbCBjb3Jwbywgbm9uIG5lbGwnaW5kaXJpenpvKSBub21lLCBjb2dub21lLApzZXJpYWxlIGUgY2hpYXZlIGRlbGxhIGxpY2VuemE6IGlsIHNlcnZlciBjb250cm9sbGEgYW5jaGUgY2hlIGlsIGxvY2FsZSAoaWRfc29mdHdhcmUpIHNpYSBkaSBxdWVsbGEKbGljZW56YS4gVmFsZSBwZXIgaWwgY29kaWNlIGRpIEthcmFEb20gZSBwZXIgbGUgdmVyc2lvbmkgZGVudHJvIGxlIHBhdGNoICgyMDUsIDI1Mik6IHN0ZXNzbwpjb21hbmRvLCBzdGVzc2EgcmlzcG9zdGEuIFNlIGxhIGxpY2VuemEgbm9uIGMnZScsIGxhIHJpY2hpZXN0YSBwYXJ0ZSBjb20nZXJhLgoiIiIKaW1wb3J0IHVybGxpYi5wYXJzZQppbXBvcnQgdXJsbGliLnJlcXVlc3QKCl9WRVIgPSAxCgoKZGVmIF9saWNlbnphKCk6CiAgICB0cnk6CiAgICAgICAgZnJvbSBtb2R1bGkubGljZW5zaW5nIGltcG9ydCBsb2FkX2xpY2Vuc2UKICAgICAgICBzID0gbG9hZF9saWNlbnNlKCkgb3Ige30KICAgICAgICBpZiBzLmdldCgnbm9tZScpIGFuZCBzLmdldCgnY29nbm9tZScpIGFuZCBzLmdldCgnc2VyaWFsJykgYW5kIHMuZ2V0KCdsaWNlbnNlJyk6CiAgICAgICAgICAgIHJldHVybiB7J25vbWUnOiBzWydub21lJ10sICdjb2dub21lJzogc1snY29nbm9tZSddLCAnc2VyaWFsJzogc1snc2VyaWFsJ10sCiAgICAgICAgICAgICAgICAgICAgJ2xpY2Vuc2Vfa2V5Jzogc1snbGljZW5zZSddfQogICAgZXhjZXB0IEV4Y2VwdGlvbjoKICAgICAgICBwYXNzCiAgICByZXR1cm4gTm9uZQoKCmRlZiBpbnN0YWxsYSgpOgogICAgaWYgZ2V0YXR0cih1cmxsaWIucmVxdWVzdCwgJ19yZWNfbGljZW56YScsIE5vbmUpID09IF9WRVI6CiAgICAgICAgcmV0dXJuIFRydWUKICAgIG8gPSBnZXRhdHRyKHVybGxpYi5yZXF1ZXN0LCAnX3JlY19saWNlbnphX28nLCBOb25lKSBvciB1cmxsaWIucmVxdWVzdC51cmxvcGVuCiAgICB1cmxsaWIucmVxdWVzdC5fcmVjX2xpY2VuemFfbyA9IG8KCiAgICBkZWYgdXJsb3Blbih1cmwsIGRhdGE9Tm9uZSwgKmEsICoqayk6CiAgICAgICAgdHJ5OgogICAgICAgICAgICB1ID0gdXJsIGlmIGlzaW5zdGFuY2UodXJsLCBzdHIpIGVsc2UgZ2V0YXR0cih1cmwsICdmdWxsX3VybCcsICcnKQogICAgICAgICAgICBpZiBkYXRhIGlzIE5vbmUgYW5kIGlzaW5zdGFuY2UodSwgc3RyKSBhbmQgJy9yZWNfY21kLnBocD8nIGluIHUgYW5kICdrZXk9JyBpbiB1OgogICAgICAgICAgICAgICAgbGljID0gX2xpY2VuemEoKQogICAgICAgICAgICAgICAgaWYgbGljOgogICAgICAgICAgICAgICAgICAgIGJhc2UsIHEgPSB1LnNwbGl0KCc/JywgMSkKICAgICAgICAgICAgICAgICAgICBwYXIgPSBbKGFfLCBiXykgZm9yIGFfLCBiXyBpbiB1cmxsaWIucGFyc2UucGFyc2VfcXNsKHEsIGtlZXBfYmxhbmtfdmFsdWVzPVRydWUpCiAgICAgICAgICAgICAgICAgICAgICAgICAgIGlmIGFfICE9ICdrZXknXQogICAgICAgICAgICAgICAgICAgIG51b3ZvID0gYmFzZSArICc/JyArIHVybGxpYi5wYXJzZS51cmxlbmNvZGUocGFyKQogICAgICAgICAgICAgICAgICAgIGNvcnBvID0gdXJsbGliLnBhcnNlLnVybGVuY29kZShsaWMpLmVuY29kZSgndXRmLTgnKQogICAgICAgICAgICAgICAgICAgIHJlcSA9IHVybGxpYi5yZXF1ZXN0LlJlcXVlc3QobnVvdm8sIGRhdGE9Y29ycG8sIG1ldGhvZD0nUE9TVCcpCiAgICAgICAgICAgICAgICAgICAgcmV0dXJuIG8ocmVxLCBOb25lLCAqYSwgKiprKQogICAgICAgIGV4Y2VwdCBFeGNlcHRpb246CiAgICAgICAgICAgIHBhc3MKICAgICAgICByZXR1cm4gbyh1cmwsIGRhdGEsICphLCAqKmspCiAgICB1cmxsaWIucmVxdWVzdC51cmxvcGVuID0gdXJsb3BlbgogICAgdXJsbGliLnJlcXVlc3QuX3JlY19saWNlbnphID0gX1ZFUgogICAgcmV0dXJuIFRydWUK"


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_264', '1')) == '0'
    except Exception:
        return False


def _log(t):
    try:
        print('[S264] %s' % t)
    except Exception:
        pass


def _modulo(nome):
    m = sys.modules.get(nome)
    if m is None:
        import importlib
        m = importlib.import_module(nome)
    return m


def _sulla_finestra(radice, fn, *a, attesa=15.0):
    if threading.current_thread() is threading.main_thread():
        return fn(*a)
    fatto = threading.Event()
    esito = {}

    def _fai():
        try:
            esito['r'] = fn(*a)
        except Exception as e:
            esito['e'] = e
        finally:
            fatto.set()
    radice.after(0, _fai)
    fatto.wait(attesa)
    if 'e' in esito:
        raise esito['e']
    return esito.get('r')


class _Sistema:
    def __init__(self, vero, radice):
        object.__setattr__(self, '_vero', vero)
        object.__setattr__(self, '_radice', radice)

    def __getattr__(self, k):
        return getattr(self._vero, k)

    def __setattr__(self, k, v):
        setattr(self._vero, k, v)

    def load_file(self, *a):
        return _sulla_finestra(self._radice, self._vero.load_file, *a)

    def play(self, *a):
        return _sulla_finestra(self._radice, self._vero.play, *a)


def _playlist_auto():
    M = _modulo('moduli.playlist_auto')
    C = getattr(M, 'PlaylistAutoSlider', None)
    if C is None or getattr(C, '_s264', None) == _VER:
        return
    o = getattr(C, '_s264_o_loop', None) or C._playback_loop
    C._s264_o_loop = o

    def _playback_loop(self):
        if not isinstance(self.system, _Sistema):
            self.system = _Sistema(self.system, self.parent)
        return o(self)
    C._playback_loop = _playback_loop
    C._s264 = _VER
    _log('playlist auto: carica e parte dalla finestra')


def _rec_rapida():
    M = _modulo('moduli.system')
    C = M.KaraokeMonitorSystem
    if getattr(C, '_s264', None) == _VER:
        return
    o = getattr(C, '_s264_o_stopq', None) or C._stop_quick_audio_recording_if_needed
    C._s264_o_stopq = o

    def _stop_quick_audio_recording_if_needed(self, disarm=False):
        if threading.current_thread() is not threading.main_thread():
            try:
                self.master.after(0, lambda d=disarm: _stop_quick_audio_recording_if_needed(self, d))
            except Exception:
                pass
            return
        return o(self, disarm)
    C._stop_quick_audio_recording_if_needed = _stop_quick_audio_recording_if_needed
    C._s264 = _VER
    _log('fade: rec rapida fermata dalla finestra')


def _registratore():
    M = _modulo('moduli.registratore')
    C = getattr(M, 'Registratore', None)
    if C is None or getattr(C, '_s264', None) == _VER:
        return
    g = M.__dict__
    g.setdefault('threading', threading)
    sp = {}
    exec(compile(base64.b64decode(_SRC_REC).decode('utf-8'), 's264_rec', 'exec'), g, sp)
    C._stop_recording_asio = sp['_stop_recording_asio']
    C._s264 = _VER
    _log('stop multitraccia in sottofondo')


def _richieste():
    M = _modulo('moduli.richieste_remote')
    C = getattr(M, 'RichiesteRemote', None)
    if C is None or getattr(C, '_s264', None) == _VER:
        return
    g = M.__dict__
    g.setdefault('threading', threading)
    sp = {}
    exec(compile(base64.b64decode(_SRC_INS).decode('utf-8'), 's264_ins', 'exec'), g, sp)
    C.inserisci_brano = sp['inserisci_brano']
    o_pl = getattr(C, '_s264_o_pl', None) or C.apri_playlist
    C._s264_o_pl = o_pl

    def apri_playlist(self, tree_top, tree_bottom=None, label_bottom=None):
        try:
            sel = tree_top.selection()
            v = tree_top.item(sel[0], "values") if sel else ()
            codice = str(v[5]).strip() if len(v) > 5 else ''
        except Exception:
            codice = ''
        if not codice:
            return o_pl(self, tree_top, tree_bottom, label_bottom)
        api = _modulo('moduli.requests_api_client')
        vera = api.api_call

        def _scarica():
            try:
                r = vera('playlist_get', codice=codice)
            except Exception:
                r = None

            def _poi():
                def finta(azione, *a, **k):
                    if azione == 'playlist_get' and k.get('codice') == codice:
                        return r
                    return vera(azione, *a, **k)
                api.api_call = finta
                gl = 'api_call' in M.__dict__
                if gl:
                    M.api_call = finta
                try:
                    o_pl(self, tree_top, tree_bottom, label_bottom)
                finally:
                    api.api_call = vera
                    if gl:
                        M.api_call = vera
            self._after_ui(_poi)
        threading.Thread(target=_scarica, daemon=True, name='PlaylistCantante').start()
    C.apri_playlist = apri_playlist
    C._s264 = _VER
    _log('richieste: rete in sottofondo')


def _dischi():
    M = _modulo('moduli.percorsi_brani')
    if getattr(M, '_s264', None) == _VER or not hasattr(M, 'radici'):
        return
    if hasattr(M, '_radici_mem'):
        M._s264 = _VER
        return
    o = getattr(M, '_s264_o_radici', None) or M.radici
    M._s264_o_radici = o
    mem = [0.0, None]

    def radici():
        if mem[1] is not None and time.time() - mem[0] < 30.0:
            return list(mem[1])
        r = o()
        mem[0], mem[1] = time.time(), list(r)
        return r
    M.radici = radici
    M._s264 = _VER
    _log('dischi: elenco tenuto 30 s')


def _davanti():
    import types
    m = sys.modules.get('moduli.messaggi_davanti')
    if m is None:
        m = types.ModuleType('moduli.messaggi_davanti')
        exec(compile(base64.b64decode(_SRC_DAVANTI).decode('utf-8'), 's264_davanti', 'exec'), m.__dict__)
        sys.modules['moduli.messaggi_davanti'] = m
    if m.installa():
        _log('messaggi sempre davanti')


def _logo():
    M = _modulo('moduli.monitor')
    C = getattr(M, 'KaraokeMonitor', None)
    if C is None or getattr(C, '_s264', None) == _VER:
        return
    sp = {}
    exec(compile(base64.b64decode(_SRC_LOGO).decode('utf-8'), 's264_logo', 'exec'), M.__dict__, sp)
    C._bg_draw_idle = sp['_bg_draw_idle']
    C._s264 = _VER
    _log('monitor: logo pronto tenuto in memoria')


def _sampler():
    M = _modulo('moduli.sampler')
    C = getattr(M, 'SamplerFrame', None)
    if C is None or getattr(C, '_s264', None) == _VER:
        return
    g = M.__dict__
    g.setdefault('threading', threading)
    sp = {}
    exec(compile(base64.b64decode(_SRC_SAMP).decode('utf-8'), 's264_samp', 'exec'), g, sp)
    C.load_from_database = sp['load_from_database']
    C.play_bank = sp['play_bank']
    C._s264 = _VER
    _log('sampler: suoni in sottofondo')


def _attesa_patch():
    M = _modulo('moduli.updater')
    if getattr(M, '_s264', None) == _VER or not hasattr(M, 'aspetta_patch'):
        return
    o = getattr(M, '_s264_o_aspetta', None) or M.aspetta_patch
    M._s264_o_aspetta = o

    def aspetta_patch(secondi_max=8):
        return o(min(secondi_max, 3))
    M.aspetta_patch = aspetta_patch
    M._s264 = _VER
    _log('avvio: patch nuove aspettate al massimo 3 s')


def _licenza():
    L = _modulo('moduli.licensing')
    if getattr(L, '_s264', None) == _VER:
        return
    if hasattr(L, '_grazia_offline'):
        L._s264 = _VER          # il programma lo fa gia' da se'
        return
    sp = {}
    exec(compile(base64.b64decode(_SRC_LIC).decode('utf-8'), 's264_lic', 'exec'), L.__dict__, sp)
    grazia = sp['_grazia_offline']
    L._grazia_offline = grazia
    L.GRAZIA_OFFLINE_GIORNI = sp['GRAZIA_OFFLINE_GIORNI']
    o_mig = L.migrate_license_serial
    o_firma = L._license_signature_valid
    o_rem = L.verify_license_remote
    stato = {'t': 0.0, 'th': None}

    def migrate_license_serial(saved, current_serial, *a, **k):
        r = o_mig(saved, current_serial, *a, **k)
        if r is None and not grazia('seriale ' + str((saved or {}).get('serial'))):
            return False
        return r

    def _license_signature_valid(saved, *a, **k):
        r = o_firma(saved, *a, **k)
        if not r:
            stato['t'], stato['th'] = time.time(), threading.get_ident()
        return r

    def verify_license_remote(*a, **k):
        r = o_rem(*a, **k)
        subito = stato['th'] == threading.get_ident() and time.time() - stato['t'] < 30
        if r is None and subito:
            stato['th'] = None
            if not grazia('non firmata'):
                return False
        return r
    L.migrate_license_serial = migrate_license_serial
    L._license_signature_valid = _license_signature_valid
    L.verify_license_remote = verify_license_remote
    L._s264 = _VER
    _log('licenza: grazia senza rete al massimo %d giorni' % L.GRAZIA_OFFLINE_GIORNI)


def _rec_licenza():
    import types
    m = sys.modules.get('moduli.rec_licenza')
    if m is None:
        m = types.ModuleType('moduli.rec_licenza')
        exec(compile(base64.b64decode(_SRC_REC_LIC).decode('utf-8'), 's264_reclic', 'exec'), m.__dict__)
        sys.modules['moduli.rec_licenza'] = m
    if m.installa():
        _log('registrazioni della diretta: autorizzate con la licenza')


def _preleggi_preferito():
    """All'avvio la libreria apre l'ultimo preferito e la 245 ne legge l'elenco dal database NELLA
    finestra (~0,5 s). Qui lo si legge prima, in sottofondo, con le funzioni della 245: quando la
    libreria lo chiede lo trova in memoria (_ultima della 245, 60 s). Stesso elenco, stesso ordine."""
    M = _modulo('moduli.libreria')
    C = getattr(M, 'LibreriaSlider', None)
    f = getattr(C, '_leggi_cache_disco', None) if C is not None else None
    g = None
    for _ in range(12):
        if f is None:
            break
        gl = getattr(f, '__globals__', {}) or {}
        if callable(gl.get('_letta')) and callable(gl.get('_leggi')) and '_ultima' in gl:
            g = gl
            break
        dentro = [c.cell_contents for c in (getattr(f, '__closure__', None) or ())
                  if callable(getattr(c, 'cell_contents', None))]
        f = dentro[0] if dentro else None
    if g is None or getattr(C, '_s264_pref', False):
        return
    C._s264_pref = True
    try:
        from moduli.database import Database
        cartella = (Database.get_config('ultimo_preferito', '') or '').strip()
    except Exception:
        cartella = ''
    if not cartella:
        return

    pronto = {}
    o_leggi = C._leggi_cache_disco
    o_scrivi = getattr(C, '_scrivi_cache_disco', None)

    def _ch(c):
        return os.path.normcase(os.path.normpath(str(c)))

    def _leggi_cache_disco(self, c, *a, **k):
        # il risultato preparato in anticipo si consegna UNA volta (la prima richiesta all'avvio),
        # poi tutto come prima
        v = pronto.pop(_ch(c), None) if pronto else None
        if v is not None and time.time() - v[0] < 120:
            return list(v[1])
        return o_leggi(self, c, *a, **k)
    C._leggi_cache_disco = _leggi_cache_disco

    if o_scrivi is not None:
        def _scrivi_cache_disco(self, c, *a, **k):
            pronto.clear()            # elenco cambiato: niente risultati preparati prima
            return o_scrivi(self, c, *a, **k)
        C._scrivi_cache_disco = _scrivi_cache_disco

    def lavora():
        try:
            t = time.time()
            if g['_letta'](cartella):
                finto = C.__new__(C)
                r = o_leggi(finto, cartella)     # stessa catena di prima (245 + 202), in sottofondo
                if r is not None:
                    pronto[_ch(cartella)] = (time.time(), list(r))
                    _log('preferito preparato in anticipo: %d brani in %.2f s' % (len(r), time.time() - t))
        except Exception as e:
            _log('lettura anticipata: %s' % e)
    threading.Thread(target=lavora, daemon=True, name='264-preferito').start()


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
    for f in (_playlist_auto, _rec_rapida, _registratore, _richieste, _dischi, _davanti, _logo, _sampler, _attesa_patch, _licenza, _rec_licenza, _preleggi_preferito):
        try:
            f()
        except Exception as e:
            _log('%s: %s' % (f.__name__, e))
    return True


def revert():
    pass


try:
    apply()
except Exception as _e:
    print('patch 264: %s' % _e)
