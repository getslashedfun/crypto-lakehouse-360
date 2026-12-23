"""Testes do snapshot do cadastro."""
import json

import pytest

from crypto360.ingest import cadastro


def test_grava_snapshot(tmp_path, monkeypatch):
    resposta = {"symbols": [{"symbol": "BTCUSDT", "status": "TRADING"}]}
    monkeypatch.setattr(cadastro, "fetch_exchange_info", lambda symbols: resposta)
    arquivo = cadastro.coletar_cadastro(tmp_path, ["BTCUSDT"])
    assert json.loads(arquivo.read_text(encoding="utf-8"))["payload"] == resposta


def test_ativo_faltando_falha_e_nao_grava(tmp_path, monkeypatch):
    monkeypatch.setattr(cadastro, "fetch_exchange_info", lambda symbols: {"symbols": []})
    with pytest.raises(RuntimeError):
        cadastro.coletar_cadastro(tmp_path, ["BTCUSDT"])
    assert list(tmp_path.rglob("*.json")) == []