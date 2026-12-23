/* Finite byte protocol and complete Linux map parser; no syscalls or execution.
 * The native owner and host controls consume this exact parser.
 */
#ifndef HIA_ARM64_STATIC_EXECUTION_WIRE_H
#define HIA_ARM64_STATIC_EXECUTION_WIRE_H
typedef __UINT64_TYPE__ hia_u64;
typedef __UINT32_TYPE__ hia_u32;
typedef __SIZE_TYPE__ hia_size;
#define HIA_REQUEST_BYTES 136U
#define HIA_FINAL_LIMIT 262144U
#define HIA_CASE_LIMIT 64U
#define HIA_STACK_BYTES 65536U
#define HIA_RX_ALIGNMENT 65536U
#define HIA_RX_LIMIT 131072U
#define HIA_MAPS_LIMIT 131072U
/* Android-specific unnamed executable memfd: exact six seals and kernel mode. */
#define HIA_MEMFD_SEALS 63U
#define HIA_MEMFD_MODE 0100777U
struct hia_static_request {
    hia_u64 final_bytes, segment, offset, address, file_bytes, map_bytes;
    hia_u64 entry_offset, function_bytes, parameters, result_bits, cases;
};
static inline hia_u64 hia_u64le(const unsigned char *p) {
    hia_u64 n = 0;
    for (unsigned i = 0; i != 8; ++i) n |= (hia_u64)p[i] << (i * 8);
    return n;
}
static inline hia_u32 hia_u32le(const unsigned char *p) {
    return (hia_u32)p[0] | ((hia_u32)p[1] << 8) |
           ((hia_u32)p[2] << 16) | ((hia_u32)p[3] << 24);
}
static inline unsigned hia_u16le(const unsigned char *p) {
    return (unsigned)p[0] | ((unsigned)p[1] << 8);
}
static inline void hia_put64(unsigned char *p, hia_u64 n) {
    for (unsigned i = 0; i != 8; ++i) p[i] = (unsigned char)(n >> (i * 8));
}
static inline int hia_bytes_equal(const unsigned char *a, const unsigned char *b, hia_size n) {
    for (hia_size i = 0; i < n; ++i) if (a[i] != b[i]) return 0;
    return 1;
}
static inline int hia_static_header(const unsigned char *p, hia_size n,
                                    struct hia_static_request *r) {
    static const unsigned char magic[8] = {'H','I','A','A','S','X','1',0};
    if (n != HIA_REQUEST_BYTES || !hia_bytes_equal(p, magic, 8)) return 0;
    r->final_bytes = hia_u64le(p+8); r->segment = hia_u64le(p+16);
    r->offset = hia_u64le(p+24); r->address = hia_u64le(p+32);
    r->file_bytes = hia_u64le(p+40); r->map_bytes = hia_u64le(p+48);
    r->entry_offset = hia_u64le(p+56); r->function_bytes = hia_u64le(p+64);
    r->parameters = hia_u64le(p+72); r->result_bits = hia_u64le(p+80);
    r->cases = hia_u64le(p+88);
    unsigned nonzero_nonce = 0;
    for (unsigned i=104; i<136; ++i) nonzero_nonce |= p[i];
    return nonzero_nonce && r->final_bytes >= HIA_RX_ALIGNMENT && r->final_bytes <= HIA_FINAL_LIMIT &&
        r->segment < 32 && r->offset == 0 && r->address == 0x400000 &&
        r->file_bytes > 0 && r->file_bytes <= HIA_RX_LIMIT &&
        r->map_bytes == ((r->file_bytes+HIA_RX_ALIGNMENT-1)/HIA_RX_ALIGNMENT)*HIA_RX_ALIGNMENT &&
        r->map_bytes <= r->final_bytes && r->parameters <= 6 &&
        (r->result_bits == 8 || r->result_bits == 32 || r->result_bits == 64) &&
        r->cases > 0 && r->cases <= HIA_CASE_LIMIT && hia_u64le(p+96) == 0 &&
        r->function_bytes > 0 && r->function_bytes <= r->file_bytes &&
        r->entry_offset % 4 == 0 && r->function_bytes % 4 == 0 &&
        r->entry_offset <= r->file_bytes - r->function_bytes;
}
static inline int hia_static_elf(const unsigned char *p, hia_size n,
                                 const struct hia_static_request *r) {
    static const unsigned char magic[16] = {127,'E','L','F',2,1,1,0,0,0,0,0,0,0,0,0};
    if (n != r->final_bytes || n < 64 || !hia_bytes_equal(p,magic,16) ||
        hia_u16le(p+16)!=2 || hia_u16le(p+18)!=183 || hia_u32le(p+20)!=1 ||
        hia_u32le(p+48)!=0 || hia_u16le(p+52)!=64 || hia_u16le(p+54)!=56) return 0;
    hia_u64 off=hia_u64le(p+32), count=hia_u16le(p+56);
    if (off<64 || off%8 || !count || count>32 || r->segment>=count ||
        off>n || count*56>n-off) return 0;
    const unsigned char *s=p+off+r->segment*56;
    return hia_u32le(s)==1 && hia_u32le(s+4)==5 && hia_u64le(s+8)==r->offset &&
        hia_u64le(s+16)==r->address && hia_u64le(s+24)==r->address &&
        hia_u64le(s+32)==r->file_bytes && hia_u64le(s+40)==r->file_bytes &&
        hia_u64le(s+48)==HIA_RX_ALIGNMENT;
}
static inline int hia_static_cases(const unsigned char *p, hia_size n,
                                   const struct hia_static_request *r) {
    if (n != r->cases*56) return 0;
    for (hia_size i=0;i<r->cases;++i) {
        for (hia_size j=r->parameters;j<6;++j)
            if (hia_u64le(p+i*56+j*8)) return 0;
        if (r->result_bits<64 && hia_u64le(p+i*56+48)>>r->result_bits) return 0;
    }
    return 1;
}
static inline int hia_static_statx(const unsigned char *p,hia_size n,
    hia_u64 file_bytes,hia_u64 uid,hia_u64 gid) {
    /* TYPE/MODE/NLINK/UID/GID/CTIME/MTIME/INO/SIZE must be known. */
    return n==256&&(hia_u32le(p)&0x3df)==0x3df&&hia_u32le(p+16)==0&&
        hia_u32le(p+20)==uid&&hia_u32le(p+24)==gid&&hia_u16le(p+28)==HIA_MEMFD_MODE&&
        hia_u64le(p+32)!=0&&hia_u64le(p+40)==file_bytes;
}
static inline int hia_static_authorization_prefix(const unsigned char *p,hia_size n) {
    static const unsigned char go[16]={'H','I','A','_','A','R','M','6','4','_','G','O','_','V','1','\n'};
    return n==sizeof(go)&&hia_bytes_equal(p,go,n);
}
static inline int hia_static_authorization_chunk(const unsigned char *request,hia_size total,
    hia_size at,const unsigned char *p,hia_size n) {
    return n>0&&at<total&&n<=total-at&&hia_bytes_equal(request+at,p,n);
}
static inline int hia_number(const char **p,const char *end,unsigned base,hia_u64 *out) {
    const char *at=*p; hia_u64 n=0; unsigned digits=0;
    while(at<end) {
        unsigned v;
        if(*at>='0'&&*at<='9')v=(unsigned)(*at-'0');
        else if(base==16&&*at>='a'&&*at<='f')v=(unsigned)(*at-'a'+10);
        else break;
        if(v>=base || ++digits>(base==16?16U:20U) || n>((hia_u64)-1-v)/base)return 0;
        n=n*base+v;++at;
    }
    if(!digits)return 0;
    *p=at;*out=n;return 1;
}
static inline int hia_space(const char **p,const char *end) {
    const char *at=*p; if(at==end||*at!=' ')return 0;
    while(at<end&&*at==' ')++at;
    *p=at;return 1;
}
static inline int hia_checked_maps(const char *raw,hia_size n,
    hia_u64 major,hia_u64 minor,hia_u64 inode,hia_u64 start,hia_u64 map_bytes,int stack) {
    if(!n||n>HIA_MAPS_LIMIT||!start||start%16||map_bytes>(hia_u64)-1-start||
       (stack?(major||minor||inode||map_bytes!=HIA_STACK_BYTES):
              (!inode||start!=0x400000||(map_bytes!=HIA_RX_ALIGNMENT&&map_bytes!=HIA_RX_LIMIT))))return 0;
    const char *p=raw,*end=raw+n;hia_u64 previous=0,cursor=0;
    const hia_u64 finish=start+map_bytes;
    while(p<end) {
        hia_u64 lo,hi,offset,ma,mi,ino;char perms[4];
        if(!hia_number(&p,end,16,&lo)||p==end||*p++!='-'||
           !hia_number(&p,end,16,&hi)||lo<previous||lo>=hi||!hia_space(&p,end)||end-p<5)return 0;
        for(unsigned i=0;i<4;++i)perms[i]=*p++;
        if((perms[0]!='r'&&perms[0]!='-')||(perms[1]!='w'&&perms[1]!='-')||
           (perms[2]!='x'&&perms[2]!='-')||(perms[3]!='p'&&perms[3]!='s')||
           !hia_space(&p,end)||!hia_number(&p,end,16,&offset)||!hia_space(&p,end)||
           !hia_number(&p,end,16,&ma)||p==end||*p++!=':'||
           !hia_number(&p,end,16,&mi)||!hia_space(&p,end)||!hia_number(&p,end,10,&ino))return 0;
        if(p==end||(*p!=' '&&*p!='\n'))return 0;
        while(p<end&&*p!='\n'){if(!*p)return 0;++p;}
        if(p==end)return 0;
        ++p;previous=hi;
        int same=ma==major&&mi==minor&&ino==inode;
        if(!stack&&same&&perms[2]=='x'&&(lo<start||hi>finish))return 0;
        if(hi<=start||lo>=finish)continue;
        hia_u64 left=lo>start?lo:start,right=hi<finish?hi:finish;
        if(left!=start+cursor||right<=left||!same||perms[0]!='r'||
           perms[1]!=(stack?'w':'-')||perms[2]!=(stack?'-':'x')||perms[3]!='p'||
           (stack?offset!=0:(offset>(hia_u64)-1-(left-lo)||offset+left-lo!=cursor)))return 0;
        cursor+=right-left;
    }
    return cursor==map_bytes;
}
static inline int hia_static_maps(const char *raw,hia_size n,
    hia_u64 major,hia_u64 minor,hia_u64 inode,hia_u64 map_bytes) {
    return hia_checked_maps(raw,n,major,minor,inode,0x400000,map_bytes,0);
}
static inline int hia_static_stack_maps(const char *raw,hia_size n,hia_u64 address,hia_u64 bytes) {
    return hia_checked_maps(raw,n,0,0,0,address,bytes,1);
}
#endif
