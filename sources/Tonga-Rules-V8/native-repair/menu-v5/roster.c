/* Tonga offline roster compatibility, for the two verified BFV replacement
 * widgets only. No inventory creation, permission/offer edits or cached rows.
 * A remote lookup can fail AFTER BFV computed the local list. The failed
 * callback resets even locally valid results. Use BFV's own filter again on
 * the CURRENT bound input and only publish a nonempty native result.
 */
typedef unsigned char byte;
typedef unsigned int u32;
typedef unsigned long long u64;
typedef byte *Obj;
typedef void (*Receive)(Obj, Obj);
extern Receive resolve_original(Receive, void *);
extern void register_hook(Receive, Receive);
extern byte enable_hooks(void);

#define FIELD(t,obj,off) (*(t *)((Obj)(obj)+(off)))
#define PTR(obj,off) FIELD(Obj,obj,off)
#define TYPE(obj) FIELD(u64,obj,8)
#define WORD(obj,off) FIELD(u32,obj,off)
#define BYTE(obj,off) FIELD(byte,obj,off)
#define WEAPONS 0x144d77420ULL
#define APPEARANCES 0x144d7c4a0ULL
#define OFFER_FAILURE 0x144c6c930ULL
#define OFFER_SUCCESS 0x144c6c9b0ULL
#define ORIGINAL_RECEIVE ((Receive)0x140bc80c0ULL)
#define input_value ((Obj (*)(Obj,Obj))0x140569f30ULL)
#define native_filter ((void (*)(Obj,Obj))0x140bc8860ULL)
#define unsubscribe ((void (*)(Obj))0x140bcba80ULL)
#define publish ((void (*)(Obj,byte))0x140bce060ULL)

typedef struct {
    u32 failed, succeeded, invalid, empty, published, last_in, last_before, last_out;
} Counts;
typedef struct {
    u32 tag, version, init, enabled, calls, other, stale, no_original;
    Counts weapons, appearances;
} Stats;
volatile Stats menu_stats = {0x35524642, 5};
_Static_assert(sizeof(Stats)==96, "Unexpected stats layout");

/* A widget's bus owns the live connection. A standalone preview prefab uses a
 * different representation. Reject unknown bus references before reading IDs. */
static inline volatile Counts *screen(Obj entity) {
    if (FIELD(u64,entity,0)!=0x1436b0ad0ULL) return 0;
    Obj bus=PTR(entity,0x20), data=PTR(entity,0x28);
    if (!bus || !data || TYPE(data)!=0x144d7d720ULL) return 0;
    Obj ref=PTR(bus,0x68);
    if (!ref || ((u64)ref & 7) || FIELD(u64,ref,0)!=0x1439a0fc8ULL) return 0;
    Obj widget=PTR(ref,0x10);
    if (!widget || TYPE(widget)!=0x144d65330ULL) return 0;
    u64 list_type=FIELD(u64,entity,0x38);
    if (list_type!=FIELD(u64,entity,0x50)) return 0;
    if (list_type==WEAPONS && WORD(widget,0x18)==0x0a216add)
        return &menu_stats.weapons;
    if (list_type==APPEARANCES && WORD(widget,0x18)==0x0ac48675)
        return &menu_stats.appearances;
    return 0;
}

static inline u32 count(Obj list, u64 expected) {
    if (!list || TYPE(list)!=expected) return 0;
    Obj items=PTR(list,0x18);
    if (!items) return 0;
    u32 n=WORD(items,-4);
    return n<=65535 ? n : 0;
}

static inline int current(Obj e, Obj msg) {
    if (!(WORD(e,0x18)&8) || !BYTE(e,0x88)) return 0;
    u32 any=0;
    for (u32 i=0; i<16; i+=4) {
        u32 value=WORD(e,0x8c+i);
        if (value!=WORD(msg,0x18+i)) return 0;
        any |= value;
    }
    return any!=0;
}

void roster_receive(Obj e, Obj msg) {
    menu_stats.calls++;
    /* Ignore invalid lifecycle states exactly as the native receiver does. */
    if (!e || !msg || !(WORD(e,0x18)&8)) return;
    volatile Counts *s=screen(e);
    if (!s) {
        menu_stats.other++;
    } else if (!current(e,msg)) {
        menu_stats.stale++;
    } else if (TYPE(msg)==OFFER_SUCCESS) {
        s->succeeded++;
    } else if (TYPE(msg)==OFFER_FAILURE) {
        s->failed++;
        s->last_in=s->last_before=s->last_out=0;
        const u64 kind=FIELD(u64,e,0x38);
        if (BYTE(e,0x58) && PTR(e,0x40) && PTR(e,0xe0)) {
            Obj source=input_value(e+0x40,PTR(e,0x50));
            Obj dest=PTR(e,0x80);
            u32 n=count(source,kind);
            s->last_in=n;
            s->last_before=count(dest,kind);
            if (n && source!=dest && dest && TYPE(dest)==kind && current(e,msg)) {
                /* Same local filter as the success path. No successful network
                 * response is synthesized, and no remote data is cached. */
                native_filter(e,source);
                u32 result=count(PTR(e,0x80),kind);
                s->last_out=result;
                if (result && result<=n && current(e,msg)) {
                    unsubscribe(e);
                    s->published++;
                    publish(e,1);
                    return;
                }
                s->empty++;
            } else s->invalid++;
        } else s->invalid++;
    }
    Receive original=resolve_original(roster_receive,0);
    if (original && original!=roster_receive) original(e,msg);
    else menu_stats.no_original++;
}

/* Build-specific code fingerprints are generated from the recorded game.
 * Skip the feature on a mismatch, without disrupting Tonga's normal startup. */
static inline u32 fingerprint(u64 address, u32 size) {
    const volatile byte *p=(const volatile byte *)address;
    u32 h=2166136261u;
    for (u32 i=0; i<size; i++) h=(h^p[i])*16777619u;
    return h;
}
#include "fingerprints.h"
byte menu_start(byte skipped) {
    if (skipped) menu_stats.init=3;
    else if (!verified_game()) menu_stats.init=2;
    else {
        register_hook(ORIGINAL_RECEIVE,roster_receive);
        menu_stats.init=1;
    }
    byte enabled=enable_hooks();
    menu_stats.enabled=enabled;
    return enabled;
}

/* Match the existing Tonga registration routine's frame at its epilogue. */
__asm__(".text\n"
        ".globl menu_frame, init_body\n"
        ".seh_proc menu_frame\n"
        "menu_frame:\n"
        "pushq %rsi\n.seh_pushreg %rsi\n"
        "pushq %rbx\n.seh_pushreg %rbx\n"
        "subq $40, %rsp\n.seh_stackalloc 40\n.seh_endprologue\n"
        "init_body:\n"
        "movzbl %bl,%ecx\n"
        "callq menu_start\n"
        "movzbl %al,%eax\n"
        "addq $40,%rsp\npopq %rbx\npopq %rsi\nretq\n.seh_endproc\n");
