"""
Atualiza dados/legislacao.json com os atos novos da Receita Federal (sistema Normas)
e da SEFAZ-GO (páginas mensais de legislação tributária) e da Prefeitura de Goiânia
(leis, decretos e Diário Oficial, só o que é fiscal: goiania.py). Roda pelo GitHub Actions.
Mesma lógica do robô de alertas do Telegram (repositório Alertas_Telegram).
"""
import datetime as dt
import html
import json
import os
import re
import time
import urllib.parse

import requests
from bs4 import BeautifulSoup

from goiania import goiania as ler_goiania

ARQ = "dados/legislacao.json"
DIAS_GUARDADOS = 120
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
S = requests.Session()
S.headers.update({"User-Agent": UA, "Accept-Language": "pt-BR,pt;q=0.9"})
MESES = {m: i for i, m in enumerate(["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
                                     "agosto", "setembro", "outubro", "novembro", "dezembro"], 1)}


def hoje_br():
    return (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=3)).date()


def limpar(txt, n=1500):
    txt = html.unescape(re.sub(r"<[^>]+>", " ", txt or ""))
    txt = re.sub(r"\s+", " ", txt).strip()
    return txt if len(txt) <= n else txt[: n - 1].rsplit(" ", 1)[0] + "…"


def get(url, **kw):
    erro = None
    for t in range(3):
        try:
            r = S.get(url, timeout=40, **kw)
            r.raise_for_status()
            return r
        except Exception as e:  # noqa: BLE001
            erro = e
            time.sleep(3 * (t + 1))
    raise erro


def data_iso(txt):
    """'15/12/2026' ou '15 DE DEZEMBRO DE 2026' -> '2026-12-15'."""
    if not txt:
        return ""
    m = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", txt)
    if m:
        d, mm, a = map(int, m.groups())
        return f"{a:04d}-{mm:02d}-{d:02d}"
    m = re.search(r"(\d{1,2})º?\s+DE\s+([A-ZÇa-zç]+)\s+DE\s+(\d{4})", txt, re.I)
    if m and m.group(2).lower() in MESES:
        return f"{int(m.group(3)):04d}-{MESES[m.group(2).lower()]:02d}-{int(m.group(1)):02d}"
    return ""

# ------------------------------------------------------------- Receita Federal
NORMAS_API = "https://normas.receita.fazenda.gov.br/api/indexacao/ato/pesquisar"
REGIONAL = re.compile(r"^(ALF|DRF|IRF|ARF|Decex|Demac|Derat|Deinf|Delex|Defis|DRJ|SRRF|EQ)", re.I)
SEMPRE = ("Solução de Consulta", "Solução de Divergência", "Instrução Normativa",
          "Ato Declaratório Interpretativo", "Parecer Normativo")


def receita(dias):
    hoje = hoje_br()
    corpo = {"tipoPesquisa": "formulario", "termo": "", "tipoData": "dataPublicacao",
             "dataInicio": f"{hoje - dt.timedelta(days=dias):%d/%m/%Y}", "dataFim": f"{hoje:%d/%m/%Y}",
             "anoAto": "", "numeroAto": "", "apenasAtosVigentes": False, "apenasAtosInternos": False,
             "publicado": True, "internet": True, "orgaosSelecionados": "", "tiposAtosSelecionados": "",
             "refino": {}, "paginacaoQuantidadePorPagina": 200, "ordenacaoColuna": "publicacao",
             "ordenacaoDirecao": "desc", "skipAggregations": True}
    cab = {"Origin": "https://normas.receita.fazenda.gov.br",
           "Referer": "https://normas.receita.fazenda.gov.br/pesquisa"}
    itens = {}
    for pagina in range(1, 21):
        corpo["paginacaoPaginaAtual"] = pagina
        for t in range(3):
            try:
                r = S.post(NORMAS_API, json=corpo, headers=cab, timeout=60)
                r.raise_for_status()
                dados = r.json()
                break
            except Exception:  # noqa: BLE001
                if t == 2:
                    raise
                time.sleep(5 * (t + 1))
        for a in dados.get("atos", []):
            tipo = (a.get("tipoAto") or {}).get("nomeTipoAto", "Ato")
            siglas = [o.get("siglaOrgao", "") for o in a.get("orgaos") or []]
            if tipo not in SEMPRE and any(REGIONAL.match(p) for sg in siglas for p in sg.split("/")):
                continue
            itens[f"rfb:{a['idAto']}"] = {
                "fonte": "Receita Federal", "tipo": tipo,
                "titulo": f"{tipo} {'/'.join(siglas)} nº {a.get('numeroAto') or 's/n'}"
                          + (f", de {a['dataAto']}" if a.get("dataAto") else ""),
                "resumo": limpar(a.get("ementa", "")),
                "data": data_iso(a.get("dataPublicacao", "")),
                "link": a.get("urlVisualizacao") or f"https://normasinternet2.receita.fazenda.gov.br/#/consulta/externa/{a['idAto']}",
                "orgao": " / ".join(o.get("nomeOrgao", "") for o in a.get("orgaos") or []),
            }
        if pagina >= int(dados.get("quantidadePaginas") or 1):
            break
    return itens

