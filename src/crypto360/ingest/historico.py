"""Carga histórica: baixa os ZIPs mensais da Binance, confere e grava o CSV na landing."""
import hashlib                                # calcula o SHA-256, a "impressão digital" do arquivo
import io                                     # trata bytes na memória como se fossem um arquivo
import zipfile                                # abre arquivos ZIP
from datetime import datetime, timezone
from pathlib import Path

from crypto360.ingest.binance import requisitar

URL_MENSAL = "https://data.binance.vision/data/spot/monthly/klines"


def mes_anterior():
    """Último mês já encerrado, no formato AAAA-MM."""
    hoje = datetime.now(timezone.utc)
    if hoje.month == 1:
        return f"{hoje.year - 1}-12"
    return f"{hoje.year}-{hoje.month - 1:02d}"          # :02d = dois dígitos, 3 vira 03


def listar_meses(inicio, fim):
    """listar_meses("2025-11", "2026-01") -> ["2025-11", "2025-12", "2026-01"]"""
    ano, mes = int(inicio[:4]), int(inicio[5:7])
    meses = []
    while f"{ano}-{mes:02d}" <= fim:
        meses.append(f"{ano}-{mes:02d}")
        mes += 1
        if mes > 12:                          # passou de dezembro: vai para janeiro do ano seguinte
            ano, mes = ano + 1, 1
    return meses


def baixar_csv(symbol, interval, mes):
    """Baixa o ZIP de um mês, confere o checksum e devolve o CSV em bytes."""
    url = f"{URL_MENSAL}/{symbol}/{interval}/{symbol}-{interval}-{mes}.zip"
    conteudo = requisitar(url).content                       # .content = bytes do arquivo
    esperado = requisitar(url + ".CHECKSUM").text.split()[0]  # o arquivo traz "hash  nome"
    calculado = hashlib.sha256(conteudo).hexdigest()
    if calculado != esperado:                 # arquivo corrompido: falha ANTES de gravar
        raise RuntimeError(f"Checksum não confere: {url}")
    with zipfile.ZipFile(io.BytesIO(conteudo)) as pacote:
        return pacote.read(pacote.namelist()[0])             # cada ZIP tem um CSV só


def carregar_historico(base, symbols, inicio, fim=None, interval="1h"):
    """Grava um CSV por ativo e por mês. Mês que já está na landing é pulado."""
    fim = fim or mes_anterior()               # se não informar o fim, usa o último mês encerrado
    gravados = pulados = 0
    for symbol in symbols:
        pasta = (Path(base) / "binance" / "klines_history"
                 / f"symbol={symbol}" / f"interval={interval}")
        pasta.mkdir(parents=True, exist_ok=True)
        for mes in listar_meses(inicio, fim):
            arquivo = pasta / f"{symbol}-{interval}-{mes}.csv"
            if arquivo.exists():
                pulados += 1
                continue                      # vai direto para o próximo mês
            arquivo.write_bytes(baixar_csv(symbol, interval, mes))
            gravados += 1
    print(f"período={inicio} a {fim} gravados={gravados} pulados={pulados}")
    return gravados, pulados


if __name__ == "__main__":
    carregar_historico("data/landing", ["BTCUSDT", "ETHUSDT"], "2026-10", "2026-11")