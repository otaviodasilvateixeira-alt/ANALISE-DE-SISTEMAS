# Planejamento do TechControl

## 1. Objetivo deste documento

Este arquivo registra o planejamento inicial do TechControl, um sistema acadêmico para gestão de assistência técnica de computadores e notebooks e controle de estoque.

Esta etapa é somente de análise e planejamento. Nenhuma funcionalidade do sistema foi implementada aqui.

## 2. Documentos analisados e limitações

Foi analisado o arquivo `docs/AGENTS.md`, que reúne o contexto do projeto, os requisitos, as regras de negócio, os casos de uso, as classes de domínio, o fluxo de ordens de serviço e as orientações acadêmicas.

Também foi encontrada uma versão PDF em `docs/`, mas o arquivo não possui um nome identificador do trabalho e não foi possível extrair seu texto com as ferramentas disponíveis neste ambiente. O arquivo original `AS_TrabalhoFinal_TechControl_Integrado.docx` não está presente na pasta do projeto.

Por isso, os itens abaixo devem ser conferidos contra o DOCX, os diagramas originais e os materiais do professor antes da implementação definitiva. As divergências registradas no `AGENTS.md` não serão resolvidas silenciosamente.

## 3. Diagnóstico do ambiente

### Disponível

- VS Code: localizado no computador.
- Git: localizado no computador.
- Arquivo inicial `app.py`: presente no projeto.
- Sistema operacional considerado: Windows.

### Pendente

- Python não está instalado ou não está disponível para o Python Launcher.
- Ambiente virtual `.venv` ainda não existe.
- Flask ainda não foi instalado.
- Não há `requirements.txt`.
- Não há estrutura Flask organizada.
- Não foi identificado um repositório Git nesta pasta.

O comando `py --version` retornou `No installed Python found!`. Portanto, não é possível executar ou testar o `app.py` até instalar o Python.

## 4. Avaliação das tecnologias

As tecnologias propostas são adequadas para um protótipo acadêmico local:

| Tecnologia | Uso planejado | Avaliação |
|---|---|---|
| Python | Regras e serviços do sistema | Adequado para iniciantes e para desenvolvimento rápido |
| Flask | Rotas, sessões e integração web | Adequado para uma aplicação local de pequeno porte |
| Jinja/HTML | Estrutura das telas | Adequado para formulários e listagens |
| CSS | Estilo visual | Suficiente para as telas acadêmicas |
| JavaScript | Validações e interações simples | Adequado, sem necessidade de framework neste momento |
| SQLite | Persistência local | Adequado para demonstração e até o volume previsto de 1000 OS |
| VS Code | Desenvolvimento | Adequado para organizar o projeto |
| Git | Histórico e compartilhamento | Recomendado quando o repositório do grupo estiver definido |

Limites importantes: SQLite não deve ser tratado como banco distribuído. Escritas críticas de estoque deverão usar transações, `BEGIN IMMEDIATE`, revalidação e chave de operação única. O servidor deve validar permissões e regras; a interface não pode ser a única proteção.

## 5. Arquitetura planejada

Será usada uma arquitetura em camadas:

1. **Apresentação**: rotas Flask, templates Jinja, HTML, CSS e JavaScript.
2. **Aplicação**: serviços que coordenam os casos de uso e as transações.
3. **Domínio**: regras da OS, orçamento, reparo, estoque, pagamento e permissões.
4. **Persistência**: DAOs/repositorios usando `sqlite3` e consultas parametrizadas.
5. **Banco de dados**: SQLite com chaves estrangeiras ativadas em cada conexão.

Princípios obrigatórios:

- valores monetários armazenados em centavos inteiros;
- senhas armazenadas com hash e salt;
- proteção CSRF em formulários de alteração;
- sessões seguras;
- inicialização/migração não destrutiva;
- transações explícitas nas operações relacionadas;
- dados de demonstração fictícios;
- nenhuma credencial ou dado real no repositório.

## 6. Estrutura de pastas proposta

```text
TechControl/
├── app.py
├── config.py
├── requirements.txt
├── README.md
├── PLANEJAMENTO.md
├── database/
│   ├── schema.sql
│   ├── connection.py
│   └── migrations/
├── src/
│   ├── __init__.py
│   ├── routes/
│   ├── services/
│   ├── domain/
│   ├── dao/
│   └── auth/
├── templates/
│   ├── base.html
│   ├── auth/
│   ├── clientes/
│   ├── equipamentos/
│   ├── pecas/
│   ├── ordens/
│   ├── estoque/
│   └── relatorios/
├── static/
│   ├── css/
│   └── js/
└── tests/
```

