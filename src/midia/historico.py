"""Histórico de downloads em arquivo JSONL."""

from __future__ import annotations

import json
from pathlib import Path

from .modelos import RegistroDownload


class HistoricoDownloads:
    """Lê e grava o histórico; também responde o que já existe por pasta."""

    def __init__(self, caminho: Path) -> None:
        self.caminho = Path(caminho)

    def carregar(self) -> list[dict[str, object]]:
        if not self.caminho.exists():
            return []

        registros: list[dict[str, object]] = []
        for linha in self.caminho.read_text(encoding="utf-8").splitlines():
            linha = linha.strip()
            if not linha:
                continue
            try:
                registro = json.loads(linha)
            except json.JSONDecodeError:
                continue
            if isinstance(registro, dict):
                registros.append(registro)
        return registros

    def mapa_por_hash(self, pasta: Path) -> dict[str, str]:
        """sha256 -> nome do arquivo, só para a pasta informada.

        Entradas cujo arquivo não existe mais são ignoradas, permitindo
        baixar de novo uma mídia que foi apagada manualmente.
        """
        pasta_str = str(pasta)
        mapa: dict[str, str] = {}
        for registro in self.carregar():
            if registro.get("pasta") != pasta_str:
                continue
            sha = registro.get("sha256")
            caminho_arquivo = str(registro.get("arquivo", ""))
            if not isinstance(sha, str) or not sha or not caminho_arquivo:
                continue
            arquivo = Path(caminho_arquivo)
            if arquivo.is_file():
                mapa[sha] = arquivo.name
        return mapa

    def registrar(self, registro: RegistroDownload) -> None:
        self.caminho.parent.mkdir(parents=True, exist_ok=True)
        with self.caminho.open("a", encoding="utf-8") as arquivo:
            arquivo.write(
                json.dumps(registro.para_dict(), ensure_ascii=False) + "\n"
            )
