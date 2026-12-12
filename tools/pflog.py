#!/usr/bin/env python3
"""pflog.py -- tulis dan verifikasi log forward-test Peek Future (JSON Lines, hash berantai).

  python tools/pflog.py verify examples/forward_log.sample.jsonl

Hanya pustaka standar Python.
"""
import hashlib, json, sys

GENESIS = "0" * 64
TYPES = {"run": "pf.run.v1", "reveal": "pf.reveal.v1", "trade": "pf.trade.v1"}
EXIT_REASONS = {"TAKE_PROFIT", "STOP_B", "REM", "SCHEDULE"}


def canon(obj):
    """JSON kanonik: kunci urut, tanpa spasi, UTF-8. Dasar semua hash."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def record_hash(rec):
    body = {k: v for k, v in rec.items() if k != "hash"}
    return sha(canon(body))


def commit_of(salt, payload):
    return sha(salt + canon(payload))


def append(records, rec):
    """Tambah satu record: isi seq, prev_hash, hash."""
    rec = dict(rec)
    rec["seq"] = len(records) + 1
    rec["prev_hash"] = records[-1]["hash"] if records else GENESIS
    rec["hash"] = record_hash(rec)
    records.append(rec)
    return rec


def verify(path):
    recs = [json.loads(line) for line in open(path, encoding="utf-8") if line.strip()]
    err, prev, runs = [], GENESIS, {}
    for i, r in enumerate(recs, 1):
        where = "baris %d" % i
        if r.get("seq") != i:
            err.append("%s: seq %s, seharusnya %d" % (where, r.get("seq"), i))
        if r.get("schema") != TYPES.get(r.get("type")):
            err.append("%s: schema/type tidak cocok" % where)
        if r.get("prev_hash") != prev:
            err.append("%s: prev_hash putus" % where)
        if r.get("hash") != record_hash(r):
            err.append("%s: hash tidak cocok (isi berubah?)" % where)
        prev = r.get("hash")
        if r["type"] == "run":
            runs[r["seq"]] = r
        elif r["type"] == "reveal":
            run = runs.get(r["run_seq"])
            if run is None:
                err.append("%s: run_seq %s belum ada" % (where, r["run_seq"]))
            elif commit_of(r["salt"], r["detail"]) != run["commit"]:
                err.append("%s: reveal tidak cocok dengan commit run seq %s" % (where, r["run_seq"]))
            elif r["detail"]["run_date"] != run["run_date"]:
                err.append("%s: tanggal reveal beda dengan run" % where)
        elif r["type"] == "trade":
            if r["exit_reason"] not in EXIT_REASONS:
                err.append("%s: exit_reason tidak dikenal" % where)
            if r["exit_date"] < r["entry_date"]:
                err.append("%s: exit_date sebelum entry_date" % where)
            if not r["entry_price"] > 0 or not r["exit_price"] > 0:
                err.append("%s: harga harus positif" % where)
    n = {t: sum(1 for r in recs if r["type"] == t) for t in TYPES}
    print("%s: %d record (run %d, reveal %d, trade %d)" % (path, len(recs), n["run"], n["reveal"], n["trade"]))
    print("VALID" if not err else "TIDAK VALID:\n  " + "\n  ".join(err))
    return not err


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "verify":
        sys.exit(0 if verify(sys.argv[2]) else 1)
    print(__doc__)
