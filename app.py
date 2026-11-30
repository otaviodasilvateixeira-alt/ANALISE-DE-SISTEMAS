from functools import wraps
import sqlite3
import uuid

from flask import Flask, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from database.connection import get_connection, initialize_database
from database.seed_demo import inserir_dados_demo


app = Flask(__name__)
app.secret_key = "techcontrol-desenvolvimento-local"
initialize_database()
inserir_dados_demo()


@app.template_filter("moeda_br")
def moeda_br(centavos):
    valor = (centavos or 0) / 100
    return f"R$ {valor:,.2f}".replace(".", "X").replace(",", ".").replace("X", ",")


@app.template_filter("data_br")
def data_br(valor):
    if not valor:
        return "-"
    texto = str(valor)
    try:
        if "T" in texto:
            texto = texto.replace("T", " ")
        if len(texto) >= 16:
            ano, mes, dia = texto[:10].split("-")
            hora = texto[11:16]
            return f"{dia}/{mes}/{ano} {hora}"
        ano, mes, dia = texto[:10].split("-")
        return f"{dia}/{mes}/{ano}"
    except (ValueError, IndexError):
        return texto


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
    return redirect(url_for("dashboard")) if usuario_atual() else redirect(url_for("login"))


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
        recentes = db.execute("""SELECT os.id, os.data_abertura, os.situacao,
            c.nome AS cliente_nome, e.tipo AS equipamento_tipo, e.marca, e.modelo
            FROM ordem_servico os
            JOIN cliente c ON c.id = os.cliente_id
            JOIN equipamento e ON e.id = os.equipamento_id
            ORDER BY os.id DESC LIMIT 8""").fetchall()
    contagem = {row["situacao"]: row["total"] for row in ordens}
    return render_template("dashboard.html", clientes=clientes, pecas=pecas, contagem=contagem, recentes=recentes)


@app.route("/pagamentos")
@perfis_permitidos("ADMINISTRADOR", "ATENDENTE")
def pagamentos():
    with get_connection() as db:
        lista = db.execute("""SELECT os.id, c.nome AS cliente_nome, os.situacao,
            COALESCE(o.total_centavos, 0) AS total_centavos, p.id AS pagamento_id
            FROM ordem_servico os JOIN cliente c ON c.id = os.cliente_id
            LEFT JOIN orcamento o ON o.ordem_servico_id = os.id AND o.situacao = 'Aprovado'
            LEFT JOIN pagamento p ON p.ordem_servico_id = os.id
            WHERE os.situacao IN ('Concluída', 'Entregue') ORDER BY os.id DESC""").fetchall()
    return render_template("pagamentos.html", pagamentos=lista)


@app.post("/ordem/<int:ordem_id>/pagamento")
@perfis_permitidos("ADMINISTRADOR", "ATENDENTE")
def registrar_pagamento(ordem_id):
    try:
        valor = request.form.get("valor_centavos", type=int)
        forma = request.form.get("forma", "").strip()
        if forma not in {"Dinheiro", "PIX", "Cartão"}:
            raise ValueError("Selecione uma forma de pagamento válida.")
        with get_connection() as db:
            os = db.execute("SELECT situacao FROM ordem_servico WHERE id = ?", (ordem_id,)).fetchone()
            orcamento = db.execute("SELECT total_centavos FROM orcamento WHERE ordem_servico_id = ? AND situacao = 'Aprovado'", (ordem_id,)).fetchone()
            if not os or os["situacao"] != "Concluída" or not orcamento or orcamento["total_centavos"] <= 0:
                raise ValueError("Pagamento só pode ser registrado para OS concluída com valor a cobrar.")
            if valor != orcamento["total_centavos"]:
                raise ValueError("O valor recebido deve ser exatamente o valor aprovado.")
            if db.execute("SELECT id FROM pagamento WHERE ordem_servico_id = ?", (ordem_id,)).fetchone():
                raise ValueError("Esta OS já possui pagamento registrado.")
            db.execute("INSERT INTO pagamento (ordem_servico_id, responsavel_id, valor_centavos, forma) VALUES (?, ?, ?, ?)", (ordem_id, usuario_atual()["id"], valor, forma))
            flash("Pagamento registrado.", "sucesso")
    except (ValueError, sqlite3.IntegrityError) as erro:
        flash(str(erro), "erro")
    return redirect(url_for("detalhe_ordem", ordem_id=ordem_id))


@app.get("/ordem/<int:ordem_id>/recibo")
@perfis_permitidos("ADMINISTRADOR", "ATENDENTE")
def recibo(ordem_id):
    with get_connection() as db:
        dados = db.execute("""SELECT os.id, c.nome AS cliente_nome, p.valor_centavos,
            p.forma, p.criado_em FROM pagamento p JOIN ordem_servico os ON os.id = p.ordem_servico_id
            JOIN cliente c ON c.id = os.cliente_id WHERE os.id = ?""", (ordem_id,)).fetchone()
    if not dados:
        flash("Não existe pagamento para emitir recibo.", "erro")
        return redirect(url_for("detalhe_ordem", ordem_id=ordem_id))
    return render_template("recibo.html", pagamento=dados)


