#include <stdint.h>
#include "native_tables.h"
/* software BL V4: logic ISA V1 canonical descriptor/ROM driven integer interpreter.
 * General C<=32 / L257,64,32. No model-specific trainable code path.
 * Input FEATURE time-major [T,9,NBIN] Q12.20; output A logits [T,3,NBIN].
 * C99 oracle only. No runtime libm or floating-point in this core.
 */
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <limits.h>
#include <openssl/sha.h>
#include "probe.h"
typedef struct {
 int op,relu,half,groups,li,lo,ci,co,k,pad,src,dst,skip,wbase,pbase,arith;
} BLV4Desc;
typedef struct {int32_t*data;int c,l,owned;} BLV4Buf;
static unsigned bl_getbits(const unsigned char*d,int low,int width){
 unsigned value=0;
 for(int i=0;i<width;i++)value|=((unsigned)((d[(low+i)>>3]>>((low+i)&7))&1u)<<i);
 return value;
}
static BLV4Desc bl_unpack(const unsigned char*d){
 BLV4Desc a={
 (int)bl_getbits(d,0,4),(int)bl_getbits(d,4,1),(int)bl_getbits(d,5,1),
 (int)bl_getbits(d,6,10),(int)bl_getbits(d,16,9),(int)bl_getbits(d,25,9),
 (int)bl_getbits(d,34,9),(int)bl_getbits(d,43,9),(int)bl_getbits(d,52,4),
 (int)bl_getbits(d,56,4),(int)bl_getbits(d,60,4),(int)bl_getbits(d,64,4),
 (int)bl_getbits(d,68,4),(int)bl_getbits(d,72,16),(int)bl_getbits(d,88,16),
 (int)bl_getbits(d,104,4)};
 return a;
}
static uint64_t bl_mag(int64_t x){return x<0?(uint64_t)(-(x+1))+1u:(uint64_t)x;}
static int64_t bl_rne(int64_t x,uint64_t den){
 if(!den){fprintf(stderr,"BL_V4_DIVZERO\n");exit(100);}
 uint64_t a=bl_mag(x),q=a/den,r=a%den;
 if(2*r>den || (2*r==den&&(q&1u)))q++;
 return x<0?-(int64_t)q:(int64_t)q;
}
static int16_t bl_a16(int32_t v){
 int64_t z=bl_rne(v,1024);
 if(z>32767)return 32767;
 if(z< -32768)return -32768;
 return (int16_t)z;
}
static int32_t bl_rq(int64_t dot,int32_t bias,uint32_t mul){
 int64_t a=dot+bias;
 if(a<INT32_MIN||a>INT32_MAX||!mul||mul>INT32_MAX){
  fprintf(stderr,"BL_V4_DOT_BIAS_BOUND_FAIL\n");exit(101);
 }
 if(bl_mag(a)>INT64_MAX/(uint64_t)mul){
  fprintf(stderr,"BL_V4_MULTIPLY_BOUND_FAIL\n");exit(102);
 }
 int64_t y=bl_rne(a*(int64_t)mul,UINT64_C(2097152));
 if(y<INT32_MIN||y>INT32_MAX){
  fprintf(stderr,"BL_V4_REQUANT_Q20_BOUND_FAIL\n");exit(103);
 }
 return (int32_t)y;
}
static int32_t bl_bias(const unsigned char*rom,int alignW,int param){
 const unsigned char*q=rom+alignW+(size_t)param*8;
 uint32_t b=(uint32_t)q[0]|((uint32_t)q[1]<<8)|((uint32_t)q[2]<<16)|((uint32_t)q[3]<<24);
 return (int32_t)b;
}
static uint32_t bl_mul(const unsigned char*rom,int alignW,int param){
 const unsigned char*q=rom+alignW+(size_t)param*8+4;
 return (uint32_t)q[0]|((uint32_t)q[1]<<8)|((uint32_t)q[2]<<16)|((uint32_t)q[3]<<24);
}
static int32_t*bl_alloc(int T,int c,int l){
 if(T<1||T>4096||c<1||c>288||l<1||l>NBIN){
  fprintf(stderr,"BL_V4_TENSOR_SHAPE_BOUND_FAIL\n");exit(104);
 }
 size_t n=(size_t)T*c*l;
 int32_t*x=(int32_t*)calloc(n,sizeof(int32_t));
 if(!x){fprintf(stderr,"BL_V4_ALLOC_FAIL\n");exit(105);}
 return x;
}
static void bl_sha(FILE*out,const char*label,const void*bytes,size_t n){
 unsigned char h[SHA256_DIGEST_LENGTH];SHA256(bytes,n,h);
 fprintf(out,"%s,",label);
 for(int i=0;i<SHA256_DIGEST_LENGTH;i++)fprintf(out,"%02x",h[i]);
 fputc('\n',out);
 const char *root=getenv("software_DR_C99_DIAG_DIR");
 if(root && root[0]){
  char p[2048];int sz=snprintf(p,sizeof(p),"%s/%s.i32le",root,label);
  if(sz<=0 || (size_t)sz>=sizeof(p)){fprintf(stderr,"DR_DUMP_PATH_OVERFLOW\n");exit(112);}
  FILE*f=fopen(p,"wb");
  if(!f||fwrite(bytes,1,n,f)!=n||fclose(f)){fprintf(stderr,"DR_DUMP_WRITE_FAIL %s\n",p);exit(113);}
 }
}
static void bl_dr_op(FILE*out,int idx,const char *name,const void*data,size_t n){
 char label[100];int sz=snprintf(label,sizeof(label),"op%02d_%s",idx,name);
 if(sz<=0||(size_t)sz>=sizeof(label))exit(114);
 bl_sha(out,label,data,n);
}
static int bl_load(const char*path,unsigned char**data,size_t*len,size_t maxlen){
 FILE*f=fopen(path,"rb");if(!f)return -1;
 if(fseek(f,0,SEEK_END)){fclose(f);return -2;}
 long size=ftell(f);
 if(size<1||(size_t)size>maxlen){fclose(f);return -3;}
 rewind(f);unsigned char*b=(unsigned char*)malloc((size_t)size);
 if(!b){fclose(f);return -4;}
 if(fread(b,1,(size_t)size,f)!=(size_t)size){free(b);fclose(f);return -5;}
 if(fgetc(f)!=EOF){free(b);fclose(f);return -6;}
 fclose(f);*data=b;*len=(size_t)size;return 0;
}
static const char*bl_conv_labels[]={"FIRST_Q20","DW0_Q20","PW0_Q20","DW1_Q20","PW1_Q20","LOGITS_Q20"};
static const char*bl_skip_labels[]={"BLOCK0_SKIP_Q20","BLOCK1_SKIP_Q20"};
static int bl_bad(int idx,const char*why){
 fprintf(stderr,"BL_V4_FAIL_CLOSED_DESCRIPTOR_%d_%s\n",idx,why);return -1;
}
int bl_v4_exec_from_images(const int32_t*features,int T,const char*descfile,
                          const char*romfile,FILE*trace,int32_t**logits_out){
 if(!features||!trace||!logits_out||T<1||T>4096)return -1;
 *logits_out=NULL;
 unsigned char *desc=NULL,*rom=NULL;size_t dn=0,rn=0;
 if(bl_load(descfile,&desc,&dn,512)||bl_load(romfile,&rom,&rn,8192)){
  fprintf(stderr,"BL_V4_MODEL_IMAGE_READ_ERROR\n");return -2;
 }
 if(dn%32||dn<64||dn>512)return bl_bad(-1,"DESC_LENGTH");
 int n=(int)(dn/32),endCount=0,convCount=0,wcount=0,pcount=0;
 BLV4Desc a[16];
 for(int ix=0;ix<n;ix++){
  const unsigned char*raw=desc+(size_t)ix*32;
  for(int b=108;b<256;b++){
   if((raw[b>>3]>>(b&7))&1)return bl_bad(ix,"NONZERO_RESERVED");
  }
  a[ix]=bl_unpack(raw);
  BLV4Desc z=a[ix];
  if(z.op==0){
   for(int j=0;j<32;j++)if(raw[j])return bl_bad(ix,"END_NOT_ALL_ZERO");
   if(ix!=n-1||endCount++)return bl_bad(ix,"EARLY_OR_MULTIPLE_END");
   continue;
  }
  if(z.op<0||z.op>5||endCount)return bl_bad(ix,"BAD_OP_OR_AFTER_END");
  if(z.src==z.dst||z.src==6||z.dst==6||z.skip==6||z.src>=7||z.dst>=7||
     (z.skip>=7&&z.skip!=15))return bl_bad(ix,"BAD_BUFFER_OR_ALIAS");
  if(z.op==1||z.op==4){
   int need=(z.op==4)?(z.co*5):(z.k==1?z.ci*z.co:z.co*5);
   if(z.wbase!=wcount||z.pbase!=pcount||
      (z.op==1&&(z.li!=z.lo||z.co>32||z.ci>32||z.ci<1||z.co<1))||
      (z.op==4&&(z.ci!=288||z.co!=288||z.groups!=288||z.li!=32||z.lo!=32||
                  z.k!=5||z.pad!=4))||
      (z.op==1&&!((z.k==1&&z.groups==1&&z.pad==0)||
                  (z.k==5&&z.ci==z.co&&z.groups==z.co&&z.pad==2))))return bl_bad(ix,"BAD_CONV_SHAPE_OR_OFFSETS");
   if(z.op==4&&(z.relu||z.half||z.skip!=15||z.src!=4||z.dst!=5))return bl_bad(ix,"BAD_TEMP_DW");
   if(z.op==1&&((z.half&&!z.relu)||(z.half&&(z.skip==15||z.skip==z.src||z.skip==z.dst))||
                (!z.half&&z.skip!=15)))return bl_bad(ix,"BAD_CONV_SKIP");
   wcount+=need;pcount+=z.co;
   if(z.op==1)convCount++;
  }else{
   if(z.wbase||z.pbase||z.relu||z.half||z.groups||z.k||z.pad)return bl_bad(ix,"NONCONV_EXTRA_FIELDS");
   if(z.op==2&&!(z.li==NBIN&&(z.lo==32||z.lo==GRID_SMALL||z.lo==GRID_LARGE)&&z.ci==z.co&&z.ci>=1&&z.ci<=32&&
                  z.skip==15))return bl_bad(ix,"BAD_POOL");
   if(z.op==3&&!(z.lo==NBIN&&(z.li==GRID_SMALL||z.li==GRID_LARGE)&&z.ci==z.co&&z.ci>=1&&z.ci<=32&&
                  z.skip==15))return bl_bad(ix,"BAD_NEAREST");
   if(z.op==5&&!(z.src==5&&z.dst<=2&&z.skip==3&&z.ci==9&&z.co==9&&
                  z.li==32&&z.lo==NBIN&&z.arith==1))return bl_bad(ix,"BAD_TEMP_MERGE");
   if(z.op!=5&&z.arith!=0)return bl_bad(ix,"UNEXPECTED_ARITH");
  }
 }
 if(endCount!=1||convCount!=6||n>16)return bl_bad(n,"BAD_PROGRAM_STRUCTURE");
 int aligned=(wcount+7)&~7;
 if((size_t)(aligned+8*pcount)!=rn)return bl_bad(n,"ROM_LENGTH_OR_UNUSED");
 for(int k=wcount;k<aligned;k++)if(rom[k])return bl_bad(n,"NONZERO_PAD");
 for(int k=0;k<wcount;k++)if((int8_t)rom[k]==-128)return bl_bad(n,"FORBIDDEN_W8_128");
 for(int k=0;k<pcount;k++)if(!bl_mul(rom,aligned,k)||bl_mul(rom,aligned,k)>INT32_MAX)
  return bl_bad(n,"BAD_MUL31");
 gg_plan(n);
 gg_poison(0,(int32_t*)features,T,9,NBIN);
 BLV4Buf buf[7]={{0}};buf[3]=(BLV4Buf){(int32_t*)features,9,NBIN,0};
 int cc=0,temporalDone=0;
 for(int ix=0;ix<n;ix++){
  BLV4Desc z=a[ix];
  if(z.op==0){
   if(ix!=n-1||!buf[0].data||buf[0].c!=3||buf[0].l!=NBIN||
      cc!=6||temporalDone!=1)return bl_bad(ix,"BAD_END_STATE");
   gg_logits(trace,buf[0].data,T,NBIN,ix);
   *logits_out=buf[0].data;buf[0].owned=0;break;
  }
  BLV4Buf in=buf[z.src];
  if(!in.data)return bl_bad(ix,"READ_UNINITIALIZED_BUFFER");
  if(buf[z.dst].data && buf[z.dst].owned){
   free(buf[z.dst].data);buf[z.dst].data=NULL;
  }
  if(z.op==2||z.op==3){
   if(in.c!=z.ci||in.l!=z.li)return bl_bad(ix,"POOL_NEAREST_INPUT_SHAPE");
   int32_t*out=bl_alloc(T,z.co,z.lo);
   if(z.op==2){
    for(int t=0;t<T;t++)for(int ch=0;ch<z.co;ch++)for(int k=0;k<z.lo;k++){
     int st=(k*NBIN)/z.lo,en=((k+1)*NBIN+z.lo-1)/z.lo;
     int64_t acc=0;
     for(int q=st;q<en;q++)acc+=(int64_t)in.data[((size_t)t*z.ci+ch)*NBIN+q];
     int64_t y=bl_rne(acc,(uint64_t)(en-st));
     if(y<INT32_MIN||y>INT32_MAX)return bl_bad(ix,"POOL_OVERFLOW");
     out[((size_t)t*z.co+ch)*z.lo+k]=(int32_t)y;
    }
    if(z.src==3&&z.dst==4)bl_sha(trace,"POOL32_Q20",out,(size_t)T*9*32*4);
   }else{
    for(int t=0;t<T;t++)for(int ch=0;ch<z.co;ch++)for(int k=0;k<NBIN;k++){
     int j=(k*z.li)/NBIN;
     out[((size_t)t*z.co+ch)*NBIN+k]=in.data[((size_t)t*z.ci+ch)*z.li+j];
    }
   }
   bl_dr_op(trace,ix,z.op==2?"POOL_Q20":"NEAREST_Q20",out,(size_t)T*z.co*z.lo*4);
   gg_poison(ix+1,out,T,z.co,z.lo);
   buf[z.dst]=(BLV4Buf){out,z.co,z.lo,1};
  }else if(z.op==4){
   if(in.c!=9||in.l!=32||z.src!=4)return bl_bad(ix,"TEMP_INPUT_SHAPE");
   int32_t*pad=bl_alloc(T+4,288,1);
   int32_t*rawChan=bl_alloc(T,288,1);
   int32_t*out=bl_alloc(T,9,32);
   for(int q=0;q<288;q++)for(int t=0;t<T;t++){
    pad[(size_t)q*(T+4)+4+t]=in.data[(size_t)t*288+q];
   }
   bl_sha(trace,"TEMP_INPUT_LEFTPAD4_Q20",pad,(size_t)288*(T+4)*4);
   for(int q=0;q<288;q++)for(int t=0;t<T;t++){
    int64_t acc=0;
    for(int k=0;k<5;k++){
     int at=t+k-4;
     if(at<0)continue;
     int32_t act=in.data[(size_t)at*288+q];
     acc+=(int64_t)bl_a16(act)*(int64_t)(int8_t)rom[z.wbase+q*5+k];
    }
    int32_t y=bl_rq(acc,bl_bias(rom,aligned,z.pbase+q),bl_mul(rom,aligned,z.pbase+q));
    rawChan[(size_t)q*T+t]=y;
    out[(size_t)t*288+q]=y;
   }
   bl_sha(trace,"TEMP_RAW_UNCLAMPED_Q20",rawChan,(size_t)288*T*4);
   free(pad);free(rawChan);
   bl_dr_op(trace,ix,"TEMP_DW_Q20",out,(size_t)T*9*32*4);
   gg_poison(ix+1,out,T,9,32);
   buf[z.dst]=(BLV4Buf){out,9,32,1};
   temporalDone++;
  }else if(z.op==5){
   if(in.c!=9||in.l!=32||!buf[z.skip].data||buf[z.skip].c!=9||
      buf[z.skip].l!=NBIN)return bl_bad(ix,"TEMP_MERGE_INPUT_SHAPE");
   int32_t*out=bl_alloc(T,9,NBIN);
   for(int t=0;t<T;t++)for(int ch=0;ch<9;ch++)for(int k=0;k<NBIN;k++){
    int ix2=(k*32)/NBIN;
    int64_t d=(int64_t)in.data[(size_t)t*9*32+ch*32+ix2];
    int64_t v=(int64_t)buf[z.skip].data[(size_t)t*9*NBIN+ch*NBIN+k]+bl_rne(d,10);
    if(v<INT32_MIN||v>INT32_MAX)return bl_bad(ix,"TEMP_MERGE_OVERFLOW");
    out[(size_t)t*9*NBIN+ch*NBIN+k]=(int32_t)v;
   }
   bl_sha(trace,"TEMP_MERGED_Q20",out,(size_t)T*9*NBIN*4);
   bl_dr_op(trace,ix,"TEMP_MERGE_Q20",out,(size_t)T*9*NBIN*4);
   gg_poison(ix+1,out,T,9,NBIN);
   buf[z.dst]=(BLV4Buf){out,9,NBIN,1};
  }else if(z.op==1){
   if(in.c!=z.ci||in.l!=z.li||cc>=6)return bl_bad(ix,"CONV_INPUT_SHAPE");
   if(z.half&&(!buf[z.skip].data||buf[z.skip].c!=z.co||
      buf[z.skip].l!=z.lo))return bl_bad(ix,"HALF_SKIP_BAD_SHAPE");
   int32_t*out=bl_alloc(T,z.co,z.lo);
   for(int t=0;t<T;t++)for(int oc=0;oc<z.co;oc++)for(int k=0;k<z.lo;k++){
    int64_t acc=0;
    if(z.k==1){
     for(int ci=0;ci<z.ci;ci++){
      int32_t v=in.data[((size_t)t*z.ci+ci)*z.li+k];
      acc+=(int64_t)bl_a16(v)*(int64_t)(int8_t)rom[z.wbase+oc*z.ci+ci];
     }
    }else{
     for(int tap=0;tap<5;tap++){
      int pos=k+tap-2;
      if(pos<0||pos>=z.li)continue;
      int32_t v=in.data[((size_t)t*z.ci+oc)*z.li+pos];
      acc+=(int64_t)bl_a16(v)*(int64_t)(int8_t)rom[z.wbase+oc*5+tap];
     }
    }
    out[((size_t)t*z.co+oc)*z.lo+k]=bl_rq(acc,
      bl_bias(rom,aligned,z.pbase+oc),bl_mul(rom,aligned,z.pbase+oc));
   }
   bl_sha(trace,bl_conv_labels[cc],out,(size_t)T*z.co*z.lo*4);
   bl_dr_op(trace,ix,"CONV_RAW_Q20",out,(size_t)T*z.co*z.lo*4);
   if(z.relu){
    for(size_t j=0;j<(size_t)T*z.co*z.lo;j++)if(out[j]<0)out[j]=0;
    if(cc==0)bl_sha(trace,"FIRST_RELU_Q20",out,(size_t)T*z.co*z.lo*4);
   }
   if(z.half){
    int si=(cc==2)?0:(cc==4)?1:-1;
    if(si<0)return bl_bad(ix,"BAD_SKIP_OP_ORDER");
    for(size_t j=0;j<(size_t)T*z.co*z.lo;j++){
     int64_t val=(int64_t)buf[z.skip].data[j]+bl_rne(out[j],2);
     if(val<INT32_MIN||val>INT32_MAX)return bl_bad(ix,"HALF_SKIP_OVERFLOW");
     out[j]=(int32_t)val;
    }
    bl_sha(trace,bl_skip_labels[si],out,(size_t)T*z.co*z.lo*4);
   }
   bl_dr_op(trace,ix,"CONV_Q20",out,(size_t)T*z.co*z.lo*4);
   gg_poison(ix+1,out,T,z.co,z.lo);
   buf[z.dst]=(BLV4Buf){out,z.co,z.lo,1};
   cc++;
  }
 }
 for(int k=0;k<7;k++)if(buf[k].owned&&buf[k].data)free(buf[k].data);
 free(desc);free(rom);
 return *logits_out?0:-1;
}
