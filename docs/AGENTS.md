# AGENTS.md — TechControl

## Contexto e fontes
Projeto acadêmico de Análise de Sistemas: assistência técnica de computadores e notebooks, com ordens de serviço e estoque. Integrantes: João Gabriel, João Pedro e Otávio. Otávio é iniciante e responsável pela implementação, telas, decisões técnicas e conclusão. Explique comandos, arquivos alterados, como executar e como testar em português brasileiro.

Fonte principal: `docs/AS_TrabalhoFinal_TechControl_Integrado.docx`, versão integrada de 39 páginas. Consulte as seções 2 e 3.1.4 antes de implementar cada operação. Os PDFs do professor devem ficar em `docs/` se disponíveis. O Markdown de conferência enviado pelo grupo ainda não foi recebido nesta conversa; quando estiver disponível, leia e reconcilie suas observações antes de fechar as decisões. Não trate divergências como resolvidas sem validação.

## Escopo e limites
Cadastro de usuários, clientes, equipamentos e peças; OS, diagnóstico, orçamento, decisão, reparo, movimentações de estoque, pagamento registrado, recibo simples, entrega e relatórios. Fora de escopo: venda avulsa, nota fiscal oficial, cobrança bancária, contabilidade completa, múltiplas filiais, e-commerce e integrações externas. Cliente não acessa o sistema. Atendente e Técnico possuem permissões distintas; Administrador acumula ambas e administra peças, usuários, cancelamentos e relatórios. Autorize também no servidor, não só na interface.

## Proposta técnica (a confirmar)
Aplicação web local com Python 3, Flask, Jinja/HTML, CSS e JavaScript simples, SQLite. Separe rotas/interfaces, serviços/controladores de negócio, domínio e DAOs. Use o módulo sqlite3 com consultas parametrizadas, foreign_keys habilitadas em cada conexão, migrações ou inicialização não destrutiva e transações explícitas. SQLite não possui SELECT FOR UPDATE; para escritas críticas use BEGIN IMMEDIATE e revalidação dentro da transação, com tratamento de falha/concorrência. Valores monetários em centavos inteiros, não float. Senhas com hash adaptativo e salt (Werkzeug ou equivalente); nunca armazenar senha clara nem segredos no repositório. Use proteção CSRF para formulários de alteração, sessão segura e validação de entradas. Crie dados de demonstração fictícios, sem dados reais; documente a criação do primeiro administrador. As escolhas são propostas, não exigências de linguagem do professor.

## Requisitos e rastreabilidade
A relação abaixo sintetiza a documentação integrada (p. 4–9). Preserve os identificadores.

### Funcionais
- **RF01** — Clientes: incluir, consultar, alterar, excluir quando permitido, desativar e listar.
- **RF02** — Equipamentos: cadastrar, consultar e atualizar; vínculo com cliente.
- **RF03** — Peças: incluir, consultar, alterar, desativar e listar com saldo visível.
- **RF04** — Abrir OS com cliente, equipamento, defeito e atendente.
- **RF05** — Consultar OS por número, cliente e situação, incluindo histórico.
- **RF06** — Registrar diagnóstico e falhas.
- **RF07** — Elaborar orçamento de serviços e peças, calcular total.
- **RF08** — Registrar aprovação/recusa, data, responsável e situação da OS.
- **RF09** — Iniciar/retomar reparo, registrar execução e consumo com baixa.
- **RF10** — Registrar entrada e histórico da movimentação.
- **RF11** — Cancelar OS com motivo e responsável.
- **RF12** — Concluir ou encerrar sem reparo; registrar entrega e preservar resultado.
- **RF13** — Registrar pagamento, valor, forma e data.
- **RF14** — Gerar recibo simples de pagamento existente.
- **RF15** — Relatórios de OS por período/situação, concluídos, movimentos e saldo.
- **RF16** — Autenticar com login e senha e identificar perfil.
- **RF17** — Administrar usuários: incluir, consultar, alterar, desativar, listar e atribuir perfil.

### Não funcionais
- **RNF01** — Menus/campos identificados, obrigatórios marcados, mensagens de erro e confirmação.
- **RNF02** — Permissões por perfil; usuário inativo não acessa.
- **RNF03** — Persistência de todas as entidades após reiniciar.
- **RNF04** — Consulta local de OS em até 3 s com base de até 1000 ordens; medir e registrar, sem inventar resultado.
- **RNF05** — Alterações relacionadas atômicas em transações.
- **RNF06** — Senha com hash e salt, sem texto claro.
- **RNF07** — Datas dd/mm/aaaa, horas hh:mm e moeda brasileira nas interfaces.

