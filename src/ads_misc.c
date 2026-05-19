/*
 * ads_misc.c — AdsTransaction and AdsDictionary Python types.
 *
 * AdsTransaction:
 *   commit()        rollback()      is_active() -> bool
 *   __enter__ / __exit__  (auto-rollback on exception)
 *
 * AdsDictionary:
 *   open(path, server_type=ADS_REMOTE_SERVER, user="", password="",
 *        options=ADS_CHECKRIGHTS) classmethod
 *   from_connection(conn)  classmethod
 *   close()
 *   get_table_property(table_name, property) -> str
 *   get_database_property(property) -> str
 */
#include "ads.h"

/* ======================================================================
 * AdsTransaction
 * ====================================================================== */

#define CHECK_TX(self) \
    do { \
        if (!(self)->active || (self)->hConn == 0) { \
            PyErr_SetString(AdsError, "transaction is not active"); \
            return NULL; \
        } \
    } while (0)

/* tp_new — only created internally */
static PyObject *AdsTransaction_new(PyTypeObject *type, PyObject *args, PyObject *kwds)
{
    AdsTransactionObject *self = (AdsTransactionObject *)type->tp_alloc(type, 0);
    if (self) {
        self->hConn  = 0;
        self->active = 0;
    }
    return (PyObject *)self;
}

static void AdsTransaction_dealloc(AdsTransactionObject *self)
{
    if (self->active && self->hConn)
        AdsRollbackTransaction(self->hConn);
    Py_TYPE(self)->tp_free((PyObject *)self);
}

static PyObject *AdsTransaction_commit(AdsTransactionObject *self,
                                        PyObject *Py_UNUSED(ignored))
{
    UNSIGNED32 ulRet;
    CHECK_TX(self);
    ulRet = AdsCommitTransaction(self->hConn);
    self->active = 0;
    if (ulRet != AE_SUCCESS) { ads_set_error(ulRet, "commit"); return NULL; }
    Py_RETURN_NONE;
}

static PyObject *AdsTransaction_rollback(AdsTransactionObject *self,
                                          PyObject *Py_UNUSED(ignored))
{
    UNSIGNED32 ulRet;
    CHECK_TX(self);
    ulRet = AdsRollbackTransaction(self->hConn);
    self->active = 0;
    if (ulRet != AE_SUCCESS) { ads_set_error(ulRet, "rollback"); return NULL; }
    Py_RETURN_NONE;
}

static PyObject *AdsTransaction_is_active(AdsTransactionObject *self,
                                           PyObject *Py_UNUSED(ignored))
{
    return PyBool_FromLong(self->active);
}

/* Context manager — commit on success, rollback on exception */
static PyObject *AdsTransaction_enter(AdsTransactionObject *self,
                                       PyObject *Py_UNUSED(ignored))
{
    CHECK_TX(self);
    Py_INCREF(self);
    return (PyObject *)self;
}

static PyObject *AdsTransaction_exit(AdsTransactionObject *self, PyObject *args)
{
    PyObject *exc_type, *exc_val, *exc_tb;
    if (!PyArg_ParseTuple(args, "OOO", &exc_type, &exc_val, &exc_tb))
        return NULL;

    if (self->active && self->hConn) {
        if (exc_type != Py_None) {
            AdsRollbackTransaction(self->hConn);
        } else {
            UNSIGNED32 ulRet = AdsCommitTransaction(self->hConn);
            if (ulRet != AE_SUCCESS) {
                ads_set_error(ulRet, "transaction commit on exit");
                self->active = 0;
                return NULL;
            }
        }
        self->active = 0;
    }

    Py_RETURN_FALSE; /* don't suppress exceptions */
}

static PyObject *AdsTransaction_repr(AdsTransactionObject *self)
{
    return PyUnicode_FromFormat("<AdsTransaction active=%s>",
                                self->active ? "True" : "False");
}

static PyMethodDef AdsTransaction_methods[] = {
    {"commit",    (PyCFunction)AdsTransaction_commit,    METH_NOARGS,  "Commit the transaction."},
    {"rollback",  (PyCFunction)AdsTransaction_rollback,  METH_NOARGS,  "Roll back the transaction."},
    {"is_active", (PyCFunction)AdsTransaction_is_active, METH_NOARGS,  "Return True if transaction is still active."},
    {"__enter__", (PyCFunction)AdsTransaction_enter,     METH_NOARGS,  NULL},
    {"__exit__",  (PyCFunction)AdsTransaction_exit,      METH_VARARGS, NULL},
    {NULL, NULL, 0, NULL}
};

