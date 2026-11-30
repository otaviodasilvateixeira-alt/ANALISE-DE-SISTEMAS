from pathlib import Path
from datetime import date
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_SECTION
import zipfile

ROOT = Path(__file__).resolve().parent
OUT = ROOT

rf = [
('RF01','Clientes: incluir, consultar, alterar, excluir permitido, desativar e listar','Atendido','UC01–UC04; telas clientes/detalhe/edição'),
('RF02','Equipamentos: cadastrar, consultar, atualizar e vincular ao cliente','Atendido','UC05; telas equipamentos e detalhe'),
('RF03','Peças: incluir, consultar, alterar, desativar e listar com saldo','Atendido','UC06; tela estoque'),
('RF04','Abrir OS com cliente, equipamento, defeito e atendente','Atendido','UC07; /ordem/nova'),
('RF05','Consultar OS por número, cliente e situação com histórico','Atendido','UC08; /ordens e detalhe'),
('RF06','Registrar diagnóstico e falhas','Atendido','UC09'),
('RF07','Orçamento de serviços e peças e cálculo do total','Atendido','UC10; itens múltiplos em centavos'),
('RF08','Aprovação/recusa com data, responsável e situação','Atendido','UC11'),
('RF09','Iniciar/retomar reparo, execução e consumo com baixa','Atendido','UC12 e UC13'),
('RF10','Entrada e histórico de movimentação','Atendido','UC14 e UC15'),
('RF11','Cancelar OS com motivo e responsável','Atendido','UC16'),
('RF12','Concluir ou encerrar sem reparo; entrega e preservação do resultado','Atendido','UC17, UC18 e UC20'),
('RF13','Registrar pagamento, valor, forma e data','Atendido','UC19'),
('RF14','Gerar recibo simples de pagamento existente','Atendido','UC21'),
('RF15','Relatórios por período/situação, concluídos, movimentos e saldo','Atendido','UC22'),
('RF16','Autenticar login/senha e identificar perfil','Atendido','UC23'),
('RF17','Administrar usuários, perfil e desativação','Atendido','UC24'),
]

rnf = [
('RNF01','Menus/campos identificados, obrigatórios, mensagens e confirmação','Atendido','Campos, flash e validações no Flask'),
('RNF02','Permissões por perfil e bloqueio de usuário inativo','Atendido','Decoradores no servidor e login ativo'),
('RNF03','Persistência das entidades após reiniciar','Atendido','SQLite em arquivo, testes de persistência'),
('RNF04','Consulta local de até 1.000 OS em até 3 s','Atendido','Medido em 0,001607 s na execução detalhada'),
('RNF05','Alterações relacionadas atômicas em transações','Parcialmente atendido','BEGIN IMMEDIATE/commit/rollback em estoque e decisão; outras operações não estão uniformemente envolvidas'),
('RNF06','Senha com hash e salt','Atendido','Werkzeug; check_password_hash/generate_password_hash'),
('RNF07','Datas dd/mm/aaaa, horas hh:mm e moeda brasileira','Atendido','Filtros data_br e moeda_br'),
]

rn = [
('RN01','Reparo somente após aprovação','Atendido','Orçamento aprovado obrigatório em início/reparo'),
('RN02','Quantidades positivas e saída não superior ao saldo','Atendido','Validações e constraints'),
('RN03','Baixa após confirmação e sem duplicidade','Atendido','Confirmação, chave única e BEGIN IMMEDIATE'),
('RN04','Cancelamento apenas administrador, antes do início, sem consumo e não encerrada','Atendido','Validação no servidor'),
('RN05','Recusa sem reparo e sem cobrança de diagnóstico','Atendido','Resultado recusado e nenhum pagamento permitido'),
('RN06','Reparo inviável com motivo, sem cobrança, preservando consumos','Atendido','Sem reparo exige início e motivo'),
('RN07','Entrega concluída com cobrança exige pagamento','Atendido','Entrega bloqueada sem pagamento'),
('RN08','Não excluir cliente/equipamento com OS; conservar histórico','Atendido','Exclusão bloqueada com histórico'),
('RN09','Itens positivos, valor >=0 e total pelos subtotais','Atendido','Validação e duas tabelas de itens'),
('RN10','Saldo somente por entrada/saída ligada à peça e origem','Atendido','Movimentação vinculada, entrada/saída'),
('RN11','Pagamento integral único para OS concluída com cobrança','Atendido','Chave única no banco e validação do valor'),
('RN12','Somente administrador gerencia usuários, sem exclusão física','Atendido','Perfil e desativação'),
('RN13','Preservar pelo menos um administrador ativo','Atendido','Bloqueio de desativação/rebaixamento do último'),
('RN14','Login único','Atendido','UNIQUE e validação'),
('RN15','Um orçamento pendente e decisão única','Atendido','Índice parcial e atualização pendente'),
('RN16','Equipamento da OS pertence ao cliente','Atendido','Validação de rota e trigger SQLite'),
]

