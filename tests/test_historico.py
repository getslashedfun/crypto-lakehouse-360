"""Testes da carga histórica, com um ZIP falso montado na memória."""
import hashlib
import io
import zipfile
from types import SimpleNamespace

import pytest

from crypto360.ingest import historico

CSV = b"1,100.5\n2,101.0\n"


def site_falso(checksum=None):
    """Imita o site da Binance: devolve o ZIP ou o arquivo .CHECKSUM."""
    memoria = io.BytesIO()
    with zipfile.ZipFile(memoria, "w") as pacote:
        pacote.writestr("velas.csv", CSV)
    conteudo = memoria.getvalue()
    checksum = checksum or hashlib.sha256(conteudo).hexdigest()

    def requisitar(url):
        if url.endswith(".CHECKSUM"):
            return SimpleNamespace(text=f"{checksum}  velas.zip")
        return SimpleNamespace(content=conteudo)

    return requisitar


def test_listar_meses_vira_o_ano():
    assert historico.listar_meses("2025-11", "2026-01") == ["2025-11", "2025-12", "2026-01"]


def test_grava_e_na_segunda_vez_pula(tmp_path, monkeypatch):
    monkeypatch.setattr(historico, "requisitar", site_falso())
    assert historico.carregar_historico(tmp_path, ["BTCUSDT"], "2026-10", "2026-11") == (2, 0)
    assert historico.carregar_historico(tmp_path, ["BTCUSDT"], "2026-10", "2026-11") == (0, 2)
    assert next(tmp_path.rglob("*.csv")).read_bytes() == CSV


def test_checksum_errado_falha_e_nao_grava(tmp_path, monkeypatch):
    monkeypatch.setattr(historico, "requisitar", site_falso(checksum="errado"))
    with pytest.raises(RuntimeError):
        historico.carregar_historico(tmp_path, ["BTCUSDT"], "2026-11", "2026-11")
    assert list(tmp_path.rglob("*.csv")) == []