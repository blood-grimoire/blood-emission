# Blood Emission — the spell

**Status:** Cast

## Purpose

The spell inspects the transactions a Hook emitted and returns their facts in a stable shape. It decodes emitted transactions from transaction metadata: the `EmittedTxn` ledger entry type and the `EmitDetails` field family, in the shapes the Xahau profile's definitions name. The court's Hooks did emit: Transfusion's split produced two emitted Payments, and the cookbook's tithe chapter produced one. Those real emissions — recorded from the ledger and re-read live by the cross-check — are this spell's evidence corpus. The accept/rollback Hooks (S3, S4, Ribcage) emitted nothing, and their zero-emission renders stand in the evidence too: a spell that can only say "emitted" proves nothing.

## The law of this spell

Emission never signs. Emission never submits. The spell holds no keys and makes no network request: its input is a recorded `tx` response held in a file, and the independent cross-check performs the live reads.

## Stance

- **Stance:** Open — Local.
- **Declared capabilities:** this spell's own Fs read of the one named input file and Stdio. The package carries no dependencies.
- **Enforced restriction:** the input file is refused above 1,048,576 bytes before decoding; malformed JSON earns `bad_response` and no partial render; the emission shape judgement (below) runs on every emitted transaction before it renders.
- **Stated plainly:** the spell reads only the file named in its argument. That is a discipline of this spell's code, stated in the open.

## The shape discipline (SH-16, applied)

An emitted transaction carries no signature, and this spell's decoder path never demands one — and never accepts one either. The D.2 SH-16 record states the shape exactly: the pinned Xahau definitions flag the `EmittedTxn` field itself `isSigningField=true`, and the exclusion of emitted transactions from signing lives at the prepare/decode layer — a prepared transaction may not carry an `EmittedTxn` field at all, and the signature carriers stand non-signing in the profile table. From the read side, Emission honors the same shape: a transaction renders as an emission **only** when it carries an `EmitDetails` object and no `TxnSignature`. A signed transaction presented as an emission earns `EMISSION_ERROR error=signature_present`; a transaction with no `EmitDetails` earns `error=not_emitted`.

## Scope (Q5, stated)

Q5 — the pseudo-transaction decode scope — stands **OPEN for SOL**. This spell's decode scope is the EmittedTxn/metadata path only, as scoped in the Batch D.3 brief. It claims **no** full pseudo-type transaction decode: Cron, EmitFailure, Entropy, GenesisMint, and UNLReport stand outside it. Amounts render in their native drops string form; an emitted transaction carrying an issued-currency amount object earns `bad_response` rather than a partial render.

## Protocol

Usage: `blood_emission meta <tx-response.json>` (render every EmittedTxn entry in the metadata) or `blood_emission tx <tx-response.json>` (render the response's own transaction, which must be an emitted transaction).

```
EMISSION parent=<hash> index=<n> type=<t> account=<a> destination=<d> amount_drops=<amt> fee_drops=<f> emit_hook=<H> emit_nonce=<hex> emit_generation=<n> emit_burden=<b> emit_parent=<id> signature=absent
EMISSION_TOTAL parent=<hash> emissions=<n>
WITNESS node=https://xahau-test.net/ ledger_index=<n> validated=<b>
```

The `index` is the emission's position among the metadata's affected nodes in `meta` mode, and 0 in `tx` mode. `signature=absent` is not decoration: it records that the shape judgement verified the absence on this render. Exit 0 on a rendered result; `EMISSION_ERROR` exits 1 (node error word verbatim, `bad_response`, `not_emitted`, `signature_present`) or 2 (`too_large`, `usage`).

## Limits

One file per run, bounded at 1,048,576 bytes. No network requests by the spell itself.

## Proof tier

**Fixture tier for the Blood side; live reads by the independent cross-check.** The Xahau node speaks HTTPS only and the house prohibits https in Blood spells, so the Blood side renders recorded responses; `emission.py` re-reads the firing and emitted transactions live and compares. Receipts: `blood check` ok, `blood lint` 0 findings, `blood test` 3/3; `emission.py check` AGREE on all 18 cases — 5 fixture metadata renders (including two zero-emission Hooks), 3 fixture emitted-transaction renders, 2 not-emitted refusals, the signature-present refusal, 3 input refusals, and 4 live reads. No constructed-emission evidence was needed: the ledger itself supplied real EmittedTxn entries, so the fallback the brief allowed (oracle-judged constructed fixtures) stands unused and this chapter says so.

## Communion battery

This spell speaks to COM-03 (destination policy), COM-06 (resource limits), COM-07 (response validation), and COM-11 (execution evidence). This chapter marks no COM gate passed. The battery stands 0/12 until a dedicated qualification run.
