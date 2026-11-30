PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS schema_meta (
    chave TEXT PRIMARY KEY,
    valor TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS usuario (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    login TEXT NOT NULL UNIQUE,
    senha_hash TEXT NOT NULL,
    perfil TEXT NOT NULL CHECK (perfil IN ('ADMINISTRADOR', 'ATENDENTE', 'TECNICO')),
    ativo INTEGER NOT NULL DEFAULT 1 CHECK (ativo IN (0, 1)),
    criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS cliente (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    documento TEXT,
    telefone TEXT,
    email TEXT,
    endereco TEXT,
    ativo INTEGER NOT NULL DEFAULT 1 CHECK (ativo IN (0, 1)),
    criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS equipamento (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cliente_id INTEGER NOT NULL,
    tipo TEXT NOT NULL,
    marca TEXT,
    modelo TEXT,
    numero_serie TEXT,
    descricao TEXT,
    ativo INTEGER NOT NULL DEFAULT 1 CHECK (ativo IN (0, 1)),
    criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (cliente_id) REFERENCES cliente (id)
);

CREATE TABLE IF NOT EXISTS peca (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo TEXT NOT NULL UNIQUE,
    nome TEXT NOT NULL,
    descricao TEXT,
    unidade TEXT NOT NULL DEFAULT 'unidade',
    valor_unitario_centavos INTEGER NOT NULL DEFAULT 0 CHECK (valor_unitario_centavos >= 0),
    saldo INTEGER NOT NULL DEFAULT 0 CHECK (saldo >= 0),
    ativo INTEGER NOT NULL DEFAULT 1 CHECK (ativo IN (0, 1)),
    criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS ordem_servico (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cliente_id INTEGER NOT NULL,
    equipamento_id INTEGER NOT NULL,
    atendente_id INTEGER NOT NULL,
    defeito_relatado TEXT NOT NULL,
    data_abertura TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    situacao TEXT NOT NULL DEFAULT 'Aberta' CHECK (situacao IN (
        'Aberta', 'Em diagnóstico', 'Aguardando aprovação', 'Aguardando reparo',
        'Aguardando peça', 'Em reparo', 'Concluída', 'Recusada', 'Cancelada',
        'Sem reparo', 'Entregue'
    )),
    resultado TEXT CHECK (resultado IN ('Pendente', 'Reparo concluído', 'Orçamento recusado', 'Cancelado', 'Sem reparo')),
    inicio_reparo_em TEXT,
    motivo_encerramento TEXT,
    cancelado_por INTEGER,
    data_entrega TEXT,
    criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (cliente_id) REFERENCES cliente (id),
    FOREIGN KEY (equipamento_id) REFERENCES equipamento (id),
    FOREIGN KEY (atendente_id) REFERENCES usuario (id),
    FOREIGN KEY (cancelado_por) REFERENCES usuario (id)
);

CREATE TABLE IF NOT EXISTS diagnostico (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ordem_servico_id INTEGER NOT NULL UNIQUE,
    tecnico_id INTEGER NOT NULL,
    descricao TEXT NOT NULL,
    falhas TEXT,
    avaliacao_tecnica TEXT,
    observacoes TEXT,
    iniciado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (ordem_servico_id) REFERENCES ordem_servico (id),
    FOREIGN KEY (tecnico_id) REFERENCES usuario (id)
);

CREATE TABLE IF NOT EXISTS orcamento (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ordem_servico_id INTEGER NOT NULL,
    situacao TEXT NOT NULL DEFAULT 'Pendente' CHECK (situacao IN ('Pendente', 'Aprovado', 'Recusado')),
    total_centavos INTEGER NOT NULL DEFAULT 0 CHECK (total_centavos >= 0),
    decidido_em TEXT,
    decidido_por INTEGER,
    criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (ordem_servico_id) REFERENCES ordem_servico (id),
    FOREIGN KEY (decidido_por) REFERENCES usuario (id)
);

CREATE UNIQUE INDEX IF NOT EXISTS ux_orcamento_pendente_os
ON orcamento (ordem_servico_id) WHERE situacao = 'Pendente';

CREATE TABLE IF NOT EXISTS item_servico (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    orcamento_id INTEGER NOT NULL,
    descricao TEXT NOT NULL,
    quantidade INTEGER NOT NULL CHECK (quantidade > 0),
    valor_unitario_centavos INTEGER NOT NULL CHECK (valor_unitario_centavos >= 0),
    subtotal_centavos INTEGER NOT NULL CHECK (subtotal_centavos >= 0),
    FOREIGN KEY (orcamento_id) REFERENCES orcamento (id)
);

CREATE TABLE IF NOT EXISTS item_peca_orcamento (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    orcamento_id INTEGER NOT NULL,
    peca_id INTEGER NOT NULL,
    quantidade INTEGER NOT NULL CHECK (quantidade > 0),
    valor_unitario_centavos INTEGER NOT NULL CHECK (valor_unitario_centavos >= 0),
    subtotal_centavos INTEGER NOT NULL CHECK (subtotal_centavos >= 0),
    UNIQUE (orcamento_id, peca_id),
    FOREIGN KEY (orcamento_id) REFERENCES orcamento (id),
    FOREIGN KEY (peca_id) REFERENCES peca (id)
);

CREATE TABLE IF NOT EXISTS registro_execucao (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ordem_servico_id INTEGER NOT NULL,
    tecnico_id INTEGER NOT NULL,
    descricao TEXT NOT NULL,
    criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (ordem_servico_id) REFERENCES ordem_servico (id),
    FOREIGN KEY (tecnico_id) REFERENCES usuario (id)
);

CREATE TABLE IF NOT EXISTS movimentacao_estoque (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    peca_id INTEGER NOT NULL,
    responsavel_id INTEGER NOT NULL,
    tipo TEXT NOT NULL CHECK (tipo IN ('ENTRADA', 'SAIDA')),
    quantidade INTEGER NOT NULL CHECK (quantidade > 0),
    referencia TEXT,
    saldo_apos INTEGER CHECK (saldo_apos >= 0),
    ordem_servico_id INTEGER,
    chave_operacao TEXT NOT NULL UNIQUE,
    criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (peca_id) REFERENCES peca (id),
    FOREIGN KEY (responsavel_id) REFERENCES usuario (id),
    FOREIGN KEY (ordem_servico_id) REFERENCES ordem_servico (id)
);

CREATE TABLE IF NOT EXISTS pagamento (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ordem_servico_id INTEGER NOT NULL UNIQUE,
    responsavel_id INTEGER NOT NULL,
    valor_centavos INTEGER NOT NULL CHECK (valor_centavos > 0),
    forma TEXT NOT NULL,
    criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (ordem_servico_id) REFERENCES ordem_servico (id),
    FOREIGN KEY (responsavel_id) REFERENCES usuario (id)
);

-- ItemOrcamento é uma abstração. O mapeamento concreto é feito por
-- item_servico e item_peca_orcamento, ambos ligados a orcamento.
-- MovimentacaoEstoque também é uma abstração: tipo diferencia EntradaEstoque
-- e SaidaEstoque. As views abaixo oferecem nomes correspondentes às classes.
CREATE VIEW IF NOT EXISTS entrada_estoque AS
SELECT * FROM movimentacao_estoque WHERE tipo = 'ENTRADA';

CREATE VIEW IF NOT EXISTS saida_estoque AS
SELECT * FROM movimentacao_estoque WHERE tipo = 'SAIDA';

CREATE INDEX IF NOT EXISTS ix_os_situacao ON ordem_servico (situacao);
CREATE INDEX IF NOT EXISTS ix_os_cliente ON ordem_servico (cliente_id);
CREATE INDEX IF NOT EXISTS ix_mov_peca ON movimentacao_estoque (peca_id);
CREATE INDEX IF NOT EXISTS ix_mov_os ON movimentacao_estoque (ordem_servico_id);

CREATE TRIGGER IF NOT EXISTS trg_equipamento_cliente_da_os
BEFORE INSERT ON ordem_servico
FOR EACH ROW
WHEN (SELECT cliente_id FROM equipamento WHERE id = NEW.equipamento_id) IS NULL
  OR (SELECT cliente_id FROM equipamento WHERE id = NEW.equipamento_id) <> NEW.cliente_id
BEGIN
    SELECT RAISE(ABORT, 'equipamento_nao_pertence_ao_cliente');
END;

CREATE TRIGGER IF NOT EXISTS trg_item_servico_subtotal
BEFORE INSERT ON item_servico
FOR EACH ROW
WHEN NEW.subtotal_centavos <> NEW.quantidade * NEW.valor_unitario_centavos
BEGIN
    SELECT RAISE(ABORT, 'subtotal_servico_invalido');
END;

CREATE TRIGGER IF NOT EXISTS trg_item_peca_subtotal
BEFORE INSERT ON item_peca_orcamento
FOR EACH ROW
WHEN NEW.subtotal_centavos <> NEW.quantidade * NEW.valor_unitario_centavos
BEGIN
    SELECT RAISE(ABORT, 'subtotal_peca_invalido');
END;
