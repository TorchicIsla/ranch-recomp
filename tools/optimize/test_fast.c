/* Checks every fast helper against the original on random and awkward values. */
#include <stdio.h>
#include <stdlib.h>
#define RF_TEXT_START 0
#define RF_CHUNK_BYTES 4096
#define RF_TEXT_FIRST_CHUNK 0
#define RF_TEXT_CHUNKS 1
#include "generated.h"
unsigned char staticrecomp_chunk_ready[1164];
void (*const rf_chunk_table[2000])(CPUState*)={0};
static u64 s=88172645463325252ull;static u64 r64(void){s^=s<<13;s^=s>>7;s^=s<<17;return s;}
static f64 pick(void){u64 r=r64();f32 f;u32 b;switch(r%12){
 case 0:return rf_f64(r64());case 1:b=r64();memcpy(&f,&b,4);return f;case 2:return 0.0;case 3:return -0.0;case 4:return INFINITY;case 5:return -INFINITY;
 case 6:return rf_f64(0x7FF8000000000000ull|(r64()&0xFFFFF));case 7:return rf_f64(0x7FF0000000000001ull|(r64()&0xFFFFF));
 case 8:return rf_f64(r64()&0x800FFFFFFFFFFFFFull);case 9:return rf_f64((r64()&0x800FFFFFFFFFFFFFull)|((u64)(1023-160+r64()%60)<<52));
 default:return (f64)(f32)((s32)r64()/(f32)(1+(r64()&0xFFFFFF)));}}
static CPUState A,B;static u8 *m1,*m2;static long bad,n;
static int same(void){for(int i=0;i<32;i++)if(rf_bits(A.fpr[i])!=rf_bits(B.fpr[i])||rf_bits(A.ps1[i])!=rf_bits(B.ps1[i]))return 0;return A.cr==B.cr;}
#define T(name,...) do{setup();ppc_##name(&A,__VA_ARGS__);rf_##name(&B,__VA_ARGS__);n++;if(!same()){if(bad++<12)printf("MISMATCH %s a=%016llx b=%016llx c=%016llx -> %016llx vs %016llx\n",#name,(unsigned long long)rf_bits(sv[1]),(unsigned long long)rf_bits(sv[2]),(unsigned long long)rf_bits(sv[3]),(unsigned long long)rf_bits(A.fpr[d]),(unsigned long long)rf_bits(B.fpr[d]));}}while(0)
static f64 sv[8];static u32 ni;
static void setup(void){for(int i=0;i<4;i++){A.fpr[i]=sv[i]=pick();A.ps1[i]=pick();}A.fpscr=ni;A.cr=(u32)r64();B=A;}
int main(void){for(int k=0;k<400000;k++){u8 d=k&3;ni=(k&4)?4:0;
 T(fadds,d,1,2);T(fsubs,d,1,2);T(fmuls,d,1,3);T(frsp,d,2);T(ps_add_op,d,1,2);T(ps_sub_op,d,1,2);T(ps_mul_op,d,1,3);T(ps_muls0,d,1,3);T(ps_muls1,d,1,3);
 T(ps_madds0,d,1,3,2);T(ps_madds1,d,1,3,2);T(ps_sum0,d,1,3,2);T(ps_madd_op,d,1,3,2,k&8,k&16);
 setup();ppc_fcmp(&A,k&7,A.fpr[1],A.fpr[2],k&8);rf_fcmp(&B,k&7,B.fpr[1],B.fpr[2],k&8);n++;if(!same()||A.fpscr!=B.fpscr)bad++;
 u32 b=(k&1)?(u32)r64():(u32)(r64()&0x807FFFFF);n++;if(rf_bits(rf_from_single(b))!=rf_bits(dolrecomp_f32_from_bits(b))){bad++;printf("from_single %08x\n",b);}}
 m1=calloc(1,0x1800000);m2=calloc(1,0x4000000);A.ram=m1;A.ram_size=0x1800000;A.exram=m2;A.exram_size=0x4000000;
 for(int k=0;k<2000000;k++){u32 base=(u32[]){0x80000000,0xC0000000,0x90000000,0xD0000000}[k&3],sz=(k&2)?0x4000000:0x1800000;u32 ea=base+((k%50)?r64()%sz:sz-16+r64()%24);u64 v=r64();
  if((k&4)==0){A.reserve_valid=1;A.reserve_addr=ea^(r64()&64);}B=A;
  switch(r64()&3){
#define M(bits,ty) {mem_write##bits(&A,ea,(ty)v);ty x=mem_read##bits(&A,ea);mem_write##bits(&A,ea,0);rf_write##bits(&B,ea,(ty)v);ty y=rf_read##bits(&B,ea);ty z=mem_read##bits(&A,ea);n++;if(x!=y||y!=z||A.reserve_valid!=B.reserve_valid)bad++;}
  case 0:M(8,u8)break;case 1:M(16,u16)break;case 2:M(32,u32)break;default:M(64,u64)}}
 printf("%ld checks, %ld mismatches\n",n,bad);return bad!=0;}
