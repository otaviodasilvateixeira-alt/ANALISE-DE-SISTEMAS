# Progresso do TechControl

## 1. Objetivo desta etapa

Esta etapa reorganizou o diagnóstico do projeto e preparou a execução local. Não foram implementados novos módulos funcionais nesta etapa.

O TechControl é um protótipo acadêmico de uma aplicação administrativa para uma pequena assistência técnica de computadores e notebooks. O objetivo não é criar um site institucional nem um produto comercial completo.

## 2. Documentos consultados

### Disponíveis no projeto

- `docs/AGENTS.md`: contexto, escopo, 17 RFs, 7 RNFs, 16 RNs, 24 UCs, 15 classes e orientações de implementação.
- `docs/TechControl_Conferencia_e_Repasse_Otavio (1).md`: conferência UML, contratos de estados, permissões, divergências e orientações complementares.
- `docs/DIAGRAMAS_SEQUENCIA_BASE.md`: diagramas Mermaid provisórios produzidos a partir dos documentos disponíveis.
- `docs/eedbdbf9-8f9c-469e-9e10-c06e2db894f4 (1).pdf`: arquivo PDF de referência presente em `docs`.

### Documento ausente

O arquivo `AS_TrabalhoFinal_TechControl_Integrado.docx` não está presente nesta cópia do projeto. Portanto, a comparação direta com o documento integrado e suas figuras não pôde ser concluída. O `AGENTS.md` e o Markdown de conferência foram usados como orientação, mas não substituem o DOCX.

Os documentos acadêmicos existentes foram preservados e não foram modificados.

## 3. Tecnologias adotadas

- Python 3.13.15;
- Flask 3.1.3;
- Jinja/HTML;
- CSS;
- JavaScript ainda não utilizado de forma necessária;
- SQLite com o módulo `sqlite3`;
- `unittest` para testes automatizados;
- VS Code como editor;
- Git/GitHub para versionamento.

Essas tecnologias são adequadas ao protótipo local porque são simples, compatíveis com os requisitos e suficientes para demonstrar telas, persistência, permissões e regras de negócio sem introduzir frameworks complexos.

## 4. Estrutura atual

```text
TECH_CONTROL/
├── app.py                         # Flask e rotas atuais
├── requirements.txt               # Dependência Flask
├── PLANEJAMENTO.md                # Planejamento acadêmico/técnico
├── PROGRESSO.md                   # Este diagnóstico
├── database/
│   ├── connection.py              # Conexão SQLite
│   ├── init_db.py                 # Inicialização manual
│   ├── schema.sql                 # Tabelas e constraints
│   └── techcontrol.sqlite3        # Banco local, não versionado
├── templates/                     # Telas Jinja/HTML
├── static/css/                    # Estilos
├── tests/                         # Testes automatizados
└── docs/                          # Referências acadêmicas
```

As pastas `src/routes`, `src/services`, `src/domain`, `src/dao` e `src/auth` foram criadas como destino planejado, mas ainda não são usadas pelo código atual. Hoje, a maior parte do controle está concentrada no `app.py`. Essa é uma pendência de organização, não um motivo para apagar arquivos.

## 5. Diagnóstico das funcionalidades

### Funcionando e verificado

- inicialização do Flask;
- página inicial;
- banco SQLite criado automaticamente;
- conexão com `foreign_keys` habilitadas;
- login de demonstração do Administrador;
- sessão e logout;
- proteção básica de rotas;
- cadastro de clientes;
- cadastro de equipamentos vinculados a clientes;
- abertura e consulta básica de OS;
- diagnóstico básico;
- orçamento simples em valor total;
- aprovação e recusa básica;
- início/retomada básica do reparo;
- cadastro de peças;
- consumo de peça com saldo, transação e chave de operação;
- conclusão e impossibilidade de reparo;
- cancelamento administrativo com restrições básicas;
- pagamento integral e entrega condicionada ao pagamento;
- desativação sem exclusão física e proteção do último administrador;
- dashboard e relatório básico.

### Parcial ou ainda limitado

