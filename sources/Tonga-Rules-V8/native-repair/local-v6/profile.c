/* Local-only loadouts for the analyzed BFV/Tonga versions. All game references
   are borrowed for a single synchronous callback. No online requests. */
typedef unsigned short Wide;
typedef struct { u32 a,b,c,d; } Guid;
typedef struct { Guid owner,target; u32 slot,kind; Guid extra; } Choice;
enum { MAX_CHOICES=2048, TALENT=100, BODY=200, SET=300, CLEAR=3 };
typedef struct {
    u32 magic,generation,count,check;
    Choice choices[MAX_CHOICES];
} Profile;
_Static_assert(sizeof(Choice)==56 && sizeof(Profile)==114704,"profile ABI");
typedef struct { Obj begin; u32 count,step; } Group;
typedef struct { Group groups[3]; } Inventory;
typedef struct {
    u32 version,registered,busy,load,writes,failures,changes,refreshes,
        rebuilds,applied,skills,skips,invalid,entries;
} ProfileStats;
volatile ProfileStats profile_stats={6};
static struct {
    u32 sentinel,loaded,bank,dirty,pos;
    Wide path[512];
    Profile active,other;
} local={1};
extern Obj volatile current_talent_item;
extern byte reset_return;
#define API __declspec(dllimport)
API u32 GetEnvironmentVariableW(const Wide*,Wide*,u32);
API int CreateDirectoryW(const Wide*,void*);
API u32 GetLastError(void);
API void * _wfopen(const Wide*,const Wide*);
API u64 fread(void*,u64,u64,void*);
API u64 fwrite(const void*,u64,u64,void*);
API int fclose(void*);
API int *_errno(void);
#define MANAGER PTR(0x14465c590ULL,0)
#define PROVIDER PTR(0x144667578ULL,0)
#define INVENTORY_VTABLE 0x143652988ULL
#define NATIVE_SET ((byte (*)(Obj,const char*,u32))0x1409e1620ULL)
#define NATIVE_BODY ((byte (*)(Obj,const char*,u32,const Guid*))0x1409e18e0ULL)
#define NATIVE_APPEARANCE ((byte (*)(Obj,const char*,const Guid*))0x1409e1c40ULL)
#define G(p) FIELD(Guid,p,0)