@app.post("/ordem/<int:ordem_id>/entrega")
@perfis_permitidos("ADMINISTRADOR", "ATENDENTE")
def registrar_entrega(ordem_id):
    with get_connection() as db:
        os = db.execute("SELECT situacao FROM ordem_servico WHERE id = ?", (ordem_id,)).fetchone()
        orcamento = db.execute("SELECT total_centavos FROM orcamento WHERE ordem_servico_id = ? AND situacao = 'Aprovado'", (ordem_id,)).fetchone()
        pagamento = db.execute("SELECT id FROM pagamento WHERE ordem_servico_id = ?", (ordem_id,)).fetchone()
        if not os or os["situacao"] not in {"Concluída", "Recusada", "Cancelada", "Sem reparo"}:
            flash("A situação atual não permite entrega.", "erro")
        elif os["situacao"] == "Concluída" and orcamento and orcamento["total_centavos"] > 0 and not pagamento:
            flash("É necessário registrar o pagamento integral antes da entrega.", "erro")
        else:
            db.execute("UPDATE ordem_servico SET situacao = 'Entregue', data_entrega = CURRENT_TIMESTAMP WHERE id = ?", (ordem_id,))
            flash("Entrega registrada.", "sucesso")
    return redirect(url_for("detalhe_ordem", ordem_id=ordem_id))


@app.route("/clientes", methods=["GET", "POST"])
@perfis_permitidos("ADMINISTRADOR", "ATENDENTE")
def clientes():
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        if not nome:
            flash("O nome do cliente é obrigatório.", "erro")
        else:
            with get_connection() as db:
                db.execute("INSERT INTO cliente (nome, documento, telefone, email, endereco) VALUES (?, ?, ?, ?, ?)", (nome, request.form.get("documento"), request.form.get("telefone"), request.form.get("email"), request.form.get("endereco")))
            flash("Cliente cadastrado com sucesso.", "sucesso")
    with get_connection() as db:
        busca = request.args.get("q", "").strip()
        lista = db.execute("SELECT * FROM cliente WHERE ativo = 1 AND (nome LIKE ? OR documento LIKE ?) ORDER BY nome", (f"%{busca}%", f"%{busca}%")).fetchall()
    return render_template("clientes.html", clientes=lista)


@app.route("/equipamentos", methods=["GET", "POST"])
@perfis_permitidos("ADMINISTRADOR", "ATENDENTE")
def equipamentos():
    with get_connection() as db:
        clientes_lista = db.execute("SELECT * FROM cliente WHERE ativo = 1 ORDER BY nome").fetchall()
        equipamentos_lista = db.execute("SELECT id, cliente_id, tipo, marca, modelo FROM equipamento WHERE ativo = 1 ORDER BY id").fetchall()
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
        busca = request.args.get("q", "").strip()
        lista = db.execute("SELECT e.*, c.nome AS cliente_nome FROM equipamento e JOIN cliente c ON c.id = e.cliente_id WHERE e.ativo = 1 AND (c.nome LIKE ? OR e.tipo LIKE ? OR e.marca LIKE ? OR e.modelo LIKE ?) ORDER BY e.id DESC", tuple(f"%{busca}%" for _ in range(4))).fetchall()
    return render_template("equipamentos.html", clientes=clientes_lista, equipamentos=lista)


@app.route("/cliente/<int:cliente_id>")
@perfis_permitidos("ADMINISTRADOR", "ATENDENTE")
def visualizar_cliente(cliente_id):
    with get_connection() as db:
        cliente = db.execute("SELECT * FROM cliente WHERE id = ?", (cliente_id,)).fetchone()
        equipamentos = db.execute("SELECT * FROM equipamento WHERE cliente_id = ? ORDER BY id", (cliente_id,)).fetchall()
        ordens = db.execute("SELECT id, situacao, data_abertura, defeito_relatado FROM ordem_servico WHERE cliente_id = ? ORDER BY id DESC", (cliente_id,)).fetchall()
    if not cliente:
        flash("Cliente não encontrado.", "erro")
        return redirect(url_for("clientes"))
    return render_template("cliente_detalhe.html", cliente=cliente, equipamentos=equipamentos, ordens=ordens)


@app.route("/cliente/<int:cliente_id>/editar", methods=["GET", "POST"])
@perfis_permitidos("ADMINISTRADOR", "ATENDENTE")
def editar_cliente(cliente_id):
    with get_connection() as db:
        cliente = db.execute("SELECT * FROM cliente WHERE id = ?", (cliente_id,)).fetchone()
        if not cliente:
            flash("Cliente não encontrado.", "erro")
            return redirect(url_for("clientes"))
        if request.method == "POST":
            nome = request.form.get("nome", "").strip()
            if not nome:
                flash("O nome é obrigatório.", "erro")
            else:
                db.execute("UPDATE cliente SET nome = ?, documento = ?, telefone = ?, email = ?, endereco = ? WHERE id = ?", (nome, request.form.get("documento"), request.form.get("telefone"), request.form.get("email"), request.form.get("endereco"), cliente_id))
                flash("Cliente alterado com sucesso.", "sucesso")
                return redirect(url_for("visualizar_cliente", cliente_id=cliente_id))
    return render_template("cliente_form.html", cliente=cliente, titulo="Editar cliente")


@app.post("/cliente/<int:cliente_id>/desativar")
@perfis_permitidos("ADMINISTRADOR", "ATENDENTE")
def desativar_cliente(cliente_id):
    with get_connection() as db:
        db.execute("UPDATE cliente SET ativo = 0 WHERE id = ?", (cliente_id,))
    flash("Cliente desativado sem apagar o histórico.", "sucesso")
    return redirect(url_for("clientes"))