### Regras de negócio
- **RN01** — Reparo apenas após aprovação.
- **RN02** — Quantidades positivas; saída não ultrapassa saldo.
- **RN03** — Baixa só após confirmação, sem duplicidade.
- **RN04** — Cancelamento exclusivo de admin, antes do início, sem consumo e OS não encerrada.
- **RN05** — Recusa: sem reparo e sem cobrança de diagnóstico.
- **RN06** — Reparo inviável: motivo obrigatório, sem cobrança pelo serviço; preservar consumo.
- **RN07** — Entrega de reparo concluído com cobrança exige pagamento.
- **RN08** — Não excluir cliente/equipamento com OS; conservar OS encerrada.
- **RN09** — Itens com quantidade positiva, valor unitário >= 0; total = soma dos subtotais.
- **RN10** — Saldo só muda via entrada/saída vinculada à peça e origem.
- **RN11** — Um único pagamento integral igual ao orçamento aprovado, para OS concluída com cobrança.
- **RN12** — Somente admin gerencia usuários; sem exclusão física.
- **RN13** — Preservar pelo menos um admin ativo; bloquear desativação/rebaixamento do último.
- **RN14** — Login único.
- **RN15** — No máximo um orçamento pendente por OS; decisão só enquanto pendente.
- **RN16** — Equipamento da OS deve pertencer ao cliente selecionado.

### Casos de uso (referência da tabela 6)
| UC | Caso | Atores | RF |
|---|---|---|---|
| UC01 | Cadastrar cliente | Atendente, Administrador | RF01 |
| UC02 | Consultar cliente | Atendente, Administrador | RF01 |
| UC03 | Alterar cliente | Atendente, Administrador | RF01 |
| UC04 | Excluir cliente | Atendente, Administrador | RF01 |
| UC05 | Manter equipamentos | Atendente, Administrador | RF02 |
| UC06 | Manter peças | Administrador | RF03 |
| UC07 | Abrir ordem de serviço | Atendente, Administrador | RF04 |
| UC08 | Consultar ordens de serviço | Atendente, Técnico, Administrador | RF05 |
| UC09 | Registrar diagnóstico | Técnico, Administrador | RF06 |
| UC10 | Elaborar orçamento | Técnico, Administrador | RF07 |
| UC11 | Registrar decisão do orçamento | Atendente, Administrador | RF08 |
| UC12 | Registrar execução do reparo | Técnico, Administrador | RF09 |
| UC13 | Registrar consumo de peça | Técnico, Administrador | RF09 |
| UC14 | Registrar entrada de peça | Atendente, Administrador | RF10 |
| UC15 | Registrar movimentação de estoque | Participantes de UC13 e UC14 (caso incluído) | RF09, RF10 |
| UC16 | Cancelar ordem de serviço | Administrador | RF11 |
| UC17 | Concluir reparo | Técnico, Administrador | RF12 |
| UC18 | Registrar impossibilidade de reparo | Técnico, Administrador | RF12 |
| UC19 | Registrar pagamento | Atendente, Administrador | RF13 |
| UC20 | Registrar entrega de equipamento | Atendente, Administrador | RF12 |
| UC21 | Emitir recibo | Atendente, Administrador | RF14 |
| UC22 | Consultar relatórios | Administrador | RF15 |
| UC23 | Autenticar-se | Atendente, Técnico, Administrador | RF16 |
| UC24 | Manter cadastro de usuários | Administrador | RF17 |

## Domínio e persistência
A seção 3.2 apresenta 15 classes: Usuario, Cliente, Equipamento, OrdemServico, Diagnostico, Orcamento, ItemOrcamento (abstrata), RegistroExecucao, Peca, MovimentacaoEstoque (abstrata), EntradaEstoque, SaidaEstoque, Pagamento, ItemServico, ItemPecaOrcamento. Classes abstratas podem ser mapeadas por tabelas com discriminador, desde que documentado o mapeamento e mantidas as restrições das especializações. Não confundir classe de domínio com tabela obrigatória. Preserve os vínculos da seção 3.2: cliente/equipamento/OS, abertura e cancelamento por usuário, diagnóstico 0..1 por OS, orçamentos 0..* por OS, itens de orçamento (ao menos um; uma linha consolidada por peça), execução 0..* por OS, pagamento 0..1, movimento por peça e responsável, saída vinculada à OS. Registre data e responsável pela decisão de orçamento, diagnóstico, execução, pagamento e movimentação. Use constraints de unicidade para login, código de peça, pagamento por OS, chave de operação e orçamento pendente por OS. Proteja último admin e exclusões na mesma transação da alteração. Cadastre peça com saldo zero, sem edição direta do saldo.

