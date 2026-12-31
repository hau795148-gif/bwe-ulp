/* software BH C99 V2.1 fixed LUT end-to-end golden: standalone PCM8(S16) to PCM48(S16).
 * Source ROM W8/LSQ & FIR frozen, Q23 FFT twiddle from logic and wola WOLA tables READ-ONLY.
 * Nonlinear features/head use immutable logic LUT Q30 and integer range reduction.
 * Stage SHA and independent Python integer parity REQUIRED, no logic RTL edits.
 * No logic/wola source is modified.
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <inttypes.h>
#include <limits.h>





#include "wola_ds_v1_qtables.h"
#include "cf_v5_fixed_math_variant_0.h"
#include "CF_V5_SRC6_Q15_ONLY_variant_0.h"
#include "eq_windows_q15.h"
#define NFFT 512
static _Thread_local int NFR_g=201,N8_g=8000,N48_g=48000;
#define NFR NFR_g
#define NBIN 257
static _Thread_local int cutoff;
#define N8 N8_g
#define N48 N48_g
#define Q23 INT64_C(8388608)
#define Q20 INT64_C(1048576)
#define N_C 9
#define LAY 7
#define SZ3(a,b,c) ((size_t)(a)*(size_t)(b)*(size_t)(c))
extern int v2_conv_q20(const int32_t*,const int8_t*,const int32_t*,const int32_t*,
 int32_t*,int,int,int,int,int,int,int,int,uint64_t*,int64_t*);
extern int v2_pool_257_to_32(const int32_t*,int32_t*,int);
extern int v2_temporal_prep(const int32_t*,int32_t*,int);
extern int v2_temporal_merge(const int32_t*,const int32_t*,int32_t*,int);
extern int v2_relu_q20(const int32_t*,int32_t*,size_t);
extern int v2_residual_half_q20(const int32_t*,const int32_t*,int32_t*,size_t);
/* BL software V4 wire-format C99, generated from BH V2.1 before NN region only.
 * V2.1 frontend/head/LBF/WOLA signed source SHA 9357a94ffe... frozen.
 * NN is now an logic ISA V1 32-byte descriptor+ROM driven interpreter.
 * Safe COW derivative; logic/wola/BOARD source trees unchanged.
 */
extern int bl_v4_exec_from_images(const int32_t*,int,const char*,const char*,
                                  FILE*,int32_t**);
