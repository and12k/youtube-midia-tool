"""Orquestração do fluxo de download de vídeos."""

from __future__ import annotations

import hashlib
import shutil
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Callable, Iterable

from .erros import ErroMidia
from .historico import HistoricoDownloads
from .modelos import (
    PedidoAsset,
    RegistroDownload,
    ResultadoAsset,
    ResumoDownloads,
    StatusAsset,
    VideoInfo,
)
from .nomes import NomeadorArquivos

ValidadorVideo = Callable[[Path], VideoInfo]


class ServicoDownloads:
    """Junta baixador, validador, nomeador e histórico.

    Fluxo de cada pedido:
    1. baixa o vídeo (unindo as faixas de vídeo e áudio) numa pasta temporária
       dentro do destino;
    2. valida com ffprobe: precisa ter vídeo, áudio, largura, altura e duração;
    3. vê se o mesmo SHA-256 já existe na pasta de destino;
    4. escolhe nome livre, move o arquivo e registra no histórico.
    """

    def __init__(
        self,
        baixador,
        validador: ValidadorVideo,
        nomeador: NomeadorArquivos,
        historico: HistoricoDownloads,
    ) -> None:
        self.baixador = baixador
        self.validador = validador
        self.nomeador = nomeador
        self.historico = historico
        self._mapas: dict[Path, dict[str, str]] = {}

    def baixar_varios(self, pedidos: Iterable[PedidoAsset]) -> ResumoDownloads:
        return ResumoDownloads(
            resultados=tuple(self.baixar_um(pedido) for pedido in pedidos)
        )

    def baixar_um(self, pedido: PedidoAsset) -> ResultadoAsset:
        try:
            return self._baixar_um(pedido)
        except (ErroMidia, OSError) as exc:
            return ResultadoAsset(
                pedido=pedido,
                status=StatusAsset.FALHA,
                mensagem=str(exc) or type(exc).__name__,
            )

    def _baixar_um(self, pedido: PedidoAsset) -> ResultadoAsset:
        pasta = Path(pedido.destino).expanduser().resolve()
        pasta.mkdir(parents=True, exist_ok=True)
        pasta_temp = Path(tempfile.mkdtemp(prefix=".midia-tmp-", dir=pasta))
        try:
            arquivo_baixado = self.baixador.baixar(pedido.url, pasta_temp)
            info = self.validador(arquivo_baixado)

            sha256 = _sha256(arquivo_baixado)
            mapa = self._mapa_da_pasta(pasta)
            existente = mapa.get(sha256)
            if existente and (pasta / existente).is_file():
                return ResultadoAsset(
                    pedido=pedido,
                    status=StatusAsset.REPETIDO,
                    arquivo=pasta / existente,
                    mensagem="vídeo repetido; já existe nesta pasta",
                )

            nome_base = (
                self.nomeador.normalizar_asset(pedido.nome)
                if pedido.nome.strip()
                else self.nomeador.nome_do_link(pedido.url)
            )
            extensao = arquivo_baixado.suffix.lstrip(".").lower() or "mp4"
            destino = self.nomeador.nome_livre(pasta, nome_base, extensao)
            shutil.move(str(arquivo_baixado), str(destino))
            mapa[sha256] = destino.name

            tamanho = destino.stat().st_size
            registro = RegistroDownload(
                arquivo=str(destino),
                pasta=str(pasta),
                nome=destino.name,
                url=pedido.url,
                url_final=pedido.url,
                tipo="video",
                formato=extensao,
                largura=info.largura,
                altura=info.altura,
                tamanho_bytes=tamanho,
                sha256=sha256,
                baixado_em=datetime.now().isoformat(timespec="seconds"),
                duracao_segundos=info.duracao_segundos,
                codec_video=info.codec_video,
                codec_audio=info.codec_audio,
            )
            self.historico.registrar(registro)

            return ResultadoAsset(
                pedido=pedido,
                status=StatusAsset.BAIXADO,
                arquivo=destino,
                largura=info.largura,
                altura=info.altura,
                tamanho_bytes=tamanho,
                duracao_segundos=info.duracao_segundos,
                codec_video=info.codec_video,
                codec_audio=info.codec_audio,
            )
        finally:
            shutil.rmtree(pasta_temp, ignore_errors=True)

    def _mapa_da_pasta(self, pasta: Path) -> dict[str, str]:
        if pasta not in self._mapas:
            self._mapas[pasta] = self.historico.mapa_por_hash(pasta)
        return self._mapas[pasta]


def _sha256(caminho: Path) -> str:
    digest = hashlib.sha256()
    with caminho.open("rb") as arquivo:
        for bloco in iter(lambda: arquivo.read(1024 * 1024), b""):
            digest.update(bloco)
    return digest.hexdigest()