- a arquitetura ainda não está separada de fato em rotas, serviços, domínio e DAOs;
- orçamento ainda não possui formulário completo com itens de serviço e itens de peça;
- equipamento não possui todas as operações de consulta/alteração/desativação;
- clientes não possuem todas as operações previstas no RF01;
- estoque tem entrada inicial, mas não possui uma tela completa de entradas posteriores;
- diagnóstico, execução, recibo e relatórios são versões simplificadas;
- perfis Atendente e Técnico precisam de testes e telas específicas mais completas;
- proteção CSRF ainda não foi implementada;
- a chave secreta está adequada apenas para desenvolvimento local e não deve ser usada em produção;
- não há medição documentada da consulta com 1000 OS;
- não há teste real de concorrência entre processos;
- o JavaScript ainda não é necessário para os fluxos atuais.

### Não implementado

- todas as telas e operações dos 24 casos de uso;
- mapeamento completo e separado das 15 classes de domínio;
- recibo com apresentação própria;
- relatórios completos por período e situação;
- migrações formais;
- matriz final de rastreabilidade;
- confirmação das divergências contra o DOCX integrado original.

## 6. Problemas encontrados

1. O DOCX integrado citado como especificação consolidada não está na pasta do projeto.
2. O arquivo PDF está presente, mas não foi possível extrair seu texto automaticamente com as ferramentas locais disponíveis.
3. O código atual funciona, mas está concentrado em `app.py`, dificultando manutenção e comparação direta com a arquitetura planejada.
4. Os testes emitem avisos `ResourceWarning` de conexões SQLite durante renderizações. Os 13 testes passam, mas o gerenciamento de conexão deve ser revisado antes da entrega final.
5. O servidor precisa ser iniciado manualmente no Windows; não existe ainda uma rotina de instalação automatizada.

## 7. Verificações executadas nesta etapa

### Compilação

Comando:

```powershell
.\.venv\Scripts\python.exe -m py_compile app.py database\connection.py database\init_db.py tests\test_app.py
```

Resultado: aprovado, código Python compilado sem erro.

### Testes automatizados