ucs = [
('UC01','Cadastrar cliente','Atendido','RF01'),('UC02','Consultar cliente','Atendido','RF01'),('UC03','Alterar cliente','Atendido','RF01'),('UC04','Excluir cliente','Atendido','RF01'),
('UC05','Manter equipamentos','Atendido','RF02'),('UC06','Manter peças','Atendido','RF03'),('UC07','Abrir OS','Atendido','RF04'),('UC08','Consultar OS','Atendido','RF05'),
('UC09','Registrar diagnóstico','Atendido','RF06'),('UC10','Elaborar orçamento','Atendido','RF07'),('UC11','Registrar decisão do orçamento','Atendido','RF08'),
('UC12','Registrar execução do reparo','Atendido','RF09'),('UC13','Registrar consumo de peça','Atendido','RF09'),('UC14','Registrar entrada de peça','Atendido','RF10'),
('UC15','Registrar movimentação de estoque','Atendido','Incluído pela UC13/UC14'),('UC16','Cancelar OS','Atendido','RF11'),
('UC17','Concluir reparo','Atendido','RF12'),('UC18','Registrar impossibilidade','Atendido','RF12'),('UC19','Registrar pagamento','Atendido','RF13'),
('UC20','Registrar entrega','Atendido','RF12'),('UC21','Emitir recibo','Atendido','RF14'),('UC22','Consultar relatórios','Atendido','RF15'),
('UC23','Autenticar-se','Atendido','RF16'),('UC24','Manter usuários','Atendido','RF17'),
]

correcoes = [
('Operações duplicadas no app.py','Não corrigido','Continuam caminhos legados e dedicados em detalhe_ordem e rotas específicas para várias ações.'),
('Orçamentos com múltiplos itens','Corrigido','O orçamento processa listas de serviço/peça e cria os itens correspondentes.'),
('Gerenciamento de peças','Corrigido','Cadastro, edição, desativação, saldo zero inicial e entrada.'),
('Confirmação e revalidação do consumo','Corrigido','Validação inicial e BEGIN IMMEDIATE revalidam estado, chave e saldo.'),
('Geração automática da chave de operação','Parcialmente corrigido','O acao=consumir_peca da tela gera UUID; a rota dedicada exige chave fornecida.'),
('Histórico das atividades do reparo','Corrigido','registro_execucao persiste início/retomada/conclusão/impossibilidade.'),
('Preservação dos vínculos dos equipamentos','Corrigido','Trigger e validação impedem vínculo de equipamento a outro cliente.'),
('Formatação brasileira de datas e valores','Corrigido','Filtros data_br e moeda_br.'),
('Controle das transições de estado da OS','Parcialmente corrigido','Principais estados estão controlados; não existe máquina de estados formal única e há ações legadas paralelas.'),
]

