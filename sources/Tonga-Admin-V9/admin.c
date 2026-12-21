/* Only local-host admin commands. Existing UI, command parser and player lookup stay intact. */
typedef unsigned char B;
typedef unsigned int U;
typedef unsigned long long Q;
typedef B *P;
#define FIELD(t,p,o) (*(t *)((P)(p)+(o)))
#define GET(x) __atomic_load_n(&(x),__ATOMIC_ACQUIRE)
#define SET(x,v) __atomic_store_n(&(x),(v),__ATOMIC_RELEASE)
#define INC(x) __atomic_add_fetch(&(x),1,__ATOMIC_RELAXED)
extern P volatile local_server,root,bot_first,bot_end,bot_manager;
extern Q v8_update(void);
extern Q enqueue(P,const char *);
extern void drain(P);
extern Q set_team(P,U);
extern void squad(P);
typedef struct { U flag,id; P player,manager; } Pending;
struct Stats {
    U tag,requests,drains,changes,failed,nulls,marked,stale,full,wake;
    Pending pending[4];
};
struct Stats admin={.tag=0x394d4441};
Q admin_request(P owner,const char *name){
    if(!owner||!name||!*name)return 0;
    Q result=enqueue(owner,name);
    INC(admin.requests);
    SET(admin.wake,1);
    return result;
}
/* No roster mutation from the command callback. Only remember the already
   matched player's identity, never a name or a connection as bot evidence. */
P connection(P network,P player){
    P result=((P (*)(P,P))0x1418b9910ULL)(network,player);
    if(result)return result;
    INC(admin.nulls);
    P manager=bot_manager;
    if(!local_server||!manager||!player)return 0;
    for(U i=0;i<4;i++){
        Pending *r=&admin.pending[i];
        U expected=0;
        if(!__atomic_compare_exchange_n(&r->flag,&expected,1,0,__ATOMIC_ACQ_REL,__ATOMIC_RELAXED))continue;
        r->player=player;
        r->manager=manager;
        r->id=FIELD(U,player,0x1d60);
        SET(r->flag,2);
        return 0;
    }
    INC(admin.full);
    return 0;
}
static int mark(P manager,Pending *r){
    if(!manager||manager!=r->manager||manager!=bot_manager)return 0;
    P start=bot_first,end=bot_end;
    Q bytes=(Q)end-(Q)start;
    if(!start||bytes>256*40||bytes%40)return 0;
    P *a=FIELD(P*,manager,0x2b0),*b=FIELD(P*,manager,0x2b8);
    if(!a||(Q)b-(Q)a>256*8||((Q)b-(Q)a)%8)return 0;
    for(;a!=b;a++){
        P player=*a;
        if(!player||player!=r->player)continue;
        if(FIELD(U,player,0x1d60)!=r->id)return 0;
        for(P rec=start;rec!=end;rec+=40){
            if(FIELD(P,rec,0)!=player)continue;
            /* Existing PlayerManager.DeletePlayer deferred flag. Next server
               step checks creation tick and runs the original disposal path. */
            FIELD(B,rec,0x24)=1;
            return 1;
        }
        return 0;
    }
    return 0;
}
Q admin_update(void){
    Q result=v8_update();
    if(!GET(admin.wake)&&!GET(admin.pending[0].flag)&&!GET(admin.pending[1].flag)&&
       !GET(admin.pending[2].flag)&&!GET(admin.pending[3].flag))return result;
    P world=local_server?FIELD(P,0x144769960ULL,0):0;
    P manager=world?FIELD(P,world,0x60):0;
    for(U i=0;i<4;i++){
        Pending *r=&admin.pending[i];
        if(GET(r->flag)!=2)continue;
        if(mark(manager,r))INC(admin.marked);else INC(admin.stale);
        SET(r->flag,0);
    }
    if(manager&&root&&__atomic_exchange_n(&admin.wake,0,__ATOMIC_ACQ_REL)){
        P owner=FIELD(P,root,0x58);
        /* Native drain swaps the queue under its own mutex. A tick message
           that already consumed a request cannot toggle it again. */
        if(owner&&GET(FIELD(Q,owner,0x300))){
            INC(admin.drains);
            drain(owner);
        }
    }
    return result;
}
Q admin_team(P player,U dest){
    if(!player||dest<1||dest>2)return 0;
    U old=FIELD(U,player,0x1c48);
    if(old<1||old>2||old==dest)return 0;
    Q result=set_team(player,dest);
    if(FIELD(U,player,0x1c48)==dest){
        INC(admin.changes);
        if(local_server&&FIELD(P,0x144769960ULL,0))squad(player);
    }else INC(admin.failed);
    return result;
}
