#!/usr/bin/env python3
"""Retira o credito de acessibilidade da ficha tecnica visual da landing page."""
import base64
import hashlib
import io
import json
import re
from pathlib import Path
from PIL import Image

p = Path("index.html")
marker = "credit-accessibility-correction-20261218"
expected_sha = "a2e88a1d65a4091bd89f9b0a4ff86a2756ca35e58aabb07c310a85325224a7c6"
html = p.read_text("utf-8")
m = re.search(r'(<script id="page-data" type="application/json">)(.*?)(</script>)', html, re.S)
assert m, "page-data nao encontrado"
raw = m.group(2)
data = json.loads(raw)
assert set(data) == {"inicio","a-bienal","programacao","formacoes","informacoes","a-casa-movimenta","catalogo"}
assert data["catalogo"].count('class="catalog-page"') == 11, "O catalogo mudou"
old = data["informacoes"]
assert marker not in old, "Alteracao ja aplicada"
assert old.count("</svg>") == 1
b64 = re.search(r'data:image/webp;base64,([A-Za-z0-9+/=]+)', old)
assert b64 and old.count("data:image/webp;base64,") == 1
source = base64.b64decode(b64.group(1))
digest = hashlib.sha256(source).hexdigest()
assert digest == expected_sha, f"Imagem diferente da validada: {digest}"
img = Image.open(io.BytesIO(source)).convert("RGB")
assert img.size == (1920,4606)
bg = img.getpixel((20,1000))
assert min(bg) >= 245
# Suprime a linha na faixa 1158..1193; desloca linhas seguintes em 35 px.
top, next_line, end = 1158, 1193, 1615
layer = Image.new("RGB", (1920,end-top), bg)
layer.paste(img.crop((0,next_line,1920,end)), (0,0))
buffer = io.BytesIO()
layer.save(buffer,format="PNG",optimize=True)
b64layer = base64.b64encode(buffer.getvalue()).decode("ascii")
overlay = (f'<image id="{marker}" x="0" y="{top}" width="1920" '
           f'height="{end-top}" preserveAspectRatio="none" '
           f'xlink:href="data:image/png;base64,{b64layer}"/>')
new_view = old.replace("</svg>",overlay+"</svg>",1)
key = '"informacoes":'
pos = raw.index(key)+len(key)
actual, used = json.JSONDecoder().raw_decode(raw[pos:])
assert actual == old
quoted = json.dumps(new_view,ensure_ascii=True).replace("<",r"\u003c").replace(">",r"\u003e").replace("&",r"\u0026")
newraw = raw[:pos]+quoted+raw[pos+used:]
reparsed = json.loads(newraw)
assert all(reparsed[k] == data[k] for k in data if k != "informacoes")
assert marker in reparsed["informacoes"]
result = html[:m.start(2)] + newraw + html[m.end(2):]
assert result[:m.start(2)] == html[:m.start(2)]
assert result[m.start(2)+len(newraw):] == html[m.end(2):]
p.write_text(result,"utf-8")
print(f"Credito removido; outros conteudos preservados; PNG overlay: {len(buffer.getvalue())} bytes")