Essa estrutura é uma proposta. Ela será criada gradualmente, sem substituir arquivos existentes.

## 7. Planejamento funcional

### Fase 0 — Conferência acadêmica

- Obter o DOCX integrado, os diagramas e os materiais do professor.
- Conferir os 17 RFs, 7 RNFs, 16 regras de negócio e 24 casos de uso.
- Criar uma matriz de rastreabilidade requisito → caso de uso → tela → teste.
- Confirmar com o grupo as divergências de UC13, UC12, UC18 e cancelamento.

### Fase 1 — Preparação técnica

- Instalar Python.
- Criar `.venv`.
- Instalar Flask e dependências.
- Criar `requirements.txt`.
- Testar a aplicação local mínima.
- Documentar como executar o projeto.

### Fase 2 — Banco e base da aplicação

- Criar configuração por ambiente.
- Criar conexão SQLite segura.
- Ativar `foreign_keys` em cada conexão.
- Criar schema não destrutivo.
- Criar testes das constraints principais.

### Fase 3 — Login e perfis

- Implementar autenticação.
- Criar hash de senha.
- Implementar sessões e logout.
- Bloquear usuário inativo.
- Aplicar permissões de Atendente, Técnico e Administrador no servidor.
- Proteger o último administrador ativo.

### Fase 4 — Cadastros

- Clientes: RF01/UC01–UC04.
- Equipamentos: RF02/UC05.
- Peças e saldo inicial zero: RF03/UC06.
- Preservação de histórico e desativação em vez de exclusão física quando exigido.

### Fase 5 — Ordens de serviço

- Abertura e consulta de OS: RF04–RF05/UC07–UC08.
- Validar vínculo entre equipamento e cliente.
- Registrar diagnóstico: RF06/UC09.
- Implementar estados sem permitir transições inválidas.

### Fase 6 — Orçamento e decisão

- Criar orçamento com serviços e peças.
- Calcular totais em centavos.
- Permitir no máximo um orçamento pendente por OS.
- Registrar aprovação ou recusa com data e responsável.
- Impedir reparo sem aprovação.

### Fase 7 — Reparo e estoque

- Registrar início/retomada do reparo.
- Registrar execução.
- Registrar entrada de peças.
- Registrar consumo somente em condições permitidas.
- Revalidar saldo dentro da transação.
- Garantir idempotência e impedir baixa duplicada.
- Registrar falta de peça conforme o fluxo confirmado pelo grupo.

### Fase 8 — Encerramento financeiro e entrega

- Concluir reparo ou registrar impossibilidade.
- Registrar pagamento integral quando aplicável.
- Impedir pagamento duplicado ou divergente.
- Gerar recibo simples de pagamento existente.
- Registrar entrega somente nas condições da regra de negócio.

### Fase 9 — Relatórios e telas acadêmicas

- Relatórios de OS por período e situação.
- Relatório de concluídos.
- Relatório de movimentações e saldo.
- Criar pelo menos uma tela de cadastro, uma consulta/listagem e um painel/relatório.
- Preferir também telas de decisão de orçamento e consumo de peça para demonstrar os diagramas.

### Fase 10 — Testes e documentação

- Testar sucessos, falhas, permissões, transações e rollback.
- Medir a consulta local com até 1000 OS e registrar o resultado real.
- Documentar decisões técnicas e limitações.
- Redigir resultados somente depois dos testes.

## 8. Divergências que exigem confirmação

Antes de codificar os fluxos afetados, confirmar com o grupo:

- UC13 textual e diagrama de sequência usam agrupamentos e ordem diferentes.
- O encaminhamento para espera de peça aparece como UC12 no texto e como operação direta em outros diagramas.
- O diagrama de estados não mostra claramente a transição para “Sem reparo” após o reparo iniciado.
- O diagrama de atividades simplifica o cancelamento, enquanto RN04 permite validar outros estados elegíveis antes do reparo.
- Nomes de métodos, guardas e mensagens precisam ser uniformizados entre os diagramas.

Enquanto não houver confirmação, a implementação deverá seguir o texto do requisito e registrar a decisão, sem alterar os documentos originais.

