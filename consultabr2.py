#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ConsultaBR v2.0 — consultas para Termux/Linux
=============================================
  • CPF    : valida e gera (algoritmo oficial, 100% offline)
  • CNPJ   : valida, gera e consulta dados da empresa (BrasilAPI + ReceitaWS)
  • BANCO  : código COMPE -> instituicao (BrasilAPI + base offline)
  • PLACA  : valida formato (antiga/Mercosul), converte, gera placas de
             teste e consulta veiculo/debitos (APIBrasil)
  • CEP    : consulta endereco (BrasilAPI + ViaCEP)
  • FIPE   : preco de referencia de veiculos (API publica sem chave)

Dependencias: Python 3.8+ (somente stdlib - sem pip install)

Uso:
  python3 consultabr.py cpf 111.444.777-35
  python3 consultabr.py cpf --gerar SP
  python3 consultabr.py cnpj 19131243000197
  python3 consultabr.py cnpj --gerar
  python3 consultabr.py banco 341
  python3 consultabr.py banco --listar nubank
  python3 consultabr.py placa ABC1234
  python3 consultabr.py placa ABC1234 --consultar
  python3 consultabr.py placa ABC1234 --debitos
  python3 consultabr.py placa --gerar --uf SP --mercosul --quantidade 5
  python3 consultabr.py cep 01310-100
  python3 consultabr.py fipe --interativo

