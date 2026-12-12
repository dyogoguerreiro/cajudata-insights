# 🌰 CajuData Insights — Inteligência de Dados da Cajucultura

Plataforma de Business Intelligence em **Python + Streamlit** para analisar a cadeia produtiva da
**castanha de caju** no Brasil, com destaque para o Nordeste (Ceará, Piauí e Rio Grande do Norte).
Ela cruza **mercado** (preços e exportações), **produção agrícola** e **clima** (chuva, temperatura, estiagem
e os episódios de El Niño e La Niña), usando apenas dados públicos e oficiais.

## Dashboards

| # | Página | O que responde |
|---|---|---|
| 1 | **Visão Geral** | Quanto se produz, a que preço, com que produtividade; ranking e participação dos estados; destaques automáticos |
| 2 | **Análise de Preços** | Preço ao produtor nominal e real (IPCA), preço de exportação mensal, sazonalidade, preços internacionais e o tarifaço dos EUA |
| 3 | **Produção Agrícola** | Mapa, ranking, produtividade por estado e região, evolução da área colhida e o Brasil no mundo |
| 4 | **Clima e El Niño** | Episódios oficiais de El Niño/La Niña (NOAA), produção por fase, chuva, temperatura, estiagens e clima × produção |
| 5 | **Rentabilidade** | Preço e receita observados × custo informado pelo usuário (margem simulada e sinalizada) |
| 6 | **Correlações e Previsões** | Pearson, Spearman, regressão, média móvel, comparação de períodos, previsões avaliadas e cenários de prejuízo |
| 7 | **Dados e Metodologia** | Fontes, períodos, dados ausentes, fórmulas, limitações, tabelas com exportação CSV/Excel e atualização dos dados |

Os filtros de período, região e estado valem para todas as páginas. Clicar em mapas, barras ou linhas de
tabela também filtra o app inteiro.

## Fontes de dados

| Fonte | O que traz | Granularidade |
|---|---|---|
| IBGE · PAM (SIDRA, tabela 5457) | produção, área colhida, rendimento e valor da produção | anual × UF |
| MDIC · Comex Stat | exportações FOB e peso, NCM 0801.31 (com casca) e 0801.32 (amêndoa) | mensal × UF × país |
| FAOSTAT (QCL, TCL, PP) | produção, comércio e preço ao produtor no mundo | anual × país |
| Open-Meteo Archive (ERA5) | chuva, evapotranspiração e temperatura em 14 municípios-polo | mensal |
| Banco Central · SGS 3698 e 433 | dólar PTAX e IPCA | mensal |
| NOAA / CPC · ONI | Índice Oceânico Niño (lido direto da NOAA ao abrir o app) | trimestre móvel |
| Tarifas dos EUA | linha do tempo das alíquotas (tabela de referência em `etl.py`) | por vigência |

Os dados são coletados por `etl.py` e gravados num banco **PostgreSQL (Supabase)**. Sem dados no banco, o
app abre em **modo demonstração** com dados sintéticos, claramente sinalizados.

## Estrutura

```
├── app.py                          # dashboards (Streamlit + Plotly)
├── etl.py                          # coleta das APIs públicas → upsert no banco
├── sql/schema.sql                  # criação das tabelas
├── requirements.txt
├── .streamlit/
│   ├── config.toml                 # tema
│   └── secrets.toml.example        # modelo de credenciais
├── .github/workflows/etl.yml       # carga mensal automática (opcional)
└── .gitignore
```

## Como rodar localmente

1. **Banco**: crie um projeto gratuito no [Supabase](https://supabase.com) e, no *SQL Editor*, rode `sql/schema.sql`.
2. **Credenciais**: copie `.streamlit/secrets.toml.example` para `.streamlit/secrets.toml` e preencha com a
   conexão do **Session pooler** (Project Settings → Database → Connection string).
3. **Instalar e carregar os dados**:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate            # Windows  (Linux/Mac: source .venv/bin/activate)
   pip install -r requirements.txt
   python etl.py                      # carga completa (2005 → hoje)
   python etl.py --fontes clima       # só uma fonte
   ```
4. **Abrir o app**: `streamlit run app.py`

> O Open-Meteo gratuito tem cota por hora. Se a carga de clima parar no meio, rode `python etl.py --fontes clima`
> de novo mais tarde: ela continua das cidades que faltam.

## Publicar no Streamlit Community Cloud

1. Suba este repositório no GitHub (o `secrets.toml` **não** vai junto; ele está no `.gitignore`).
2. Em [share.streamlit.io](https://share.streamlit.io) → **Create app** → escolha o repositório, a branch `main`
   e o arquivo `app.py`. Em *Advanced settings*, selecione Python **3.12**.
3. Em *Advanced settings → Secrets*, cole o conteúdo do seu `secrets.toml` (conexão do banco e `[app] admin_password`).
4. **Deploy**. A atualização dos dados pelo próprio app fica em *Dados e Metodologia → Atualizar dados*,
   protegida pela senha de administrador.

### Carga automática (opcional)

O workflow `.github/workflows/etl.yml` roda o ETL todo dia 10. Para ativar, crie no GitHub
(*Settings → Secrets and variables → Actions*) o secret `DATABASE_URL` com a URL do pooler:
`postgresql+psycopg2://postgres.SEU_PROJECT_REF:SUA_SENHA@aws-0-REGIAO.pooler.supabase.com:5432/postgres?sslmode=require`

## Metodologia e limitações

- **Preço ao produtor** = valor da produção ÷ quantidade (IBGE). O **preço real** é corrigido pelo IPCA até o último mês disponível.
- **El Niño / La Niña** pelo critério da NOAA: ONI ≥ +0,5 °C ou ≤ −0,5 °C por 5 trimestres móveis seguidos.
  A intensidade vem do pico do índice.
- **Previsões**: modelo ingênuo, regressão linear e Holt-Winters, avaliados com separação temporal (MAE, RMSE, MAPE).
  São estimativas, não certezas.
- **Correlação não é causalidade**: manejo, idade dos pomares, área cultivada e câmbio também influenciam produção e preço.
- A base é **estadual** (sem municípios nem área plantada), traz só a série **agrícola** (sem extrativismo)
  e **não tem custos de produção**: a rentabilidade é uma simulação sinalizada.
- O clima vem de reanálise (ERA5) em municípios-polo, não de estações INMET/FUNCEME.

## Tecnologias

Python · Streamlit · Pandas · NumPy · Plotly · Statsmodels · SciPy · SQLAlchemy · PostgreSQL (Supabase)
