-- =====================================================================
--  CAJU ANALYTICS · Schema PostgreSQL (Supabase)
--  Rode no Supabase: SQL Editor → New query → cole e execute.
--  Ou: python etl.py --criar-schema
-- =====================================================================

-- 1) IBGE / PAM (tabela 5457) — produção anual de castanha de caju por UF
CREATE TABLE IF NOT EXISTS pam_producao (
    ano                 integer      NOT NULL,
    cod_uf              integer      NOT NULL,
    uf                  varchar(2)   NOT NULL,
    uf_nome             text,
    regiao              text,
    area_colhida_ha     numeric,
    qtd_t               numeric,
    rendimento_kg_ha    numeric,
    valor_mil_reais     numeric,
    atualizado_em       timestamptz  DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (ano, cod_uf)
);

-- 2) MDIC / Comex Stat — exportações mensais por NCM × UF × país
--    NCM 08013100 = castanha de caju com casca | 08013200 = sem casca
CREATE TABLE IF NOT EXISTS comex_exportacao (
    ano             integer      NOT NULL,
    mes             integer      NOT NULL,
    ncm             varchar(8)   NOT NULL,
    produto         text,
    uf              varchar(2)   NOT NULL,
    pais            text         NOT NULL,
    fob_usd         numeric,
    kg_liquido      numeric,
    atualizado_em   timestamptz  DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (ano, mes, ncm, uf, pais)
);

-- 3) FAOSTAT — produção (QCL), comércio (TCL) e preço ao produtor (PP), formato longo
CREATE TABLE IF NOT EXISTS fao_indicadores (
    dominio         varchar(5)   NOT NULL,
    iso3            varchar(20)  NOT NULL,
    pais            text,
    item_cod        varchar(10)  NOT NULL,
    item            text,
    elemento        text         NOT NULL,
    unidade         text,
    ano             integer      NOT NULL,
    valor           numeric,
    atualizado_em   timestamptz  DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (dominio, iso3, item_cod, elemento, ano)
);

-- 4) Open-Meteo (ERA5) — clima mensal em polos produtores (Brasil e mundo)
CREATE TABLE IF NOT EXISTS clima_mensal (
    ano             integer      NOT NULL,
    mes             integer      NOT NULL,
    local           text         NOT NULL,
    pais_iso3       varchar(3),
    uf              varchar(2),
    lat             numeric,
    lon             numeric,
    precip_mm       numeric,
    et0_mm          numeric,
    temp_media_c    numeric,
    temp_max_c      numeric,
    dias            integer,
    atualizado_em   timestamptz  DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (ano, mes, local)
);

-- 5) Banco Central / SGS — câmbio e inflação mensais
CREATE TABLE IF NOT EXISTS indicadores_bcb (
    data            date         NOT NULL,
    serie           integer      NOT NULL,
    descricao       text,
    valor           numeric,
    atualizado_em   timestamptz  DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (data, serie)
);

-- 6) Linha do tempo das tarifas dos EUA ("tarifaço") — tabela de referência editável
CREATE TABLE IF NOT EXISTS tarifa_eua (
    inicio                      date     NOT NULL PRIMARY KEY,
    fim                         date,
    aliquota_caju_pct           numeric  NOT NULL,
    aliquota_geral_brasil_pct   numeric,
    descricao                   text,
    fonte                       text,
    atualizado_em               timestamptz DEFAULT CURRENT_TIMESTAMP
);

-- 7) Log das cargas
CREATE TABLE IF NOT EXISTS etl_log (
    id              bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    fonte           text,
    executado_em    timestamptz  DEFAULT CURRENT_TIMESTAMP,
    linhas          integer,
    status          text,
    mensagem        text,
    duracao_s       numeric
);

-- Índices de apoio aos filtros do dashboard
CREATE INDEX IF NOT EXISTS ix_comex_pais   ON comex_exportacao (pais);
CREATE INDEX IF NOT EXISTS ix_comex_uf     ON comex_exportacao (uf);
CREATE INDEX IF NOT EXISTS ix_fao_elem     ON fao_indicadores (elemento, ano);
CREATE INDEX IF NOT EXISTS ix_clima_local  ON clima_mensal (local);

-- Segurança: liga RLS sem políticas → a API REST pública (anon key) não lê nada.
-- O app conecta com o usuário postgres (pooler), que ignora RLS.
ALTER TABLE pam_producao      ENABLE ROW LEVEL SECURITY;
ALTER TABLE comex_exportacao  ENABLE ROW LEVEL SECURITY;
ALTER TABLE fao_indicadores   ENABLE ROW LEVEL SECURITY;
ALTER TABLE clima_mensal      ENABLE ROW LEVEL SECURITY;
ALTER TABLE indicadores_bcb   ENABLE ROW LEVEL SECURITY;
ALTER TABLE tarifa_eua        ENABLE ROW LEVEL SECURITY;
ALTER TABLE etl_log           ENABLE ROW LEVEL SECURITY;
