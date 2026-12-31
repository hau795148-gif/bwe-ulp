enum { GG_CAPACITY = 32 };
static int gg_lo[GG_CAPACITY], gg_hi[GG_CAPACITY];
static unsigned gg_rng;
static void gg_plan(int n) {
 const char *path = getenv("GG_PLAN");
 FILE *fp = path ? fopen(path, "r") : NULL;
 if (!fp || n >= GG_CAPACITY || fscanf(fp,"%u",&gg_rng) != 1) exit(90);
 for(int i=0;i<n;i++){
  if(fscanf(fp,"%d%d",&gg_lo[i],&gg_hi[i])!=2 ||
     gg_lo[i]<0 || gg_hi[i]<gg_lo[i]) exit(91);
 }
 fclose(fp);
}
static void gg_poison(int i,int32_t *out,int frames,int channels,int bins) {
 if(gg_hi[i]>bins) exit(92);
 if(!gg_rng) return;
 for(int row=0;row<frames*channels;row++){
  for(int b=0;b<bins;b++){
   if(b>=gg_lo[i] && b<gg_hi[i]) continue;
   gg_rng ^= gg_rng << 13;
   gg_rng ^= gg_rng >> 17;
   gg_rng ^= gg_rng << 5;
   out[(size_t)row*bins+b]=(int32_t)(gg_rng & 0x3fffffu)-0x200000;
  }
 }
}
static void gg_logits(FILE *trace,const int32_t *out,int frames,int bins,int i) {
 SHA256_CTX ctx;
 unsigned char digest[SHA256_DIGEST_LENGTH];
 SHA256_Init(&ctx);
 for(int row=0;row<frames*3;row++){
  SHA256_Update(&ctx,out+(size_t)row*bins+gg_lo[i],
                (gg_hi[i]-gg_lo[i])*sizeof(*out));
 }
 SHA256_Final(digest,&ctx);
 fprintf(trace,"GG_LIVE_LOGITS,");
 for(int j=0;j<SHA256_DIGEST_LENGTH;j++) fprintf(trace,"%02x",digest[j]);
 fputc('\n',trace);
}
