"""Insere dados fictícios de demonstração sem duplicar registros existentes."""

from werkzeug.security import generate_password_hash

from database.connection import get_connection, initialize_database


def inserir_dados_demo() -> None:
    initialize_database()
    with get_connection() as db:
        contas = [
            ("Administrador Demo", "admin", "admin123", "ADMINISTRADOR"),
            ("Atendente Demo", "atendente", "atendente123", "ATENDENTE"),
            ("Técnico Demo", "tecnico", "tecnico123", "TECNICO"),
        ]
        admin_id = None
        for nome, login, senha, perfil in contas:
            senha_hash = generate_password_hash(senha)
            existente = db.execute("SELECT id FROM usuario WHERE login = ?", (login,)).fetchone()
            if existente:
                usuario_id = existente["id"]
                db.execute(
                    "UPDATE usuario SET nome = ?, senha_hash = ?, perfil = ?, ativo = 1 WHERE id = ?",
                    (nome, senha_hash, perfil, usuario_id),
                )
            else:
                usuario_id = db.execute(
                    "INSERT INTO usuario (nome, login, senha_hash, perfil, ativo) VALUES (?, ?, ?, ?, 1) RETURNING id",
                    (nome, login, senha_hash, perfil),
                ).fetchone()["id"]
            if perfil == "ADMINISTRADOR":
                admin_id = usuario_id

        cliente = db.execute("SELECT id FROM cliente WHERE email = 'demo@techcontrol.local'").fetchone()
        if not cliente:
            cliente_id = db.execute(
                "INSERT INTO cliente (nome, email, telefone) VALUES (?, ?, ?) RETURNING id",
                ("Cliente Demo", "demo@techcontrol.local", "(00) 00000-0000"),
            ).fetchone()["id"]
            db.execute("INSERT INTO equipamento (cliente_id, tipo, marca, modelo) VALUES (?, ?, ?, ?)", (cliente_id, "Notebook", "Demo", "TechControl"))

        peca = db.execute("SELECT id FROM peca WHERE codigo = 'DEMO-001'").fetchone()
        if not peca:
            db.execute("INSERT INTO peca (codigo, nome, saldo) VALUES (?, ?, ?)", ("DEMO-001", "SSD demonstrativo", 5))


if __name__ == "__main__":
    inserir_dados_demo()
    print("Dados fictícios de demonstração inseridos sem duplicidade.")