PyTypeObject AdsTransactionType = {
    PyVarObject_HEAD_INIT(NULL, 0)
    .tp_name      = "ads.AdsTransaction",
    .tp_basicsize = sizeof(AdsTransactionObject),
    .tp_itemsize  = 0,
    .tp_dealloc   = (destructor)AdsTransaction_dealloc,
    .tp_repr      = (reprfunc)AdsTransaction_repr,
    .tp_flags     = Py_TPFLAGS_DEFAULT,
    .tp_doc       = "AdsTransaction — returned by AdsConnection.begin_transaction().",
    .tp_methods   = AdsTransaction_methods,
    .tp_new       = AdsTransaction_new,
};

/* ======================================================================
 * AdsDictionary
 * ====================================================================== */

#define CHECK_DICT(self) \
    do { \
        if ((self)->hDict == 0) { \
            PyErr_SetString(AdsError, "dictionary is closed"); \
            return NULL; \
        } \
    } while (0)

static PyObject *AdsDictionary_new(PyTypeObject *type, PyObject *args, PyObject *kwds)
{
    AdsDictionaryObject *self = (AdsDictionaryObject *)type->tp_alloc(type, 0);
    if (self) {
        self->hDict = 0;
        self->owned = 0;
    }
    return (PyObject *)self;
}

static void AdsDictionary_dealloc(AdsDictionaryObject *self)
{
    if (self->hDict && self->owned)
        AdsDisconnect(self->hDict);
    Py_TYPE(self)->tp_free((PyObject *)self);
}

/* -----------------------------------------------------------------------
 * open(path, ...) classmethod
 * --------------------------------------------------------------------- */
static PyObject *AdsDictionary_open(PyObject *cls, PyObject *args, PyObject *kwds)
{
    static char *kwlist[] = {"path", "server_type", "user", "password", "options", NULL};

    const char *path       = NULL;
    int         serverType = ADS_REMOTE_SERVER;
    const char *user       = "";
    const char *password   = "";
    int         options    = ADS_CHECKRIGHTS;
    ADSHANDLE   hConn = 0;
    UNSIGNED32  ulRet;
    AdsDictionaryObject *self;

    if (!PyArg_ParseTupleAndKeywords(args, kwds, "s|issi", kwlist,
                                     &path, &serverType, &user, &password, &options))
        return NULL;

    ulRet = AdsConnect60(
        (UNSIGNED8 *)path,
        (UNSIGNED16)serverType,
        (UNSIGNED8 *)user,
        (UNSIGNED8 *)password,
        (UNSIGNED32)options,
        &hConn);

    if (ulRet != AE_SUCCESS) {
        ads_set_error(ulRet, "AdsDictionary.open");
        return NULL;
    }

    self = (AdsDictionaryObject *)((PyTypeObject *)cls)->tp_alloc((PyTypeObject *)cls, 0);
    if (!self) { AdsDisconnect(hConn); return NULL; }

    self->hDict = hConn;
    self->owned = 1;
    return (PyObject *)self;
}

/* -----------------------------------------------------------------------
 * from_connection(conn) classmethod — borrow the connection handle
 * --------------------------------------------------------------------- */
static PyObject *AdsDictionary_from_connection(PyObject *cls, PyObject *args)
{
    PyObject *connObj = NULL;
    AdsDictionaryObject *self;

    if (!PyArg_ParseTuple(args, "O", &connObj))
        return NULL;

    if (!PyObject_IsInstance(connObj, (PyObject *)&AdsConnectionType)) {
        PyErr_SetString(PyExc_TypeError, "expected AdsConnection");
        return NULL;
    }

    {
        AdsConnectionObject *conn = (AdsConnectionObject *)connObj;
        if (conn->closed || !conn->hConn) {
            PyErr_SetString(AdsError, "connection is closed");
            return NULL;
        }

        self = (AdsDictionaryObject *)((PyTypeObject *)cls)->tp_alloc((PyTypeObject *)cls, 0);
        if (!self) return NULL;
        self->hDict = conn->hConn;
        self->owned = 0; /* borrowed — connection manages lifetime */
    }

    return (PyObject *)self;
}

/* -----------------------------------------------------------------------
 * close()
 * --------------------------------------------------------------------- */
static PyObject *AdsDictionary_close(AdsDictionaryObject *self, PyObject *Py_UNUSED(ignored))
{
    if (self->hDict && self->owned) {
        AdsDisconnect(self->hDict);
        self->hDict = 0;
    } else {
        self->hDict = 0;
    }
    Py_RETURN_NONE;
}

/* -----------------------------------------------------------------------
 * get_table_property(table_name, property) -> str
 * property is an UNSIGNED32 constant (e.g. ADS_DD_TABLE_PATH)
 * --------------------------------------------------------------------- */