## 9. Checklist de desenvolvimento

### Documentação

- [ ] Adicionar o DOCX integrado à pasta `docs`.
- [ ] Adicionar o modelo e os materiais do professor.
- [ ] Conferir todos os diagramas UML.
- [ ] Confirmar divergências com o grupo.
- [ ] Montar matriz de rastreabilidade.

### Ambiente

- [ ] Instalar Python 3.
- [ ] Criar e ativar `.venv`.
- [ ] Instalar Flask e dependências.
- [ ] Criar `requirements.txt`.
- [ ] Executar teste local mínimo.

### Implementação

- [ ] Criar estrutura de pastas.
- [ ] Criar banco SQLite e migrações não destrutivas.
- [ ] Implementar login e perfis.
- [ ] Implementar cadastros.
- [ ] Implementar OS e diagnóstico.
- [ ] Implementar orçamento e decisão.
- [ ] Implementar reparo e estoque.
- [ ] Implementar pagamento, recibo e entrega.
- [ ] Implementar relatórios.

### Qualidade

- [ ] Validar regras no servidor.
- [ ] Testar permissões.
- [ ] Testar transações e rollback.
- [ ] Testar saldo insuficiente e idempotência.
- [ ] Testar persistência após reiniciar.
- [ ] Medir consulta com 1000 OS.
- [ ] Registrar resultados reais e limitações.

## 10. Situação atual

**Status:** planejamento criado; implementação funcional ainda não iniciada.

**Pendência principal:** obter e analisar o `AS_TrabalhoFinal_TechControl_Integrado.docx` e os diagramas originais antes de fechar decisões que dependem deles.

## 11. Atualização após o repasse de conferência

Foi lido integralmente o arquivo `docs/TechControl_Conferencia_e_Repasse_Otavio (1).md`. Ele é um material interno de conferência e implementação, não um documento para anexar à entrega. Seu conteúdo confirma como base vigente:

- 17 requisitos funcionais;
- 7 requisitos não funcionais;
- 16 regras de negócio;
- 24 casos de uso;
- 15 classes de domínio;
- 12 objetos usados no cenário demonstrativo.

O Markdown deve ser usado como orientação complementar. A especificação consolidada continua sendo o documento integrado do trabalho. Entretanto, o arquivo `AS_TrabalhoFinal_TechControl_Integrado.docx` não está disponível nesta cópia do projeto. Portanto, a comparação direta com o DOCX ainda não pôde ser concluída. As conclusões abaixo combinam o `AGENTS.md` e o novo repasse, e devem ser confirmadas quando o DOCX for disponibilizado.

### 11.1 Conflitos e decisões que não serão tomadas silenciosamente

Os seguintes pontos precisam ser alinhados com o grupo ou conferidos no DOCX antes de alterar os diagramas ou o funcionamento:

1. **UC11:** a sequência deve validar a situação da OS e a existência de orçamento pendente antes de efetivar a aprovação. A consulta de estoque não baixa nem reserva peças. A aprovação só deve ser persistida depois das validações válidas.
2. **UC13:** a validação inicial de quantidade e disponibilidade deve ocorrer antes da confirmação do técnico. Depois da confirmação, o saldo deve ser revalidado dentro da transação. A falta de uma peça necessária não deve mudar automaticamente o estado para “Aguardando peça” para qualquer quantidade inválida.
3. **UC13 e UC15:** as figuras de sequência e comunicação devem manter a mesma numeração, participantes e guardas depois do ajuste.
4. **Estados da OS:** deve ser distinguida a espera por peça antes do início do reparo da espera durante um reparo já iniciado. A entrada de estoque não deve retomar o reparo automaticamente.
5. **UC18:** uma OS com reparo iniciado pode passar de “Aguardando peça” para “Sem reparo”, desde que o motivo seja informado e o histórico seja preservado.
6. **Cancelamento:** RN04 deve ser validada no servidor em todos os estados elegíveis, antes do início do reparo, sem consumo e sem OS encerrada. Não limitar a regra ao ponto mostrado de forma simplificada no diagrama de atividades.
7. **Métodos dos estados:** usar os nomes vigentes da classe de domínio. `aguardarAprovacao()` substitui `encaminharOrcamento()`; `registrarSemReparo()` substitui `registrarImpossibilidade()`. A criação da OS não deve chamar um método inexistente sem confirmação do grupo.
8. **Documentos ausentes:** não foi possível confirmar se a classificação textual dos casos de uso, a cobertura dos RNFs nas figuras e os métodos estão exatamente iguais ao DOCX.

