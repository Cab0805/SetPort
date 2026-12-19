# Revisão de design e testes — 13/12/2026

## Direção visual

- Produto: preparação de sets de DJ a partir de Spotify ou CSV, com busca de áudio, reprodução local e exportação ordenada.
- Caráter: preciso, sóbrio, musical.
- Mundo: acervo de discos e ferramentas de preparação de um DJ.
- Momentos: capa do set e posição real da reprodução na forma de onda; o restante da interface fica discreto.
- Assinatura: numeração das faixas e sequência original preservada no lote.

A revisão usa a skill [Unslop de Damir Sokolovsky (@heydamir)](https://github.com/heydamir/unslop), CC BY 4.0, revisão `896748a3220f50b16070b065941d9abba9e9b4f3`. A cópia foi instalada no ambiente Cloud em `.agents/skills/unslop`; é uma ferramenta local de trabalho, fora do pacote distribuído. Não foi possível verificar qual distribuição está instalada na máquina pessoal do usuário.

## Auditoria e aplicação da Unslop

Polimento da identidade existente, mantendo DM Sans, logo, laranja, conteúdo e ordem das seções.

1. Espaçamento: capa reduzida de 168 para 112 px no desktop, margens mais regulares e agrupamento das três etapas de exportação.
2. Cor: removidos o brilho radial do resumo e o gradiente da faixa atual; capas sem imagem usam neutros em vez de cores arbitrárias.
3. Ícones: preservado o conjunto SVG local e as marcas dos serviços; não foram adicionadas bibliotecas nem imagens geradas.
4. Texto: a tela inicial explica como importar, buscar e exportar; a busca no YouTube é apresentada como automática e o link manual como opção.
5. Tipografia: títulos menos pesados, rótulos em caixa normal, sem espaçamento negativo em texto pequeno e contagens discretas.
6. Layout: a lista ganha prioridade sobre a capa; o painel conserva formato, fontes e destino nessa ordem.
7. Detalhes: botões de abrir pasta tornam-se secundários; os estados de progresso, erro e sucesso ficam distintos.
8. Visual: preservada a capa de disco própria do SetPort, sem adicionar decoração externa; as capturas usam dados e áudio sintéticos.
9. Movimento: preservado feedback de controles, removida a transição de largura do progresso e respeitada a preferência por movimento reduzido.

## Falhas corrigidas

| Fluxo | Antes | Agora | Evidência |
| --- | --- | --- | --- |
| Busca automática | Apenas uma consulta e um candidato eram usados | Segunda consulta quando não há correspondência; até três candidatos compatíveis, sem repetir IDs, com temporários isolados | `test_search_retries_without_audio_suffix`, `test_automatic_search_tries_next_recording` |
| Acompanhamento da exportação | Uma falha de comunicação interrompia as atualizações | A interface retoma a consulta de estado | `test_browser`, com uma requisição abortada |
| Erro ao gravar | O painel sumia e restava um aviso temporário | A falha permanece no painel e permite nova tentativa | `test_automatic_youtube_and_export_failure` |
| Formato inválido | A validação ocorria no processamento após limpar o resultado anterior | A solicitação é rejeitada antes de alterar o estado | `test_invalid_export_does_not_clear_results` |
| Cancelamento na busca | Podia continuar para a próxima etapa após terminar a consulta | O cancelamento é verificado antes de obter o áudio | `test_cancel_during_automatic_search` |

O vídeo manual continua sendo respeitado, e itens restritos não são repetidos em formatos diferentes. A escolha automática mantém os filtros de artista, título, versão, duração e disponibilidade. Não relaxa a correspondência para salvar qualquer resultado.

## Verificação

- Suíte completa: **38 testes aprovados**, com Chromium headless, conversões reais com FFmpeg e respostas simuladas dos provedores.
- Cobertura: **85%** no total; limite do projeto: 80%.
- Ruff, mypy com alvo Windows, sintaxe dos dois arquivos JavaScript e `pip check`: aprovados.
- Interface: larguras de 320, 390, 768, 1024 e 1440 px; verificações de transbordamento, importação, seleção, filtros, reprodução, exportação e estados de falha.
- Capturas geradas pela suíte em `src/evidence/`: `first-run.png`, `wide.png`, `narrow.png`, `youtube-auto.png` e `export-error.png`.

## Limites da validação

Uma busca real com yt-dlp foi tentada, sem download de mídia. O proxy deste ambiente recusou a conexão ao YouTube com HTTP 403. Os testes comprovam o fluxo e as alternativas de seleção com respostas simuladas; não comprovam acesso ao serviço real nesta rede.

O ambiente é Linux com Python 3.12. O executável Windows e as janelas nativas de seleção precisam ser validados no Windows; os testes de interface simulam a seleção de arquivos. Não foi gerado nem publicado um novo executável.
