# TechControl — conferência de integração e repasse para Otávio

**Análise de Sistemas · UniAcademia · 29/11/2026**  
Material de trabalho do grupo, separado do documento acadêmico. Não anexar à entrega ao professor.

## 1. Base de implementação

Utilizar `AS_TrabalhoFinal_TechControl_Integrado.docx` como referência consolidada. A base vigente é a parte revisada por João Gabriel: **17 RF, 7 RNF, 16 RN, 24 casos de uso, 15 classes de domínio e 12 objetos**. O documento de João Pedro acrescenta as seções 3.4 a 3.7 e as Figuras 4 a 8. A referência a 7 RNF ainda não aprovados, 10 RN em revisão e UC24 apenas previsto, nas notas recebidas, corresponde a uma situação anterior: não substituir as tabelas atuais por ela.

O arquivo `INTEGRACAO_JOAO_PEDRO_TECH_LIBRARY.md` trata de outro trabalho (Orientação a Objetos, sistema de biblioteca). Não utilizar seus requisitos, repositório, linguagem, arquitetura ou dados no TechControl.

A modelagem é de uma assistência técnica de computadores e notebooks. Perfis: Administrador, Atendente e Técnico. O cliente não acessa o sistema. Não foram aprovadas tecnologias específicas, hospedagem, pagamento integrado, emissão fiscal ou vendas avulsas. A escolha tecnológica cabe à seção 5, justificando-a pelos requisitos.

## 2. Resultado da conferência UML

| Figura / seção | Resultado | Correção proposta antes da entrega final |
|---|---|---|
| 1 / 3.1 — Casos de uso | 24 UCs; UC24 atende RF17. UC13 e UC14 incluem UC15; UC21 estende UC19. | Manter identificadores e permissões. UC15 não tem ator direto. A tabela 5 classifica casos de uso como estrutural; a UML os classifica como comportamentais, com visão externa. Ajustar essa classificação textual sem mudar funcionalidades. |
| 2 / 3.2 — Classes | 15 classes; métodos de negócio, composição, generalizações e classe associativa coerentes com o domínio. | Não introduzir tipos específicos de linguagem nas classes conceituais sem confirmar a orientação verbal do professor, pois o enunciado escrito pede atributos tipados. Os métodos dos diagramas de estados devem seguir os nomes atuais desta figura. |
| 3 / 3.3 — Objetos | 12 instâncias concretas; cenário OS 142, orçamento aprovado de R$ 230,00, consumo de um SSD, saldo final 0. Datas e vínculos são compatíveis com os fluxos de aprovação e consumo. | Usar como cenário de teste demonstrativo. Os atributos omitidos constituem um recorte; se necessário, completar dados não sensíveis e manter a relação entre usuário, peça, saída e OS. Não tratar esse instantâneo como evidência de teste real. |
| 4 / 3.4 — Sequência UC11 | Ator, interface, controle, entidades, DAO e banco de dados presentes; consulta, aprovação, recusa, consulta de estoque sem baixa, transação e retorno representados. | Explicitar o cancelamento sem gravar, a validação de situação antes de efetivar a decisão e o descarte de alterações em memória quando a persistência falhar. Especificar RN15, RN02 e RN10 junto das regras já citadas. |
| 5 / 3.4 — Sequência UC13 | Ator e banco presentes; `temEstoque()` e `aplicarMovimento()` existem em Peca; saída e saldo são persistidos em conjunto. | A validação inicial do passo 4 ocorre no texto **antes** da confirmação (passo 5), mas no desenho a mensagem 3.1 confirma antes das mensagens 4–4.5. Inserir validação inicial e retorno de disponibilidade antes da confirmação, manter revalidação dentro da transação e representar os caminhos de cancelamento, erro e nova operação. |
| 6 / 3.5 — Comunicação UC13 | Numeração de mensagens coincide com a Figura 5 (1 a 7.1 e submensagens), com os mesmos participantes e guardas. | Alterar Figuras 5 e 6 juntas, após o ajuste da validação. Colocar os rótulos/setas numerados mais próximos dos vínculos que representam, conforme a notação do exemplo do professor. |
| 7 / 3.6 — Estados | Os 11 estados correspondem aos valores previstos em OrdemServico. Há estado inicial, final e guardas de cancelamento/entrega. | Corrigir eventos divergentes, distinguir espera antes/depois do início do reparo e permitir encerramento por impossibilidade após início do reparo mesmo quando a OS está Aguardando peça. Detalhes na seção 4 deste repasse. |
| 8 / 3.7 — Atividades | Raias dos três perfis e do sistema; principais decisões e caminhos de entrega; saldo e saída na mesma transação, sem paralelismo artificial. | Tornar explícita a validação antes da confirmação do consumo e a revalidação na transação; a reentrada após reposição e a transição de retomada; a confirmação de pagamento antes da entrega; cancelamento em todos os estados permitidos e não apenas após o orçamento. Identificar reposição por UC14 e impossibilidade por UC18. Guardas devem ser inequívocas; usar nós de junção de alternativas quando apropriado. |

