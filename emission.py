#!/usr/bin/env python3
"""Blood Emission — the independent cross-check.

An independent Python implementation of the Emission renders.
It runs the Blood binary on the recorded tx responses and
compares line for line, then performs the live reads: the
court's Hook-firing transactions and the transactions their
Hooks emitted, fetched fresh from https://xahau-test.net/,
rendered by both implementations. The real emission corpus
stands on the ledger: Transfusion's split (two emitted
Payments) and the cookbook tithe (one emitted Payment).

Usage: python3 emission.py check
Every case prints AGREE or DISAGREE; the run exits 0 only when
every case agrees.
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BIN = os.path.join(HERE, "blood_emission")
FIX = os.path.join(HERE, "fixtures")
NODE = "https://xahau-test.net/"
results = []


def report(case, ok, detail=""):
    results.append(ok)
    print(f"{'AGREE' if ok else 'DISAGREE'} {case} {detail}".rstrip())


def shape(tx):
    if not tx.get("EmitDetails"):
        return "not_emitted"
    if tx.get("TxnSignature"):
        return "signature_present"
    return ""


def emission_line(parent, index, tx):
    d = tx["EmitDetails"]
    return (
        f"EMISSION parent={parent} index={index} "
        f"type={tx.get('TransactionType', 'none')} "
        f"account={tx.get('Account', 'none')} "
        f"destination={tx.get('Destination', 'none')} "
        f"amount_drops={tx.get('Amount', 'none')} "
        f"fee_drops={tx.get('Fee', 'none')} "
        f"emit_hook={d.get('EmitHookHash', 'none')} "
        f"emit_nonce={d.get('EmitNonce', 'none')} "
        f"emit_generation={d.get('EmitGeneration', 0)} "
        f"emit_burden={d.get('EmitBurden', 'none')} "
        f"emit_parent={d.get('EmitParentTxnID', 'none')} "
        f"signature=absent")


def witness(r):
    return (f"WITNESS node={NODE} ledger_index={r.get('ledger_index', 0)} "
            f"validated={str(r.get('validated', False)).lower()}")


def render_meta(doc):
    r = doc["result"]
    if r.get("error"):
        return f"EMISSION_ERROR error={r['error']}\n", 1
    parent = r.get("hash", "none")
    lines = []
    count = 0
    nodes = (r.get("meta") or {}).get("AffectedNodes") or []
    for i, n in enumerate(nodes):
        body = n.get("CreatedNode") or n.get("DeletedNode") or n.get("ModifiedNode")
        if not body or body.get("LedgerEntryType") != "EmittedTxn":
            continue
        fields = body.get("NewFields") or body.get("FinalFields") or {}
        tx = fields.get("EmittedTxn")
        if tx is None:
            continue
        s = shape(tx)
        if s:
            return f"EMISSION_ERROR error={s}\n", 1
        lines.append(emission_line(parent, i, tx))
        count += 1
    lines.append(f"EMISSION_TOTAL parent={parent} emissions={count}")
    lines.append(witness(r))
    return "\n".join(lines) + "\n", 0


def render_tx(doc):
    r = doc["result"]
    if r.get("error"):
        return f"EMISSION_ERROR error={r['error']}\n", 1
    s = shape(r)
    if s:
        return f"EMISSION_ERROR error={s}\n", 1
    parent = r.get("hash", "none")
    lines = [emission_line(parent, 0, r),
             f"EMISSION_TOTAL parent={parent} emissions=1",
             witness(r)]
    return "\n".join(lines) + "\n", 0


def run_blood(mode, path):
    p = subprocess.run([BIN, mode, path], capture_output=True, text=True)
    return p.stdout, p.returncode


def rpc(method, params):
    body = json.dumps({"method": method, "params": [params]})
    p = subprocess.run(
        ["curl", "-s", "-A",
         "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36",
         "-H", "Content-Type: application/json", "-d", body, NODE],
        capture_output=True, text=True, timeout=60)
    return p.stdout


def check_case(case, mode, path):
    out, code = run_blood(mode, path)
    doc = json.load(open(path))
    want, wcode = (render_meta(doc) if mode == "meta"
                   else render_tx(doc))
    report(case, out == want and code == wcode,
           "" if out == want else f"\n  blood: {out!r}\n  py:    {want!r}")


def main():
    meta_cases = ["transfusion-fire", "cookbook7-tithe-fire",
                  "s4-fire-ok", "s4-fire-reject",
                  "ribcage-killswitch-fire"]
    for name in meta_cases:
        check_case(f"fixture-meta-{name}", "meta",
                   os.path.join(FIX, f"tx-{name}.json"))
    tx_cases = ["emitted-transfusion-1", "emitted-transfusion-2",
                "emitted-cookbook7"]
    for name in tx_cases:
        check_case(f"fixture-tx-{name}", "tx",
                   os.path.join(FIX, f"tx-{name}.json"))
    check_case("fixture-tx-not-emitted", "tx",
               os.path.join(FIX, "tx-s4-fire-ok.json"))
    check_case("fixture-tx-signed-sethook", "tx",
               os.path.join(FIX, "tx-s4-install.json"))

    # A signed transaction dressed with EmitDetails must refuse.
    doc = json.load(open(os.path.join(FIX, "tx-s4-fire-ok.json")))
    doc["result"]["EmitDetails"] = {
        "EmitBurden": "1", "EmitGeneration": 1,
        "EmitHookHash": "AB" * 32, "EmitNonce": "CD" * 32,
        "EmitParentTxnID": "EF" * 32}
    dressed = "/tmp/emission-dressed.json"
    json.dump(doc, open(dressed, "w"))
    out, code = run_blood("tx", dressed)
    want, wcode = render_tx(doc)
    report("refusal-signature-present",
           out == want == "EMISSION_ERROR error=signature_present\n"
           and code == wcode == 1)
    os.unlink(dressed)

    bad = "/tmp/emission-bad.json"
    open(bad, "w").write("{nope")
    out, code = run_blood("meta", bad)
    report("refusal-bad-json",
           code == 1 and out == "EMISSION_ERROR error=bad_response\n")
    os.unlink(bad)
    p = subprocess.run([BIN], capture_output=True, text=True)
    report("refusal-usage",
           p.returncode == 2 and p.stdout == "EMISSION_ERROR usage\n")
    big = "/tmp/emission-big.json"
    open(big, "w").write(" " * 1_048_577)
    out, code = run_blood("meta", big)
    report("refusal-too-large",
           code == 2 and out == "EMISSION_ERROR error=too_large\n")
    os.unlink(big)

    # Live reads.
    live = {
        "transfusion-fire": "7CD1449DD086A0AB2313806B055E94EAA9713FC643D64FECACCF27FA5A2DAED3",
        "cookbook7-tithe-fire": "AC0E7E9BA6A4F73C79693DBB8DF676F8BDD08B3B9FBCE0E961D89EB2CD6F3AB9",
        "s4-fire-ok": "1B1B1EDC51ACE4CD26E2617F573F7CBEEEF86CA957190ED6B9B024713B72916E",
    }
    for name, h in live.items():
        raw = rpc("tx", {"transaction": h, "binary": False})
        tmp = f"/tmp/emission-live-{name}.json"
        open(tmp, "w").write(raw)
        check_case(f"live-meta-{name}", "meta", tmp)
        os.unlink(tmp)
    raw = rpc("tx", {"transaction": "D5506DCC9BF6174AC269EE22CB7B1A22B803AFC5E1D221F66D61CF1D1995F1FB",
                     "binary": False})
    tmp = "/tmp/emission-live-emitted.json"
    open(tmp, "w").write(raw)
    check_case("live-tx-emitted-transfusion-1", "tx", tmp)
    os.unlink(tmp)

    print(f"emission cross-check: {sum(results)}/{len(results)} AGREE")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
