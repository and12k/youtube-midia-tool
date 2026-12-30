"""Modelos de dados usados entre as classes do projeto."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
from pathlib import Path


@dataclass(frozen=True)
class PedidoAsset:
    """O que o usuário pede: nome do asset, link e pasta de destino."""

    nome: str
    url: str
    destino: Path


@dataclass(frozen=True)
class VideoInfo:
    """Dados do vídeo final, medidos no arquivo já pronto."""

    largura: int
    altura: int
    duracao_segundos: float
    codec_video: str
    codec_audio: str
    tem_audio: bool = True


class StatusAsset(str, Enum):
    """Resultado possível para um pedido de asset."""

    BAIXADO = "baixado"
    REPETIDO = "repetido"
    FALHA = "falha"


@dataclass(frozen=True)
class ResultadoAsset:
    """O que aconteceu com um pedido específico."""

    pedido: PedidoAsset
    status: StatusAsset
    arquivo: Path | None = None
    largura: int | None = None
    altura: int | None = None
    tamanho_bytes: int | None = None
    duracao_segundos: float | None = None
    codec_video: str = ""
    codec_audio: str = ""
    mensagem: str = ""


@dataclass(frozen=True)
class ResumoDownloads:
    """Resumo de um lote de pedidos."""

    resultados: tuple[ResultadoAsset, ...]

    @property
    def baixados(self) -> int:
        return sum(r.status is StatusAsset.BAIXADO for r in self.resultados)

    @property
    def repetidos(self) -> int:
        return sum(r.status is StatusAsset.REPETIDO for r in self.resultados)

    @property
    def falhas(self) -> int:
        return sum(r.status is StatusAsset.FALHA for r in self.resultados)

    @property
    def sucesso(self) -> bool:
        return self.falhas == 0


@dataclass(frozen=True)
class RegistroDownload:
    """Linha gravada no histórico de downloads (formato JSONL)."""

    arquivo: str
    pasta: str
    nome: str
    url: str
    url_final: str
    tipo: str
    formato: str
    largura: int
    altura: int
    tamanho_bytes: int
    sha256: str
    baixado_em: str
    duracao_segundos: float | None = None
    codec_video: str = ""
    codec_audio: str = ""

    def para_dict(self) -> dict[str, object]:
        return asdict(self)
