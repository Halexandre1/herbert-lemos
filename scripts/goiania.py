"""
Normas de interesse fiscal da Prefeitura de Goiânia (usado pelos alertas e pela página de legislação).
O mesmo arquivo está em Alertas_Telegram/goiania.py e herbert-lemos/scripts/goiania.py.

1. Leis, leis complementares e decretos: listas oficiais da Casa Civil (SILEG), filtradas pela ementa.
2. Instruções normativas, atos normativos e portarias: só saem dentro do Diário Oficial (DOM),
   então cada edição nova é lida em PDF, uma vez só.
"""
import datetime as dt
import re
import time

import pymupdf
import requests
from bs4 import BeautifulSoup

SITE = "https://www.goiania.go.gov.br"
LISTA = SITE + "/sistemas/sileg/asp/sileg01020r0.asp"
DIARIOS = SITE + "/shtml//portal/casacivil/lista_diarios.asp"
FONTE = "🟡 Goiânia"
JANELA = 12          # dias para trás em cada leitura do Diário Oficial
JANELA_LEIS = 30     # a lista da Casa Civil pode demorar a ser atualizada
LIMITE_TOTAL = 240   # segundos: se o site estiver lento, o resto fica para a próxima execução
LIMITE_ARQUIVO = 45  # segundos por página ou PDF
JANELA_ESTREIA = 45  # na primeira leitura, para ter exemplos

FISCAL = re.compile(
    r"(?i:\btribut|\bimpostos?\b|\btaxas?\s+(?:de|da|do|municipa)|incentivos?\s+fisca|benef[íi]cios?\s+fisca|"
    r"isen[çc][ãa]o|isentar|\bal[íi]quota|notas?\s+fisca|documentos?\s+fisca|cr[ée]ditos?\s+municipa|"
    r"d[íi]vida\s+ativa|regulariza[çc][ãa]o\s+(?:fiscal|de\s+cr[ée]ditos|de\s+d[ée]bitos)|parcelamento\s+(?:de\s+)?(?:d[ée]bito|cr[ée]dito)|"
    r"substitui[çc][ãa]o\s+tribut|reten[çc][ãa]o\s+na\s+fonte|contribuintes?\b|construção\s+civil.{0,40}servi[çc]os|"
    r"declara[çc][ãa]o\s+eletr[ôo]nica|cadastro\s+de\s+atividades?\s+econ[ôo]micas?|simples\s+nacional)"
    r"|\b(?:ISS|ISSQN|IPTU|ITBI|ISTI|ITU|NFS-e|NFSe|DES-IF|SGISS|REFIS|CBS|IBS|TLP)\b")
# leis e decretos que regem os tributos da cidade: quem os altera sempre interessa
BASE = re.compile(r"Complementar\s+n[º°o.]*\s*344\b|Decreto\s+n[º°o.]*\s*3\.?794\b|Decreto\s+n[º°o.]*\s*2\.?824\b|Lei\s+n[º°o.]*\s*11\.?304\b", re.I)
# portaria interna: gestor de contrato, escala de servidores...
INTERNA = re.compile(r"\b(Designa|Convoca|Nomeia|gestora?s? e fisca|Comiss[ãa]o de (?:Contrata|Avalia|Licita|Sindic))", re.I)
ATO = re.compile(r"(INSTRU[ÇC][ÃA]O NORMATIVA|ATO NORMATIVO|PORTARIA)( CONJUNTA)?[^\d]{0,45}?N\s*[º°o.]*\s*(\d+)(?:/(\d{4}))?"
                 r"(?:\s*,?\s*(?:DE\s+)?(\d{1,2})[º°]?\s+DE\s+([A-ZÇ]+)\s+DE\s+(\d{4}))?")
FIM_EMENTA = re.compile(r"\b(?:[OA]S?\s+SECRET[ÁA]RI|[OA]S?\s+PREFEIT|CONSIDERANDO|RESOLVE|PROCESSO\s*(?:SEI|:|N)|CREDOR)")


class Baixador:
    """Baixa com limite de tempo por arquivo e no total, para nunca prender o robô."""

    def __init__(self, sessao, limite_total):
        self.sessao, self.fim = sessao, time.monotonic() + limite_total

    def acabou(self):
        return time.monotonic() > self.fim

    def __call__(self, url, **kw):
        erro = None
        for _ in range(2):
            fim = min(self.fim, time.monotonic() + LIMITE_ARQUIVO)
            try:
                if self.acabou():
                    raise TimeoutError("tempo esgotado")
                with self.sessao.get(url, timeout=(10, 20), stream=True, **kw) as r:
                    r.raise_for_status()
                    partes = []
                    for p in r.iter_content(65536):
                        partes.append(p)
                        if time.monotonic() > fim:
                            raise TimeoutError("download lento demais")
                return b"".join(partes)
            except (requests.RequestException, TimeoutError) as e:
                erro = e
                time.sleep(2)
        raise RuntimeError(f"{url.rsplit('/', 1)[-1]}: {erro}")


