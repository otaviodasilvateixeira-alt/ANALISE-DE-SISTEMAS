import time
import unittest
import uuid

from app import app
from database.connection import get_connection


class RevisaoFinalTest(unittest.TestCase):
    """Fluxo integrado real usando Flask test client e o SQLite do projeto."""

    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()
        self.sufixo = uuid.uuid4().hex[:10]
        self.ids = {}

    def tearDown(self):
        with get_connection() as db:
            os_id = self.ids.get("os_id")
            cliente_id = self.ids.get("cliente_id")
            peca_id = self.ids.get("peca_id")
            if os_id:
                db.execute("DELETE FROM movimentacao_estoque WHERE ordem_servico_id = ?", (os_id,))
                db.execute("DELETE FROM pagamento WHERE ordem_servico_id = ?", (os_id,))
                db.execute("DELETE FROM item_servico WHERE orcamento_id IN (SELECT id FROM orcamento WHERE ordem_servico_id = ?)", (os_id,))
                db.execute("DELETE FROM item_peca_orcamento WHERE orcamento_id IN (SELECT id FROM orcamento WHERE ordem_servico_id = ?)", (os_id,))
                db.execute("DELETE FROM diagnostico WHERE ordem_servico_id = ?", (os_id,))
                db.execute("DELETE FROM registro_execucao WHERE ordem_servico_id = ?", (os_id,))
                db.execute("DELETE FROM orcamento WHERE ordem_servico_id = ?", (os_id,))
                db.execute("DELETE FROM ordem_servico WHERE id = ?", (os_id,))
            if peca_id:
                db.execute("DELETE FROM movimentacao_estoque WHERE peca_id = ?", (peca_id,))
                db.execute("DELETE FROM peca WHERE id = ?", (peca_id,))
            if cliente_id:
                db.execute("DELETE FROM equipamento WHERE cliente_id = ?", (cliente_id,))
                db.execute("DELETE FROM cliente WHERE id = ?", (cliente_id,))

    def login(self, login, senha):
        resposta = self.client.post("/login", data={"login": login, "senha": senha})
        self.assertEqual(resposta.status_code, 302)

    def test_fluxo_completo_e_permissoes(self):
        self.login("atendente", "atendente123")
        cliente = self.client.post("/clientes", data={"nome": f"Cliente Fluxo {self.sufixo}", "documento": self.sufixo}, follow_redirects=True)
        self.assertEqual(cliente.status_code, 200)
        with get_connection() as db:
            cliente_id = db.execute("SELECT id FROM cliente WHERE documento = ?", (self.sufixo,)).fetchone()["id"]
            db.execute("INSERT INTO equipamento (cliente_id, tipo, marca, modelo) VALUES (?, 'Notebook', 'Demo', 'Fluxo')", (cliente_id,))
            equipamento_id = db.execute("SELECT id FROM equipamento WHERE cliente_id = ? ORDER BY id DESC LIMIT 1", (cliente_id,)).fetchone()["id"]
        self.ids.update(cliente_id=cliente_id)

        self.login("admin", "admin123")
        self.client.post("/estoque", data={"codigo": f"SSD-{self.sufixo}", "nome": "SSD fictício", "unidade": "unidade"})
        with get_connection() as db:
            peca_id = db.execute("SELECT id FROM peca WHERE codigo = ?", (f"SSD-{self.sufixo}",)).fetchone()["id"]
        self.ids["peca_id"] = peca_id
        self.login("atendente", "atendente123")
        self.client.post("/estoque/entrada", data={"peca_id": peca_id, "quantidade": 2, "referencia": f"NF-{self.sufixo}"})
        self.client.post("/ordem/nova", data={"cliente_id": cliente_id, "equipamento_id": equipamento_id, "defeito": "Não liga"})
        with get_connection() as db:
            os_id = db.execute("SELECT id FROM ordem_servico WHERE cliente_id = ? ORDER BY id DESC LIMIT 1", (cliente_id,)).fetchone()["id"]
        self.ids["os_id"] = os_id

        self.login("tecnico", "tecnico123")
        self.client.post(f"/ordem/{os_id}/diagnostico", data={"falhas": "SSD com falha", "avaliacao_tecnica": "Substituir SSD", "observacoes": "Cenário fictício"})
        self.client.post(f"/ordem/{os_id}/orcamento", data={"tipo": "PECA", "descricao": "SSD fictício", "peca_id": peca_id, "quantidade": 1, "valor_centavos": 23000})
        self.login("atendente", "atendente123")
        self.client.post(f"/ordem/{os_id}/decisao-orcamento", data={"decisao": "APROVAR"})
        self.login("tecnico", "tecnico123")
        self.client.post(f"/ordem/{os_id}", data={"acao": "iniciar", "descricao": "Substituição do SSD"})
        self.client.post(f"/ordem/{os_id}", data={"acao": "consumir_peca", "peca_id": peca_id, "quantidade": 1, "chave_operacao": f"fluxo-{self.sufixo}"})
        self.client.post(f"/ordem/{os_id}", data={"acao": "concluir"})
        self.login("atendente", "atendente123")
        pagamento = self.client.post(f"/ordem/{os_id}/pagamento", data={"valor_centavos": 23000, "forma": "PIX"})
        self.assertEqual(pagamento.status_code, 302)
        self.assertEqual(self.client.get(f"/ordem/{os_id}/recibo").status_code, 200)
        self.client.post(f"/ordem/{os_id}/entrega")
        self.assertEqual(self.client.get(f"/ordem/{os_id}").status_code, 200)
        self.login("admin", "admin123")
        self.assertEqual(self.client.get("/relatorios").status_code, 200)
        with get_connection() as db:
            estado = db.execute("SELECT situacao, resultado, data_entrega FROM ordem_servico WHERE id = ?", (os_id,)).fetchone()
            saldo = db.execute("SELECT saldo FROM peca WHERE id = ?", (peca_id,)).fetchone()["saldo"]
        self.assertEqual(estado["situacao"], "Entregue")
        self.assertEqual(estado["resultado"], "Reparo concluído")
        self.assertIsNotNone(estado["data_entrega"])
        self.assertEqual(saldo, 1)

    def test_consulta_mil_ordens_rnf04(self):
        with get_connection() as db:
            cliente_id = db.execute("INSERT INTO cliente (nome, documento) VALUES (?, ?) RETURNING id", (f"Carga {self.sufixo}", f"carga-{self.sufixo}")).fetchone()["id"]
            equipamento_id = db.execute("INSERT INTO equipamento (cliente_id, tipo) VALUES (?, 'Notebook') RETURNING id", (cliente_id,)).fetchone()["id"]
            db.executemany("INSERT INTO ordem_servico (cliente_id, equipamento_id, atendente_id, defeito_relatado, situacao, resultado) VALUES (?, ?, 1, 'carga', ?, 'Pendente')", [(cliente_id, equipamento_id, "Aberta") for _ in range(1000)])
            inicio = time.perf_counter()
            resultado = db.execute("SELECT os.id, os.data_abertura, os.situacao, c.nome FROM ordem_servico os JOIN cliente c ON c.id = os.cliente_id WHERE os.cliente_id = ? ORDER BY os.id DESC", (cliente_id,)).fetchall()
            duracao = time.perf_counter() - inicio
            self.assertEqual(len(resultado), 1000)
            self.assertLess(duracao, 1.0)
            ids = [row["id"] for row in db.execute("SELECT id FROM ordem_servico WHERE cliente_id = ?", (cliente_id,)).fetchall()]
            db.execute(f"DELETE FROM ordem_servico WHERE id IN ({','.join('?' for _ in ids)})", ids)
            db.execute("DELETE FROM equipamento WHERE id = ?", (equipamento_id,))
            db.execute("DELETE FROM cliente WHERE id = ?", (cliente_id,))
        print(f"RNF04: consulta de 1.000 ordens em {duracao:.6f} s")


if __name__ == "__main__":
    unittest.main()
