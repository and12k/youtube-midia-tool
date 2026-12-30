"""Configurações e caminhos padrão do projeto."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

# Melhor vídeo disponível + melhor áudio disponível, preferindo MP4/AAC.
# O yt-dlp junta as duas faixas com o ffmpeg, sem redimensionar o vídeo.
SELETOR_FORMATO = (
    "bestvideo[ext=mp4]+bestaudio[ext=m4a]/"
    "bestvideo[ext=mp4]+bestaudio/"
    "bestvideo+bestaudio/"
    "best[ext=mp4]/best"
)


def caminho_historico_padrao() -> Path:
    """Histórico local do usuário, fora do projeto e fora do OneDrive.

    No Windows fica em %LOCALAPPDATA%\\midia-tools\\downloads.jsonl.
    """
    return _pasta_local_midia_tools() / "downloads.jsonl"


def pasta_binarios_padrao() -> Path:
    """Pasta local onde ffmpeg.exe e ffprobe.exe podem ficar."""
    return _pasta_local_midia_tools() / "bin"


def _pasta_local_midia_tools() -> Path:
    base_local = os.environ.get("LOCALAPPDATA")
    base = Path(base_local) if base_local else Path.home() / ".local" / "share"
    return base / "midia-tools"


@dataclass(frozen=True)
class ConfiguracaoVideo:
    """Parâmetros de rede e limites do download de vídeo."""

    timeout_extracao_segundos: float = 60.0
    timeout_download_segundos: float = 900.0
    formato_saida: str = "mp4"