static int same(Guid a,Guid b) {
    return a.a==b.a && a.b==b.b && a.c==b.c && a.d==b.d;
}
static int present(Guid a) {return (a.a|a.b|a.c|a.d)!=0;}
static int text_equal(const char *a,const char *b) {
    for(u32 i=0;i<48;i++){
        if(a[i]!=b[i]) return 0;
        if(!a[i]) return 1;
    }
    return 0;
}
/* Append only. Disk numbers are indexes into this exact list. */
static const char fields[][48]={
    "UISoldierWeaponSlot_Primary","UISoldierWeaponSlot_Secondary",
    "UISoldierWeaponSlot_GadgetOne","UISoldierWeaponSlot_GadgetTwo",
    "UISoldierWeaponSlot_Grenade","UISoldierWeaponSlot_Melee",
    "UISoldierWeaponAppearanceSlot_Optics","UISoldierWeaponAppearanceSlot_Receiver",
    "UISoldierWeaponAppearanceSlot_Stock","UISoldierWeaponAppearanceSlot_BarrelHandguard",
    "UISoldierWeaponAppearanceSlot_Muzzle","UISoldierWeaponAppearanceSlot_Sights",
    "UISoldierWeaponAppearanceSlot_Magazine","UISoldierWeaponAppearanceSlot_RearGrip",
    "UISoldierWeaponAppearanceSlot_Charm","UISoldierWeaponAppearanceSlot_Special",
    "UISoldierBodySlot_Body","UISoldierAppearanceSetSlot_Set",
    "UISoldierAppearanceSlot_Head","UISoldierAppearanceSlot_Helmet",
    "UISoldierAppearanceSlot_Torso","UISoldierAppearanceSlot_Pants",
    "UISoldierSlot_Assault","UISoldierSlot_Medic","UISoldierSlot_Support","UISoldierSlot_Scout",
    "UIWeaponAppearanceSet"
};
#define NF (sizeof(fields)/sizeof(fields[0]))
static u32 field_number(const char *name) {
    for(u32 i=0;i<NF;i++) if(text_equal(name,fields[i])) return i;
    return NF;
}
static int lock_profile(void) {
    return !__atomic_exchange_n(&profile_stats.busy,1,__ATOMIC_ACQUIRE);
}
static void release(void) {__atomic_store_n(&profile_stats.busy,0,__ATOMIC_RELEASE);}
static int valid_choice(const Choice *c) {
    if(!present(c->owner)) return 0;
    if(c->slot>=TALENT && c->slot<TALENT+7)
        return (!present(c->target) && !c->kind) ||
               (present(c->target) && c->kind>0 && c->kind<=1000000);
    if(c->slot>=SET) return (c->slot==SET+17 || c->slot==SET+26) && !c->kind;
    u32 slot=c->slot;
    if(slot>=BODY) slot-=BODY;
    return slot<NF && ((c->kind<3 && present(c->target)) ||
                           (c->kind==CLEAR && !present(c->target)));
}
static u32 bytes(Profile *p) { return 16 + p->count*sizeof(Choice); }
static u32 checksum(Profile *p) {
    p->check=0;
    return fingerprint((u64)p,bytes(p));
}
static int valid(Profile *p,u64 size) {
    if(size<16 || p->magic!=0x36475054 || !p->generation ||
       !p->count || p->count>MAX_CHOICES || size!=bytes(p)) return 0;
    u32 h=p->check;
    if(checksum(p)!=h) return 0;
    p->check=h;
    for(u32 i=0;i<p->count;i++) if(!valid_choice(p->choices+i)) return 0;
    return 1;
}
static int paths(void) {
    static const Wide dir[]=L"\\TONGA\\Profiles";
    static const Wide name[]=L"\\LoadoutV6-A.bin";
    u32 n=GetEnvironmentVariableW(L"APPDATA",local.path,512);
    if(!n || n>=460) return 0;
    for(u32 i=0;i<sizeof(dir)/2;i++) local.path[n+i]=dir[i];
    if(!CreateDirectoryW(local.path,0) && GetLastError()!=183) return 0;
    n+=sizeof(dir)/2-1;
    for(u32 i=0;i<sizeof(name)/2;i++) local.path[n+i]=name[i];
    local.pos=n+11;
    return local.path[local.pos]=='A';
}
/* 0 missing, -1 corrupt, -2 inaccessible. Never truncate the current bank. */
static int read_bank(u32 bank,Profile *p) {
    local.path[local.pos]=(Wide)('A'+bank);
    void *fp=_wfopen(local.path,L"rb");
    if(!fp) return *_errno()==2?0:-2;
    u64 size=fread(p,1,sizeof(*p),fp);
    byte extra;
    u64 more=fread(&extra,1,1,fp);
    if(fclose(fp)) return -2;
    return !more && valid(p,size)?1:-1;
}
static void use_other(void) {
    Obj src=(Obj)&local.other,dst=(Obj)&local.active;
    for(u32 i=0;i<bytes(&local.other);i++) dst[i]=src[i];
}
static int load_profile(void) {
    if(local.loaded) return 1;
    if(!paths()) {profile_stats.failures++;return 0;}
    int a=read_bank(0,&local.active), b=read_bank(1,&local.other);
    if(a==-2 || b==-2 || (a!=1 && b!=1 && (a||b))) {
        profile_stats.failures++;
        return 0;
    }
    if(b==1 && (a!=1 || local.other.generation>local.active.generation)){
        use_other();local.bank=1;
    } else if(!a && !b) {
        local.active.magic=0x36475054;
        local.active.count=local.active.generation=0;
        local.bank=1;
    } else local.bank=0;
    local.loaded=1;
    profile_stats.load=1+(a==1 || b==1);
    profile_stats.entries=local.active.count;
    return 1;
}
static void commit(void) {
    Profile *p=&local.active;
    if(!local.dirty || !p->count) return;
    if(p->generation==0xffffffffu){profile_stats.failures++;return;}
    u32 bank=local.bank^1;
    local.path[local.pos]=(Wide)('A'+bank);
    p->generation++;
    p->check=checksum(p);
    u32 size=bytes(p);
    void *fp=_wfopen(local.path,L"wb");
    if(fp) {
        u64 written=fwrite(p,1,size,fp);
        int closed=fclose(fp);
        if(!closed && written==size && read_bank(bank,&local.other)==1 &&
           local.other.generation==p->generation && local.other.check==p->check){
            local.bank=bank;local.dirty=0;profile_stats.writes++;return;
        }
    }
    profile_stats.failures++;
}
static void remember(Choice item) {
    if(!valid_choice(&item)) return;
    Profile *p=&local.active;
    u32 i=0;
    while(i<p->count && !(same(p->choices[i].owner,item.owner) &&
                           p->choices[i].slot==item.slot)) i++;
    if(i==MAX_CHOICES){profile_stats.failures++;return;}
    Choice *c=p->choices+i;
    if(i==p->count) profile_stats.entries=++p->count;
    else if(c->kind==item.kind && same(c->target,item.target) && same(c->extra,item.extra)) return;
    c->extra=item.extra;
    c->owner=item.owner;c->target=item.target;c->slot=item.slot;c->kind=item.kind;
    local.dirty=1;
}
/* Each sorted entry begins with a temporary ID and padding. At +8 is the
   game object. Its first GUID identifies the asset, the second the instance. */
