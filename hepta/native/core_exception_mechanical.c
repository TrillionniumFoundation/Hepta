/* Mechanical CPython object-effect transport for the HIA exception owner.
 *
 * The HIA image supplies the operation sequence, operand slots and literals.
 * This file does not execute the retained original Python function body.
 * The function object is only the source of globals, builtins and class cell.
 *
 * Full CPython ABI, GIL, Linux x86-64.  This is a constructor-body component,
 * not an admission of its callable binding, traceback frames or GC schedule.
 */
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <opcode.h>
#include <stdint.h>
#include <string.h>

#if !defined(__x86_64__) || !defined(__linux__) || defined(Py_GIL_DISABLED)
#error "This mechanical transport requires GIL CPython on Linux x86-64"
#endif

/* CPython 3.14 moved these declarations into internal headers.  The target
 * qualification pins the full interpreter ABI and verifies both exports.
 */
#if PY_VERSION_HEX >= 0x030E0000
PyAPI_FUNC(PyObject *) _PyUnicode_JoinArray(PyObject *, PyObject *const *, Py_ssize_t);
PyAPI_FUNC(PyObject *) _PySuper_Lookup(PyTypeObject *, PyObject *, PyObject *, int *);
#endif
#if PY_VERSION_HEX < 0x030C0000 || PY_VERSION_HEX >= 0x030F0000
#error "This mechanical transport is scoped to CPython 3.12 through 3.14"
#endif

extern uint32_t hia_core_exception_policy(const void *, uint64_t, void *, uint64_t, void *, uint64_t);
extern const unsigned char hia_core_exception_policy_end[];

typedef struct {
    PyObject *literal[5];
    PyObject *empty;
    PyObject *class_name;
} MechanicalState;

static uint64_t load64(const unsigned char *p) {
    uint64_t value;
    memcpy(&value, p, sizeof(value));
    return value;
}
static void store64(unsigned char *p, uint64_t value) {
    memcpy(p, &value, sizeof(value));
}

static PyObject *protocol_error(const char *message) {
    PyErr_SetString(PyExc_SystemError, message);
    return NULL;
}

static PyObject *name_error(PyObject *message, PyObject *name) {
    PyObject *error = PyObject_CallOneArg(PyExc_NameError, message);
    if (error == NULL) {
        return NULL;
    }
    if (PyObject_SetAttrString(error, "name", name) < 0) {
        Py_DECREF(error);
        return NULL;
    }
    PyErr_SetObject(PyExc_NameError, error);
    Py_DECREF(error);
    return NULL;
}

/* Match LOAD_GLOBAL's dictionary lookup and name-bearing NameError.
 * Values are obtained at the requested effect, after the code assignment.
 */
static PyObject *lookup_global(PyFunctionObject *function, PyObject *name) {
    PyObject *value = PyDict_GetItemWithError(function->func_globals, name);
    if (value != NULL) {
        return Py_NewRef(value);
    }
    if (PyErr_Occurred()) {
        return NULL;
    }
    if (PyDict_CheckExact(function->func_builtins)) {
        value = PyDict_GetItemWithError(function->func_builtins, name);
        if (value != NULL) {
            return Py_NewRef(value);
        }
        if (PyErr_Occurred()) {
            return NULL;
        }
    }
    else {
        value = PyObject_GetItem(function->func_builtins, name);
        if (value != NULL) {
            return value;
        }
        if (!PyErr_ExceptionMatches(PyExc_KeyError)) {
            return NULL;
        }
        PyErr_Clear();
    }
    PyObject *message = PyUnicode_FromFormat("name '%U' is not defined", name);
    if (message == NULL) {
        return NULL;
    }
    PyObject *result = name_error(message, name);
    Py_DECREF(message);
    return result;
}

/* The cold LOAD_SUPER_ATTR primitive.  The hot CPython specialization has
 * different allocation behavior; no equality of that GC schedule is claimed.
 */