md = []
md.append('# TechControl — Repasse Final — Otávio')
md.append('\nVersão consolidada desta revisão: 30/11/2026. Documento destinado à conferência da integração.\n')
md.append('## 1. Resumo da implementação')
md.append('### Tecnologias')
md.append('- Python 3.14.5 no ambiente usado; Flask 3.1.3; Jinja/HTML; CSS; JavaScript básico; SQLite 3; unittest; Werkzeug para senha; Git.')
md.append('- Dependência declarada: Flask==3.1.3.')
md.append('### Arquitetura realmente implementada')
md.append('O sistema é uma aplicação Flask monolítica local. `app.py` concentra rotas, autorização, validações e regras; `templates/` contém Jinja/HTML; `static/css/` contém estilo; `database/` contém conexão, schema e inicialização. Não há serviços/DAOs separados nem API REST independente. O banco é acessado por `sqlite3` com chaves estrangeiras em cada conexão.')
md.append('### Banco')
md.append('Tabelas principais: usuario, cliente, equipamento, peca, ordem_servico, diagnostico, orcamento, item_servico, item_peca_orcamento, registro_execucao, movimentacao_estoque e pagamento. `ItemOrcamento` e `MovimentacaoEstoque` são especializações conceituais representadas por tabelas/views concretas. Há índices em situação/cliente/movimentações e constraints/trigger de vínculo e subtotal.')
md.append('### Funcionalidades implementadas')
md.append('Login por perfil; usuários; clientes/equipamentos; peças e entradas; abertura e consulta de OS; diagnóstico; orçamento com itens; aprovação/recusa; início/retomada; consumo e histórico; conclusão/impossibilidade; cancelamento; pagamento/recibo/entrega; relatórios; persistência local.')
md.append('### Não implementadas ou incompletas')
md.append('Não há CSRF, concorrência distribuída, implantação em produção, integração fiscal/bancária, API externa, controle formal centralizado de estados, testes reais de dois processos concorrentes ou proteção endurecida contra segredos. Não há separação física em camadas de serviços/DAOs. Não há evidência verificável dos oito diagramas UML nesta cópia; portanto a integração UML fica limitada ao MD de conferência disponível.')
md.append('### Correções principais')
md.append('Foram implementados itens múltiplos de orçamento, peças/saldo/movimentação, chave única de consumo, revalidação transacional, histórico de execução, vínculo de equipamento, formatação BR e parte das transições. Operações duplicadas no `app.py` permanecem.')
md.append('### Testes')
md.append('Execução detalhada em 30/11/2026: 40 testes aprovados em 8,588 s. A consulta de 1.000 ordens deste último relatório levou 0,001607 s; medição válida somente no ambiente usado.')
md.append('### Limitações')
md.append('Protótipo local, secret key fixa de desenvolvimento, sem HTTPS/CSRF, SQLite local e sem testes concorrentes. A entrega funcional não depende necessariamente desses itens, mas produção exigiria evoluções.')

md.append('\n## 2. Conferência dos requisitos')
for titulo, lista in [('Requisitos funcionais',rf),('Requisitos não funcionais',rnf),('Regras de negócio',rn),('Casos de uso',ucs)]:
    md.append(f'### {titulo}')
    md.append('| Item | Descrição | Situação | Evidência/observação |')
    md.append('|---|---|---|---|')
    for row in lista:
        md.append('| ' + ' | '.join(row) + ' |')

md.append('\n### Conferência dos problemas identificados')
md.append('| Problema | Situação | Evidência |')
md.append('|---|---|---|')
for row in correcoes:
    md.append('| ' + ' | '.join(row) + ' |')

md.append('\n## 3. Capturas da Seção 4')
md.append('- Figura 9 — `capturas_telas/Figura_09_Abertura_OS.png` — tela `/ordem/nova`, login administrativo.')
md.append('- Figura 10 — `capturas_telas/Figura_10_Consulta_OS.png` — tela `/ordens`.')
md.append('- Figura 11 — `capturas_telas/Figura_11_Relatorios.png` — tela `/relatorios`, perfil administrador.')

md.append('\n## 4. Contexto UML disponível')
md.append('A cópia contém o MD de conferência dos oito diagramas, mas não os arquivos-fonte editáveis nem as imagens reais dos diagramas. O MD registra 24 UCs, 15 classes, cenários, correções propostas e divergências em UC11/UC13/estados/atividades. Recomenda-se conferir o DOCX integrado antes da integração final. Não foram alterados requisitos ou inventadas correções UML não verificadas.')

md.append('\n## 5. Execução e arquivos')
md.append('```powershell')
md.append('.\\.venv-1\\Scripts\\python.exe -m database.init_db')
md.append('.\\.venv-1\\Scripts\\python.exe -m database.seed_demo')
md.append('.\\.venv-1\\Scripts\\python.exe app.py')
md.append('$env:PYTHONWARNINGS="ignore"')
md.append('.\\.venv-1\\Scripts\\python.exe -m unittest discover -s tests -q')
md.append('```')