static PyObject *AdsDictionary_get_table_property(AdsDictionaryObject *self, PyObject *args)
{
    const char *tableName;
    unsigned long prop;
    char       buf[4096];
    UNSIGNED16 usLen = (UNSIGNED16)(sizeof(buf) - 1);
    UNSIGNED32 ulRet;

    CHECK_DICT(self);
    if (!PyArg_ParseTuple(args, "sk", &tableName, &prop))
        return NULL;

    ulRet = AdsDDGetTableProperty(self->hDict,
                                   (UNSIGNED8 *)tableName,
                                   (UNSIGNED16)prop,
                                   (UNSIGNED8 *)buf, &usLen);
    if (ulRet != AE_SUCCESS) { ads_set_error(ulRet, "get_table_property"); return NULL; }
    buf[usLen] = '\0';

    return PyUnicode_DecodeUTF8(buf, usLen, "replace");
}

/* -----------------------------------------------------------------------
 * get_database_property(property) -> str
 * --------------------------------------------------------------------- */
static PyObject *AdsDictionary_get_database_property(AdsDictionaryObject *self, PyObject *args)
{
    unsigned long prop;
    char          buf[4096];
    UNSIGNED16    usLen = (UNSIGNED16)(sizeof(buf) - 1);
    UNSIGNED32    ulRet;

    CHECK_DICT(self);
    if (!PyArg_ParseTuple(args, "k", &prop))
        return NULL;

    ulRet = AdsDDGetDatabaseProperty(self->hDict,
                                      (UNSIGNED16)prop,
                                      (UNSIGNED8 *)buf, &usLen);
    if (ulRet != AE_SUCCESS) { ads_set_error(ulRet, "get_database_property"); return NULL; }
    buf[usLen] = '\0';

    return PyUnicode_DecodeUTF8(buf, usLen, "replace");
}

/* -----------------------------------------------------------------------
 * __enter__ / __exit__
 * --------------------------------------------------------------------- */
static PyObject *AdsDictionary_enter(AdsDictionaryObject *self, PyObject *Py_UNUSED(ignored))
{
    CHECK_DICT(self);
    Py_INCREF(self);
    return (PyObject *)self;
}

static PyObject *AdsDictionary_exit(AdsDictionaryObject *self, PyObject *args)
{
    PyObject *exc_type, *exc_val, *exc_tb;
    if (!PyArg_ParseTuple(args, "OOO", &exc_type, &exc_val, &exc_tb))
        return NULL;
    AdsDictionary_close(self, NULL);
    Py_RETURN_FALSE;
}

static PyObject *AdsDictionary_repr(AdsDictionaryObject *self)
{
    if (!self->hDict)
        return PyUnicode_FromString("<AdsDictionary (closed)>");
    return PyUnicode_FromFormat("<AdsDictionary handle=%p owned=%d>",
                                (void *)self->hDict, self->owned);
}

static PyMethodDef AdsDictionary_methods[] = {
    {"open",                   (PyCFunction)AdsDictionary_open,                   METH_CLASS|METH_VARARGS|METH_KEYWORDS, "open(path, ...) -> AdsDictionary"},
    {"from_connection",        (PyCFunction)AdsDictionary_from_connection,        METH_CLASS|METH_VARARGS,               "from_connection(conn) -> AdsDictionary"},
    {"close",                  (PyCFunction)AdsDictionary_close,                  METH_NOARGS,  "Close the dictionary connection."},
    {"get_table_property",     (PyCFunction)AdsDictionary_get_table_property,     METH_VARARGS, "get_table_property(table, prop) -> str"},
    {"get_database_property",  (PyCFunction)AdsDictionary_get_database_property,  METH_VARARGS, "get_database_property(prop) -> str"},
    {"__enter__",              (PyCFunction)AdsDictionary_enter,                  METH_NOARGS,  NULL},
    {"__exit__",               (PyCFunction)AdsDictionary_exit,                   METH_VARARGS, NULL},
    {NULL, NULL, 0, NULL}
};

PyTypeObject AdsDictionaryType = {
    PyVarObject_HEAD_INIT(NULL, 0)
    .tp_name      = "ads.AdsDictionary",
    .tp_basicsize = sizeof(AdsDictionaryObject),
    .tp_itemsize  = 0,
    .tp_dealloc   = (destructor)AdsDictionary_dealloc,
    .tp_repr      = (reprfunc)AdsDictionary_repr,
    .tp_flags     = Py_TPFLAGS_DEFAULT,
    .tp_doc       = "AdsDictionary — data dictionary (ADS) access.",
    .tp_methods   = AdsDictionary_methods,
    .tp_new       = AdsDictionary_new,
};