@app.post("/cliente/<int:cliente_id>/excluir")
@perfis_permitidos("ADMINISTRADOR", "ATENDENTE")
def excluir_cliente(cliente_id):
    with get_connection() as db:
        cliente = db.execute("SELECT id FROM cliente WHERE id = ?", (cliente_id,)).fetchone()
        historico = db.execute("SELECT 1 FROM ordem_servico WHERE cliente_id = ? OR equipamento_id IN (SELECT id FROM equipamento WHERE cliente_id = ?) LIMIT 1", (cliente_id, cliente_id)).fetchone()
        if not cliente:
            flash("Cliente não encontrado.", "erro")
        elif historico:
            flash("Exclusão bloqueada: existe histórico de atendimento. Desative o cliente.", "erro")
        else:
            db.execute("DELETE FROM equipamento WHERE cliente_id = ?", (cliente_id,))
            db.execute("DELETE FROM cliente WHERE id = ?", (cliente_id,))
            flash("Cliente e equipamentos sem histórico foram excluídos.", "sucesso")
    return redirect(url_for("clientes"))


@app.route("/equipamento/<int:equipamento_id>")
@perfis_permitidos("ADMINISTRADOR", "ATENDENTE")
def visualizar_equipamento(equipamento_id):
    with get_connection() as db:
        equipamento = db.execute("SELECT e.*, c.nome AS cliente_nome FROM equipamento e JOIN cliente c ON c.id = e.cliente_id WHERE e.id = ?", (equipamento_id,)).fetchone()
        ordens = db.execute("SELECT id, situacao, data_abertura, defeito_relatado FROM ordem_servico WHERE equipamento_id = ? ORDER BY id DESC", (equipamento_id,)).fetchall()
    if not equipamento:
        flash("Equipamento não encontrado.", "erro")
        return redirect(url_for("equipamentos"))
    return render_template("equipamento_detalhe.html", equipamento=equipamento, ordens=ordens)


@app.route("/equipamento/<int:equipamento_id>/editar", methods=["GET", "POST"])
@perfis_permitidos("ADMINISTRADOR", "ATENDENTE")
def editar_equipamento(equipamento_id):
    with get_connection() as db:
        equipamento = db.execute("SELECT * FROM equipamento WHERE id = ?", (equipamento_id,)).fetchone()
        clientes_lista = db.execute("SELECT * FROM cliente WHERE ativo = 1 ORDER BY nome").fetchall()
        if not equipamento:
            flash("Equipamento não encontrado.", "erro")
            return redirect(url_for("equipamentos"))
        if request.method == "POST":
            cliente_id = request.form.get("cliente_id", type=int)
            tipo = request.form.get("tipo", "").strip()
            if not cliente_id or not tipo:
                flash("Cliente e tipo são obrigatórios.", "erro")
            else:
                db.execute("UPDATE equipamento SET cliente_id = ?, tipo = ?, marca = ?, modelo = ?, numero_serie = ?, descricao = ? WHERE id = ?", (cliente_id, tipo, request.form.get("marca"), request.form.get("modelo"), request.form.get("numero_serie"), request.form.get("descricao"), equipamento_id))
                flash("Equipamento alterado com sucesso.", "sucesso")
                return redirect(url_for("visualizar_equipamento", equipamento_id=equipamento_id))
    return render_template("equipamento_form.html", equipamento=equipamento, clientes=clientes_lista, titulo="Editar equipamento")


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
        elif request.form.get("acao") == "editar":
            usuario_id = request.form.get("usuario_id", type=int)
            novo_nome = request.form.get("nome", "").strip()
            novo_perfil = request.form.get("perfil", "")
            novo_ativo = request.form.get("ativo") == "1"
            if not usuario_id or not novo_nome or novo_perfil not in {"ADMINISTRADOR", "ATENDENTE", "TECNICO"}:
                flash("Dados de alteração inválidos.", "erro")
            else:
                with get_connection() as db:
                    alvo = db.execute("SELECT id, perfil, ativo FROM usuario WHERE id = ?", (usuario_id,)).fetchone()
                    admins_ativos = db.execute("SELECT COUNT(*) AS total FROM usuario WHERE perfil = 'ADMINISTRADOR' AND ativo = 1").fetchone()["total"]
                    remove_admin = alvo and alvo["perfil"] == "ADMINISTRADOR" and (novo_perfil != "ADMINISTRADOR" or not novo_ativo)
                    if not alvo:
                        flash("Usuário não encontrado.", "erro")
                    elif remove_admin and alvo["ativo"] and admins_ativos <= 1:
                        flash("O último administrador ativo não pode perder o perfil ou ser desativado.", "erro")
                    else:
                        db.execute("UPDATE usuario SET nome = ?, perfil = ?, ativo = ? WHERE id = ?", (novo_nome, novo_perfil, int(novo_ativo), usuario_id))
                        if usuario_id == session.get("usuario_id") and not novo_ativo:
                            session.clear()
                        flash("Usuário alterado com sucesso.", "sucesso")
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
@login_obrigatorio
def ordens():
    user = usuario_atual()
    with get_connection() as db:
        clientes_lista = db.execute("SELECT * FROM cliente WHERE ativo = 1 ORDER BY nome").fetchall()
        equipamentos = db.execute("SELECT * FROM equipamento WHERE ativo = 1 ORDER BY id DESC").fetchall()
        if request.method == "POST":
            if user["perfil"] not in {"ADMINISTRADOR", "ATENDENTE"}:
                flash("Seu perfil não pode abrir ordens de serviço.", "erro")
                return redirect(url_for("ordens"))
            cliente_id = request.form.get("cliente_id", type=int)
            equipamento_id = request.form.get("equipamento_id", type=int)
            defeito = request.form.get("defeito", "").strip()
            equipamento = db.execute("SELECT cliente_id FROM equipamento WHERE id = ?", (equipamento_id,)).fetchone()
            if not cliente_id or not equipamento or equipamento["cliente_id"] != cliente_id or not defeito:
                flash("Cliente, equipamento vinculado e defeito são obrigatórios.", "erro")
            else:
                db.execute("INSERT INTO ordem_servico (cliente_id, equipamento_id, atendente_id, defeito_relatado, data_abertura, situacao, resultado) VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP, 'Aberta', 'Pendente')", (cliente_id, equipamento_id, user["id"], defeito))
                flash("Ordem de serviço aberta.", "sucesso")
        numero = request.args.get("numero", "").strip()
        cliente = request.args.get("cliente", "").strip()
        situacao = request.args.get("situacao", "").strip()
        lista = db.execute("""SELECT os.*, c.nome AS cliente_nome, e.tipo AS equipamento_tipo, e.marca, e.modelo
            FROM ordem_servico os JOIN cliente c ON c.id = os.cliente_id JOIN equipamento e ON e.id = os.equipamento_id
            WHERE (? = '' OR CAST(os.id AS TEXT) = ?) AND (? = '' OR c.nome LIKE ?) AND (? = '' OR os.situacao = ?)
            ORDER BY os.id DESC""", (numero, numero, cliente, f"%{cliente}%", situacao, situacao)).fetchall()
    return render_template("ordens.html", clientes=clientes_lista, equipamentos=equipamentos, ordens=lista)


