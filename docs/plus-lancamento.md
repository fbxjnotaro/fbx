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

Se criar ou editar o webhook na página do Stripe, escolha `customer.subscription.*` e não `subscription_schedule.*`: os nomes são parecidos, mas os segundos são outra coisa. Com os errados a compra funciona, porque basta o `invoice.paid`, mas o fbx não recebe cancelamentos nem o fim da assinatura.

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

A venda só abre com 8 eventos com comida ou bebida grátis em todo o fbx, nos próximos 90 dias. O total em `/pricing` inclui também datas mais distantes. Se faltar, importe eventos em `/events` com outra conta.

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

Só depois de a secção 2 passar e de `main` ter a verificação da assinatura dos webhooks. Promover `test` → `main` não liga o Plus: `PLUS_ENABLED` está desligado por omissão.

O sandbox e a conta real são separados. Chaves, produto, preços e webhook do sandbox não existem na conta real, e as definições podem ser diferentes. Faça tudo o que se segue na conta real, não no sandbox.

### No Stripe

1. **Ativar a conta:** [verifique a empresa](https://dashboard.stripe.com/account/onboarding). O país não se pode mudar depois.
2. **Dados públicos:** em [Public details](https://dashboard.stripe.com/settings/public), nome, site, e-mail de apoio e o texto que aparece no extrato do cartão. Desligue a opção de mostrar o telefone em recibos e faturas. O endereço não se pode esconder: sem endereço de apoio, o Stripe mostra o da empresa.
3. **Marca:** em [Branding](https://dashboard.stripe.com/account/branding), ícone, logótipo e cor. JPG ou PNG, até 512 KB e com pelo menos 128 × 128 px. A cor principal do site é `#ff603e`.
4. **Fatura:** em [Invoice settings](https://dashboard.stripe.com/settings/billing/invoice), numeração sequencial para a conta toda com um prefixo como `FBX`, texto por omissão e rodapé com o nome legal e o número da empresa, sem telefone nem endereço. Só acrescente um número de IVA se a empresa o tiver.
5. **Pagamentos falhados:** em [Billing → Revenue recovery → Retries](https://dashboard.stripe.com/revenue_recovery/retries), cancelar a assinatura quando todas as tentativas falharem.
6. **Chaves:** em [API keys](https://dashboard.stripe.com/apikeys), copie `pk_live_...` e crie uma chave secreta com "Full access (except sensitive permissions)". Essa não pode enviar dinheiro para fora nem criar contas de vendedor. O Stripe mostra-a uma só vez: guarde-a num gestor de palavras-passe.

O e-mail de pagamento do fbx traz o valor e o número da fatura, sem link para o PDF, porque o PDF mostra o endereço da empresa. Se um cliente pedir a fatura, descarregue-a no Stripe. O Stripe não envia nada ao cliente, porque o fbx não lhe dá o e-mail do cliente. Em [Customer emails](https://dashboard.stripe.com/settings/emails), deixe os envios desligados.

### No servidor

Antes, confirme em `/terms` o nome legal, a morada e o e-mail (estão em `apps/web/src/content/company.ts`). Os termos prometem:

- **Reembolso:** valor total a quem escrever até 14 dias depois do primeiro pagamento ou de uma renovação anual. No Stripe, abra a assinatura, cancele-a **imediatamente** e reembolse o pagamento, no máximo 14 dias depois do pedido. Reembolsar sem cancelar deixa o Plus ativo.
- **Aviso:** e-mail 30 dias antes de subir o preço, reduzir o Plus ou mudar os termos. O fbx não o envia sozinho.
- **Venda só a quem vive na Suíça:** o site diz isto, mas não o verifica. Para vender na UE faltam o botão de desistência (obrigatório desde 19.06.2026), o IVA de cada país e o aviso antes da renovação anual.

Na pasta de produção:

1. Ponha as duas chaves em `STRIPE_SECRET_KEY` e `STRIPE_PUBLISHABLE_KEY`, em `apps/core/.env`. Não as ponha em `apps/api/.env`: esse serviço antigo cria pagamentos sem login. Com chaves reais, no Core só o Plus aceita pagamentos. Vendedores, Partner, Business e bilhetes ficam indisponíveis.
2. Crie o webhook com o comando da secção 1 e o URL `https://functionalbox.com/v1/webhooks/stripe`. Se já existir um para este URL na conta real, apague-o primeiro.
3. Crie o produto e os preços, se a conta real ainda não os tiver. "Copy to live mode", no sandbox, já os cria, e cada clique cria outro produto. Nesse caso copie só os IDs `price_...`. O comando `setup-plus-stripe` recusa chaves reais, de propósito:

   ```bash
   SK=$(grep '^STRIPE_SECRET_KEY=' apps/core/.env | tail -n1 | cut -d= -f2-)
   curl https://api.stripe.com/v1/products -u "$SK:" -d id=fbx_plus -d name="fbx Plus"
   curl https://api.stripe.com/v1/prices -u "$SK:" -d product=fbx_plus -d currency=chf \
     -d unit_amount=490 -d "recurring[interval]=month" -d lookup_key=fbx_plus_month
   curl https://api.stripe.com/v1/prices -u "$SK:" -d product=fbx_plus -d currency=chf \
     -d unit_amount=3900 -d "recurring[interval]=year" -d lookup_key=fbx_plus_year
   ```

4. Escreva `STRIPE_WEBHOOK_SECRET`, `STRIPE_PLUS_MONTH_PRICE_ID` e `STRIPE_PLUS_YEAR_PRICE_ID` em `apps/core/.env`, com `PLUS_ENABLED=true` em último lugar. Este é o momento em que a oferta deixa de ser visível para quem não paga.
5. Corra `./deploy/deploy-prod.sh --skip-pull --skip-build` e depois `./deploy/check-plus.sh`, que só lê. Tem de dar OK em tudo, com "eventos em falta=nenhum". Depois compre o mensal com um cartão seu, confirme o Plus e o e-mail, cancele e reembolse no Stripe.

Para voltar atrás: `PLUS_ENABLED=false` e o mesmo comando de deploy. Fecha a venda e mostra as ofertas a todos, mas não cancela quem já paga. Essas assinaturas continuam a renovar até serem canceladas no Stripe.
