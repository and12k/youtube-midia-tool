from pathlib import Path

from midia.erros import ErroExtracao
from midia.historico import HistoricoDownloads
from midia.modelos import PedidoAsset, StatusAsset, VideoInfo
from midia.nomes import NomeadorArquivos
from midia.servico import ServicoDownloads


class BaixadorFalso:
    def __init__(self, respostas: dict[str, bytes | Exception]) -> None:
        self.respostas = respostas
        self.chamadas: list[str] = []

    def baixar(self, url: str, pasta_temp: Path) -> Path:
        self.chamadas.append(url)
        valor = self.respostas[url]
        if isinstance(valor, Exception):
            raise valor
        destino = pasta_temp / "video.mp4"
        destino.write_bytes(valor)
        return destino


def _validador(caminho: Path) -> VideoInfo:
    return VideoInfo(
        largura=1920,
        altura=1080,
        duracao_segundos=7.0,
        codec_video="av1",
        codec_audio="aac",
    )


def _servico(tmp_path: Path, baixador: BaixadorFalso) -> ServicoDownloads:
    return ServicoDownloads(
        baixador=baixador,
        validador=_validador,
        nomeador=NomeadorArquivos(padrao="video"),
        historico=HistoricoDownloads(tmp_path / "historico.jsonl"),
    )


def test_baixa_video_com_nome_normalizado_e_registra(tmp_path: Path) -> None:
    baixador = BaixadorFalso({"https://youtu.be/abc": b"video-1"})
    servico = _servico(tmp_path, baixador)
    destino = tmp_path / "Assets"

    resultado = servico.baixar_um(
        PedidoAsset("Asset 1 - YouTube Vídeo", "https://youtu.be/abc", destino)
    )

    assert resultado.status is StatusAsset.BAIXADO
    assert resultado.arquivo == destino / "asset-1-youtube-video.mp4"
    assert resultado.arquivo.read_bytes() == b"video-1"
    assert (resultado.largura, resultado.altura) == (1920, 1080)
    assert resultado.duracao_segundos == 7.0
    assert resultado.codec_video == "av1" and resultado.codec_audio == "aac"
    assert sorted(p.name for p in destino.iterdir()) == ["asset-1-youtube-video.mp4"]
    registros = HistoricoDownloads(tmp_path / "historico.jsonl").carregar()
    assert len(registros) == 1
    assert registros[0]["tipo"] == "video"
    assert registros[0]["duracao_segundos"] == 7.0


def test_pula_video_repetido_na_mesma_pasta(tmp_path: Path) -> None:
    baixador = BaixadorFalso({"https://youtu.be/abc": b"video-1"})
    servico = _servico(tmp_path, baixador)
    destino = tmp_path / "Assets"

    primeiro = servico.baixar_um(PedidoAsset("casa", "https://youtu.be/abc", destino))
    segundo = servico.baixar_um(PedidoAsset("outro", "https://youtu.be/abc", destino))

    assert primeiro.status is StatusAsset.BAIXADO
    assert segundo.status is StatusAsset.REPETIDO
    assert segundo.arquivo == destino / "casa.mp4"
    assert sorted(p.name for p in destino.iterdir()) == ["casa.mp4"]
    assert len(HistoricoDownloads(tmp_path / "historico.jsonl").carregar()) == 1


def test_nome_repetido_com_video_diferente_recebe_sufixo(tmp_path: Path) -> None:
    baixador = BaixadorFalso(
        {"https://youtu.be/a": b"video-a", "https://youtu.be/b": b"video-b"}
    )
    servico = _servico(tmp_path, baixador)
    destino = tmp_path / "Assets"

    servico.baixar_um(PedidoAsset("casa", "https://youtu.be/a", destino))
    segundo = servico.baixar_um(PedidoAsset("casa", "https://youtu.be/b", destino))

    assert segundo.status is StatusAsset.BAIXADO
    assert segundo.arquivo == destino / "casa-2.mp4"


def test_falha_nao_deixa_temporaria_nem_arquivo(tmp_path: Path) -> None:
    baixador = BaixadorFalso({"https://youtu.be/ruim": ErroExtracao("yt-dlp: vídeo privado")})
    servico = _servico(tmp_path, baixador)
    destino = tmp_path / "Assets"

    resultado = servico.baixar_um(PedidoAsset("ruim", "https://youtu.be/ruim", destino))

    assert resultado.status is StatusAsset.FALHA
    assert "vídeo privado" in resultado.mensagem
    assert list(destino.iterdir()) == []


def test_falha_em_um_item_nao_interrompe_o_lote(tmp_path: Path) -> None:
    baixador = BaixadorFalso(
        {"https://youtu.be/boa": b"video-1", "https://youtu.be/ruim": ErroExtracao("erro")}
    )
    servico = _servico(tmp_path, baixador)
    destino = tmp_path / "Assets"

    resumo = servico.baixar_varios(
        [
            PedidoAsset("boa", "https://youtu.be/boa", destino),
            PedidoAsset("ruim", "https://youtu.be/ruim", destino),
        ]
    )

    assert resumo.baixados == 1
    assert resumo.falhas == 1
    assert not resumo.sucesso
    assert (destino / "boa.mp4").exists()


def test_video_sem_audio_falha_e_nao_salva(tmp_path: Path) -> None:
    from midia.erros import ErroVideo

    def validador_sem_audio(caminho: Path) -> VideoInfo:
        raise ErroVideo("o vídeo baixado veio sem faixa de áudio")

    baixador = BaixadorFalso({"https://youtu.be/mudo": b"video-mudo"})
    servico = ServicoDownloads(
        baixador=baixador,
        validador=validador_sem_audio,
        nomeador=NomeadorArquivos(),
        historico=HistoricoDownloads(tmp_path / "historico.jsonl"),
    )
    destino = tmp_path / "Assets"

    resultado = servico.baixar_um(
        PedidoAsset("mudo", "https://youtu.be/mudo", destino)
    )

    assert resultado.status is StatusAsset.FALHA
    assert "sem faixa de áudio" in resultado.mensagem
    assert list(destino.iterdir()) == []


def test_nome_vazio_usa_nome_do_link(tmp_path: Path) -> None:
    baixador = BaixadorFalso({"https://site.com/Meu%20Video.mp4": b"video-1"})
    servico = _servico(tmp_path, baixador)
    destino = tmp_path / "Assets"

    resultado = servico.baixar_um(
        PedidoAsset("", "https://site.com/Meu%20Video.mp4", destino)
    )

    assert resultado.arquivo == destino / "meu-video.mp4"