@app.route("/ordem/nova", methods=["GET", "POST"])
@perfis_permitidos("ADMINISTRADOR", "ATENDENTE")
def nova_ordem():
    with get_connection() as db:
        clientes_lista = db.execute("SELECT * FROM cliente WHERE ativo = 1 ORDER BY nome").fetchall()
        equipamentos_lista = db.execute("SELECT id, cliente_id, tipo, marca, modelo FROM equipamento WHERE ativo = 1 ORDER BY id").fetchall()
        if request.method == "POST":
            cliente_id = request.form.get("cliente_id", type=int)
            equipamento_id = request.form.get("equipamento_id", type=int)
            defeito = request.form.get("defeito", "").strip()
            equipamento = db.execute("SELECT cliente_id FROM equipamento WHERE id = ? AND ativo = 1", (equipamento_id,)).fetchone()
            if not cliente_id or not equipamento or equipamento["cliente_id"] != cliente_id or not defeito:
                flash("Cliente, equipamento vinculado e defeito relatado são obrigatórios.", "erro")
            else:
                db.execute("INSERT INTO ordem_servico (cliente_id, equipamento_id, atendente_id, defeito_relatado, data_abertura, situacao, resultado) VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP, 'Aberta', 'Pendente')", (cliente_id, equipamento_id, usuario_atual()["id"], defeito))
                flash("Ordem de serviço aberta com sucesso.", "sucesso")
                return redirect(url_for("ordens"))
    return render_template("ordem_nova.html", clientes=clientes_lista, equipamentos=[dict(item) for item in equipamentos_lista])


@app.post("/ordem/<int:ordem_id>/diagnostico")
@perfis_permitidos("ADMINISTRADOR", "TECNICO")
def registrar_diagnostico(ordem_id):
    descricao = request.form.get("descricao", "").strip()
    falhas = request.form.get("falhas", "").strip()
    avaliacao = request.form.get("avaliacao_tecnica", "").strip()
    observacoes = request.form.get("observacoes", "").strip()
    if not falhas or not avaliacao:
        flash("Falhas e avaliação técnica são obrigatórias.", "erro")
        return redirect(url_for("detalhe_ordem", ordem_id=ordem_id))
    with get_connection() as db:
        os = db.execute("SELECT situacao FROM ordem_servico WHERE id = ?", (ordem_id,)).fetchone()
        if not os or os["situacao"] not in {"Aberta", "Em diagnóstico"}:
            flash("A OS não está em situação compatível com diagnóstico.", "erro")
        elif db.execute("SELECT 1 FROM orcamento WHERE ordem_servico_id = ? AND situacao IN ('Pendente', 'Aprovado')", (ordem_id,)).fetchone():
            flash("Não é possível complementar o diagnóstico após orçamento pendente ou aprovado.", "erro")
        else:
            existente = db.execute("SELECT id FROM diagnostico WHERE ordem_servico_id = ?", (ordem_id,)).fetchone()
            if existente:
                db.execute("UPDATE diagnostico SET descricao = ?, falhas = ?, avaliacao_tecnica = ?, observacoes = ?, tecnico_id = ? WHERE id = ?", (descricao or avaliacao, falhas, avaliacao, observacoes, usuario_atual()["id"], existente["id"]))
            else:
                db.execute("INSERT INTO diagnostico (ordem_servico_id, tecnico_id, descricao, falhas, avaliacao_tecnica, observacoes) VALUES (?, ?, ?, ?, ?, ?)", (ordem_id, usuario_atual()["id"], descricao or avaliacao, falhas, avaliacao, observacoes))
            db.execute("UPDATE ordem_servico SET situacao = 'Em diagnóstico' WHERE id = ?", (ordem_id,))
            flash("Diagnóstico registrado.", "sucesso")
    return redirect(url_for("detalhe_ordem", ordem_id=ordem_id))


