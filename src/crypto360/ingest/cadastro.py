"""Snapshot (foto) do cadastro dos ativos na Binance, gravado na landing."""
import json
import uuid                                   # gera identificadores únicos
from datetime import datetime, timezone
from pathlib import Path                      # monta caminhos de pasta e arquivo

from crypto360.ingest.binance import URL_EXCHANGE_INFO, fetch_exchange_info


def coletar_cadastro(base, symbols):
    """Grava um arquivo novo com o cadastro atual dos ativos."""
    agora = datetime.now(timezone.utc)
    run_id = f"{agora:%Y%m%dT%H%M%S}_{uuid.uuid4().hex[:8]}"

    cadastro = fetch_exchange_info(symbols)
    recebidos = {item["symbol"] for item in cadastro["symbols"]}   # set com os ativos que vieram
    if recebidos != set(symbols):             # faltou ativo: falha ANTES de gravar
        raise RuntimeError(f"run_id={run_id}: pedi {symbols} e recebi {sorted(recebidos)}")

    envelope = {
        "run_id": run_id,
        "fonte": "binance",
        "endpoint": URL_EXCHANGE_INFO,
        "requisitado_em": agora.isoformat(),
        "payload": cadastro,                  # exatamente como a Binance mandou
    }
    pasta = Path(base) / "binance" / "exchange_info" / f"date={agora:%Y-%m-%d}"
    pasta.mkdir(parents=True, exist_ok=True)
    arquivo = pasta / f"{run_id}.json"
    with open(arquivo, "x", encoding="utf-8") as f:   # "x" = só cria, nunca sobrescreve
        json.dump(envelope, f)
    print(f"run_id={run_id} ativos={sorted(recebidos)} arquivo={arquivo}")
    return arquivo


if __name__ == "__main__":
    coletar_cadastro("data/landing", ["BTCUSDT", "ETHUSDT"])