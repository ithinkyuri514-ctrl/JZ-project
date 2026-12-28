/* H spans destination rows, W spans destination columns. */
#ifndef TILES_H
#define TILES_H
#include "defs.h"
#include <stdint.h>
typedef struct {int h,w;} Tile;
typedef struct {int config,n,shift,h,w;} Plan;
static const Plan plans[] = {
#include "plans.inc"
};
static inline Tile choose(int n, pixel *s, pixel *d, int config) {
    uintptr_t period = config ? 32768 : 4096;
    uintptr_t delta = ((uintptr_t)d-(uintptr_t)s-6ULL*n*n) % period;
    if ((uintptr_t)s%64 == 0)
        for(unsigned i=0;i<sizeof(plans)/sizeof(*plans);i++) {
            Plan p=plans[i];
            if(p.config==config && p.n==n && (uintptr_t)p.shift==delta)
                return (Tile){p.h,p.w};
        }
    /* Unplanned layout: conservative analytic starting point. */
    int sets=config?512:64, ways=config?2:8, h=8;
    if((6*n)%64==0) {
        int a=sets,b=6*n/64;
        while(b) {int t=a%b;a=b;b=t;}
        int bound=sets/a*(ways/2);
        h=bound<32?bound:32;
    }
    return (Tile){h,32};
}
__attribute__((noinline))
void tiled(int n,pixel *s,pixel *d,int H,int W) {
    for(int ib=0;ib<n;ib+=W)
        for(int jb=0;jb<n;jb+=H) {
            int end_i=ib+W<n?ib+W:n, end_j=jb+H<n?jb+H:n;
            for(int i=ib;i<end_i;i++)
                for(int j=jb;j<end_j;j++)
                    d[RIDX(n-1-j,i,n)]=s[RIDX(i,j,n)];
        }
}
void naive_rotate(int,pixel*,pixel*);
static inline void adaptive(int n,pixel *s,pixel *d,int config){
    Tile t=choose(n,s,d,config);
    if(t.h) tiled(n,s,d,t.h,t.w);
    else naive_rotate(n,s,d);
}
#endif