@app.post("/ordem/<int:ordem_id>/orcamento")
@perfis_permitidos("ADMINISTRADOR", "TECNICO")
def criar_orcamento(ordem_id):
    tipos = request.form.getlist("tipo")
    descricoes = request.form.getlist("descricao")
    pecas_ids = request.form.getlist("peca_id")
    quantidades = request.form.getlist("quantidade")
    valores = request.form.getlist("valor_centavos")
    itens = []
    try:
        if not tipos or len({len(tipos), len(descricoes), len(pecas_ids), len(quantidades), len(valores)}) != 1:
            raise ValueError("Inclua pelo menos um item completo no orçamento.")
        pecas_consolidadas = {}
        total = 0
        for tipo, descricao, peca_id, quantidade_texto, valor_texto in zip(tipos, descricoes, pecas_ids, quantidades, valores):
            quantidade = int(quantidade_texto)
            valor = int(valor_texto)
            if tipo not in {"SERVICO", "PECA"} or quantidade <= 0 or valor < 0 or not descricao.strip():
                raise ValueError("Cada item precisa ter descrição, quantidade positiva e valor não negativo.")
            if tipo == "PECA":
                if not peca_id:
                    raise ValueError("Selecione uma peça para o item de peça.")
                chave = int(peca_id)
                pecas_consolidadas[chave] = pecas_consolidadas.get(chave, 0) + quantidade
            subtotal = quantidade * valor
            total += subtotal
            itens.append((tipo, descricao.strip(), peca_id, quantidade, valor, subtotal))
        with get_connection() as db:
            os = db.execute("SELECT situacao FROM ordem_servico WHERE id = ?", (ordem_id,)).fetchone()
            if not os or os["situacao"] not in {"Em diagnóstico", "Aguardando aprovação"}:
                raise ValueError("A OS não está em situação compatível com orçamento.")
            if not db.execute("SELECT id FROM diagnostico WHERE ordem_servico_id = ?", (ordem_id,)).fetchone():
                raise ValueError("Registre o diagnóstico antes de criar o orçamento.")
            if db.execute("SELECT id FROM orcamento WHERE ordem_servico_id = ? AND situacao = 'Pendente'", (ordem_id,)).fetchone():
                raise ValueError("Já existe um orçamento pendente para esta OS.")
            with db:
                orcamento_id = db.execute("INSERT INTO orcamento (ordem_servico_id, situacao, total_centavos) VALUES (?, 'Pendente', ? ) RETURNING id", (ordem_id, total)).fetchone()["id"]
                for tipo, descricao, peca_id, quantidade, valor, subtotal in itens:
                    if tipo == "SERVICO":
                        db.execute("INSERT INTO item_servico (orcamento_id, descricao, quantidade, valor_unitario_centavos, subtotal_centavos) VALUES (?, ?, ?, ?, ?)", (orcamento_id, descricao, quantidade, valor, subtotal))
                    else:
                        db.execute("INSERT INTO item_peca_orcamento (orcamento_id, peca_id, quantidade, valor_unitario_centavos, subtotal_centavos) VALUES (?, ?, ?, ?, ?)", (orcamento_id, int(peca_id), quantidade, valor, subtotal))
                db.execute("UPDATE ordem_servico SET situacao = 'Aguardando aprovação' WHERE id = ?", (ordem_id,))
        flash("Orçamento criado e enviado para aprovação.", "sucesso")
    except (ValueError, sqlite3.IntegrityError) as erro:
        flash(str(erro), "erro")
    return redirect(url_for("detalhe_ordem", ordem_id=ordem_id))


@app.post("/ordem/<int:ordem_id>/decisao-orcamento")
@perfis_permitidos("ADMINISTRADOR", "ATENDENTE")
def decidir_orcamento(ordem_id):
    decisao = request.form.get("decisao")
    try:
        with get_connection() as db:
            db.execute("BEGIN IMMEDIATE")
            os = db.execute("SELECT situacao FROM ordem_servico WHERE id = ?", (ordem_id,)).fetchone()
            orcamento = db.execute("SELECT * FROM orcamento WHERE ordem_servico_id = ? AND situacao = 'Pendente'", (ordem_id,)).fetchone()
            if decisao not in {"APROVAR", "RECUSAR"} or not os or not orcamento or os["situacao"] != "Aguardando aprovação":
                raise ValueError("A decisão exige uma OS e um orçamento pendente em situação compatível.")
            if decisao == "APROVAR":
                faltante = db.execute("""SELECT 1 FROM item_peca_orcamento i JOIN peca p ON p.id = i.peca_id
                    WHERE i.orcamento_id = ? AND p.saldo < i.quantidade LIMIT 1""", (orcamento["id"],)).fetchone()
                nova_situacao = "Aguardando peça" if faltante else "Aguardando reparo"
                db.execute("UPDATE orcamento SET situacao = 'Aprovado', decidido_em = CURRENT_TIMESTAMP, decidido_por = ? WHERE id = ? AND situacao = 'Pendente'", (usuario_atual()["id"], orcamento["id"]))
                db.execute("UPDATE ordem_servico SET situacao = ? WHERE id = ? AND situacao = 'Aguardando aprovação'", (nova_situacao, ordem_id))
                mensagem = f"Orçamento aprovado. Situação: {nova_situacao}. Nenhuma peça foi baixada."
            else:
                db.execute("UPDATE orcamento SET situacao = 'Recusado', decidido_em = CURRENT_TIMESTAMP, decidido_por = ? WHERE id = ? AND situacao = 'Pendente'", (usuario_atual()["id"], orcamento["id"]))
                db.execute("UPDATE ordem_servico SET situacao = 'Recusada', resultado = 'Orçamento recusado' WHERE id = ? AND situacao = 'Aguardando aprovação'", (ordem_id,))
                mensagem = "Orçamento recusado; a OS não poderá seguir para reparo ou cobrança."
            db.commit()
            flash(mensagem, "sucesso")
    except (ValueError, sqlite3.IntegrityError) as erro:
        flash(str(erro), "erro")
    return redirect(url_for("detalhe_ordem", ordem_id=ordem_id))


