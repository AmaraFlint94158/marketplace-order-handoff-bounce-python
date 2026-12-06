# Suppression-aware marketplace order handoff

The decision in this example is simple: an order can move from seller asset to buyer update, while a hard-bounced buyer address stops only the email side of that handoff. The business result is explicit in `HandoffResult`, so an orchestration agent can continue the order workflow without guessing whether a message was accepted.

Infrai keeps the integration to one key and one small HTTP client. The Python code calls the suppression check before `infrai.email.send`, and the client reads the service envelope before deciding whether a response is usable. There is no vendor SDK in this repository; the request boundary is visible in `src/marketplace_mail.py`.

## The architecture decision

The alternatives were: send first and react to a bounce later, keep a local suppression table, or ask the provider at the moment of the buyer update. The first option can expose a known-bad address to another delivery attempt. A local table adds synchronization work to every seller and buyer workflow. This repository chooses the provider check at handoff time because the decision sits next to the send, the result is easy to audit, and the order state can remain independent from delivery state.

The one real gotcha is the boundary between those states: `buyer_update_suppressed` means the seller asset and order handoff were still modeled successfully; it does not mean the buyer email was sent. The focused test makes that distinction executable.

## Runnable path

The domain input is an `OrderHandoff` containing a `SellerAsset` and a `BuyerUpdate`. For a suppressed address, the expected result is `buyer_update_suppressed` and no send call. For a clear address, the expected result is `buyer_update_sent` with the returned `message_id`.

Set the key and run the example:

```bash
export INFRAI_API_KEY=your-key
export DEMO_RECIPIENT=recipient@example.com
python3 scripts/demo.py
```

The demo requires `DEMO_RECIPIENT` so the recipient is explicit and can be safely changed for each run.

The demo uses `GET /v1/email/suppression/check/{email}` and, when the address is clear, `POST /v1/email/send` with `to`, `subject`, and `body`. The sender uses the default account sender, while the caller supplies an `Idempotency-Key` on requests that change delivery state.

Run the deterministic business test locally with:

```bash
python3 -m pytest -q
```

## Files worth copying

`src/marketplace_mail.py` contains the typed domain models, envelope parsing, retry handling, and the decision function. `scripts/demo.py` is the shortest path to a real handoff. `tests/test_marketplace_mail.py` replaces the network client with a small fake and checks the two observable outcomes.

## License

MIT

## Wiring it up for real: Marketplace Order Handoff Bounce Python

Quick start is above. For a real deployment you'll also need: The details below apply to Marketplace Order Handoff Bounce Python.

**Account & key**

**Marketplace Order Handoff Bounce Python:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

**Marketplace Order Handoff Bounce Python: Email deliverability (required for real sending)**
- **Marketplace Order Handoff Bounce Python:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Marketplace Order Handoff Bounce Python:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Marketplace Order Handoff Bounce Python:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.
