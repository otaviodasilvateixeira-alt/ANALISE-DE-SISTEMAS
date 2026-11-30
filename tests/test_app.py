import unittest
import uuid

from app import app
from database.connection import get_connection
from werkzeug.security import generate_password_hash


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

    def test_contas_demo_dos_tres_perfis_conseguem_autenticar(self):
        for login, senha in (("admin", "admin123"), ("atendente", "atendente123"), ("tecnico", "tecnico123")):
            with self.subTest(login=login):
                cliente = app.test_client()
                resposta = cliente.post("/login", data={"login": login, "senha": senha})
                self.assertEqual(resposta.status_code, 302)
                self.assertIn("dashboard", resposta.location)

    def test_usuario_inativo_nao_consegue_login(self):
        login = f"inativo_{uuid.uuid4().hex[:8]}"
        with get_connection() as db:
            db.execute("INSERT INTO usuario (nome, login, senha_hash, perfil, ativo) VALUES (?, ?, ?, 'TECNICO', 0)", ("Inativo", login, generate_password_hash("senha123")))
        try:
            resposta = self.client.post("/login", data={"login": login, "senha": "senha123"})
            self.assertIn("Login ou senha inválidos".encode(), resposta.data)
        finally:
            with get_connection() as db:
                db.execute("DELETE FROM usuario WHERE login = ?", (login,))

    def test_tecnico_nao_acessa_gerenciamento_de_clientes(self):
        cliente = app.test_client()
        cliente.post("/login", data={"login": "tecnico", "senha": "tecnico123"})
        resposta = cliente.get("/clientes")
        self.assertEqual(resposta.status_code, 302)
        self.assertIn("dashboard", resposta.location)

    def test_admin_pode_alterar_usuario_sem_excluir_fisicamente(self):
        login = f"alterar_{uuid.uuid4().hex[:8]}"
        with get_connection() as db:
            usuario_id = db.execute("INSERT INTO usuario (nome, login, senha_hash, perfil) VALUES (?, ?, ?, 'TECNICO') RETURNING id", ("Antes", login, "hash")).fetchone()["id"]
        try:
            self.login_admin()
            resposta = self.client.post("/usuarios", data={"acao": "editar", "usuario_id": usuario_id, "nome": "Depois", "perfil": "ATENDENTE", "ativo": "0"})
            self.assertEqual(resposta.status_code, 200)
            with get_connection() as db:
                usuario = db.execute("SELECT nome, perfil, ativo FROM usuario WHERE id = ?", (usuario_id,)).fetchone()
            self.assertEqual((usuario["nome"], usuario["perfil"], usuario["ativo"]), ("Depois", "ATENDENTE", 0))
        finally:
            with get_connection() as db:
                db.execute("DELETE FROM usuario WHERE id = ?", (usuario_id,))

    def test_cliente_pode_ser_cadastrado_pesquisado_editado_e_desativado(self):
        self.login_admin()
        sufixo = uuid.uuid4().hex[:8]
        resposta = self.client.post("/clientes", data={"nome": f"Cliente cadastro {sufixo}", "documento": sufixo, "telefone": "9999"})
        self.assertEqual(resposta.status_code, 200)
        with get_connection() as db:
            cliente_id = db.execute("SELECT id FROM cliente WHERE documento = ?", (sufixo,)).fetchone()["id"]
        try:
            pesquisa = self.client.get(f"/clientes?q={sufixo}")
            self.assertIn(f"Cliente cadastro {sufixo}".encode(), pesquisa.data)
            edicao = self.client.post(f"/cliente/{cliente_id}/editar", data={"nome": "Cliente editado", "documento": sufixo, "telefone": "8888"})
            self.assertEqual(edicao.status_code, 302)
            desativacao = self.client.post(f"/cliente/{cliente_id}/desativar")
            self.assertEqual(desativacao.status_code, 302)
            with get_connection() as db:
                ativo = db.execute("SELECT ativo, nome FROM cliente WHERE id = ?", (cliente_id,)).fetchone()
            self.assertEqual((ativo["ativo"], ativo["nome"]), (0, "Cliente editado"))
        finally:
            with get_connection() as db:
                db.execute("DELETE FROM cliente WHERE id = ?", (cliente_id,))

    def test_exclusao_de_cliente_sem_historico_remove_equipamento_na_mesma_operacao(self):
        self.login_admin()
        sufixo = uuid.uuid4().hex[:8]
        with get_connection() as db:
            cliente_id = db.execute("INSERT INTO cliente (nome) VALUES (?) RETURNING id", (f"Excluir {sufixo}",)).fetchone()["id"]
            equipamento_id = db.execute("INSERT INTO equipamento (cliente_id, tipo) VALUES (?, 'Notebook') RETURNING id", (cliente_id,)).fetchone()["id"]
        resposta = self.client.post(f"/cliente/{cliente_id}/excluir")
        self.assertEqual(resposta.status_code, 302)
        with get_connection() as db:
            self.assertIsNone(db.execute("SELECT id FROM cliente WHERE id = ?", (cliente_id,)).fetchone())
            self.assertIsNone(db.execute("SELECT id FROM equipamento WHERE id = ?", (equipamento_id,)).fetchone())

    def test_exclusao_de_cliente_com_historico_e_bloqueada(self):
        self.login_admin()
        sufixo = uuid.uuid4().hex[:8]
        with get_connection() as db:
            cliente_id = db.execute("INSERT INTO cliente (nome) VALUES (?) RETURNING id", (f"Historico {sufixo}",)).fetchone()["id"]
            equipamento_id = db.execute("INSERT INTO equipamento (cliente_id, tipo) VALUES (?, 'Notebook') RETURNING id", (cliente_id,)).fetchone()["id"]
            os_id = db.execute("INSERT INTO ordem_servico (cliente_id, equipamento_id, atendente_id, defeito_relatado) VALUES (?, ?, 1, 'Teste') RETURNING id", (cliente_id, equipamento_id)).fetchone()["id"]
        try:
            resposta = self.client.post(f"/cliente/{cliente_id}/excluir", follow_redirects=True)
            self.assertIn("Exclusão bloqueada".encode(), resposta.data)
            with get_connection() as db:
                self.assertIsNotNone(db.execute("SELECT id FROM cliente WHERE id = ?", (cliente_id,)).fetchone())
                self.assertIsNotNone(db.execute("SELECT id FROM ordem_servico WHERE id = ?", (os_id,)).fetchone())
        finally:
            with get_connection() as db:
                db.execute("DELETE FROM ordem_servico WHERE id = ?", (os_id,))
                db.execute("DELETE FROM equipamento WHERE id = ?", (equipamento_id,))
                db.execute("DELETE FROM cliente WHERE id = ?", (cliente_id,))

    def test_edicao_de_equipamento_preserva_historico_da_os(self):
        self.login_admin()
        sufixo = uuid.uuid4().hex[:8]
        with get_connection() as db:
            cliente_id = db.execute("INSERT INTO cliente (nome) VALUES (?) RETURNING id", (f"Equip {sufixo}",)).fetchone()["id"]
            equipamento_id = db.execute("INSERT INTO equipamento (cliente_id, tipo, marca) VALUES (?, 'Notebook', 'Antiga') RETURNING id", (cliente_id,)).fetchone()["id"]
            os_id = db.execute("INSERT INTO ordem_servico (cliente_id, equipamento_id, atendente_id, defeito_relatado) VALUES (?, ?, 1, 'Histórico') RETURNING id", (cliente_id, equipamento_id)).fetchone()["id"]
        try:
            resposta = self.client.post(f"/equipamento/{equipamento_id}/editar", data={"cliente_id": cliente_id, "tipo": "Notebook", "marca": "Nova", "modelo": "X"})
            self.assertEqual(resposta.status_code, 302)
            with get_connection() as db:
                equipamento = db.execute("SELECT marca FROM equipamento WHERE id = ?", (equipamento_id,)).fetchone()
                ordem = db.execute("SELECT equipamento_id FROM ordem_servico WHERE id = ?", (os_id,)).fetchone()
            self.assertEqual(equipamento["marca"], "Nova")
            self.assertEqual(ordem["equipamento_id"], equipamento_id)
        finally:
            with get_connection() as db:
                db.execute("DELETE FROM ordem_servico WHERE id = ?", (os_id,))
                db.execute("DELETE FROM equipamento WHERE id = ?", (equipamento_id,))
                db.execute("DELETE FROM cliente WHERE id = ?", (cliente_id,))

    def test_nova_os_define_abertura_situacao_resultado_e_filtro(self):
        self.login_admin()
        sufixo = uuid.uuid4().hex[:8]
        with get_connection() as db:
            cliente_id = db.execute("INSERT INTO cliente (nome) VALUES (?) RETURNING id", (f"OS {sufixo}",)).fetchone()["id"]
            equipamento_id = db.execute("INSERT INTO equipamento (cliente_id, tipo) VALUES (?, 'Notebook') RETURNING id", (cliente_id,)).fetchone()["id"]
        try:
            pagina = self.client.get("/ordem/nova")
            self.assertEqual(pagina.status_code, 200)
            resposta = self.client.post("/ordem/nova", data={"cliente_id": cliente_id, "equipamento_id": equipamento_id, "defeito": "Não inicia"})
            self.assertEqual(resposta.status_code, 302)
            with get_connection() as db:
                ordem = db.execute("SELECT * FROM ordem_servico WHERE cliente_id = ? ORDER BY id DESC LIMIT 1", (cliente_id,)).fetchone()
            self.assertEqual((ordem["situacao"], ordem["resultado"]), ("Aberta", "Pendente"))
            self.assertIsNotNone(ordem["data_abertura"])
            filtro = self.client.get(f"/ordens?numero={ordem['id']}")
            self.assertIn(f"#{ordem['id']}".encode(), filtro.data)
        finally:
            with get_connection() as db:
                ordem = db.execute("SELECT id FROM ordem_servico WHERE cliente_id = ? ORDER BY id DESC LIMIT 1", (cliente_id,)).fetchone()
                if ordem:
                    db.execute("DELETE FROM ordem_servico WHERE id = ?", (ordem["id"],))
                db.execute("DELETE FROM equipamento WHERE id = ?", (equipamento_id,))
                db.execute("DELETE FROM cliente WHERE id = ?", (cliente_id,))

    def test_tecnico_pode_consultar_mas_nao_abrir_os(self):
        cliente = app.test_client()
        cliente.post("/login", data={"login": "tecnico", "senha": "tecnico123"})
        consulta = cliente.get("/ordens")
        self.assertEqual(consulta.status_code, 200)
        tentativa = cliente.post("/ordens", data={"cliente_id": 1, "equipamento_id": 1, "defeito": "Não permitido"})
        self.assertEqual(tentativa.status_code, 302)

    def preparar_os_diagnostico(self, sufixo):
        with get_connection() as db:
            cliente_id = db.execute("INSERT INTO cliente (nome) VALUES (?) RETURNING id", (f"Diagnostico {sufixo}",)).fetchone()["id"]
            equipamento_id = db.execute("INSERT INTO equipamento (cliente_id, tipo) VALUES (?, 'Notebook') RETURNING id", (cliente_id,)).fetchone()["id"]
            os_id = db.execute("INSERT INTO ordem_servico (cliente_id, equipamento_id, atendente_id, defeito_relatado, data_abertura) VALUES (?, ?, 1, 'Falha', CURRENT_TIMESTAMP) RETURNING id", (cliente_id, equipamento_id)).fetchone()["id"]
        return cliente_id, equipamento_id, os_id

    def limpar_os_diagnostico(self, ids):
        cliente_id, equipamento_id, os_id = ids
        with get_connection() as db:
            db.execute("DELETE FROM item_servico WHERE orcamento_id IN (SELECT id FROM orcamento WHERE ordem_servico_id = ?)", (os_id,))
            db.execute("DELETE FROM item_peca_orcamento WHERE orcamento_id IN (SELECT id FROM orcamento WHERE ordem_servico_id = ?)", (os_id,))
            db.execute("DELETE FROM orcamento WHERE ordem_servico_id = ?", (os_id,))
            db.execute("DELETE FROM diagnostico WHERE ordem_servico_id = ?", (os_id,))
            db.execute("DELETE FROM ordem_servico WHERE id = ?", (os_id,))
            db.execute("DELETE FROM equipamento WHERE id = ?", (equipamento_id,))
            db.execute("DELETE FROM cliente WHERE id = ?", (cliente_id,))

    def registrar_diagnostico_teste(self, os_id):
        return self.client.post(f"/ordem/{os_id}/diagnostico", data={"falhas": "Falha na placa", "avaliacao_tecnica": "Necessita substituição", "observacoes": "Teste"})

    def test_diagnostico_muda_os_e_registra_responsavel(self):
        ids = self.preparar_os_diagnostico(uuid.uuid4().hex[:8])
        try:
            self.login_admin()
            resposta = self.registrar_diagnostico_teste(ids[2])
            self.assertEqual(resposta.status_code, 302)
            with get_connection() as db:
                os = db.execute("SELECT situacao FROM ordem_servico WHERE id = ?", (ids[2],)).fetchone()
                diagnostico = db.execute("SELECT falhas, avaliacao_tecnica, tecnico_id FROM diagnostico WHERE ordem_servico_id = ?", (ids[2],)).fetchone()
            self.assertEqual(os["situacao"], "Em diagnóstico")
            self.assertEqual(diagnostico["falhas"], "Falha na placa")
            self.assertEqual(diagnostico["tecnico_id"], 1)
        finally:
            self.limpar_os_diagnostico(ids)

    def test_orcamento_de_servico_fica_pendente_com_total(self):
        ids = self.preparar_os_diagnostico(uuid.uuid4().hex[:8])
        try:
            self.login_admin()
            self.registrar_diagnostico_teste(ids[2])
            resposta = self.client.post(f"/ordem/{ids[2]}/orcamento", data={"tipo": ["SERVICO"], "descricao": ["Limpeza técnica"], "peca_id": [""], "quantidade": ["2"], "valor_centavos": ["1500"]})
            self.assertEqual(resposta.status_code, 302)
            with get_connection() as db:
                os = db.execute("SELECT situacao FROM ordem_servico WHERE id = ?", (ids[2],)).fetchone()
                orcamento = db.execute("SELECT situacao, total_centavos FROM orcamento WHERE ordem_servico_id = ?", (ids[2],)).fetchone()
            self.assertEqual(os["situacao"], "Aguardando aprovação")
            self.assertEqual((orcamento["situacao"], orcamento["total_centavos"]), ("Pendente", 3000))
        finally:
            self.limpar_os_diagnostico(ids)

    def test_aprovacao_de_servico_nao_baixa_estoque(self):
        ids = self.preparar_os_diagnostico(uuid.uuid4().hex[:8])
        try:
            self.login_admin()
            self.registrar_diagnostico_teste(ids[2])
            self.client.post(f"/ordem/{ids[2]}/orcamento", data={"tipo": ["SERVICO"], "descricao": ["Serviço"], "peca_id": [""], "quantidade": ["1"], "valor_centavos": ["1000"]})
            resposta = self.client.post(f"/ordem/{ids[2]}/decisao-orcamento", data={"decisao": "APROVAR"})
            self.assertEqual(resposta.status_code, 302)
            with get_connection() as db:
                os = db.execute("SELECT situacao FROM ordem_servico WHERE id = ?", (ids[2],)).fetchone()
                orcamento = db.execute("SELECT situacao, decidido_por FROM orcamento WHERE ordem_servico_id = ?", (ids[2],)).fetchone()
                saidas = db.execute("SELECT COUNT(*) AS total FROM movimentacao_estoque WHERE ordem_servico_id = ?", (ids[2],)).fetchone()["total"]
            self.assertEqual(os["situacao"], "Aguardando reparo")
            self.assertEqual(orcamento["situacao"], "Aprovado")
            self.assertEqual(orcamento["decidido_por"], 1)
            self.assertEqual(saidas, 0)
        finally:
            self.limpar_os_diagnostico(ids)

    def test_recusa_preserva_resultado_e_decisao_unica(self):
        ids = self.preparar_os_diagnostico(uuid.uuid4().hex[:8])
        try:
            self.login_admin()
            self.registrar_diagnostico_teste(ids[2])
            self.client.post(f"/ordem/{ids[2]}/orcamento", data={"tipo": ["SERVICO"], "descricao": ["Serviço"], "peca_id": [""], "quantidade": ["1"], "valor_centavos": ["1000"]})
            primeira = self.client.post(f"/ordem/{ids[2]}/decisao-orcamento", data={"decisao": "RECUSAR"})
            segunda = self.client.post(f"/ordem/{ids[2]}/decisao-orcamento", data={"decisao": "APROVAR"}, follow_redirects=True)
            with get_connection() as db:
                os = db.execute("SELECT situacao, resultado FROM ordem_servico WHERE id = ?", (ids[2],)).fetchone()
                total = db.execute("SELECT COUNT(*) AS total FROM orcamento WHERE ordem_servico_id = ?", (ids[2],)).fetchone()["total"]
            self.assertEqual(primeira.status_code, 302)
            self.assertIn("decisão exige".encode(), segunda.data)
            self.assertEqual((os["situacao"], os["resultado"], total), ("Recusada", "Orçamento recusado", 1))
        finally:
            self.limpar_os_diagnostico(ids)

    def test_peca_nova_inicia_com_saldo_zero_e_entrada_atualiza_saldo(self):
        self.login_admin()
        codigo = f"EST-{uuid.uuid4().hex[:8]}"
        resposta = self.client.post("/estoque", data={"codigo": codigo, "nome": "Peça nova", "unidade": "unidade"})
        self.assertEqual(resposta.status_code, 200)
        with get_connection() as db:
            peca = db.execute("SELECT id, saldo FROM peca WHERE codigo = ?", (codigo,)).fetchone()
        try:
            self.assertEqual(peca["saldo"], 0)
            entrada = self.client.post("/estoque/entrada", data={"peca_id": peca["id"], "quantidade": 4, "referencia": f"NF-{codigo}"})
            self.assertEqual(entrada.status_code, 200)
            with get_connection() as db:
                saldo = db.execute("SELECT saldo FROM peca WHERE id = ?", (peca["id"],)).fetchone()["saldo"]
                movimento = db.execute("SELECT tipo, quantidade, saldo_apos FROM movimentacao_estoque WHERE peca_id = ? ORDER BY id DESC LIMIT 1", (peca["id"],)).fetchone()
            self.assertEqual((saldo, movimento["tipo"], movimento["quantidade"], movimento["saldo_apos"]), (4, "ENTRADA", 4, 4))
        finally:
            with get_connection() as db:
                db.execute("DELETE FROM movimentacao_estoque WHERE peca_id = ?", (peca["id"],))
                db.execute("DELETE FROM peca WHERE id = ?", (peca["id"],))

    def test_reparo_vai_para_aguardando_peca_sem_baixar_estoque(self):
        ids = self.preparar_os_diagnostico(uuid.uuid4().hex[:8])
        cliente_id, equipamento_id, os_id = ids
        with get_connection() as db:
            peca_id = db.execute("INSERT INTO peca (codigo, nome, saldo) VALUES (?, 'Peça necessária', 0) RETURNING id", (f"F-{os_id}",)).fetchone()["id"]
        try:
            self.login_admin()
            self.registrar_diagnostico_teste(os_id)
            self.client.post(f"/ordem/{os_id}/orcamento", data={"tipo": ["PECA"], "descricao": ["Peça necessária"], "peca_id": [peca_id], "quantidade": ["1"], "valor_centavos": ["1000"]})
            self.client.post(f"/ordem/{os_id}/decisao-orcamento", data={"decisao": "APROVAR"})
            self.client.post(f"/ordem/{os_id}", data={"acao": "iniciar", "descricao": "Tentativa de início"})
            with get_connection() as db:
                situacao = db.execute("SELECT situacao FROM ordem_servico WHERE id = ?", (os_id,)).fetchone()["situacao"]
                saldo = db.execute("SELECT saldo FROM peca WHERE id = ?", (peca_id,)).fetchone()["saldo"]
            self.assertEqual(situacao, "Aguardando peça")
            self.assertEqual(saldo, 0)
        finally:
            self.limpar_os_diagnostico(ids)
            with get_connection() as db:
                db.execute("DELETE FROM peca WHERE id = ?", (peca_id,))

    def preparar_os_concluida(self, sufixo, valor=10000):
        ids = self.preparar_os_em_reparo(sufixo)
        with get_connection() as db:
            db.execute("UPDATE ordem_servico SET situacao = 'Concluída', resultado = 'Reparo concluído' WHERE id = ?", (ids[2],))
            db.execute("UPDATE orcamento SET total_centavos = ? WHERE ordem_servico_id = ?", (valor, ids[2]))
        return ids

    def test_pagamento_integral_recibo_e_entrega(self):
        ids = self.preparar_os_concluida(uuid.uuid4().hex[:8], 10000)
        try:
            self.login_admin()
            errado = self.client.post(f"/ordem/{ids[2]}/pagamento", data={"valor_centavos": 9999, "forma": "PIX"}, follow_redirects=True)
            self.assertIn("exatamente o valor aprovado".encode(), errado.data)
            correto = self.client.post(f"/ordem/{ids[2]}/pagamento", data={"valor_centavos": 10000, "forma": "PIX"})
            self.assertEqual(correto.status_code, 302)
            duplicado = self.client.post(f"/ordem/{ids[2]}/pagamento", data={"valor_centavos": 10000, "forma": "PIX"}, follow_redirects=True)
            self.assertIn("já possui pagamento".encode(), duplicado.data)
            recibo = self.client.get(f"/ordem/{ids[2]}/recibo")
            self.assertEqual(recibo.status_code, 200)
            self.assertIn(b"TechControl", recibo.data)
            entrega = self.client.post(f"/ordem/{ids[2]}/entrega")
            self.assertEqual(entrega.status_code, 302)
            with get_connection() as db:
                os = db.execute("SELECT situacao, resultado, data_entrega FROM ordem_servico WHERE id = ?", (ids[2],)).fetchone()
            self.assertEqual(os["situacao"], "Entregue")
            self.assertEqual(os["resultado"], "Reparo concluído")
            self.assertIsNotNone(os["data_entrega"])
        finally:
            self.limpar_fluxo(*ids)

    def test_entrega_de_ordem_sem_cobranca_nao_exige_pagamento(self):
        ids = self.preparar_os_concluida(uuid.uuid4().hex[:8], 0)
        try:
            with get_connection() as db:
                db.execute("UPDATE ordem_servico SET situacao = 'Sem reparo', resultado = 'Sem reparo' WHERE id = ?", (ids[2],))
            self.login_admin()
            resposta = self.client.post(f"/ordem/{ids[2]}/entrega")
            self.assertEqual(resposta.status_code, 302)
            with get_connection() as db:
                situacao = db.execute("SELECT situacao FROM ordem_servico WHERE id = ?", (ids[2],)).fetchone()["situacao"]
            self.assertEqual(situacao, "Entregue")
        finally:
            self.limpar_fluxo(*ids)

    def test_relatorio_administrativo_consulta_banco(self):
        self.login_admin()
        resposta = self.client.get("/relatorios")
        self.assertEqual(resposta.status_code, 200)
        self.assertIn("Saldo disponível".encode(), resposta.data)


if __name__ == "__main__":
    unittest.main()
