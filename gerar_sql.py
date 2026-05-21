# -*- coding: utf-8 -*-
"""
Gera 'produtos.sql' com os INSERT para o Microsoft SQL Server, a partir de:
  - produtos.csv          (artigos extraidos por extract_products.py)
  - 001/S04FD002.DAT      (tabela de familias)

Estrategia: os INSERT de exemplo fornecidos sao usados como TEMPLATE.
Para cada registo copiam-se os valores por omissao do template e so se
substituem os campos para os quais temos dados reais.  Assim a contagem
de colunas/valores fica sempre garantida.
"""
import csv, os

BASE = r"C:\CTGW32"
CSV  = os.path.join(BASE, "produtos.csv")
FAM  = os.path.join(BASE, "001", "S04FD002.DAT")
OUT  = os.path.join(BASE, "produtos.sql")

# --------------------------------------------------------------------------
# TEMPLATES  (copiados textualmente dos exemplos fornecidos)
# --------------------------------------------------------------------------
FAM_COLS = ("id, codigo, descricao, frontoffice, posicaofront, posicaoprint, "
            "fundo, letra, tipo, descricao_loja")
FAM_TPL  = "0, 1, 'Familia', 1, 0, 0, 0, 16777215, 0, 'Familia'"

PROD_COLS = (
 "id, codigo, descricao, familia, subfam, unidade, iva, fornecedor, foto, "
 "precocompra, precovenda, dataultcompra, ultprecocompra, datacriacao, obs, "
 "retalho, composto, ultprecovenda, topo, cozinha, grupo, referencia, "
 "ivacompra, balanca, prodstock, qtdstock, compra, stocks, meiadose, "
 "precomeia, qtdmeia, ordemtop, ordem, ordemlocal, listseparado, codbarras, "
 "armazem, tempoprep, maxopcoes, iva2, tara, prepagamento, fundo, letra, "
 "descricaocurta, promocao, percentprom, margembruta, codigopp, revenda, "
 "precorevenda, ivarevenda, autoquebra, pvp2, pvp3, pvp4, pvp5, pvpmeia2, "
 "pvpmeia3, pvpmeia4, pvpmeia5, consumominimo, precominimo, excluirdescontos, "
 "vendersemstock, dosedesc, meiadosedesc, restricted, pvp6, pvp7, pvp8, pvp9, "
 "pvp10, pvpmeia6, pvpmeia7, pvpmeia8, pvpmeia9, pvpmeia10, categoria, "
 "subcategoria, retencao, percentagemretencao, isencao, pvp1siva, pvp2siva, "
 "pvp3siva, pvp4siva, pvp5siva, pvp6siva, pvp7siva, pvp8siva, pvp9siva, "
 "pvp10siva, pvpmeia1siva, pvpmeia2siva, pvpmeia3siva, pvpmeia4siva, "
 "pvpmeia5siva, pvpmeia6siva, pvpmeia7siva, pvpmeia8siva, pvpmeia9siva, "
 "pvpmeia10siva, tiposaft, uncompra, uninventario, ordempedido, "
 "min_complementos, max_complementos, codigo_alf, edicao, transferivel, "
 "politicapreco, unrelacao, image_url")
PROD_TPL = (
 "0, 1, 'Produto', 1, 0, 1, 13.0000, 0, NULL, 0.0000, 1.0000, NULL, 0.0000, "
 "'2026-04-10 00:00:00.000', '', 1, 4, 0.0000, 0, 0, 0, '', 23.0000, 0, 1, "
 "1.0000, 0, 0, 0, 0.0000, 0.0000, 9999, 9999, 9999, 0, '', NULL, "
 "'1900-01-01 00:00:00.000', 0, 13.0000, 0.0000, 0, 5592405, 16777215, '', "
 "NULL, NULL, NULL, 0, 0, 0.0000, 13.0000, 0, 0.0000, 0.0000, 0.0000, 0.0000, "
 "0.0000, 0.0000, 0.0000, 0.0000, 0, 0.0000, 0, 0, '', '', 0, 0.0000, 0.0000, "
 "0.0000, 0.0000, 0.0000, 0.0000, 0.0000, 0.0000, 0.0000, 0.0000, 0, 0, 0, "
 "NULL, '', 0.8900, 0.0000, 0.0000, 0.0000, 0.0000, 0.0000, 0.0000, 0.0000, "
 "0.0000, 0.0000, 0.0000, 0.0000, 0.0000, 0.0000, 0.0000, 0.0000, 0.0000, "
 "0.0000, 0.0000, 0.0000, 'P', 1, 1, 0, 0.0000, 0.0000, NULL, 0, 1, 0, 0, NULL")


def split_values(s):
    """Divide uma lista de valores SQL por virgulas de topo, respeitando
    strings entre plicas (com '' como plica escapada)."""
    out, cur, i, n = [], "", 0, len(s)
    while i < n:
        c = s[i]
        if c == "'":
            buf, j = "'", i + 1
            while j < n:
                if s[j] == "'":
                    if j + 1 < n and s[j + 1] == "'":
                        buf += "''"; j += 2; continue
                    buf += "'"; j += 1; break
                buf += s[j]; j += 1
            cur += buf; i = j
        elif c == ",":
            out.append(cur.strip()); cur = ""; i += 1
        else:
            cur += c; i += 1
    out.append(cur.strip())
    return out


