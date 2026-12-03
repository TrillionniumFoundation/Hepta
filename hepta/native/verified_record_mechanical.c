/* CPython object primitives for the HIA VerifiedProgram record owner.
 * Record storage and GC are the real CPython two-slot heap type. No old
 * dataclass function, Python evaluator, or closed-graph serialization runs.
 * Full ABI, GIL, Linux x86-64; actual CPython 3.11 through 3.14 profiles.
 */
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <frameobject.h>
#include <stdint.h>
#include <stddef.h>
#include <string.h>

#if PY_MAJOR_VERSION != 3 || PY_MINOR_VERSION < 11 || PY_MINOR_VERSION > 14
#error "This mechanical primitive profile requires CPython 3.11 through 3.14"
#endif
#if defined(Py_GIL_DISABLED) || !defined(__linux__) || !defined(__x86_64__)
#error "This is the qualified GIL Linux x86-64 primitive profile"
#endif
#if !defined(HIA_FROZEN_SLOT_OWNER_IS_FINAL) || (HIA_FROZEN_SLOT_OWNER_IS_FINAL != 0 && HIA_FROZEN_SLOT_OWNER_IS_FINAL != 1)
#error "The build must capture the actual dataclasses frozen-slots owner profile"
#endif
#if !defined(HIA_RECORD_POLICY_PROFILE) || (HIA_RECORD_POLICY_PROFILE != 12 && HIA_RECORD_POLICY_PROFILE != 14)
#error "The build must capture the actual dataclasses record policy profile"
#endif
#if !defined(HIA_RECORD_HAS_REPLACE) || !defined(HIA_DATACLASS_PARAMS_LEGACY) || !defined(HIA_GENERATOR_CLOSE_CREATED_RETAINS) || !defined(HIA_GENERATOR_CLOSE_STARTED_RETAINS) || !defined(HIA_GENERATOR_THROW_WARN) || !defined(HIA_GENERATOR_POLICY_PROFILE)
#error "The build must capture the actual host metadata and generator primitives"
#endif

#if PY_MINOR_VERSION < 12
/* CPython 3.11 represents the raised exception as a type/value/traceback
   triple. Retain the same normalized instance and traceback when crossing
   the HIA effect boundary; no Python exception implementation is evaluated. */
static PyObject *hia_get_raised_exception(void) {
    PyObject *kind=NULL,*value=NULL,*tb=NULL;
    PyErr_Fetch(&kind,&value,&tb);
    if(!kind)return NULL;
    PyErr_NormalizeException(&kind,&value,&tb);
    Py_XDECREF(kind);
    if(value && tb && PyException_SetTraceback(value,tb)<0)Py_CLEAR(value);
    Py_XDECREF(tb);
    return value;
}
static void hia_set_raised_exception(PyObject *value) {
    if(!value) {PyErr_Clear();return;}
    PyObject *tb=PyException_GetTraceback(value);
    PyErr_Restore(Py_NewRef((PyObject *)Py_TYPE(value)),value,tb);
}
#define PyErr_GetRaisedException hia_get_raised_exception
#define PyErr_SetRaisedException hia_set_raised_exception
#endif
extern uint32_t hia_verified_record_policy(const void *,uint64_t,void *,uint64_t,void *,uint64_t);
extern const unsigned char hia_verified_record_policy_end[];
PyAPI_FUNC(PyObject *) _PyUnicode_JoinArray(PyObject *, PyObject *const *, Py_ssize_t);

enum {GET=1, SET, IS, EQ, TRUTH, TUPLE, HASH, REPR, FORMAT, DROP, RET, CONST,
      CONTAINS, TYPEIS, SUPER, CALL, PREFIX, RAISE, ENTER, JOIN, ADD, DECODE};
enum {PAYLOAD_GLOBAL=33, PAYLOAD_ISNONE, PAYLOAD_CALLONE, PAYLOAD_HEX};
enum {SGET=64, GLOBAL, LISTNEW, APPEND, TOTUPLE, ITER, NEXT, DYNGET, DYNSET,
      ZIP, UNPACK2, MOVE, ERRMATCH, RERAISE, RAISENONE, CALL2, RAISECAUSE};
typedef struct {
    PyObject *method_type, *record_type, *frozen_error, *field_names, *literals[14];
    PyObject *dataclasses, *original_fields, *dataclass_builtins, *state_literals[10];
    PyObject *payload_globals, *payload_builtins, *payload_literals[2];
    PyObject *report_literals[80], *replace_literals[21], *report_keywords, *report_generator_type;
} ModuleState;
typedef struct {
    PyObject_HEAD
    vectorcallfunc vectorcall;
    PyObject *module, *owner, *name, *qualname, *running, *boundary_code;
    unsigned int mode;
} Method;

static const char *parameter(unsigned int mode,int i);
static int attach_argument_frame(Method *method,PyObject *const *args) {
    /* An original Python method's exception traceback owns its argument
       locals. A C call alone would retire ephemeral arguments too early.
       This inert frame supplies those real CPython references; its code is
       never evaluated and is not the original Python implementation. */
    PyObject *kind=NULL,*value=NULL,*tb=NULL;
    PyErr_Fetch(&kind,&value,&tb);
    PyObject *locals=PyDict_New();
    int count=method->mode==0 || method->mode==3?3:method->mode==2 || method->mode==4 || method->mode==9?2:1;
    int failed=locals==NULL;
    for(int i=0;i<count && !failed;i++)failed=PyDict_SetItemString(locals,parameter(method->mode,i),args[i])<0;
    PyFrameObject *frame=failed?NULL:PyFrame_New(PyThreadState_Get(),(PyCodeObject *)method->boundary_code,PyModule_GetDict(method->module),locals);
    Py_XDECREF(locals);
    if(!frame) {Py_XDECREF(kind);Py_XDECREF(value);Py_XDECREF(tb);return -1;}
    PyErr_Restore(kind,value,tb);
    int rc=PyTraceBack_Here(frame);Py_DECREF(frame);return rc;
}

static uint64_t word(const unsigned char *p,size_t n) {uint64_t v;memcpy(&v,p+n,8);return v;}
static void put(unsigned char *p,size_t n,uint64_t v) {memcpy(p+n,&v,8);}
static ModuleState *state(PyObject *module) {return (ModuleState *)PyModule_GetState(module);}
static void retire(PyObject **v,unsigned char *owned,int i) {
    PyObject *old=v[i];v[i]=NULL;
    if(owned[i]) {owned[i]=0;Py_XDECREF(old);}
}
static int install(PyObject **v,unsigned char *owned,int i,PyObject *obj) {
    if(!obj)return -1;
    if(i<4 || i>=15 || v[i]) {Py_DECREF(obj);PyErr_SetString(PyExc_SystemError,"invalid HIA object destination");return -1;}
    v[i]=obj;owned[i]=1;return 0;
}
static PyObject *dataclass_global(ModuleState *m,PyObject *name) {
    PyObject *result=PyDict_GetItemWithError(PyModule_GetDict(m->dataclasses),name);
    if(!result && !PyErr_Occurred())result=PyDict_GetItemWithError(m->dataclass_builtins,name);
    if(result)return Py_NewRef(result);
    if(!PyErr_Occurred())PyErr_Format(PyExc_NameError,"name '%U' is not defined",name);
    return NULL;
}
static PyObject *payload_lookup_item(PyObject *mapping,PyObject *name) {
    if(PyDict_CheckExact(mapping)) {
        PyObject *value=PyDict_GetItemWithError(mapping,name);
        return value?Py_NewRef(value):NULL;
    }
    PyObject *value=PyObject_GetItem(mapping,name);
    if(!value && PyErr_ExceptionMatches(PyExc_KeyError))PyErr_Clear();
    return value;
}
static PyObject *payload_global(ModuleState *m,PyObject *globals,PyObject *builtins,unsigned int literal) {
    if(literal>=2 || !globals || !builtins) {
        PyErr_SetString(PyExc_RuntimeError,"native payload property globals are not bound");return NULL;
    }
    PyObject *name=m->payload_literals[literal];
    PyObject *value=payload_lookup_item(globals,name);
    if(value || PyErr_Occurred())return value;
    value=payload_lookup_item(builtins,name);
    if(value || PyErr_Occurred())return value;
    PyObject *message=PyUnicode_FromFormat("name '%U' is not defined",name);
    PyObject *error=message?PyObject_CallOneArg(PyExc_NameError,message):NULL;
    Py_XDECREF(message);
    if(error) {
        if(PyObject_SetAttrString(error,"name",name)==0)PyErr_SetObject(PyExc_NameError,error);
        Py_DECREF(error);
    }
    return NULL;
}

/* Report expressions and generator frames.  This carrier only performs
 * requested object primitives.  HIA owns every successor and yield point. */
enum {R_GLOBAL=128, R_GET, R_ITEM, R_LITERAL, R_CONST, R_CALL0, R_CALL1,
      R_CALL2, R_DECODE, R_TRUTH, R_IS, R_ISNONE, R_CONTAINS, R_ITER,
      R_NEXT, R_COPY, R_MOVE, R_DROP, R_DICT, R_PUT, R_RET, R_YIELD,
      R_GENERATOR, R_FINISH, R_LOCAL, R_ERRMATCH, R_RAISECAUSE, R_RERAISE};
