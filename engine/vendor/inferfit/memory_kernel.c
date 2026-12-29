// Linux x86_64 memory kernels. One thread per physical core before SMT.
#define _GNU_SOURCE
#include <immintrin.h>
#include <omp.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>
#ifndef ARRAY_MIB
#define ARRAY_MIB 192
#endif
#define BYTES ((size_t)ARRAY_MIB << 20)
#define N (BYTES / sizeof(double))
#define LINES (BYTES / 64)
#define REPS 7
#define SWEEPS 2

static double *a,*b,*c;
static volatile double sinks[CPU_SETSIZE][8];
static double seconds(void){
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC_RAW,&ts);
    return ts.tv_sec+ts.tv_nsec*1e-9;
}
static void pin(int id){
    if(id<0 || id>=CPU_SETSIZE) exit(4);
    cpu_set_t mask;
    CPU_ZERO(&mask);
    CPU_SET(id,&mask);
    if(sched_setaffinity(0,sizeof(mask),&mask)) {perror("affinity");exit(4);}
}
static void *buffer(void){
    void *ptr=mmap(NULL,BYTES,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    if(ptr==MAP_FAILED) {perror("mmap");exit(3);}
    madvise(ptr,BYTES,MADV_HUGEPAGE);
    return ptr;
}
static void latency(void){
    // Fisher-Yates scatter into a single dependent cycle, one offset per line.
    uint32_t *p=(uint32_t*)a,*order=(uint32_t*)b;
    uint32_t state=9173;
    for(size_t i=0;i<LINES;i++) order[i]=i*16;
    for(size_t i=LINES-1;i>0;i--){
        state^=state<<13;state^=state>>17;state^=state<<5;
        size_t j=state%(i+1);
        uint32_t tmp=order[i];order[i]=order[j];order[j]=tmp;
    }
    for(size_t i=0;i<LINES;i++)p[order[i]]=order[(i+1)%LINES];
    uint32_t idx=order[0];
    for(int trial=-1;trial<5;trial++){
        double t=seconds();
        for(size_t i=0;i<LINES;i++)idx=p[idx];
        double dt=seconds()-t;
        if(idx!=order[0])exit(8);
        if(trial>=0)printf("latency 1 %.4f\n",dt*1e9/LINES);
    }
}
static void __attribute__((noinline)) stream(int op,size_t lo,size_t hi,int tid){
    __m256d x=_mm256_setzero_pd(),y=x,z=x,w=x;
    __m256d v=_mm256_set1_pd(2.0);
    if(op==0){
        for(size_t i=lo;i<hi;i+=16){
            x=_mm256_add_pd(x,_mm256_load_pd(a+i));
            y=_mm256_add_pd(y,_mm256_load_pd(a+i+4));
            z=_mm256_add_pd(z,_mm256_load_pd(a+i+8));
            w=_mm256_add_pd(w,_mm256_load_pd(a+i+12));
        }
        double tmp[4];
        _mm256_storeu_pd(tmp,_mm256_add_pd(_mm256_add_pd(x,y),_mm256_add_pd(z,w)));
        sinks[tid][0]=tmp[0]+tmp[1]+tmp[2]+tmp[3];
    }else if(op==1){
        for(size_t i=lo;i<hi;i+=4)_mm256_stream_pd(c+i,v);
    }else if(op==2){
        for(size_t i=lo;i<hi;i+=4)_mm256_stream_pd(c+i,_mm256_load_pd(a+i));
    }else{
        for(size_t i=lo;i<hi;i+=4){
            _mm256_stream_pd(c+i,_mm256_fmadd_pd(v,_mm256_load_pd(b+i),_mm256_load_pd(a+i)));
        }
    }
    _mm_sfence();
}
int main(int argc,char **argv){
    if(argc<2||argc>CPU_SETSIZE+1)return 2;
    int ids[CPU_SETSIZE],n=argc-1;
    for(int i=0;i<n;i++) ids[i]=atoi(argv[i+1]);
    pin(ids[0]);
    omp_set_dynamic(0);
    a=buffer();b=buffer();c=buffer();
    latency();
    for(size_t i=0;i<N;i++){a[i]=1.0;b[i]=3.0;c[i]=0.0;}
    const int counts[]={1,2,4,6,8,12,16,18,24,36};
    const char *names[]={"read","write","copy","triad"};
    const int factors[]={1,1,2,3};
    for(int j=0;j<10;j++){
        int nt=counts[getenv("IF_DESCENDING")?9-j:j];
        if(nt>n)continue;
        double begin=0;
        #pragma omp parallel num_threads(nt) shared(begin)
        {
            int tid=omp_get_thread_num();
            if(omp_get_num_threads()!=nt)exit(5);
            pin(ids[tid]);
            size_t lo=(N/16*tid/nt)*16,hi=(N/16*(tid+1)/nt)*16;
            for(int op=0;op<4;op++){
                for(int r=-1;r<REPS;r++){
                    #pragma omp barrier
                    #pragma omp master
                    begin=seconds();
                    #pragma omp barrier
                    for(int s=0;s<SWEEPS;s++)stream(op,lo,hi,tid);
                    #pragma omp barrier
                    #pragma omp master
                    {
                        double dt=seconds()-begin;
                        if(r>=0) printf("%s %d %.5f\n",names[op],nt,BYTES*SWEEPS*factors[op]/dt/1e9);
                    }
                    if(op==0 && sinks[tid][0]!=(double)(hi-lo))exit(6);
                    if(op && (c[lo]!=(op==1?2:op==2?1:7)||c[hi-1]!=c[lo]))exit(7);
                }
            }
        }
        fflush(stdout);
    }
    return 0;
}
