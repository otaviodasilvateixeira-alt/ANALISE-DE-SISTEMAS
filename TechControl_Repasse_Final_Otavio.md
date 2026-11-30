# TechControl — Repasse Final — Otávio

Versão consolidada desta revisão: 30/11/2026. Documento destinado à conferência da integração.

## 1. Resumo da implementação
### Tecnologias
- Python 3.14.5 no ambiente usado; Flask 3.1.3; Jinja/HTML; CSS; JavaScript básico; SQLite 3; unittest; Werkzeug para senha; Git.
- Dependência declarada: Flask==3.1.3.
### Arquitetura realmente implementada
O sistema é uma aplicação Flask monolítica local. `app.py` concentra rotas, autorização, validações e regras; `templates/` contém Jinja/HTML; `static/css/` contém estilo; `database/` contém conexão, schema e inicialização. Não há serviços/DAOs separados nem API REST independente. O banco é acessado por `sqlite3` com chaves estrangeiras em cada conexão.
### Banco
Tabelas principais: usuario, cliente, equipamento, peca, ordem_servico, diagnostico, orcamento, item_servico, item_peca_orcamento, registro_execucao, movimentacao_estoque e pagamento. `ItemOrcamento` e `MovimentacaoEstoque` são especializações conceituais representadas por tabelas/views concretas. Há índices em situação/cliente/movimentações e constraints/trigger de vínculo e subtotal.
### Funcionalidades implementadas
Login por perfil; usuários; clientes/equipamentos; peças e entradas; abertura e consulta de OS; diagnóstico; orçamento com itens; aprovação/recusa; início/retomada; consumo e histórico; conclusão/impossibilidade; cancelamento; pagamento/recibo/entrega; relatórios; persistência local.
### Não implementadas ou incompletas
Não há CSRF, concorrência distribuída, implantação em produção, integração fiscal/bancária, API externa, controle formal centralizado de estados, testes reais de dois processos concorrentes ou proteção endurecida contra segredos. Não há separação física em camadas de serviços/DAOs. Não há evidência verificável dos oito diagramas UML nesta cópia; portanto a integração UML fica limitada ao MD de conferência disponível.
### Correções principais
Foram implementados itens múltiplos de orçamento, peças/saldo/movimentação, chave única de consumo, revalidação transacional, histórico de execução, vínculo de equipamento, formatação BR e parte das transições. Operações duplicadas no `app.py` permanecem.
### Testes
Execução detalhada em 30/11/2026: 40 testes aprovados em 8,588 s. A consulta de 1.000 ordens deste último relatório levou 0,001607 s; medição válida somente no ambiente usado.
### Limitações
Protótipo local, secret key fixa de desenvolvimento, sem HTTPS/CSRF, SQLite local e sem testes concorrentes. A entrega funcional não depende necessariamente desses itens, mas produção exigiria evoluções.

