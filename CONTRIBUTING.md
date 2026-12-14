# Desenvolvimento do site

A entrada web é `src/web.py`; a interface e o motor de áudio são compartilhados com o aplicativo local anterior. O site usa somente dependências Python já declaradas e Node.js para o runtime do yt-dlp.

```sh
python -m venv .venv
.venv/bin/python -m pip install -r src/requirements-dev.txt
.venv/bin/python -m playwright install chromium
SETPORT_ORIGIN=http://localhost:3000 .venv/bin/python src/web.py
```

Em `src`, execute:

```sh
../.venv/bin/python -m ruff check .
../.venv/bin/python -m mypy --platform win32 --ignore-missing-imports --check-untyped-defs app.py web.py setport.py youtube_source.py
node --check ui.js
node --check player.js
../.venv/bin/python -m coverage run --source=app,web,setport,youtube_source -m pytest -q
../.venv/bin/python -m coverage report --fail-under=80
```

`--platform win32` permite analisar também o código legado com `os.startfile` no mesmo conjunto. O workflow Website testa no Linux os fluxos web e o motor de áudio; o workflow Windows continua cobrindo a compatibilidade anterior. Testes não dependem de uma conta pessoal nem de áudios comerciais: usam fornecedores simulados e áudio sintético, com conversões FFmpeg reais.

## Referência do aplicativo anterior

# Desenvolvimento

O alvo é Windows x64 com Python 3.11 e Node.js 22. Os comandos abaixo partem da raiz do repositório, em PowerShell. O executável publicado inclui as ferramentas de processamento.

## Ambiente local

```powershell
py -3.11 -m venv .venv
Set-Location src
$py = (Resolve-Path ..\.venv\Scripts\python.exe).Path
& $py -m pip install -r requirements-dev.txt
& $py -m playwright install chromium
& $py app.py
```

A janela usa o navegador padrão. É possível carregar o CSV de exemplo em **Abrir CSV**. Use uma biblioteca de áudio sua e desligue a busca online para testar localmente.

## Verificação

Ainda em `src`, execute os testes com arquivos temporários e dados sintéticos. A suíte usa Chromium sem interface, seletores de arquivos simulados, respostas simuladas dos provedores e conversões reais com FFmpeg.

```powershell
& $py -m pip check
& $py -m ruff check . --exclude build
& $py -m mypy --ignore-missing-imports --check-untyped-defs app.py setport.py youtube_source.py
node --check ui.js
node --check player.js
& $py -m coverage run --source=app,setport,youtube_source -m pytest -q
& $py -m coverage report --fail-under=80
```

## Compilar para Windows

```powershell
& $py build.py
$p = Start-Process .\dist\SetPort.exe -ArgumentList '--verificar' -WindowStyle Hidden -PassThru -Wait
if ($p.ExitCode -ne 0) { throw 'O autoteste falhou' }
Get-FileHash .\dist\SetPort.exe -Algorithm SHA256
```

Compile sem argumento para o pacote público. Antes de publicar, confirme que o arquivo gerado não contém playlist.json, dados pessoais, históricos, credenciais, áudios ou arquivos de teste.

## Estrutura

| Arquivo em src | Responsabilidade |
| --- | --- |
| app.py | Servidor local, sessão, arquivos selecionados, streaming e controle do trabalho |
| setport.py | Listas, autorização, acervo, verificação de mídia e exportação |
| youtube_source.py | Busca, seleção de versões, obtenção de áudio e conversão |
| index.html e style.css | Interface, estados visuais e layout responsivo |
| ui.js e player.js | Interações da biblioteca, filtros, seleção e reprodutor |

Para propor alterações, descreva o fluxo afetado, adicione um teste que reproduza o problema e inclua o resultado da verificação. Em mudanças visuais use dados fictícios nas capturas.