static int method_lookup_specialized(PyCodeObject *code) {
    PyObject *raw = PyCode_GetCode(code);
    if (raw == NULL) {
        return -1;
    }
    const unsigned char *bytes = (const unsigned char *)PyBytes_AS_STRING(raw);
    Py_ssize_t length = PyBytes_GET_SIZE(raw);
    Py_ssize_t found = -1;
    for (Py_ssize_t i = 0; i + 1 < length; i += 2) {
        if (bytes[i] == LOAD_SUPER_ATTR) {
            if (found >= 0 || !(bytes[i + 1] & 1)) {
                Py_DECREF(raw);
                protocol_error("constructor metadata has an ambiguous super instruction");
                return -1;
            }
            found = i;
        }
    }
    Py_DECREF(raw);
    if (found < 0) {
        protocol_error("constructor metadata has no method super instruction");
        return -1;
    }
    return ((const unsigned char *)code->co_code_adaptive)[found] == LOAD_SUPER_ATTR_METHOD;
}

/* Full-ABI mechanical equivalent of the specialized CPython super lookup.
 * This follows the object primitive in CPython Objects/typeobject.c; it does
 * not decide a constructor effect.  In particular a method descriptor must
 * retain the separate receiver instead of binding a method-wrapper early.
 */
static PyObject *specialized_super(MechanicalState *state, PyTypeObject *declaring, PyObject *self,
                                   PyObject *name, PyObject **receiver) {
#if PY_VERSION_HEX >= 0x030E0000
    (void)state;
    int method = 0;
    PyObject *result = _PySuper_Lookup(declaring, self, name,
        Py_TYPE(self)->tp_getattro == PyObject_GenericGetAttr ? &method : NULL);
    if (result != NULL && method) {
        *receiver = self;
    }
    return result;
#else
    PyTypeObject *actual = NULL;
    if (PyType_Check(self) && PyType_IsSubtype((PyTypeObject *)self, declaring)) {
        actual = (PyTypeObject *)Py_NewRef(self);
    }
    else if (PyType_IsSubtype(Py_TYPE(self), declaring)) {
        actual = (PyTypeObject *)Py_NewRef(Py_TYPE(self));
    }
    else {
        PyObject *claimed;
#if PY_VERSION_HEX >= 0x030D0000
        int found = PyObject_GetOptionalAttr(self, state->class_name, &claimed);
#else
        int found = _PyObject_LookupAttr(self, state->class_name, &claimed);
#endif
        if (found < 0) {
            return NULL;
        }
        if (claimed != NULL && PyType_Check(claimed) &&
            (PyTypeObject *)claimed != Py_TYPE(self) &&
            PyType_IsSubtype((PyTypeObject *)claimed, declaring)) {
            actual = (PyTypeObject *)claimed;
        }
        else {
            Py_XDECREF(claimed);
#if PY_VERSION_HEX >= 0x030E0000
            PyErr_Format(PyExc_TypeError,
                "super(type, obj): obj (%s %.200s) is not an instance or subtype of type (%.200s).",
                PyType_Check(self) ? "type" : "instance of",
                PyType_Check(self) ? ((PyTypeObject *)self)->tp_name : Py_TYPE(self)->tp_name,
                declaring->tp_name);
#else
            PyErr_SetString(PyExc_TypeError,
                "super(type, obj): obj must be an instance or subtype of type");
#endif
            return NULL;
        }
    }
    PyObject *mro = Py_XNewRef(actual->tp_mro);
    PyObject *result = NULL;
    if (mro != NULL) {
        Py_ssize_t n = PyTuple_GET_SIZE(mro), i;
        for (i = 0; i + 1 < n; ++i) {
            if (PyTuple_GET_ITEM(mro, i) == (PyObject *)declaring) {
                break;
            }
        }
        for (++i; i < n; ++i) {
            PyObject *dictionary = PyType_GetDict((PyTypeObject *)PyTuple_GET_ITEM(mro, i));
            if (dictionary == NULL) {
                break;
            }
            result = Py_XNewRef(PyDict_GetItemWithError(dictionary, name));
            Py_DECREF(dictionary);
            if (result != NULL || PyErr_Occurred()) {
                break;
            }
        }
        Py_DECREF(mro);
    }
    if (result != NULL) {
        if (Py_TYPE(self)->tp_getattro == PyObject_GenericGetAttr &&
            PyType_HasFeature(Py_TYPE(result), Py_TPFLAGS_METHOD_DESCRIPTOR)) {
            *receiver = self;  /* borrowed from the live primary argument */
        }
        else {
            descrgetfunc getter = Py_TYPE(result)->tp_descr_get;
            if (getter != NULL) {
                PyObject *bound = getter(result, self == (PyObject *)actual ? NULL : self,
                                        (PyObject *)actual);
                Py_SETREF(result, bound);
            }
        }
    }
    else if (!PyErr_Occurred()) {
        PyObject *arguments[2] = {(PyObject *)declaring, self};
        PyObject *super_object = PyObject_Vectorcall((PyObject *)&PySuper_Type, arguments, 2, NULL);
        if (super_object != NULL) {
            result = PyObject_GenericGetAttr(super_object, name);
            Py_DECREF(super_object);
        }
    }
    Py_DECREF(actual);
    return result;
#endif
}