## 2. Conferência dos requisitos
### Requisitos funcionais
| Item | Descrição | Situação | Evidência/observação |
|---|---|---|---|
| RF01 | Clientes: incluir, consultar, alterar, excluir permitido, desativar e listar | Atendido | UC01–UC04; telas clientes/detalhe/edição |
| RF02 | Equipamentos: cadastrar, consultar, atualizar e vincular ao cliente | Atendido | UC05; telas equipamentos e detalhe |
| RF03 | Peças: incluir, consultar, alterar, desativar e listar com saldo | Atendido | UC06; tela estoque |
| RF04 | Abrir OS com cliente, equipamento, defeito e atendente | Atendido | UC07; /ordem/nova |
| RF05 | Consultar OS por número, cliente e situação com histórico | Atendido | UC08; /ordens e detalhe |
| RF06 | Registrar diagnóstico e falhas | Atendido | UC09 |
| RF07 | Orçamento de serviços e peças e cálculo do total | Atendido | UC10; itens múltiplos em centavos |
| RF08 | Aprovação/recusa com data, responsável e situação | Atendido | UC11 |
| RF09 | Iniciar/retomar reparo, execução e consumo com baixa | Atendido | UC12 e UC13 |
| RF10 | Entrada e histórico de movimentação | Atendido | UC14 e UC15 |
| RF11 | Cancelar OS com motivo e responsável | Atendido | UC16 |
| RF12 | Concluir ou encerrar sem reparo; entrega e preservação do resultado | Atendido | UC17, UC18 e UC20 |
| RF13 | Registrar pagamento, valor, forma e data | Atendido | UC19 |
| RF14 | Gerar recibo simples de pagamento existente | Atendido | UC21 |
| RF15 | Relatórios por período/situação, concluídos, movimentos e saldo | Atendido | UC22 |
| RF16 | Autenticar login/senha e identificar perfil | Atendido | UC23 |
| RF17 | Administrar usuários, perfil e desativação | Atendido | UC24 |
### Requisitos não funcionais
| Item | Descrição | Situação | Evidência/observação |
|---|---|---|---|
| RNF01 | Menus/campos identificados, obrigatórios, mensagens e confirmação | Atendido | Campos, flash e validações no Flask |
| RNF02 | Permissões por perfil e bloqueio de usuário inativo | Atendido | Decoradores no servidor e login ativo |
| RNF03 | Persistência das entidades após reiniciar | Atendido | SQLite em arquivo, testes de persistência |
| RNF04 | Consulta local de até 1.000 OS em até 3 s | Atendido | Medido em 0,001607 s na execução detalhada |
| RNF05 | Alterações relacionadas atômicas em transações | Parcialmente atendido | BEGIN IMMEDIATE/commit/rollback em estoque e decisão; outras operações não estão uniformemente envolvidas |
| RNF06 | Senha com hash e salt | Atendido | Werkzeug; check_password_hash/generate_password_hash |
| RNF07 | Datas dd/mm/aaaa, horas hh:mm e moeda brasileira | Atendido | Filtros data_br e moeda_br |
### Regras de negócio
| Item | Descrição | Situação | Evidência/observação |
|---|---|---|---|
| RN01 | Reparo somente após aprovação | Atendido | Orçamento aprovado obrigatório em início/reparo |
| RN02 | Quantidades positivas e saída não superior ao saldo | Atendido | Validações e constraints |
| RN03 | Baixa após confirmação e sem duplicidade | Atendido | Confirmação, chave única e BEGIN IMMEDIATE |
| RN04 | Cancelamento apenas administrador, antes do início, sem consumo e não encerrada | Atendido | Validação no servidor |
| RN05 | Recusa sem reparo e sem cobrança de diagnóstico | Atendido | Resultado recusado e nenhum pagamento permitido |
| RN06 | Reparo inviável com motivo, sem cobrança, preservando consumos | Atendido | Sem reparo exige início e motivo |
| RN07 | Entrega concluída com cobrança exige pagamento | Atendido | Entrega bloqueada sem pagamento |
| RN08 | Não excluir cliente/equipamento com OS; conservar histórico | Atendido | Exclusão bloqueada com histórico |
| RN09 | Itens positivos, valor >=0 e total pelos subtotais | Atendido | Validação e duas tabelas de itens |
| RN10 | Saldo somente por entrada/saída ligada à peça e origem | Atendido | Movimentação vinculada, entrada/saída |
| RN11 | Pagamento integral único para OS concluída com cobrança | Atendido | Chave única no banco e validação do valor |
| RN12 | Somente administrador gerencia usuários, sem exclusão física | Atendido | Perfil e desativação |
| RN13 | Preservar pelo menos um administrador ativo | Atendido | Bloqueio de desativação/rebaixamento do último |
| RN14 | Login único | Atendido | UNIQUE e validação |
| RN15 | Um orçamento pendente e decisão única | Atendido | Índice parcial e atualização pendente |
| RN16 | Equipamento da OS pertence ao cliente | Atendido | Validação de rota e trigger SQLite |
### Casos de uso
| Item | Descrição | Situação | Evidência/observação |
|---|---|---|---|
| UC01 | Cadastrar cliente | Atendido | RF01 |
| UC02 | Consultar cliente | Atendido | RF01 |
| UC03 | Alterar cliente | Atendido | RF01 |
| UC04 | Excluir cliente | Atendido | RF01 |
| UC05 | Manter equipamentos | Atendido | RF02 |
| UC06 | Manter peças | Atendido | RF03 |
| UC07 | Abrir OS | Atendido | RF04 |
| UC08 | Consultar OS | Atendido | RF05 |
| UC09 | Registrar diagnóstico | Atendido | RF06 |
| UC10 | Elaborar orçamento | Atendido | RF07 |
| UC11 | Registrar decisão do orçamento | Atendido | RF08 |
| UC12 | Registrar execução do reparo | Atendido | RF09 |
| UC13 | Registrar consumo de peça | Atendido | RF09 |
| UC14 | Registrar entrada de peça | Atendido | RF10 |
| UC15 | Registrar movimentação de estoque | Atendido | Incluído pela UC13/UC14 |
| UC16 | Cancelar OS | Atendido | RF11 |
| UC17 | Concluir reparo | Atendido | RF12 |
| UC18 | Registrar impossibilidade | Atendido | RF12 |
| UC19 | Registrar pagamento | Atendido | RF13 |
| UC20 | Registrar entrega | Atendido | RF12 |
| UC21 | Emitir recibo | Atendido | RF14 |
| UC22 | Consultar relatórios | Atendido | RF15 |
| UC23 | Autenticar-se | Atendido | RF16 |
| UC24 | Manter usuários | Atendido | RF17 |