# ------------------------------------------------------------------ SEFAZ-GO
GO_FEED = "https://goias.gov.br/economia/categoria/institucional/legislacao/tributaria/feed/"
ATO_RE = re.compile(r"^\s*(LEI|DECRETO|INSTRU[ÇC][ÃA]O|PORTARIA|RESOLU[ÇC][ÃA]O|ATO)", re.I)


def tipo_go(nome):
    n = nome.upper()
    for chave, rot in (("LEI COMPLEMENTAR", "Lei Complementar"), ("LEI", "Lei"), ("DECRETO", "Decreto"),
                       ("INSTRU", "Instrução Normativa"), ("PORTARIA", "Portaria"), ("RESOLU", "Resolução")):
        if n.startswith(chave):
            return rot
    return "Ato"


def sefaz_go(n_paginas):
    sopa = BeautifulSoup(get(GO_FEED).content, "xml")
    paginas = [(i.title.get_text(strip=True), i.link.get_text(strip=True)) for i in sopa.find_all("item")
               if re.search(r"(LEIS|DECRETOS|INSTRU)", i.title.get_text(), re.I)][:n_paginas]
    if not paginas:
        raise RuntimeError("SEFAZ-GO: feed sem páginas mensais")
    itens = {}
    for _, url in paginas:
        pag = BeautifulSoup(get(url).text, "html.parser")
        corpo = pag.select_one(".entry-content, article, main") or pag
        for a in corpo.find_all("a", href=True):
            nome = limpar(a.get_text(" "), 300)
            if (not ATO_RE.match(nome) or "ANEXO" in nome.upper()
                    or re.match(r"^(LEIS|DECRETOS|INSTRU[ÇC][ÕO]ES NORMATIVAS|PORTARIAS) DE ", nome, re.I)
                    or not re.search(r"\d", nome)):
                continue
            bloco = a.find_parent(["p", "li", "div", "td"]) or a.parent
            resumo = limpar(bloco.get_text(" ")).replace(nome, "", 1).strip(" -–:")
            if len(resumo) < 15:
                prox = bloco.find_next_sibling()
                if prox is not None and not prox.find("a", string=ATO_RE):
                    resumo = limpar(prox.get_text(" "))
            href = urllib.parse.urljoin(url, a["href"])
            itens["go:" + href] = {"fonte": "SEFAZ-GO", "tipo": tipo_go(nome), "titulo": nome,
                                   "resumo": resumo, "data": data_iso(nome), "link": href,
                                   "orgao": "Secretaria de Estado da Economia de Goiás"}
    return itens


# ------------------------------------------------------------------ Goiânia
def goiania(est):
    itens = {}
    for k, a in ler_goiania(S, est, hoje_br(), dias=DIAS_GUARDADOS, limite_total=540).items():
        itens[k] = {"fonte": "Goiânia", "tipo": a["titulo"].split(" nº ")[0], "titulo": a["titulo"],
                    "resumo": a["resumo"], "data": a["quando"], "link": a["link"],
                    "orgao": "Secretaria Municipal da Fazenda de Goiânia" if "Fazenda" in a["unidade"] else a["unidade"],
                    "trecho": a["trecho"]}
    return itens


def main():
    try:
        with open(ARQ, encoding="utf-8") as f:
            base = json.load(f)
    except FileNotFoundError:
        base = {"atos": [], "status": {}}
    primeira = not base["atos"]
    atuais = {a["id"]: a for a in base["atos"]}
    hoje = hoje_br().isoformat()
    status = {}
    diarios = {"dom_lidos": base.get("dom_lidos", [])}
    estreia_goiania = not any(a["fonte"] == "Goiânia" for a in base["atos"])
    for nome, func in (("Receita Federal", lambda: receita(60 if primeira else 10)),
                       ("SEFAZ-GO", lambda: sefaz_go(12 if primeira else 6)),
                       ("Goiânia", lambda: goiania(diarios))):
        try:
            itens = func()
            status[nome] = f"ok ({len(itens)})"
            for k, it in itens.items():
                if k in atuais:
                    atuais[k].update({c: v for c, v in it.items() if v})
                else:
                    if not it["data"]:
                        it["data"] = hoje
                    # na primeira carga nada é "novo": usa a própria data do ato
                    it.update({"id": k, "visto_em": it["data"] if primeira or (nome == "Goiânia" and estreia_goiania) else hoje})
                    atuais[k] = it
        except Exception as e:  # noqa: BLE001
            status[nome] = f"erro: {str(e)[:150]}"
    limite = (hoje_br() - dt.timedelta(days=DIAS_GUARDADOS)).isoformat()
    atos = [a for a in atuais.values() if a["data"] >= limite]
    atos.sort(key=lambda a: (a["data"], a["visto_em"], a["titulo"]), reverse=True)
    base = {"atualizado_em": (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=3)).strftime("%d/%m/%Y %H:%M"),
            "status": status, "dom_lidos": diarios["dom_lidos"], "atos": atos}
    os.makedirs("dados", exist_ok=True)
    with open(ARQ, "w", encoding="utf-8") as f:
        json.dump(base, f, ensure_ascii=False, indent=1)
    print(status, len(atos), "atos")


if __name__ == "__main__":
    main()