static PyObject *lookup_super(MechanicalState *state, PyObject *function_object,
                              PyCodeObject *code, PyObject *self, PyObject *name,
                              PyObject **receiver) {
    PyFunctionObject *function = (PyFunctionObject *)function_object;
    PyObject *factory = lookup_global(function, state->literal[4]);
    if (factory == NULL) {
        return NULL;
    }
    PyObject *closure = function->func_closure;
    if (closure == NULL || PyTuple_GET_SIZE(closure) != 1 ||
        !PyCell_Check(PyTuple_GET_ITEM(closure, 0))) {
        Py_DECREF(factory);
        return protocol_error("the constructor metadata requires exactly one class cell");
    }
    PyObject *class_object = PyCell_Get(PyTuple_GET_ITEM(closure, 0));
    if (class_object == NULL) {
        Py_DECREF(factory);
        if (!PyErr_Occurred()) {
            PyObject *message = PyUnicode_FromString(
                "cannot access free variable '__class__' where it is not associated with a value in enclosing scope");
            if (message != NULL) {
                (void)name_error(message, state->class_name);
            }
            Py_XDECREF(message);
        }
        return NULL;
    }
    PyObject *super_object;
    if (factory == (PyObject *)&PySuper_Type) {
        int specialized = method_lookup_specialized(code);
        if (specialized < 0) {
            Py_DECREF(class_object);
            Py_DECREF(factory);
            return NULL;
        }
        if (specialized && PyType_Check(class_object)) {
            PyObject *result = specialized_super(state, (PyTypeObject *)class_object, self, name, receiver);
            Py_DECREF(class_object);
            Py_DECREF(factory);
            return result;
        }
        if (!PyType_Check(class_object)) {
            PyErr_Format(PyExc_RuntimeError,
                         "super(): __class__ is not a type (%s)", Py_TYPE(class_object)->tp_name);
            Py_DECREF(class_object);
            Py_DECREF(factory);
            return NULL;
        }
        PyObject *arguments[2] = {class_object, self};
        super_object = PyObject_Vectorcall(factory, arguments, 2, NULL);
    }
    else {
        super_object = PyObject_CallNoArgs(factory);
    }
    Py_DECREF(class_object);
    Py_DECREF(factory);
    if (super_object == NULL) {
        return NULL;
    }
    PyObject *result = PyObject_GetAttr(super_object, name);
    Py_DECREF(super_object);
    return result;
}

static void retire_preserving_error(PyObject **objects) {
    PyObject *type, *value, *traceback;
    PyErr_Fetch(&type, &value, &traceback);
    for (int i = 8; i >= 4; --i) {
        Py_CLEAR(objects[i]);
    }
    PyErr_Restore(type, value, traceback);
}

