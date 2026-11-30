# Seções 4, 5 e 6 — TechControl

## 4. Telas do sistema

As telas abaixo devem ser ilustradas com capturas reais do navegador, mantendo o padrão visual solicitado pelo professor. Nesta execução não há ferramenta de captura de tela disponível; por isso, os prints devem ser tirados localmente após iniciar a aplicação.

### Figura 9 — Abertura de ordem de serviço (UC07/RF04)

Capturar `http://127.0.0.1:5000/ordem/nova` autenticado como Administrador ou Atendente, com cliente, equipamento e defeito preenchidos. O botão **Salvar** corresponde ao passo de confirmar a abertura; o sistema valida o vínculo cliente/equipamento, grava responsável e data, e inicia a situação como `Aberta` e o resultado como `Pendente`.

### Figura 10 — Consulta de ordens de serviço (UC08/RF05)

Capturar `http://127.0.0.1:5000/ordens` com a tabela e pelo menos um filtro preenchido. Os filtros número, cliente e situação correspondem à consulta do caso de uso; a ação **Visualizar** abre os detalhes e o histórico da OS.

### Figura 11 — Relatórios administrativos (UC22/RF15)

Capturar `http://127.0.0.1:5000/relatorios` autenticado como Administrador, exibindo filtros e tabelas. A tela consulta ordens, movimentações e saldos diretamente do banco; deve ser apresentada com data/hora da captura na legenda conforme o padrão do professor.

## 5. Decisões técnicas e arquitetura

| Decisão | Justificativa | Relação com o trabalho |
|---|---|---|
| Python + Flask | Baixa complexidade e rotas HTTP simples | Adequado a protótipo administrativo e aos casos de uso |
| SQLite | Persistência local sem servidor separado | Atende ao protótipo e mantém histórico entre execuções |
| HTML/Jinja + CSS | Formulários, tabelas e menu reutilizável | Representa as telas administrativas solicitadas |
| JavaScript básico | Seleção de equipamentos por cliente e impressão do recibo | Apoia interação sem dependências externas |
| Valores em centavos | Evita arredondamento binário de moeda | Atende às regras de orçamento e pagamento |
| Foreign keys, índices e triggers SQLite | Integridade, vínculos e consultas | Apoia regras de negócio e histórico |
| Sessão e perfis no servidor | Autorização não depende apenas do menu | Atende aos três perfis e aos casos de uso |
| Testes `unittest` | Ferramenta incluída no Python | Permite verificar fluxos e exceções localmente |

## 6. Conclusão

Os resultados reais desta revisão mostram um protótipo local funcional para o fluxo principal: autenticação, cadastros, estoque, ordem de serviço, diagnóstico, orçamento, decisão, reparo, consumo, conclusão, pagamento, recibo, entrega e relatórios. A suíte executada aprovou 40 testes, incluindo um fluxo integrado e uma consulta medida com 1.000 ordens fictícias em 0,003021 s nesta execução.

As principais decisões foram manter Flask e SQLite, usar centavos para valores monetários, transações para estoque e autorização no back-end. A principal limitação da revisão acadêmica é a ausência do DOCX integrado e dos diagramas UML originais na pasta recebida; por isso, não foram inventadas confirmações sobre figuras não disponíveis. Também permanecem como evolução possível a separação completa do `app.py`, CSRF, testes reais de concorrência, implantação e integrações externas.

Fontes técnicas efetivamente consultadas: `docs/AGENTS.md`, `docs/TechControl_Conferencia_e_Repasse_Otavio (1).md`, `docs/DIAGRAMAS_SEQUENCIA_BASE.md`, o PDF disponível em `docs/`, o código-fonte, o schema SQLite e a documentação oficial das bibliotecas instalada no ambiente. O apoio de IA foi utilizado para análise, organização, implementação, testes e redação desta documentação; os resultados numéricos foram obtidos por comandos executados no projeto.