enum {X_PUT=160, X_CALLKW, X_FORMAT, X_REPR, X_JOIN, X_RAISE};
#define REPORT_REGISTERS 64
#define REPORT_LITERALS 80
#define REPLACE_LITERALS 21
typedef struct {
    PyObject *module, *globals, *builtins, *locals, *code;
    PyObject **literals;
    PyObject *values[REPORT_REGISTERS], *pending_error, *answer;
    unsigned char work[48];
    uint64_t feedback, scalar;
    unsigned int mode, finished, running, started, wire, literal_count;
} ReportFrame;
typedef struct {
    PyObject_HEAD
    ReportFrame frame;
} ReportGenerator;

static void report_retire(ReportFrame *f,unsigned int slot) {
    PyObject *old=f->values[slot];f->values[slot]=NULL;Py_XDECREF(old);
}
static int report_install(ReportFrame *f,unsigned int slot,PyObject *value) {
    if(!value)return -1;
    if(slot>=REPORT_REGISTERS || f->values[slot]) {
        Py_DECREF(value);PyErr_SetString(PyExc_SystemError,"invalid HIA report destination");return -1;
    }
    f->values[slot]=value;return 0;
}
static int report_frame_traverse(ReportFrame *f,visitproc visit,void *arg) {
    Py_VISIT(f->module);Py_VISIT(f->globals);Py_VISIT(f->builtins);Py_VISIT(f->locals);Py_VISIT(f->code);
    for(unsigned int i=0;i<REPORT_REGISTERS;i++)Py_VISIT(f->values[i]);
    Py_VISIT(f->pending_error);Py_VISIT(f->answer);return 0;
}
static void report_frame_clear(ReportFrame *f) {
    /* Destructors can reenter this generator while its references retire. */
    f->finished=1;
    PyObject *raised=PyErr_GetRaisedException();
    for(int i=REPORT_REGISTERS-1;i>=0;i--)report_retire(f,(unsigned int)i);
    Py_CLEAR(f->pending_error);Py_CLEAR(f->answer);
    Py_CLEAR(f->locals);Py_CLEAR(f->code);Py_CLEAR(f->globals);Py_CLEAR(f->builtins);Py_CLEAR(f->module);
    f->finished=1;
    if(raised)PyErr_SetRaisedException(raised);
}
static int report_attach_frame(ReportFrame *f) {
    PyObject *kind=NULL,*value=NULL,*tb=NULL;
    PyErr_Fetch(&kind,&value,&tb);
    PyObject *globals=f->globals?f->globals:PyModule_GetDict(f->module);
    PyFrameObject *frame=PyFrame_New(PyThreadState_Get(),(PyCodeObject *)f->code,globals,f->locals);
    if(!frame) {Py_XDECREF(kind);Py_XDECREF(value);Py_XDECREF(tb);return -1;}
    PyErr_Restore(kind,value,tb);
    int rc=PyTraceBack_Here(frame);Py_DECREF(frame);return rc;
}
static PyObject *report_global(ReportFrame *f,unsigned int literal) {
    if(literal>=f->literal_count || !f->globals || !f->builtins) {
        PyErr_SetString(PyExc_RuntimeError,"native report globals are not bound");return NULL;
    }
    PyObject *name=f->literals[literal];
    PyObject *value=payload_lookup_item(f->globals,name);
    if(value || PyErr_Occurred())return value;
    value=payload_lookup_item(f->builtins,name);
    if(value || PyErr_Occurred())return value;
    PyObject *message=PyUnicode_FromFormat("name '%U' is not defined",name);
    PyObject *error=message?PyObject_CallOneArg(PyExc_NameError,message):NULL;
    Py_XDECREF(message);
    if(error) {
        if(PyObject_SetAttrString(error,"name",name)==0)PyErr_SetObject(PyExc_NameError,error);
        Py_DECREF(error);
    }
    return NULL;
}
static PyObject *report_generator_new(ReportFrame *,unsigned int,PyObject *);
static PyObject *report_generator_factory(ReportFrame *,unsigned int);
static PyObject *report_resume(ReportFrame *f) {
    ModuleState *m=state(f->module);
    unsigned char request[48]={0},reply[64]={0};
    memcpy(request,f->wire==1?"HIAVXQ01":f->wire==2?"HIAVGQ01":"HIAVRQ01",8);put(request,8,f->mode);
    put(request,32,f->wire==2?HIA_GENERATOR_POLICY_PROFILE:HIA_RECORD_POLICY_PROFILE);
    for(;;) {
        put(request,16,f->feedback);put(request,24,f->scalar);
        uint32_t rc=hia_verified_record_policy(request,48,reply,64,f->work,48);
        if(rc==0) {
            f->finished=1;
            if(f->mode<4 && !f->answer)PyErr_SetString(PyExc_SystemError,"HIA report completed without return");
            PyObject *answer=f->answer;f->answer=NULL;return answer;
        }
        if(rc==2) {
            if(f->pending_error) {PyErr_SetRaisedException(f->pending_error);f->pending_error=NULL;}
            if(!PyErr_Occurred())PyErr_SetString(PyExc_SystemError,"HIA report error lost its exception");
            break;
        }
        if(rc!=1 || memcmp(reply,f->wire==1?"HIAVXE01":f->wire==2?"HIAVGE01":"HIAVRE01",8)) {
            PyErr_SetString(PyExc_SystemError,"invalid HIA report continuation");break;
        }
        unsigned int op=(unsigned int)word(reply,8),a=(unsigned int)word(reply,16),
                     b=(unsigned int)word(reply,24),c=(unsigned int)word(reply,32),d=(unsigned int)word(reply,40);
        if(word(reply,8)>255 || word(reply,16)>255 || word(reply,24)>255 ||
           word(reply,32)>255 || word(reply,40)>255) {
            PyErr_SetString(PyExc_SystemError,"HIA report operand overflow");break;
        }
        int bad=0;f->scalar=0;PyObject *result=NULL;
        PyObject **v=f->values;
        /* Native iterator loops must reach CPython's pending signal handler.
           The error is feedback for the selected HIA effect; HIA chooses its
           exception continuation, including generator StopIteration rules. */
        if(PyErr_CheckSignals()<0) {
            f->feedback=2;f->scalar=0;
            PyObject *raised=PyErr_GetRaisedException();
            Py_XSETREF(f->pending_error,raised);
            continue;
        }
#define RR(x) ((x)<REPORT_REGISTERS && v[(x)]!=NULL)
#define RL(x) ((x)<f->literal_count)
#define BAD_OPERANDS() do {PyErr_SetString(PyExc_SystemError,"invalid HIA report operands");bad=-1;} while(0)
        switch(op) {
        case R_GLOBAL: bad=report_install(f,c,report_global(f,a));break;
        case R_GET:
            if(!RR(a) || !RL(b)) {BAD_OPERANDS();break;}
            bad=report_install(f,c,PyObject_GetAttr(v[a],f->literals[b]));break;
        case R_ITEM:
            if(!RR(a) || !RL(b)) {BAD_OPERANDS();break;}
            bad=report_install(f,c,PyObject_GetItem(v[a],f->literals[b]));break;
        case R_LITERAL:
            if(!RL(a)) {BAD_OPERANDS();break;}
            bad=report_install(f,c,Py_NewRef(f->literals[a]));break;
        case R_CONST:
            if(a>2) {BAD_OPERANDS();break;}
            bad=report_install(f,c,Py_NewRef(a==0?Py_None:a==1?Py_True:Py_False));break;
        case R_CALL0:
            if(!RR(a)) {BAD_OPERANDS();break;}
            bad=report_install(f,c,PyObject_CallNoArgs(v[a]));break;
        case R_CALL1:
            if(!RR(a) || !RR(b)) {BAD_OPERANDS();break;}
            bad=report_install(f,c,PyObject_CallOneArg(v[a],v[b]));break;
        case R_CALL2: {
            if(!RR(a) || !RR(b) || !RR(c)) {BAD_OPERANDS();break;}
            PyObject *params[2]={v[b],v[c]};
            bad=report_install(f,d,PyObject_Vectorcall(v[a],params,2,NULL));break;
        }
        case R_DECODE:
            if(!RR(a) || b>REPORT_REGISTERS-3 || !RR(b) || !RR(b+1) || !RR(b+2)) {BAD_OPERANDS();break;}
            bad=report_install(f,c,PyObject_Vectorcall(v[a],v+b,1,m->report_keywords));break;
        case R_TRUTH: {
            if(!RR(a)) {BAD_OPERANDS();break;}
            int value=PyObject_IsTrue(v[a]);bad=value<0;f->scalar=value>0;break;
        }
        case R_IS:
            if(!RR(a) || !RR(b)) {BAD_OPERANDS();break;}
            f->scalar=v[a]==v[b];break;
        case R_ISNONE:
            if(!RR(a)) {BAD_OPERANDS();break;}
            f->scalar=v[a]==Py_None;break;
        case R_CONTAINS: {
            if(!RR(a) || !RR(b)) {BAD_OPERANDS();break;}
            int value=PySequence_Contains(v[a],v[b]);bad=value<0;f->scalar=value>0;break;
        }
        case R_ITER:
            if(!RR(a)) {BAD_OPERANDS();break;}
            bad=report_install(f,c,PyObject_GetIter(v[a]));break;
        case R_NEXT:
            if(!RR(a) || c>=REPORT_REGISTERS || a==c) {BAD_OPERANDS();break;}
            result=PyIter_Next(v[a]);
            if(result) {report_retire(f,c);bad=report_install(f,c,result);f->scalar=1;}
            else bad=PyErr_Occurred()!=NULL;
            break;
        case R_COPY:
            if(!RR(a)) {BAD_OPERANDS();break;}
            bad=report_install(f,c,Py_NewRef(v[a]));break;
        case R_MOVE:
            if(!RR(a) || c>=REPORT_REGISTERS || v[c]) {BAD_OPERANDS();break;}
            v[c]=v[a];v[a]=NULL;break;
        case R_DROP:
            if(a>=REPORT_REGISTERS) {BAD_OPERANDS();break;}
            report_retire(f,a);break;
        case R_DICT: bad=report_install(f,c,PyDict_New());break;
        case R_PUT:
            if(!RR(a) || !PyDict_CheckExact(v[a]) || !RL(b) || !RR(c)) {BAD_OPERANDS();break;}
            bad=PyDict_SetItem(v[a],f->literals[b],v[c]);break;
        case R_RET:
            if(!RR(a) || f->answer) {BAD_OPERANDS();break;}
            f->answer=v[a];v[a]=NULL;break;
        case R_YIELD:
            if(!RR(a) || f->mode<4) {BAD_OPERANDS();break;}
            result=v[a];v[a]=NULL;f->feedback=1;f->scalar=0;return result;
        case R_GENERATOR:
            if(a<4 || a>7 || b!=0 || f->wire==1) {BAD_OPERANDS();break;}
            bad=report_install(f,c,report_generator_factory(f,a));break;
        case R_FINISH:
            if(f->mode<4) {BAD_OPERANDS();break;}
            break;
        case R_LOCAL:
            if(!RR(a) || !RL(b)) {BAD_OPERANDS();break;}
            bad=PyDict_SetItem(f->locals,f->literals[b],v[a]);break;
        case R_ERRMATCH:
            if(!f->pending_error) {BAD_OPERANDS();break;}
            f->scalar=PyErr_GivenExceptionMatches(f->pending_error,PyExc_StopIteration);break;
        case R_RAISECAUSE:
            if(!RL(a) || !f->pending_error) {BAD_OPERANDS();break;}
            result=PyObject_CallOneArg(PyExc_RuntimeError,f->literals[a]);
            if(result) {
                PyException_SetContext(result,Py_NewRef(f->pending_error));
                PyException_SetCause(result,f->pending_error);f->pending_error=NULL;
                PyErr_SetRaisedException(result);
            }
            bad=-1;break;
        case R_RERAISE:
            if(!f->pending_error) {BAD_OPERANDS();break;}
            PyErr_SetRaisedException(f->pending_error);f->pending_error=NULL;bad=-1;break;
        case X_PUT:
            if(!RR(a) || !PyDict_CheckExact(v[a]) || !RR(b) || !RR(c)) {BAD_OPERANDS();break;}
            bad=PyDict_SetItem(v[a],v[b],v[c]);break;
        case X_CALLKW: {
            if(!RR(a) || !RR(b) || !PyDict_CheckExact(v[b])) {BAD_OPERANDS();break;}
            PyObject *empty=PyTuple_New(0);
            result=empty?PyObject_Call(v[a],empty,v[b]):NULL;Py_XDECREF(empty);
            bad=report_install(f,c,result);break;
        }
        case X_FORMAT:
            if(!RR(a)) {BAD_OPERANDS();break;}
            bad=report_install(f,c,PyObject_Format(v[a],NULL));break;
        case X_REPR:
            if(!RR(a)) {BAD_OPERANDS();break;}
            bad=report_install(f,c,PyObject_Repr(v[a]));break;
        case X_JOIN: {
            if(a>=REPORT_REGISTERS || b>REPORT_REGISTERS-a) {BAD_OPERANDS();break;}
            for(unsigned int i=0;i<b;i++)if(!RR(a+i)) {BAD_OPERANDS();break;}
            if(bad)break;
            PyObject *empty=PyUnicode_New(0,0);
            result=empty?_PyUnicode_JoinArray(empty,v+a,(Py_ssize_t)b):NULL;Py_XDECREF(empty);
            bad=report_install(f,c,result);break;
        }
        case X_RAISE:
            if(!RR(a)) {BAD_OPERANDS();break;}
            if(PyExceptionInstance_Check(v[a]))PyErr_SetRaisedException(Py_NewRef(v[a]));
            else if(PyExceptionClass_Check(v[a]))PyErr_SetNone(v[a]);
            else PyErr_SetString(PyExc_TypeError,"exceptions must derive from BaseException");
            bad=-1;break;
        default: PyErr_SetString(PyExc_SystemError,"unknown HIA report primitive");bad=-1;
        }
#undef RR
#undef RL
#undef BAD_OPERANDS
        f->feedback=bad?2:1;
        if(bad) {
            f->scalar=0;
            PyObject *raised=PyErr_GetRaisedException();
            if(!raised) {PyErr_SetString(PyExc_SystemError,"HIA report primitive failed without error");raised=PyErr_GetRaisedException();}
            Py_XDECREF(f->pending_error);f->pending_error=raised;
        }
    }
    f->finished=1;
    if(PyErr_Occurred())report_attach_frame(f);
    return NULL;
}
static PyObject *report_generator_next(PyObject *self) {
    ReportGenerator *g=(ReportGenerator *)self;
    if(g->frame.running) {PyErr_SetString(PyExc_ValueError,"generator already executing");return NULL;}
    if(g->frame.finished)return NULL;
    g->frame.running=1;g->frame.started=1;
    PyObject *value=report_resume(&g->frame);
    g->frame.running=0;
    if(!value || g->frame.finished)report_frame_clear(&g->frame);
    return value;
}
static PyObject *report_generator_send(PyObject *self,PyObject *value) {
    ReportGenerator *g=(ReportGenerator *)self;
    if(!g->frame.finished && !g->frame.started && value!=Py_None) {
        PyErr_SetString(PyExc_TypeError,"can't send non-None value to a just-started generator");return NULL;
    }
    PyObject *result=report_generator_next(self);
    if(!result && !PyErr_Occurred())PyErr_SetNone(PyExc_StopIteration);
    return result;
}
static PyObject *report_generator_close(PyObject *self,PyObject *unused) {
    (void)unused;ReportGenerator *g=(ReportGenerator *)self;
    if(g->frame.running) {PyErr_SetString(PyExc_ValueError,"generator already executing");return NULL;}
    if(g->frame.finished)Py_RETURN_NONE;
#if HIA_GENERATOR_CLOSE_CREATED_RETAINS
    /* The build observes this behavior on the actual host; maintenance
       releases have changed it within the same minor version. */
    if(!g->frame.started) {g->frame.finished=1;Py_RETURN_NONE;}
#endif
#if HIA_GENERATOR_CLOSE_STARTED_RETAINS
    /* The host's suspended genexpr close fast path retains the frame until
       finalization. It is finished for reentry, but its objects stay alive. */
    if(g->frame.started) {g->frame.finished=1;Py_RETURN_NONE;}
#endif
    report_frame_clear(&g->frame);Py_RETURN_NONE;
}
static PyObject *report_generator_throw(PyObject *self,PyObject *args) {
    ReportGenerator *g=(ReportGenerator *)self;
    PyObject *kind=NULL,*value=NULL,*tb=NULL;
    if(!PyArg_UnpackTuple(args,"throw",1,3,&kind,&value,&tb))return NULL;
#if HIA_GENERATOR_THROW_WARN
    if(PyTuple_GET_SIZE(args)>1 &&
       PyErr_WarnEx(PyExc_DeprecationWarning,"the (type, exc, tb) signature of throw() is deprecated, use the single-arg signature instead.",1)<0)return NULL;
#endif
    if(tb==Py_None)tb=NULL;
    if(tb && !PyTraceBack_Check(tb)) {
        PyErr_SetString(PyExc_TypeError,"throw() third argument must be a traceback object");return NULL;
    }
    if(PyExceptionClass_Check(kind)) {
        Py_INCREF(kind);Py_XINCREF(value);Py_XINCREF(tb);
        PyErr_NormalizeException(&kind,&value,&tb);
        Py_XDECREF(kind);
        if(!value) {Py_XDECREF(tb);return NULL;}
    } else if(PyExceptionInstance_Check(kind)) {
        if(value && value!=Py_None) {
            PyErr_SetString(PyExc_TypeError,"instance exception may not have a separate value");return NULL;
        }
        value=Py_NewRef(kind);
        if(tb)Py_INCREF(tb);
        else tb=PyException_GetTraceback(value);
    } else {
        PyErr_Format(PyExc_TypeError,"exceptions must be classes or instances deriving from BaseException, not %.200s",Py_TYPE(kind)->tp_name);
        return NULL;
    }
    if(tb && PyException_SetTraceback(value,tb)<0) {Py_DECREF(value);Py_DECREF(tb);return NULL;}
    Py_XDECREF(tb);
    if(g->frame.running) {
        Py_DECREF(value);PyErr_SetString(PyExc_ValueError,"generator already executing");return NULL;
    }
    if(g->frame.finished) {PyErr_SetRaisedException(value);return NULL;}
    g->frame.mode=9;memset(g->frame.work,0,sizeof(g->frame.work));
    g->frame.feedback=0;g->frame.scalar=0;
    Py_XSETREF(g->frame.pending_error,value);
    if(report_install(&g->frame,63,Py_NewRef(g->frame.started?Py_True:Py_False))<0) {
        report_frame_clear(&g->frame);return NULL;
    }
    g->frame.running=1;
    PyObject *result=report_resume(&g->frame);
    g->frame.running=0;
    report_frame_clear(&g->frame);
    return result;
}
static int report_generator_traverse(ReportGenerator *g,visitproc visit,void *arg) {
    Py_VISIT(Py_TYPE(g));return report_frame_traverse(&g->frame,visit,arg);
}
static int report_generator_clear(ReportGenerator *g) {report_frame_clear(&g->frame);return 0;}
static void report_generator_dealloc(ReportGenerator *g) {
    PyTypeObject *type=Py_TYPE(g);PyObject_GC_UnTrack(g);report_frame_clear(&g->frame);
    type->tp_free((PyObject *)g);Py_DECREF(type);
}
static PyMethodDef report_generator_methods[]={
    {"send",report_generator_send,METH_O,NULL},{"close",report_generator_close,METH_NOARGS,NULL},
    {"throw",report_generator_throw,METH_VARARGS,NULL},{NULL}
};
static PyType_Slot report_generator_slots[]={
    {Py_tp_iter,PyObject_SelfIter},{Py_tp_iternext,report_generator_next},
    {Py_tp_traverse,report_generator_traverse},{Py_tp_clear,report_generator_clear},
    {Py_tp_dealloc,report_generator_dealloc},{Py_tp_methods,report_generator_methods},{0,NULL}
};
static PyType_Spec report_generator_spec={
    "_hia_verified_record_mechanical.NativeReportGenerator",sizeof(ReportGenerator),0,
    Py_TPFLAGS_DEFAULT|Py_TPFLAGS_HAVE_GC|Py_TPFLAGS_DISALLOW_INSTANTIATION,report_generator_slots
};
static PyObject *report_generator_new(ReportFrame *parent,unsigned int mode,PyObject *iterator) {
    ModuleState *m=state(parent->module);
    ReportGenerator *g=(ReportGenerator *)((PyTypeObject *)m->report_generator_type)->tp_alloc((PyTypeObject *)m->report_generator_type,0);
    if(!g)return NULL;
    ReportFrame *f=&g->frame;
    f->module=Py_NewRef(parent->module);f->globals=Py_XNewRef(parent->globals);f->builtins=Py_XNewRef(parent->builtins);
    f->literals=parent->literals;f->literal_count=parent->literal_count;f->wire=parent->wire;
    f->code=(PyObject *)PyCode_NewEmpty("<native HIA report generator>","<genexpr>",1);
    f->locals=PyDict_New();f->values[0]=Py_NewRef(iterator);f->mode=mode;
    if(!f->code || !f->locals) {Py_DECREF(g);return NULL;}
    return (PyObject *)g;
}
static PyObject *report_generator_factory_call(PyObject *captures,PyObject *iterator) {
    ReportFrame parent={0};
    parent.module=PyTuple_GET_ITEM(captures,0);parent.globals=PyTuple_GET_ITEM(captures,1);
    parent.builtins=PyTuple_GET_ITEM(captures,2);
    parent.wire=2;
    parent.literals=state(parent.module)->report_literals;parent.literal_count=REPORT_LITERALS;
    unsigned int mode=(unsigned int)PyLong_AsUnsignedLong(PyTuple_GET_ITEM(captures,3));
    if(PyErr_Occurred())return NULL;
    return report_generator_new(&parent,mode,iterator);
}
static PyMethodDef report_factory_definition={"<genexpr>",report_generator_factory_call,METH_O,NULL};
static PyObject *report_generator_factory(ReportFrame *parent,unsigned int mode) {
    /* This mechanical MAKE_FUNCTION primitive runs where HIA requests it,
       before the iterable expression. Nested functions capture the current
       globals __builtins__, while their enclosing function keeps its capture. */
    PyObject *name=PyUnicode_InternFromString("__builtins__");if(!name)return NULL;
    PyObject *builtins=PyDict_GetItemWithError(parent->globals,name);Py_DECREF(name);
    if(!builtins) {if(PyErr_Occurred())return NULL;builtins=parent->builtins;}
    if(PyModule_Check(builtins))builtins=PyModule_GetDict(builtins);
    Py_INCREF(builtins);
    PyObject *number=PyLong_FromUnsignedLong(mode);
    PyObject *captures=number?PyTuple_Pack(4,parent->module,parent->globals,builtins,number):NULL;
    Py_XDECREF(number);Py_DECREF(builtins);
    PyObject *function=captures?PyCFunction_NewEx(&report_factory_definition,captures,NULL):NULL;
    Py_XDECREF(captures);return function;
}
static PyObject *report_run(Method *method,PyObject *const *args) {
    ModuleState *m=state(method->module);ReportFrame f={0};
    f.module=Py_NewRef(method->module);f.globals=Py_XNewRef(m->payload_globals);f.builtins=Py_XNewRef(m->payload_builtins);
    f.literals=m->report_literals;f.literal_count=REPORT_LITERALS;
    f.locals=PyDict_New();f.code=Py_NewRef(method->boundary_code);f.values[0]=Py_NewRef(args[0]);f.mode=method->mode-12;
    PyObject *answer=f.locals?report_resume(&f):NULL;
    report_frame_clear(&f);return answer;
}
static PyObject *replace_call(Method *method,PyObject *const *args,Py_ssize_t count,PyObject *names) {
    PyObject *changes=PyDict_New();if(!changes)return NULL;
    Py_ssize_t keywords=names?PyTuple_GET_SIZE(names):0;
    for(Py_ssize_t i=0;i<keywords;i++) {
        PyObject *name=PyTuple_GET_ITEM(names,i);
        if(!PyUnicode_Check(name)) {Py_DECREF(changes);PyErr_SetString(PyExc_TypeError,"keywords must be strings");return NULL;}
        if(PyDict_SetItem(changes,name,args[count+i])<0) {Py_DECREF(changes);return NULL;}
    }
    if(count!=1) {
        Py_DECREF(changes);
        if(count==0)PyErr_SetString(PyExc_TypeError,"_replace() missing 1 required positional argument: 'self'");
        else PyErr_Format(PyExc_TypeError,"_replace() takes 1 positional argument but %zd were given",count);
        return NULL;
    }
    ModuleState *m=state(method->module);ReportFrame f={0};
    f.module=Py_NewRef(method->module);f.globals=Py_NewRef(PyModule_GetDict(m->dataclasses));
    f.builtins=Py_NewRef(m->dataclass_builtins);f.literals=m->replace_literals;f.literal_count=REPLACE_LITERALS;f.wire=1;
    f.locals=PyDict_New();f.code=Py_NewRef(method->boundary_code);f.values[0]=Py_NewRef(args[0]);f.values[1]=changes;
    PyObject *answer=f.locals?report_resume(&f):NULL;
    report_frame_clear(&f);return answer;
}
static int report_module_init(PyObject *module) {
    ModuleState *m=state(module);
    for(unsigned int i=0;i<REPORT_LITERALS;i++) {
        unsigned char request[48]={0},reply[64]={0},work[48]={0};
        memcpy(request,"HIAVRQ01",8);put(request,8,8);put(request,40,i);
        uint32_t rc=hia_verified_record_policy(request,48,reply,64,work,48);
        if(rc!=3 || memcmp(reply,"HIAVRL01",8) || word(reply,8)>48) {
            PyErr_SetString(PyExc_ImportError,"HIA report literals refused");return -1;
        }
        m->report_literals[i]=PyUnicode_DecodeUTF8((const char *)reply+16,(Py_ssize_t)word(reply,8),"strict");
        if(!m->report_literals[i])return -1;
        PyUnicode_InternInPlace(&m->report_literals[i]);
    }
    for(unsigned int i=0;i<REPLACE_LITERALS;i++) {
        unsigned char request[48]={0},reply[64]={0},work[48]={0};
        memcpy(request,"HIAVXQ01",8);put(request,8,1);put(request,40,i);
        uint32_t rc=hia_verified_record_policy(request,48,reply,64,work,48);
        if(rc!=3 || memcmp(reply,"HIAVXL01",8) || word(reply,8)>48) {
            PyErr_SetString(PyExc_ImportError,"HIA replacement literals refused");return -1;
        }
        m->replace_literals[i]=PyUnicode_DecodeUTF8((const char *)reply+16,(Py_ssize_t)word(reply,8),"strict");
        if(!m->replace_literals[i])return -1;
        PyUnicode_InternInPlace(&m->replace_literals[i]);
    }
    m->report_keywords=PyTuple_Pack(2,m->report_literals[5],m->report_literals[6]);
    if(!m->report_keywords)return -1;
    m->report_generator_type=PyType_FromModuleAndSpec(module,&report_generator_spec,NULL);
    return m->report_generator_type?0:-1;
}