### 11.2 Contrato de estados da OrdemServico

Os estados previstos são:

```text
Aberta
Em diagnóstico
Aguardando aprovação
Aguardando reparo
Aguardando peça
Em reparo
Concluída
Recusada
Cancelada
Sem reparo
Entregue
```

O resultado da OS é uma informação separada e não deve ser apagado quando a situação mudar para `Entregue`. Também devem ser preservados, quando aplicáveis, início do reparo, motivo de encerramento e data de entrega.

Regras de transição a validar durante a implementação:

- iniciar reparo somente após aprovação;
- não retomar automaticamente apenas porque houve entrada de peça;
- registrar `Sem reparo` com motivo obrigatório quando o reparo se tornar inviável;
- cancelar somente segundo RN04;
- entregar somente depois do pagamento quando houver cobrança;
- manter `Recusada`, `Cancelada` e `Sem reparo` sem cobrança indevida.

### 11.3 Permissões

As permissões devem ser aplicadas no servidor, mesmo que os botões também sejam ocultados na tela:

| Perfil | Responsabilidades principais |
|---|---|
| Atendente | Clientes, equipamentos, abertura/consulta de OS, decisão de orçamento, entrada de peças, pagamento, recibo e entrega conforme os UCs |
| Técnico | Consulta de OS, diagnóstico, orçamento, execução, consumo de peças, conclusão e impossibilidade de reparo conforme os UCs |
| Administrador | Permissões do Atendente e do Técnico, além de peças, usuários, cancelamentos e relatórios |

O cliente não terá acesso ao sistema. Usuário inativo não pode autenticar. Deve existir login único e pelo menos um administrador ativo.

### 11.4 Estoque, transações e duplicidade

O estoque será implementado com as seguintes garantias:

- saldo inicial da peça começa em zero;
- saldo só muda por entrada ou saída vinculada à peça e à origem;
- quantidade deve ser positiva;
- saída não pode deixar saldo negativo;
- saída e atualização de saldo acontecem na mesma transação;
- operações críticas usam bloqueio/transação compatível com SQLite e revalidação;
- `chaveOperacao` deve ser única para impedir baixa duplicada;
- em confirmação incerta, a aplicação consulta a chave antes de repetir;
- falhas executam `ROLLBACK` apenas quando houver transação ativa;
- objetos em memória não devem continuar exibindo saldo não confirmado;
- pagamento único por OS;
- no máximo um orçamento pendente por OS;
- login único;
- não excluir fisicamente entidades que precisam preservar histórico.

### 11.5 Cenário demonstrativo

A OS 142, com orçamento aprovado de R$ 230,00 e consumo de um SSD, será tratada apenas como cenário fictício de demonstração. Ela poderá orientar dados de teste, mas não será apresentada como evidência de teste real antes da execução automatizada ou manual correspondente.

### 11.6 Ajustes no plano de implementação

A ordem de trabalho passa a ser:

1. Conferir o DOCX integrado e os arquivos-fonte dos diagramas quando forem disponibilizados.
2. Fechar a matriz de rastreabilidade dos 17 RFs, 7 RNFs, 16 RNs, 24 UCs e 15 classes.
3. Definir formalmente o contrato de estados da `OrdemServico` antes de criar rotas.
4. Preparar banco e constraints de unicidade, histórico e integridade.
5. Implementar autenticação e autorização por perfil.
6. Implementar cadastros sem excluir histórico.
7. Implementar UC07/UC08 e validar vínculo cliente/equipamento.
8. Implementar UC09–UC11, incluindo orçamento pendente, consulta de estoque sem baixa e decisão transacional.
9. Implementar UC12–UC15, com confirmação, revalidação, chave de operação e rollback.
10. Implementar cancelamento, conclusão, impossibilidade, pagamento, recibo e entrega.
11. Implementar relatórios e as telas acadêmicas das Figuras 9 em diante.
12. Executar testes de sucesso, erro, duplicidade, concorrência, rollback, persistência e consulta com 1000 OS.

Nenhuma etapa acima significa que o sistema já foi implementado. O próximo avanço deverá ser pequeno, explicado em português e testado antes da etapa seguinte.