Comando:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -q
```

Resultado atual:

```text
Ran 13 tests
OK
```

Os testes cobrem login, permissões básicas, clientes, equipamentos, abertura de OS, vínculo cliente/equipamento, estoque, duplicidade, saldo insuficiente, entrega sem pagamento, cancelamento após consumo e último administrador.

### Inicialização do servidor

O servidor foi iniciado em uma porta de verificação e respondeu:

```text
HTTP: 200
Resposta contém TechControl: True
```

## 8. Comando exato para executar no Windows

No terminal do VS Code, dentro da pasta do projeto:

```powershell
.\.venv\Scripts\python.exe app.py
```

Depois abra:

```text
http://127.0.0.1:5000/
```

Login de demonstração local:

```text
Login: admin
Senha: admin123
```

Essas credenciais são apenas para demonstração local e devem ser alteradas ou documentadas como fictícias antes da entrega.

## 9. Próximas etapas, em ordem segura

1. Adicionar o DOCX integrado e conferir os diagramas originais.
2. Corrigir o gerenciamento de conexões SQLite e remover os `ResourceWarning`.
3. Separar gradualmente o `app.py` em rotas, serviços, domínio e DAOs, sem alterar o comportamento já verificado.
4. Completar cadastro de clientes, equipamentos, peças e usuários.
5. Completar orçamento com itens e cálculo rastreável.
6. Completar estados e transições da OS conforme a especificação consolidada.
7. Completar recibos, relatórios e formatação brasileira.
8. Adicionar proteção CSRF e configuração de segredo por ambiente.
9. Criar testes para todos os RFs, RNFs, RNs e permissões relevantes.
10. Medir a consulta com até 1000 OS e registrar o resultado real.
11. Atualizar as seções acadêmicas 4, 5 e 6 somente com resultados realmente verificados.

## 10. Situação ao final desta etapa

**Aplicação:** inicia e responde localmente.

**Testes:** 13 testes aprovados, com avisos de gerenciamento de conexão a corrigir.

**Organização:** funcional, mas ainda parcialmente concentrada no `app.py`.

**Escopo:** protótipo funcional parcial; não declarar como sistema completo até concluir as pendências acima.

## 11. Atualização — estrutura do banco e persistência

Nesta etapa foi trabalhada exclusivamente a persistência.

### Alterações realizadas

- adicionada tabela `schema_meta` para registrar a versão do schema;
- adicionada migração não destrutiva para `ordem_servico.data_abertura`;
- mantidas as chaves primárias e estrangeiras existentes;
- adicionado trigger para impedir OS com equipamento de outro cliente;
- adicionados triggers para validar subtotais de itens de serviço e peças;
- adicionados índices para consultas de OS e movimentações;
- documentado o mapeamento de `ItemOrcamento` para `item_servico` e `item_peca_orcamento`;
- documentado o mapeamento de `MovimentacaoEstoque` para uma tabela com discriminador `tipo`;
- criadas as views `entrada_estoque` e `saida_estoque` para representar as especializações;
- criada rotina separada `database/seed_demo.py` para dados fictícios;
- o início da aplicação não insere mais dados fictícios automaticamente;
- criada uma suíte isolada de testes de persistência.

### Comandos de persistência

Inicializar ou atualizar sem apagar dados:

```powershell
.\.venv\Scripts\python.exe -m database.init_db
```

Inserir dados fictícios sem duplicar registros:

```powershell
.\.venv\Scripts\python.exe -m database.seed_demo
```

### Resultado dos testes

Testes específicos da persistência:

```text
Ran 6 tests
OK
```

Suíte completa atual:

```text
Ran 19 tests
OK
```

Os testes verificam chaves estrangeiras, vínculo entre cliente e equipamento, unicidade de login/código de peça, quantidades e valores inválidos, orçamento pendente, pagamento único, chave de movimentação, views de entrada/saída e persistência após fechar e reabrir o arquivo SQLite.

As telas e regras de aplicação não foram ampliadas nesta etapa. Ainda existem `ResourceWarning` relacionados ao gerenciamento de conexões abertas no `app.py`; isso deve ser corrigido numa etapa posterior de organização da camada de aplicação, sem misturar essa correção com o schema.

## 12. Atualização — autenticação e gerenciamento de usuários

Foi implementado o escopo RF16, RF17, UC23 e UC24:

- login com formulário centralizado;
- verificação de senha usando hash com salt do Werkzeug;
- sessão autenticada e opção de logout;
- bloqueio de rotas sem autenticação;
- autorização no servidor por perfil;
- tela de usuários exclusiva do Administrador;
- cadastro, alteração de nome/perfil/situação e desativação sem exclusão física;
- login único mantido pelo banco;
- usuário inativo impedido de autenticar;
- proteção do último Administrador ativo contra desativação ou rebaixamento;
- testes para login válido, login inválido, logout, usuário inativo, acesso indevido, login duplicado e último Administrador.

### Contas fictícias locais

As contas abaixo são criadas somente pelo comando de dados demo e são destinadas à execução acadêmica local:

```text
Administrador: admin / admin123
Atendente:     atendente / atendente123
Técnico:       tecnico / tecnico123
```

Para criar as contas sem duplicá-las:

```powershell
.\.venv\Scripts\python.exe -m database.seed_demo
```

### Testes após a autenticação

```text
Ran 23 tests
OK
```

Os avisos de `ResourceWarning` de conexões SQLite continuam registrados como pendência técnica de organização. Eles não causaram falha nos testes desta etapa.

## 13. Atualização — estrutura visual interna

Foi criada a estrutura visual administrativa reutilizável, sem avançar novas regras de negócio:

- menu lateral azul-escuro;
- cabeçalho com nome do funcionário e perfil;
- navegação filtrada visualmente por perfil;
- fundo principal cinza-claro e cartões brancos;
- indicadores com cores para andamento, espera e sucesso;
- tabela de ordens recentes com dados do banco;
- padrão visual para tabelas, formulários, botões e mensagens;
- página de módulo em desenvolvimento para Pagamentos;
- dashboard com os seis indicadores de situação solicitados;
- layout responsivo básico para telas menores.

O back-end continua protegendo as rotas; o menu lateral não é considerado mecanismo de autorização.

Durante a implementação foi encontrado e corrigido um erro Jinja que declarava o bloco `content` duas vezes no layout base. Após a correção, a suíte ficou com:

```text
Ran 23 tests
OK
```

Os avisos de conexões SQLite abertas permanecem como pendência técnica conhecida.

## 14. Atualização — clientes e equipamentos

Implementados os módulos correspondentes a RF01, RF02 e UC01–UC05:

- cadastro de clientes com nome, documento, telefone, e-mail e endereço;
- pesquisa de clientes por nome ou documento;
- listagem com situação e ações;
- visualização de dados, equipamentos e histórico de OS;
- edição e desativação de clientes;
- exclusão física somente sem histórico;
- exclusão de cliente e equipamentos sem histórico na mesma transação;
- bloqueio de exclusão quando há OS vinculada;
- cadastro de equipamentos com cliente obrigatório;
- pesquisa de equipamentos por cliente, tipo, marca ou modelo;
- visualização e edição de equipamentos;
- preservação do `equipamento_id` nas ordens existentes durante alterações;
- autorização no servidor para Atendente e Administrador.

Testes adicionados para cadastro, consulta, pesquisa, edição, desativação, exclusão permitida, exclusão bloqueada por histórico e preservação do vínculo com OS.

Resultado da suíte:

```text
Ran 27 tests
OK
```

Os avisos de `ResourceWarning` sobre conexões SQLite continuam conhecidos e não causaram falha. A próxima etapa poderá tratar essa organização interna sem alterar o comportamento dos cadastros.

## 15. Atualização — ordens de serviço

Implementado o núcleo de RF04, RF05, RF11, UC07, UC08 e UC16:

- listagem de OS com filtro por número, cliente e situação;
- tela separada para abertura de nova OS;
- seleção de equipamento filtrada no navegador pelo cliente escolhido;
- validação do vínculo cliente/equipamento também no servidor e no banco;
- geração de número, data de abertura, responsável, situação `Aberta` e resultado `Pendente`;
- visualização organizada da OS;
- separação entre situação e resultado;
- seções de informações gerais, diagnóstico, orçamento, execução, peças, pagamento e entrega;
- indicação de ausência de registros nas seções ainda não preenchidas;
- consulta permitida para os perfis previstos;
- abertura restrita a Atendente e Administrador;
- cancelamento restrito a Administrador, com confirmação, motivo e responsável;
- bloqueio de cancelamento após início, consumo ou encerramento;
- nenhuma exclusão física de OS.

Foi corrigido um caso de compatibilidade com bancos antigos: a rota de abertura agora preenche explicitamente `data_abertura`, mesmo quando a tabela já existia antes da migração.

Testes específicos de abertura, data, situação inicial, resultado inicial, filtros e permissão do Técnico foram adicionados.

Resultado da suíte:

```text
Ran 29 tests
OK

