# Multicamadas

Transforma uma imagem em quadro multicamadas para corte a laser: um SVG por camada, em mm.
Vermelho = corte, azul = marcação (onde colar as peças avulsas), preto = gravação do número da camada.

## App (Windows)

Dê dois cliques em `start.bat`. Na primeira vez ele cria o ambiente e instala tudo; depois abre
o navegador em `http://127.0.0.1:8765`. Só precisa de Python 3.10+ (o frontend já vem compilado).

Sem o `.bat`: `pip install -r requirements.txt -r requirements-ia.txt` e `python -m backend.main`.

No app: recorte, presets (Paisagem, Retrato, Personagem, Pet, Ilustração), preview montado, 3D e por camada,
cores por camada, exportação em ZIP (SVGs, preview e guia de montagem em PDF), salvar/abrir projeto (.json)
e desfazer (Ctrl+Z).

## Linha de comando

```
python multicamadas.py foto.jpg --camadas 6 --largura 200 --espessura 3
python multicamadas.py retrato.jpg --modo ia --mistura 0.7
```

## Estrutura

- `core/` — a lógica (profundidade, fundo, fatiamento, limpeza, vetorização, preview). Presets em `core/params.py`.
- `backend/` — servidor FastAPI local; carrega o modelo de IA uma vez e guarda a profundidade em cache.
- `frontend/` — React + Vite + TypeScript + Tailwind. Para mexer: `npm install`, `npm run dev` (com o backend rodando) e `npm run build`.
- `testes/` — `pip install -r requirements-dev.txt` e `pytest`. Compara o `core/` com o script original e valida os SVGs.