def texto_html(conteudo):
    """As listas são em Windows-1252, mas parte das leis está em UTF-8."""
    try:
        return conteudo.decode("utf-8")
    except UnicodeDecodeError:
        return conteudo.decode("cp1252", "replace")


def plano(t):
    return re.sub(r"\s+", " ", re.sub("[\u200b\u00ad\ufeff]", "", t)).strip()


def trecho(texto, n=700):
    """Começo da parte que decide (a partir do Art. 1º), para dar o detalhe sem abrir o documento."""
    m = re.search(r"Art\.?\s*1\s*[º°o.]", texto)
    if not m:
        return ""
    t = re.split(r"\s(?:Goi[âa]nia,\s+(?:\d|aos|data)|GABINETE DO|Documento assinado|DOM Eletr[ôo]nico)", texto[m.start():])[0].strip()
    return t if len(t) <= n else t[: n - 1].rsplit(" ", 1)[0] + "…"


def data_br(txt):
    d, m, a = txt.split("/")
    return dt.date(int(a), int(m), int(d))


def interessa(texto):
    return bool(FISCAL.search(texto) or BASE.search(texto))


def generica(ementa):
    """'Altera a Lei nº 11.305, de 20 de dezembro de 2024.' não diz o assunto."""
    resto = re.sub(r"(?i)altera|revoga|acrescenta|dispositivos?|regulamenta|d[áa] outras provid[êe]ncias|"
                   r"(?:a |o |à |ao )?(?:lei complementar|lei|decreto)\s+n[º°o.]*\s*[\d./]+(?:,? de \d+[º°]? de \w+ de \d{4})?", "", ementa)
    return len(re.findall(r"[A-Za-zÀ-ú]{4,}", resto)) <= 2


def ler_lista(pagina, limite):
    """Devolve [(titulo, data do DOM, ementa, link)] publicados a partir de limite."""
    saida = []
    sopa = BeautifulSoup(pagina, "html.parser")
    links = sopa.find_all("a", href=re.compile(r"/sileg/dados/legis/"))
    for a in links:
        linha = a.find_parent("tr")
        celulas = linha.find_all("td", recursive=False) if linha else []
        if len(celulas) < 2:
            continue
        publ = re.findall(r"(?:DOM|DOM Nº)\s*[\d.]+ de (\d\d/\d\d/\d{4})", plano(celulas[0].get_text(" ")))
        titulo = plano(a.get_text(" ")).replace(" N. ", " nº ")
        datas = publ or re.findall(r"\d\d/\d\d/\d{4}", titulo)
        if not datas:
            continue
        quando = max(data_br(x) for x in datas)
        if quando >= limite:
            saida.append((titulo, quando, plano(celulas[1].get_text(" ")), SITE + a["href"]))
    return saida, len(links)


def texto_do_ato(conteudo, link):
    if link.lower().endswith(".pdf"):
        with pymupdf.open(stream=conteudo, filetype="pdf") as doc:
            return plano(" ".join(p.get_text() for p in list(doc)[:4]))
    return plano(BeautifulSoup(texto_html(conteudo), "html.parser").get_text(" "))


def leis_e_decretos(get, hoje, limite):
    consultas = []
    for ano in sorted({hoje.year, limite.year}):
        consultas += [{"tipo": 4, "ano": ano}, {"tipo": 3, "ano": ano}]
    mes = limite.replace(day=1)
    while mes <= hoje:
        consultas.append({"tipo": 1, "ano": mes.year, "mes": f"{mes.month:02d}"})
        mes = (mes + dt.timedelta(days=32)).replace(day=1)
    itens, lidos = {}, 0
    for q in consultas:
        atos, n = ler_lista(texto_html(get(LISTA, params=q)), limite)
        lidos += n
        for titulo, quando, ementa, link in atos:
            ok = interessa(ementa)
            if not ok and generica(ementa):
                ok = interessa(texto_do_ato(get(link), link)[:6000])
            if ok:
                try:
                    detalhe = trecho(texto_do_ato(get(link), link))
                except Exception:  # noqa: BLE001  (sem o detalhe o aviso continua valendo)
                    detalhe = ""
                itens["gyn:" + link.rsplit("/", 1)[-1].rsplit(".", 1)[0]] = dict(
                    fonte=FONTE, titulo=titulo, resumo=ementa, data=f"publicado em {quando:%d/%m/%Y}", link=link,
                    unidade="Prefeitura de Goiânia", quando=quando.isoformat(), trecho=detalhe)
    if hoje.month > 1 and not lidos:
        raise RuntimeError("lista de legislação veio vazia (o site pode ter mudado)")
    return itens