LGPD: dados veiculares (RENAVAM/chassi), debitos e CPF/CNPJ sao dados
pessoais protegidos por lei. Use somente para fins legitimos e dentro
da sua autorizacao. Placas geradas servem para testar VALIDACAO DE
FORMATO - podem coincidir com veiculo real; nao use para fraudar
documentos nem para consultar dados de terceiros sem autorizacao.
"""

import argparse
import json
import os
import random
import re
import sys
import urllib.error
import urllib.request

# ────────────────────────────── cores ANSI ──────────────────────────────
class C:
    RESET = "\033[0m"; BOLD = "\033[1m"; DIM = "\033[2m"
    RED = "\033[31m"; GREEN = "\033[32m"; YELLOW = "\033[33m"
    BLUE = "\033[34m"; CYAN = "\033[36m"

if not sys.stdout.isatty():
    for _k in list(vars(C)):
        if isinstance(getattr(C, _k), str) and getattr(C, _k).startswith("\033"):
            setattr(C, _k, "")


def falha(msg):
    raise SystemExit(f"{C.RED}[!] {msg}{C.RESET}")


# ────────────────────────────── helpers HTTP ──────────────────────────────
def http_json(url, method="GET", payload=None, headers=None, timeout=20):
    hdrs = {"User-Agent": "ConsultaBR/2.0", "Accept": "application/json"}
    if headers:
        hdrs.update(headers)
    data = None
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        hdrs["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return resp.status, (json.loads(raw) if raw.strip() else {})
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, {"message": raw[:300]}
    except urllib.error.URLError as e:
        falha(f"Falha de rede: {e.reason}")
    except TimeoutError:
        falha("Timeout na requisicao")


def dump(d, titulo=None, prefixo=""):
    """Imprime dict/list recursivamente no formato chave: valor."""
    if titulo:
        print(f"\n{C.BOLD}{C.CYAN}>> {titulo}{C.RESET}")
    if isinstance(d, dict):
        for k, v in d.items():
            if v is None or v == "":
                continue
            if isinstance(v, (dict, list)):
                print(f"{prefixo}  {C.YELLOW}{k}{C.RESET}:")
                dump(v, prefixo=prefixo + "    ")
            else:
                print(f"{prefixo}  {C.BLUE}{k}{C.RESET}: {C.GREEN}{v}{C.RESET}")
    elif isinstance(d, list):
        for i, v in enumerate(d, 1):
            if isinstance(v, (dict, list)):
                print(f"{prefixo}  {C.DIM}[{i}]{C.RESET}")
                dump(v, prefixo=prefixo + "    ")
            else:
                print(f"{prefixo}  {C.DIM}[{i}]{C.RESET} {C.GREEN}{v}{C.RESET}")
    else:
        print(f"{prefixo}  {C.GREEN}{d}{C.RESET}")


def so_digitos(s):
    return re.sub(r"\D", "", s or "")


# ────────────────────────────── CPF ──────────────────────────────
def _dv_cpf(digitos, peso_inicial):
    soma = sum(int(d) * (peso_inicial - i) for i, d in enumerate(digitos))
    dv = (soma * 10) % 11
    return "0" if dv == 10 else str(dv)


def validar_cpf(cpf):
    cpf = so_digitos(cpf)
    if len(cpf) != 11 or cpf == cpf[0] * 11:
        return False
    return (cpf[9] == _dv_cpf(cpf[:9], 10)
            and cpf[10] == _dv_cpf(cpf[:10], 11))


def gerar_cpf(uf=None):
    # 9o digito indica a UF de emissao do CPF
    UF_COD = {
        "RS": 0, "DF": 1, "GO": 1, "MT": 1, "MS": 1, "TO": 1,
        "PA": 2, "AM": 2, "AC": 2, "AP": 2, "RO": 2, "RR": 2,
        "CE": 3, "PI": 3, "MA": 3, "PE": 4, "RN": 4, "PB": 4,
        "BA": 5, "AL": 5, "SE": 5, "MG": 6, "RJ": 7, "ES": 7,
        "SP": 8, "PR": 9, "SC": 9,
    }
    cod = UF_COD.get((uf or "").upper())
    nove = "".join(str(random.randint(0, 9)) for _ in range(8))
    nove += str(cod) if cod is not None else str(random.randint(0, 9))
    dv1 = _dv_cpf(nove, 10)
    dv2 = _dv_cpf(nove + dv1, 11)
    return nove + dv1 + dv2


def fmt_cpf(c):
    return f"{c[:3]}.{c[3:6]}.{c[6:9]}-{c[9:]}"


# ────────────────────────────── CNPJ ──────────────────────────────
PESOS_CNPJ_1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
PESOS_CNPJ_2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]


def _cnpj_valor(ch):
    # suporta CNPJ alfanumerico (A=10 ... Z=35) da Receita Federal
    if ch.isdigit():
        return int(ch)
    return ord(ch) - ord("A") + 10


def _dv_cnpj(digitos, pesos):
    soma = sum(_cnpj_valor(d) * p for d, p in zip(digitos, pesos))
    resto = soma % 11
    return "0" if resto < 2 else str(11 - resto)


def limpar_cnpj(cnpj):
    return re.sub(r"[^0-9A-Za-z]", "", cnpj or "").upper()


def validar_cnpj(cnpj):
    c = limpar_cnpj(cnpj)
    if len(c) != 14 or c == c[0] * 14:
        return False
    return (c[12] == _dv_cnpj(c[:12], PESOS_CNPJ_1)
            and c[13] == _dv_cnpj(c[:13], PESOS_CNPJ_2))


def gerar_cnpj():
    base = "".join(str(random.randint(0, 9)) for _ in range(8)) + "0001"
    dv1 = _dv_cnpj(base, PESOS_CNPJ_1)
    dv2 = _dv_cnpj(base + dv1, PESOS_CNPJ_2)
    return base + dv1 + dv2


def fmt_cnpj(c):
    return f"{c[:2]}.{c[2:5]}.{c[5:8]}/{c[8:12]}-{c[12:]}"


def consultar_cnpj_api(cnpj):
    cnpj = limpar_cnpj(cnpj)
    status, dados = http_json(f"https://brasilapi.com.br/api/cnpj/v1/{cnpj}")
    if status == 200:
        dados["_fonte"] = "BrasilAPI"
        return dados
    # fallback: ReceitaWS (limite ~3 req/min)
    status, dados = http_json(f"https://www.receitaws.com.br/v1/cnpj/{cnpj}")
    if status == 200 and dados.get("status") == "OK":
        dados["_fonte"] = "ReceitaWS (fallback)"
        return dados
    msg = dados.get("message") or dados.get("errors") or dados
    falha(f"Falha na consulta do CNPJ: {msg}")


# ────────────────────────────── BANCOS ──────────────────────────────
BANCOS_OFFLINE = {
    1: "Banco do Brasil S.A.",
    3: "Banco da Amazonia S.A.",
    4: "Banco do Nordeste do Brasil S.A.",
    10: "Credicoamo",
    21: "Banestes S.A.",
    25: "Banco Alfa S.A.",
    33: "Banco Santander (Brasil) S.A.",
    36: "Banco Bradesco BBI S.A.",
    40: "Banco Cargill S.A.",
    41: "Banrisul - Banco do Estado do Rio Grande do Sul",
    62: "Hipercard Banco Multiplo S.A.",
    63: "Banco Bradescard S.A.",
    69: "Banco Crefisa S.A.",
    70: "BRB - Banco de Brasilia S.A.",
    77: "Banco Inter S.A.",
    85: "Banco CECRED S.A.",
    96: "Banco B3 S.A.",
    102: "XP Investimentos S.A.",
    104: "Caixa Economica Federal",
    121: "Banco Agibank S.A.",
    130: "Nu Pagamentos S.A. (NuPay)",
    141: "Banco Master S.A.",
    184: "Banco Itau BBA S.A.",
    208: "Banco BTG Pactual S.A.",
    212: "Banco Original S.A.",
    218: "Banco BS2 S.A.",
    237: "Banco Bradesco S.A.",
    246: "Banco ABC Brasil S.A.",
    260: "Nu Pagamentos S.A. (Nubank)",
    290: "PagSeguro Internet S.A. (PagBank)",
    318: "Banco BMG S.A.",
    320: "Banco Industrial do Brasil S.A.",
    323: "Banco Mercado Pago",
    336: "Banco C6 S.A.",
    341: "Banco Itau Unibanco S.A.",
    348: "Banco XP S.A.",
    380: "PicPay Servicos S.A.",
    389: "Banco Mercantil do Brasil S.A.",
    422: "Banco Safra S.A.",
    473: "Banco Caixa Geral S.A.",
    479: "Banco ItauBank S.A.",
    623: "Banco Pan S.A.",
    633: "Banco Rendimento S.A. (ex-Renner)",
    637: "Banco Sofisa S.A.",
    643: "Banco Pine S.A.",
    654: "Banco Digimais S.A.",
    655: "Banco Votorantim S.A.",
    707: "Banco Daycoval S.A.",
    745: "Banco Citibank S.A.",
    746: "Banco Modal S.A.",
    748: "Banco Cooperativo Sicredi S.A.",
    751: "Scotiabank Brasil S.A.",
    752: "Banco BNP Paribas Brasil S.A.",
    753: "Bancoob - Banco Cooperativo do Brasil",
    754: "Banco Sistema S.A.",
    756: "Banco Cooperativo Sicoob S.A.",
}


def consultar_banco(codigo):
    try:
        codigo = int(codigo)
    except (TypeError, ValueError):
        falha("Codigo do banco deve ser numerico")
    status, dados = http_json(f"https://brasilapi.com.br/api/banks/v1/{codigo}")
    if status == 200:
        dados["_fonte"] = "BrasilAPI"
        return dados
    nome = BANCOS_OFFLINE.get(codigo)
    if nome:
        return {"_fonte": "base offline", "code": codigo, "name": nome}
    falha(f"Banco {codigo} nao encontrado (BrasilAPI indisponivel e codigo fora da base offline)")


def listar_bancos(filtro=None):
    status, dados = http_json("https://brasilapi.com.br/api/banks/v1")
    if status != 200:
        falha(f"Nao foi possivel listar bancos: {dados}")
    if filtro:
        f = filtro.lower()
        dados = [b for b in dados
                 if f in str(b.get("code", "")) or
                 f in str(b.get("name", "")).lower() or
                 f in str(b.get("fullName", "")).lower() or
                 f in str(b.get("ispb", "")).lower()]
    return dados


# ────────────────────────────── PLACA ──────────────────────────────
MERCOSUL_MAPA = {"0": "A", "1": "B", "2": "C", "3": "D", "4": "E",
                 "5": "F", "6": "G", "7": "H", "8": "I", "9": "J"}
RE_ANTIGA = re.compile(r"^[A-Z]{3}\d{4}$")
RE_MERCOSUL = re.compile(r"^[A-Z]{3}\d[A-Z]\d{2}$")

# Res 780/2019: a 4a letra da Mercosul usa somente A-J (0->A ... 9->J)
LETRAS_MERCOSUL = "ABCDEFGHJKLMNPRSTUVWXYZ"   # sem I, O, Q (evita confusao visual)
MERCOSUL_Q4 = "ABCDEFGHIJ"

# Faixas oficiais de series de letras por UF (placas antigas)
FAIXAS_UF = {
    "PR": ("AAA", "BEZ"), "SP": ("BFA", "GKI"), "MG": ("GKL", "HOK"),
    "MA": ("HOL", "HQE"), "MS": ("HQF", "HTW"), "CE": ("HTX", "HZA"),
    "SE": ("HZB", "IAP"), "RS": ("IAQ", "JDO"), "DF": ("JDP", "JKR"),
    "BA": ("JKS", "JSZ"), "PA": ("JTA", "JWE"), "AM": ("JWF", "JXY"),
    "AL": ("JXZ", "KAU"), "PB": ("KAV", "KFC"), "PE": ("KFD", "KNA"),
    "RO": ("KNB", "KQZ"), "PI": ("KRA", "KVQ"), "GO": ("KVR", "LAU"),
    "MT": ("LAV", "LBK"), "ES": ("LBL", "LDC"), "RJ": ("LDD", "LEP"),
    "RN": ("LEQ", "LFW"), "AC": ("LFX", "LHP"), "TO": ("LHR", "LQK"),
    "SC": ("LQL", "LVG"), "AP": ("LVH", "LWQ"), "RR": ("LWR", "LXS"),
}


def analisar_placa(placa):
    p = (placa or "").upper().replace("-", "").strip()
    if RE_ANTIGA.match(p):
        return p, "antiga"
    if RE_MERCOSUL.match(p):
        return p, "mercosul"
    return p, None


def placa_mercosul(placa):
    """Converte placa antiga AAA9999 -> Mercosul AAA9A99 (tabela CONTRAN)."""
    p, tipo = analisar_placa(placa)
    if tipo == "mercosul":
        return p
    if tipo != "antiga":
        falha(f"Placa invalida: {placa}")
    return p[:3] + p[3] + MERCOSUL_MAPA[p[4]] + p[5:]


def _serie_base26(s):
    return ((ord(s[0]) - 65) * 26 + (ord(s[1]) - 65)) * 26 + (ord(s[2]) - 65)


def _serie_aleatoria(ini, fim):
    a, b = _serie_base26(ini), _serie_base26(fim)
    if a > b:
        a, b = b, a
    v = random.randint(a, b)
    c1, r = divmod(v, 26 * 26)
    c2, c3 = divmod(r, 26)
    return chr(65 + c1) + chr(65 + c2) + chr(65 + c3)


def gerar_placa(uf=None, mercosul=False):
    """Gera placa sintaticamente valida para testes de validacao de formato."""
    if mercosul:
        letras = "".join(random.choice(LETRAS_MERCOSUL) for _ in range(3))
        q4 = random.choice(MERCOSUL_Q4)
        return f"{letras}{random.randint(0, 9)}{q4}{random.randint(0, 9)}{random.randint(0, 9)}"
    if uf:
        faixa = FAIXAS_UF.get((uf or "").upper())
        if not faixa:
            falha(f"UF invalida ou sem faixa conhecida: {uf}")
        serie = _serie_aleatoria(*faixa)
    else:
        serie = "".join(random.choice(LETRAS_MERCOSUL) for _ in range(3))
    return f"{serie}{random.randint(0, 9999):04d}"


def consultar_placa_api(placa):
    device = os.environ.get("APIBRASIL_DEVICE_TOKEN")
    bearer = os.environ.get("APIBRASIL_BEARER_TOKEN")
    url = os.environ.get("APIBRASIL_URL",
                         "https://gateway.apibrasil.io/api/v2/vehicles/base/000/dados")
    if not (device and bearer):
        falha(
            "Tokens da APIBrasil nao configurados.\n"
            "  1) Crie conta gratis em https://app.apibrasil.io (API Placa Dados, 100 consultas/dia)\n"
            "  2) Exporte os tokens:\n"
            "     export APIBRASIL_DEVICE_TOKEN='seu_device_token'\n"
            "     export APIBRASIL_BEARER_TOKEN='seu_bearer_token'\n"
            "  (se o endpoint mudar, ajuste APIBRASIL_URL conforme doc.apibrasil.io)"
        )
    status, dados = http_json(
        url, method="POST",
        payload={"placa": placa, "homolog": False},
        headers={"Authorization": f"Bearer {bearer}"},
        timeout=30,
    )
    return status, dados


def consultar_debitos_api(placa):
    """Debitos veiculares (IPVA/multas/licenciamento/DPVAT).

    Aviso: NAO existe API publica gratuita de debitos - Detrans exigem
    captcha/convênio. O endpoint abaixo e da APIBrasil e fica 'sob
    consulta' (plano pago). Endpoints alternativos pagos: Celcoin
    (sandbox gratis) e Zapay. Use apenas com autorizacao.
    """
    device = os.environ.get("APIBRASIL_DEVICE_TOKEN")
    bearer = os.environ.get("APIBRASIL_BEARER_TOKEN")
    url = os.environ.get(
        "APIBRASIL_URL_DEBITOS",
        "https://gateway.apibrasil.io/api/v2/vehicles/base/000/debitos",
    )
    if not (device and bearer):
        falha(
            "Tokens da APIBrasil nao configurados (necessario plano com debitos liberados).\n"
            "  1) Acesse https://app.apibrasil.io -> API Placa Dados -> solicite acesso a debitos\n"
            "  2) export APIBRASIL_DEVICE_TOKEN='...'\n"
            "     export APIBRASIL_BEARER_TOKEN='...'\n"
            "  Se o endpoint mudar: export APIBRASIL_URL_DEBITOS='nova_url'"
        )
    status, dados = http_json(
        url, method="POST",
        payload={"tipo": "debitos-v4", "placa": placa, "homolog": False},
        headers={"Authorization": f"Bearer {bearer}"},
        timeout=40,
    )
    return status, dados


# ────────────────────────────── CEP ──────────────────────────────
def fmt_cep(c):
    c = so_digitos(c)
    return f"{c[:5]}-{c[5:]}"


def consultar_cep(cep):
    cep = so_digitos(cep)
    if len(cep) != 8:
        falha(f"CEP invalido: {cep}")
    status, dados = http_json(f"https://brasilapi.com.br/api/cep/v1/{cep}")
    if status == 200:
        dados["_fonte"] = "BrasilAPI"
        return dados
    status, dados = http_json(f"https://viacep.com.br/ws/{cep}/json/")
    if status == 200 and not dados.get("erro"):
        dados["_fonte"] = "ViaCEP (fallback)"
        return dados
    falha(f"CEP {fmt_cep(cep)} nao encontrado ou servico indisponivel")


# ────────────────────────────── FIPE ──────────────────────────────
FIPE_BASE = "https://fipe.parallelum.com.br/api/v2"
FIPE_TIPOS = {"carros": "cars", "motos": "motorcycles", "caminhoes": "trucks"}


def fipe_preco(tipo, marca, modelo, ano):
    path = (f"{FIPE_BASE}/{FIPE_TIPOS[tipo]}/brands/{marca}"
            f"/models/{modelo}/years/{ano}")
    status, dados = http_json(path)
    if status != 200:
        falha(f"Falha na consulta FIPE: {dados}")
    return dados


def menu(titulo, opcoes):
    print(f"\n{C.BOLD}{C.CYAN}{titulo}{C.RESET} (0-{len(opcoes) - 1}):")
    for i, o in enumerate(opcoes):
        print(f"  {C.DIM}{i:>3}{C.RESET} {o}")
    while True:
        try:
            escolha = int(input(f"{C.GREEN}-> {C.RESET}"))
            if 0 <= escolha < len(opcoes):
                return escolha
        except (ValueError, EOFError):
            pass
        print(f"{C.RED}Opcao invalida{C.RESET}")


def fipe_interativo():
    tipo = menu("Tipo de veiculo", list(FIPE_TIPOS))
    _, marcas = http_json(f"{FIPE_BASE}/{FIPE_TIPOS[tipo]}/brands")
    i = menu("Marca", [m["name"] for m in marcas])
    marca_id = marcas[i]["code"]
    _, modelos = http_json(f"{FIPE_BASE}/{FIPE_TIPOS[tipo]}/brands/{marca_id}/models")
    i = menu("Modelo", [m["name"] for m in modelos])
    modelo_id = modelos[i]["code"]
    _, anos = http_json(f"{FIPE_BASE}/{FIPE_TIPOS[tipo]}/brands/{marca_id}/models/{modelo_id}/years")
    i = menu("Ano/combustivel", [a["name"] for a in anos])
    return tipo, marca_id, modelo_id, anos[i]["code"]


# ────────────────────────────── comandos CLI ──────────────────────────────
def cmd_cpf(args):
    if args.gerar is not None:
        cpf = gerar_cpf(args.gerar or None)
        if args.json:
            print(json.dumps({"cpf": fmt_cpf(cpf), "valido": True}, ensure_ascii=False, indent=2))
        else:
            print(f"{C.GREEN}[+] CPF gerado: {C.BOLD}{fmt_cpf(cpf)}{C.RESET}")
        return
    if not args.valor:
        falha("Informe um CPF ou use --gerar")
    cpf = so_digitos(args.valor)
    valido = validar_cpf(cpf)
    if args.json:
        print(json.dumps({"cpf": fmt_cpf(cpf), "valido": valido}, ensure_ascii=False, indent=2))
        return
    print(f"CPF      : {C.BOLD}{fmt_cpf(cpf)}{C.RESET}")
    if valido:
        print(f"Situacao : {C.GREEN}VALIDO OK{C.RESET}")
    else:
        print(f"Situacao : {C.RED}INVALIDO X{C.RESET}")


def cmd_cnpj(args):
    if args.gerar:
        cnpj = gerar_cnpj()
        if args.json:
            print(json.dumps({"cnpj": fmt_cnpj(cnpj), "valido": True}, ensure_ascii=False, indent=2))
        else:
            print(f"{C.GREEN}[+] CNPJ gerado: {C.BOLD}{fmt_cnpj(cnpj)}{C.RESET}")
        return
    if not args.valor:
        falha("Informe um CNPJ ou use --gerar")
    cnpj = limpar_cnpj(args.valor)
    valido = validar_cnpj(cnpj)
    if not args.json:
        print(f"CNPJ     : {C.BOLD}{fmt_cnpj(cnpj)}{C.RESET}")
        if valido:
            print(f"Situacao : {C.GREEN}VALIDO OK{C.RESET}")
        else:
            print(f"Situacao : {C.RED}INVALIDO X{C.RESET}")
    if not valido:
        return
    if args.offline:
        return
    dados = consultar_cnpj_api(cnpj)
    if args.json:
        print(json.dumps(dados, ensure_ascii=False, indent=2))
        return
    dump(dados, f"Empresa {fmt_cnpj(cnpj)}")


def cmd_banco(args):
    if args.listar is not None:
        bancos = listar_bancos(args.listar or None)
        if args.json:
            print(json.dumps(bancos, ensure_ascii=False, indent=2))
            return
        print(f"{C.BOLD}{len(bancos)} banco(s) encontrado(s){C.RESET}")
        for b in bancos:
            print(f"  {C.YELLOW}{str(b.get('code')):>3}{C.RESET} {C.GREEN}{b.get('name')}{C.RESET}")
        return
    if not args.codigo:
        falha("Informe o codigo (ex.: 341) ou use --listar")
    dados = consultar_banco(args.codigo)
    if args.json:
        print(json.dumps(dados, ensure_ascii=False, indent=2))
        return
    dump(dados, f"Banco {args.codigo}")


def cmd_placa(args):
    if args.gerar:
        qtd = max(1, args.quantidade)
        lista = [gerar_placa(args.uf, args.mercosul) for _ in range(qtd)]
        if args.json:
            print(json.dumps({"placas": lista}, ensure_ascii=False, indent=2))
            return
        print(f"{C.BOLD}{C.GREEN}Placas geradas (formato "
              f"{'Mercosul' if args.mercosul else 'antigo'}"
              f"{f' - faixa {args.uf.upper()}' if args.uf else ''}):{C.RESET}")
        for i, p in enumerate(lista, 1):
            print(f"  {C.DIM}{i:>3}{C.RESET} {C.BOLD}{p}{C.RESET}")
        print(f"{C.DIM}Uso: valide o formato com 'placa {lista[0]}' - nao consulte dados reais sem autorizacao.{C.RESET}")
        return

    if not args.valor:
        falha("Informe a placa (ex.: ABC1234 ou ABC1B34) ou use --gerar")

    p, tipo = analisar_placa(args.valor)
    if not tipo:
        falha(f"Formato de placa invalido: {args.valor} (use ABC1234 ou ABC1B34)")

    if args.debitos:
        status, dados = consultar_debitos_api(p)
        if status != 200:
            falha(f"Consulta de debitos falhou: {dados}")
        if args.json:
            print(json.dumps(dados, ensure_ascii=False, indent=2))
        else:
            dump(dados.get("data") or dados, f"Debitos veiculares - {p}")
        return

    if not args.json:
        print(f"Placa    : {C.BOLD}{p}{C.RESET}  [{C.YELLOW}{tipo}{C.RESET}]")
        if tipo == "antiga":
            print(f"Mercosul : {C.GREEN}{placa_mercosul(p)}{C.RESET}")

    if args.consultar:
        status, dados = consultar_placa_api(p)
        if status != 200:
            falha(f"Consulta falhou: {dados}")
        if args.json:
            print(json.dumps(dados, ensure_ascii=False, indent=2))
        else:
            dump(dados.get("data") or dados, "Dados do veiculo")
    elif not args.json:
        print(f"{C.DIM}Dica: --consultar (dados do veiculo, APIBrasil free) | "
              f"--debitos (IPVA/multas, APIBrasil pago).{C.RESET}")


def cmd_cep(args):
    if not args.valor:
        falha("Informe o CEP (ex.: 01310-100)")
    dados = consultar_cep(args.valor)
    if args.json:
        print(json.dumps(dados, ensure_ascii=False, indent=2))
        return
    dump(dados, f"CEP {fmt_cep(args.valor)}")


def cmd_fipe(args):
    if args.interativo:
        tipo, marca, modelo, ano = fipe_interativo()
    else:
        if not all([args.tipo, args.marca, args.modelo, args.ano]):
            falha("Use: fipe carros MARCA MODELO ANO  (ou --interativo)")
        tipo, marca, modelo, ano = args.tipo, args.marca, args.modelo, args.ano
    dados = fipe_preco(tipo, marca, modelo, ano)
    if args.json:
        print(json.dumps(dados, ensure_ascii=False, indent=2))
        return
    dump(dados, f"Tabela FIPE ({tipo})")


# ────────────────────────────── main ──────────────────────────────
def main():
    parser = argparse.ArgumentParser(
        prog="consultabr",
        description="ConsultaBR - CPF, CNPJ, bancos, placas, CEP e FIPE (Termux/Linux)",
        epilog=(
            "Exemplos:\n"
            "  consultabr cpf 111.444.777-35\n"
            "  consultabr cpf --gerar SP\n"
            "  consultabr cnpj 19131243000197\n"
            "  consultabr banco 341\n"
            "  consultabr banco --listar nubank\n"
            "  consultabr placa ABC1234 --consultar\n"
            "  consultabr placa ABC1234 --debitos\n"
            "  consultabr placa --gerar --uf SP --mercosul --quantidade 5\n"
            "  consultabr cep 01310-100\n"
            "  consultabr fipe --interativo"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--json", action="store_true",
                        help="saida em JSON (para automacao)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    pc = sub.add_parser("cpf", help="validar ou gerar CPF")
    pc.add_argument("valor", nargs="?")
    pc.add_argument("--gerar", nargs="?", const="", metavar="UF",
                    help="gera um CPF valido (UF opcional)")
    pc.set_defaults(func=cmd_cpf)

    pj = sub.add_parser("cnpj", help="validar/consultar ou gerar CNPJ")
    pj.add_argument("valor", nargs="?")
    pj.add_argument("--gerar", action="store_true", help="gera um CNPJ valido")
    pj.add_argument("--offline", action="store_true",
                    help="somente valida, sem consultar API")
    pj.set_defaults(func=cmd_cnpj)

    pb = sub.add_parser("banco", help="codigo COMPE -> banco")
    pb.add_argument("codigo", nargs="?")
    pb.add_argument("--listar", nargs="?", const="", metavar="FILTRO",
                    help="lista bancos da BrasilAPI (filtro opcional)")
    pb.set_defaults(func=cmd_banco)

    pp = sub.add_parser("placa", help="validar/gerar/consultar placa")
    pp.add_argument("valor", nargs="?")
    pp.add_argument("--consultar", action="store_true",
                    help="consulta dados do veiculo (APIBrasil free)")
    pp.add_argument("--debitos", action="store_true",
                    help="consulta debitos veiculares - IPVA/multas (APIBrasil, pago/sob consulta)")
    pp.add_argument("--gerar", action="store_true",
                    help="gera placas validas para teste de formato")
    pp.add_argument("--uf", metavar="UF",
                    help="gera placa dentro da faixa de series do estado (ex.: SP)")
    pp.add_argument("--mercosul", action="store_true",
                    help="gera no padrao Mercosul (LLLNLNN)")
    pp.add_argument("--quantidade", type=int, default=1,
                    help="quantas placas gerar (padrao: 1)")
    pp.set_defaults(func=cmd_placa)

    pc2 = sub.add_parser("cep", help="consultar CEP (BrasilAPI + ViaCEP)")
    pc2.add_argument("valor")
    pc2.set_defaults(func=cmd_cep)

    pf = sub.add_parser("fipe", help="preco FIPE de veiculos")
    pf.add_argument("tipo", nargs="?", choices=list(FIPE_TIPOS))
    pf.add_argument("marca", nargs="?")
    pf.add_argument("modelo", nargs="?")
    pf.add_argument("ano", nargs="?")
    pf.add_argument("--interativo", action="store_true",
                    help="navega marcas/modelos/anos por menu")
    pf.set_defaults(func=cmd_fipe)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print()
        falha("Interrompido pelo usuario")