## 16. Atualização — diagnóstico, orçamento e decisão

Implementados RF06, RF07, RF08 e UC09–UC11:

- diagnóstico iniciado e complementado por Técnico/Administrador;
- transição de `Aberta` para `Em diagnóstico`;
- registro de falhas, avaliação, observações, data e responsável;
- bloqueio de complemento após orçamento pendente ou aprovado;
- orçamento com itens de serviço e estrutura para itens de peça;
- quantidade positiva e valores em centavos não negativos;
- cálculo de subtotal e total;
- consolidação de peças repetidas na validação do orçamento;
- exigência de diagnóstico antes do orçamento;
- um único orçamento pendente por OS;
- confirmação transacional do orçamento e da situação da OS;
- aprovação e recusa somente por Atendente/Administrador;
- consulta de estoque na aprovação sem baixa;
- aprovação para `Aguardando reparo` quando houver estoque;
- aprovação para `Aguardando peça` quando faltar peça;
- recusa para `Recusada` com resultado `Orçamento recusado`;
- decisão única enquanto o orçamento estiver pendente;
- bloqueio de início de reparo sem aprovação.

Os cenários com peças foram preparados no modelo e na decisão do orçamento, mas a baixa/consumo permanece responsabilidade do módulo de estoque. A disponibilidade é consultada; nenhuma peça é descontada nesta etapa.

