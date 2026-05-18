import hashlib, json
from datetime import datetime

class Blockchain:
    def __init__(self):
        self.chain = []
        self._add("Genesis Block", "0")

    def _add(self, data, prev):
        idx = len(self.chain) + 1
        ts  = str(datetime.utcnow())
        p   = self._pow(idx, ts, data, prev)
        block = {"index": idx, "ts": ts, "data": data, "prev": prev,
                 "hash": self._hash(idx, ts, data, prev, p), "proof": p}
        self.chain.append(block)
        return block

    def _pow(self, idx, ts, data, prev):
        p = 0
        while True:
            if hashlib.sha256(f"{idx}{ts}{data}{prev}{p}".encode()).hexdigest()[:2] == "00":
                return p
            p += 1

    def _hash(self, idx, ts, data, prev, proof):
        return hashlib.sha256(
            f"{idx}{ts}{json.dumps(data, sort_keys=True)}{prev}{proof}".encode()
        ).hexdigest()

    def record(self, student, exam, score, total):
        prev = self.chain[-1]
        data = {"student": student, "exam": exam, "score": score, "total": total,
                "pct": round(score/total*100, 2) if total else 0}
        return self._add(data, prev["hash"])["hash"]

    def is_valid(self):
        for i in range(1, len(self.chain)):
            if self.chain[i]["prev"] != self.chain[i-1]["hash"]:
                return False
        return True

ledger = Blockchain()
