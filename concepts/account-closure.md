# Closing an account

A signed-in person deletes their own account at `/account`, in all five languages. It happens at once, without a job and without anyone at fbx doing anything.

1. The page says what will be lost, from `GET /v1/auth/account-closure`.
2. `POST /v1/auth/account-closure` e-mails a 6-digit code. It works for 15 minutes and for 5 wrong tries, 5 e-mails per hour. The code confirms the person the same way for a password and for Google sign-in.
3. `POST /v1/auth/account-closure/confirm` `{ code }` ends the payments at Stripe, deletes the data in one transaction, signs out every browser and sends a last e-mail.

**No waiting period, on purpose.** The code already guards against a mistake or an open browser. A period to undo it would need hidden accounts, hidden events and a job that deletes later.

No route takes an account id: the account is always the one of the session cookie. The `X-Test-Uid` header does not work here.

## What happens to the data

| Data | |
|---|---|
| Profile, address, interests, password, Google link, sessions, two-step verification, open e-mail links and join requests | Deleted |
| Events with their translations, published or not | Deleted |
| A business nobody used yet | Deleted |
| Unfinished Google sign-ups with the same address or Google account | Deleted |
| Plus subscription at Stripe | Cancelled at once, no refund. The Stripe customer and its card are deleted. Stripe keeps the invoices and payments |
| Ticket orders never paid | Voided at Stripe and deleted |
| Paid tickets | Lost, no refund; the page says so first. The Stripe customer with the buyer's name is deleted. Stripe keeps the invoice |
| Reserved places | Deleted, and free again for others |
| Payment records (`plus_subscriptions`, `platform_subscriptions`, `event_payments` and paid `orders` as buyer, paid `business_memberships`) | Kept for 10 years (Swiss CO 958f). The `users` row they point to stays with status `deleted` and without e-mail, name, password, photo or language |
| No payment record | The `users` row is deleted too |

Nothing deletes the kept records after the 10 years yet. The first are due in 2037.

## Accounts that cannot be closed there

The page asks them to write to fbx, and they are settled by hand within 30 days:

- the Admin;
- an owner of a business with a payout account, a business plan, members or ticket sales;
- an owner of an event still to come where others hold a reserved place;
- a member with a paid membership that runs at a business's own Stripe account.

## When something fails

- Stripe comes first. If it does not answer, or does not know a customer whose plan still runs, nothing is deleted and the same code works again.
- If only the last e-mail fails, the account is still gone. The log says so.
- A restored database backup would bring deleted accounts back. `closed_accounts` therefore keeps the bare id of each one for 90 days, longer than any backup (the nightly backup removes older ones), and `deploy/backup.sh restore` deletes them again before the site opens. It lists accounts that others depend on in the restored data; those are settled by hand.
- An account closed by hand is not in `closed_accounts`. Add its id: `insert into closed_accounts values ('<id>', now());`

`test_every_table_about_a_user_has_a_rule` fails when a new table points to users, until this page and `account_closure.py` cover it.