static PyObject *initialize(PyObject *module, PyObject *const *args, Py_ssize_t nargs) {
    if (nargs != 4 || !PyFunction_Check(args[0])) {
        PyErr_SetString(PyExc_TypeError,
            "initialize requires (constructor_metadata, self, message, code)");
        return NULL;
    }
    MechanicalState *state = PyModule_GetState(module);
    if (state == NULL || state->empty == NULL) {
        return protocol_error("mechanical module state is unavailable");
    }
    PyObject *objects[9] = {args[1], args[2], args[3], args[0], NULL, NULL, NULL, NULL, NULL};
    /* The current interpreter frame likewise retains its entry code object. */
    PyCodeObject *code = (PyCodeObject *)Py_NewRef(((PyFunctionObject *)args[0])->func_code);
    PyObject *receiver = NULL;
    unsigned char request[32] = {0}, effect[64] = {0}, work[32] = {0};
    memcpy(request, "HIAECQ01", 8);
    uint64_t feedback = 0;
    for (unsigned int count = 0; count < 16; ++count) {
        store64(request + 16, feedback);
        uint32_t status = hia_core_exception_policy(request, sizeof(request), effect, sizeof(effect), work, sizeof(work));
        if (status == 0) {
            for (int i = 4; i < 9; ++i) {
                if (objects[i] != NULL) {
                    protocol_error("HIA completion retained an owned object");
                    retire_preserving_error(objects);
                    Py_DECREF(code);
                    return NULL;
                }
            }
            Py_DECREF(code);
            Py_RETURN_NONE;
        }
        if (status == 2 && feedback == 2 && PyErr_Occurred()) {
            retire_preserving_error(objects);
            Py_DECREF(code);
            return NULL;
        }
        if (status != 1 || feedback == 2 || memcmp(effect, "HIAECE01", 8) != 0) {
            protocol_error("invalid native exception effect result");
            retire_preserving_error(objects);
            Py_DECREF(code);
            return NULL;
        }
        uint64_t opcode = load64(effect + 8), a = load64(effect + 16), b = load64(effect + 24);
        uint64_t destination = load64(effect + 32), literal = load64(effect + 40);
        if (a >= 9 || b >= 9 || destination >= 9 || literal >= 5 || load64(effect + 48) != 0) {
            protocol_error("invalid native exception object operand");
            retire_preserving_error(objects);
            Py_DECREF(code);
            return NULL;
        }
        int error = 0;
        PyObject *produced = NULL;
        switch (opcode) {
        case 1:
            if (objects[a] == NULL || objects[b] == NULL) {
                protocol_error("empty attribute operand"); error = 1; break;
            }
            error = PyObject_SetAttr(objects[a], state->literal[literal], objects[b]) < 0;
            break;
        case 2:
            if (objects[a] == NULL || !PyFunction_Check(objects[a]) || objects[b] == NULL) {
                protocol_error("invalid super lookup operand"); error = 1; break;
            }
            produced = lookup_super(state, objects[a], code, objects[b], state->literal[literal], &receiver);
            error = produced == NULL;
            break;
        case 3:
            if (objects[a] == NULL) {
                protocol_error("empty format operand"); error = 1; break;
            }
            produced = PyUnicode_CheckExact(objects[a]) ? Py_NewRef(objects[a]) : PyObject_Format(objects[a], NULL);
            error = produced == NULL;
            break;
        case 4: {
            if (objects[a] == NULL || objects[b] == NULL) {
                protocol_error("empty join operand"); error = 1; break;
            }
            PyObject *pieces[3] = {objects[a], state->literal[literal], objects[b]};
            produced = _PyUnicode_JoinArray(state->empty, pieces, 3);
            error = produced == NULL;
            break;
        }
        case 5:
            if (a < 4 || objects[a] == NULL) {
                protocol_error("invalid owned retirement"); error = 1; break;
            }
            Py_CLEAR(objects[a]);
            if (a == 4) {
                receiver = NULL;
            }
            break;
        case 6:
            if (objects[a] == NULL || objects[b] == NULL) {
                protocol_error("empty call operand"); error = 1; break;
            }
            if (receiver != NULL) {
                PyObject *arguments[2] = {receiver, objects[b]};
                produced = PyObject_Vectorcall(objects[a], arguments, 2, NULL);
                receiver = NULL;
            }
            else {
                produced = PyObject_CallOneArg(objects[a], objects[b]);
            }
            error = produced == NULL;
            break;
        default:
            protocol_error("unknown native object effect"); error = 1; break;
        }
        if (produced != NULL) {
            if (destination < 4 || objects[destination] != NULL) {
                Py_DECREF(produced);
                protocol_error("invalid owned result destination");
                error = 1;
            }
            else {
                objects[destination] = produced;
            }
        }
        feedback = error ? 2 : 1;
    }
    protocol_error("native exception effect count exceeded");
    retire_preserving_error(objects);
    Py_DECREF(code);
    return NULL;
}

