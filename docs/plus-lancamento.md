# Lançar o fbx Plus

O Plus nunca correu no Stripe real: os testes usam uma imitação local. Este guia testa-o em staging com uma conta de teste do Stripe e depois liga-o em produção. Regras do produto: [concepts/subscriptions.md](../concepts/subscriptions.md#fbx-plus).

Nunca ponha chaves `sk_live_` em staging nem chaves `sk_test_` em produção. Uma compra de teste ficaria gravada como Plus ativo na base de dados real.

## 1. Preparar staging

Antes: o código está em `test` e o deploy terminou. O deploy de `main` desliga staging; se for o caso, corra de novo o deploy de `test`. Sem staging ligado, os webhooks não chegam.

No [Stripe](https://dashboard.stripe.com), abra um sandbox e copie as chaves `sk_test_...` e `pk_test_...`. Em Billing → configurações de pagamentos falhados, escolha cancelar a assinatura quando todas as tentativas falharem.

No servidor, na pasta de staging, escreva as duas chaves em `apps/core/.env`:

```bash
STRIPE_SECRET_KEY=sk_test_...
STRIPE_PUBLISHABLE_KEY=pk_test_...
```

Crie o webhook. Se o Stripe já tiver um para este URL, apague-o primeiro, porque cada webhook tem o seu segredo e o Core aceita só um.

```bash
SK=$(grep '^STRIPE_SECRET_KEY=' apps/core/.env | tail -n1 | cut -d= -f2-)
curl https://api.stripe.com/v1/webhook_endpoints -u "$SK:" \
  -d url=https://staging.functionalbox.com/v1/webhooks/stripe \
  -d api_version=2026-05-27.dahlia \
  -d "enabled_events[]=checkout.session.completed" \
  -d "enabled_events[]=customer.subscription.created" \
  -d "enabled_events[]=customer.subscription.updated" \
  -d "enabled_events[]=customer.subscription.deleted" \
  -d "enabled_events[]=invoice.paid" \
  -d "enabled_events[]=invoice.payment_failed"
```

A resposta traz `"secret": "whsec_..."`. Só aparece agora. Crie também o produto e os dois preços:

```bash
docker compose -p fbx-staging -f docker-compose.yml -f docker-compose.deploy.yml \
  exec -e STRIPE_SECRET_KEY="$SK" core python -m fbx_platform.cli setup-plus-stripe
```

Junte os três valores a `apps/core/.env` e ligue o Plus:

```bash
STRIPE_WEBHOOK_SECRET=whsec_...
STRIPE_PLUS_MONTH_PRICE_ID=price_...
STRIPE_PLUS_YEAR_PRICE_ID=price_...
PLUS_ENABLED=true
```

```bash
./deploy/deploy-staging.sh --skip-pull --skip-build
curl -s https://staging.functionalbox.com/v1/plus/offers
curl -s -o /dev/null -w '%{http_code}\n' https://staging.functionalbox.com/v1/webhooks/stripe
```

A primeira resposta tem de trazer `"publishable_key":"pk_test_..."`. A segunda tem de ser `405`: a rota existe e só aceita POST.

## 2. Testar em staging

A venda só abre com 8 eventos com comida ou bebida grátis em todo o fbx, nos próximos 30 dias. O total em `/pricing` inclui também datas mais distantes. Se faltar, importe eventos em `/events` com outra conta.

Use uma conta normal, porque o Admin vê sempre tudo. Em todos os cartões: data futura e CVC qualquer.

| # | Faça | Tem de acontecer |
|---|---|---|
| 1 | Sem Plus, abra um evento com oferta | Não diz que há comida ou bebida grátis |
| 2 | Compre o mensal com `4000 0000 0000 0002` | Cartão recusado, continua sem Plus, sem e-mail |
| 3 | Na mesma página, pague com `4000 0025 0000 3155` e confirme a autenticação | Plus ativo em segundos, e-mail de pagamento de CHF 4.90 |
| 4 | Abra o mesmo evento e use o filtro no mapa | A oferta aparece |
| 5 | Em `/plus`, cancele e depois retome | Acesso mantém-se; e-mail de cancelamento; volta a renovar |
| 6 | Em `/plus`, mude o cartão para `4242 4242 4242 4242` | Mostra 4242, sem cobrança |
| 7 | Com outra conta, compre o anual com `4242 4242 4242 4242` | Plus ativo, e-mail de CHF 39.00 |
| 8 | No Stripe, em Webhooks, reenvie um `invoice.paid` já entregue | Resposta 200, nada muda, sem segundo e-mail |

No fim, todas as entregas em Webhooks têm de estar a 200.

### Renovação e fim do período

O Stripe avança o tempo de um cliente com um relógio de teste. Copie do Stripe o id `cus_...` da conta mensal (nos metadados, `fbx_uid` é o id da conta fbx).

```bash
CUS=cus_...
T0=$(($(date +%s) + 60))
curl https://api.stripe.com/v1/test_helpers/test_clocks -u "$SK:" \
  -H "Stripe-Version: 2026-05-27.dahlia" -d frozen_time=$T0 -d customer=$CUS
CLOCK=clock_...   # o id da resposta
avancar() { curl "https://api.stripe.com/v1/test_helpers/test_clocks/$CLOCK/advance" -u "$SK:" -d frozen_time=$((T0 + $1 * 86400)); }
```

Depois de cada avanço, espere que o relógio fique `ready` no Stripe.

| # | Faça | Tem de acontecer |
|---|---|---|
| 9 | `avancar 32` | Renovação paga, novo e-mail, data de renovação um mês depois |
| 10 | Em `/plus`, mude o cartão para `4000 0000 0000 0341`, depois `avancar 64` | Renovação falha, e-mail de falha, a oferta deixa de aparecer |
| 11 | Em `/plus`, pague com `4242 4242 4242 4242` | Plus volta a ficar ativo |
| 12 | Cancele, depois `avancar 96` | A conta volta a gratuita e pode comprar de novo |

Não apague o relógio antes do passo 12: apaga também o cliente e as assinaturas.

Se algo falhar, guarde o passo, a hora e o erro da entrega em Webhooks.

## 3. Ligar em produção

Só depois de a secção 2 passar. Promover `test` → `main` não liga o Plus: `PLUS_ENABLED` está desligado por omissão.

1. Reveja os termos em `/terms`. Hoje não falam de assinatura, renovação, cancelamento nem reembolso, e indicam a lei dos Países Baixos.
2. Ative a conta do Stripe para pagamentos reais.
3. Na pasta de produção, ponha `sk_live_...` e `pk_live_...` em `apps/core/.env`. Com chaves reais, `/sell` fica indisponível, porque os vendedores só funcionam em modo de teste.
4. Crie o webhook com o comando da secção 1 e o URL `https://functionalbox.com/v1/webhooks/stripe`.
5. Crie o produto e os preços. O comando `setup-plus-stripe` recusa chaves reais, de propósito:

   ```bash
   SK=$(grep '^STRIPE_SECRET_KEY=' apps/core/.env | tail -n1 | cut -d= -f2-)
   curl https://api.stripe.com/v1/products -u "$SK:" -d id=fbx_plus -d name="fbx Plus"
   curl https://api.stripe.com/v1/prices -u "$SK:" -d product=fbx_plus -d currency=chf \
     -d unit_amount=490 -d "recurring[interval]=month" -d lookup_key=fbx_plus_month
   curl https://api.stripe.com/v1/prices -u "$SK:" -d product=fbx_plus -d currency=chf \
     -d unit_amount=3900 -d "recurring[interval]=year" -d lookup_key=fbx_plus_year
   ```

6. Escreva o segredo e os dois preços em `apps/core/.env`, com `PLUS_ENABLED=true` em último lugar. Este é o momento em que a oferta deixa de ser visível para quem não paga.
7. Corra `./deploy/deploy-prod.sh --skip-pull --skip-build`, compre o mensal com um cartão seu, confirme o Plus e o e-mail, cancele e reembolse no Stripe.

Para voltar atrás: `PLUS_ENABLED=false` e o mesmo comando de deploy. Fecha a venda e mostra as ofertas a todos, mas não cancela quem já paga. Essas assinaturas continuam a renovar até serem canceladas no Stripe.
