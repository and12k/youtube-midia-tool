# youtube-midia-tool

Ferramenta em Python para baixar vídeos do **YouTube** (vídeos comuns e
Shorts) a partir do link, com nome de asset e pasta de destino informados a
cada pedido.

- Baixa sempre **vídeo + áudio** (o yt-dlp junta as faixas com o ffmpeg).
- Escolhe a **melhor qualidade** disponível, preferindo MP4/AAC.
- **Não redimensiona nada**: o arquivo final mantém a largura e a altura do
  vídeo que foi baixado.
- O código do projeto fica no OneDrive, mas **os assets não**: tudo é salvo na
  pasta de destino informada no pedido. O histórico de downloads fica no disco
  local, em `%LOCALAPPDATA%\midia-tools\downloads.jsonl`.

## Estrutura

```text
youtube-midia-tool/
├── pyproject.toml
├── README.md
├── main.py                  # atalho para rodar pelo PyCharm
├── src/midia/
│   ├── cli.py               # argumentos e saída no terminal
│   ├── configuracao.py      # seletor de formato, timeouts, caminhos
│   ├── modelos.py           # dataclasses do domínio
│   ├── nomes.py             # NomeadorArquivos
│   ├── historico.py         # HistoricoDownloads (JSONL)
│   ├── ffmpeg.py            # localiza ffmpeg/ffprobe e valida o vídeo
│   ├── baixador.py          # BaixadorVideoYtDlp (yt-dlp)
│   └── servico.py           # ServicoDownloads (orquestra o fluxo)
└── tests/                   # testes com pytest, sem acessar a internet
```

Cada classe tem uma responsabilidade:

| Classe | O que faz |
|---|---|
| `BaixadorVideoYtDlp` | Chama o yt-dlp, baixa melhor vídeo + melhor áudio e junta em MP4 com ffmpeg |
| `validar_video` | Usa o ffprobe para exigir faixa de vídeo e de áudio; devolve dimensões, duração e codecs |
| `NomeadorArquivos` | Normaliza o nome do asset, extrai nome do link e evita sobrescrita (`-2`, `-3`...) |
| `HistoricoDownloads` | Lê/grava o JSONL e informa quais hashes já existem em cada pasta |
| `ServicoDownloads` | Executa o fluxo completo de cada pedido e devolve o resultado |

## Pré-requisitos

1. **FFmpeg** (inclui `ffmpeg.exe` e `ffprobe.exe`), necessário para juntar
   vídeo + áudio e validar o arquivo. A ferramenta procura nesta ordem:
   - variáveis `MIDIA_FFMPEG` / `MIDIA_FFPROBE` (caminho do executável) ou
     `MIDIA_FFMPEG_DIR` (pasta);
   - `ffmpeg` / `ffprobe` no `PATH`;
   - pasta local `%LOCALAPPDATA%\midia-tools\bin`.

   Nesta máquina eles já estão em `%LOCALAPPDATA%\midia-tools\bin`. Em outra
   máquina, instale com `winget install Gyan.FFmpeg` ou copie os dois `.exe`
   para essa pasta.

## Instalação (uma vez)

No terminal do PyCharm, com o `.venv` do projeto ativo:

```powershell
python -m pip install -e ".[dev]"
```

## Uso

### Um asset

```powershell
python -m midia baixar --nome "asset 1 - YouTube vídeo" --url "https://youtu.be/PxWHwEAY47w" --destino "E:\AndVenturas\EngineeringVideos\Bruto\pasta_teste_midia_tool_kit"
```

Saída esperada:

```text
Baixando 'asset 1 - YouTube vídeo': https://youtu.be/PxWHwEAY47w
  OK asset-1-youtube-video.mp4  1920x1080  7.0s  (av1/aac)  1.2 MB  -> E:\...\pasta_teste_midia_tool_kit

Concluído: 1 baixado(s), 0 repetido(s), 0 falha(s)
```

### Vários assets (lote JSON)

Crie um arquivo, por exemplo `lote.json`:

```json
[
  {
    "nome": "asset 1 - YouTube vídeo",
    "url": "https://youtu.be/PxWHwEAY47w",
    "destino": "E:\\AndVenturas\\EngineeringVideos\\Bruto\\pasta_teste_midia_tool_kit"
  },
  {
    "nome": "asset 1 - YouTube shorts vídeo",
    "url": "https://youtube.com/shorts/elufiX8BwT8",
    "destino": "E:\\AndVenturas\\EngineeringVideos\\Bruto\\pasta_teste_midia_tool_kit"
  }
]
```

E rode:

```powershell
python -m midia baixar --lote lote.json
```

Também é aceito um objeto com a chave `itens` contendo a lista.

### Opções

| Opção | Para que serve |
|---|---|
| `--nome` | Nome do asset; aceita nome simples (`meu-video`) ou lista de tags (`[video, meu-video]`) |
| `--url` | Link do vídeo (vídeo comum, Shorts, youtu.be) |
| `--destino` | Pasta onde o arquivo será salvo; é criada se não existir |
| `--lote` | Caminho de um JSON com vários pedidos (substitui `--nome/--url/--destino`) |

## Regras de funcionamento

- **Formato escolhido:** melhor vídeo + melhor áudio, preferindo MP4/AAC; se
  não houver essa combinação, usa a melhor disponível e junta em `.mp4`.
- **Dimensões preservadas:** o arquivo é apenas remuxado (sem redimensionar,
  sem recodificar o vídeo).
- **Áudio obrigatório:** se o arquivo final vier sem faixa de áudio, o pedido
  falha e o arquivo não é salvo.
- **Nome do asset:** letras minúsculas, sem acentos, espaços viram hífen.
  - `Asset 1 - YouTube vídeo` vira `asset-1-youtube-video`
  - `[Vídeo, Meu Short]` vira `[video, meu-short]`
- **Vídeo repetido:** o SHA-256 do arquivo final é comparado com o histórico
  daquela pasta de destino. Se o mesmo arquivo já existe e está no disco, o
  download é pulado.
- **Nome repetido com vídeo diferente:** o novo arquivo recebe `-2`, `-3`...
- **Download em pasta temporária:** o yt-dlp baixa e junta as faixas dentro de
  uma pasta oculta temporária na própria pasta de destino; só o arquivo final
  validado é renomeado para o nome do asset. Em falha, a temporária é apagada.
- **Histórico:** `%LOCALAPPDATA%\midia-tools\downloads.jsonl` (compartilhado
  com os outros midia-tools), fora do OneDrive e fora da pasta de assets.

## Rodar os testes

```powershell
python -m pytest
```

Os testes usam fakes e não acessam a internet nem precisam de FFmpeg real.

## Ainda não faz

- playlists e canais (o foco é um vídeo por link);
- download só de áudio ou escolha manual de resolução;
- conteúdo privado que exige login/cookies;
- aplicação automática das regras de tags da biblioteca (por enquanto o nome é
  apenas normalizado).
