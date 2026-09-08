"""
Carve a small, clean feed pool for the playable prototype, and certify which
target words can generate honest runs against it. Emits an inline JS blob.
"""
import random

POOL_SIZE = 4000
SRC = "common_feed_words.txt"          # top-20k common-and-real words
OUT = "pool_inline.js"

# tiny content filter so nothing awkward turns up in Kelly's test
BLOCK = {
    "vagina","penis","semen","sperm","nipple","nipples","damn","hell","bitch",
    "boobs","booby","boobies","crotch","uterus","rectum","feces","urine",
    "cocks","cocke","dicks","dyke","dykes","queers","whore","whores","tits",
}

def load(path):
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            w = line.strip().lower()
            if w and w.isalpha() and w not in BLOCK:
                out.append(w)
    return out

def build_index(pool):
    idx = {c: [] for c in "abcdefghijklmnopqrstuvwxyz"}
    for w in pool:
        for c in set(w):
            idx[c].append(w)
    return idx

def universals(words):
    return set.intersection(*(set(w) for w in words))

def can_build(L, target_letters, idx, rng, run=5, tries=400):
    """Can we make a run of `run` words whose only universal is L (or, failing
    that, universals subset of target)? Mirrors the runtime JS rule."""
    cands = idx[L]
    if len(cands) < run:
        return False
    for _ in range(tries):
        picks = rng.sample(cands, run)
        uni = universals(picks)
        if uni == {L} or uni <= target_letters:
            return True
    return False

def main():
    words = load(SRC)[:POOL_SIZE]
    idx = build_index(words)
    rng = random.Random(3)

    candidates = ["planet","garden","castle","market","pencil","orange",
                  "winter","master","danger","pocket","bridge","silver",
                  "wonder","candle","forest","hunter","jacket","temple"]
    clean = []
    for t in candidates:
        tl = set(t)
        if all(can_build(L, tl, idx, rng) for L in tl):
            clean.append(t)
        else:
            fails = [L.upper() for L in sorted(tl) if not can_build(L, tl, idx, rng)]
            print(f"  drop {t.upper():<8} (can't build {fails})")

    print(f"pool: {len(words)} words | clean targets ({len(clean)}): "
          f"{', '.join(t.upper() for t in clean)}")

    with open(OUT, "w", encoding="utf-8") as f:
        f.write("const POOL = " + str(words).replace("'", '"') + ";\n")
        f.write("const TARGETS = " + str(clean).replace("'", '"') + ";\n")
    print(f"wrote {OUT}")

if __name__ == "__main__":
    main()
