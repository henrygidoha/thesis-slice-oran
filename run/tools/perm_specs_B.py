import sys,itertools
seed=int(sys.argv[1]); perm=int(sys.argv[2])
T=[(1,"001010000000001","embb"),(2,"001010000000003","urllc"),(3,"001010000000005","mmtc")]
if perm:
    idx=list(itertools.permutations(range(3)))[(seed//6)%6]
    T=[T[i] for i in idx]
for n,(sst,imsi,prof) in enumerate(T,1): print(n,sst,imsi,prof)