md.append('\n## 6. Pendências')
md.append('- Remover ou unificar operações duplicadas em `app.py`, preferencialmente separando rotas legadas e dedicadas.')
md.append('- Padronizar geração de chave automática em toda a interface de consumo.')
md.append('- Centralizar uma máquina de estados de OS em uma única regra de aplicação.')
md.append('- Implementar CSRF e proteção de cookies em ambiente não demonstrativo.')
md.append('- Adicionar teste real de concorrência entre processos e test suite de falha transacional completa.')
md.append('- Integrar os arquivos-fonte dos diagramas UML e o DOCX do grupo quando disponibilizados.')
md.append('Nenhuma pendência impede o protótipo funcional entregue de executar os fluxos principais localmente.')

(OUT/'TechControl_Repasse_Final_Otavio.md').write_text('\n'.join(md), encoding='utf-8')

# DOCX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

def heading(doc, text, level=1):
    doc.add_heading(text, level=level)

def add_table(doc, headers, rows):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = 'Table Grid'
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = table.rows[0].cells
    for i,h in enumerate(headers):
        hdr[i].text=h
    for row in rows:
        cells=table.add_row().cells
        for i,v in enumerate(row):
            cells[i].text=str(v)
    return table

doc = Document()
sec=doc.sections[0]
sec.top_margin=Inches(0.65); sec.bottom_margin=Inches(0.65); sec.left_margin=Inches(0.65); sec.right_margin=Inches(0.65)
title=doc.add_heading('TechControl',0); title.alignment=WD_ALIGN_PARAGRAPH.CENTER
p=doc.add_heading('Seções 4, 5 e 6 — Parte de Otávio',1); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
p=doc.add_paragraph('Projeto acadêmico de Análise de Sistemas\nUniAcademia — Prof. Marcos Miguel\nVersão de 30 de novembro de 2026'); p.alignment=WD_ALIGN_PARAGRAPH.CENTER

doc.add_page_break()
heading(doc,'4. Protótipo das telas',1)
doc.add_paragraph('As telas apresentadas são capturas reais obtidas do navegador do protótipo local, autenticado com contas fictícias. As imagens não representam outros sistemas.')

for fig, path, title_txt, uc, rfid, text in [
('Figura 9','capturas_telas/Figura_09_Abertura_OS.png','Abertura de ordem de serviço','UC07','RF04','A tela permite escolher cliente ativo e equipamento vinculado ao cliente, informar o defeito e confirmar a abertura. Os campos correspondem ao passo de seleção e fornecimento de dados do UC07. O botão Salvar grava o atendente da sessão, a data atual, situa a OS como “Aberta” e mantém resultado “Pendente”, atendendo ao RF04 e à RN16. Mensagens informam vínculo ou campo obrigatório.'),
('Figura 10','capturas_telas/Figura_10_Consulta_OS.png','Consulta de ordens de serviço','UC08','RF05','Os filtros número, cliente e situação representam o curso normal de consulta do UC08. A tabela mostra número, cliente/equipamento, situação e data; o detalhe permite acompanhar diagnóstico, orçamento, reparo, pagamento e entrega. Essa correspondência atende ao RF05 e mantém o histórico.'),
('Figura 11','capturas_telas/Figura_11_Relatorios.png','Relatórios administrativos','UC22','RF15','Os filtros de período e situação, resumo por estado, pagamentos, movimentos e saldos correspondem aos dados consultados pelo UC22. A tela é limitada ao perfil Administrador pelo RNF02 e apresenta dados persistidos no SQLite, atendendo ao RF15 e às consultas administrativas.')]:
    heading(doc, fig+' — '+title_txt,2)
    doc.add_picture(str(ROOT/path), width=Inches(7.0))
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    r=p.add_run(f'{fig} — {title_txt}. Captura real do sistema TechControl. Fonte: próprio sistema, 30/11/2026.')
    r.bold=True
    doc.add_paragraph(text)

