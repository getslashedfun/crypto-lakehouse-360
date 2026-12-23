"""Acesso à API da Binance: velas (klines) e cadastro dos ativos. Quem grava é outro módulo."""
import json        # converte lista Python em texto JSON
import time        # time.sleep() = esperar alguns segundos

import requests    # chamadas HTTP

URL_KLINES = "https://data-api.binance.vision/api/v3/klines"
URL_EXCHANGE_INFO = "https://data-api.binance.vision/api/v3/exchangeInfo"
LIMITE = 1000             # máximo de velas que a Binance devolve por chamada
MAX_TENTATIVAS = 5        # depois disso, desiste e deixa o job falhar


def requisitar(url, params=None):
    """Faz uma chamada HTTP, repetindo em falhas passageiras, e devolve a resposta."""
    for tentativa in range(1, MAX_TENTATIVAS + 1):     # 1, 2, 3, 4, 5
        espera = 2 ** tentativa                        # 2, 4, 8, 16... segundos (backoff)
        try:
            resposta = requests.get(url, params=params, timeout=10)
        except (requests.ConnectionError, requests.Timeout) as erro:
            motivo = type(erro).__name__               # rede caiu ou demorou demais
        else:                                          # "else" do try: só roda se NÃO deu erro
            if resposta.status_code == 200:
                return resposta                        # sucesso: sai da função aqui
            if resposta.status_code != 429 and resposta.status_code < 500:
                resposta.raise_for_status()            # 400, 403...: repetir não resolve
            motivo = f"HTTP {resposta.status_code}"    # 429 ou 5xx: passageiro, vale repetir
            # no 429 a própria API pode dizer quantos segundos esperar
            espera = int(resposta.headers.get("Retry-After", espera))

        if tentativa < MAX_TENTATIVAS:
            print(f"{motivo}: tentativa {tentativa} falhou, esperando {espera}s")
            time.sleep(espera)

    raise RuntimeError(f"Binance não respondeu após {MAX_TENTATIVAS} tentativas ({motivo})")

def chamar_api(url, params):
    """Chama a API e devolve o JSON já convertido em objeto Python."""
    return requisitar(url, params).json()


def buscar_pagina(symbol, interval, start_ms, end_ms):
    """Busca UMA página de velas (no máximo 1000)."""
    params = {
        "symbol": symbol,          # ex.: "BTCUSDT"
        "interval": interval,      # ex.: "1h"
        "startTime": start_ms,     # início, em milissegundos desde 1970 (UTC)
        "endTime": end_ms,         # fim, também em milissegundos
        "limit": LIMITE,
    }
    return chamar_api(URL_KLINES, params)


def fetch_exchange_info(symbols):
    """Busca o cadastro dos ativos: status, moedas e regras de preço."""
    lista = json.dumps(symbols, separators=(",", ":"))   # vira o texto ["BTCUSDT","ETHUSDT"]
    return chamar_api(URL_EXCHANGE_INFO, {"symbols": lista})


def fetch_klines(symbol, interval, start_ms, end_ms):
    """Busca TODAS as velas do período, página por página."""
    velas = []                                         # vai acumulando o resultado
    inicio = start_ms
    while inicio <= end_ms:                            # repete enquanto houver período a buscar
        pagina = buscar_pagina(symbol, interval, inicio, end_ms)
        velas.extend(pagina)                           # extend junta as listas
        if len(pagina) < LIMITE:                       # página incompleta = era a última
            break                                      # sai do while
        inicio = pagina[-1][0] + 1                     # [-1] = última vela, [0] = abertura dela
    return velas


# Só roda quando você executa este arquivo direto; não roda quando ele é importado.
if __name__ == "__main__":
    agora = int(time.time() * 1000)                    # segundos -> milissegundos
    um_dia = 24 * 60 * 60 * 1000                       # 1 dia em milissegundos
    velas = fetch_klines("BTCUSDT", "1h", agora - 60 * um_dia, agora)
    aberturas = {vela[0] for vela in velas}            # { } cria um set, que não aceita repetidos
    print("velas recebidas:", len(velas))
    print("velas sem repetição:", len(aberturas))