### Conferência dos problemas identificados
| Problema | Situação | Evidência |
|---|---|---|
| Operações duplicadas no app.py | Não corrigido | Continuam caminhos legados e dedicados em detalhe_ordem e rotas específicas para várias ações. |
| Orçamentos com múltiplos itens | Corrigido | O orçamento processa listas de serviço/peça e cria os itens correspondentes. |
| Gerenciamento de peças | Corrigido | Cadastro, edição, desativação, saldo zero inicial e entrada. |
| Confirmação e revalidação do consumo | Corrigido | Validação inicial e BEGIN IMMEDIATE revalidam estado, chave e saldo. |
| Geração automática da chave de operação | Parcialmente corrigido | O acao=consumir_peca da tela gera UUID; a rota dedicada exige chave fornecida. |
| Histórico das atividades do reparo | Corrigido | registro_execucao persiste início/retomada/conclusão/impossibilidade. |
| Preservação dos vínculos dos equipamentos | Corrigido | Trigger e validação impedem vínculo de equipamento a outro cliente. |
| Formatação brasileira de datas e valores | Corrigido | Filtros data_br e moeda_br. |
| Controle das transições de estado da OS | Parcialmente corrigido | Principais estados estão controlados; não existe máquina de estados formal única e há ações legadas paralelas. |

## 3. Capturas da Seção 4
- Figura 9 — `capturas_telas/Figura_09_Abertura_OS.png` — tela `/ordem/nova`, login administrativo.
- Figura 10 — `capturas_telas/Figura_10_Consulta_OS.png` — tela `/ordens`.
- Figura 11 — `capturas_telas/Figura_11_Relatorios.png` — tela `/relatorios`, perfil administrador.

## 4. Contexto UML disponível
A cópia contém o MD de conferência dos oito diagramas, mas não os arquivos-fonte editáveis nem as imagens reais dos diagramas. O MD registra 24 UCs, 15 classes, cenários, correções propostas e divergências em UC11/UC13/estados/atividades. Recomenda-se conferir o DOCX integrado antes da integração final. Não foram alterados requisitos ou inventadas correções UML não verificadas.

## 5. Execução e arquivos
```powershell
.\.venv-1\Scripts\python.exe -m database.init_db
.\.venv-1\Scripts\python.exe -m database.seed_demo
.\.venv-1\Scripts\python.exe app.py
$env:PYTHONWARNINGS="ignore"
.\.venv-1\Scripts\python.exe -m unittest discover -s tests -q
```

## 6. Pendências
- Remover ou unificar operações duplicadas em `app.py`, preferencialmente separando rotas legadas e dedicadas.
- Padronizar geração de chave automática em toda a interface de consumo.
- Centralizar uma máquina de estados de OS em uma única regra de aplicação.
- Implementar CSRF e proteção de cookies em ambiente não demonstrativo.
- Adicionar teste real de concorrência entre processos e test suite de falha transacional completa.
- Integrar os arquivos-fonte dos diagramas UML e o DOCX do grupo quando disponibilizados.
Nenhuma pendência impede o protótipo funcional entregue de executar os fluxos principais localmente.