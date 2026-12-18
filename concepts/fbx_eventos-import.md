# fbx - Importação de eventos (scraper + seed)

Objetivo: encher o mapa cedo com eventos sport/wellness, sem depender só de users a criar.

Produto: **fbx** (Functional Box). Não confundir com fbox.ai.

## Estratégia

1. **Aquisição de dados** para fontes públicas (listagens, calendários, feeds/APIs). Critérios: sport + wellness; priorizar grátis.
2. **Grátis (entrada free).** Importar e publicar na app (com fonte + link original). Inclui eventos free com comida/bebida grátis quando detetável.
3. **Pagos.** Não publicar à bruta. Email ao organizador pedindo autorização para divulgar. Convite a criar conta fbx e usar features.
4. **User-created.** Continua em paralelo. Mesmo modelo de evento no mapa/filtros e nos mesmos endpoints CRUD.

Preferir **feed/API oficial** ou CSV parceiro. Scraper HTML só onde não houver alternativa.

## Pipeline

Job periódico → fetch por região/keywords → normaliza (ver schema em [events-schema-i18n.md](./events-schema-i18n.md)) → classifica free vs paid → dedupe → free → DB `imported`; paid → fila de outreach (email) → se autorizar → publica + opcional onboarding fbx.

## Preferência do user

Em settings: toggle “mostrar eventos com comida/bebida grátis”. O normalizer grava flags `free_entry`, `free_food`, `free_drink`; o mapa/filtros respeitam essa preferência.

## MVP de volume

1-2 fontes fortes via API/feed (ou scraper em host **separado**) + flag free/paid + email template para paid. Mapa já mostra volume.

---

## Custos e consequências: crawler no Contabo / servidor nosso

Pergunta: correr o scraper **no mesmo Contabo** onde está a app/API.

### Veredito

| Nível | Conclusão |
|-------|-----------|
| Custo € Contabo (CPU/RAM/tráfego) | **Aceitável** para scrape leve e periódico. Não é o problema. |
| Risco operacional / IP | **Bloqueador duro** se o scraper partilha o IP de egress da API/prod. |
| Legal / ToS | **Risco sério por fonte**, não absoluto. Bloqueia scrape “à bruta”; não bloqueia o schema CRUD. |

**Não** implementar scrape no IP de produção Contabo. O issue de schema/CRUD/i18n **pode** seguir. A aquisição automatizada fica em fase própria com egress isolado ou sem scrape.

### Compute (medido / inferido / guess)

- Contabo Cloud VPS 4 (publicado Contabo help, ~Dez 2026): ~**€6.40/mês** net (contrato mensal), 4 vCPU / 8 GB / 100 GB / porto 200 Mbit/s. *(fonte: Contabo pricing overview)*
- Um job de scrape de 1-2 fontes, 1-4×/dia, minutos de CPU: **margem residual** no VPS da app. Custo incremental ≈ **€0** se já pagamos o VPS. *(inferido)*
- Se o job competir com Postgres/API sob pico: risco de latência user-facing, não de fatura. Mitigação: `nice`/fila fora de pico, ou VPS scraper barato separado (~mesmo €6-10/mês). *(guess de ordem de grandeza)*

### Bandwidth

- Contabo Cloud VPS: tráfego “unlimited” com **fair use**; Contabo pode **throttlear** o porto se o uso for “exceptionally high or disruptive”. Sem cap TB publicado nas Cloud VPS atuais. *(fonte: Contabo help “bandwidth or traffic limits”)*
- Scrape típico (HTML/JSON, MB-centenas de MB/dia) é **desprezável** frente a servir Next + API. Não esperamos fatura Contabo por scrape. *(inferido)*
- O custo real de bandwidth aparece se usarmos **proxies residenciais** (ver abaixo), não no Contabo.

### IP reputation e blocks

- IPs Contabo / datacenter são fáceis de classificar. Muitos sites bloqueiam ou desafiam (403, CAPTCHA, rate limit).
- **Pior caso:** o mesmo IP serve a API pública. Um ban ou rate-limit no IP pode afetar health checks, webhooks Stripe, ou clientes que partilhem allowlists. Isto é o bloqueador duro.
- Mitigações obrigatórias se algum dia houver scrape:
  1. Host/worker scraper com **IP distinto** (segundo VPS, ou proxy pool).
  2. Nunca scrapear a partir do processo da API.
  3. User-Agent honesto + robots.txt + backoff; preferir feeds.

### Legal / ToS (EU/CH context)

- ToS do site-alvo podem proibir scraping; violar ToS ≠ crime automático, mas abre risco civil e de ban permanente.
- Conteúdo e bases de dados: direitos de autor / *sui generis* DB rights (UE) podem restringir extração sistemática.
- Publicar evento pago **sem autorização** do organizador é má fé de produto e risco reputacional; a regra “paid → outreach” mantém-se.
- Email de outreach: GDPR/LSG (CH). Base legal, opt-out, identidade clara fbx. Sem listas compradas.
- **Não somos advogados.** Antes de scrape em produção: lista de fontes + parecer curto (ToS + robots + uso justo). Até lá: só APIs, iCal, CSV parceiro, ou user-created.

### Ops

- HTML muda → parsers partem. Custo contínuo de manutenção >> custo Contabo.
- Precisa: logs, alertas de falha, métricas de dedupe/qualidade, moderação de spam, attribution (`source_url`, `source_name`).
- Scheduling: off-peak, jitter, rate limit por domínio, circuit breaker após N 429/403.

### Rate limits e proxies

- Sem proxy: suficiente para 1-2 feeds/APIs educadas. *(inferido)*
- Com scrape HTML agressivo multi-fonte: datacenter IP falha cedo; proxies residenciais custam tipicamente **dezenas-centenas USD/mês** conforme volume. *(guess; validar quote antes de comprar)*
- Proxies não resolvem ToS/legal; só mascaram IP.

### Alternativas mais seguras (preferidas)

1. **APIs / iCal / RSS / Open Data** municipais e desportivos.
2. **CSV/JSON parceiro** no mesmo schema do bulk user import.
3. **Outreach orgânico** + user-created (mapa cresce mais lento, dados limpos).
4. **Provider de dados** pago (contrato claro) se volume justificar.
5. Se scrape for inevitável: **worker isolado + IP próprio**, nunca no egress da API Contabo.

### Relação com o issue de schema

O bloqueador duro é **onde** e **como** se adquirem dados, não o modelo de evento. Schema multilingual + CRUD + bulk user insert seguem. Crawler Contabo-prod **fora de âmbito** até haver egress separado e fontes aprovadas.
