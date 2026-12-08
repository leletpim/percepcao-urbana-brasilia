# Ambiente de desenvolvimento

Registrado em 14/09/2026, após o smoke test bem-sucedido do ZenSVI (`ClassifierPerception`).

## Requisito de versão do Python

**Use Python 3.12.** Não use 3.13 nem 3.14 (instalados em paralelo na máquina) —
o ecossistema de pacotes de geoprocessamento/ML que o `zensvi` puxa (numpy,
open3d, faiss-cpu, etc.) ainda não tem wheels pré-compilados estáveis para
essas versões mais recentes no Windows, o que força compilação do zero e
falha por falta de toolchain de compilador (Visual Studio).

## Como recriar o ambiente do zero

```powershell
py -3.12 -m venv venv
.\venv\Scripts\python.exe -m pip install --upgrade pip
.\venv\Scripts\python.exe -m pip install --no-deps -r requirements.txt
.\venv\Scripts\python.exe setup\zensvi_object_detection_patch.py
```

O `--no-deps` é proposital: o `requirements.txt` foi gerado via `pip freeze`
a partir de um ambiente já validado e completo, então reinstalar com
resolução de dependências ligada faria o pip tentar buscar pacotes que
foram deliberadamente excluídos (ver abaixo) e travar de novo.

## Dependências do zensvi que foram deliberadamente excluídas

O `zensvi` declara essas dependências como obrigatórias, mas nenhuma delas é
usada pelo `ClassifierPerception` (o único componente validado até agora):

| Pacote | Por que foi excluído | Usado por |
|---|---|---|
| `turfpy` | Bug de empacotamento antigo (`find_packages()` retorna lista vazia com setuptools recente) — sem solução simples no Windows | `zensvi.download.mly` (downloader do Mapillary) |
| `streetlevel` / `pyfrpc` | `pyfrpc` não publica wheel para Windows; exige Visual Studio Build Tools para compilar a extensão C | `zensvi.download.gsv` (downloader do Google Street View) |

**Implicação concreta:** `zensvi.cv.ClassifierPerception` funciona normalmente.
Mas `zensvi.download.GSVDownloader` (o baixador de imagens do Street View
embutido no zensvi) **não vai funcionar** neste ambiente até resolvermos essa
pendência — o que só importa quando chegarmos na etapa de coleta de imagens
de Brasília. Nessa hora, as opções serão: (a) instalar o Visual Studio Build
Tools, ou (b) escrever nosso próprio coletor chamando a Google Street View
Static API diretamente via `requests` (o que já era o plano documentado em
`docs/estado-e-caminho.html`, então provavelmente nem vamos precisar do
`GSVDownloader` do zensvi).

## Patch necessário: `zensvi.cv` e o `groundingdino-py` quebrado

O pacote `groundingdino-py` publicado no PyPI (versão 0.4.0) está incompleto
— não contém o submódulo `groundingdino.util`. Como `zensvi/cv/__init__.py`
importa `ObjectDetector` (que depende do groundingdino) de forma
incondicional, isso quebra a importação de **todo** `zensvi.cv`, inclusive
partes sem nenhuma relação, como o `ClassifierPerception`.

`setup/zensvi_object_detection_patch.py` corrige isso tornando esse import
opcional. **Rode esse script sempre que reinstalar ou atualizar o `zensvi`
neste ambiente.** Sem ele, `from zensvi.cv import ClassifierPerception`
falha com `ModuleNotFoundError: No module named 'groundingdino.util'`.

## Verificação rápida de que o ambiente está funcionando

```powershell
.\venv\Scripts\python.exe src\overlay_gradcam_segmentacao.py
```

Deve rodar o classificador, o Grad-CAM e a segmentação sobre
`outputs/gsv_teste/superquadra_sqs308_A.jpg` e reproduzir os números de
referência: safer = 5,033 (razão de vegetação 1,77) e more depressing =
3,733 (razão de via 1,49).
