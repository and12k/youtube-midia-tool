import json
from pathlib import Path

import pytest

from midia import cli
from midia.modelos import PedidoAsset, ResultadoAsset, StatusAsset


def test_sem_argumentos_obrigatorios_retorna_erro(capsys) -> None:
    with pytest.raises(SystemExit) as exc:
        cli.main(["baixar"])
    assert exc.value.code == 2
    assert "informe --nome, --url e --destino" in capsys.readouterr().err


def test_lote_e_campos_inline_juntos_dao_erro(tmp_path: Path, capsys) -> None:
    with pytest.raises(SystemExit) as exc:
        cli.main(["baixar", "--lote", str(tmp_path / "lote.json"), "--nome", "casa"])
    assert exc.value.code == 2
    assert "não os dois juntos" in capsys.readouterr().err


def test_lote_com_item_faltando_campo(tmp_path: Path, capsys) -> None:
    lote = tmp_path / "lote.json"
    lote.write_text(
        json.dumps([{"nome": "casa", "url": "https://youtu.be/abc"}]),
        encoding="utf-8",
    )
    with pytest.raises(SystemExit) as exc:
        cli.main(["baixar", "--lote", str(lote)])
    assert exc.value.code == 2
    assert "destino" in capsys.readouterr().err


class ServicoFalso:
    def __init__(self, resultados: dict[str, ResultadoAsset]) -> None:
        self.resultados = resultados
        self.pedidos: list[PedidoAsset] = []

    def baixar_um(self, pedido: PedidoAsset) -> ResultadoAsset:
        self.pedidos.append(pedido)
        return self.resultados[pedido.url]


def _resultado_ok(pedido: PedidoAsset) -> ResultadoAsset:
    return ResultadoAsset(
        pedido=pedido,
        status=StatusAsset.BAIXADO,
        arquivo=pedido.destino / "asset.mp4",
        largura=1920,
        altura=1080,
        tamanho_bytes=1024 * 1024,
        duracao_segundos=7.0,
        codec_video="av1",
        codec_audio="aac",
    )


def test_cli_baixa_um_asset(monkeypatch, tmp_path: Path, capsys) -> None:
    pedido = PedidoAsset("asset 1 - YouTube vídeo", "https://youtu.be/abc", tmp_path / "Assets")
    servico = ServicoFalso({"https://youtu.be/abc": _resultado_ok(pedido)})
    monkeypatch.setattr(cli, "_criar_servico", lambda historico: servico)

    codigo = cli.main(
        [
            "baixar",
            "--nome",
            "asset 1 - YouTube vídeo",
            "--url",
            "https://youtu.be/abc",
            "--destino",
            str(tmp_path / "Assets"),
            "--historico",
            str(tmp_path / "h.jsonl"),
        ]
    )

    assert codigo == 0
    saida = capsys.readouterr().out
    assert "OK asset.mp4  1920x1080  7.0s  (av1/aac)  1.0 MB" in saida
    assert "Concluído: 1 baixado(s), 0 repetido(s), 0 falha(s)" in saida
    assert servico.pedidos[0].nome == "asset 1 - YouTube vídeo"


def test_cli_baixa_lote_json(monkeypatch, tmp_path: Path, capsys) -> None:
    destino = tmp_path / "Assets"
    lote = tmp_path / "lote.json"
    lote.write_text(
        json.dumps(
            [
                {"nome": "a", "url": "https://youtu.be/a", "destino": str(destino)},
                {"nome": "b", "url": "https://youtu.be/b", "destino": str(destino)},
            ]
        ),
        encoding="utf-8",
    )
    resultados = {}
    for url in ("https://youtu.be/a", "https://youtu.be/b"):
        pedido = PedidoAsset("x", url, destino)
        resultados[url] = _resultado_ok(pedido)
    servico = ServicoFalso(resultados)
    monkeypatch.setattr(cli, "_criar_servico", lambda historico: servico)

    codigo = cli.main(["baixar", "--lote", str(lote), "--historico", str(tmp_path / "h.jsonl")])

    assert codigo == 0
    saida = capsys.readouterr().out
    assert "[1/2]" in saida and "[2/2]" in saida
    assert "Concluído: 2 baixado(s), 0 repetido(s), 0 falha(s)" in saida


def test_cli_retorna_1_quando_um_asset_falha(monkeypatch, tmp_path: Path, capsys) -> None:
    destino = tmp_path / "Assets"
    pedido = PedidoAsset("ruim", "https://youtu.be/ruim", destino)
    servico = ServicoFalso(
        {
            "https://youtu.be/ruim": ResultadoAsset(
                pedido=pedido, status=StatusAsset.FALHA, mensagem="yt-dlp: vídeo privado"
            )
        }
    )
    monkeypatch.setattr(cli, "_criar_servico", lambda historico: servico)

    codigo = cli.main(
        [
            "baixar",
            "--nome",
            "ruim",
            "--url",
            "https://youtu.be/ruim",
            "--destino",
            str(destino),
            "--historico",
            str(tmp_path / "h.jsonl"),
        ]
    )

    assert codigo == 1
    saida = capsys.readouterr().out
    assert "[falha] ruim: yt-dlp: vídeo privado" in saida
    assert "Concluído: 0 baixado(s), 0 repetido(s), 1 falha(s)" in saida
