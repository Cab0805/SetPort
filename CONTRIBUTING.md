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
