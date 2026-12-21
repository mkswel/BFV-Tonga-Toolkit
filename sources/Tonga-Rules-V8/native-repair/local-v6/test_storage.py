"""Native Windows file I/O test. No game or Tonga DLL is loaded."""
import os,subprocess,tempfile
from build import OUT,CLANG

source=r'''
#include <stdint.h>
typedef unsigned char byte;
typedef unsigned int u32;
typedef unsigned long long u64;
typedef byte *Obj;
typedef void (*Receive)(Obj,Obj);
#define FIELD(t,obj,off) (*(t *)((Obj)(obj)+(off)))
#define PTR(obj,off) FIELD(Obj,obj,off)
#define WORD(obj,off) FIELD(u32,obj,off)
Obj volatile current_talent_item;
byte reset_return;
static Receive resolve_original(Receive x,void *unused) {return x;}
static void register_hook(Receive x, Receive y){}
static int verified_profile(void){return 0;}
static inline u32 fingerprint(u64 address,u32 size) {
    const volatile byte *p=(const volatile byte *)address;
    u32 h=2166136261u;
    for(u32 i=0;i<size;i++)h=(h^p[i])*16777619u;
    return h;
}
#include "profile.c"
int main(int argc, char **argv) {
    if(!load_profile())return 10;
    if(argc==1){
        if(profile_stats.entries)return 11;
        Choice sample={{42},{98},1,1,{0}};
        remember(sample);commit();
        if(profile_stats.writes!=1)return 12;
        sample.target.a=99;remember(sample);commit();
        if(profile_stats.writes!=2)return 13;
        return 0;
    }
    if(profile_stats.entries!=1)return 14;
    if(local.active.choices[0].target.a!=(u32)(*argv[1]=='A'?98:99)) return 15;
    return 0;
}
'''
if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir=OUT,prefix='本地读写 ') as temp:
        from pathlib import Path
        root=Path(temp)
        file=root/'test.c'
        exe=root/'test.exe'
        file.write_text(source,encoding='ascii')
        (root/'TONGA').mkdir()
        subprocess.run([CLANG,'-O2','-fno-builtin','-Werror','-I',OUT,file,'-o',exe],check=True)
        env=dict(os.environ,APPDATA=str(root),PATH=str(CLANG.parent)+os.pathsep+os.environ['PATH'])
        def run(*args):subprocess.run([exe,*args],env=env,cwd=root,check=True)
        run()
        run('B')
        folder=root/'TONGA'/'Profiles'
        assert sorted(p.name for p in folder.iterdir())==['LoadoutV6-A.bin','LoadoutV6-B.bin']
        (folder/'LoadoutV6-B.bin').write_bytes(b'interrupted')
        run('A')
        print('Native Windows profile path, write/read across processes, and fallback OK')
