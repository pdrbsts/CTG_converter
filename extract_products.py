# -*- coding: utf-8 -*-
# Extrai os produtos da tabela CTG  001\S04FD001.DAT  (formato proprietario,
# paginado).  Registo = 1128 bytes.
import csv, re

PATH = r"C:\CTGW32\001\S04FD001.DAT"
FAM  = r"C:\CTGW32\001\S04FD002.DAT"
OUT  = r"C:\CTGW32\produtos.csv"
REC_LEN = 1128
data = open(PATH, "rb").read()

def txt(b):
    s = b.decode("cp1252", "replace")
    return "".join(c for c in s if ord(c) >= 32).strip()

def bcd(b):
    """packed BCD; ultimo nibble = sinal (C/F=+, D=-)."""
    digs, sign = "", 1
    for i, by in enumerate(b):
        hi, lo = by >> 4, by & 0xF
        if hi > 9:
            return None
        digs += str(hi)
        if i == len(b) - 1:
            if lo == 0xD: sign = -1
            elif lo not in (0xC, 0xF): return None
        else:
            if lo > 9: return None
            digs += str(lo)
    return sign * int(digs)

def money(b):
    v = bcd(b)
    return "" if v is None else f"{abs(v)/10000:.2f}"

def date(b):
    v = bcd(b)
    if not v:
        return ""
    s = f"{abs(v):08d}"          # DDMMYYYY
    return f"{s[0:2]}/{s[2:4]}/{s[4:8]}"

# --- tabela de familias (S04FD002.DAT): codigo -> nome ---
famdata = open(FAM, "rb").read()
familias = {}
for m in re.finditer(rb"\x40\x37", famdata):
    o = m.start()
    fc = bcd(famdata[o+2:o+5])
    if fc is None:
        continue
    raw = famdata[o+5:o+64]
    cut = next((i for i, c in enumerate(raw) if c < 0x20), len(raw))
    fn = txt(raw[:cut])
    if fn and fc not in familias and any(ch.isalpha() for ch in fn):
        familias[fc] = fn

cand = re.compile(rb"D9\d{6,15}")
recs = {}
for m in cand.finditer(data):
    o = m.start()
    if o + REC_LEN > len(data):
        continue
    cf = data[o:o+0x11]
    if len(cf.rstrip(b" ")) > 0x11:
        continue
    digits = data[o+2:m.end()]
    if cf[2+len(digits):].strip(b" ") != b"":
        continue
    rec = data[o:o+REC_LEN]
    short = txt(rec[0x11:0x2a])
    name  = txt(rec[0x2a:0x8e])
    if not short.isdigit() or not name or not any(c.isalpha() for c in name):
        continue
    code = txt(cf)
    if code in recs:
        continue
    fcod = bcd(rec[0x8e:0x91])
    recs[code] = {
        "codigo":        code,
        "codigo_curto":  short,
        "nome":          name,
        "unidade":       txt(rec[0xda:0xe4]).upper(),
        "un_digito":     chr(rec[0xd9]) if 0x30 <= rec[0xd9] <= 0x39 else "",
        "familia_cod":   fcod,
        "familia":       familias.get(fcod, ""),
        "preco_venda":   money(rec[0x97:0x9e]),
        "custo":         money(rec[0xf1:0xf7]),
        "data_criacao":  date(rec[0x1a6:0x1ab]),
        "data_alterado": date(rec[0x158:0x15d]),
        "_off": o,
    }

rows = sorted(recs.values(), key=lambda r: r["_off"])
cols = ["codigo", "codigo_curto", "nome", "unidade", "un_digito",
        "familia_cod", "familia", "preco_venda", "custo",
        "data_criacao", "data_alterado"]

with open(OUT, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f, delimiter=";")
    w.writerow(cols)
    for r in rows:
        w.writerow([r[c] for c in cols])

print(f"{len(rows)} produtos -> {OUT}   ({len(familias)} familias)\n")
hdr = ("codigo", "nome", "un", "familia", "p.venda", "criado")
print("  {:<12}{:<34}{:<5}{:<16}{:>9}  {}".format(*hdr))
for r in rows[:18] + rows[-6:]:
    print("  {codigo:<12}{nome:<34.33}{unidade:<5}{familia:<16.15}"
          "{preco_venda:>9}  {data_criacao}".format(**r))
