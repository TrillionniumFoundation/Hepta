/* CPython object primitives for the HIA VerifiedProgram record owner.
 * Record storage and GC are the real CPython two-slot heap type. No old
 * dataclass function, Python evaluator, or closed-graph serialization runs.
 * Full ABI, GIL, Linux x86-64; 3.12 development and actual 3.14 qualification.
 */
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <frameobject.h>
#include <stdint.h>
#include <stddef.h>
#include <string.h>

#if PY_MAJOR_VERSION != 3 || (PY_MINOR_VERSION != 12 && PY_MINOR_VERSION != 14)
#error "This mechanical primitive profile requires CPython 3.12 or 3.14"
#endif
#if defined(Py_GIL_DISABLED) || !defined(__linux__) || !defined(__x86_64__)
#error "This is the qualified GIL Linux x86-64 primitive profile"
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
static PyObject *run(Method *method,PyObject *const *args) {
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
    put(request,8,state_mode?method->mode-8:payload?method->mode-10:method->mode);put(request,32,PY_MINOR_VERSION);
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
        switch(op) {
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
    if(mode==8 || mode==9) {
        const char *original=mode==8?"_dataclass_getstate":"_dataclass_setstate";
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
    PyObject *methods[11]={0};
    if(!dc || !dict || !fields || !annotations || !name || !base || !type0 || !type1)goto done;
    s->frozen_error=PyObject_GetAttrString(dc,"FrozenInstanceError");if(!s->frozen_error)goto done;
    if(add_field(dc,fields,s->literals[0],type0,0)<0 || add_field(dc,fields,s->literals[1],type1,1)<0 ||
       PyDict_SetItem(annotations,s->literals[0],type0)<0 || PyDict_SetItem(annotations,s->literals[1],type1)<0)goto done;
    PyObject *params_type=PyObject_GetAttrString(dc,"_DataclassParams");
    PyObject *params=params_type?PyObject_CallFunctionObjArgs(params_type,Py_True,Py_True,Py_True,Py_False,Py_False,Py_True,Py_True,Py_False,Py_True,Py_False,NULL):NULL;
    Py_XDECREF(params_type);if(!params)goto done;
    int err=PyDict_SetItemString(dict,"__dataclass_params__",params);Py_DECREF(params);if(err<0)goto done;
    if(PyDict_SetItemString(dict,"__dataclass_fields__",fields)<0 || PyDict_SetItemString(dict,"__annotations__",annotations)<0)goto done;
    PyObject *mod=PyUnicode_FromString("hepta.hia_program"),*doc=PyUnicode_FromString("Immutable bytes, not an unforgeable receipt; consumers reverify them."),*slots=PyTuple_Pack(2,s->literals[0],s->literals[1]);
    if(!mod || !doc || !slots) {Py_XDECREF(mod);Py_XDECREF(doc);Py_XDECREF(slots);goto done;}
    err=PyDict_SetItemString(dict,"__module__",mod) || PyDict_SetItemString(dict,"__doc__",doc) || PyDict_SetItemString(dict,"__match_args__",slots);
    Py_DECREF(mod);Py_DECREF(doc);if(err) {Py_DECREF(slots);goto done;}
    const char *names[]={"__init__","__hash__","__eq__","__setattr__","__delattr__","__repr__","canonical_json","__getstate__","__setstate__","sha256","input_sha256"};
    const unsigned int modes[]={0,1,2,3,4,5,6,8,9,10,11};
    for(unsigned int i=0;i<11;i++) {
        methods[i]=new_method(module,modes[i],names[i]);if(!methods[i]) {Py_DECREF(slots);goto done;}
        PyObject *value=i==6 || i>=9?PyObject_CallFunctionObjArgs((PyObject *)&PyProperty_Type,methods[i],NULL):Py_NewRef(methods[i]);
        if(!value) {Py_DECREF(slots);goto done;}
        err=PyDict_SetItemString(dict,names[i],value);Py_DECREF(value);if(err<0) {Py_DECREF(slots);goto done;}
    }
    /* The original frozen slots decorator retains its pre-slots class in
       the frozen-setter closure. Preserve that real super() behavior. */
    if(PyDict_SetItemString(dict,"structured_bytes",Py_None)<0) {Py_DECREF(slots);goto done;}
    old=PyObject_CallFunctionObjArgs((PyObject *)&PyType_Type,name,base,dict,NULL);
    if(!old) {Py_DECREF(slots);goto done;}
    ((Method *)methods[3])->owner=Py_NewRef(old);((Method *)methods[4])->owner=Py_NewRef(old);
    if(PyDict_DelItemString(dict,"structured_bytes")<0 || PyDict_SetItemString(dict,"__slots__",slots)<0) {Py_DECREF(slots);goto done;}
    Py_DECREF(slots);
    result=PyObject_CallFunctionObjArgs((PyObject *)&PyType_Type,name,base,dict,NULL);
done:
    for(int i=0;i<11;i++)Py_XDECREF(methods[i]);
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
static PyMethodDef module_methods[]={{"policy_image",image_bytes,METH_NOARGS,NULL},{"bind_payload_globals",bind_payload_globals,METH_VARARGS,NULL},{NULL}};
static int module_traverse(PyObject *module,visitproc visit,void *arg) {ModuleState *s=state(module);Py_VISIT(s->method_type);Py_VISIT(s->record_type);Py_VISIT(s->frozen_error);Py_VISIT(s->field_names);Py_VISIT(s->dataclasses);Py_VISIT(s->original_fields);Py_VISIT(s->dataclass_builtins);for(int i=0;i<14;i++)Py_VISIT(s->literals[i]);for(int i=0;i<10;i++)Py_VISIT(s->state_literals[i]);Py_VISIT(s->payload_globals);Py_VISIT(s->payload_builtins);for(int i=0;i<2;i++)Py_VISIT(s->payload_literals[i]);return 0;}
static int module_clear(PyObject *module) {ModuleState *s=state(module);Py_CLEAR(s->method_type);Py_CLEAR(s->record_type);Py_CLEAR(s->frozen_error);Py_CLEAR(s->field_names);Py_CLEAR(s->dataclasses);Py_CLEAR(s->original_fields);Py_CLEAR(s->dataclass_builtins);for(int i=0;i<14;i++)Py_CLEAR(s->literals[i]);for(int i=0;i<10;i++)Py_CLEAR(s->state_literals[i]);Py_CLEAR(s->payload_globals);Py_CLEAR(s->payload_builtins);for(int i=0;i<2;i++)Py_CLEAR(s->payload_literals[i]);return 0;}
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
    s->record_type=make_type(module);if(!s->record_type)return -1;
    return PyModule_AddObjectRef(module,"VerifiedProgram",s->record_type);
}
static PyModuleDef_Slot module_slots[]={{Py_mod_exec,module_exec},{0,NULL}};
static struct PyModuleDef module_def={PyModuleDef_HEAD_INIT,"_hia_verified_record_mechanical",NULL,sizeof(ModuleState),module_methods,module_slots,module_traverse,module_clear,NULL};
PyMODINIT_FUNC PyInit__hia_verified_record_mechanical(void) {return PyModuleDef_Init(&module_def);}
