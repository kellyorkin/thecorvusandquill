"""
Marquee -- generator run on COMMON words.
=========================================
The 370k dictionary works but serves unreadable junk (AMPULLA, JABIRU...).
This run swaps the feed pool for words that are BOTH:
  * common  -- near the top of a real frequency list (Norvig/Google corpus), and
  * real    -- present in the full dictionary (strips web junk like "https").
Then it points the exact same window generator at that pool, so we can see
whether honest windows survive when the words have to be recognizable.

Note: this reuses the STRICT generator (exactly one universal + a forced
N-1 decoy). That's the HARDER problem -- the real design (single-word memory
feed, decoys arise naturally) is looser, so anything that passes here passes
there too.

Run:  python marquee_generator_common.py
"""

import random
import time
import marquee_generator as mg   # reuse load/index/window logic

COUNT_PATH = (r"C:\Users\kelly\AppData\Local\Temp\claude\C--Users-kelly"
              r"\1df65d69-fb14-4474-9a1c-a91408b1b2fd\scratchpad\count_1w.txt")
DICT_PATH = (r"C:\Users\kelly\AppData\Local\Temp\claude\C--Users-kelly"
             r"\1df65d69-fb14-4474-9a1c-a91408b1b2fd\scratchpad\enable1.txt")
# ENABLE = Scrabble-valid list: NO proper nouns, only playable words
OUT_PATH = "common_feed_words.txt"    # the common pool we build (saved for reuse)
TOP_K = 20000                         # keep the K most common 5-7 letter real words


def build_common_pool():
    # validity set: every real word 5-7 letters
    real = set(mg.load_pool(DICT_PATH))
    pool = []
    with open(COUNT_PATH, encoding="utf-8") as f:
        for line in f:                       # file is sorted most-common first
            word = line.split("\t")[0].strip().lower()
            if (word.isalpha()
                    and mg.MIN_LEN <= len(word) <= mg.MAX_LEN
                    and word in real):
                pool.append(word)
                if len(pool) >= TOP_K:
                    break
    return pool


def main():
    t0 = time.time()
    pool = build_common_pool()
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(pool))
    print(f"common feed pool: {len(pool):,} words "
          f"(most-common {mg.MIN_LEN}-{mg.MAX_LEN} letter real words) "
          f"in {time.time()-t0:.1f}s")

    rng = random.Random(11)
    sample = rng.sample(pool, 30)
    print("\nsample of the pool (eyeball the readability):")
    print("   " + "  ".join(w.upper() for w in sample))

    idx = mg.build_index(pool)

    # show two targets in full so we can read the actual windows
    for demo in ["planet", "silver"]:
        mg.run_target(demo, idx, rng, verbose=True)

    # aggregate feasibility on the common pool
    targets = ["planet", "garden", "market", "silver", "castle", "dolphin",
               "jungle", "picture", "monster", "thunder", "orchid", "velvet",
               "tangle", "brazen", "wisdom", "flinch", "quartz", "hunger"]
    print("\n\n" + "=" * 60)
    print("AGGREGATE FEASIBILITY -- COMMON WORD POOL")
    print("=" * 60)
    total_needed = total_made = 0
    total_attempts = total_collisions = 0
    t1 = time.time()
    for tw in targets:
        made, missed, stats = mg.run_target(tw, idx, rng)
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
    print(f"second-universal collisions caught: {total_collisions:,} "
          f"({100*total_collisions/max(total_attempts,1):.0f}% of samples)")
    print(f"time: {time.time()-t1:.2f}s")


if __name__ == "__main__":
    main()