@app.route("/estoque", methods=["GET", "POST"])
@login_obrigatorio
def estoque():
    user = usuario_atual()
    with get_connection() as db:
        if request.method == "POST":
            if user["perfil"] != "ADMINISTRADOR":
                flash("Somente Administrador pode cadastrar peças.", "erro")
                return redirect(url_for("estoque"))
            codigo = request.form.get("codigo", "").strip()
            nome = request.form.get("nome", "").strip()
            if not codigo or not nome:
                flash("Código e nome são obrigatórios.", "erro")
            else:
                try:
                    db.execute("INSERT INTO peca (codigo, nome, unidade, saldo) VALUES (?, ?, ?, 0)", (codigo, nome, request.form.get("unidade", "unidade")))
                    flash("Peça cadastrada.", "sucesso")
                except sqlite3.IntegrityError:
                    flash("O código da peça já existe.", "erro")
        pecas = db.execute("SELECT * FROM peca WHERE ativo = 1 ORDER BY nome").fetchall()
        movimentos = db.execute("SELECT m.*, p.nome FROM movimentacao_estoque m JOIN peca p ON p.id = m.peca_id ORDER BY m.id DESC LIMIT 10").fetchall()
    return render_template("estoque.html", pecas=pecas, movimentos=movimentos)


@app.route("/estoque/entrada", methods=["GET", "POST"])
@perfis_permitidos("ADMINISTRADOR", "ATENDENTE")
def entrada_estoque():
    user = usuario_atual()
    with get_connection() as db:
        pecas = db.execute("SELECT * FROM peca WHERE ativo = 1 ORDER BY nome").fetchall()
        if request.method == "POST":
            peca_id = request.form.get("peca_id", type=int)
            quantidade = request.form.get("quantidade", type=int)
            referencia = request.form.get("referencia", "").strip()
            if not peca_id or not quantidade or quantidade <= 0 or not referencia:
                flash("Peça, quantidade positiva e referência são obrigatórias.", "erro")
            else:
                try:
                    db.execute("BEGIN IMMEDIATE")
                    peca = db.execute("SELECT saldo FROM peca WHERE id = ? AND ativo = 1", (peca_id,)).fetchone()
                    if not peca:
                        raise ValueError("Peça não encontrada.")
                    novo_saldo = peca["saldo"] + quantidade
                    chave = f"entrada-{peca_id}-{referencia}"
                    if db.execute("SELECT 1 FROM movimentacao_estoque WHERE chave_operacao = ?", (chave,)).fetchone():
                        raise ValueError("Essa entrada já foi registrada.")
                    db.execute("UPDATE peca SET saldo = ? WHERE id = ?", (novo_saldo, peca_id))
                    db.execute("INSERT INTO movimentacao_estoque (peca_id, responsavel_id, tipo, quantidade, referencia, saldo_apos, chave_operacao) VALUES (?, ?, 'ENTRADA', ?, ?, ?, ?)", (peca_id, user["id"], quantidade, referencia, novo_saldo, chave))
                    db.commit()
                    flash("Entrada registrada e saldo atualizado.", "sucesso")
                except (ValueError, sqlite3.IntegrityError) as erro:
                    db.rollback()
                    flash(str(erro), "erro")
    return render_template("entrada_estoque.html", pecas=pecas)


