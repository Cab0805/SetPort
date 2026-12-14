# SetPort — site para preparar sets de DJ

Importe uma playlist do Spotify ou um CSV, envie arquivos de áudio pelo navegador e baixe o set em ZIP, com músicas ordenadas, playlist M3U8 e relatório CSV. O site funciona sem instalar um executável no computador do visitante.

## Usar o site

1. Abra o endereço do servidor. Cada navegador recebe uma sessão própria.
2. Importe CSV/TSV ou conecte o Spotify com seu Client ID e importe a playlist pelo link.
3. Use **Adicionar biblioteca** para enviar arquivos de áudio. No menu da faixa, **Vincular arquivo local** envia uma gravação específica.
4. A busca no YouTube é automática quando estiver ativa. Ela compara título, artista, versão e duração e tenta até três resultados compatíveis. Use somente gravações que você tenha autorização para salvar.
5. Escolha WAV ou MP3, confira a seleção e prepare o set. **Baixar set ZIP** entrega músicas, `Set.m3u8` e `Faixas.csv` juntos.

O navegador controla onde o ZIP é salvo. Os arquivos enviados ficam temporariamente no servidor: 50 MB por arquivo, 256 MB de uploads por sessão. Sessões sem atividade são removidas após três horas. Reiniciar o serviço encerra as sessões em memória. O limite inicial é de 16 sessões simultâneas.

## Rodar sem Docker

Requer Python 3.11/3.12 e Node.js 22 ou posterior. O FFmpeg é fornecido por imageio-ffmpeg.

```sh
python -m venv .venv
.venv/bin/python -m pip install -r src/requirements.txt
SETPORT_ORIGIN=http://localhost:3000 .venv/bin/python src/web.py
```

Abra `http://localhost:3000`. No Windows, use `.venv\Scripts\python.exe` e defina `SETPORT_ORIGIN` pela sintaxe do PowerShell.

## Hospedar

```sh
docker build -t setport-web .
docker run --rm -p 3000:3000 -e SETPORT_ORIGIN=https://seu-dominio.example setport-web
```

Coloque o serviço atrás de um proxy HTTPS que preserve o cabeçalho Host. `SETPORT_ORIGIN` deve ser exatamente a origem pública, sem caminho. A porta interna é definida por `PORT` (padrão 3000); `SETPORT_DATA` define a área temporária de trabalho. A imagem roda como usuário sem privilégios.

No app do Spotify, registre `https://seu-dominio.example/callback` como Redirect URI. Não forneça Client Secret. A autorização usa PKCE e o token fica na memória da sessão. O acesso a listas depende das permissões da API do Spotify.

O processamento usa Python, processos FFmpeg e armazenamento temporário. Hospedagens exclusivamente estáticas e Cloudflare Workers não executam este backend; é necessário um host de containers ou servidor Linux. Para um serviço exposto à internet, dimensione disco/CPU e coloque controles de acesso e de tráfego no proxy conforme o público desejado.

## Validação e documentação

- [Desenvolvimento e testes](CONTRIBUTING.md)
- [Privacidade](SECURITY.md)
- [Resultado dos testes web](docs/WEB-QA.md)
- [CSV de exemplo](examples/Mar%C3%A9%20Alta.csv)
- [Licenças de terceiros](docs/THIRD_PARTY.md)

O código do aplicativo local anterior permanece em `src/app.py` para compatibilidade e testes. A entrada principal do site é `src/web.py`.
