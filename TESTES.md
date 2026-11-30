# Registro de testes — TechControl

## Ambiente

Execução revisada em 30/11/2026, no Windows, com Python 3.14.5 do ambiente `.venv-1`, Flask 3.1.3 e SQLite local. O banco existente não foi apagado; os testes integrados usam identificadores únicos e limpeza dos próprios registros.

## Resultado geral

Comando executado:

```powershell
$env:PYTHONWARNINGS='ignore'
.\.venv-1\Scripts\python.exe -m unittest discover -s tests -q
```

Resultado detalhado da execução:

```text
Ran 40 tests in 8.588s
OK
RNF04: consulta de 1.000 ordens em 0.001607 s
```

O tempo é uma medição real deste ambiente e não uma garantia para outro computador.

## Cenários cobertos

| Cenário | Resultado |
|---|---|
| Login válido dos três perfis | Aprovado |
| Login inválido e usuário inativo | Aprovado |
| Permissões por perfil e último administrador | Aprovado |
| Cliente/equipamento e preservação de vínculos | Aprovado |
| Peças, saldo inicial zero e entrada | Aprovado |
| Abertura de OS, situação Aberta e resultado Pendente | Aprovado |
| Diagnóstico e mudança para Em diagnóstico | Aprovado |
| Orçamento de serviço/peça com itens e total em centavos | Aprovado |
| Aprovação/recusa única, sem baixa na aprovação | Aprovado |
| Reparo, consumo, saldo e chave única | Aprovado |
| Conclusão/impossibilidade e preservação histórica | Aprovado |
| Pagamento integral único e sem duplicidade | Aprovado |
| Recibo e entrega condicionada | Aprovado |
| Histórico e relatórios administrativos | Aprovado |
| Consulta de 1.000 ordens (RNF04) | Aprovado: 0,001607 s |

## Limitações

Não foi realizado teste real de concorrência entre dois processos, nem capturas automatizadas além das capturas locais desta revisão. Não foi possível conferir os diagramas UML que não estão presentes como arquivos-fonte nesta cópia.

## Pendências verificadas no código

- Existem operações duplicadas/legadas e rotas dedicadas em `app.py`.
- A chave de consumo é gerada automaticamente na ação do detalhe da OS, mas deve ser fornecida pela rota dedicada.
- Existem transações explícitas nas decisões críticas e no estoque, mas não uma máquina de estados centralizada.
- Não há CSRF nem implantação em produção.