**Decisão de integração:** os cinco desenhos de João Pedro foram preservados, pois a solicitação foi identificar divergências e propor correções, sem modificar unilateralmente o conteúdo aprovado. Recebemos apenas as imagens incorporadas no DOCX, não os respectivos fontes editáveis. As correções de modelagem precisam ser aplicadas nos arquivos-fonte de João Pedro e as figuras substituídas simultaneamente onde houver dependência. O documento integrado não contém as três páginas de notas internas.

## 3. Rastreabilidade dos cursos normais e mensagens

### UC11 — Figura 4

| Passo atual do UC11 | Mensagens da figura recebida |
|---|---|
| 1 — Selecionar OS e consultar orçamento | 1–1.5 |
| 2 — Apresentar itens, total e situação | 2–2.1 |
| 3 — Confirmar decisão | 3–3.1 |
| 4 — Validar OS e orçamento pendente | 3.2–3.5 e guarda do alt |
| 5 — Verificar estoque sem baixa | 4.1–4.4 |
| 6 — Aprovar, registrar data/responsável, mudar estado e persistir | 4, 4.5 e 5–5.3 |
| 7 — Apresentar resultado | 7–7.1 |

A chamada `aprovar()` aparece antes da consulta de estoque; a persistência ocorre depois da consulta. Para seguir literalmente o curso normal, mover a aprovação de domínio para depois da consulta válida, sem aprovar caso haja erro. A recusa passa pelas mensagens 4.8–4.9. A aprovação com falta de peça segue 4.6; erros de consulta/gravação seguem 4.7, 5.4/5.5 e, se houver transação ativa, 6–6.3. O `opt` deveria explicitar a condição de confirmação do usuário, não apenas consulta válida/orçamento pendente. A aprovação é da decisão informada pelo cliente, registrada pelo atendente autenticado.

### UC13 — Figuras 5 e 6

| Passo atual do UC13 | Mensagens existentes |
|---|---|
| 1 — Selecionar OS | 1–1.5 |
| 2 — Verificar situação e apresentar peças e saldo | 2–2.1; explicitar a verificação da situação antes de liberar a operação |
| 3 — Informar peça e quantidade | 3 |
| 4 — Validar quantidade e disponibilidade inicialmente | Não está explicitado antes da confirmação. **Inserir** consulta/validação inicial e resposta. |
| 5 — Conferir e confirmar | 3.1–3.2 (mover para depois da validação inicial) |
| 6 — Revalidar estado, orçamento, saldo e chave | 4–4.5 e guardas |
| 7 — UC15: saída + saldo na mesma transação | 5–5.4 |
| 8 — Apresentar resultado e saldo | 7–7.1 |

O desvio por falta de peça (5.5–5.9) somente deve ocorrer quando o técnico identifica uma peça **necessária** e decide interromper o reparo (UC12); não deve ser automático para qualquer quantidade inválida. Diferenciar saldo insuficiente, quantidade inválida, estado incompatível e operação repetida. O cancelamento antes da confirmação não grava nada. Para uma nova peça, gerar nova chave após nova confirmação. Em confirmação incerta, consultar a chave antes de repetir; rollback somente se a transação estiver ativa. Restaurar ou descartar os objetos em memória após falha, para não exibir saldo não confirmado.

Ao corrigir as duas figuras, usar a mesma lista numerada de mensagens e guardas; os números acima são do desenho recebido, não são a numeração a impor ao desenho futuro.

## 4. Contratos de estados e métodos

| No diagrama de estados recebido | Ajuste proposto para seguir as classes e os casos de uso vigentes |
|---|---|
| `abrir()` | A criação de OS é a operação UC07. Usar evento de criação da instância sem invocar método inexistente, ou formalizar `abrir()` também na classe se aprovado. |
| `encaminharOrcamento()` | Substituir por `aguardarAprovacao()`, já presente em OrdemServico. |
| `registrarImpossibilidade()` | Substituir por `registrarSemReparo()`, já presente em OrdemServico. |
| `retomarReparo()` de Aguardando peça para Aguardando reparo antes do início | Não tratar reposição antes do início como retomada de reparo. Proposta: retornar a Aguardando reparo após confirmação de disponibilidade e então `iniciarReparo()`, ou seguir diretamente a Em reparo mediante confirmação pelo UC12. Alinhar o evento escolhido com o diagrama de classes. |
| `guardar origem` | Não criar atributo de origem sem necessidade: `inicioReparo` nulo/não nulo distingue espera anterior ao início de espera durante o reparo. Preservar a data original. |
| Aguardando peça após início, reparo inviável | Adicionar transição para Sem reparo por `registrarSemReparo()` [reparo iniciado e inviável], com motivo e histórico preservados, conforme UC18. |