def cols(s):
    return [c.strip().strip("[]") for c in s.split(",")]


def defaults(cols_str, tpl_str):
    c, v = cols(cols_str), split_values(tpl_str)
    assert len(c) == len(v), f"colunas={len(c)} valores={len(v)}"
    return c, dict(zip(c, v))


# ---- literais SQL --------------------------------------------------------
def s(v):                                   # string
    return "'" + str(v).replace("'", "''") + "'"

def money(v):                               # numerico 4 casas
    try:
        return f"{float(str(v).replace(',', '.')):.4f}"
    except (ValueError, TypeError):
        return "0.0000"

def dt(ddmmyyyy):                           # 'DD/MM/AAAA' -> datetime SQL
    p = (ddmmyyyy or "").split("/")
    if len(p) == 3 and all(p):
        return f"'{p[2]}-{p[1]}-{p[0]} 00:00:00.000'"
    return "'1900-01-01 00:00:00.000'"


def insert(table, col_list, defs, overrides):
    vals = dict(defs)
    vals.update(overrides)
    cols_sql = ", ".join(f"[{c}]" for c in col_list)
    vals_sql = ", ".join(str(vals[c]) for c in col_list)
    return f"INSERT INTO [dbo].[{table}] ({cols_sql}) VALUES ({vals_sql});"


# --------------------------------------------------------------------------
# 1) familias  (todas as 34 de S04FD002.DAT)
# --------------------------------------------------------------------------
def bcd(b):
    out = ""
    for i, by in enumerate(b):
        hi, lo = by >> 4, by & 0xF
        if hi > 9:
            return None
        out += str(hi)
        if i == len(b) - 1:
            if lo not in (0xC, 0xD, 0xF):
                return None
        else:
            if lo > 9:
                return None
            out += str(lo)
    return int(out)

def txt(b):
    t = b.decode("cp1252", "replace")
    return "".join(ch for ch in t if ord(ch) >= 32).strip()

import re
famdata = open(FAM, "rb").read()
familias = {}
for m in re.finditer(rb"\x40\x37", famdata):
    o = m.start()
    fc = bcd(famdata[o + 2:o + 5])
    if fc is None:
        continue
    raw = famdata[o + 5:o + 64]
    cut = next((i for i, ch in enumerate(raw) if ch < 0x20), len(raw))
    name = txt(raw[:cut])
    if name and fc not in familias and any(ch.isalpha() for ch in name):
        familias[fc] = name

# --------------------------------------------------------------------------
# 2) produtos  (de produtos.csv)
# --------------------------------------------------------------------------
with open(CSV, encoding="utf-8-sig", newline="") as f:
    produtos = list(csv.DictReader(f, delimiter=";"))

UNID = {"UN": 1, "KG": 2}                   # idx da tabela [unidades]

fam_cols, fam_def   = defaults(FAM_COLS, FAM_TPL)
prod_cols, prod_def = defaults(PROD_COLS, PROD_TPL)

linhas = [
    "-- produtos.sql  -  importacao para Microsoft SQL Server",
    "-- Gerado a partir dos dados CTG (001/S04FD001.DAT e S04FD002.DAT).",
    "-- [id]=0 em familias e produtos (bit de sincronizacao).",
    "-- produtos: [codigo] sequencial, [codbarras]=codigo CTG original.",
    "-- familias: [codigo] mantido (referenciado por produtos.familia).",
    "-- IVA nao consta na origem: iva/ivacompra/iva2/ivarevenda ficam a 0.",
    "",
    "-- ===== FAMILIAS =====",
]

for fc in sorted(familias):
    nome = familias[fc]
    linhas.append(insert("familias", fam_cols, fam_def, {
        "id":             0,          # sempre 0 (bit de sincronizacao)
        "codigo":         fc,         # mantido: referenciado por produtos.familia
        "descricao":      s(nome),
        "descricao_loja": s(nome),
    }))

linhas += ["", "-- ===== PRODUTOS ====="]

for i, p in enumerate(produtos, start=1):
    curto = p["codigo_curto"].strip()
    linhas.append(insert("produtos", prod_cols, prod_def, {
        "id":          0,              # sempre 0 (bit de sincronizacao)
        "codigo":      i,              # sequencial
        "descricao":   s(p["nome"]),
        "familia":     p["familia_cod"] or 0,
        "unidade":     UNID.get(p["unidade"].strip().upper(), 1),
        "precocompra": money(p["custo"]),
        "precovenda":  money(p["preco_venda"]),
        "datacriacao": dt(p["data_criacao"]),
        "referencia":  s(p["codigo"]),
        "codbarras":   s(curto),       # codigo CTG original
        # IVA nao consta na origem -> a 0 (preencher depois, p.ex. por familia)
        "iva":         "0.0000",
        "ivacompra":   "0.0000",
        "iva2":        "0.0000",
        "ivarevenda":  "0.0000",
        "pvp1siva":    "0.0000",   # sem IVA nao e possivel calcular o liquido
    }))

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(linhas) + "\n")

print(f"{len(familias)} familias + {len(produtos)} produtos -> {OUT}")
print(f"colunas: familias={len(fam_cols)}  produtos={len(prod_cols)}")
