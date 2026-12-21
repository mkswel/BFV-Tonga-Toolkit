/* Local Tonga host. Use existing room settings dispatch and server update.
   No files, process handles, game hooks or separate UI are added here. */
typedef unsigned int U;
typedef unsigned long long Q;
typedef unsigned char B;
typedef B *Object;
#define AT(type,p,off) (*(type *)((Object)(p)+(off)))
#define GET(p) __atomic_load_n((p),__ATOMIC_ACQUIRE)
#define PUT(p,v) __atomic_store_n((p),(v),__ATOMIC_RELEASE)
#define INC(p) __atomic_add_fetch((p),1,__ATOMIC_RELAXED)
#define GAME_SET ((B (*)(Object,const char *,const char *,Q))0x14058e910ULL)
#define GAME_FIND ((Object (*)(Object,Q))0x14058db10ULL)
#define MANAGER AT(Object,0x1443d90f8ULL,0)
#define SERVER 0x144e88d60ULL
#define SYNC 0x144e65150ULL
#define BF 0x144d290a0ULL
enum {VEHICLE,TIME,DAMAGE,TICKETS,SOLDIER,N};
extern U timer_scale, ticket_scale;
extern Object volatile local_server;
extern Q load_settings(Object);
extern Q server_init(void);
extern Q server_step(void);
typedef union {U bits; float number;} Float;
typedef struct {
    U tag, loads, starts, checks, loading, busy, bad, missing;
    U wanted[N], received[N], fixed[N], last[N], rejected[N];
} Room;
#define NONE 0xffffffffu
Room room={.tag=0x38524754,.wanted={NONE,NONE,NONE,NONE,NONE},
           .last={NONE,NONE,NONE,NONE,NONE}};
static int same(const char *a,const char *b){
    while(*a && *a==*b){a++;b++;}
    return *a==*b;
}
static U field(const char *s){
    if(!s)return N;
    if(same(s,"Server.VehicleRespawnTimeScale"))return VEHICLE;
    if(same(s,"SyncedBFSettings.RoundTimeLimit"))return TIME;
    if(same(s,"SyncedGame.BulletDamageModifier"))return DAMAGE;
    if(same(s,"SyncedBFSettings.TicketCountScale"))return TICKETS;
    if(same(s,"Server.SoldierRespawnTimeScale"))return SOLDIER;
    return N;
}
/* Tonga serializes up to six fractional digits, using '.' even on locales
   with a decimal comma. Use the slider's own range, without clamping input. */
static U parse(U id,const char *p){
    if(!p)return NONE;
    U n=0,d=1,count=0;
    while(*p==' '||*p=='\t')p++;
    while(*p>='0'&&*p<='9'){
        if(++count>3)return NONE;
        n=n*10+(*p++-'0');
    }
    if(!count)return NONE;
    if(*p=='.'){
        p++;
        while(*p>='0'&&*p<='9'){
            if(d>=1000000)return NONE;
            n=n*10+(*p++-'0');d*=10;
        }
    }
    while(*p==' '||*p=='\t'||*p=='\r'||*p=='\n')p++;
    if(*p || n>d*(id==TIME?300u:3u))return NONE;
    return ((Float){.number=(float)n/(float)d}).bits;
}
static void adjust(U *dst,U bits,U i){
    if(GET(dst)!=bits){PUT(dst,bits);INC(&room.fixed[i]);}
}
/* Never multiply the result of another modifier. The two Tonga variables are
   distinct from BFV's fields. The timer input is in percent, not seconds. */
static void mirror(U id,U bits){
    if(id==TIME){
        Float val={.bits=bits};
        val.number/=100.0f;
        adjust(&timer_scale,val.bits,id);
    }else if(id==TICKETS)adjust(&ticket_scale,bits,id);
}
B room_command(Object mgr,const char *key,const char *value,Q flags){
    U i=field(key);
    U bits=i<N?parse(i,value):NONE;
    B ok=GAME_SET(mgr,key,value,flags);
    if(i<N){
        if(bits==NONE){INC(&room.bad);return ok;}
        if(!ok)INC(&room.rejected[i]);
        PUT(&room.wanted[i],bits);
        INC(&room.received[i]);
        if(local_server && mgr && mgr==MANAGER)mirror(i,bits);
    }
    return ok;
}
static Object settings(Object manager,Q type,Q table){
    Object p=GAME_FIND(manager,type);
    return p && AT(Q,p,0)==table?p:0;
}
static void apply(void){
    if(!local_server || GET(&room.loading))return;
    U any=0;
    for(U i=0;i<N;i++)any|=GET(&room.wanted[i])!=NONE;
    if(!any)return;
    if(__atomic_exchange_n(&room.busy,1,__ATOMIC_ACQUIRE))return;
    Object m=MANAGER;
    /* The native lookup divides by the registry's bucket count. A map
       transition may leave a manager without a fully initialized table. */
    if(!m || !AT(Object,m,0xa8) || !AT(U,m,0xb0))goto done;
    U gen=GET(&room.loads);
    Object server=settings(m,SERVER,0x14393b270ULL);
    Object sync=settings(m,SYNC,0x14391eb78ULL);
    Object bf=settings(m,BF,0x14376ab28ULL);
    if(!local_server || m!=MANAGER || GET(&room.loading) || gen!=GET(&room.loads))goto done;
    INC(&room.checks);
    for(U i=0;i<N;i++){
        U bits=GET(&room.wanted[i]);
        if(bits==NONE)continue;
        Object p;
        U offset;
        if(i==VEHICLE||i==SOLDIER){p=server;offset=i==VEHICLE?0xe8:0xec;}
        else if(i==DAMAGE){p=sync;offset=0x28;}
        else {p=bf;offset=i==TIME?0x24:0x20;mirror(i,bits);}
        if(!p){INC(&room.missing);continue;}
        U *dst=&AT(U,p,offset);
        adjust(dst,bits,i);
        room.last[i]=GET(dst);
    }
done:
    PUT(&room.busy,0);
}
Q room_load(Object self){
    INC(&room.loading);
    U old[N];
    for(U i=0;i<N;i++){
        old[i]=GET(&room.wanted[i]);
        PUT(&room.wanted[i],NONE);
        room.last[i]=NONE;
    }
    U generation=INC(&room.loads);
    Q result=load_settings(self);
    /* If a reload removes a line previously controlled by this host, return
       it to the UI default. Leave never-configured native options alone. */
    if(generation==GET(&room.loads)){
        for(U i=0;i<N;i++){
            U empty=NONE;
            if(old[i]!=NONE)__atomic_compare_exchange_n(&room.wanted[i],&empty,
                i==TIME?0x42c80000u:0x3f800000u,0,__ATOMIC_RELEASE,__ATOMIC_RELAXED);
        }
    }
    __atomic_sub_fetch(&room.loading,1,__ATOMIC_RELEASE);
    return result;
}
Q room_start(void){
    Q result=server_init();
    INC(&room.starts);
    apply();
    return result;
}
Q room_update(void){
    Q result=server_step();
    apply();
    return result;
}