## Fluxo de OS e pontos a alinhar
Estados: Aberta, Em diagnóstico, Aguardando aprovação, Aguardando reparo, Aguardando peça, Em reparo, Concluída, Recusada, Cancelada, Sem reparo, Entregue. Preserve resultado, data de início, motivo de encerramento e data de entrega. Aprovação consulta estoque sem baixa ou reserva. UC12 verifica peças ainda necessárias (consumo confirmado deve ser considerado) e inicia/retoma com registro de atividade; não sobrescreve a data original de início. UC13 registra saída apenas para OS em reparo, após validação inicial, confirmação e revalidação dentro de transação (UC15). Idempotência pela chave de operação e unicidade no banco. Se houver falta de peça necessária, o texto do UC13 prevê encaminhamento pelo UC12, não baixa nem troca automática de estado por quantidade inválida. UC14 repõe estoque; UC12 é responsável pela retomada. UC18 admite Em reparo ou Aguardando peça desde que o reparo tenha começado. Pagamento mantém a OS Concluída; entrega muda para Entregue e preserva resultado anterior. Orçamento recusado, cancelado, sem reparo e reparo de valor zero seguem sem pagamento.

### Divergências observadas no Word (confirmar com grupo)
- UC13 textual (p.18) tem oito passos; o diagrama de sequência (p.33) usa outro agrupamento e põe a confirmação antes da validação inicial. Ajustar sequência e comunicação juntas, mantendo números correspondentes; implementar a validação antes de confirmar e revalidação atômica depois.
- UC13 textual encaminha espera de peça via UC12; sequência/comunicação chamam aguardarPeca diretamente. Não alterar silenciosamente o fluxo: alinhar com o grupo.
- Diagrama de estados (p.35) não mostra a transição de Aguardando peça com reparo iniciado para Sem reparo, prevista em UC18. A retomada pré-início também precisa ser harmonizada com UC12, que registra início/retomada e situação Em reparo após confirmação. Não automatizar retomada só por entrada de estoque.
- Diagrama de atividades (p.36) simplifica cancelamento em um ponto; RN04 permite em outros estados elegíveis antes do reparo. A aplicação deve validar RN04 no servidor.
- Validar nomes de métodos e guardas antes de fechar as figuras. Não editar o Word ou os diagramas do grupo sem autorização. Apresente divergências adicionais antes de mudar requisitos.

## Entregas acadêmicas e ordem de trabalho
1. Inspecionar os arquivos e propor plano incremental; não sobrescrever trabalho existente. Confirmar tecnologias e divergências com o grupo.
2. Criar estrutura Flask, README, ambiente virtual, dependências e teste de execução local.
3. Construir banco de dados, inicialização segura, testes de constraints; implementar login e perfis, depois cadastros, OS, orçamento, reparo/estoque, fechamento/pagamento, recibos e relatórios. Validar permissões e regras no servidor a cada fase.
4. Seção 4: no mínimo três telas reais/representativas: cadastro ou registro (ex.: UC01), consulta/listagem (UC08) e relatório/painel (UC22). Preferir também UC11 e UC13 para demonstrar os diagramas. Cada figura numerada a partir de 9 (provisório) com legenda, fonte e parágrafo ligando campos e ações aos passos de UC, RF/RNF/RN e classes. Não mostrar campos de domínio incompatíveis com a modelagem.
5. Seção 5: tabela Decisão | Escolha | Justificativa. Justificar arquitetura, execução local, persistência, autenticação, interface e integridade por RNF, restrição de contexto ou diagrama, não apenas familiaridade. Registrar escolhas realmente implementadas.
6. Testar sucesso e falhas: login inativo, permissões, último admin, login duplicado, vínculo cliente/equipamento, exclusão com histórico, orçamento pendente duplicado, recusa, reparo sem aprovação, quantidades inválidas, saldo insuficiente, concorrência e idempotência, rollback, cancelamento indevido, reparo inviável, pagamento divergente/duplicado, entrega sem pagamento, persistência e consulta com 1000 OS. Usar banco temporário nos testes. Registrar resultados reais e limitações.
7. Seção 6: resultados em relação aos objetivos, desafio com exemplo concreto de decisão revista, contribuição e possibilidades de evolução. Redigir após testes, sem alegar resultados não medidos. Entregar código executável/instruções separadamente do DOCX, com dados fictícios. Registrar apoio de IA segundo as orientações do grupo e professor.

## Modo de colaboração
Trabalhar em incrementos pequenos, explicar o que mudou, executar testes após cada incremento e registrar pendências. Nunca pedir acesso irrestrito ao computador. Antes de executar ações destrutivas, explicar e pedir autorização. Não publicar credenciais, arquivos pessoais ou dados reais. Se um requisito não estiver implementado, marque como pendente; não declare o sistema completo. Referências do professor: enunciado oficial, modelo da biblioteca (p.19–21) e materiais teóricos.
