from functools import wraps
import sqlite3
import uuid

from flask import Flask, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from database.connection import get_connection, initialize_database


app = Flask(__name__)
app.secret_key = "techcontrol-desenvolvimento-local"
initialize_database()


def seed_admin():
    with get_connection() as db:
        if not db.execute("SELECT id FROM usuario WHERE login = ?", ("admin",)).fetchone():
            db.execute(
                "INSERT INTO usuario (nome, login, senha_hash, perfil) VALUES (?, ?, ?, ?)",
                ("Administrador", "admin", generate_password_hash("admin123"), "ADMINISTRADOR"),
            )


seed_admin()


def usuario_atual():
    if "usuario_id" not in session:
        return None
    with get_connection() as db:
        return db.execute("SELECT * FROM usuario WHERE id = ? AND ativo = 1", (session["usuario_id"],)).fetchone()


def login_obrigatorio(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not usuario_atual():
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def perfis_permitidos(*perfis):
    def decorator(view):
        @wraps(view)
        @login_obrigatorio
        def wrapped(*args, **kwargs):
            if usuario_atual()["perfil"] not in perfis:
                flash("Seu perfil não possui permissão para essa operação.", "erro")
                return redirect(url_for("dashboard"))
            return view(*args, **kwargs)
        return wrapped
    return decorator


@app.context_processor
def contexto_global():
    return {"usuario": usuario_atual()}


@app.route("/")
def inicio():
    return redirect(url_for("dashboard")) if usuario_atual() else render_template("inicio.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        login_informado = request.form.get("login", "").strip()
        senha = request.form.get("senha", "")
        with get_connection() as db:
            user = db.execute("SELECT * FROM usuario WHERE login = ?", (login_informado,)).fetchone()
        if user and user["ativo"] and check_password_hash(user["senha_hash"], senha):
            session.clear()
            session["usuario_id"] = user["id"]
            return redirect(url_for("dashboard"))
        flash("Login ou senha inválidos.", "erro")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_obrigatorio
def dashboard():
    with get_connection() as db:
        clientes = db.execute("SELECT COUNT(*) AS total FROM cliente WHERE ativo = 1").fetchone()["total"]
        pecas = db.execute("SELECT COALESCE(SUM(saldo), 0) AS total FROM peca WHERE ativo = 1").fetchone()["total"]
        ordens = db.execute("SELECT situacao, COUNT(*) AS total FROM ordem_servico GROUP BY situacao").fetchall()
        recentes = db.execute("SELECT os.*, c.nome AS cliente_nome FROM ordem_servico os JOIN cliente c ON c.id = os.cliente_id ORDER BY os.id DESC LIMIT 5").fetchall()
    contagem = {row["situacao"]: row["total"] for row in ordens}
    return render_template("dashboard.html", clientes=clientes, pecas=pecas, contagem=contagem, recentes=recentes)


@app.route("/clientes", methods=["GET", "POST"])
@perfis_permitidos("ADMINISTRADOR", "ATENDENTE")
def clientes():
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        if not nome:
            flash("O nome do cliente é obrigatório.", "erro")
        else:
            with get_connection() as db:
                db.execute("INSERT INTO cliente (nome, telefone, email) VALUES (?, ?, ?)", (nome, request.form.get("telefone"), request.form.get("email")))
            flash("Cliente cadastrado com sucesso.", "sucesso")
    with get_connection() as db:
        lista = db.execute("SELECT * FROM cliente WHERE ativo = 1 ORDER BY nome").fetchall()
    return render_template("clientes.html", clientes=lista)


@app.route("/equipamentos", methods=["GET", "POST"])
@perfis_permitidos("ADMINISTRADOR", "ATENDENTE")
def equipamentos():
    with get_connection() as db:
        clientes_lista = db.execute("SELECT * FROM cliente WHERE ativo = 1 ORDER BY nome").fetchall()
        if request.method == "POST":
            cliente_id = request.form.get("cliente_id", type=int)
            tipo = request.form.get("tipo", "").strip()
            if not cliente_id or not tipo:
                flash("Cliente e tipo do equipamento são obrigatórios.", "erro")
            else:
                db.execute(
                    "INSERT INTO equipamento (cliente_id, tipo, marca, modelo, numero_serie, descricao) VALUES (?, ?, ?, ?, ?, ?)",
                    (cliente_id, tipo, request.form.get("marca"), request.form.get("modelo"), request.form.get("numero_serie"), request.form.get("descricao")),
                )
                flash("Equipamento cadastrado com sucesso.", "sucesso")
        lista = db.execute("SELECT e.*, c.nome AS cliente_nome FROM equipamento e JOIN cliente c ON c.id = e.cliente_id WHERE e.ativo = 1 ORDER BY e.id DESC").fetchall()
    return render_template("equipamentos.html", clientes=clientes_lista, equipamentos=lista)


@app.route("/usuarios", methods=["GET", "POST"])
@perfis_permitidos("ADMINISTRADOR")
def usuarios():
    if request.method == "POST":
        if request.form.get("acao") == "desativar":
            usuario_id = request.form.get("usuario_id", type=int)
            alvo = None
            with get_connection() as db:
                alvo = db.execute("SELECT id, perfil, ativo FROM usuario WHERE id = ?", (usuario_id,)).fetchone()
                if not alvo or not alvo["ativo"]:
                    flash("Usuário não encontrado ou já inativo.", "erro")
                elif alvo["perfil"] == "ADMINISTRADOR":
                    admins_ativos = db.execute("SELECT COUNT(*) AS total FROM usuario WHERE perfil = 'ADMINISTRADOR' AND ativo = 1").fetchone()["total"]
                    if admins_ativos <= 1:
                        flash("Não é possível desativar o último administrador ativo.", "erro")
                    else:
                        db.execute("UPDATE usuario SET ativo = 0 WHERE id = ?", (usuario_id,))
                        flash("Administrador desativado sem apagar seu histórico.", "sucesso")
                else:
                    db.execute("UPDATE usuario SET ativo = 0 WHERE id = ?", (usuario_id,))
                    flash("Usuário desativado sem apagar seu histórico.", "sucesso")
        else:
            nome = request.form.get("nome", "").strip()
            login_novo = request.form.get("login", "").strip()
            senha = request.form.get("senha", "")
            perfil = request.form.get("perfil", "")
            if not nome or not login_novo or not senha or perfil not in {"ADMINISTRADOR", "ATENDENTE", "TECNICO"}:
                flash("Preencha nome, login, senha e perfil corretamente.", "erro")
            else:
                try:
                    with get_connection() as db:
                        db.execute("INSERT INTO usuario (nome, login, senha_hash, perfil) VALUES (?, ?, ?, ?)", (nome, login_novo, generate_password_hash(senha), perfil))
                    flash("Usuário cadastrado com sucesso.", "sucesso")
                except sqlite3.IntegrityError:
                    flash("Esse login já está sendo utilizado.", "erro")
    with get_connection() as db:
        lista = db.execute("SELECT id, nome, login, perfil, ativo FROM usuario ORDER BY nome").fetchall()
    return render_template("usuarios.html", usuarios=lista)


@app.route("/ordens", methods=["GET", "POST"])
@perfis_permitidos("ADMINISTRADOR", "ATENDENTE")
def ordens():
    user = usuario_atual()
    with get_connection() as db:
        clientes_lista = db.execute("SELECT * FROM cliente WHERE ativo = 1 ORDER BY nome").fetchall()
        equipamentos = db.execute("SELECT * FROM equipamento WHERE ativo = 1 ORDER BY id DESC").fetchall()
        if request.method == "POST":
            cliente_id = request.form.get("cliente_id", type=int)
            equipamento_id = request.form.get("equipamento_id", type=int)
            defeito = request.form.get("defeito", "").strip()
            equipamento = db.execute("SELECT cliente_id FROM equipamento WHERE id = ?", (equipamento_id,)).fetchone()
            if not cliente_id or not equipamento or equipamento["cliente_id"] != cliente_id or not defeito:
                flash("Cliente, equipamento vinculado e defeito são obrigatórios.", "erro")
            else:
                db.execute("INSERT INTO ordem_servico (cliente_id, equipamento_id, atendente_id, defeito_relatado, resultado) VALUES (?, ?, ?, ?, ?)", (cliente_id, equipamento_id, user["id"], defeito, "Pendente"))
                flash("Ordem de serviço aberta.", "sucesso")
        lista = db.execute("SELECT os.*, c.nome AS cliente_nome FROM ordem_servico os JOIN cliente c ON c.id = os.cliente_id ORDER BY os.id DESC").fetchall()
    return render_template("ordens.html", clientes=clientes_lista, equipamentos=equipamentos, ordens=lista)


@app.route("/estoque", methods=["GET", "POST"])
@perfis_permitidos("ADMINISTRADOR", "ATENDENTE")
def estoque():
    user = usuario_atual()
    with get_connection() as db:
        if request.method == "POST":
            codigo = request.form.get("codigo", "").strip()
            nome = request.form.get("nome", "").strip()
            quantidade = request.form.get("quantidade", type=int, default=0)
            if not codigo or not nome or quantidade < 0:
                flash("Código, nome e quantidade válida são obrigatórios.", "erro")
            else:
                try:
                    db.execute("INSERT INTO peca (codigo, nome, saldo) VALUES (?, ?, ?)", (codigo, nome, quantidade))
                    if quantidade > 0:
                        peca = db.execute("SELECT id FROM peca WHERE codigo = ?", (codigo,)).fetchone()
                        db.execute("INSERT INTO movimentacao_estoque (peca_id, responsavel_id, tipo, quantidade, chave_operacao) VALUES (?, ?, 'ENTRADA', ?, ?)", (peca["id"], user["id"], quantidade, f"entrada-{codigo}"))
                    flash("Peça cadastrada.", "sucesso")
                except sqlite3.IntegrityError:
                    flash("O código da peça já existe.", "erro")
        pecas = db.execute("SELECT * FROM peca WHERE ativo = 1 ORDER BY nome").fetchall()
        movimentos = db.execute("SELECT m.*, p.nome FROM movimentacao_estoque m JOIN peca p ON p.id = m.peca_id ORDER BY m.id DESC LIMIT 10").fetchall()
    return render_template("estoque.html", pecas=pecas, movimentos=movimentos)


@app.route("/relatorios")
@perfis_permitidos("ADMINISTRADOR")
def relatorios():
    with get_connection() as db:
        situacoes = db.execute("SELECT situacao, COUNT(*) AS total FROM ordem_servico GROUP BY situacao ORDER BY situacao").fetchall()
        pagamentos = db.execute("SELECT COALESCE(SUM(valor_centavos), 0) AS total FROM pagamento").fetchone()["total"]
        movimentos = db.execute("SELECT COUNT(*) AS total FROM movimentacao_estoque").fetchone()["total"]
    return render_template("relatorios.html", situacoes=situacoes, pagamentos=pagamentos, movimentos=movimentos)


@app.route("/ordem/<int:ordem_id>", methods=["GET", "POST"])
@login_obrigatorio
def detalhe_ordem(ordem_id):
    user = usuario_atual()
    with get_connection() as db:
        os = db.execute("SELECT os.*, c.nome AS cliente_nome FROM ordem_servico os JOIN cliente c ON c.id = os.cliente_id WHERE os.id = ?", (ordem_id,)).fetchone()
        if not os:
            flash("Ordem de serviço não encontrada.", "erro")
            return redirect(url_for("ordens"))
        if request.method == "POST":
            acao = request.form.get("acao")
            try:
                if acao == "diagnostico" and user["perfil"] in {"ADMINISTRADOR", "TECNICO"}:
                    descricao = request.form.get("descricao", "").strip()
                    if not descricao:
                        raise ValueError("A descrição do diagnóstico é obrigatória.")
                    db.execute("INSERT OR REPLACE INTO diagnostico (ordem_servico_id, tecnico_id, descricao, falhas) VALUES (?, ?, ?, ?)", (ordem_id, user["id"], descricao, request.form.get("falhas")))
                    db.execute("UPDATE ordem_servico SET situacao = 'Aguardando aprovação' WHERE id = ? AND situacao IN ('Aberta', 'Em diagnóstico')", (ordem_id,))
                    flash("Diagnóstico registrado.", "sucesso")
                elif acao == "orcamento" and user["perfil"] in {"ADMINISTRADOR", "TECNICO"}:
                    valor = request.form.get("valor_centavos", type=int)
                    if valor is None or valor < 0:
                        raise ValueError("Informe um valor válido em centavos.")
                    db.execute("INSERT INTO orcamento (ordem_servico_id, total_centavos) VALUES (?, ?)", (ordem_id, valor))
                    db.execute("UPDATE ordem_servico SET situacao = 'Aguardando aprovação' WHERE id = ?", (ordem_id,))
                    flash("Orçamento criado. Valor informado em centavos.", "sucesso")
                elif acao in {"aprovar", "recusar"} and user["perfil"] in {"ADMINISTRADOR", "ATENDENTE"}:
                    orcamento = db.execute("SELECT * FROM orcamento WHERE ordem_servico_id = ? AND situacao = 'Pendente'", (ordem_id,)).fetchone()
                    if not orcamento:
                        raise ValueError("Não existe orçamento pendente para esta OS.")
                    nova_situacao = "Aprovado" if acao == "aprovar" else "Recusado"
                    situacao_os = "Aguardando reparo" if acao == "aprovar" else "Recusada"
                    db.execute("UPDATE orcamento SET situacao = ?, decidido_em = CURRENT_TIMESTAMP, decidido_por = ? WHERE id = ?", (nova_situacao, user["id"], orcamento["id"]))
                    db.execute("UPDATE ordem_servico SET situacao = ?, resultado = ? WHERE id = ?", (situacao_os, None if acao == "aprovar" else "Orçamento recusado", ordem_id))
                    flash("Decisão do orçamento registrada.", "sucesso")
                elif acao == "iniciar" and user["perfil"] in {"ADMINISTRADOR", "TECNICO"}:
                    aprovado = db.execute("SELECT id FROM orcamento WHERE ordem_servico_id = ? AND situacao = 'Aprovado'", (ordem_id,)).fetchone()
                    if not aprovado or os["situacao"] not in {"Aguardando reparo", "Aguardando peça"}:
                        raise ValueError("O reparo exige orçamento aprovado e situação adequada.")
                    db.execute("UPDATE ordem_servico SET situacao = 'Em reparo', inicio_reparo_em = COALESCE(inicio_reparo_em, CURRENT_TIMESTAMP) WHERE id = ?", (ordem_id,))
                    flash("Reparo iniciado/retomado.", "sucesso")
                elif acao == "consumir_peca" and user["perfil"] in {"ADMINISTRADOR", "TECNICO"}:
                    if os["situacao"] != "Em reparo":
                        raise ValueError("O consumo só pode ocorrer enquanto a OS estiver em reparo.")
                    peca_id = request.form.get("peca_id", type=int)
                    quantidade = request.form.get("quantidade", type=int)
                    chave = request.form.get("chave_operacao", "").strip() or str(uuid.uuid4())
                    if not peca_id or not quantidade or quantidade <= 0:
                        raise ValueError("Peça e quantidade positiva são obrigatórias.")
                    db.execute("BEGIN IMMEDIATE")
                    existente = db.execute("SELECT id FROM movimentacao_estoque WHERE chave_operacao = ?", (chave,)).fetchone()
                    if existente:
                        raise ValueError("Essa operação já foi registrada.")
                    peca = db.execute("SELECT saldo FROM peca WHERE id = ? AND ativo = 1", (peca_id,)).fetchone()
                    if not peca or peca["saldo"] < quantidade:
                        raise ValueError("Saldo insuficiente para essa saída.")
                    db.execute("UPDATE peca SET saldo = saldo - ? WHERE id = ? AND saldo >= ?", (quantidade, peca_id, quantidade))
                    db.execute("INSERT INTO movimentacao_estoque (peca_id, responsavel_id, tipo, quantidade, ordem_servico_id, chave_operacao) VALUES (?, ?, 'SAIDA', ?, ?, ?)", (peca_id, user["id"], quantidade, ordem_id, chave))
                    db.commit()
                    flash("Consumo registrado e saldo atualizado.", "sucesso")
                elif acao == "concluir" and user["perfil"] in {"ADMINISTRADOR", "TECNICO"}:
                    if os["situacao"] != "Em reparo":
                        raise ValueError("Somente uma OS em reparo pode ser concluída.")
                    db.execute("UPDATE ordem_servico SET situacao = 'Concluída', resultado = 'Reparo concluído' WHERE id = ?", (ordem_id,))
                    flash("Reparo concluído.", "sucesso")
                elif acao == "sem_reparo" and user["perfil"] in {"ADMINISTRADOR", "TECNICO"}:
                    motivo = request.form.get("motivo", "").strip()
                    if os["situacao"] not in {"Em reparo", "Aguardando peça"} or not os["inicio_reparo_em"] or not motivo:
                        raise ValueError("O reparo precisa ter iniciado e o motivo é obrigatório.")
                    db.execute("UPDATE ordem_servico SET situacao = 'Sem reparo', resultado = 'Sem reparo', motivo_encerramento = ? WHERE id = ?", (motivo, ordem_id))
                    flash("Impossibilidade de reparo registrada.", "sucesso")
                elif acao == "cancelar" and user["perfil"] == "ADMINISTRADOR":
                    consumos = db.execute("SELECT id FROM movimentacao_estoque WHERE ordem_servico_id = ? AND tipo = 'SAIDA' LIMIT 1", (ordem_id,)).fetchone()
                    if os["inicio_reparo_em"] or consumos or os["situacao"] in {"Concluída", "Recusada", "Cancelada", "Sem reparo", "Entregue"}:
                        raise ValueError("A OS não pode ser cancelada após início, consumo ou encerramento.")
                    db.execute("UPDATE ordem_servico SET situacao = 'Cancelada', resultado = 'Cancelado', motivo_encerramento = ? WHERE id = ?", (request.form.get("motivo", "Cancelamento administrativo"), ordem_id))
                    flash("OS cancelada.", "sucesso")
                elif acao == "pagar" and user["perfil"] in {"ADMINISTRADOR", "ATENDENTE"}:
                    valor = request.form.get("valor_centavos", type=int)
                    orcamento = db.execute("SELECT total_centavos FROM orcamento WHERE ordem_servico_id = ? AND situacao = 'Aprovado'", (ordem_id,)).fetchone()
                    if os["situacao"] != "Concluída" or not orcamento or valor != orcamento["total_centavos"] or valor <= 0:
                        raise ValueError("O pagamento deve ser único, integral e referente a uma OS concluída.")
                    db.execute("INSERT INTO pagamento (ordem_servico_id, responsavel_id, valor_centavos, forma) VALUES (?, ?, ?, ?)", (ordem_id, user["id"], valor, request.form.get("forma", "Não informada")))
                    flash("Pagamento registrado.", "sucesso")
                elif acao == "entregar" and user["perfil"] in {"ADMINISTRADOR", "ATENDENTE"}:
                    pagamento = db.execute("SELECT id FROM pagamento WHERE ordem_servico_id = ?", (ordem_id,)).fetchone()
                    if os["situacao"] != "Concluída" or not pagamento:
                        raise ValueError("A entrega exige conclusão e pagamento registrado.")
                    db.execute("UPDATE ordem_servico SET situacao = 'Entregue', data_entrega = CURRENT_TIMESTAMP WHERE id = ?", (ordem_id,))
                    flash("Entrega registrada.", "sucesso")
                else:
                    raise ValueError("Você não possui permissão para essa operação.")
            except (ValueError, sqlite3.IntegrityError) as erro:
                if acao == "consumir_peca":
                    db.rollback()
                flash(str(erro), "erro")
        diagnostico = db.execute("SELECT * FROM diagnostico WHERE ordem_servico_id = ?", (ordem_id,)).fetchone()
        orcamentos = db.execute("SELECT * FROM orcamento WHERE ordem_servico_id = ? ORDER BY id DESC", (ordem_id,)).fetchall()
        pagamento = db.execute("SELECT * FROM pagamento WHERE ordem_servico_id = ?", (ordem_id,)).fetchone()
        pecas = db.execute("SELECT * FROM peca WHERE ativo = 1 AND saldo > 0 ORDER BY nome").fetchall()
        consumos = db.execute("SELECT m.*, p.nome AS peca_nome FROM movimentacao_estoque m JOIN peca p ON p.id = m.peca_id WHERE m.ordem_servico_id = ? AND m.tipo = 'SAIDA' ORDER BY m.id DESC", (ordem_id,)).fetchall()
    return render_template("ordem_detalhe.html", os=os, diagnostico=diagnostico, orcamentos=orcamentos, pagamento=pagamento, pecas=pecas, consumos=consumos)


if __name__ == "__main__":
    app.run(debug=True)
