// Predict D1/LL data misses by replaying the scalar GCC pixel copy.
// Run independent shadow caches to measure src/dst interference.
#include <algorithm>
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <vector>
using namespace std;
using U=unsigned long long;
struct Cache {
    int ways,sets;
    vector<U> tags; // line number + 1, MRU first
    Cache(int bytes,int e,int b):ways(e),sets(bytes/e/b),tags(sets*e) {
        assert(sets>0 && sets*e*b==bytes);
    }
    bool touch(U line) {
        U *p=tags.data()+line%sets*ways, key=line+1;
        if(p[0]==key) return false;
        int k=1;
        while(k<ways && p[k]!=key) ++k;
        bool miss=k==ways;
        for(int j=k-miss;j>0;--j) p[j]=p[j-1];
        p[0]=key;
        return miss;
    }
};
struct Sim {
    int b;
    Cache shared,ll,read,write;
    U dm[2]={},lm[2]={},solo[2]={};
    Sim(int d,int e,int l,int f,int line): b(line),shared(d,e,b),ll(l,f,b),read(d,e,b),write(d,e,b){}
    void access(U addr,int size,int wr) {
        // Cachegrind counts one reference miss even for a straddling instruction.
        U a=addr/b,z=(addr+size-1)/b;
        Cache &shadow=wr?write:read;
        bool m=shared.touch(a),s=shadow.touch(a);
        if(z!=a) { m|=shared.touch(z); s|=shadow.touch(z); }
        solo[wr]+=s;
        if(m) {
            ++dm[wr];
            bool lower=ll.touch(a);
            if(z!=a) lower|=ll.touch(z);
            lm[wr]+=lower;
        }
    }
    void run(int n,int shift,int H,int W){
        U dst=6ULL*n*n+shift;
        if(!H) H=W=n;
        for(int ib=0;ib<n;ib+=W)
            for(int jb=0;jb<n;jb+=H)
                for(int i=ib;i<min(ib+W,n);i++)
                    for(int j=jb;j<min(jb+H,n);j++){
                        U x=6ULL*(i*n+j),y=dst+6ULL*((n-1-j)*n+i);
                        access(x,4,0); access(y,4,1);
                        access(x+4,2,0); access(y+4,2,1);
                    }
    }
};
int main(int argc,char**argv){
    if(argc!=8) return 2;
    int n=atoi(argv[1]),shift=atoi(argv[2]),d=atoi(argv[3]),e=atoi(argv[4]),
        l=atoi(argv[5]),f=atoi(argv[6]),b=atoi(argv[7]);
    if(n<1||n>16384||shift<0||shift%2||d<=0||e<=0||l<=0||f<=0||b<4) return 2;
    for(int h:{0,4,8,16,24,32,64}) for(int w:{8,16,32,64}){
        if(!h && w!=8) continue;
        if(h>n || (h && w>n)) continue;
        Sim sim(d,e,l,f,b);
        sim.run(n,shift,h,h?w:0);
        printf("%d,%d,%llu,%llu,%llu,%llu,%llu,%llu\n",h,h?w:0,
            sim.dm[0],sim.dm[1],sim.lm[0],sim.lm[1],sim.solo[0],sim.solo[1]);
    }
}
