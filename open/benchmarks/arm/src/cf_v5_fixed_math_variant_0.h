#ifndef CF_V5_FIXED_MATH_variant_0_H
#define CF_V5_FIXED_MATH_variant_0_H
/* software CF: fixed DSP only, signed operands <=32, product/acc <=48.
   No 128-bit, no float, no runtime libm in all functions below.
   NN ISA V1 math untouched in independently signed bl_v4 ISA core. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <limits.h>
#include "CF_V5_COMPACT_LUT_variant_0.h"
#define V5_Q23 INT32_C(8388608)
#define V5_Q20 INT32_C(1048576)
#define V5_Q30 INT64_C(1073741824)
#define V5_LN2_Q20 INT32_C(726817)
#define V5_S48MAX INT64_C(140737488355327)
#define V5_S48MIN (-INT64_C(140737488355328))
static void v5_check(int ok,const char*name){
 if(!ok){fprintf(stderr,"CF_V5_RANGE_FAIL %s\n",name);exit(61);}
}
static void v5_bound48(int64_t n){v5_check(n>=V5_S48MIN&&n<=V5_S48MAX,"ACC_EXCEEDS_SIGNED48");}
static int64_t v5_rne(int64_t n,uint64_t den){
 v5_check(den!=0,"DIV0");v5_bound48(n);
 uint64_t a=n<0?(uint64_t)(-(n+1))+1u:(uint64_t)n;
 uint64_t q=a/den,r=a%den;
 if(r>den/2 || (((den&1u)==0)&&(r==den/2)&&(q&1u)))q++;
 return n<0?-(int64_t)q:(int64_t)q;
}
static int64_t v5_floor_pow2(int64_t v,unsigned sh){
 v5_check(sh<47,"FLOOR_SHIFT");
 const int64_t den=INT64_C(1)<<sh;
 return v>=0?v/den:-(((-v)+den-1)/den);
}
static int32_t v5_sat24(int64_t n){
 return n>8388607?8388607:(n<-8388608?-8388608:(int32_t)n);
}
static int16_t v5_sat16(int64_t n){
 return n>32767?32767:(n<-32768?-32768:(int16_t)n);
}
static int32_t v5_cast32(int64_t v){
 v5_check(v>=INT32_MIN&&v<=INT32_MAX,"Q20_CAST32");
 return (int32_t)v;
}
static unsigned v5_bitlen48(uint64_t n){
 unsigned bit=0;while(n){bit++;n>>=1;}return bit;
}
static uint32_t v5_isqrt48(uint64_t n){
 v5_check(n<(UINT64_C(1)<<47),"SQRT_ACC_U47");
 uint64_t bit=UINT64_C(1)<<46,root=0;
 while(bit>n)bit>>=2;
 while(bit){
  uint64_t test=root+bit;
  if(n>=test){n-=test;root=(root>>1)+bit;}
  else root>>=1;
  bit>>=2;
 }
 v5_check(root<=UINT32_MAX,"SQRT_RESULT");
 return (uint32_t)root;
}
static uint32_t v5_mag_q23(int32_t re,int32_t im){
 int64_t r=v5_floor_pow2(re,2),i=v5_floor_pow2(im,2);
 uint64_t p=(uint64_t)(r*r+i*i);
 uint32_t root=v5_isqrt48(p);
 uint32_t mag=root*4u;
 return mag?mag:1u;
}
static int32_t v5_ln_u48_q20(uint64_t x,unsigned frac){
 v5_check(x>0&&x<(UINT64_C(1)<<47),"LN_DOMAIN");
 unsigned p=v5_bitlen48(x)-1;
 uint64_t m=p>=15?(uint64_t)v5_rne((int64_t)x,UINT64_C(1)<<(p-15)):(x<<(15-p));
 if(m>=65536){m=32768;p++;}
 v5_check(m>=32768&&m<=65535,"LN_MANT");
 unsigned off=(unsigned)(m-32768),idx=off>>8,rem=off&255u;
 v5_check(idx<128,"LN_NODE");
 int32_t a=v5_ln_mant_q20[idx],b=v5_ln_mant_q20[idx+1];
 int64_t y=(int64_t)a+v5_rne((int64_t)(b-a)*rem,256);
 y+=((int64_t)p-(int64_t)frac)*V5_LN2_Q20;
 return v5_cast32(y);
}
static uint16_t v5_recip_norm_q15(uint32_t den,unsigned*msb){
 v5_check(den>0,"RECIP_DEN0");
 unsigned p=v5_bitlen48(den)-1;
 uint64_t m=p>=15?(uint64_t)v5_rne(den,UINT64_C(1)<<(p-15)):((uint64_t)den<<(15-p));
 if(m>=65536){m=32768;p++;}
 v5_check(m>=32768&&m<=65535,"RECIP_MANT");
 unsigned off=(unsigned)(m-32768),idx=off>>8,rem=off&255u;
 v5_check(idx<128,"RECIP_IDX");
 int32_t a=v5_recip_mant_q15[idx],b=v5_recip_mant_q15[idx+1];
 int64_t ans=(int64_t)a+v5_rne((int64_t)(b-a)*rem,256);
 v5_check(ans>0&&ans<=32768,"RECIP_RANGE");
 *msb=p;return (uint16_t)ans;
}
static int32_t v5_ratio_q20(int32_t num,uint32_t den){
 unsigned msb=0;
 uint16_t inv=v5_recip_norm_q15(den,&msb);
 int64_t prod=(int64_t)num*inv;v5_bound48(prod);
 int shift=(int)msb-5;
 int64_t y=shift>=0?v5_rne(prod,UINT64_C(1)<<shift):prod*(INT64_C(1)<<(-shift));
 v5_bound48(y);
 if(y>V5_Q20)y=V5_Q20;
 if(y<-V5_Q20)y=-V5_Q20;
 return (int32_t)y;
}
static int32_t v5_tanh_eval_q15(int32_t logit_q20){
 int64_t x=logit_q20;
 int negative=x<0;
 uint64_t a=(uint64_t)(negative?-x:x);
 if(a>=UINT64_C(8)*V5_Q20)return negative?-(int32_t)v5_tanh_q15[128]:(int32_t)v5_tanh_q15[128];
 unsigned idx=(unsigned)(a>>16),rem=(unsigned)(a&65535u);
 v5_check(idx<128,"TANH_IDX");
 int32_t one=v5_tanh_q15[idx],two=v5_tanh_q15[idx+1];
 int32_t out=(int32_t)(one+v5_rne((int64_t)(two-one)*rem,65536));
 return negative?-out:out;
}
static int32_t v5_exp_gain_q12_from_tanh(int32_t tanh_q15){
 v5_check(tanh_q15>=-32768&&tanh_q15<=32768,"EXP_INPUT");
 int32_t position=tanh_q15*5+5*32768;
 v5_check(position>=0&&position<=327680,"EXP_DOMAIN");
 unsigned idx=(unsigned)(position/2560),rem=(unsigned)(position%2560);
 if(idx>=128)return (int32_t)v5_exp_gain_q12[128];
 int32_t a=(int32_t)v5_exp_gain_q12[idx],b=(int32_t)v5_exp_gain_q12[idx+1];
 return a+(int32_t)v5_rne((int64_t)(b-a)*rem,2560);
}
static int32_t v5_pred_component_q23(uint32_t mag,int32_t unit,int32_t gain){
 v5_check(mag<(1u<<25)&&unit>=-V5_Q20&&unit<=V5_Q20&&gain>=0&&gain<1<<21,"HEAD_OPERANDS");
 int64_t prod=(int64_t)mag*unit;v5_bound48(prod);
 int64_t tmp=v5_rne(prod,V5_Q20);
 prod=tmp*gain;v5_bound48(prod);
 return v5_sat24(v5_rne(prod,4096));
}
static int32_t v5_lbf_q23(int32_t lf,int32_t pred,uint16_t a){
 v5_check(a<=32768,"LBF_ALPHA");
 int64_t n=(int64_t)(32768-a)*lf+(int64_t)a*pred;
 v5_bound48(n);return v5_sat24(v5_rne(n,32768));
}
static int32_t v5_wola_s16(int64_t mixed,uint32_t den_q30){
 v5_bound48(mixed);
 int64_t inv=(INT64_C(1)<<20)-v5_rne((int64_t)den_q30-V5_Q30,1024);
 v5_check(inv>0&&inv<(INT64_C(1)<<21),"WOLA_INV_Q20");
 int64_t scaled=v5_rne(mixed,UINT64_C(1)<<16);
 int64_t prod=scaled*inv;v5_bound48(prod);
 return v5_sat16(v5_rne(prod,UINT64_C(1)<<27));
}
static uint64_t v5_lf_energy_q38(const int32_t*re,const int32_t*im){
 int64_t sum=0;
 for(int k=0;k<=40;k++){
  int64_t r=v5_floor_pow2(re[k],4),i=v5_floor_pow2(im[k],4);
  sum+=r*r+i*i;v5_bound48(sum);
 }
 return (uint64_t)v5_rne(sum,41);
}
#endif
