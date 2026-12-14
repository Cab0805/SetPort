# Privacidade do site

O site recebe os arquivos escolhidos no navegador e os processa no servidor. Cada navegador possui um cookie aleatório HttpOnly e uma área de trabalho independente. A API e os uploads exigem a origem configurada e uma chave temporária. O cookie usa Secure quando a origem é HTTPS. URLs de áudio e downloads só funcionam na sessão que os criou.

Títulos, artistas e versões podem ser enviados ao YouTube quando a busca estiver ativa. Capas são carregadas do Spotify. Tokens Spotify ficam na memória da sessão. O Client ID público é lembrado no navegador. Nenhum pedido do navegador pode selecionar um caminho do sistema de arquivos do servidor.

Os uploads aceitam áudio validado e têm limite de 50 MB por arquivo e 256 MB por sessão. Sessões inativas são limpas após três horas; o processo de limpeza roda a cada minuto e também no acesso ao serviço. Downloads são ZIPs montados apenas a partir do resultado da sessão. Não há banco de dados persistente de contas ou playlists.

A instalação deve usar HTTPS, Host preservado e SETPORT_ORIGIN definido explicitamente. Configure acesso e limites de tráfego no proxy para o público da instalação. O limite de sessões é uma proteção inicial de recursos, não uma autenticação de usuários. O site não deve ser apresentado como armazenamento permanente: baixe os resultados antes de sair.

## Aplicativo local anterior

# Privacidade e segurança

O SetPort inicia um servidor HTTP local no endereço de loopback. A aba recebe uma chave de sessão aleatória. As operações exigem a origem do aplicativo e a chave no cabeçalho. A pré-escuta libera um endereço temporário referente à faixa escolhida. Evite compartilhar endereços locais e logs de rede.

| Dado | Onde é usado |
| --- | --- |
| Client ID | Identificador público do aplicativo Spotify, salvo no armazenamento local do navegador para facilitar a próxima conexão |
| Token de acesso | Memória do processo, durante a autorização de leitura com PKCE |
| Título e artista | Busca no YouTube se a fonte online estiver ativa e a faixa precisar de pesquisa |
| Capas | Carregadas pelo navegador a partir dos servidores de imagens do Spotify, quando disponíveis |
| Arquivos de áudio | Lidos e gravados no computador. A pré-escuta usa a conexão local |
| Relatório | A pasta exportada pode conter nomes, links, metadados e caminhos relativos das músicas |

Para usar apenas arquivos locais, importe CSV e desative a busca no YouTube. Para desconectar o Spotify, use **Desconectar**. Limpe os dados do site local se também quiser apagar o Client ID.

## Relatar um problema

Use a área **Security** do repositório para comunicação privada quando disponível. Se não houver esse canal, abra uma issue solicitando um contato privado sem incluir detalhes da falha. Para bugs de interface, informe a versão e o tamanho da janela. Use arquivos de teste. Remova nomes de usuário, links pessoais, tokens, cookies e Client Secrets.
