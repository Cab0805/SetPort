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