Usar os estados exatamente como previstos: Aberta, Em diagnóstico, Aguardando aprovação, Aguardando reparo, Aguardando peça, Em reparo, Concluída, Recusada, Cancelada, Sem reparo, Entregue. O resultado permanece separado: Pendente, Reparo concluído, Orçamento recusado, Cancelado ou Sem reparo. Entregue não apaga resultado anterior.

RN04: cancelar exclusivamente com perfil Administrador, reparo não iniciado, sem consumo e ordem não encerrada. RN05: recusa sem cobrança de diagnóstico. RN06: impossibilidade após início sem cobrança pelo serviço, preservando as peças já consumidas. RN07 e RN11: pagamento integral único quando devido, antes da entrega; não registrar cobrança de ordem recusada, cancelada ou sem reparo. RN15: somente um orçamento pendente por OS, decisão registrada uma vez com data e responsável.

## 5. Para Otávio implementar e documentar

- **Seção 4:** pelo menos três telas (cadastro/registro, consulta/listagem, relatório/painel); para cada uma, indicar UC, RF e como os controles atendem aos passos. Proposta: abertura da OS (UC07/RF04), consulta de OS (UC08/RF05) e painel de relatórios (UC22/RF15), sem limitar a implementação funcional a essas três telas.
- **Seção 5:** tabela de decisão, alternativa e justificativa vinculada a RNF, restrição ou diagrama. DAO e Controller são papéis conceituais já usados nas Figuras 4–6. `BEGIN`, `COMMIT`, `ROLLBACK` e bloqueio são propostas de implementação: escolher mecanismo equivalente compatível com o banco e a tecnologia selecionados, garantindo RNF05. O professor pediu banco explícito na sequência, mas não determinou uma tecnologia específica.
- Banco: mapear as 15 classes, os vínculos e as multiplicidades. Preservar usuários, clientes e equipamentos com histórico; login único e proteção do último administrador ativo; senha com hash e salt; orçamento com pelo menos um item, uma linha por peça; pagamento único por OS; chaveOperacao única; estoque nunca negativo. Entradas e saídas devem atualizar saldo e movimentação de forma atômica. Garantir autorização no sistema, não apenas ocultando botões.
- Testar UC11 (aprovação com/sem estoque, recusa, orçamento já decidido, falha de gravação); UC13 (saldo suficiente, insuficiente, quantidade inválida, duplicidade, falha transacional e concorrência); retomada, cancelamento, impossibilidade, pagamento e entrega; usuários ativos/inativos e preservação do histórico. Usar a OS 142 como exemplo fictício, sem alegar testes executados antes de realmente fazê-los.
- **Seção 6:** conclusão com resultados reais do protótipo, objetivos da introdução, dificuldades/decisões revistas e possibilidades de evolução. Incluir fontes efetivamente consultadas para arquitetura e implementação nas referências.

## 6. Conferência final do grupo

O enunciado exige cada requisito em pelo menos um diagrama. RF01–RF17 possuem rastreabilidade textual aos casos de uso. RNF02, RNF03, RNF04, RNF05 e RNF06 têm representações previstas nas permissões, persistência, restrição de consulta, transação e senha. Reforçar a representação explícita de RNF01 (campos obrigatórios, mensagens) e RNF07 (formatação brasileira de datas e valores) com restrições/notas nas interfaces UML; verificar todos os 7 RNF e as 16 RN antes de marcar cobertura integral. Não confundir especificação com implementação validada.

Faltam as matrículas, os ajustes propostos nos desenhos, seções 4–6, protótipo executável e testes, fontes adicionais e conferência final da paginação/checklist. O Word contém as seções 4–6 reservadas para Otávio. O sumário está atualizado para esta versão e deverá ser recalculado após a conclusão. As figuras foram numeradas 1–8; as telas deverão começar na Figura 9. As referências anteriores foram mantidas; confirmar as datas estimadas dos materiais didáticos. Manter a atribuição de apoio de IA e verificar com a disciplina a forma exigida de declaração, sem importar regras de outro trabalho.

**Fontes da conferência:** `TechControl_Capa_Atualizada.docx` (seções 2 e 3.1–3.3); `TechControl_Integracao_Joao_Pedro.docx` (p. 1–5, diagramas, e p. 6–8, notas internas); `TechControl_Classes_Revisado.drawio`, `TechControl_Casos_de_Uso_24.drawio` e `TechControl_Objetos_Revisado.drawio`; `TrabalhoFinalAnaliseSistemas.pdf` (p. 3–6, critérios, formatação e entrega); modelo do professor (`eedbdbf9-8f9c-469e-9e10-c06e2db894f4.pdf`, p. 15–18, exemplos das quatro seções). Conferência documental, não execução do software.