static _Thread_local int32_t f_r[512],f_i[512];
static int32_t *alloc32(size_t n){int32_t*p=(int32_t*)calloc(n,sizeof(int32_t));if(!p){fprintf(stderr,"ALLOC32_FAIL %zu\n",n);exit(8);}return p;}
static int16_t *alloc16(size_t n){int16_t*p=(int16_t*)calloc(n,sizeof(int16_t));if(!p){fprintf(stderr,"ALLOC16_FAIL\n");exit(8);}return p;}
static int64_t floor_sh(int64_t v,int shift){
 int64_t den=INT64_C(1)<<shift;return v>=0?v/den:-(((-v)+den-1)/den);
}
static uint64_t abs64(int64_t v){return v<0?(uint64_t)(-(v+1))+1u:(uint64_t)v;}
static int64_t rne_div(int64_t v,uint64_t den){
 if(!den){fprintf(stderr,"RNE_DIVZERO\n");exit(8);}
 uint64_t mag=abs64(v),q=mag/den,r=mag%den;
 if(r>den/2 || ((den%2==0)&&(r==den/2)&&(q&1)))q++;
 return v<0?-(int64_t)q:(int64_t)q;
}
static int32_t sat24(int64_t x){return x>8388607?8388607:x<(-8388608)?-8388608:(int32_t)x;}
static int16_t sat16(int64_t x){return x>32767?32767:x<(-32768)?-32768:(int16_t)x;}
static unsigned rev9(unsigned j){unsigned r=0;for(int i=0;i<9;i++){r=(r<<1)|(j&1u);j>>=1;}return r;}
static void FFT(int inverse){
 int32_t ar[512],ai[512];
 for(int k=0;k<512;k++){unsigned j=rev9((unsigned)k);ar[j]=f_r[k];ai[j]=f_i[k];}
 for(int st=0;st<9;st++){
  int stride=1<<st,groups=512/(2*stride);
  for(int g=0;g<groups;g++)for(int j=0;j<stride;j++){
   int a=g*2*stride+j,b=a+stride,tw=j<<(8-st);
   int64_t rr=ar[a],ri=ai[a],br=ar[b],bi=ai[b];
   int64_t wr=v5_tw_re_q15[tw],wi=inverse?-v5_tw_im_q15[tw]:v5_tw_im_q15[tw];
   int64_t tr=floor_sh(br*wr-bi*wi,15),ti=floor_sh(br*wi+bi*wr,15);
   int64_t xa=rr+tr,ya=ri+ti,xb=rr-tr,yb=ri-ti;
   if(!inverse){xa=floor_sh(xa,1);ya=floor_sh(ya,1);xb=floor_sh(xb,1);yb=floor_sh(yb,1);}
   ar[a]=sat24(xa);ai[a]=sat24(ya);
   ar[b]=sat24(xb);ai[b]=sat24(yb);
  }
 }
 for(int k=0;k<512;k++){f_r[k]=ar[k];f_i[k]=ai[k];}
}
static void sha(FILE *out, const char *label, const void *bytes, size_t n) {
 (void)out; (void)label; (void)bytes; (void)n;
}
static void fillFeatures(const int32_t*lr,const int32_t*li,int32_t*out,FILE*fd){
 const int T=NFR,F=NBIN;
 int32_t*logm=alloc32((size_t)T*41),*phaseR=alloc32((size_t)T*41),*phaseI=alloc32((size_t)T*41);
 int32_t*energ=alloc32((size_t)T);
 for(int t=0;t<T;t++){
  const int32_t *rr=lr+(size_t)t*F,*ii=li+(size_t)t*F;
  uint64_t en=v5_lf_energy_q38(rr,ii)+275u;
  energ[t]=v5_cast32(v5_rne(v5_ln_u48_q20(en,38),12));
  for(int k=0;k<=40;k++){
   uint32_t mag=v5_mag_q23(rr[k],ii[k]);
   int32_t ln=v5_ln_u48_q20(mag,23);
   if(ln<(-16*V5_Q20))ln=-16*V5_Q20;
   if(ln>5*V5_Q20)ln=5*V5_Q20;
   logm[(size_t)t*41+k]=ln;
   phaseR[(size_t)t*41+k]=(rr[k]||ii[k])?v5_ratio_q20(rr[k],mag):V5_Q20;
   phaseI[(size_t)t*41+k]=(rr[k]||ii[k])?v5_ratio_q20(ii[k],mag):0;
  }
 }
 for(int t=0;t<T;t++)for(int k=0;k<F;k++){
  int id=(k<=40)?k:(1+(k-1)%40);
  int32_t z[]={logm[(size_t)t*41+id],t>=1?logm[(size_t)(t-1)*41+id]:0,
   t>=2?logm[(size_t)(t-2)*41+id]:0,
   phaseR[(size_t)t*41+id],phaseI[(size_t)t*41+id],energ[t],
   (int32_t)v5_rne((int64_t)k*V5_Q20,256),
   (int32_t)v5_rne((int64_t)(id%40)*V5_Q20,40),
   (k*48000>4000*512)?V5_Q20:0};
  for(int ch=0;ch<9;ch++)out[((size_t)t*9+ch)*F+k]=z[ch];
 }
 sha(fd,"feature9_Q20",out,SZ3(T,9,F)*sizeof(int32_t));
 free(logm);free(phaseR);free(phaseI);free(energ);
}
static int fill_pcm8_and_source(const int16_t *pcm,int32_t*up,int32_t*lr,int32_t*li,FILE*log){
 // Exactly 6 phases x 12 logic Q15. Fixed 36-sample forward source
 // alignment from prereg; EOS zero-drain, no source duplication.
 for(int t=0;t<N48;t++){
  int index=t+36,n=index/6,phase=index%6;
  int64_t acc=0;
  for(int tap=0;tap<12;tap++){
   int si=n-tap;
   int16_t x=(si>=0&&si<N8)?pcm[si]:0;
   acc+=(int64_t)x*v5_src6_coeff[phase][tap];
  }
  v5_bound48(acc);
  int16_t val=v5_sat16(v5_rne(acc,32768));
  up[t]=(int32_t)val*256;
 }
 sha(log,"up48_Q23",up,N48*sizeof(int32_t));
 for(int f=0;f<NFR;f++){
  for(int i=0;i<512;i++){
   int index=f*240-420+i;
   int32_t x=(i<480&&index>=0&&index<N48)?up[index]:0;
   f_r[i]=v5_sat24(v5_rne((int64_t)x*(int64_t)(i<480?EQ_AN_Q15[i]:0),32768));
   f_i[i]=0;
  }
  FFT(0);f_i[0]=0;f_i[256]=0;
  for(int k=0;k<257;k++){lr[(size_t)f*257+k]=f_r[k];li[(size_t)f*257+k]=f_i[k];}
 }
 sha(log,"LF_RE_Q23",lr,SZ3(NFR,1,257)*sizeof(int32_t));
 sha(log,"LF_IM_Q23",li,SZ3(NFR,1,257)*sizeof(int32_t));
 return 0;
}
static uint8_t* v5_silence(const int32_t*lr,const int32_t*li,FILE*log){
 uint8_t *flags=(uint8_t*)calloc((size_t)NFR,1);
 if(!flags){fprintf(stderr,"V5_SILENCE_ALLOC_FAIL\n");exit(63);}
 int prior=0;
 for(int t=0;t<NFR;t++){
  uint64_t en=v5_lf_energy_q38(lr+(size_t)t*257,li+(size_t)t*257);
  int now=(en<=UINT64_C(262144));
  flags[t]=(uint8_t)(now&&prior);
  prior=now;
 }
 sha(log,"V5_SILENCE_FRAME_U8",flags,(size_t)NFR);
 sha(log,"V5_SILENCE_HOP_U8",flags+1,(size_t)NFR-1);
 return flags;
}
static void synthHead(const int32_t*logits,const int32_t*lr,const int32_t*li,
                      int32_t*pr,int32_t*pi,int32_t*yr,int32_t*yi,
                      int16_t*pcm,FILE*log,const uint8_t*silence,int l4,int64_t*tail){
 for(int t=0;t<NFR;t++){
  for(int k=0;k<257;k++){
   size_t j=(size_t)t*257+k;
   if(k>cutoff){
    pr[j]=pi[j]=yr[j]=yi[j]=0;
    continue;
   }
   if(l4&&silence[t]){
    pr[j]=0;pi[j]=0;yr[j]=lr[j];yi[j]=li[j];
    if(k==0||k==256)yi[j]=0;
    continue;
   }
   int alias=(k<=40)?k:(1+(k-1)%40);
   int32_t re=lr[(size_t)t*257+alias],im=li[(size_t)t*257+alias];
   uint32_t mag=v5_mag_q23(re,im);
   int32_t sr=(re||im)?v5_ratio_q20(re,mag):V5_Q20;
   int32_t si=(re||im)?v5_ratio_q20(im,mag):0;
   int32_t q0=logits[((size_t)t*3)*257+k];
   int32_t q1=logits[((size_t)t*3+1)*257+k];
   int32_t q2=logits[((size_t)t*3+2)*257+k];
   int32_t cr=v5_cast32((int64_t)q1+sr),ci=v5_cast32((int64_t)q2+si);
   int sh=0;
   int64_t maxab=llabs((int64_t)cr)>llabs((int64_t)ci)?llabs((int64_t)cr):llabs((int64_t)ci);
   while(maxab>INT64_C(2097152)){maxab=v5_rne(maxab,2);sh++;}
   int32_t cs=v5_cast32(v5_rne(cr,INT64_C(1)<<sh));
   int32_t ds=v5_cast32(v5_rne(ci,INT64_C(1)<<sh));
   uint64_t norm_sq=(uint64_t)((int64_t)cs*cs+(int64_t)ds*ds);
   uint32_t norm=v5_isqrt48(norm_sq);
   uint32_t floor=sh?1u:11u;
   if(norm<floor)norm=floor;
   int32_t ur=v5_ratio_q20(cs,norm);
   int32_t ui=v5_ratio_q20(ds,norm);
   int32_t gain=v5_exp_gain_q12_from_tanh(v5_tanh_eval_q15(q0));
   int32_t a=v5_pred_component_q23(mag,ur,gain);
   int32_t b=v5_pred_component_q23(mag,ui,gain);
   if(k==0||k==256)b=0;
   pr[j]=a;pi[j]=b;
   uint16_t alpha=wola_DS_ALPHA_Q15[k];
   yr[j]=v5_lbf_q23(lr[j],a,alpha);
   yi[j]=v5_lbf_q23(li[j],b,alpha);
   if(k==0||k==256)yi[j]=0;
  }
  for(int k=0;k<257;k++){f_r[k]=yr[(size_t)t*257+k];f_i[k]=yi[(size_t)t*257+k];}
  for(int k=257;k<512;k++){int j=512-k;f_r[k]=f_r[j];f_i[k]=-f_i[j];}
  FFT(1);
  for(int i=0;i<240;i++){
   int64_t h=(int64_t)f_r[i+180]*EQ_SY_Q15[i+180];
   int64_t mixed=h+((i<60)?tail[i]:0);
   pcm[i]=v5_wola_s16(mixed,EQ_DEN_Q30[i]);
   if(i<60)tail[i]=(int64_t)f_r[i+420]*EQ_SY_Q15[i+420];
  }
 }
 sha(log,"PRED_RE_Q23",pr,SZ3(NFR,1,257)*sizeof(int32_t));
 sha(log,"PRED_IM_Q23",pi,SZ3(NFR,1,257)*sizeof(int32_t));
 sha(log,"LBF_RE_Q23",yr,SZ3(NFR,1,257)*sizeof(int32_t));
 sha(log,"LBF_IM_Q23",yi,SZ3(NFR,1,257)*sizeof(int32_t));
 sha(log,"PCM48_S16",pcm,N48*sizeof(int16_t));
}

#define STREAM_HOP 240
#define STREAM_HISTORY 180
#define STREAM_TAIL 60
#define STREAM_WINDOW 480
#define STREAM_RATIO 6
#define STREAM_SRC v5_src6_coeff
#define STREAM_ANALYSIS EQ_AN_Q15
#include "stream_api.c"
