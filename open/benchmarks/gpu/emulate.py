from pathlib import Path
for r in (16000,48000):
 s=Path(f'kernel{r}.cu').read_text().replace('#include <cuda_runtime.h>','''#include <algorithm>
#include <cstring>
#include <cstdlib>
using namespace std;
#define __device__
#define __shared__ static
#define __global__
#define __constant__
#define __syncthreads()
struct dim {int x;};
dim threadIdx={0},blockDim={1},blockIdx={0};
unsigned __brev(unsigned x){unsigned y=0;for(int i=0;i<32;i++){y=2*y+(x&1);x>>=1;}return y;}
''').replace('asm("trap;");','abort();')
 s=s[:s.index('#define CK')]+s[s.index('extern "C" int init'):s.index(' CK(cudaMemcpyToSymbol')]+'''
 memcpy(ops,d,sizeof(d));memcpy(rom,weights,bytes);alignedW=count;return 1;}
 extern "C" int resize(int n){free(state);state=(State*)calloc(n,sizeof(State));return 0;}
 extern "C" int run(int n,int f,int flush,short *in,short *out){step(state,in,out,f,flush);return 0;}
 '''
 Path(f'cpu{r}.cpp').write_text(s)