Testes específicos de diagnóstico, orçamento de serviço, aprovação, recusa, decisão duplicada e ausência de baixa foram adicionados.

Resultado da suíte:

```text
Ran 33 tests
OK

## 17. Atualização — estoque e execução de reparos

Implementados RF03, RF09, RF10, RF12 e UC06, UC12–UC15, UC17 e UC18:

- peça nova sempre inicia com saldo zero;
- cadastro de peças exclusivo do Administrador;
- entrada de peças permitida a Atendente e Administrador;
- entrada registra referência, responsável, data, saldo após e movimentação;
- saldo e movimentação são atualizados na mesma transação;
- consumo exige OS `Em reparo`;
- quantidade, saldo, aprovação e chave da operação são revalidados;
- saída e baixa ocorrem na mesma transação;
- duplicidade é bloqueada pela chave única;
- início/retomada verifica peças ainda necessárias;
- falta de peça encaminha a OS para `Aguardando peça` sem baixa;
- retomada preserva `inicio_reparo_em`;
- atividade de início/retomada é registrada em `registro_execucao`;
- conclusão e impossibilidade continuam protegidas por perfil e situação;
- `Sem reparo` exige reparo iniciado e motivo;
- peças já consumidas são preservadas.

Testes adicionados para saldo inicial zero, entrada transacional e espera por peça.

Resultado da suíte:

```text
Ran 35 tests
OK
```
```

## 18. Atualização — pagamentos, recibos, entrega e relatórios

Implementados RF12–RF15 e UC19–UC22:

- registro de pagamento integral para ordens concluídas com cobrança;
- formas de recebimento restritas a Dinheiro, PIX e Cartão;
- bloqueio de valor incorreto, pagamento duplicado e ordens sem direito a cobrança;
- recibo simples para impressão ou salvamento pelo navegador, sem emissão de nota fiscal;
- entrega de ordens concluídas, recusadas, canceladas e sem reparo;
- exigência de pagamento antes da entrega somente quando houver valor a cobrar;
- preservação do resultado, orçamento, histórico, consumo e pagamento após a entrega;
- relatórios administrativos de ordens, atendimentos, movimentações de estoque e saldos de peças;
- filtros de período e situação nos relatórios, com consulta direta ao SQLite;
- atualização dos indicadores do dashboard a partir dos registros persistidos;
- datas, horários e valores apresentados conforme o padrão brasileiro nas telas novas.

Também foram adicionados testes para pagamento integral, valor divergente, duplicidade, recibo, entrega com e sem cobrança e relatório administrativo.

Resultado atual da suíte:

```text
Ran 38 tests
OK
```

## 19. Revisão final e documentação

Foi realizada uma revisão final com os documentos disponíveis, o código, o schema, as telas e os testes. O DOCX integrado e os diagramas UML originais citados pelo trabalho não estão presentes nesta cópia; essa limitação foi registrada sem inventar conferências.

Foram criados `README.md`, `TESTES.md`, `SECOES_4_5_6.md` e `tests/test_revisao_final.py`. O fluxo integrado foi executado com dados temporários próprios do teste, incluindo cadastro, estoque, OS, diagnóstico, orçamento, aprovação, reparo, consumo, conclusão, pagamento, recibo, entrega e relatório.

Resultado da revisão:

```text
Ran 40 tests in 9.526s
OK
RNF04: consulta de 1.000 ordens em 0.003021 s
```

O cenário da OS 142, orçamento de R$ 230,00 e SSD foi identificado como fictício. O teste utilizou um identificador gerado pelo banco para não sobrescrever eventual OS 142 existente.

Pendências reais: fornecer o DOCX e os diagramas originais para rastreabilidade literal; tirar as capturas de tela localmente; separar futuramente o `app.py`; realizar teste de concorrência entre processos; e adicionar CSRF/configuração de segredo para produção.

O fluxo principal da ordem já pode ser executado localmente: abertura, diagnóstico, orçamento, decisão, execução, consumo de peças, conclusão, pagamento quando aplicável, emissão de recibo e entrega. O sistema continua sendo um protótipo acadêmico local; integrações bancárias, nota fiscal eletrônica e outras integrações externas não fazem parte desta implementação.
```
