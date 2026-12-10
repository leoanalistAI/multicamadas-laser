# Multicamadas

App local que transforma uma imagem em **quadro multicamadas para corte a laser**: um SVG por camada, em milímetros, pronto para o programa do laser.

Roda inteiro na sua máquina. Sem login, sem nuvem, sem banco de dados.

<p align="center">
  <img src="docs/img/kai_original.webp" alt="Imagem original: a mascote Kai na chuva, colorida" height="440">
  &nbsp;
  <img src="docs/img/kai_preview.webp" alt="Preview do quadro montado em 10 camadas de madeira" height="440">
  &nbsp;
  <img src="docs/img/kai_camadas.webp" alt="As 10 camadas do quadro, lado a lado" height="440">
</p>
<p align="center"><em>Kai, a mascote do autor: a imagem original, o preview do quadro montado e as 10 camadas de 3 mm (600 × 1066 mm).</em></p>

![O app com o quadro da Kai na aba 3D: presets à esquerda, indicadores e lista de camadas à direita](docs/img/app.webp)

## Como funciona

A imagem vira um mapa de profundidade (0 = longe, 1 = perto), que é fatiado em N níveis. Cada camada guarda o material de tudo que está "dali pra frente": as de trás são mais cheias, as da frente mais recortadas. Empilhadas, formam o relevo.

Há dois modos de profundidade:

| Modo | Como calcula | Para quê |
|---|---|---|
| **Tom** | Luminância: claro = longe, escuro = perto | Paisagem, silhueta, ilustração chapada |
| **IA + tom** | Relevo estimado pelo [Depth Anything V2 Small](https://huggingface.co/depth-anything/Depth-Anything-V2-Small-hf), misturado com o tom para manter olho, cabelo e sombra | Retrato, pet, personagem com volume |

Depois do fatiamento, cada camada passa pela limpeza para o laser:

- Fiapos e buracos menores que o **detalhe mínimo** são removidos.
- **Ilhas pequenas** (abaixo da ilha mínima) somem; ilhas grandes viram **peças avulsas**, e o contorno delas é marcado em azul na camada de trás para você saber onde colar. A alternativa é ligá-las à moldura com **pontes**.
- Furinhos são fechados, e nenhuma camada fica com material sem apoio atrás.
- **Fundo liso** (branco, cor chapada) é detectado pela cor da borda: vai inteiro para a camada 1 e a figura é recortada com margem.

## Os SVGs

Um arquivo por camada (`camada_01.svg` = fundo, a última = frente), com dimensões reais em mm e três cores:

| Cor | Significado |
|---|---|
| Vermelho `#ff0000` | Corte |
| Azul `#0000ff` | Marcação leve: onde colar as peças avulsas da camada seguinte |
| Preto `#000000` | Gravação do número da camada (`C03/10`), no canto inferior esquerdo |

## Instalação (Windows)

Precisa só de **Python 3.10 ou mais novo** ([python.org](https://www.python.org/downloads/), marcando "Add python.exe to PATH"). O frontend já vem compilado, não precisa de Node.

1. Baixe o projeto: `git clone https://github.com/leoanalistAI/quadros-laser-multicamada.git`, ou o ZIP pelo botão **Code → Download ZIP** no GitHub.
2. Dê dois cliques em **`start.bat`**.

Na primeira vez ele cria o ambiente em `.venv` e instala as dependências (o PyTorch é o download demorado). Depois abre o navegador em `http://127.0.0.1:8765`. Para encerrar, feche a janela preta.

O modelo de IA (~100 MB) é baixado do Hugging Face na primeira execução. Se a instalação do modo IA falhar, o app abre mesmo assim, só com o modo tom.

<details>
<summary>Sem o start.bat (Linux, macOS ou manual)</summary>

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install -r requirements-ia.txt   # opcional: modo IA
python -m backend.main               # --porta 8765  --sem-navegador
```
</details>

## Usando o app

**1. Imagem e recorte.** Arraste a imagem (JPG, PNG, WebP) e escolha a área que vira o quadro, com proporção livre ou fixa. O app avisa quando a resolução é baixa para o tamanho escolhido (menos de 4 px por mm).

![Tela de recorte](docs/img/recorte.webp)

**2. Preset.** Cada um preenche modo, mistura, camadas, detalhe mínimo, ilha mínima e detecção de fundo:

| Preset | Modo | Mistura | Camadas | Detalhe mín. | Ilha mín. | Fundo liso |
|---|---|---|---|---|---|---|
| Paisagem | tom | — | 6 | 1,5 mm | 25 mm² | não |
| Retrato | IA + tom | 0,7 | 6 | 1,5 mm | 25 mm² | sim |
| Personagem | IA + tom | 0,5 | 5 | 2,0 mm | 25 mm² | sim |
| Pet | IA + tom | 0,6 | 6 | 2,0 mm | 25 mm² | sim |
| Ilustração | tom | — | 4 | 0,8 mm | 40 mm² | sim |

Os valores ficam em `core/params.py`. Em **Avançado** dá para ajustar tudo: espessura do material, moldura, inverter, avulsas ou pontes.

**3. Visualização**, em três abas:

- **Montado**: o quadro empilhado, com sombra entre as camadas.
- **3D**: camadas com a espessura real, giráveis com o mouse, e um slider para "explodir" a pilha.
- **Camadas**: grade com todas; clicar abre uma delas grande, com corte em vermelho e marcação em azul.

![Visualização 3D explodida](docs/img/3d.webp)

![Camada ampliada com corte e marcação](docs/img/camada.webp)

**4. Lista de camadas e indicadores** (painel direito): mostrar/ocultar, cor de cada camada (para planejar pintura ou MDF colorido), número de avulsas e alerta de detalhe perdido. Os indicadores mostram tamanho final, profundidade total, peças, detalhes removidos e comprimento de corte em metros.

**5. Exportar.** Gera em resolução cheia um ZIP com:

- `camada_01.svg` … `camada_NN.svg`
- `preview.png` (com as cores escolhidas) e `camadas_grid.png`
- `guia_montagem.pdf`: resumo, tabela de camadas com cor, e um passo por camada com as avulsas numeradas, tamanho e posição de cada uma

**Projeto e desfazer.** "Salvar" (Ctrl+S) baixa um `.multicamadas.json` com a imagem e todos os ajustes; abra arrastando o arquivo para o app. Ctrl+Z desfaz, Ctrl+Shift+Z ou Ctrl+Y refaz.

### Sobre os números da tela

O preview roda em baixa resolução (3 a 5 px/mm) para responder rápido; a exportação roda a 8 px/mm. A forma geral é a mesma, mas contagem de peças, detalhes removidos e comprimento de corte na tela são **estimativas**. Os valores finais estão no guia PDF.

## Linha de comando

O script original continua funcionando, com as mesmas opções:

```bash
python multicamadas.py foto.jpg --camadas 6 --largura 200 --espessura 3
python multicamadas.py retrato.jpg --modo ia --mistura 0.7
python multicamadas.py paisagem.jpg --sem-fundo --pontes
```

| Opção | Padrão | O que faz |
|---|---|---|
| `--camadas` | 6 | Número de camadas |
| `--largura` | 200 | Largura do quadro em mm (a altura segue a proporção) |
| `--espessura` | 3 | Espessura do material em mm |
| `--moldura` | 10 | Borda em mm |
| `--min-detalhe` | 1.5 | Menor detalhe em mm |
| `--ilha-min` | 25 | Ilha menor que isso (mm²) some |
| `--pontes` / `--ponte` | desligado / 2 | Liga ilhas à moldura com ponte (largura em mm) em vez de virarem avulsas |
| `--modo` | tom | `tom` ou `ia` |
| `--mistura` | 0.7 | No modo ia, quanto do tom entra (0 = só relevo) |
| `--inverter` | desligado | Claro passa a ser perto |
| `--sem-fundo` | desligado | Não detectar fundo liso |
| `--px-mm` | 8 | Resolução interna |
| `--saida` | `<nome>_camadas` | Pasta de saída |

## Dicas

- **Resolução**: procure ter pelo menos 4 px por mm. Para um quadro de 300 mm de largura, imagem com 1200 px ou mais.
- **Figura pequena no meio da imagem**: recorte antes. Traço fino some se a figura ocupar só uma parte do quadro.
- **Line art, mangá, tatuagem**: preset Ilustração. Desenho chapado não tem relevo para a IA estimar.
- **Muitas pecinhas avulsas**: aumente a ilha mínima.
- **Pontes** funcionam em cena cheia (paisagem). Em figura sobre fundo liso, a figura inteira é uma ilha e as pontes atravessam o quadro.
- **Detalhe mínimo**: confira o que seu laser e seu material aguentam antes de baixar de 1 mm.

## Estrutura do projeto

```
multicamadas.py     CLI (só o argparse; a lógica está em core/)
start.bat           cria o ambiente, sobe o servidor e abre o navegador
core/               funções puras, usadas pelo CLI e pelo app
  params.py           parâmetros e presets
  profundidade.py     tom e IA
  fundo.py            detecção de fundo liso e recorte
  fatiamento.py       níveis (k-means)
  limpeza.py          detalhe mínimo, ilhas, avulsas, pontes
  vetorizacao.py      máscara → contornos em mm → SVG
  preview.py          quadro montado, grade, paletas
  pipeline.py         o fluxo em estágios (o que é lento fica em cache)
backend/            FastAPI: rotas, cache, exportação com progresso, guia PDF
frontend/           React + Vite + TypeScript + Tailwind + Three.js (dist/ já compilado)
testes/             regressão contra o script original e validação dos SVGs
```

O modelo de IA é carregado uma vez na subida do servidor, e a profundidade é calculada uma vez por imagem e recorte. Mexer nos controles só refaz o fatiamento e a limpeza.

## Desenvolvimento

```bash
pip install -r requirements-dev.txt
pytest                      # compara o core com o script original e valida os SVGs

cd frontend
npm install
npm run dev                 # com o backend rodando; faz proxy de /api
npm run build               # atualiza frontend/dist
```

`testes/original/multicamadas_original.py` é o script de onde o projeto saiu. O teste de regressão garante que o `core/` produz os mesmos SVGs que ele.