static PyObject *image(PyObject *module, PyObject *ignored) {
    (void)module;
    (void)ignored;
    const char *start = (const char *)(uintptr_t)&hia_core_exception_policy;
    return PyBytes_FromStringAndSize(start, (const char *)hia_core_exception_policy_end - start);
}

static PyMethodDef methods[] = {
    {"initialize", (PyCFunction)(void(*)(void))initialize, METH_FASTCALL,
     "Execute native HIA constructor policy with borrowed function metadata and PyObjects."},
    {"policy_image", image, METH_NOARGS, "Return the actual embedded native image for custody verification."},
    {NULL, NULL, 0, NULL}
};

static int traverse(PyObject *module, visitproc visit, void *arg) {
    MechanicalState *state = PyModule_GetState(module);
    for (int i = 0; i < 5; ++i) {
        Py_VISIT(state->literal[i]);
    }
    Py_VISIT(state->empty);
    Py_VISIT(state->class_name);
    return 0;
}
static int clear(PyObject *module) {
    MechanicalState *state = PyModule_GetState(module);
    for (int i = 0; i < 5; ++i) {
        Py_CLEAR(state->literal[i]);
    }
    Py_CLEAR(state->empty);
    Py_CLEAR(state->class_name);
    return 0;
}
static void free_module(void *module) {
    (void)clear((PyObject *)module);
}

static int execute_module(PyObject *module) {
    MechanicalState *state = PyModule_GetState(module);
    unsigned char request[32] = {0}, reply[64] = {0}, unused[32] = {0};
    memcpy(request, "HIAECQ01", 8);
    store64(request + 8, 1);
    for (uint64_t i = 0; i < 5; ++i) {
        store64(request + 24, i);
        uint32_t status = hia_core_exception_policy(request, sizeof(request), reply, sizeof(reply), unused, sizeof(unused));
        uint64_t n = load64(reply + 8), flags = load64(reply + 16);
        if (status != 3 || memcmp(reply, "HIAECL01", 8) != 0 || load64(reply + 24) != i || n > 32 || flags > 1) {
            protocol_error("invalid native literal reply");
            return -1;
        }
        state->literal[i] = PyUnicode_DecodeUTF8((const char *)reply + 32, (Py_ssize_t)n, "strict");
        if (state->literal[i] == NULL) {
            return -1;
        }
        if (flags) {
            PyUnicode_InternInPlace(&state->literal[i]);
        }
    }
    state->empty = PyUnicode_FromString("");
    state->class_name = state->empty == NULL ? NULL : PyUnicode_InternFromString("__class__");
    if (state->class_name == NULL || PyModule_AddObjectRef(module, "DEFAULT_CODE", state->literal[3]) < 0) {
        return -1;
    }
    return 0;
}

static PyModuleDef_Slot slots[] = {
    {Py_mod_exec, execute_module},
#if PY_VERSION_HEX >= 0x030C0000
    {Py_mod_multiple_interpreters, Py_MOD_PER_INTERPRETER_GIL_SUPPORTED},
#endif
#if PY_VERSION_HEX >= 0x030D0000
    {Py_mod_gil, Py_MOD_GIL_USED},
#endif
    {0, NULL}
};
static struct PyModuleDef definition = {
    PyModuleDef_HEAD_INIT,
    "_hia_core_exception_mechanical",
    "Mechanical PyObject transport for a native HIA constructor policy.",
    sizeof(MechanicalState), methods, slots, traverse, clear, free_module
};
PyMODINIT_FUNC PyInit__hia_core_exception_mechanical(void) {
    return PyModuleDef_Init(&definition);
}
