"""
Marquee -- window generator (feasibility proof)
================================================
Question this script answers: given a real English dictionary, can we
procedurally build the "windows" the game needs? A window is one screenful
(a co-visible stack) of feed words that must satisfy the Cole/Kelly engine:

  C1  Every word in the window contains the through-line letter L.
  C2  L is a real letter of the target word.
  C3  NO OTHER letter is universal (in all N words). Exactly one through-line.
  C4  There is a near-miss decoy D: a letter NOT in the target that appears
      in exactly N-1 of the N words -- the cruel trap.
  Leaks are allowed and wanted: passenger letters that ARE target letters.

C3 is the hard one, because vowels are near-universal by nature -- so the
generator has to keep catching accidental second-universals and resampling.
This script MEASURES how often that happens, so we see the real difficulty
instead of guessing at it.

Run:  python marquee_generator.py
"""

import random
import time
from collections import Counter

WORDS_PATH = "feed_words.txt"   # 370k English words, alpha only
MIN_LEN, MAX_LEN = 5, 7         # feed words must be co-visible & readable
STACK = 5                       # rows visible at once = one window
ATTEMPTS = 600                  # resample budget per window before giving up

ALPHABET = set("abcdefghijklmnopqrstuvwxyz")


def load_pool(path):
    """Read the dictionary, keep only clean words in our length band."""
    pool = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            w = line.strip().lower()
            if w.isalpha() and MIN_LEN <= len(w) <= MAX_LEN:
                pool.append(w)
    return pool


def build_index(pool):
    """letter -> list of words that contain it (so we can pull by letter fast)."""
    idx = {c: [] for c in ALPHABET}
    for w in pool:
        for c in set(w):
            idx[c].append(w)
    return idx


def universals(words):
    """The set of letters present in EVERY word (the intersection)."""
    return set.intersection(*(set(w) for w in words))


# ---- the core: build ONE valid window with through-line L -------------------

def build_window(L, target_letters, idx, rng, stats):
    """
    Return (picks, decoy) for a window whose only universal letter is L and
    which carries a genuine N-1 near-miss decoy. Returns (None, None) on fail.
    'stats' collects how hard this was (second-universal collisions, attempts).
    """
    # Decoy must be a letter NOT in the target (so tapping it = a real strike).
    decoy_candidates = list(ALPHABET - target_letters - {L})
    rng.shuffle(decoy_candidates)

    for D in decoy_candidates:
        with_LD   = [w for w in idx[L] if D in w]      # contain L and D
        with_L_no = [w for w in idx[L] if D not in w]  # contain L, not D
        if len(with_LD) < STACK - 1 or not with_L_no:
            continue  # not enough raw material for this decoy; try another D

        for _ in range(ATTEMPTS):
            stats["attempts"] += 1
            picks = rng.sample(with_LD, STACK - 1) + [rng.choice(with_L_no)]
            if len(set(picks)) != STACK:
                continue  # dup word slipped in

            uni = universals(picks)
            if uni != {L}:
                # a SECOND letter was universal (usually a vowel) -> the trap
                stats["second_universal"] += 1
                continue

            # confirm the decoy really lands in exactly N-1 words
            if sum(1 for w in picks if D in w) == STACK - 1:
                rng.shuffle(picks)
                return picks, D

    return None, None


def leaked_targets(picks, target_letters, L):
    """Target letters riding along as passengers (the deduction bonus)."""
    present = set().union(*(set(w) for w in picks))
    return sorted((present & target_letters) - {L})


# ---- run a whole target word ------------------------------------------------

def run_target(target, idx, rng, verbose=False):
    target_letters = set(target)
    stats = {"attempts": 0, "second_universal": 0}
    made, missed = [], []

    for L in sorted(target_letters):
        picks, D = build_window(L, target_letters, idx, rng, stats)
        if picks:
            made.append((L, D, picks))
        else:
            missed.append(L)

    if verbose:
        print(f"\n=== TARGET: {target.upper()}  "
              f"(letters to collect: {', '.join(sorted(target_letters)).upper()}) ===")
        for L, D, picks in made:
            leaks = leaked_targets(picks, target_letters, L)
            print(f"\n  through-line '{L.upper()}'   trap '{D.upper()}'   "
                  f"leaks: {'/'.join(x.upper() for x in leaks) or 'none'}")
            for w in picks:
                mark = "<< answer" if False else ""
                tag = []
                if D in w: tag.append(f"has trap {D.upper()}")
                print(f"      {w.upper():<9} {'  '.join(tag)}")
        if missed:
            print(f"\n  !! no clean window for: {[m.upper() for m in missed]}")

    return made, missed, stats


def main():
    t0 = time.time()
    pool = load_pool(WORDS_PATH)
    idx = build_index(pool)
    print(f"feed pool: {len(pool):,} words ({MIN_LEN}-{MAX_LEN} letters) "
          f"loaded in {time.time()-t0:.1f}s")
    print(f"window = {STACK} co-visible rows\n")

    rng = random.Random(7)  # fixed seed = reproducible run

    # a couple of targets shown in full detail...
    for demo in ["planet", "silver"]:
        run_target(demo, idx, rng, verbose=True)

    # ...then an aggregate feasibility sweep over many targets
    targets = ["planet", "garden", "market", "silver", "castle", "dolphin",
               "jungle", "picture", "monster", "thunder", "orchid", "velvet",
               "tangle", "brazen", "wisdom", "flinch", "quartz", "hunger"]
    print("\n\n" + "=" * 60)
    print("AGGREGATE FEASIBILITY SWEEP")
    print("=" * 60)
    total_needed = total_made = 0
    total_attempts = total_collisions = 0
    t1 = time.time()
    for tw in targets:
        made, missed, stats = run_target(tw, idx, rng)
        need = len(set(tw))
        total_needed += need
        total_made += len(made)
        total_attempts += stats["attempts"]
        total_collisions += stats["second_universal"]
        flag = "" if not missed else f"  MISSED {[m.upper() for m in missed]}"
        print(f"  {tw.upper():<9} {len(made)}/{need} through-lines built{flag}")

    print("-" * 60)
    print(f"through-lines built : {total_made}/{total_needed} "
          f"({100*total_made/total_needed:.0f}%)")
    print(f"second-universal collisions caught & rejected: {total_collisions:,}")
    print(f"  (that's the vowel-trap the spec predicted -- "
          f"{100*total_collisions/max(total_attempts,1):.0f}% of all samples)")
    print(f"generation time for {len(targets)} full targets: "
          f"{time.time()-t1:.2f}s")


if __name__ == "__main__":
    main()
