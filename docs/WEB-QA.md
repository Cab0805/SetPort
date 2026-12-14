# Validação do SetPort como site

A entrada web é `src/web.py`. O visitante usa o navegador para importar metadados, enviar áudio, ouvir os arquivos processados e baixar um ZIP. Não há executável nem dependências a instalar no computador do visitante.

## Funcionalidades verificadas

- Importação de CSV e TSV, inclusive UTF-8 com BOM, acentos, vários artistas e durações.
- Upload de biblioteca e vinculação por faixa, com validação real do áudio.
- Reprodução HTTP dos arquivos exportados.
- Conversão MP3 real com FFmpeg e download ZIP com músicas, M3U8 e CSV.
- Ordem original, seleção, filtros, ordenação e reaproveitamento de arquivos.
- Sessões independentes: outro navegador não consegue obter o áudio ou o ZIP da primeira sessão.
- Rejeição de origem externa, uploads inválidos, índices inválidos e operações de seleção de caminhos nativos.
- Limpeza de sessão expirada e preservação do fluxo de autenticação PKCE com callback do site.
- Animações de entrada do resumo e dos diálogos, feedback de seleção e relógio durante o processamento; preferência por movimento reduzido respeitada.

Suíte final: **44 testes aprovados**, com cobertura de **85%**. Ruff, mypy e verificações de sintaxe JavaScript aprovados. Três novos cenários de navegador fazem upload, convertem e baixam listas de jazz, house e rock com áudio sintético.

## Testes com playlists reais

Os metadados foram lidos ao vivo pela conexão Spotify, com paginação completa. Os testes do site importaram esses metadados por CSV, conferindo todos os títulos, durações e a ordem, além de filtros, seleção e layout em 320, 390, 768 e 1440 px.

As três playlists somaram 266 faixas. A importação e a interação passaram sem erros de JavaScript. Os testes usaram metadados de faixas. Os dados de teste das playlists pessoais ficam fora do repositório.

O app avisa quando o usuário cola dois links juntos. O login real do Spotify no site precisa ser validado com uma conta e um Client ID configurado.

## Ambiente e limites

A imagem Docker foi construída e o runtime Node 22, o módulo web e o FFmpeg foram verificados nela. A criação do container HTTP de QA esgotou o disco do Docker rootless com driver VFS deste ambiente. As imagens e o cache criados nesta tarefa foram removidos, e o site foi iniciado diretamente com as mesmas dependências Python, com resposta HTTP 200 na porta 3000. O fluxo completo de upload/conversão/ZIP foi verificado pelo servidor Python nos testes, não dentro do container em execução.

A busca real no YouTube foi tentada com repertórios de Miles Davis, Michael Jackson e Daft Punk. As três consultas foram recusadas pelo proxy do ambiente (túnel HTTP 403). Os testes de seleção, candidatos alternativos e tratamento de falhas são aprovados com respostas simuladas; não há confirmação de download real do YouTube nesta rede.

O endereço de preview do ambiente é autenticado pelo ChatGPT e temporário. Não é uma publicação pública permanente. O site precisa de hospedagem que execute Python/FFmpeg; uma hospedagem puramente estática não entrega o processamento de áudio. O visitante final não instala Python, Node, Docker ou FFmpeg: todas essas dependências ficam no servidor.
