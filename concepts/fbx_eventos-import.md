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
| Custo € Contabo (CPU/RAM/tráfego) | **Aceitável** para scrape HTML estático leve. Incremental ≈ €0 no VPS já pago. |
| Box partilhado com prod | **Não fazer.** Probabilidade de abuse Contabo é baixa a volumes educados *(guess)*, mas o impacto é **outage de prod** (suspensão do servidor inteiro se falhar o prazo do email de abuse). Separar o worker. |
| Legal / ToS por fonte | **Bloqueador duro** para Eventbrite, Meetup e Facebook Events (ToS + DB rights / produto concorrente). Outras fontes: allowlist + parecer. |
| Schema / CRUD | **Pode seguir.** O bloqueio é aquisição, não o modelo de evento. |

Evidence detail (measured search bench, Contabo abuse process, CJEU notes): Project store `internal/events-crawler-contabo-cost-risk-analysis.md`.

### Compute (medido / inferido / guess)

- Contabo Cloud VPS 4 (publicado Contabo help, ~Dez 2026): ~**€6.40/mês** net (contrato mensal), 4 vCPU / 8 GB / 100 GB / porto 200 Mbit/s. *(fonte: Contabo pricing overview)*
- Um job de scrape de 1-2 fontes, 1-4×/dia, minutos de CPU: **margem residual** no VPS da app. Custo incremental ≈ **€0** se já pagamos o VPS. *(inferido)*
- Se o job competir com Postgres/API sob pico: risco de latência user-facing, não de fatura. Mitigação: `nice`/fila fora de pico, ou VPS scraper barato separado (~mesmo €6-10/mês). *(guess de ordem de grandeza)*

### Bandwidth

- Contabo Cloud VPS: tráfego “unlimited” com **fair use**; Contabo pode **throttlear** o porto se o uso for “exceptionally high or disruptive”. Sem cap TB publicado nas Cloud VPS atuais. *(fonte: Contabo help “bandwidth or traffic limits”)*
- Scrape típico (HTML/JSON, MB-centenas de MB/dia) é **desprezável** frente a servir Next + API. Não esperamos fatura Contabo por scrape. *(inferido)*
- O custo real de bandwidth aparece se usarmos **proxies residenciais** (ver abaixo), não no Contabo.

### IP reputation e blocks

- Contabo é AS51167 (hosting). Cloudflare e WAFs tratam isto como bot/hosting. Um segundo Contabo VPS **isola abuse**, mas **não** melhora a taxa de block nos alvos.
- Outbound autenticado da API (Stripe, Firebase Admin, Turnstile) usa secret keys. Um IP “queimado” sozinho é improvável de partir esses calls *(inferido)*. O risco real no box partilhado é o **processo de abuse Contabo** (email com deadline → suspensão do servidor).
- Nominatim público: quota **por aplicação**. Geocode de scrape no mesmo User-Agent que o mapa partilha o budget e um ban parte o map search. Preferir coords da fonte (JSON-LD); senão geocoder comercial ou Nominatim self-hosted + cache.
- Outreach email: **nunca** do IP Contabo. Usar provider transacional.
- Mitigações se houver scrape:
  1. Worker em **VPS separado**, sem secrets de prod; escreve só staging.
  2. Nunca no processo da API.
  3. User-Agent honesto + robots.txt + backoff; preferir feeds.

### Legal / ToS (EU/CH context)

- **Não scrapear Eventbrite / Meetup / Facebook Events.** ToS proíbem; listagens de agregadores encaixam no padrão “parasitical competing product” (CJEU C-762/19 *CV-Online*). Copiar factos (título, data, venue, preço) + link a partir do **site do organizador** é risco mais baixo; não copiar descrições/imagens.
- Contactos de organizador = dados pessoais (GDPR / revFADP). Legitimate-interest assessment + art. 14; outreach em PT/DE/CH tem regras de consentimento de marketing. Parecer antes de escala.
- Publicar evento pago sem autorização: regra “paid → outreach” mantém-se.
- **Não somos advogados.** Allowlist de fontes + parecer curto antes de qualquer HTML scrape.

### Ops

- HTML muda → parsers partem. Custo contínuo de manutenção >> custo Contabo.
- Precisa: logs, alertas de falha, métricas de dedupe/qualidade, moderação de spam, attribution (`source_url`, `source_name`).
- Scheduling: off-peak, jitter, rate limit por domínio, circuit breaker após N 429/403.

### Rate limits e proxies

- 1 conexão/host, 5–10 s entre pedidos (ou `Crawl-delay`), circuit breaker em 403/429.
- **Não usar proxies residenciais** para contornar blocks. Isso vira evasão de medida técnica. Se o alvo bloqueia um bot educado, pedir feed ou largar a fonte.
- Proxies datacenter não melhoram AS51167.

### Alternativas mais seguras (preferidas)

1. **APIs / iCal / RSS / Open Data** municipais e desportivos.
2. **CSV/JSON parceiro** no mesmo schema do bulk user import.
3. **Outreach orgânico** + user-created (mapa cresce mais lento, dados limpos).
4. **Provider de dados** pago (contrato claro) se volume justificar.
5. Se scrape for inevitável: **worker isolado + IP próprio**, nunca no egress da API Contabo.

### Relação com o issue de schema

O bloqueador duro é **onde** e **como** se adquirem dados, não o modelo de evento. Schema multilingual + CRUD + bulk user insert seguem. Crawler Contabo-prod **fora de âmbito** até haver egress separado e fontes aprovadas.
