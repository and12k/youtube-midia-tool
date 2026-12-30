"""Localização do ffmpeg/ffprobe e validação do vídeo baixado."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

from .configuracao import pasta_binarios_padrao
from .erros import ErroFerramenta, ErroVideo
from .modelos import VideoInfo


def localizar_binario(nome: str) -> str:
    """Procura ffmpeg/ffprobe em: variável própria, MIDIA_FFMPEG_DIR, PATH
    e, por último, na pasta local %LOCALAPPDATA%\\midia-tools\\bin.
    """
    executavel = f"{nome}.exe" if os.name == "nt" else nome

    caminho_env = os.environ.get(f"MIDIA_{nome.upper()}")
    if caminho_env and Path(caminho_env).is_file():
        return str(Path(caminho_env))

    pasta_env = os.environ.get("MIDIA_FFMPEG_DIR")
    if pasta_env:
        candidato = Path(pasta_env) / executavel
        if candidato.is_file():
            return str(candidato)

    achado = shutil.which(nome)
    if achado:
        return achado

    candidato = pasta_binarios_padrao() / executavel
    if candidato.is_file():
        return str(candidato)

    raise ErroFerramenta(
        f"{nome} não encontrado. Instale o FFmpeg e coloque no PATH, "
        f"defina MIDIA_{nome.upper()} (ou MIDIA_FFMPEG_DIR), ou copie "
        f"{executavel} para {pasta_binarios_padrao()}."
    )


def validar_video(caminho: Path, timeout: float = 30.0) -> VideoInfo:
    """Confere o arquivo final com ffprobe: vídeo, áudio, tamanho e duração."""
    ffprobe = localizar_binario("ffprobe")
    comando = [
        ffprobe,
        "-v",
        "error",
        "-show_entries",
        "format=duration:stream=codec_type,codec_name,width,height",
        "-of",
        "json",
        str(caminho),
    ]
    try:
        processo = subprocess.run(
            comando,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ErroVideo(f"não foi possível analisar o vídeo: {exc}") from exc

    if processo.returncode != 0:
        detalhe = _ultima_linha(processo.stderr) or "arquivo inválido"
        raise ErroVideo(f"o ffprobe recusou o arquivo baixado: {detalhe}")

    return interpretar_ffprobe(processo.stdout)


def interpretar_ffprobe(saida_json: str) -> VideoInfo:
    """Converte o JSON do ffprobe em VideoInfo e exige faixa de áudio."""
    try:
        dados = json.loads(saida_json)
    except json.JSONDecodeError as exc:
        raise ErroVideo("resposta inválida do ffprobe") from exc

    streams = dados.get("streams") or []
    video = next(
        (s for s in streams if isinstance(s, dict) and s.get("codec_type") == "video"),
        None,
    )
    audio = next(
        (s for s in streams if isinstance(s, dict) and s.get("codec_type") == "audio"),
        None,
    )
    if video is None:
        raise ErroVideo("o arquivo baixado não tem faixa de vídeo")
    if audio is None:
        raise ErroVideo("o vídeo baixado veio sem faixa de áudio")

    try:
        largura = int(video["width"])
        altura = int(video["height"])
        duracao = float((dados.get("format") or {}).get("duration") or 0.0)
    except (KeyError, TypeError, ValueError) as exc:
        raise ErroVideo("não foi possível ler dimensões/duração do vídeo") from exc

    return VideoInfo(
        largura=largura,
        altura=altura,
        duracao_segundos=round(duracao, 3),
        codec_video=str(video.get("codec_name") or ""),
        codec_audio=str(audio.get("codec_name") or ""),
        tem_audio=True,
    )


def _ultima_linha(texto: str | None) -> str:
    linhas = [linha.strip() for linha in (texto or "").splitlines() if linha.strip()]
    return linhas[-1][:300] if linhas else ""
