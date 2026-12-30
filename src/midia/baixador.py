"""Download de vídeo pelo yt-dlp (executado como módulo Python)."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlparse

from .configuracao import SELETOR_FORMATO, ConfiguracaoVideo
from .erros import ErroDownload, ErroExtracao
from .ffmpeg import localizar_binario

_ANSI = re.compile(r"\x1b\[[0-9;]*m")


class BaixadorVideoYtDlp:
    """Baixa a melhor combinação de vídeo + áudio e entrega os arquivos já
    unidos pelo ffmpeg, na pasta temporária indicada.

    O arquivo final mantém as dimensões originais: nada é redimensionado.
    """

    def __init__(
        self,
        configuracao: ConfiguracaoVideo | None = None,
        impersonar: str | None = None,
    ) -> None:
        self.configuracao = configuracao or ConfiguracaoVideo()
        self.impersonar = impersonar

    def baixar(self, url: str, pasta_temp: Path) -> Path:
        url = url.strip()
        if not _url_valida(url):
            raise ErroDownload(f"URL inválida: {url!r}")

        ffmpeg = localizar_binario("ffmpeg")
        comando = [
            sys.executable,
            "-m",
            "yt_dlp",
            *self._opcoes_comuns(),
            "-f",
            SELETOR_FORMATO,
            "--merge-output-format",
            self.configuracao.formato_saida,
            "--ffmpeg-location",
            str(Path(ffmpeg).parent),
            "-o",
            str(Path(pasta_temp) / "video.%(ext)s"),
            url,
        ]
        _executar(
            comando,
            self.configuracao.timeout_download_segundos,
            "yt-dlp",
        )

        arquivos = [
            p
            for p in Path(pasta_temp).iterdir()
            if p.is_file()
            and p.name.startswith("video.")
            and p.suffix not in (".part", ".ytdl")
        ]
        if not arquivos:
            raise ErroDownload("o yt-dlp terminou sem gerar arquivo de vídeo")

        # Se sobrar faixa intermediária (video.f123.mp4), prefere o arquivo
        # final unido (video.mp4).
        finais = [p for p in arquivos if not p.name.startswith("video.f")]
        candidatos = finais or arquivos
        return max(candidatos, key=lambda p: p.stat().st_size)

    def extrair_info(self, url: str) -> dict[str, object]:
        """Consulta os metadados do link sem baixar nada."""
        url = url.strip()
        if not _url_valida(url):
            raise ErroExtracao(f"URL inválida: {url!r}")

        comando = [
            sys.executable,
            "-m",
            "yt_dlp",
            *self._opcoes_comuns(),
            "--skip-download",
            "-J",
            url,
        ]
        saida = _executar(
            comando, self.configuracao.timeout_extracao_segundos, "yt-dlp"
        )
        try:
            dados = json.loads(saida)
        except ValueError as exc:
            raise ErroExtracao("o yt-dlp devolveu metadados inválidos") from exc
        if not isinstance(dados, dict):
            raise ErroExtracao("o yt-dlp não reconheceu este link")
        return dados

    def _opcoes_comuns(self) -> list[str]:
        opcoes = ["--no-warnings", "--no-playlist"]
        if self.impersonar:
            opcoes += ["--impersonate", self.impersonar]
        return opcoes


def _executar(comando: list[str], timeout: float, programa: str) -> str:
    ambiente = dict(os.environ)
    ambiente.setdefault("PYTHONUTF8", "1")
    ambiente.setdefault("PYTHONIOENCODING", "utf-8")
    try:
        processo = subprocess.run(
            comando,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            env=ambiente,
        )
    except subprocess.TimeoutExpired as exc:
        raise ErroDownload(
            f"{programa} passou de {timeout:g}s e foi interrompido"
        ) from exc
    except OSError as exc:
        raise ErroDownload(f"não foi possível executar o {programa}: {exc}") from exc

    if processo.returncode != 0:
        raise ErroExtracao(_mensagem_erro(processo.stderr, processo.stdout, programa))
    return processo.stdout or ""


def _mensagem_erro(stderr: str | None, stdout: str | None, programa: str) -> str:
    linhas = [
        _ANSI.sub("", linha).strip()
        for linha in (stderr or "").splitlines()
        if linha.strip()
    ]
    com_erro = [linha for linha in linhas if "ERROR:" in linha]
    if com_erro:
        mensagem = com_erro[-1].split("ERROR:", 1)[1].strip()
    elif linhas:
        mensagem = linhas[-1]
    else:
        saida = [linha.strip() for linha in (stdout or "").splitlines() if linha.strip()]
        mensagem = saida[-1] if saida else "falha desconhecida"
    return f"{programa}: {mensagem[:300]}"


def _url_valida(url: str) -> bool:
    partes = urlparse(url)
    return partes.scheme in ("http", "https") and bool(partes.netloc)
