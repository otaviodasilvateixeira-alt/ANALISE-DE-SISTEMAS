"""Funções de conexão e inicialização do banco SQLite."""

from pathlib import Path
import sqlite3


BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BASE_DIR / "techcontrol.sqlite3"
SCHEMA_PATH = BASE_DIR / "schema.sql"


def get_connection() -> sqlite3.Connection:
    """Abre uma conexão com chaves estrangeiras ativadas."""
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database() -> None:
    """Cria/atualiza a estrutura sem apagar nem sobrescrever dados."""
    schema = SCHEMA_PATH.read_text(encoding="utf-8")
    with get_connection() as connection:
        connection.executescript(schema)
        columns = {row["name"] for row in connection.execute("PRAGMA table_info(ordem_servico)")}
        if "data_abertura" not in columns:
            connection.execute("ALTER TABLE ordem_servico ADD COLUMN data_abertura TEXT")
            connection.execute("UPDATE ordem_servico SET data_abertura = criado_em WHERE data_abertura IS NULL")
        if "cancelado_por" not in columns:
            connection.execute("ALTER TABLE ordem_servico ADD COLUMN cancelado_por INTEGER REFERENCES usuario(id)")
        piece_columns = {row["name"] for row in connection.execute("PRAGMA table_info(peca)")}
        if "unidade" not in piece_columns:
            connection.execute("ALTER TABLE peca ADD COLUMN unidade TEXT NOT NULL DEFAULT 'unidade'")
        movement_columns = {row["name"] for row in connection.execute("PRAGMA table_info(movimentacao_estoque)")}
        if "referencia" not in movement_columns:
            connection.execute("ALTER TABLE movimentacao_estoque ADD COLUMN referencia TEXT")
        if "saldo_apos" not in movement_columns:
            connection.execute("ALTER TABLE movimentacao_estoque ADD COLUMN saldo_apos INTEGER")
        diagnosis_columns = {row["name"] for row in connection.execute("PRAGMA table_info(diagnostico)")}
        for column in ("avaliacao_tecnica", "observacoes", "iniciado_em"):
            if column not in diagnosis_columns:
                default = " TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP" if column == "iniciado_em" else " TEXT"
                connection.execute(f"ALTER TABLE diagnostico ADD COLUMN {column}{default}")
        connection.execute(
            "INSERT INTO schema_meta (chave, valor) VALUES ('versao', '2') "
            "ON CONFLICT(chave) DO UPDATE SET valor = excluded.valor"
        )
