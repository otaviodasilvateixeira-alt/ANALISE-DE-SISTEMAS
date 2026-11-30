import unittest
import uuid

from app import app
from database.connection import get_connection


class FluxosBasicosTest(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()

    def test_dashboard_exige_login(self):
        resposta = self.client.get("/dashboard")
        self.assertEqual(resposta.status_code, 302)
        self.assertIn("/login", resposta.location)

    def test_login_admin_abre_dashboard(self):
        resposta = self.client.post("/login", data={"login": "admin", "senha": "admin123"})
        self.assertEqual(resposta.status_code, 302)
        pagina = self.client.get("/dashboard")
        self.assertEqual(pagina.status_code, 200)
        self.assertIn(b"Dashboard", pagina.data)

    def test_login_invalido_nao_autentica(self):
        resposta = self.client.post("/login", data={"login": "admin", "senha": "incorreta"})
        self.assertEqual(resposta.status_code, 200)
        self.assertIn("Login ou senha inválidos".encode(), resposta.data)

    def test_relatorio_exige_administrador_autenticado(self):
        self.client.post("/login", data={"login": "admin", "senha": "admin123"})
        resposta = self.client.get("/relatorios")
        self.assertEqual(resposta.status_code, 200)
        self.assertIn(b"Relat", resposta.data)

    def test_cliente_equipamento_e_os(self):
        sufixo = uuid.uuid4().hex[:8]
        with get_connection() as db:
            cliente = db.execute("INSERT INTO cliente (nome) VALUES (?) RETURNING id", (f"Cliente Teste {sufixo}",)).fetchone()
            cliente_id = cliente["id"]
            equipamento = db.execute("INSERT INTO equipamento (cliente_id, tipo, marca) VALUES (?, ?, ?) RETURNING id", (cliente_id, "Notebook", "Teste")).fetchone()
            equipamento_id = equipamento["id"]
        try:
            self.client.post("/login", data={"login": "admin", "senha": "admin123"})
            resposta = self.client.post("/ordens", data={"cliente_id": cliente_id, "equipamento_id": equipamento_id, "defeito": "Não liga"})
            self.assertEqual(resposta.status_code, 200)
            with get_connection() as db:
                os = db.execute("SELECT * FROM ordem_servico WHERE cliente_id = ? ORDER BY id DESC LIMIT 1", (cliente_id,)).fetchone()
            self.assertIsNotNone(os)
            self.assertEqual(os["situacao"], "Aberta")
        finally:
            with get_connection() as db:
                db.execute("DELETE FROM ordem_servico WHERE cliente_id = ?", (cliente_id,))
                db.execute("DELETE FROM equipamento WHERE cliente_id = ?", (cliente_id,))
                db.execute("DELETE FROM cliente WHERE id = ?", (cliente_id,))

    def test_os_rejeita_equipamento_de_outro_cliente(self):
        sufixo = uuid.uuid4().hex[:8]
        with get_connection() as db:
            cliente_a = db.execute("INSERT INTO cliente (nome) VALUES (?) RETURNING id", (f"Cliente A {sufixo}",)).fetchone()["id"]
            cliente_b = db.execute("INSERT INTO cliente (nome) VALUES (?) RETURNING id", (f"Cliente B {sufixo}",)).fetchone()["id"]
            equipamento = db.execute("INSERT INTO equipamento (cliente_id, tipo) VALUES (?, ?) RETURNING id", (cliente_b, "Desktop")).fetchone()["id"]
        try:
            self.client.post("/login", data={"login": "admin", "senha": "admin123"})
            resposta = self.client.post("/ordens", data={"cliente_id": cliente_a, "equipamento_id": equipamento, "defeito": "Vínculo inválido"})
            self.assertIn("Cliente, equipamento vinculado".encode(), resposta.data)
            with get_connection() as db:
                total = db.execute("SELECT COUNT(*) AS total FROM ordem_servico WHERE cliente_id = ?", (cliente_a,)).fetchone()["total"]
            self.assertEqual(total, 0)
        finally:
            with get_connection() as db:
                db.execute("DELETE FROM equipamento WHERE cliente_id = ?", (cliente_b,))
                db.execute("DELETE FROM cliente WHERE id IN (?, ?)", (cliente_a, cliente_b))

    def test_login_duplicado_e_rejeitado(self):
        login = f"teste_{uuid.uuid4().hex[:8]}"
        self.client.post("/login", data={"login": "admin", "senha": "admin123"})
        primeira = self.client.post("/usuarios", data={"nome": "Teste", "login": login, "senha": "senha123", "perfil": "TECNICO"})
        segunda = self.client.post("/usuarios", data={"nome": "Teste 2", "login": login, "senha": "senha123", "perfil": "TECNICO"})
        self.assertEqual(primeira.status_code, 200)
        self.assertIn("já está sendo utilizado".encode(), segunda.data)
        with get_connection() as db:
            db.execute("DELETE FROM usuario WHERE login = ?", (login,))

    def preparar_os_em_reparo(self, sufixo):
        with get_connection() as db:
            cliente_id = db.execute("INSERT INTO cliente (nome) VALUES (?) RETURNING id", (f"Cliente fluxo {sufixo}",)).fetchone()["id"]
            equipamento_id = db.execute("INSERT INTO equipamento (cliente_id, tipo) VALUES (?, ?) RETURNING id", (cliente_id, "Notebook")).fetchone()["id"]
            os_id = db.execute("INSERT INTO ordem_servico (cliente_id, equipamento_id, atendente_id, defeito_relatado, situacao, resultado, inicio_reparo_em) VALUES (?, ?, 1, ?, 'Em reparo', 'Pendente', CURRENT_TIMESTAMP) RETURNING id", (cliente_id, equipamento_id, "Falha de teste")).fetchone()["id"]
            db.execute("INSERT INTO orcamento (ordem_servico_id, situacao, total_centavos) VALUES (?, 'Aprovado', 10000)", (os_id,))
            peca_id = db.execute("INSERT INTO peca (codigo, nome, saldo) VALUES (?, ?, 2) RETURNING id", (f"P-{sufixo}", "Peça de teste")).fetchone()["id"]
        return cliente_id, equipamento_id, os_id, peca_id

    def limpar_fluxo(self, cliente_id, equipamento_id, os_id, peca_id):
        with get_connection() as db:
            db.execute("DELETE FROM movimentacao_estoque WHERE ordem_servico_id = ? OR peca_id = ?", (os_id, peca_id))
            db.execute("DELETE FROM pagamento WHERE ordem_servico_id = ?", (os_id,))
            db.execute("DELETE FROM item_peca_orcamento WHERE orcamento_id IN (SELECT id FROM orcamento WHERE ordem_servico_id = ?)", (os_id,))
            db.execute("DELETE FROM orcamento WHERE ordem_servico_id = ?", (os_id,))
            db.execute("DELETE FROM ordem_servico WHERE id = ?", (os_id,))
            db.execute("DELETE FROM equipamento WHERE id = ?", (equipamento_id,))
            db.execute("DELETE FROM cliente WHERE id = ?", (cliente_id,))
            db.execute("DELETE FROM peca WHERE id = ?", (peca_id,))

    def login_admin(self):
        self.client.post("/login", data={"login": "admin", "senha": "admin123"})

    def test_consumo_de_peca_atualiza_saldo_e_movimentacao(self):
        ids = self.preparar_os_em_reparo(uuid.uuid4().hex[:8])
        cliente_id, equipamento_id, os_id, peca_id = ids
        try:
            self.login_admin()
            resposta = self.client.post(f"/ordem/{os_id}", data={"acao": "consumir_peca", "peca_id": peca_id, "quantidade": 1, "chave_operacao": f"op-{os_id}"})
            self.assertEqual(resposta.status_code, 200)
            with get_connection() as db:
                peca = db.execute("SELECT saldo FROM peca WHERE id = ?", (peca_id,)).fetchone()
                movimento = db.execute("SELECT COUNT(*) AS total FROM movimentacao_estoque WHERE chave_operacao = ?", (f"op-{os_id}",)).fetchone()["total"]
            self.assertEqual(peca["saldo"], 1)
            self.assertEqual(movimento, 1)
        finally:
            self.limpar_fluxo(*ids)

    def test_consumo_duplicado_nao_baixa_duas_vezes(self):
        ids = self.preparar_os_em_reparo(uuid.uuid4().hex[:8])
        cliente_id, equipamento_id, os_id, peca_id = ids
        try:
            self.login_admin()
            dados = {"acao": "consumir_peca", "peca_id": peca_id, "quantidade": 1, "chave_operacao": f"duplicada-{os_id}"}
            self.client.post(f"/ordem/{os_id}", data=dados)
            resposta = self.client.post(f"/ordem/{os_id}", data=dados)
            self.assertIn("operação já foi registrada".encode(), resposta.data)
            with get_connection() as db:
                saldo = db.execute("SELECT saldo FROM peca WHERE id = ?", (peca_id,)).fetchone()["saldo"]
            self.assertEqual(saldo, 1)
        finally:
            self.limpar_fluxo(*ids)

    def test_saldo_insuficiente_nao_cria_movimentacao(self):
        ids = self.preparar_os_em_reparo(uuid.uuid4().hex[:8])
        cliente_id, equipamento_id, os_id, peca_id = ids
        try:
            self.login_admin()
            resposta = self.client.post(f"/ordem/{os_id}", data={"acao": "consumir_peca", "peca_id": peca_id, "quantidade": 3, "chave_operacao": f"insuficiente-{os_id}"})
            self.assertIn("Saldo insuficiente".encode(), resposta.data)
            with get_connection() as db:
                saldo = db.execute("SELECT saldo FROM peca WHERE id = ?", (peca_id,)).fetchone()["saldo"]
                movimentos = db.execute("SELECT COUNT(*) AS total FROM movimentacao_estoque WHERE chave_operacao = ?", (f"insuficiente-{os_id}",)).fetchone()["total"]
            self.assertEqual(saldo, 2)
            self.assertEqual(movimentos, 0)
        finally:
            self.limpar_fluxo(*ids)

    def test_entrega_sem_pagamento_e_bloqueada(self):
        ids = self.preparar_os_em_reparo(uuid.uuid4().hex[:8])
        cliente_id, equipamento_id, os_id, peca_id = ids
        try:
            with get_connection() as db:
                db.execute("UPDATE ordem_servico SET situacao = 'Concluída', resultado = 'Reparo concluído' WHERE id = ?", (os_id,))
            self.login_admin()
            resposta = self.client.post(f"/ordem/{os_id}", data={"acao": "entregar"})
            self.assertIn("exige conclusão e pagamento".encode(), resposta.data)
            with get_connection() as db:
                situacao = db.execute("SELECT situacao FROM ordem_servico WHERE id = ?", (os_id,)).fetchone()["situacao"]
            self.assertEqual(situacao, "Concluída")
        finally:
            self.limpar_fluxo(*ids)

    def test_cancelamento_apos_consumo_e_bloqueado(self):
        ids = self.preparar_os_em_reparo(uuid.uuid4().hex[:8])
        cliente_id, equipamento_id, os_id, peca_id = ids
        try:
            self.login_admin()
            self.client.post(f"/ordem/{os_id}", data={"acao": "consumir_peca", "peca_id": peca_id, "quantidade": 1, "chave_operacao": f"cancelamento-{os_id}"})
            resposta = self.client.post(f"/ordem/{os_id}", data={"acao": "cancelar", "motivo": "Teste"})
            self.assertIn("não pode ser cancelada".encode(), resposta.data)
            with get_connection() as db:
                situacao = db.execute("SELECT situacao FROM ordem_servico WHERE id = ?", (os_id,)).fetchone()["situacao"]
            self.assertEqual(situacao, "Em reparo")
        finally:
            self.limpar_fluxo(*ids)

    def test_ultimo_administrador_nao_pode_ser_desativado(self):
        self.login_admin()
        with get_connection() as db:
            admin_id = db.execute("SELECT id FROM usuario WHERE login = 'admin'").fetchone()["id"]
        resposta = self.client.post("/usuarios", data={"acao": "desativar", "usuario_id": admin_id})
        self.assertIn("último administrador ativo".encode(), resposta.data)
        with get_connection() as db:
            ativo = db.execute("SELECT ativo FROM usuario WHERE id = ?", (admin_id,)).fetchone()["ativo"]
        self.assertEqual(ativo, 1)


if __name__ == "__main__":
    unittest.main()