static PyObject *run(Method *method,PyObject *const *args) {
    if(method->mode>=12 && method->mode<=15)return report_run(method,args);
    ModuleState *m=state(method->module);
    PyObject *v[16]={args[0],args[1],args[2],method->owner};
    int state_mode=method->mode==8 || method->mode==9;
    if(state_mode)v[3]=m->original_fields;
    unsigned char owned[16]={0};
    unsigned char request[48]={0},reply[64]={0},work[48]={0};
    PyObject *answer=NULL,*pending_error=NULL;
    uint64_t feedback=0,scalar=0;
    int payload=method->mode==10 || method->mode==11;
    PyObject *payload_globals=payload?Py_XNewRef(m->payload_globals):NULL;
    PyObject *payload_builtins=payload?Py_XNewRef(m->payload_builtins):NULL;
    memcpy(request,state_mode?"HIAVSQ01":payload?"HIAVHQ01":"HIAVPQ01",8);
    put(request,8,state_mode?method->mode-8:payload?method->mode-10:method->mode);put(request,32,HIA_RECORD_POLICY_PROFILE);
    /* State iterators have the original Python domain, including arbitrarily
       many fields and user iterators. The HIA table owns their termination. */
    for(unsigned int count=0;count<128 || state_mode;count++) {
        put(request,16,feedback);put(request,24,scalar);
        uint32_t rc=hia_verified_record_policy(request,sizeof(request),reply,sizeof(reply),work,sizeof(work));
        if(rc==0) {if(!answer)PyErr_SetString(PyExc_SystemError,"HIA record completed without a return");break;}
        if(rc==2) {
            if(pending_error) {PyErr_SetRaisedException(pending_error);pending_error=NULL;}
            if(!PyErr_Occurred())PyErr_SetString(PyExc_SystemError,"HIA record error lost its exception");
            break;
        }
        if(rc!=1 || memcmp(reply,state_mode?"HIAVSE01":payload?"HIAVHE01":"HIAVPE01",8)) {PyErr_SetString(PyExc_SystemError,"invalid HIA record continuation");break;}
        uint64_t op=word(reply,8),a=word(reply,16),b=word(reply,24),c=word(reply,32),d=word(reply,40);
        if(a>15 || b>15 || c>15 || d>15) {PyErr_SetString(PyExc_SystemError,"HIA operand outside mechanical registers");break;}
        int bad=0;scalar=0;PyObject *result=NULL;
        if(state_mode && PyErr_CheckSignals()<0)bad=-1;
        else switch(op) {
        case GET: result=PyObject_GetAttr(v[a],m->literals[b]);bad=install(v,owned,(int)c,result);break;
        case SET: bad=PyObject_GenericSetAttr(v[a],m->literals[c],v[b]);break;
        case IS: scalar=v[a]==v[b];break;
        case EQ: result=PyObject_RichCompare(v[a],v[b],Py_EQ);bad=install(v,owned,(int)c,result);break;
        case TRUTH: {int x=PyObject_IsTrue(v[a]);bad=x<0;scalar=x>0;break;}
        case TUPLE:
            result=PyTuple_New(2);
            if(result) {
                if(!owned[a] || !owned[b] || a==b) {Py_DECREF(result);result=NULL;PyErr_SetString(PyExc_SystemError,"non-owned HIA tuple operand");}
                else {PyTuple_SET_ITEM(result,0,v[a]);PyTuple_SET_ITEM(result,1,v[b]);v[a]=v[b]=NULL;owned[a]=owned[b]=0;}
            }
            bad=install(v,owned,(int)c,result);break;
        case HASH: {Py_hash_t x=PyObject_Hash(v[a]);result=x==-1?NULL:PyLong_FromSsize_t(x);bad=install(v,owned,(int)c,result);break;}
        case REPR: result=PyObject_Repr(v[a]);bad=install(v,owned,(int)c,result);break;
        case FORMAT: result=PyObject_Format(v[a],NULL);bad=install(v,owned,(int)c,result);break;
        case DROP: retire(v,owned,(int)a);break;
        case RET:
            if(!v[a] || answer) {PyErr_SetString(PyExc_SystemError,"invalid HIA return ownership");bad=-1;break;}
            answer=v[a];if(owned[a]) {v[a]=NULL;owned[a]=0;} else Py_INCREF(answer);break;
        case CONST:
            if(answer) {PyErr_SetString(PyExc_SystemError,"repeated HIA return");bad=-1;break;}
            answer=Py_NewRef(a==0?Py_None:a==1?Py_True:a==2?Py_NotImplemented:m->literals[11]);break;
        case CONTAINS: {int x=PySet_Contains(m->field_names,v[a]);bad=x<0;scalar=x>0;break;}
        case TYPEIS: scalar=(PyObject *)Py_TYPE(v[a])==v[b];break;
        case SUPER: result=PyObject_CallFunctionObjArgs((PyObject *)&PySuper_Type,v[a],v[b],NULL);bad=install(v,owned,(int)c,result);break;
        case CALL: {
            PyObject *params[2]={v[b],v[2]};
            result=PyObject_Vectorcall(v[a],params,(size_t)d,NULL);bad=install(v,owned,(int)c,result);break;
        }
        case PREFIX: result=PyUnicode_Concat(m->literals[b],v[a]);bad=install(v,owned,(int)c,result);break;
        case RAISE: PyErr_SetObject(m->frozen_error,v[a]);bad=-1;break;
        case ENTER: {
            PyObject *key=PyTuple_New(2),*ident=PyLong_FromVoidPtr(v[a]),*thread=PyLong_FromUnsignedLong(PyThread_get_thread_ident());
            if(!key || !ident || !thread) {Py_XDECREF(key);Py_XDECREF(ident);Py_XDECREF(thread);bad=-1;break;}
            PyTuple_SET_ITEM(key,0,ident);PyTuple_SET_ITEM(key,1,thread);
            int found=PySet_Contains(method->running,key);
            if(found<0) {Py_DECREF(key);bad=-1;break;}
            scalar=found;
            if(found)Py_DECREF(key);
            else if(PySet_Add(method->running,key)<0) {Py_DECREF(key);bad=-1;}
            else {v[15]=key;owned[15]=1;}
            break;
        }
        case JOIN: {
            PyObject *parts[6];int n=0;
            if(a)parts[n++]=v[a];
            parts[n++]=m->literals[8];parts[n++]=v[b];parts[n++]=m->literals[9];parts[n++]=v[d];parts[n++]=m->literals[10];
            PyObject *empty=PyUnicode_FromString("");
            result=empty?_PyUnicode_JoinArray(empty,parts,n):NULL;Py_XDECREF(empty);
            bad=install(v,owned,(int)c,result);break;
        }
        case ADD: result=PyNumber_Add(v[a],v[b]);bad=install(v,owned,(int)c,result);break;
        case DECODE: {
            PyObject *params[2]={v[a],m->literals[13]};
            result=PyObject_VectorcallMethod(m->literals[12],params,2,NULL);bad=install(v,owned,(int)c,result);break;
        }
        case SGET:
            if(b>=10) {PyErr_SetString(PyExc_SystemError,"invalid HIA state literal");bad=-1;break;}
            result=PyObject_GetAttr(v[a],m->state_literals[b]);bad=install(v,owned,(int)c,result);break;
        case GLOBAL:
            if(a>=10) {PyErr_SetString(PyExc_SystemError,"invalid HIA state global");bad=-1;break;}
            result=dataclass_global(m,m->state_literals[a]);bad=install(v,owned,(int)c,result);break;
        case LISTNEW: bad=install(v,owned,(int)c,PyList_New(0));break;
        case APPEND: bad=PyList_Append(v[a],v[b]);break;
        case TOTUPLE: bad=install(v,owned,(int)c,PyList_AsTuple(v[a]));break;
        case ITER: bad=install(v,owned,(int)c,PyObject_GetIter(v[a]));break;
        case NEXT:
            result=PyIter_Next(v[a]);
            if(result) {retire(v,owned,(int)c);bad=install(v,owned,(int)c,result);scalar=1;}
            else bad=PyErr_Occurred()!=NULL;
            break;
        case DYNGET: bad=install(v,owned,(int)c,PyObject_GetAttr(v[a],v[b]));break;
        case DYNSET: bad=PyObject_GenericSetAttr(v[a],v[b],v[c]);break;
        case ZIP: bad=install(v,owned,(int)c,PyObject_CallFunctionObjArgs((PyObject *)&PyZip_Type,v[a],v[b],NULL));break;
        case UNPACK2:
            if(!PyTuple_CheckExact(v[a]) || PyTuple_GET_SIZE(v[a])!=2 || b==c || b<4 || b>=15 || c<4 || c>=15) {
                PyErr_SetString(PyExc_SystemError,"invalid native zip pair");bad=-1;break;
            }
            result=Py_NewRef(PyTuple_GET_ITEM(v[a],0));retire(v,owned,(int)b);bad=install(v,owned,(int)b,result);
            if(!bad) {result=Py_NewRef(PyTuple_GET_ITEM(v[a],1));retire(v,owned,(int)c);bad=install(v,owned,(int)c,result);}
            break;
        case MOVE:
            if(a<4 || a>=15 || c<4 || c>=15 || !owned[a] || v[c]) {
                PyErr_SetString(PyExc_SystemError,"invalid HIA state move");bad=-1;break;
            }
            v[c]=v[a];owned[c]=1;v[a]=NULL;owned[a]=0;break;
        case ERRMATCH:
            if(!pending_error) {PyErr_SetString(PyExc_SystemError,"missing HIA state exception");bad=-1;break;}
            scalar=PyErr_GivenExceptionMatches(pending_error,a?PyExc_StopIteration:PyExc_AttributeError);break;
        case RERAISE:
            if(!pending_error)PyErr_SetString(PyExc_SystemError,"missing HIA state exception");
            else {PyErr_SetRaisedException(pending_error);pending_error=NULL;}
            bad=-1;break;
        case RAISENONE:
            if(a>=10 || !pending_error) {PyErr_SetString(PyExc_SystemError,"invalid HIA state exception conversion");bad=-1;break;}
            result=PyObject_CallOneArg(PyExc_TypeError,m->state_literals[a]);
            if(result) {
                PyException_SetContext(result,pending_error);pending_error=NULL;
                PyException_SetCause(result,NULL);PyErr_SetRaisedException(result);
            }
            bad=-1;break;
        case RAISECAUSE:
            if(a>=10 || !pending_error) {PyErr_SetString(PyExc_SystemError,"invalid HIA generator exception conversion");bad=-1;break;}
            result=PyObject_CallOneArg(PyExc_RuntimeError,m->state_literals[a]);
            if(result) {
                PyException_SetContext(result,Py_NewRef(pending_error));
                PyException_SetCause(result,pending_error);pending_error=NULL;
                PyErr_SetRaisedException(result);
            }
            bad=-1;break;
        case CALL2: {
            PyObject *params[2]={v[b],v[c]};
            bad=install(v,owned,(int)d,PyObject_Vectorcall(v[a],params,2,NULL));break;
        }
        case PAYLOAD_GLOBAL:
            result=payload_global(m,payload_globals,payload_builtins,(unsigned int)a);bad=install(v,owned,(int)c,result);break;
        case PAYLOAD_ISNONE: scalar=v[a]==Py_None;break;
        case PAYLOAD_CALLONE:
            result=PyObject_CallOneArg(v[a],v[b]);bad=install(v,owned,(int)c,result);break;
        case PAYLOAD_HEX: {
            PyObject *params[1]={v[a]};
            result=PyObject_VectorcallMethod(m->payload_literals[1],params,1,NULL);
            bad=install(v,owned,(int)c,result);break;
        }
        default: PyErr_SetString(PyExc_SystemError,"unknown HIA mechanical primitive");bad=-1;
        }
        feedback=bad?2:1;
        if(bad)scalar=0;
        if(bad && state_mode) {
            PyObject *raised=PyErr_GetRaisedException();
            Py_XDECREF(pending_error);pending_error=raised;
        }
        if(count==127 && !state_mode)PyErr_SetString(PyExc_SystemError,"HIA record effect bound exceeded");
    }
    if(pending_error) {
        if(!PyErr_Occurred())PyErr_SetRaisedException(pending_error);
        else Py_DECREF(pending_error);
    }
    if(PyErr_Occurred())attach_argument_frame(method,args);
    PyObject *exc_type=NULL,*exc_value=NULL,*exc_tb=NULL;
    if(PyErr_Occurred())PyErr_Fetch(&exc_type,&exc_value,&exc_tb);
    for(int i=14;i>=4;i--)retire(v,owned,i);
    if(v[15]) {
        if(PySet_Discard(method->running,v[15])<0 && !exc_type)PyErr_Fetch(&exc_type,&exc_value,&exc_tb);
        retire(v,owned,15);
    }
    Py_XDECREF(payload_globals);Py_XDECREF(payload_builtins);
    if(exc_type) {Py_XDECREF(answer);answer=NULL;PyErr_Restore(exc_type,exc_value,exc_tb);}
    return answer;
}

