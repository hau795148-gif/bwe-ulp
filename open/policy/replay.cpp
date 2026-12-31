#include <algorithm>
#include <cstdint>
using namespace std;
using B=uint8_t;
extern "C" void replay(int n,int mode,int pad,int chance,int force,const B* need,const B* flags,const B* choice,const B* mapK,const B* coins,const double* E,double* out){
 long long misses=0,checks=0,hist[14]={}; int best=0;
 for(int i=0;i<40;i++){
  int m=0,gap=0,last=13,run=0; bool prev=false;
  for(int t=0;t<n;t++){
   int s=min(8,(m+127)/128);
   int k=mode==0?choice[t*9+s]:mode==1?last:choice[t];
   if(mode!=0 && mode!=3) k=min(13,k+pad+s);
   if(m>=1024 && mode!=3)k=13;
   k=mapK[k];
   bool probe=mode!=3 && (t<32 || coins[t*40+i]<chance || (force && gap>=force));
   if(probe){
    bool hit=flags[t*14+k];
    m=hit?max(m+128,prev&&t>=32?1024:0):max(0,m-1);
    prev=hit; gap=0; checks++;
   }else{gap++; hist[k]++;}
   if(probe || k==13)last=need[t];
   if(!probe && need[t]>k){misses++;best=max(best,++run);}else run=0;
  }
 }
 double N=40.*n,energy=checks*E[15];
 for(int i=0;i<14;i++)energy+=hist[i]*(E[i]+(mode==3?0:E[14]));
 out[0]=energy/N;out[1]=100.*misses/N;out[2]=best;out[3]=checks/N;
}
extern "C" void react(const B* coins,int chance,int force,int arm,double* out){
 long long misses=0,checks=0,full=0;int best=0;
 for(int i=0;i<512;i++){
  int m=0,gap=0,run=0;bool prev=false;
  for(int t=0;t<48000;t++){
   bool e=m<1024 && (arm==0 || (arm==1&&gap<31) || (arm==2&&(!force||gap<force)) || (arm==3&&m<512));
   bool p=t<32||coins[i*48000+t]<chance||(force&&gap>=force);
   if(p){m=e?max(m+128,prev&&t>=32?1024:0):max(0,m-1);prev=e;checks++;gap=0;}
   else{gap++;full+=m>=1024;}
   if(e&&!p){misses++;best=max(best,++run);}else run=0;
  }
 }
 double N=512.*48000;out[0]=full/N;out[1]=100.*misses/N;out[2]=best;out[3]=checks/N;
}
