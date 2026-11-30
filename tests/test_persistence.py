import sqlite3
import tempfile
import unittest
from pathlib import Path


SCHEMA = Path(__file__).parents[1].joinpath("database", "schema.sql").read_text(encoding="utf-8")


class PersistenciaTest(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.executescript(SCHEMA)
        self.admin = self.db.execute("INSERT INTO usuario (nome, login, senha_hash, perfil) VALUES ('Admin', 'admin-persist', 'hash', 'ADMINISTRADOR') RETURNING id").fetchone()["id"]
        self.cliente = self.db.execute("INSERT INTO cliente (nome) VALUES ('Cliente') RETURNING id").fetchone()["id"]
        self.equipamento = self.db.execute("INSERT INTO equipamento (cliente_id, tipo) VALUES (?, 'Notebook') RETURNING id", (self.cliente,)).fetchone()["id"]
        self.os = self.db.execute("INSERT INTO ordem_servico (cliente_id, equipamento_id, atendente_id, defeito_relatado) VALUES (?, ?, ?, 'Não liga') RETURNING id", (self.cliente, self.equipamento, self.admin)).fetchone()["id"]
        self.peca = self.db.execute("INSERT INTO peca (codigo, nome, saldo) VALUES ('P-1', 'SSD', 2) RETURNING id").fetchone()["id"]

    def tearDown(self):
        self.db.close()

    def test_login_e_codigo_de_peca_unicos(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO usuario (nome, login, senha_hash, perfil) VALUES ('Outro', 'admin-persist', 'hash', 'TECNICO')")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO peca (codigo, nome) VALUES ('P-1', 'Outra')")

    def test_chaves_estrangeiras_e_vinculo_equipamento_cliente(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO equipamento (cliente_id, tipo) VALUES (99999, 'Notebook')")
        outro = self.db.execute("INSERT INTO cliente (nome) VALUES ('Outro') RETURNING id").fetchone()["id"]
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO ordem_servico (cliente_id, equipamento_id, atendente_id, defeito_relatado) VALUES (?, ?, ?, 'Vínculo inválido')", (outro, self.equipamento, self.admin))

    def test_restricoes_de_quantidade_e_valores(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO movimentacao_estoque (peca_id, responsavel_id, tipo, quantidade, chave_operacao) VALUES (?, ?, 'ENTRADA', 0, 'q-zero')", (self.peca, self.admin))
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO item_servico (orcamento_id, descricao, quantidade, valor_unitario_centavos, subtotal_centavos) VALUES (1, 'Serviço', 1, -1, -1)")

    def test_um_orcamento_pendente_e_um_pagamento_por_os(self):
        primeiro = self.db.execute("INSERT INTO orcamento (ordem_servico_id, total_centavos) VALUES (?, 1000) RETURNING id", (self.os,)).fetchone()["id"]
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO orcamento (ordem_servico_id, total_centavos) VALUES (?, 2000)", (self.os,))
        self.db.execute("UPDATE orcamento SET situacao = 'Aprovado' WHERE id = ?", (primeiro,))
        self.db.execute("INSERT INTO pagamento (ordem_servico_id, responsavel_id, valor_centavos, forma) VALUES (?, ?, 1000, 'PIX')", (self.os, self.admin))
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO pagamento (ordem_servico_id, responsavel_id, valor_centavos, forma) VALUES (?, ?, 1000, 'PIX')", (self.os, self.admin))

    def test_movimentacao_tem_chave_unica_e_views_de_especializacao(self):
        self.db.execute("INSERT INTO movimentacao_estoque (peca_id, responsavel_id, tipo, quantidade, chave_operacao) VALUES (?, ?, 'ENTRADA', 2, 'entrada-1')", (self.peca, self.admin))
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO movimentacao_estoque (peca_id, responsavel_id, tipo, quantidade, chave_operacao) VALUES (?, ?, 'ENTRADA', 1, 'entrada-1')", (self.peca, self.admin))
        self.assertEqual(self.db.execute("SELECT COUNT(*) AS total FROM entrada_estoque").fetchone()["total"], 1)
        self.assertEqual(self.db.execute("SELECT COUNT(*) AS total FROM saida_estoque").fetchone()["total"], 0)

    def test_persistencia_em_arquivo(self):
        with tempfile.TemporaryDirectory() as diretorio:
            caminho = Path(diretorio) / "persistencia.sqlite3"
            primeira = sqlite3.connect(caminho)
            primeira.execute("PRAGMA foreign_keys = ON")
            primeira.executescript(SCHEMA)
            primeira.execute("INSERT INTO usuario (nome, login, senha_hash, perfil) VALUES ('Persistente', 'persistente', 'hash', 'TECNICO')")
            primeira.commit()
            primeira.close()
            segunda = sqlite3.connect(caminho)
            registro = segunda.execute("SELECT nome FROM usuario WHERE login = 'persistente'").fetchone()
            segunda.close()
            self.assertEqual(registro[0], "Persistente")


if __name__ == "__main__":
    unittest.main()