static int group(Group *g,Obj v,u32 offset,u32 step,u32 limit) {
    u64 lo=FIELD(u64,v,offset),hi=FIELD(u64,v,offset+8);
    if(hi<lo || (lo&7) || (hi>lo && lo<65536) || hi>0x7fffffffffffULL ||
       (hi-lo)%step || (hi-lo)/step>limit) return 0;
    g->begin=(Obj)lo;g->step=step;g->count=(u32)((hi-lo)/step);
    return 1;
}
static int inventory(Inventory *out,Obj v) {
    Obj m=MANAGER;
    return m && v==m+0x108 && FIELD(u64,m,0)==0x143686e40ULL &&
        FIELD(u64,v,0)==INVENTORY_VTABLE &&
        group(out->groups,v,8,64,65536) &&
        group(out->groups+1,v,48,1720,4096) &&
        group(out->groups+2,v,88,80,4096) && out->groups[1].count;
}
static Obj by_id(Inventory *inv,u32 id) {
    u32 t=id>>24;
    if(t>2) return 0;
    Group g=inv->groups[t];
    u32 lo=0,hi=g.count;
    while(lo<hi){
        u32 mid=(lo+hi)/2;
        Obj row=g.begin+mid*g.step;
        u32 key=WORD(row,0);
        if(key==id) return WORD(row,48)==id?row+8:0;
        if(key<id) lo=mid+1;else hi=mid;
    }
    return 0;
}
static Obj unique(Group g,Guid key) {
    Obj found=0;
    for(u32 i=0;i<g.count;i++){
        Obj row=g.begin+i*g.step;
        if(!same(G(row+16),key)) continue;
        if(found || WORD(row,0)!=WORD(row,48)) return 0;
        found=row+8;
    }
    return found;
}
static Obj slot_of(Obj item,const char *key) {
    u32 n=WORD(item,0x2a8);
    if(n<=12) for(u32 i=0;i<n;i++){
        Obj f=item+0x38+i*52;
        if(text_equal((const char*)f,key)) return f;
    }
    return 0;
}
static Obj body_field(Obj item,const char *key) {
    u32 n=WORD(item,0x444);
    if(n<=5) for(u32 i=0;i<n;i++){
        Obj f=item+0x2f0+i*68;
        if(text_equal((const char*)f,key)) return f;
    }
    return 0;
}
static void save_field(Obj v,u32 id,const char *key,u32 value,const Guid *body) {
    Inventory inv;
    if(!key || id>>24!=1 || !inventory(&inv,v)) return;
    u32 slot=field_number(key);
    Obj item=by_id(&inv,id);
    if(!item || slot==NF) {profile_stats.skips++;return;}
    Obj f=body?body_field(item,key):slot_of(item,key);
    if(!f || WORD(f,48)!=value) return; /* original setter declined */
    Choice c;
    c.owner=G(item+8);c.slot=slot+(body?BODY:0);
    c.extra=body?G(f+52):(Guid){0};
    if(body && !same(*body,c.extra)) return;
    if(value==0xffffffffu){
        c.target=(Guid){0};c.kind=CLEAR;
    } else {
        Obj target=by_id(&inv,value);
        if(!target || target==item){profile_stats.skips++;return;}
        c.target=G(target+8);c.kind=value>>24;
    }
    if(!load_profile()) return;
    remember(c);
    commit();
}
static void save_set(Obj v,u32 id,const char *key,const Guid *value) {
    Inventory inv;
    if(!key || !value || id>>24!=1 || !inventory(&inv,v)) return;
    u32 slot=field_number(key);
    Obj owner=by_id(&inv,id);
    if(!owner || (slot!=17 && slot!=26) || WORD(owner,0x2ec)!=1 ||
       !text_equal((const char*)owner+0x2ac,key) || !same(G(owner+0x2dc),*value)) return;
    if(!load_profile()) return;
    Choice c={G(owner+8),*value,SET+slot,0,{0}};
    remember(c);
    commit();
}
static void save_talent(Obj provider,int reset) {
    Inventory inv;
    if(!provider || provider!=PROVIDER || PTR(provider,32)!=MANAGER ||
       !MANAGER || !inventory(&inv,MANAGER+0x108)) return;
    Obj weapon=current_talent_item;
    Group g=inv.groups[1];
    /* Tonga may retain a stale pointer after a reload. Never dereference it. */
    for(u32 i=0;i<g.count;i++){
        Obj obj=g.begin+i*g.step+8;
        if(obj!=weapon) continue;
        if(WORD(obj,40)!=WORD(obj,-8) || !load_profile()) return;
        for(u32 tier=0;tier<7;tier++){
            Obj entry=obj+0x448+tier*24;
            if(WORD(entry,0)!=tier+1 || !WORD(entry,20)) continue;
            Guid pick=G(entry+4);
            if(!present(pick) && !reset) continue;
            Choice c={G(obj+8),pick,TALENT+tier,present(pick)?WORD(entry,20):0,{0}};
            remember(c);
        }
        commit();
        return;
    }
}
static int apply(Inventory *inv,const Choice *c) {
    Obj owner=unique(inv->groups[1],c->owner);
    if(!owner || WORD(owner,40)>>24!=1) return 0;
    if(c->slot>=SET){
        if(!present(c->target) || WORD(owner,0x2ec)) return 1;
        if(!NATIVE_APPEARANCE(owner,fields[c->slot-SET],&c->target)) return 0;
        profile_stats.applied++;
        return 1;
    }
    if(c->slot>=TALENT && c->slot<BODY){
        if(!c->kind) return 1;
        u32 tier=c->slot-TALENT;
        Obj entry=owner+0x448+24*tier;
        if(WORD(entry,0)!=tier+1 || WORD(entry,20)!=c->kind) return 0;
        if(!present(G(entry+4))) {
            G(entry+4)=c->target;
            profile_stats.skills++;
        }
        return 1;
    }
    int body=c->slot>=BODY;
    const char *key=fields[body?c->slot-BODY:c->slot];
    Obj old=body?body_field(owner,key):slot_of(owner,key);
    if(old) return 1; /* this room already has a selection */
    if(c->kind==CLEAR) return 1;
    if(body?WORD(owner,0x444)>=5:WORD(owner,0x2a8)>=12) return 0;
    Obj target=unique(inv->groups[c->kind],c->target);
    if(!target || target==owner || WORD(target,40)>>24!=c->kind) return 0;
    /* Use BFV's inner metadata setter. Do not queue a network save. */
    if(body){
        if(!NATIVE_BODY(owner,key,WORD(target,40),&c->extra)) return 0;
    } else if(!NATIVE_SET(owner,key,WORD(target,40))) return 0;
    profile_stats.applied++;
    return 1;
}
static void restore(Obj provider) {
    Inventory inv;
    Obj m=MANAGER;
    if(!m || !provider || provider!=PROVIDER || PTR(provider,32)!=m ||
       !inventory(&inv,m+0x108)) {profile_stats.invalid++;return;}
    if(!load_profile()) return;
    for(u32 i=0;i<local.active.count;i++){
        if(!apply(&inv,local.active.choices+i)) profile_stats.skips++;
    }
    if(local.dirty) commit();
}

