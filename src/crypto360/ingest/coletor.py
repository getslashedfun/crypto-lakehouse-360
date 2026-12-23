"""Junta as peças: busca as velas, monta o envelope e grava o arquivo na landing."""
import json                                   # converte objetos Python em texto JSON
import uuid                                   # gera identificadores únicos
from datetime import datetime, timezone
from pathlib import Path                      # monta caminhos de pasta e arquivo

from crypto360.ingest.binance import URL_KLINES, fetch_klines

UM_DIA_MS = 24 * 60 * 60 * 1000               # 1 dia em milissegundos


def montar_envelope(run_id, agora, symbol, interval, start_ms, end_ms, velas):
    """Coloca os dados brutos (payload) junto com as informações da coleta."""
    return {
        "run_id": run_id,                     # qual execução trouxe este arquivo
        "fonte": "binance",
        "endpoint": URL_KLINES,
        "symbol": symbol,
        "interval": interval,
        "start_ms": start_ms,
        "end_ms": end_ms,
        "requisitado_em": agora.isoformat(),  # data e hora da coleta, em UTC
        "qtd_velas": len(velas),
        "payload": velas,                     # exatamente como a Binance mandou
    }


def gravar(base, envelope):
    """Grava o envelope em um arquivo NOVO e devolve o caminho."""
    data = envelope["requisitado_em"][:10]    # os 10 primeiros caracteres: 2026-12-16
    pasta = (
        Path(base) / "binance" / "klines"     # no Path, a barra / junta pastas
        / f"symbol={envelope['symbol']}"
        / f"interval={envelope['interval']}"
        / f"date={data}"
    )
    pasta.mkdir(parents=True, exist_ok=True)  # cria as pastas que faltarem
    arquivo = pasta / f"{envelope['run_id']}.json"
    with open(arquivo, "x", encoding="utf-8") as f:   # "x" = só cria; se já existir, dá erro
        json.dump(envelope, f)
    return arquivo


def coletar(base, symbols, interval="1h", dias=2):
    """Coleta os últimos dias de cada ativo e grava um arquivo por ativo."""
    agora = datetime.now(timezone.utc)
    run_id = f"{agora:%Y%m%dT%H%M%S}_{uuid.uuid4().hex[:8]}"   # data e hora + parte aleatória
    end_ms = int(agora.timestamp() * 1000)
    start_ms = end_ms - dias * UM_DIA_MS

    arquivos = []
    for symbol in symbols:
        velas = fetch_klines(symbol, interval, start_ms, end_ms)
        if not velas:                         # lista vazia: ativo errado ou problema na fonte
            raise RuntimeError(f"run_id={run_id}: nenhuma vela para {symbol}")
        envelope = montar_envelope(run_id, agora, symbol, interval, start_ms, end_ms, velas)
        arquivo = gravar(base, envelope)
        print(f"run_id={run_id} symbol={symbol} velas={len(velas)} arquivo={arquivo}")
        arquivos.append(arquivo)
    return arquivos


if __name__ == "__main__":
    coletar("data/landing", ["BTCUSDT", "ETHUSDT"])   # no PC; no Databricks será /Volumes/...