@app.route("/relatorios")
@perfis_permitidos("ADMINISTRADOR")
def relatorios():
    inicio = request.args.get("inicio", "").strip()
    fim = request.args.get("fim", "").strip()
    situacao = request.args.get("situacao", "").strip()
    with get_connection() as db:
        ordens = db.execute("""SELECT os.id, os.data_abertura, os.situacao, c.nome AS cliente_nome
            FROM ordem_servico os JOIN cliente c ON c.id = os.cliente_id
            WHERE (? = '' OR date(os.data_abertura) >= date(?))
              AND (? = '' OR date(os.data_abertura) <= date(?))
              AND (? = '' OR os.situacao = ?) ORDER BY os.id DESC""", (inicio, inicio, fim, fim, situacao, situacao)).fetchall()
        situacoes = db.execute("SELECT situacao, COUNT(*) AS total FROM ordem_servico GROUP BY situacao ORDER BY situacao").fetchall()
        pagamentos = db.execute("SELECT COALESCE(SUM(valor_centavos), 0) AS total FROM pagamento").fetchone()["total"]
        movimentos = db.execute("SELECT m.*, p.nome AS peca_nome FROM movimentacao_estoque m JOIN peca p ON p.id = m.peca_id ORDER BY m.id DESC LIMIT 100").fetchall()
        pecas = db.execute("SELECT codigo, nome, unidade, saldo FROM peca WHERE ativo = 1 ORDER BY nome").fetchall()
    return render_template("relatorios.html", situacoes=situacoes, pagamentos=pagamentos, movimentos=movimentos, pecas=pecas, ordens=ordens)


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
                    faltante = db.execute("""SELECT 1 FROM item_peca_orcamento i JOIN peca p ON p.id = i.peca_id
                        LEFT JOIN (SELECT peca_id, SUM(quantidade) AS consumida FROM movimentacao_estoque WHERE ordem_servico_id = ? AND tipo = 'SAIDA' GROUP BY peca_id) m ON m.peca_id = i.peca_id
                        WHERE i.orcamento_id = ? AND p.saldo + COALESCE(m.consumida, 0) < i.quantidade LIMIT 1""", (ordem_id, aprovado["id"])).fetchone()
                    if faltante:
                        db.execute("UPDATE ordem_servico SET situacao = 'Aguardando peça' WHERE id = ?", (ordem_id,))
                        flash("Faltam peças necessárias; a OS aguarda reposição.", "erro")
                    else:
                        atividade = request.form.get("descricao", "Início/retomada do reparo").strip()
                        db.execute("UPDATE ordem_servico SET situacao = 'Em reparo', inicio_reparo_em = COALESCE(inicio_reparo_em, CURRENT_TIMESTAMP) WHERE id = ?", (ordem_id,))
                        db.execute("INSERT INTO registro_execucao (ordem_servico_id, tecnico_id, descricao) VALUES (?, ?, ?)", (ordem_id, user["id"], atividade))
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
                    db.execute("INSERT INTO registro_execucao (ordem_servico_id, tecnico_id, descricao) VALUES (?, ?, 'Reparo concluído')", (ordem_id, user["id"]))
                    flash("Reparo concluído.", "sucesso")
                elif acao == "sem_reparo" and user["perfil"] in {"ADMINISTRADOR", "TECNICO"}:
                    motivo = request.form.get("motivo", "").strip()
                    if os["situacao"] not in {"Em reparo", "Aguardando peça"} or not os["inicio_reparo_em"] or not motivo:
                        raise ValueError("O reparo precisa ter iniciado e o motivo é obrigatório.")
                    db.execute("UPDATE ordem_servico SET situacao = 'Sem reparo', resultado = 'Sem reparo', motivo_encerramento = ? WHERE id = ?", (motivo, ordem_id))
                    db.execute("INSERT INTO registro_execucao (ordem_servico_id, tecnico_id, descricao) VALUES (?, ?, ?)", (ordem_id, user["id"], f"Reparo impossível: {motivo}"))
                    flash("Impossibilidade de reparo registrada.", "sucesso")
                elif acao == "cancelar" and user["perfil"] == "ADMINISTRADOR":
                    consumos = db.execute("SELECT id FROM movimentacao_estoque WHERE ordem_servico_id = ? AND tipo = 'SAIDA' LIMIT 1", (ordem_id,)).fetchone()
                    if os["inicio_reparo_em"] or consumos or os["situacao"] in {"Concluída", "Recusada", "Cancelada", "Sem reparo", "Entregue"}:
                        raise ValueError("A OS não pode ser cancelada após início, consumo ou encerramento.")
                    motivo_cancelamento = request.form.get("motivo", "").strip()
                    if not motivo_cancelamento:
                        raise ValueError("O motivo do cancelamento é obrigatório.")
                    db.execute("UPDATE ordem_servico SET situacao = 'Cancelada', resultado = 'Cancelado', motivo_encerramento = ?, cancelado_por = ? WHERE id = ?", (motivo_cancelamento, user["id"], ordem_id))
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
        execucoes = db.execute("""SELECT re.*, u.nome AS tecnico_nome
            FROM registro_execucao re JOIN usuario u ON u.id = re.tecnico_id
            WHERE re.ordem_servico_id = ? ORDER BY re.id DESC""", (ordem_id,)).fetchall()
    return render_template("ordem_detalhe.html", os=os, diagnostico=diagnostico, orcamentos=orcamentos, pagamento=pagamento, pecas=pecas, consumos=consumos, execucoes=execucoes)


@app.post("/ordem/<int:ordem_id>/iniciar-reparo")
@perfis_permitidos("ADMINISTRADOR", "TECNICO")
def iniciar_reparo(ordem_id):
    atividade = request.form.get("descricao", "Início/retomada do reparo").strip()
    try:
        with get_connection() as db:
            db.execute("BEGIN IMMEDIATE")
            os = db.execute("SELECT situacao FROM ordem_servico WHERE id = ?", (ordem_id,)).fetchone()
            aprovado = db.execute("SELECT id FROM orcamento WHERE ordem_servico_id = ? AND situacao = 'Aprovado'", (ordem_id,)).fetchone()
            if not os or not aprovado or os["situacao"] not in {"Aguardando reparo", "Aguardando peça"}:
                raise ValueError("O reparo exige orçamento aprovado e situação adequada.")
            faltante = db.execute("""SELECT 1 FROM item_peca_orcamento i JOIN peca p ON p.id = i.peca_id
                LEFT JOIN (SELECT peca_id, SUM(quantidade) AS consumida FROM movimentacao_estoque
                    WHERE ordem_servico_id = ? AND tipo = 'SAIDA' GROUP BY peca_id) m ON m.peca_id = i.peca_id
                WHERE i.orcamento_id = ? AND p.saldo + COALESCE(m.consumida, 0) < i.quantidade LIMIT 1""",
                (ordem_id, aprovado["id"])).fetchone()
            if faltante:
                db.execute("UPDATE ordem_servico SET situacao = 'Aguardando peça' WHERE id = ?", (ordem_id,))
                raise ValueError("Faltam peças necessárias; a OS aguarda reposição.")
            db.execute("UPDATE ordem_servico SET situacao = 'Em reparo', inicio_reparo_em = COALESCE(inicio_reparo_em, CURRENT_TIMESTAMP) WHERE id = ?", (ordem_id,))
            db.execute("INSERT INTO registro_execucao (ordem_servico_id, tecnico_id, descricao) VALUES (?, ?, ?)", (ordem_id, usuario_atual()["id"], atividade))
            db.commit()
            flash("Reparo iniciado/retomado.", "sucesso")
    except (ValueError, sqlite3.IntegrityError) as erro:
        if 'db' in locals():
            db.rollback()
        flash(str(erro), "erro")
    return redirect(url_for("detalhe_ordem", ordem_id=ordem_id))