typedef u64 (*Update)(Obj,u32,const char*,u32);
typedef u64 (*Refresh)(Obj,Obj,byte);
typedef u64 (*Rebuild)(Obj);
u64 profile_change(Obj v,u32 id,const char *key,u32 value){
    Update next=(Update)resolve_original((Receive)profile_change,0);
    if(!next || next==profile_change) return 0;
    u64 result=next(v,id,key,value);
    if(lock_profile()){
        profile_stats.changes++;
        save_field(v,id,key,value,0);
        release();
    }
    return result;
}
typedef u64 (*BodyUpdate)(Obj,u32,const char*,u32,const Guid*);
typedef u64 (*SetUpdate)(Obj,u32,const char*,const Guid*);
u64 profile_body(Obj v,u32 id,const char *key,u32 value,const Guid *body){
    BodyUpdate next=(BodyUpdate)resolve_original((Receive)profile_body,0);
    if(!next || next==profile_body) return 0;
    u64 result=next(v,id,key,value,body);
    if(body && lock_profile()){
        profile_stats.changes++;
        save_field(v,id,key,value,body);
        release();
    }
    return result;
}
u64 profile_set(Obj v,u32 id,const char *key,const Guid *value){
    SetUpdate next=(SetUpdate)resolve_original((Receive)profile_set,0);
    if(!next || next==profile_set) return 0;
    u64 result=next(v,id,key,value);
    if(lock_profile()){
        profile_stats.changes++;
        save_set(v,id,key,value);
        release();
    }
    return result;
}
u64 profile_talent(Obj provider,Obj item,byte changed){
    Refresh next=(Refresh)resolve_original((Receive)profile_talent,0);
    if(!next || next==profile_talent) return 0;
    u64 result=next(provider,item,changed);
    if(changed && lock_profile()){
        profile_stats.refreshes++;
        save_talent(provider,__builtin_return_address(0)==&reset_return);
        release();
    }
    return result;
}
u64 profile_rebuild(Obj provider){
    Rebuild next=(Rebuild)resolve_original((Receive)profile_rebuild,0);
    if(!next || next==profile_rebuild) return 0;
    if(lock_profile()){
        profile_stats.rebuilds++;
        restore(provider);
        release();
    }
    return next(provider);
}
static void profile_start(void){
    if(!verified_profile()) {profile_stats.registered=2;return;}
    register_hook((Receive)0x1409e1710ULL,(Receive)profile_change);
    register_hook((Receive)0x140abb970ULL,(Receive)profile_rebuild);
    register_hook((Receive)0x140abf290ULL,(Receive)profile_talent);
    register_hook((Receive)0x1409e19e0ULL,(Receive)profile_body);
    register_hook((Receive)0x1409e1d40ULL,(Receive)profile_set);
    profile_stats.registered=1;
}
