import sys, itertools

TRAIN_CELLS = [(100,"bidir"),(100,"dl"),(80,"bidir"),(80,"dl"),(150,"bidir"),(150,"dl"),(200,"bidir"),(200,"dl"),(300,"bidir"),(300,"dl")]
TEST_CELLS  = [(100,"bidir"),(100,"dl"),(300,"bidir"),(300,"dl"),(120,"bidir"),(120,"dl"),(250,"bidir"),(250,"dl")]

def map_seed(seed):
    if 4000 <= seed <= 4023:
        i = seed - 4000
        return "train", i % 10, i % 6, TRAIN_CELLS[i % 10]
    elif 5000 <= seed <= 5023:
        j = seed - 5000
        return "test", j % 8, j % 6, TEST_CELLS[j % 8]
    else:
        return "smoke", 0, 0, TRAIN_CELLS[0]

if len(sys.argv) >= 2 and sys.argv[1] == "--plan":
    s0, s1 = int(sys.argv[2]), int(sys.argv[3])
    seeds = list(range(s0, s1 + 1))
    mode, _, _, _ = map_seed(s0)
    cells = TRAIN_CELLS if mode == "train" else TEST_CELLS
    nc = len(cells)
    tab = [[0] * 6 for _ in range(nc)]
    for s in seeds:
        _, c, p, _ = map_seed(s)
        tab[c][p] += 1
    print(f"PLAN {mode} seeds={s0}..{s1} (n={len(seeds)})")
    print("cell\tpayload\tdir\t" + "\t".join(f"p{p}" for p in range(6)) + "\ttotal")
    for c in range(nc):
        pl, dr = cells[c]
        print(f"{c}\t{pl}\t{dr}\t" + "\t".join(str(tab[c][p]) for p in range(6)) + f"\t{sum(tab[c])}")
    col_sums = [sum(tab[c][p] for c in range(nc)) for p in range(6)]
    print("total\t-\t-\t" + "\t".join(map(str, col_sums)) + f"\t{sum(col_sums)}")
    sys.exit(0)

seed = int(sys.argv[1]); perm = int(sys.argv[2])
T = [(1,"001010000000001","embb"),(2,"001010000000003","urllc"),(3,"001010000000005","mmtc")]
if perm:
    _, _, perm_idx, _ = map_seed(seed)
    idx = list(itertools.permutations(range(3)))[perm_idx]
    T = [T[i] for i in idx]
for n,(sst,imsi,prof) in enumerate(T,1): print(n,sst,imsi,prof)
