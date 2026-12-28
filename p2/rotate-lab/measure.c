#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <valgrind/cachegrind.h>
#include "tiles.h"
_Static_assert(sizeof(pixel)==6,"expected 6-byte pixel");
void add_rotate_function(lab_test_func fn,char* desc) {}
void add_smooth_function(lab_test_func fn,char* desc) {}
static double now(void){
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC_RAW,&ts);
    return ts.tv_sec+ts.tv_nsec*1e-9;
}
static void call(int n,pixel *s,pixel *d,int h,int w){
    if(h<0) adaptive(n,s,d,-h-1);
    else if(h==0) naive_rotate(n,s,d);
    else tiled(n,s,d,h,w);
}
static pixel value(unsigned k){
    return (pixel){k,k>>16,k*39541u+53u};
}
int main(int argc,char**argv){
    if(argc!=7) return 2;
    int n=atoi(argv[1]),shift=atoi(argv[2]),h=atoi(argv[3]),w=atoi(argv[4]),reps=atoi(argv[5]),offset=atoi(argv[6]);
    if(n<1||n>16384||shift<0||shift>65536||shift%2||offset<0||offset>64||offset%2||
       h < -2 || h>16384 || (h>0&&(w<1||w>16384))) return 2;
    size_t bytes=sizeof(pixel)*n*n;
    void *base=NULL;
    if(posix_memalign(&base,1<<20,bytes*2+shift+offset+64)) return 3;
    pixel *s=(pixel*)((char*)base+offset);
    pixel *d=(pixel*)((char*)s+bytes+shift);
    for(int i=0;i<n*n;i++) s[i]=value(i);
    memset(d,0xa5,bytes+64);
    if(reps==0){
        CACHEGRIND_START_INSTRUMENTATION;
        call(n,s,d,h,w);
        CACHEGRIND_STOP_INSTRUMENTATION;
    } else {
        call(n,s,d,h,w);
        if(reps>0){
            double t=now();
            for(int i=0;i<reps;i++) call(n,s,d,h,w);
            printf("%.7f\n",(now()-t)*1e6/reps);
        }
    }
    for(int i=0;i<n*n;i++){
        pixel a=value(i);
        if(memcmp(s+i,&a,6)||memcmp(d+(n-1-i%n)*n+i/n,&a,6)){
            fprintf(stderr,"bad pixel %d n=%d h=%d w=%d\n",i,n,h,w);return 4;
        }
    }
    for(int i=0;i<64;i++) if(((unsigned char*)d)[bytes+i]!=0xa5) return 5;
    free(base);
    return 0;
}
