# TechControl

Protótipo acadêmico local para gestão de assistência técnica, clientes, equipamentos, ordens de serviço e estoque.

## Tecnologias

- Python 3.13;
- Flask 3.1.3;
- HTML/Jinja, CSS e JavaScript básico do navegador;
- SQLite (`sqlite3`);
- `unittest`;
- Git.

## Dependências e instalação

Com o Python instalado, no PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Banco e dados fictícios

```powershell
.\.venv\Scripts\python.exe -m database.init_db
.\.venv\Scripts\python.exe -m database.seed_demo
```

Os comandos são idempotentes: inicializam/atualizam o banco e não apagam dados existentes. As contas e peças demo são fictícias e destinadas somente à apresentação local.

## Execução

```powershell
.\.venv\Scripts\python.exe app.py
```

Acesse `http://127.0.0.1:5000/`.

Contas demo: `admin/admin123` (Administrador), `atendente/atendente123` (Atendente) e `tecnico/tecnico123` (Técnico).

## Testes

```powershell
$env:PYTHONWARNINGS='ignore'
.\.venv\Scripts\python.exe -m unittest discover -s tests -q
```

O resultado efetivamente obtido nesta revisão foi de 40 testes aprovados. O teste de carga cria e consulta 1.000 ordens fictícias em banco local e remove esses registros ao final.

## Estrutura

`app.py` contém as rotas Flask atuais; `database/` contém schema, conexão, inicialização e dados demo; `templates/` contém as telas; `static/css/` contém o estilo; `tests/` contém testes automatizados; `docs/` contém as referências disponíveis; `TESTES.md` e `SECOES_4_5_6.md` registram a revisão e a documentação acadêmica.

## Limitações conhecidas

O DOCX integrado citado pelo trabalho não está presente nesta cópia do projeto. Há um PDF e um Markdown de repasse disponíveis. O sistema é um protótipo acadêmico local: não possui emissão fiscal, integração bancária, implantação em produção ou proteção CSRF.