@app.post("/ordem/<int:ordem_id>/consumir-peca")
@perfis_permitidos("ADMINISTRADOR", "TECNICO")
def consumir_peca(ordem_id):
    try:
        peca_id = request.form.get("peca_id", type=int)
        quantidade = request.form.get("quantidade", type=int)
        chave = request.form.get("chave_operacao", "").strip()
        if not peca_id or not quantidade or quantidade <= 0:
            raise ValueError("Peça e quantidade positiva são obrigatórias.")
        if not chave:
            raise ValueError("Informe a chave de operação para confirmar o consumo.")
        with get_connection() as db:
            db.execute("BEGIN IMMEDIATE")
            os = db.execute("SELECT situacao FROM ordem_servico WHERE id = ?", (ordem_id,)).fetchone()
            if not os or os["situacao"] != "Em reparo":
                raise ValueError("O consumo só pode ocorrer enquanto a OS estiver em reparo.")
            if db.execute("SELECT id FROM movimentacao_estoque WHERE chave_operacao = ?", (chave,)).fetchone():
                raise ValueError("Essa operação já foi registrada.")
            peca = db.execute("SELECT saldo FROM peca WHERE id = ? AND ativo = 1", (peca_id,)).fetchone()
            if not peca or peca["saldo"] < quantidade:
                raise ValueError("Saldo insuficiente para essa saída.")
            novo_saldo = peca["saldo"] - quantidade
            db.execute("UPDATE peca SET saldo = ? WHERE id = ?", (novo_saldo, peca_id))
            db.execute("INSERT INTO movimentacao_estoque (peca_id, responsavel_id, tipo, quantidade, saldo_apos, ordem_servico_id, chave_operacao) VALUES (?, ?, 'SAIDA', ?, ?, ?, ?)", (peca_id, usuario_atual()["id"], quantidade, novo_saldo, ordem_id, chave))
            db.commit()
            flash("Consumo registrado e saldo atualizado.", "sucesso")
    except (ValueError, sqlite3.IntegrityError) as erro:
        if 'db' in locals():
            db.rollback()
        flash(str(erro), "erro")
    return redirect(url_for("detalhe_ordem", ordem_id=ordem_id))


@app.post("/ordem/<int:ordem_id>/concluir")
@perfis_permitidos("ADMINISTRADOR", "TECNICO")
def concluir_reparo(ordem_id):
    with get_connection() as db:
        os = db.execute("SELECT situacao FROM ordem_servico WHERE id = ?", (ordem_id,)).fetchone()
        if not os or os["situacao"] != "Em reparo":
            flash("Somente uma OS em reparo pode ser concluída.", "erro")
        else:
            db.execute("UPDATE ordem_servico SET situacao = 'Concluída', resultado = 'Reparo concluído' WHERE id = ?", (ordem_id,))
            db.execute("INSERT INTO registro_execucao (ordem_servico_id, tecnico_id, descricao) VALUES (?, ?, 'Reparo concluído')", (ordem_id, usuario_atual()["id"]))
            flash("Reparo concluído.", "sucesso")
    return redirect(url_for("detalhe_ordem", ordem_id=ordem_id))


@app.post("/ordem/<int:ordem_id>/sem-reparo")
@perfis_permitidos("ADMINISTRADOR", "TECNICO")
def registrar_sem_reparo(ordem_id):
    motivo = request.form.get("motivo", "").strip()
    with get_connection() as db:
        os = db.execute("SELECT situacao, inicio_reparo_em FROM ordem_servico WHERE id = ?", (ordem_id,)).fetchone()
        if not os or os["situacao"] not in {"Em reparo", "Aguardando peça"} or not os["inicio_reparo_em"] or not motivo:
            flash("O reparo precisa ter iniciado e o motivo é obrigatório.", "erro")
        else:
            db.execute("UPDATE ordem_servico SET situacao = 'Sem reparo', resultado = 'Sem reparo', motivo_encerramento = ? WHERE id = ?", (motivo, ordem_id))
            db.execute("INSERT INTO registro_execucao (ordem_servico_id, tecnico_id, descricao) VALUES (?, ?, ?)", (ordem_id, usuario_atual()["id"], f"Reparo impossível: {motivo}"))
            flash("Impossibilidade de reparo registrada.", "sucesso")
    return redirect(url_for("detalhe_ordem", ordem_id=ordem_id))


@app.post("/estoque/<int:peca_id>/editar")
@perfis_permitidos("ADMINISTRADOR")
def editar_peca(peca_id):
    codigo = request.form.get("codigo", "").strip()
    nome = request.form.get("nome", "").strip()
    unidade = request.form.get("unidade", "").strip()
    if not codigo or not nome or not unidade:
        flash("Código, nome e unidade são obrigatórios.", "erro")
    else:
        try:
            with get_connection() as db:
                db.execute("UPDATE peca SET codigo = ?, nome = ?, unidade = ? WHERE id = ?", (codigo, nome, unidade, peca_id))
            flash("Peça atualizada.", "sucesso")
        except sqlite3.IntegrityError:
            flash("O código informado já pertence a outra peça.", "erro")
    return redirect(url_for("estoque"))


@app.post("/estoque/<int:peca_id>/desativar")
@perfis_permitidos("ADMINISTRADOR")
def desativar_peca(peca_id):
    with get_connection() as db:
        em_uso = db.execute("SELECT 1 FROM item_peca_orcamento WHERE peca_id = ? LIMIT 1", (peca_id,)).fetchone()
        if em_uso:
            flash("Não é possível desativar uma peça vinculada ao histórico de orçamentos.", "erro")
        else:
            db.execute("UPDATE peca SET ativo = 0 WHERE id = ?", (peca_id,))
            flash("Peça desativada.", "sucesso")
    return redirect(url_for("estoque"))


if __name__ == "__main__":
    app.run(debug=True)
