"""Erros próprios do projeto, para separar falhas esperadas de bugs."""


class ErroMidia(Exception):
    """Erro base do projeto."""


class ErroDownload(ErroMidia):
    """Falha ao baixar ou acessar uma URL."""


class ErroExtracao(ErroDownload):
    """O site não entregou a mídia (link inválido, post sem vídeo etc.)."""


class ErroVideo(ErroMidia):
    """Falha ao validar o vídeo baixado."""


class ErroFerramenta(ErroMidia):
    """Falta uma ferramenta externa necessária (ffmpeg/ffprobe)."""