def atos_do_diario(pdf, link, quando):
    itens = {}
    with pymupdf.open(stream=pdf, filetype="pdf") as doc:
        for n, pagina in enumerate(doc, 1):
            t = plano(pagina.get_text())
            m = ATO.search(t[:420])
            if not m:
                continue
            tipo, conjunta, num, ano, dia, mes, ano2 = m.groups()
            resto = t[m.end():].lstrip(" .,-–")
            if re.match(r"ANEXO", resto):
                continue
            fim = FIM_EMENTA.search(resto)
            ementa = resto[:fim.start() if fim else 500].strip()[:700]
            fazenda = bool(re.search(r"Municipal da Fazenda|Finan[çc]as", t[:m.start()], re.I)) or "SEFAZ" in m.group(0)
            if tipo == "PORTARIA":
                ok = fazenda and interessa(ementa) and not INTERNA.search(ementa)
            else:
                ok = fazenda or interessa(ementa)
            if not ok:
                continue
            nome = {"P": "Portaria", "A": "Ato Normativo"}.get(tipo[0], "Instrução Normativa") + (" Conjunta" if conjunta else "")
            ano = ano or ano2 or str(quando.year)
            orgao = "Secretaria da Fazenda" if fazenda else "Prefeitura de Goiânia"
            quando_ato = f", de {int(dia)} de {mes.lower()} de {ano2}" if dia else f"/{ano}"
            seguinte = plano(doc[n].get_text()) if n < len(doc) else ""
            if ATO.search(seguinte[:420]):
                seguinte = ""      # a página seguinte já é outro ato
            itens.setdefault(f"gyn:{nome}:{num}/{ano}:{orgao}", dict(
                fonte=FONTE, titulo=f"{nome} nº {int(num)}{quando_ato}", resumo=ementa or "(veja a ementa no documento)",
                data=f"Diário Oficial de {quando:%d/%m/%Y}, pág. {n}", link=f"{link}#page={n}",
                unidade=orgao, quando=quando.isoformat(), trecho=trecho(t[m.end():] + " " + seguinte)))
    return itens


def diario_oficial(get, est, hoje, limite):
    lidos = est.setdefault("dom_lidos", [])
    arquivos = []
    for ano in sorted({hoje.year, limite.year}):
        html = get(DIARIOS, params={"ano": ano}).decode("cp1252", "replace")
        arquivos += re.findall(r"/Download/legislacao/diariooficial/\d{4}/do_\d{8}[^'\" >]*?\.pdf", html, re.I)
    if hoje.month > 1 and not arquivos:
        raise RuntimeError("lista do Diário Oficial veio vazia (o site pode ter mudado)")
    itens, falhas = {}, []
    for caminho in sorted(set(arquivos), reverse=True):   # da edição mais nova para a mais antiga
        nome = caminho.rsplit("/", 1)[-1]
        quando = dt.datetime.strptime(nome[3:11], "%Y%m%d").date()
        if quando < limite or nome in lidos:
            continue
        if get.acabou() or len(falhas) >= 2:
            print("Diário Oficial de Goiânia: site lento, o resto fica para a próxima execução.", flush=True)
            break
        try:
            itens.update(atos_do_diario(get(SITE + caminho), SITE + caminho, quando))
            lidos.append(nome)
        except Exception as e:  # noqa: BLE001  (tenta de novo na próxima execução)
            falhas.append(f"{nome}: {e}")
        time.sleep(0.5)
    est["dom_lidos"] = sorted(lidos)[-150:]
    if falhas:
        print("Diário Oficial de Goiânia, edições não lidas:", falhas)
        if len(falhas) >= 2 and not itens:
            raise RuntimeError("Diário Oficial: " + falhas[0])
    return itens


def goiania(sessao, est, hoje, dias=0, limite_total=LIMITE_TOTAL):
    """dias: olha sempre esse tanto para trás (o Diário já lido não é baixado de novo)."""
    get = Baixador(sessao, limite_total)
    estreia = "goiania" not in est.get("iniciadas", [])
    desde = lambda padrao: hoje - dt.timedelta(days=dias or (JANELA_ESTREIA if estreia else padrao))  # noqa: E731
    itens = leis_e_decretos(get, hoje, desde(JANELA_LEIS))
    itens.update(diario_oficial(get, est, hoje, desde(JANELA)))
    return dict(sorted(itens.items(), key=lambda x: x[1]["quando"], reverse=True))
