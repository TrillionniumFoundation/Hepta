/* Internal slot ABI test only. The address table is generated after exact
 * object comparison. The caller links a local-only section as one unit. */
typedef unsigned long word;
typedef unsigned char byte;
static const word offsets[] = { OFFSETS };
static const word signatures[] = { SIGNATURES };
extern const byte trial_subject[];
struct slot { word value, length; };
extern word invoke(const byte *, struct slot *);
__asm__(".text\n.p2align 2\n.type invoke,%function\ninvoke:\n"
        "mov x17,x0\nmov x0,x1\nmov x16,#127\nbr x17\n.size invoke,.-invoke\n");

static struct request {
    word id, read_size, write_size, count;
    struct slot args[4];
    byte data[32768];
} packet;
static struct response {
    word result;
    byte data[16384];
} reply;

static long transfer(word number, word handle, byte *where, word count) {
    register word op __asm__("x8") = number;
    register long fd __asm__("x0") = handle;
    register byte *location __asm__("x1") = where;
    register word length __asm__("x2") = count;
    __asm__ volatile("svc #0" : "+r"(fd) : "r"(location),"r"(length),"r"(op) : "memory","cc");
    return fd;
}

__attribute__((noreturn)) static void finish(word code) {
    register word op __asm__("x8") = 93;
    register word status __asm__("x0") = code;
    __asm__ volatile("svc #0" : : "r"(status),"r"(op) : "memory","cc");
    __builtin_unreachable();
}

__attribute__((noreturn)) void _start(void) {
    word total = 0;
    while (total < sizeof(packet)) {
        long got = transfer(63,0,((byte *)&packet)+total,sizeof(packet)-total);
        if (got < 0) finish(2);
        if (!got) break;
        total += (word)got;
    }
    if (packet.read_size > 16384 || packet.write_size > sizeof(reply.data)
        || packet.id >= sizeof(offsets)/sizeof(offsets[0]) || packet.count > 4
        || total != 96 + packet.read_size + packet.write_size) finish(3);
    for (word i=0; i<packet.write_size; i++)
        reply.data[i] = packet.data[packet.read_size+i];
    word shape = packet.count;
    for (word i=0; i<packet.count; i++) {
        struct slot *s = &packet.args[i];
        shape |= s->length << (8 + 2*i);
        if (s->length == 1) {
            s->value = (word)packet.data;
            s->length = packet.read_size;
        } else if (s->length == 2) {
            s->value = (word)reply.data;
            s->length = packet.write_size;
        } else if (s->length != 0) finish(4);
    }
    if (shape != signatures[packet.id]) finish(6);
    reply.result = invoke(trial_subject+offsets[packet.id],packet.args);
    total = 8 + packet.write_size;
    word pos = 0;
    while (pos < total) {
        long n = transfer(64,1,((byte *)&reply)+pos,total-pos);
        if (n<=0 || (word)n>total-pos) finish(5);
        pos += (word)n;
    }
    finish(0);
}
