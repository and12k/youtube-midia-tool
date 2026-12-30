"""Regras de nomes de arquivo dos assets."""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path
from urllib.parse import unquote, urlparse

EXTENSOES_CONHECIDAS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".webp",
    ".gif",
    ".bmp",
    ".avif",
    ".tif",
    ".tiff",
    ".mp4",
    ".webm",
    ".mkv",
    ".mov",
    ".m4v",
}


class NomeadorArquivos:
    """Transforma o nome recebido em um nome de arquivo seguro.

    Aceita nome simples ("Casa Rural" -> "casa-rural") e nome no padrão de
    tags da biblioteca ("[Imagem, Casa Rural, Meme]" ->
    "[imagem, casa-rural, meme]"). A extensão final vem do arquivo real.
    """

    def __init__(self, padrao: str = "video", limite_por_tag: int = 80) -> None:
        self.padrao = padrao
        self.limite_por_tag = limite_por_tag

    def normalizar_asset(self, nome: str) -> str:
        texto = self._sem_extensao(nome.strip())
        if not texto:
            return self.padrao

        if texto.startswith("[") and texto.endswith("]"):
            partes = [parte.strip() for parte in texto[1:-1].split(",")]
            tags = [self.slugify(parte) for parte in partes if parte]
            if not tags:
                return self.padrao
            return "[" + ", ".join(tags) + "]"

        return self.slugify(texto)

    def nome_do_link(self, url: str) -> str:
        caminho = unquote(urlparse(url).path)
        nome = Path(caminho).name
        if not nome:
            return self.padrao
        return self.slugify(self._sem_extensao(nome))

    def nome_livre(self, pasta: Path, base: str, extensao: str) -> Path:
        """pasta/base.ext ou pasta/base-2.ext, base-3.ext... se já existir."""
        numero = 1
        while True:
            sufixo = "" if numero == 1 else f"-{numero}"
            destino = pasta / f"{base}{sufixo}.{extensao}"
            if not destino.exists():
                return destino
            numero += 1

    def slugify(self, texto: str) -> str:
        sem_acento = unicodedata.normalize("NFKD", texto)
        sem_acento = "".join(
            caractere
            for caractere in sem_acento
            if not unicodedata.combining(caractere)
        )
        slug = re.sub(r"[^a-zA-Z0-9]+", "-", sem_acento).strip("-").lower()
        slug = slug[: self.limite_por_tag].strip("-")
        return slug or self.padrao

    @staticmethod
    def _sem_extensao(texto: str) -> str:
        caminho = Path(texto)
        if caminho.suffix.lower() in EXTENSOES_CONHECIDAS:
            return caminho.stem
        return texto