static const char *parameter(unsigned int mode,int i) {
    if(i==0)return "self";
    if(mode==0)return i==1?"canonical_bytes":"structured_bytes";
    if(mode==2)return "other";
    if(mode==9)return "state";
    return i==1?"name":"value";
}
static int method_ready(Method *m) {
    if(!m->module || !m->name || !m->qualname || !m->boundary_code ||
       (m->mode==5 && !m->running) || ((m->mode==3 || m->mode==4) && !m->owner)) {
        PyErr_SetString(PyExc_TypeError,"uninitialized native HIA method");return 0;
    }
    return 1;
}
static int missing(Method *method,int count,int first,const unsigned char *seen,int total) {
    PyObject *pieces=PyList_New(0),*joined=NULL,*last=NULL;
    if(!pieces)return -1;
    for(int i=first;i<total;i++)if(!seen[i]) {
        PyObject *part=PyUnicode_FromFormat("'%s'",parameter(method->mode,i));
        if(!part || PyList_Append(pieces,part)<0) {Py_XDECREF(part);Py_DECREF(pieces);return -1;}
        Py_DECREF(part);
    }
    if(count==1)joined=Py_NewRef(PyList_GET_ITEM(pieces,0));
    else if(count==2)joined=PyUnicode_FromFormat("%U and %U",PyList_GET_ITEM(pieces,0),PyList_GET_ITEM(pieces,1));
    else {
        last=PyList_GET_ITEM(pieces,count-1);Py_INCREF(last);
        if(PySequence_DelItem(pieces,count-1)<0) {Py_DECREF(last);Py_DECREF(pieces);return -1;}
        PyObject *sep=PyUnicode_FromString(", "),*prefix=sep?PyUnicode_Join(sep,pieces):NULL;Py_XDECREF(sep);
        if(prefix)joined=PyUnicode_FromFormat("%U, and %U",prefix,last);
        Py_XDECREF(prefix);Py_DECREF(last);
    }
    if(joined)PyErr_Format(PyExc_TypeError,"%U() missing %d required positional argument%s: %U",method->qualname,count,count==1?"":"s",joined);
    Py_XDECREF(joined);Py_DECREF(pieces);return -1;
}
static PyObject *method_call(PyObject *self,PyObject *const *args,size_t nargsf,PyObject *kwnames) {
    Method *method=(Method *)self;
    if(!method_ready(method))return NULL;
    Py_ssize_t n=PyVectorcall_NARGS(nargsf);
    if(method->mode==16)return replace_call(method,args,n,kwnames);
    int max=method->mode==0 || method->mode==3?3:method->mode==2 || method->mode==4 || method->mode==9?2:1;
    int min=method->mode==0?2:max;
    PyObject *values[3]={NULL,NULL,Py_None};unsigned char seen[3]={0};
    for(Py_ssize_t i=0;i<n && i<max;i++) {values[i]=args[i];seen[i]=1;}
    Py_ssize_t keywords=kwnames?PyTuple_GET_SIZE(kwnames):0;
    for(Py_ssize_t i=0;i<keywords;i++) {
        PyObject *key=PyTuple_GET_ITEM(kwnames,i);
        if(!PyUnicode_Check(key)) {PyErr_SetString(PyExc_TypeError,"keywords must be strings");return NULL;}
        int found=-1;
        for(int j=0;j<max;j++) {
            PyObject *name=PyUnicode_InternFromString(parameter(method->mode,j));if(!name)return NULL;
            int equal=name==key?1:PyObject_RichCompareBool(name,key,Py_EQ);Py_DECREF(name);
            if(equal<0)return NULL;
            if(equal) {found=j;break;}
        }
        if(found<0) {PyErr_Format(PyExc_TypeError,"%U() got an unexpected keyword argument '%U'",method->qualname,key);return NULL;}
        if(seen[found]) {PyErr_Format(PyExc_TypeError,"%U() got multiple values for argument '%s'",method->qualname,parameter(method->mode,found));return NULL;}
        values[found]=args[n+i];seen[found]=1;
    }
    if(n>max) {
        if(min==max)PyErr_Format(PyExc_TypeError,"%U() takes %d positional argument%s but %zd %s given",method->qualname,max,max==1?"":"s",n,n==1?"was":"were");
        else PyErr_Format(PyExc_TypeError,"%U() takes from %d to %d positional arguments but %zd %s given",method->qualname,min,max,n,n==1?"was":"were");
        return NULL;
    }
    int need=0;for(int j=0;j<min;j++)need+=!seen[j];
    if(need) {missing(method,need,0,seen,min);return NULL;}
    return run(method,values);
}
static PyObject *method_get(PyObject *self,PyObject *obj,PyObject *type) {
    (void)type;
    if(!method_ready((Method *)self))return NULL;
    if(obj==NULL || obj==Py_None)return Py_NewRef(self);
    return PyMethod_New(self,obj);
}
static int method_traverse(Method *m,visitproc visit,void *arg) {
    Py_VISIT(Py_TYPE(m));Py_VISIT(m->module);Py_VISIT(m->owner);Py_VISIT(m->name);Py_VISIT(m->qualname);Py_VISIT(m->running);Py_VISIT(m->boundary_code);return 0;
}
static int method_clear(Method *m) {Py_CLEAR(m->module);Py_CLEAR(m->owner);Py_CLEAR(m->name);Py_CLEAR(m->qualname);Py_CLEAR(m->running);Py_CLEAR(m->boundary_code);return 0;}
static void method_dealloc(Method *m) {PyTypeObject *type=Py_TYPE(m);PyObject_GC_UnTrack(m);method_clear(m);type->tp_free((PyObject *)m);Py_DECREF(type);}
static PyObject *method_name(Method *m,void *closure) {(void)closure;if(!m->name){PyErr_SetString(PyExc_TypeError,"uninitialized native HIA method");return NULL;}return Py_NewRef(m->name);}
static PyObject *method_qualname(Method *m,void *closure) {(void)closure;if(!m->qualname){PyErr_SetString(PyExc_TypeError,"uninitialized native HIA method");return NULL;}return Py_NewRef(m->qualname);}
static PyObject *method_defaults(Method *m,void *closure) {(void)closure;if(!method_ready(m))return NULL;return m->mode==0?PyTuple_Pack(1,Py_None):Py_NewRef(Py_None);}
static PyGetSetDef method_getset[]={{"__name__",(getter)method_name,NULL,NULL,NULL},{"__qualname__",(getter)method_qualname,NULL,NULL,NULL},{"__defaults__",(getter)method_defaults,NULL,NULL,NULL},{NULL}};
static PyType_Slot method_slots[]={{Py_tp_call,PyVectorcall_Call},{Py_tp_descr_get,method_get},{Py_tp_traverse,method_traverse},{Py_tp_clear,method_clear},{Py_tp_dealloc,method_dealloc},{Py_tp_getset,method_getset},{0,NULL}};
static PyType_Spec method_spec={"_hia_verified_record_mechanical.NativeMethod",sizeof(Method),0,Py_TPFLAGS_DEFAULT|Py_TPFLAGS_HAVE_GC|Py_TPFLAGS_HAVE_VECTORCALL|Py_TPFLAGS_DISALLOW_INSTANTIATION,method_slots};
static PyObject *new_method(PyObject *module,unsigned int mode,const char *name) {
    ModuleState *s=state(module);Method *m=(Method *)((PyTypeObject *)s->method_type)->tp_alloc((PyTypeObject *)s->method_type,0);
    if(!m)return NULL;
    m->module=Py_NewRef(module);m->mode=mode;m->vectorcall=method_call;
    if(mode==8 || mode==9 || mode==16) {
        const char *original=mode==8?"_dataclass_getstate":mode==9?"_dataclass_setstate":"_replace";
        m->name=PyUnicode_FromString(original);m->qualname=PyUnicode_FromString(original);
    } else {
        m->name=PyUnicode_FromString(name);m->qualname=PyUnicode_FromFormat("VerifiedProgram.%s",name);
    }
    m->boundary_code=(PyObject *)PyCode_NewEmpty("<native HIA VerifiedProgram>",name,1);
    if(mode==5)m->running=PySet_New(NULL);
    if(!m->name || !m->qualname || !m->boundary_code || (mode==5 && !m->running)) {Py_DECREF(m);return NULL;}
    return (PyObject *)m;
}
static int add_field(PyObject *dc,PyObject *fields,PyObject *name,PyObject *annotation,int optional) {
    PyObject *field=PyObject_GetAttrString(dc,"field"),*args=PyTuple_New(0),*kw=Py_BuildValue("{s:O}","kw_only",Py_False),*kind=PyObject_GetAttrString(dc,"_FIELD");
    if(optional && kw && PyDict_SetItemString(kw,"default",Py_None)<0) {Py_DECREF(kw);kw=NULL;}
    PyObject *obj=field&&args&&kw&&kind?PyObject_Call(field,args,kw):NULL;
    Py_XDECREF(field);Py_XDECREF(args);Py_XDECREF(kw);
    int rc=-1;
    if(obj && PyObject_SetAttrString(obj,"name",name)==0 && PyObject_SetAttrString(obj,"type",annotation)==0 && PyObject_SetAttrString(obj,"_field_type",kind)==0)rc=PyDict_SetItem(fields,name,obj);
    Py_XDECREF(obj);Py_XDECREF(kind);return rc;
}
static PyObject *make_type(PyObject *module) {
    ModuleState *s=state(module);PyObject *dc=PyImport_ImportModule("dataclasses"),*dict=PyDict_New(),*fields=PyDict_New(),*annotations=PyDict_New();
    PyObject *name=PyUnicode_FromString("VerifiedProgram"),*base=PyTuple_Pack(1,(PyObject *)&PyBaseObject_Type),*old=NULL,*result=NULL;
    PyObject *type0=PyUnicode_FromString("bytes"),*type1=PyUnicode_FromString("bytes | None");
    PyObject *methods[16]={0};
    if(!dc || !dict || !fields || !annotations || !name || !base || !type0 || !type1)goto done;
    s->frozen_error=PyObject_GetAttrString(dc,"FrozenInstanceError");if(!s->frozen_error)goto done;
    if(add_field(dc,fields,s->literals[0],type0,0)<0 || add_field(dc,fields,s->literals[1],type1,1)<0 ||
       PyDict_SetItem(annotations,s->literals[0],type0)<0 || PyDict_SetItem(annotations,s->literals[1],type1)<0)goto done;
    PyObject *params_type=PyObject_GetAttrString(dc,"_DataclassParams");
#if HIA_DATACLASS_PARAMS_LEGACY
    PyObject *params=params_type?PyObject_CallFunctionObjArgs(params_type,Py_True,Py_True,Py_True,Py_False,Py_False,Py_True,NULL):NULL;
#else
    PyObject *params=params_type?PyObject_CallFunctionObjArgs(params_type,Py_True,Py_True,Py_True,Py_False,Py_False,Py_True,Py_True,Py_False,Py_True,Py_False,NULL):NULL;
#endif
    Py_XDECREF(params_type);if(!params)goto done;
    int err=PyDict_SetItemString(dict,"__dataclass_params__",params);Py_DECREF(params);if(err<0)goto done;
    if(PyDict_SetItemString(dict,"__dataclass_fields__",fields)<0 || PyDict_SetItemString(dict,"__annotations__",annotations)<0)goto done;
    PyObject *mod=PyUnicode_FromString("hepta.hia_program"),*doc=PyUnicode_FromString("Immutable bytes, not an unforgeable receipt; consumers reverify them."),*slots=PyTuple_Pack(2,s->literals[0],s->literals[1]);
    if(!mod || !doc || !slots) {Py_XDECREF(mod);Py_XDECREF(doc);Py_XDECREF(slots);goto done;}
    err=PyDict_SetItemString(dict,"__module__",mod) || PyDict_SetItemString(dict,"__doc__",doc) || PyDict_SetItemString(dict,"__match_args__",slots);
    Py_DECREF(mod);Py_DECREF(doc);if(err) {Py_DECREF(slots);goto done;}
    const char *names[]={"__init__","__hash__","__eq__","__setattr__","__delattr__","__repr__","canonical_json","__getstate__","__setstate__","sha256","input_sha256","as_dict","scalar_entrypoints","normalization_report","report","__replace__"};
    const unsigned int modes[]={0,1,2,3,4,5,6,8,9,10,11,12,13,14,15,16};
    for(unsigned int i=0;i<16;i++) {
        methods[i]=new_method(module,modes[i],names[i]);if(!methods[i]) {Py_DECREF(slots);goto done;}
        if(i==15) {
            if(PyModule_AddObjectRef(module,"_replace",methods[i])<0) {Py_DECREF(slots);goto done;}
#if !HIA_RECORD_HAS_REPLACE
            continue;
#endif
        }
        PyObject *value=i==6 || i==9 || i==10 || i==12 || i==13?PyObject_CallFunctionObjArgs((PyObject *)&PyProperty_Type,methods[i],NULL):Py_NewRef(methods[i]);
        if(!value) {Py_DECREF(slots);goto done;}
        err=PyDict_SetItemString(dict,names[i],value);Py_DECREF(value);if(err<0) {Py_DECREF(slots);goto done;}
    }
    /* Bind the actual dataclasses closure owner observed by this build.
       The HIA type/field branches consume this real type reference. */
    if(PyDict_SetItemString(dict,"structured_bytes",Py_None)<0) {Py_DECREF(slots);goto done;}
    old=PyObject_CallFunctionObjArgs((PyObject *)&PyType_Type,name,base,dict,NULL);
    if(!old) {Py_DECREF(slots);goto done;}
    ((Method *)methods[3])->owner=Py_NewRef(old);((Method *)methods[4])->owner=Py_NewRef(old);
    if(PyDict_DelItemString(dict,"structured_bytes")<0 || PyDict_SetItemString(dict,"__slots__",slots)<0) {Py_DECREF(slots);goto done;}
    Py_DECREF(slots);
    result=PyObject_CallFunctionObjArgs((PyObject *)&PyType_Type,name,base,dict,NULL);
#if HIA_FROZEN_SLOT_OWNER_IS_FINAL
    if(result) {
        Py_SETREF(((Method *)methods[3])->owner,Py_NewRef(result));
        Py_SETREF(((Method *)methods[4])->owner,Py_NewRef(result));
    }
#endif
done:
    for(int i=0;i<16;i++)Py_XDECREF(methods[i]);
    Py_XDECREF(dc);Py_XDECREF(dict);Py_XDECREF(fields);Py_XDECREF(annotations);Py_XDECREF(name);Py_XDECREF(base);Py_XDECREF(old);Py_XDECREF(type0);Py_XDECREF(type1);return result;
}
static PyObject *image_bytes(PyObject *module,PyObject *unused) {(void)module;(void)unused;return PyBytes_FromStringAndSize((const char *)hia_verified_record_policy,hia_verified_record_policy_end-(const unsigned char *)hia_verified_record_policy);}
static PyObject *bind_payload_globals(PyObject *module,PyObject *args) {
    PyObject *globals,*builtins;
    if(!PyArg_ParseTuple(args,"OO:bind_payload_globals",&globals,&builtins))return NULL;
    if(!PyDict_Check(globals)) {PyErr_SetString(PyExc_TypeError,"payload globals must be a dict");return NULL;}
    ModuleState *s=state(module);
    PyObject *old_globals=s->payload_globals,*old_builtins=s->payload_builtins;
    s->payload_globals=Py_NewRef(globals);s->payload_builtins=Py_NewRef(builtins);
    Py_XDECREF(old_globals);Py_XDECREF(old_builtins);
    Py_RETURN_NONE;
}
static PyObject *build_profile(PyObject *module,PyObject *unused) {
    (void)module;(void)unused;
    return Py_BuildValue("{s:i,s:i,s:i,s:i,s:i,s:i,s:i,s:i,s:i}",
        "python_minor",PY_MINOR_VERSION,"policy_profile",HIA_RECORD_POLICY_PROFILE,
        "frozen_owner_is_final",HIA_FROZEN_SLOT_OWNER_IS_FINAL,
        "has_replace",HIA_RECORD_HAS_REPLACE,"dataclass_params_legacy",HIA_DATACLASS_PARAMS_LEGACY,
        "generator_close_created_retains",HIA_GENERATOR_CLOSE_CREATED_RETAINS,
        "generator_close_started_retains",HIA_GENERATOR_CLOSE_STARTED_RETAINS,
        "generator_throw_warn",HIA_GENERATOR_THROW_WARN,"generator_policy_profile",HIA_GENERATOR_POLICY_PROFILE);
}
static PyMethodDef module_methods[]={{"policy_image",image_bytes,METH_NOARGS,NULL},{"bind_payload_globals",bind_payload_globals,METH_VARARGS,NULL},{"build_profile",build_profile,METH_NOARGS,NULL},{NULL}};
static int module_traverse(PyObject *module,visitproc visit,void *arg) {ModuleState *s=state(module);Py_VISIT(s->method_type);Py_VISIT(s->record_type);Py_VISIT(s->frozen_error);Py_VISIT(s->field_names);Py_VISIT(s->dataclasses);Py_VISIT(s->original_fields);Py_VISIT(s->dataclass_builtins);for(int i=0;i<14;i++)Py_VISIT(s->literals[i]);for(int i=0;i<10;i++)Py_VISIT(s->state_literals[i]);Py_VISIT(s->payload_globals);Py_VISIT(s->payload_builtins);for(int i=0;i<2;i++)Py_VISIT(s->payload_literals[i]);for(int i=0;i<80;i++)Py_VISIT(s->report_literals[i]);for(int i=0;i<REPLACE_LITERALS;i++)Py_VISIT(s->replace_literals[i]);Py_VISIT(s->report_keywords);Py_VISIT(s->report_generator_type);return 0;}
static int module_clear(PyObject *module) {ModuleState *s=state(module);Py_CLEAR(s->method_type);Py_CLEAR(s->record_type);Py_CLEAR(s->frozen_error);Py_CLEAR(s->field_names);Py_CLEAR(s->dataclasses);Py_CLEAR(s->original_fields);Py_CLEAR(s->dataclass_builtins);for(int i=0;i<14;i++)Py_CLEAR(s->literals[i]);for(int i=0;i<10;i++)Py_CLEAR(s->state_literals[i]);Py_CLEAR(s->payload_globals);Py_CLEAR(s->payload_builtins);for(int i=0;i<2;i++)Py_CLEAR(s->payload_literals[i]);for(int i=0;i<80;i++)Py_CLEAR(s->report_literals[i]);for(int i=0;i<REPLACE_LITERALS;i++)Py_CLEAR(s->replace_literals[i]);Py_CLEAR(s->report_keywords);Py_CLEAR(s->report_generator_type);return 0;}
static int module_exec(PyObject *module) {
    ModuleState *s=state(module);
    s->dataclasses=PyImport_ImportModule("dataclasses");if(!s->dataclasses)return -1;
    s->original_fields=PyObject_GetAttrString(s->dataclasses,"fields");if(!s->original_fields)return -1;
    s->dataclass_builtins=PyObject_GetAttrString(s->original_fields,"__builtins__");
    if(!s->dataclass_builtins || !PyDict_Check(s->dataclass_builtins)) {if(!PyErr_Occurred())PyErr_SetString(PyExc_ImportError,"unsupported dataclasses builtins profile");return -1;}
    for(unsigned int i=0;i<14;i++) {
        unsigned char request[48]={0},reply[64]={0},work[48]={0};memcpy(request,"HIAVPQ01",8);put(request,8,7);put(request,40,i);
        uint32_t rc=hia_verified_record_policy(request,48,reply,64,work,48);
        if(rc!=3 || memcmp(reply,"HIAVPL01",8) || word(reply,8)>48) {PyErr_SetString(PyExc_ImportError,"HIA record literals refused");return -1;}
        s->literals[i]=PyUnicode_DecodeUTF8((const char *)reply+16,(Py_ssize_t)word(reply,8),"strict");if(!s->literals[i])return -1;PyUnicode_InternInPlace(&s->literals[i]);
    }
    for(unsigned int i=0;i<10;i++) {
        unsigned char request[48]={0},reply[64]={0},work[48]={0};memcpy(request,"HIAVSQ01",8);put(request,8,2);put(request,40,i);
        uint32_t rc=hia_verified_record_policy(request,48,reply,64,work,48);
        if(rc!=3 || memcmp(reply,"HIAVSL01",8) || word(reply,8)>48) {PyErr_SetString(PyExc_ImportError,"HIA state literals refused");return -1;}
        s->state_literals[i]=PyUnicode_DecodeUTF8((const char *)reply+16,(Py_ssize_t)word(reply,8),"strict");if(!s->state_literals[i])return -1;PyUnicode_InternInPlace(&s->state_literals[i]);
    }
    for(unsigned int i=0;i<2;i++) {
        unsigned char request[48]={0},reply[64]={0},work[48]={0};
        memcpy(request,"HIAVHQ01",8);put(request,8,2);put(request,40,i);
        uint32_t rc=hia_verified_record_policy(request,48,reply,64,work,48);
        if(rc!=3 || memcmp(reply,"HIAVHL01",8) || word(reply,8)>48) {PyErr_SetString(PyExc_ImportError,"HIA payload property literals refused");return -1;}
        s->payload_literals[i]=PyUnicode_DecodeUTF8((const char *)reply+16,(Py_ssize_t)word(reply,8),"strict");
        if(!s->payload_literals[i])return -1;
        PyUnicode_InternInPlace(&s->payload_literals[i]);
    }
    PyObject *names=PyTuple_Pack(2,s->literals[0],s->literals[1]);s->field_names=names?PyFrozenSet_New(names):NULL;Py_XDECREF(names);if(!s->field_names)return -1;
    s->method_type=PyType_FromModuleAndSpec(module,&method_spec,NULL);if(!s->method_type)return -1;
    ((PyTypeObject *)s->method_type)->tp_vectorcall_offset=offsetof(Method,vectorcall);
    if(report_module_init(module)<0)return -1;
    s->record_type=make_type(module);if(!s->record_type)return -1;
    return PyModule_AddObjectRef(module,"VerifiedProgram",s->record_type);
}
static PyModuleDef_Slot module_slots[]={{Py_mod_exec,module_exec},{0,NULL}};
static struct PyModuleDef module_def={PyModuleDef_HEAD_INIT,"_hia_verified_record_mechanical",NULL,sizeof(ModuleState),module_methods,module_slots,module_traverse,module_clear,NULL};
PyMODINIT_FUNC PyInit__hia_verified_record_mechanical(void) {return PyModuleDef_Init(&module_def);}
