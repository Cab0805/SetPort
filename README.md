# SetPort

[![Windows](https://github.com/Cab0805/SetPort/actions/workflows/windows.yml/badge.svg)](https://github.com/Cab0805/SetPort/actions/workflows/windows.yml)
[![Versão para Windows](https://img.shields.io/github/v/release/Cab0805/SetPort?color=ff6738&label=Windows%20x64)](https://github.com/Cab0805/SetPort/releases/latest)

Prepare um set de DJ a partir de uma playlist do Spotify ou de um CSV. Confira as versões, ouça os arquivos locais e exporte as faixas na ordem original, com uma playlist M3U8 e um relatório das fontes.

**[Baixar SetPort para Windows x64](https://github.com/Cab0805/SetPort/releases/latest/download/SetPort.exe)** · [Notas da versão e SHA-256](https://github.com/Cab0805/SetPort/releases/latest) · [CSV de exemplo](examples/Mar%C3%A9%20Alta.csv)

![Tela inicial do SetPort Studio 2 para importar playlists públicas](docs/studio.png)

*A imagem usa títulos fictícios e áudio de teste. O aplicativo público abre com uma biblioteca vazia.*

## Primeiro set

1. Abra **SetPort.exe**. A interface abre no navegador padrão e o processamento acontece no Windows. O binário é portátil e não tem assinatura digital. Confira o SHA-256 da versão antes de executar.
2. Cole o link da playlist pública na tela inicial e clique em **Importar**. Para usar um CSV, abra a biblioteca e clique em **Abrir CSV**.
3. Abra **Exportar set**. Para trabalhar com seus arquivos, desative **Buscar no YouTube** e escolha **Adicionar biblioteca**. O app procura em subpastas. Use o menu de cada faixa para apontar o arquivo correto.
4. Quando tiver autorização para baixar uma gravação do YouTube, mantenha **Buscar no YouTube** ativo e prepare o set. A busca é automática: o app compara título, artista, versão e duração, reformula a consulta se necessário e tenta até três resultados compatíveis quando um vídeo falha. O link manual no menu da faixa é opcional. Confira remixes e edições antes de tocar.
5. Escolha **WAV** ou **MP3**, confira a pasta em **Salvar em** e inicie a exportação. O botão **Selecionar** limita o lote. Cada execução cria uma pasta nova.

**Abrir pasta do set** mostra os resultados. Mantenha a playlist e os arquivos de áudio juntos ao copiar para outro dispositivo. Em caso de falha, filtre **Pendentes**, corrija as fontes e selecione as faixas a processar.

Com **Usar faixas salvas** ativo, novas exportações reaproveitam os arquivos disponíveis nesta sessão. Você pode trocar de WAV para MP3 sem baixar novamente. Para buscar outra cópia, desative essa opção ou escolha uma nova fonte no menu da faixa.

| Controle | Uso |
| --- | --- |
| Capa da faixa | Reproduzir um arquivo local disponível |
| Forma de onda | Ir a outro ponto da música |
| BPM, duração e título | Ordenar a visualização sem mudar a sequência da exportação |
| Lápis ao lado do título | Renomear a pasta do set nesta sessão |
| Tecla / | Focar a busca |
| Tecla de espaço | Tocar ou pausar quando o foco estiver fora dos controles |

## Entradas e qualidade

**CSV** funciona sem login. Use UTF-8 com as colunas Título e Artista. Duração (ms), BPM e Spotify são opcionais. A coluna BPM mostra valores fornecidos pela lista. O app não calcula BPM automaticamente. O exemplo contém apenas metadados fictícios.

**Spotify** fornece os metadados. A importação sem login lê a lista exibida pelo player público do Spotify. O conteúdo pode ser parcial ou indisponível. Confira a contagem e use CSV se necessário. Para conectar uma conta e acessar playlists privadas, crie um app pessoal de Web API no [painel do Spotify](https://developer.spotify.com/dashboard). Registre `http://127.0.0.1:8765/callback` como URI de redirecionamento. Em **Conectar Spotify**, informe apenas o Client ID. A criação de app pessoal pode exigir uma conta Premium. O acesso de leitura depende das permissões da [API de playlists](https://developer.spotify.com/documentation/web-api/reference/get-playlists-items). Para listas de outras contas acessíveis pela API, a comparação é local.

**Áudio** vem de arquivos locais ou do YouTube. WAV de uma fonte comprimida preserva o áudio decodificado, sem recuperar detalhes perdidos. A conversão de áudio online usa PCM de 24 bits ou MP3 a 320 kbps. MP3s locais já existentes são copiados sem nova compressão no modo MP3. A opção de MP3 alternativo cobre falhas de conversão. Uma fonte inacessível pode continuar pendente.

Use apenas conteúdo que tenha autorização para salvar e observe os termos dos serviços. A disponibilidade de vídeos e formatos varia. O projeto é independente do Spotify e do YouTube.

## Privacidade e desenvolvimento

O servidor escuta apenas em `127.0.0.1:8765`. A interface usa uma chave temporária. Feche a aba para liberar a porta após aproximadamente 90 segundos sem atividade, quando não houver trabalho em curso.

- [Dados locais, serviços externos e relato de problemas](SECURITY.md)
- [Instalação a partir do código, testes e compilação](CONTRIBUTING.md)
- [Componentes e licenças de terceiros](docs/THIRD_PARTY.md)
