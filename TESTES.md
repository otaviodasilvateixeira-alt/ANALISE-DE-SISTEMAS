# Registro de testes — TechControl

## Ambiente

Os testes foram executados em 29/11/2026, no Windows, com Python do ambiente `.venv`, Flask 3.1.3 e SQLite local. O banco demo existente não foi apagado. O teste de integração usa identificadores únicos e remove seus próprios registros ao terminar.

## Resultado geral

Comando executado:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -q
```

Resultado obtido:

```text
Ran 40 tests in 9.526s
OK
RNF04: consulta de 1.000 ordens em 0.003021 s
```

O tempo acima é uma medição real deste ambiente e não deve ser tratado como garantia para outro computador.

## Cenários

| Cenário | Resultado esperado | Resultado obtido | Situação |
|---|---|---|---|
| Login válido dos três perfis | Sessão autenticada e dashboard | Aprovado nos testes de autenticação | Aprovado |
| Login inválido e usuário inativo | Acesso recusado | Acesso recusado | Aprovado |
| Permissões por perfil | Técnico não gerencia clientes; relatórios só para administrador | Bloqueios verificados | Aprovado |
| Cliente e equipamento | Equipamento vinculado ao cliente | Cadastro, alteração, consulta e bloqueio de vínculo inválido verificados | Aprovado |
| Peça e entrada | Peça inicia em zero e entrada atualiza saldo/movimentação | Saldo e movimentação persistidos | Aprovado |
| Abertura de OS | Situação Aberta, resultado Pendente, responsável e data | Verificado | Aprovado |
| Diagnóstico | Técnico registra diagnóstico e OS vai para Em diagnóstico | Verificado | Aprovado |
| Orçamento de serviço/peça | Itens válidos, total em centavos e um pendente | Verificado | Aprovado |
| Aprovação/recusa | Decisão única; aprovação consulta estoque sem baixa | Verificado | Aprovado |
| Reparo e consumo | Reparo aprovado; saída com saldo, transação e chave única | Verificado | Aprovado |
| Conclusão/impossibilidade | Resultado correto e consumo preservado | Verificado | Aprovado |
| Pagamento | Integral, válido e sem duplicidade | Verificado | Aprovado |
| Recibo | Tela simples com dados do recebimento e impressão do navegador | HTTP 200 e conteúdo TechControl verificados | Aprovado |
| Entrega | Exige pagamento quando há cobrança; permite casos sem cobrança | Verificado | Aprovado |
| Histórico/relatório | Dados consultados do SQLite | Detalhe e relatório administrativos carregaram | Aprovado |
| RNF04 | Consulta de até 1.000 ordens medida | 0,003021 s para 1.000 ordens no teste | Aprovado |

## Cenário adicional fictício OS 142

O diagrama de objetos citado pelo usuário não está disponível em arquivo separado nesta cópia. Portanto, OS 142, orçamento de R$ 230,00 e consumo de um SSD são tratados aqui somente como cenário demonstrativo fictício. O teste integrado reproduziu esses valores com um ID gerado pelo banco, sem forçar o número 142 e sem alterar registros existentes.

## Regras de negócio

As regras verificáveis no código e no schema foram exercitadas: unicidade de login/código, vínculos, quantidades e valores positivos/não negativos, orçamento pendente único, pagamento único, saldo não negativo, chave de movimentação, transações de estoque, cancelamento protegido, decisão única, aprovação antes do reparo, entrega condicionada ao pagamento e preservação histórica. A conferência literal das 16 regras contra o documento integrado permanece limitada porque o DOCX original não está no projeto.

## Limitações do teste

Não foi realizado teste de concorrência entre dois processos reais nem captura automatizada de tela. Também não foi possível afirmar correspondência dos diagramas UML ausentes.