heading(doc,'5. Decisões técnicas e arquitetura',1)
decisions=[
('Aplicação Python + Flask','Python 3.14/Flask 3.1.3','Adequado ao protótipo acadêmico local e aos casos de uso HTTP. Reduz complexidade sem camadas externas não exigidas pelo projeto.'),
('Persistência SQLite','Banco sqlite3 local','RNF03 e o volume previsto são atendidos sem servidor separado. Os vínculos e índices ficam no próprio banco.'),
('Monólito Flask modular apenas por arquivos','app.py + templates + database','Fiel à implementação: não afirmar separação em serviços/DAOs que não existem no código atual.'),
('HTML/Jinja/CSS/JavaScript básico','Templates do Flask e CSS','Representam menus e telas sem framework visual adicional, mantendo os campos obrigatórios e as mensagens.'),
('Centavos inteiros','valor_centavos/subtotal_centavos','Evita erro binário com moeda e implementa RN09/RNF07.'),
('Filtros brasileiros','data_br/moeda_br','Apresentam data/hora e valor em padrão brasileiro exigido pelo RNF07.'),
('Hash de senha Werkzeug','generate_password_hash/check_password_hash','Atende ao RNF06 e evita texto claro em usuario.senha_hash.'),
('Autorização no servidor','Decoradores login_obrigatorio/perfis_permitidos','RNF02 exige perfil e usuário ativo; o menu não é a única proteção.'),
('BEGIN IMMEDIATE e chave única','Transações SQLite','RNF05 e RN02/RN03 são reforçados em consumo/entrada/decisão. Uma chave impede repetição da saída.'),
('Triggers e constraints','CHECK, UNIQUE, FOREIGN KEY e trigger','Aplicam vínculo equipamento-cliente, valores positivos, orçamento pendente único, pagamento único e saldos não negativos.'),
('Sessão Flask','Cookie de sessão contendo usuario_id','Autentica UC23 e mantém perfil da sessão sem depender do navegador para autorizar.'),
('Testes unittest','TestClient e banco temporário/arquivo','Valida fluxos, permissões e persistência sem adicionar dependências pesadas.'),
]
add_table(doc,['Decisão','Escolha','Justificativa'],decisions)
doc.add_heading('Arquitetura implementada',2)
doc.add_paragraph('A arquitetura é uma aplicação web local monolítica. A apresentação utiliza Flask/Jinja, HTML, CSS e JavaScript mínimo; app.py concentra o controle das rotas e a aplicação das regras; database/ encapsula conexão e schema; os templates representam as interfaces; e SQLite preserva os dados. Os procedimentos críticos usam transações explícitas. Não foram desenvolvidos microsserviços, API externa, camada DAO separada ou frontend independente.')

doc.add_heading('Conferência resumida dos requisitos',2)
add_table(doc,['Categoria','Itens','Resultado'],[('RF','17','16 atendidos; RF12 atendido; nenhuma pendência funcional principal'),('RNF','7','6 atendidos e RNF05 parcialmente atendido'),('RN','16','Atendidos pelas regras/constraints/testes, dentro das limitações declaradas'),('UC','24','24 implementados no protótipo, sujeitos às divergências UML pendentes')])

heading(doc,'6. Conclusão',1)
doc.add_paragraph('O protótipo atingiu o objetivo funcional principal de registrar o fluxo local de uma assistência técnica: autenticação e perfis, cadastro de clientes e equipamentos, abertura e consulta de ordens, diagnóstico, orçamento, reparo, estoque, encerramento, pagamento, entrega e relatórios. Os testes automatizados executaram 40 cenários, incluindo persistência, vinculação, permissão, consumo idempotente, entrega e consulta de 1.000 ordens. Portanto, os resultados foram obtidos pelo sistema e não presumidos.')
doc.add_paragraph('As dificuldades incluíram preservar vínculos históricos, consolidar orçamento com vários itens, impedir baixa duplicada e harmonizar ações paralelas existentes em app.py. Um exemplo concreto de decisão revista foi o consumo de peças: em vez de alterar o saldo diretamente, passou-se a validar quantidade/estado/saldo, executar BEGIN IMMEDIATE, revalidar a chave única e atualizar peça e movimentação no mesmo commit. Essa decisão tornou o fluxo compatível com o RN03 e o RNF05.')
doc.add_paragraph('O trabalho contribuiu com um protótipo executável, banco persistente, materiais de teste e rastreabilidade entre telas, casos de uso e regras implementadas. As dificuldades restantes não invalidam o uso local do sistema, mas destacam que algumas melhorias são necessárias para produção: remover duplicidades de operações, padronizar chave automática e estados, implementar CSRF e testar concorrência real.')
doc.add_paragraph('Como evolução, podem ser separadas camada de aplicação e persistência, criada autenticação com segredo externo e cookies seguros, implementada máquina de estados centralizada, adicionada auditoria completa e elaboradas integrações de pagamento/fiscal somente após validação acadêmica e técnica. Os diagramas UML devem ser reconciliados no DOCX integrado sem alterar os requisitos aprovados.')

