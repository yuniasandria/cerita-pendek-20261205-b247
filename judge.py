#!/usr/bin/env python3
"""Blind pairwise judge for batch 247 (scratch only, never shipped).
Calls hcnsec glm-5.3-flash, non-streaming, temp 0, max_tokens 12000.
Usage: python3 judge.py <mode> [args...]
  modes:
    pair <idA> <idB> [n]   blind pairwise between two candidates, n rounds (default 1),
                          positions swapped each round; prints wins.
    vs <cand> <file> [n]   candidate vs an external text file (winner line), n rounds.
"""
import base64
import json
import re
import subprocess
import sys
import urllib.request

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response

BASE = "https://api.hcnsec.cn/v1"
CANDS = "/home/hatch/workspace/makefun/cerita-pendek-20261205-b247/candidates.md"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused, verify the endpoint")


def call_judge(prompt):
    """Direct call through the same hcnsec credential flow as hcnsec.py,
    but with a 600s socket timeout (the helper's 120s is too short for
    long reasoning calls on two ~800-char stories). Retries up to 3x on
    transport drops (gateway is known to drop long calls)."""
    import time
    payload = {
        "model": "glm-5.3-flash",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.0,
        "max_tokens": 12000,
        "stream": False,
    }
    data = json.dumps(payload).encode()
    last_err = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(BASE + "/chat/completions", data=data, method="POST")
            req.add_header("Content-Type", "application/json")
            add_surrogate_to_request(req, "custom.hcnsec", allowed_hosts=["api.hcnsec.cn"])
            with urllib.request.build_opener(NoRedirect()).open(req, timeout=600) as resp:
                r = read_json_response(resp)
            choice = r["choices"][0]["message"]
            ans = (choice.get("content") or "").strip()
            m = re.findall(r"WINNER:\s*([AB])", ans, flags=re.I)
            winner = m[-1].upper() if m else None
            return winner, ans
        except Exception as e:
            last_err = e
            time.sleep(15)
    raise last_err


def load_candidates():
    text = open(CANDS, encoding="utf-8").read()
    parts = re.split(r"\n## (C\d+) — .*\n", text)
    out = {}
    for i in range(1, len(parts), 2):
        out[parts[i]] = parts[i + 1].strip()
    return out


CRITERIA = (
    "Nilai dua teks berikut sebagai CERITA PENDEK untuk kompetisi \"cerita pendek terbaik "
    "untuk animasi AI\". Kriteria, dari yang paling penting: (1) cerita pendek yang LENGKAP "
    "(ada tokoh, peristiwa, dan belokan/akhir yang mendarat — sinopsis, fragmen, atau esai kalah "
    "dari cerita sungguhan); (2) orisinalitas (premis, citra, atau belokan yang terasa baru, "
    "bukan template yang sudah sering didengar); (3) dampak emosional yang didapat lewat apa "
    "yang terjadi dan ditunjukkan, bukan lewat pengumuman perasaan; (4) adegan konkret yang "
    "jelas dan bisa digambar shot demi shot (tempat spesifik, benda terlihat, aksi fisik); "
    "(5) tokoh yang terasa hidup (berbeda satu sama lain, menginginkan sesuatu, terungkap lewat "
    "tindakannya). Jangan mempertimbangkan panjang teks sebagai keunggulan dengan sendirinya — "
    "yang dinilai adalah kualitas cerita menurut lima kriteria di atas. Pilih SATU pemenang. "
    "Tulis 2-3 kalimat alasan singkat, lalu baris terakhir HARUS persis: WINNER: A atau WINNER: B"
)


def run_pair(text_a, text_b, rounds, tag):
    wins_a = wins_b = 0
    log = []
    for k in range(rounds):
        if k % 2 == 0:
            first, second = text_a, text_b
            first_id, second_id = "A", "B"
        else:
            first, second = text_b, text_a
            first_id, second_id = "B", "A"
        prompt = (
            f"{CRITERIA}\n\nTEKS A:\n{first}\n\nTEKS B:\n{second}\n"
        )
        winner, ans = call_judge(prompt)
        if winner is None:
            log.append(f"  {tag} round {k+1}: NO PARSE :: {ans[-300:]}")
            continue
        presented_winner = first_id if winner == "A" else second_id
        if presented_winner == "A":
            wins_a += 1
        else:
            wins_b += 1
        log.append(f"  {tag} round {k+1} (A={first_id} first): winner {presented_winner} :: {ans.splitlines()[-2][:160] if len(ans.splitlines())>1 else ans[:160]}")
        with open("judge-results.txt", "a", encoding="utf-8") as f:
            f.write(f"=== {tag} round {k+1} (presented A={first_id}) winner={presented_winner} ===\n{ans}\n\n")
    return wins_a, wins_b, log


if __name__ == "__main__":
    mode = sys.argv[1]
    cands = load_candidates()
    if mode == "pair":
        a, b = sys.argv[2], sys.argv[3]
        n = int(sys.argv[4]) if len(sys.argv) > 4 else 1
        wa, wb, log = run_pair(cands[a], cands[b], n, f"{a} vs {b}")
        print(f"{a} vs {b}: {a}={wa} {b}={wb}")
        print("\n".join(log))
    elif mode == "vs":
        cand = sys.argv[2]
        ext = open(sys.argv[3], encoding="utf-8").read().strip()
        n = int(sys.argv[4]) if len(sys.argv) > 4 else 5
        wa, wb, log = run_pair(cands[cand], ext, n, f"{cand} vs EXT")
        print(f"{cand} vs EXT: {cand}={wa} EXT={wb}")
        print("\n".join(log))
    elif mode == "vsr":
        # candidate presented SECOND (external first) — position alternation
        cand = sys.argv[2]
        ext = open(sys.argv[3], encoding="utf-8").read().strip()
        n = int(sys.argv[4]) if len(sys.argv) > 4 else 1
        wa, wb, log = run_pair(ext, cands[cand], n, f"EXT vs {cand}")
        print(f"EXT vs {cand}: EXT={wa} {cand}={wb}")
        print("\n".join(log))
    else:
        print("unknown mode")
