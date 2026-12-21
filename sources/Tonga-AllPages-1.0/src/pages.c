/* Specific to the Windows x64 BFV 1.0.0 server directory call.
   All HTTP, allocation and object destruction stay with the same launcher. */
#include <stdint.h>
#include <stddef.h>

#define PAGE_LIMIT 12
#define MAX_DATA (2u*1024*1024)
#define MAX_ROWS (100*PAGE_LIMIT)
typedef struct { union {char small[16]; char *ptr;}; size_t size,cap; } Text;
typedef struct {char head[32]; int status; char other[164]; Text body;} Response;
typedef struct {Response *value; uintptr_t unused[10];} Result;
typedef struct {uintptr_t slots[8];} Callback;
_Static_assert(offsetof(Response,body)==0xc8 && sizeof(Text)==32 && sizeof(Result)==88,"version");
typedef Result *(*Get)(void*,Result*,Text*,Callback*);
typedef struct {
    Get get;
    void *(*alloc)(size_t);
    void (*release)(void*,size_t);
    Text *(*assign)(Text*,const char*,size_t);
    void (*vectorFree)(void*);
    void (*listFree)(void*);
    void (*responseFree)(void*);
} Runtime;
static char *chars(Text *s) {return s->cap>15 ? s->ptr : s->small;}
typedef struct {const char *p,*end;} Span;
typedef struct {unsigned n, used,ids[MAX_ROWS]; char data[MAX_DATA];} Catalog;
static int ws(char c){return c==' '||c=='\r'||c=='\n'||c=='\t';}
static void skip(Span *s){while(s->p<s->end && ws(*s->p))++s->p;}
static int take(Span *s,char c){
    skip(s);
    if(s->p>=s->end||*s->p!=c)return 0;
    ++s->p;return 1;
}
static int same(Span s,const char *literal){
    while(s.p<s.end&&*literal&&*s.p==*literal){s.p++;literal++;}
    return s.p==s.end&&!*literal;
}
static int quoted(Span *s){
    if(!take(s,'"'))return 0;
    while(s->p<s->end){
        char ch=*s->p++;
        if(ch=='"')return 1;
        if((unsigned char)ch<32)return 0;
        if(ch=='\\'){
            if(s->p==s->end)return 0;
            ch=*s->p++;
            if(ch=='u'){
                for(int i=0;i<4;i++){
                    if(s->p==s->end)return 0;
                    ch=*s->p++;
                    if(!((ch>='0'&&ch<='9')||(ch>='a'&&ch<='f')||(ch>='A'&&ch<='F')))return 0;
                }
            }else if(ch!='"'&&ch!='\\'&&ch!='/'&&ch!='t'&&ch!='b'&&ch!='r'&&ch!='n'&&ch!='f')return 0;
        }
    }
    return 0;
}
static int digits(Span *s){
    const char *start=s->p;
    while(s->p<s->end&&*s->p>='0'&&*s->p<='9')s->p++;
    return start<s->p;
}
static int value(Span *s,int depth){
    skip(s);
    if(depth>24||s->p>=s->end)return 0;
    char c=*s->p;
    if(c=='"')return quoted(s);
    if(c=='['||c=='{'){
        ++s->p;char close=c=='['?']':'}';
        if(take(s,close))return 1;
        do{
            if(c=='{'&&(!quoted(s)||!take(s,':')))return 0;
            if(!value(s,depth+1))return 0;
        }while(take(s,','));
        return take(s,close);
    }
    if(c=='t'||c=='f'||c=='n'){
        const char *w=c=='t'?"true":c=='f'?"false":"null";
        while(*w)if(s->p==s->end||*s->p++!=*w++)return 0;
        return 1;
    }
    if(c=='-')s->p++;
    if(s->p<s->end&&*s->p=='0')s->p++;
    else if(!digits(s))return 0;
    if(s->p<s->end&&*s->p=='.'){s->p++;if(!digits(s))return 0;}
    if(s->p<s->end&&(*s->p=='E'||*s->p=='e')){
        s->p++;
        if(s->p<s->end&&(*s->p=='+'||*s->p=='-'))s->p++;
        if(!digits(s))return 0;
    }
    return 1;
}
static int field(Span obj,const char *name,Span *out){
    if(!take(&obj,'{'))return 0;
    do{
        skip(&obj); const char *start=obj.p;
        if(!quoted(&obj))return 0;
        Span k={start+1,obj.p-1};
        if(!take(&obj,':'))return 0;
        skip(&obj); start=obj.p;
        if(!value(&obj,0))return 0;
        if(same(k,name)){out->p=start;out->end=obj.p;return 1;}
    }while(take(&obj,','));
    return 0;
}
static unsigned number(Span obj,const char *name){
    Span item; if(!field(obj,name,&item))return 0;
    uint64_t n=0;
    while(item.p<item.end){
        unsigned digit=(unsigned)(*item.p++-'0');
        if(digit>9)return 0;
        n=n*10+digit;if(n>2147483647)return 0;
    }
    return (unsigned)n;
}
static int add(Catalog *list,const char *start,const char *end){
    size_t n=(size_t)(end-start);
    if(n>MAX_DATA-list->used)return 0;
    while(start<end)list->data[list->used++]=*start++;
    return 1;
}
/* Return -1 for a bad page, 0 for last, 1 for more. Caller commits whole pages. */
static int merge(Catalog *list,Response *r,unsigned page){
    if(!r||r->status!=200||r->body.size>MAX_DATA||!r->body.size)return -1;
    const char *p=chars(&r->body);
    Span root={p,p+r->body.size},check=root,meta,rows,more;
    if(!value(&check,0))return -1;
    skip(&check);
    if(check.p!=check.end||!field(root,"pagination",&meta)||number(meta,"page")!=page||
       !field(meta,"hasNext",&more)||(!same(more,"true")&&!same(more,"false"))||
       !field(root,"data",&rows)||!take(&rows,'['))return -1;
    unsigned count=0;
    if(!take(&rows,']')){
        do{
            skip(&rows);Span row={rows.p,0};
            if(++count>100||!value(&rows,0))return -1;
            row.end=rows.p;
            unsigned id=number(row,"id");
            if(!id)return -1;
            unsigned i=0;
            while(i<list->n&&list->ids[i]!=id)i++;
            if(i!=list->n)continue;
            if(list->n>=MAX_ROWS||list->used>=MAX_DATA-3)return -1;
            if(list->n)list->data[list->used++]=',';
            if(!add(list,row.p,row.end)||list->used>MAX_DATA-2)return -1;
            list->ids[list->n++]=id;
        }while(take(&rows,','));
        if(!take(&rows,']'))return -1;
    }
    return same(more,"true");
}
static void dispose(Runtime *rt,Result *r){
    rt->vectorFree((char*)r+0x28);
    rt->listFree((char*)r+0x18);
    if(r->value){rt->responseFree(r->value);rt->release(r->value,0x1d8);}
}
static Result *directory(Runtime *rt,void *client,Result *result,Text *path,Callback *cb){
    static const char initial[]="/v2/games/bfv/servers?page=1&pageSize=100";
    static const char prefix[]="{\"data\":[";
    static const char empty[]="{\"data\":[],\"pagination\":{\"total\":0}}";
    rt->get(client,result,path,cb);
    Response *first=result->value;
    if(!first||!same((Span){chars(path),chars(path)+path->size},initial))return result;
    Catalog *list=rt->alloc(sizeof(Catalog));
    if(!list)return result;
    list->n=0;list->used=0;
    add(list,prefix,prefix+sizeof(prefix)-1);
    int more=merge(list,first,1);
    if(more<0)rt->assign(&first->body,empty,sizeof(empty)-1);
    if(more==1){
        for(unsigned page=2;page<=PAGE_LIMIT&&more==1;page++){
            char next[sizeof(initial)+1];
            unsigned pos=0;
            while(initial[pos]!='='){next[pos]=initial[pos];pos++;}
            next[pos++]='=';
            unsigned suffix=pos+1;
            if(page>=10)next[pos++]=(char)('0'+page/10);
            next[pos++]=(char)('0'+page%10);
            while(initial[suffix])next[pos++]=initial[suffix++];
            next[pos]=0;
            Text path2; path2.ptr=next; path2.size=pos; path2.cap=sizeof(next)-1;
            Callback none; none.slots[7]=0;
            Result extra;
            unsigned n=list->n,used=list->used;
            rt->get(client,&extra,&path2,&none);
            more=merge(list,extra.value,page);
            dispose(rt,&extra);
            if(more<0){list->n=n;list->used=used;}
        }
        list->data[list->used++]=']';list->data[list->used++]='}';
        rt->assign(&first->body,list->data,list->used);
    }
    rt->release(list,sizeof(Catalog));
    return result;
}
#ifndef TEST
extern char __ImageBase;
Result *all_pages(void *client,Result *out,Text *path,Callback *cb){
    /* Offset between linked pages image and its final section in this exact launcher. */
    uintptr_t base=(uintptr_t)&__ImageBase-0x1a61000;
    Runtime rt;
    rt.get=(Get)(base+0x1e9be0);
    rt.alloc=(void *(*)(size_t))(base+0x48a724);
    rt.release=(void (*)(void*,size_t))(base+0x48a1c0);
    rt.assign=(Text *(*)(Text*,const char*,size_t))(base+0x194c10);
    rt.vectorFree=(void (*)(void*))(base+0x1912b0);
    rt.listFree=(void (*)(void*))(base+0x1bdc90);
    rt.responseFree=(void (*)(void*))(base+0x1bea90);
    return directory(&rt,client,out,path,cb);
}
#endif