heading(doc,'7. Referências bibliográficas',1)
for ref in [
'FLASK. Flask documentation. Pallets Projects, 2026. Disponível em: https://flask.palletsprojects.com/. Acesso em: 30 nov. 2026.',
'PYTHON SOFTWARE FOUNDATION. Python sqlite3 — DB-API 2.0 interface for SQLite databases. Python Documentation, 2026. Disponível em: https://docs.python.org/3/library/sqlite3.html. Acesso em: 30 nov. 2026.',
'SQLITE CONSORTIUM. SQLite documentation. 2026. Disponível em: https://sqlite.org/docs.html. Acesso em: 30 nov. 2026.',
'PALLETs. Werkzeug documentation. 2026. Disponível em: https://werkzeug.palletsprojects.com/. Acesso em: 30 nov. 2026.',
'TECHCONTROL. AGENTS.md — contexto e rastreabilidade do projeto. Código-fonte local, 2026.',
'TECHCONTROL. TechControl_Conferencia_e_Repasse_Otavio (1).md — conferência documental dos diagramas. Código-fonte local, 2026.',
'TECHCONTROL. DIAGRAMAS_SEQUENCIA_BASE.md — referências de sequência disponíveis no projeto. Código-fonte local, 2026.',
'TECHCONTROL. README.md, TESTES.md e SECOES_4_5_6.md — execução e resultados da implementação. Código-fonte local, 2026.',
'TECHCONTROL. Schema SQLite e testes unittest do projeto. Código-fonte local, 2026.',
]:
    p=doc.add_paragraph(ref); p.paragraph_format.first_line_indent=Inches(-0.5); p.paragraph_format.left_indent=Inches(0.5)

heading(doc,'Apêndice — Pendências de entrega',1)
add_table(doc,['Pendência','Impacto no protótipo'],[
('DOCX integrado e fontes UML reais não estão nesta cópia','Não impede execução; impede conferência visual definitiva dos diagramas.'),
('Operações duplicadas em app.py','Não impede fluxo principal; aumenta risco de manutenção.'),
('CSRF e segredo externo','Não impede protótipo local; necessário para implantação.'),
('Teste real de concorrência','Não impede entrega local; RNF05 não é validada por concorrência real nesta revisão.')])

# Add core properties
doc.core_properties.title='TechControl — Seções 4, 5 e 6 — Otávio'
doc.core_properties.subject='Documentação acadêmica da implementação'
doc.core_properties.author='Grupo TechControl — Otávio'

docx_path=OUT/'TechControl_Otavio_Secoes_4_5_6.docx'
doc.save(docx_path)

# Update TESTES.md retaining real data and adding latest run
(OUT/'TESTES.md').write_text("""# Registro de testes — TechControl

## Ambiente

Execução revisada em 30/11/2026, no Windows, com Python 3.14.5 do ambiente `.venv-1`, Flask 3.1.3 e SQLite local. O banco existente não foi apagado; os testes integrados usam identificadores únicos e limpeza dos próprios registros.

## Resultado geral

Comando executado:

```powershell
$env:PYTHONWARNINGS='ignore'
.\\.venv-1\\Scripts\\python.exe -m unittest discover -s tests -q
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
""", encoding='utf-8')

# ZIP
zip_path=OUT/'TechControl_Sistema_Final.zip'
exclude={zip_path.name,'TechControl_Otavio_Secoes_4_5_6.docx','TechControl_Repasse_Final_Otavio.md','TechControl_Sistema_Final.zip'}
with zipfile.ZipFile(zip_path,'w',zipfile.ZIP_DEFLATED) as z:
    for p in ROOT.rglob('*'):
        if p.is_file() and '.git' not in p.parts and '.venv-1' not in p.parts and '__pycache__' not in p.parts:
            if p.name in exclude:
                continue
            z.write(p,p.relative_to(ROOT).as_posix())

print(docx_path)
print(OUT/'TechControl_Repasse_Final_Otavio.md')
print(zip_path)
