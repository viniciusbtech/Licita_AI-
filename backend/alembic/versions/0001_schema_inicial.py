"""Schema inicial: tabelas, contas de banco e view analítica."""
import os

from alembic import op

revision = "0001"
down_revision = None


def _lit(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def upgrade() -> None:
    app_pw = _lit(os.environ["APP_DB_PASSWORD"])
    ro_pw = _lit(os.environ["READONLY_DB_PASSWORD"])

    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    op.execute("""
    CREATE TABLE configuracao (
        chave text PRIMARY KEY,
        valor text NOT NULL
    );
    INSERT INTO configuracao (chave, valor) VALUES ('alerta_dias', '15');

    CREATE TABLE situacao_grupo (
        situacao text PRIMARY KEY,
        grupo text NOT NULL CHECK (grupo IN
            ('EM_ANDAMENTO','HOMOLOGADO','CONCLUIDO','DESERTO','ARQUIVADO')),
        ativo boolean NOT NULL
    );
    INSERT INTO situacao_grupo (situacao, grupo, ativo) VALUES
        ('ANÁLISE INICIAL CCL','EM_ANDAMENTO',true),
        ('PESQUISA DE PREÇOS','EM_ANDAMENTO',true),
        ('AJUSTES DEMANDANTE','EM_ANDAMENTO',true),
        ('DOTAÇÃO','EM_ANDAMENTO',true),
        ('PGF','EM_ANDAMENTO',true),
        ('EDITAL','EM_ANDAMENTO',true),
        ('PREGOEIRO','EM_ANDAMENTO',true),
        ('HOMOLOGADO','HOMOLOGADO',false),
        ('CONCLUÍDO','CONCLUIDO',false),
        ('CIÊNCIA DO REQUISITANTE','CONCLUIDO',false),
        ('DESERTO','DESERTO',false),
        ('ARQUIVADO PELO DEMANDANTE','ARQUIVADO',false),
        ('ARQUIVADO PELO REQUISITANTE','ARQUIVADO',false);

    CREATE TABLE usuario (
        id serial PRIMARY KEY,
        email text NOT NULL UNIQUE,
        senha_hash text NOT NULL,
        perfil text NOT NULL DEFAULT 'ADMIN' CHECK (perfil IN ('ADMIN')),
        ativo boolean NOT NULL DEFAULT true,
        criado_em timestamptz NOT NULL DEFAULT now()
    );

    CREATE TABLE lote_importacao (
        id serial PRIMARY KEY,
        origem text NOT NULL CHECK (origem IN ('CSV','XLSX','GOOGLE_SHEETS','SEED')),
        arquivo text,
        usuario_id integer REFERENCES usuario(id),
        iniciado_em timestamptz NOT NULL DEFAULT now(),
        finalizado_em timestamptz,
        status text NOT NULL DEFAULT 'EM_ANDAMENTO'
            CHECK (status IN ('EM_ANDAMENTO','CONCLUIDO','FALHOU')),
        linhas_lidas integer NOT NULL DEFAULT 0,
        inseridos integer NOT NULL DEFAULT 0,
        atualizados integer NOT NULL DEFAULT 0,
        ignorados integer NOT NULL DEFAULT 0,
        com_erro integer NOT NULL DEFAULT 0
    );

    CREATE TABLE erro_importacao (
        id serial PRIMARY KEY,
        lote_id integer NOT NULL REFERENCES lote_importacao(id) ON DELETE CASCADE,
        linha integer NOT NULL,
        campo text,
        mensagem text NOT NULL,
        valor_bruto text
    );
    CREATE INDEX ix_erro_lote ON erro_importacao (lote_id);

    CREATE TABLE processo (
        id serial PRIMARY KEY,
        modalidade text NOT NULL CHECK (modalidade IN ('Pregão','Dispensa','Inexigibilidade')),
        numero_processo text NOT NULL,
        objeto text NOT NULL,
        demandante text NOT NULL,
        tipo text NOT NULL CHECK (tipo IN ('BENS','SERVIÇOS')),
        valor_estimado numeric(15,2) CHECK (valor_estimado >= 0),
        valor_final numeric(15,2) CHECK (valor_final >= 0),
        situacao text NOT NULL,
        setor_atual text NOT NULL,
        data_abertura date NOT NULL,
        data_publicacao date,
        data_entrada_etapa date,
        data_ultima_movimentacao date,
        data_encerramento date,
        natureza_dados text NOT NULL DEFAULT 'REAL',
        lote_id integer REFERENCES lote_importacao(id),
        criado_em timestamptz NOT NULL DEFAULT now(),
        atualizado_em timestamptz NOT NULL DEFAULT now(),
        CONSTRAINT uq_processo UNIQUE (modalidade, numero_processo),
        CONSTRAINT ck_enc_apos_abertura CHECK (data_encerramento IS NULL OR data_encerramento >= data_abertura),
        CONSTRAINT ck_mov_apos_abertura CHECK (data_ultima_movimentacao IS NULL OR data_ultima_movimentacao >= data_abertura)
    );
    CREATE INDEX ix_processo_modalidade ON processo (modalidade);
    CREATE INDEX ix_processo_situacao ON processo (situacao);
    CREATE INDEX ix_processo_demandante ON processo (demandante);
    CREATE INDEX ix_processo_abertura ON processo (data_abertura);
    CREATE INDEX ix_processo_mov ON processo (data_ultima_movimentacao);

    CREATE TABLE documento (
        id serial PRIMARY KEY,
        nome text NOT NULL,
        hash_sha256 text NOT NULL UNIQUE,
        paginas integer,
        status text NOT NULL DEFAULT 'PENDENTE'
            CHECK (status IN ('PENDENTE','INDEXANDO','INDEXADO','SEM_TEXTO','FALHOU')),
        versao integer NOT NULL DEFAULT 1,
        criado_em timestamptz NOT NULL DEFAULT now()
    );
    """)

    op.execute("""
    CREATE VIEW v_processos AS
    WITH cfg AS (
        SELECT
            COALESCE((SELECT valor::date FROM configuracao WHERE chave = 'data_base'),
                     (now() AT TIME ZONE 'America/Sao_Paulo')::date) AS hoje,
            COALESCE((SELECT valor::int FROM configuracao WHERE chave = 'alerta_dias'), 15) AS alerta_dias
    )
    SELECT
        p.numero_processo,
        p.modalidade,
        CASE WHEN p.modalidade = 'Pregão' THEN 'Licitação' ELSE 'Contratação direta' END
            AS forma_contratacao,
        p.objeto,
        p.demandante,
        p.tipo,
        p.valor_estimado,
        p.valor_final,
        p.situacao,
        COALESCE(g.grupo, 'DESCONHECIDO') AS grupo_situacao,
        COALESCE(g.ativo, false) AS ativo,
        p.setor_atual,
        p.data_abertura,
        p.data_publicacao,
        p.data_entrada_etapa,
        p.data_ultima_movimentacao,
        p.data_encerramento,
        CASE WHEN COALESCE(g.ativo, false) THEN cfg.hoje - p.data_abertura END
            AS dias_em_aberto,
        CASE WHEN COALESCE(g.ativo, false) THEN cfg.hoje - p.data_ultima_movimentacao END
            AS dias_sem_movimentacao,
        COALESCE(g.ativo AND (cfg.hoje - p.data_ultima_movimentacao) > cfg.alerta_dias, false)
            AS em_alerta,
        CASE WHEN NOT COALESCE(g.ativo, false) AND p.data_encerramento IS NOT NULL
             THEN p.data_encerramento - p.data_abertura END AS dias_tramitacao,
        p.natureza_dados
    FROM processo p
    LEFT JOIN situacao_grupo g ON g.situacao = p.situacao
    CROSS JOIN cfg;
    """)

    # Contas: migração (dona) / aplicação / somente leitura
    op.execute(f"""
    DO $$ BEGIN
        IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'licita_app') THEN
            CREATE ROLE licita_app LOGIN PASSWORD {app_pw};
        END IF;
        IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'licita_readonly') THEN
            CREATE ROLE licita_readonly LOGIN PASSWORD {ro_pw};
        END IF;
    END $$;
    REVOKE ALL ON SCHEMA public FROM PUBLIC;
    GRANT USAGE ON SCHEMA public TO licita_app, licita_readonly;

    GRANT SELECT, INSERT, UPDATE, DELETE ON processo, lote_importacao, erro_importacao,
        documento, usuario, configuracao TO licita_app;
    GRANT SELECT ON situacao_grupo TO licita_app;
    GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO licita_app;
    GRANT SELECT ON v_processos TO licita_app;

    -- A view lê as tabelas com os privilégios do dono, então o readonly só enxerga a view.
    GRANT SELECT ON v_processos TO licita_readonly;
    ALTER ROLE licita_readonly SET statement_timeout = '5s';
    ALTER ROLE licita_readonly SET default_transaction_read_only = on;
    ALTER ROLE licita_readonly SET search_path = public;
    """)


def downgrade() -> None:
    op.execute("""
    DROP VIEW IF EXISTS v_processos;
    DROP TABLE IF EXISTS documento, processo, erro_importacao, lote_importacao,
        usuario, situacao_grupo, configuracao;
    DROP OWNED BY licita_app;
    DROP OWNED BY licita_readonly;
    DROP ROLE IF EXISTS licita_app;
    DROP ROLE IF EXISTS licita_readonly;
    """)
