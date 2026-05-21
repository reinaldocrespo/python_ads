/*
 * ads_prepared.c — AdsPreparedStatement Python type.
 *
 * Returned by AdsConnection.prepare(sql).
 *
 * Methods:
 *   bind_string(name, value)                  — AdsSetString   (str + memo)
 *   bind_int(name, value)                     — AdsSetLong
 *   bind_double(name, value)                  — AdsSetDouble
 *   bind_bool(name, value)                    — AdsSetLogical
 *   bind_date(name, value)                    — AdsSetDate  (str "CCYYMMDD")
 *   bind_timestamp(name, value)               — AdsSetString ("YYYY-MM-DD HH:MM:SS")
 *   bind_money(name, value)                   — AdsSetMoney (SIGNED64 scaled)
 *   bind_binary(name, data, type=ADS_BINARY)  — AdsSetBinary (bytes)
 *   bind_null(name)                           — AdsSetNull
 *   bind(name, value)                         — auto-detect Python type
 *   execute()                                 — AdsStatement (SELECT) or True (DML)
 *   param_count()                             — int
 *   close()
 *   __enter__ / __exit__
 */
#include "ads.h"

#define CHECK_PREP(self) \
    do { \
        if ((self)->closed || (self)->hStmt == 0) { \
            PyErr_SetString(AdsError, "prepared statement is closed"); \
            return NULL; \
        } \
    } while (0)

/* Strip leading ':' so callers may pass either "name" or ":name". */
static const char *prep_param_name(const char *name, char *buf, size_t bufsz)
{
    if (name[0] == ':') {
        snprintf(buf, bufsz, "%s", name + 1);
        return buf;
    }
    return name;
}

/* -----------------------------------------------------------------------
 * tp_new (created internally by AdsConnection.prepare)
 * --------------------------------------------------------------------- */
static PyObject *AdsPrepared_new(PyTypeObject *type, PyObject *args, PyObject *kwds)
{
    AdsPreparedObject *self = (AdsPreparedObject *)type->tp_alloc(type, 0);
    if (self) {
        self->hStmt  = 0;
        self->closed = 1;
    }
    return (PyObject *)self;
}

/* -----------------------------------------------------------------------
 * tp_dealloc
 * --------------------------------------------------------------------- */
static void AdsPrepared_dealloc(AdsPreparedObject *self)
{
    if (!self->closed && self->hStmt)
        AdsCloseSQLStatement(self->hStmt);
    Py_TYPE(self)->tp_free((PyObject *)self);
}

/* -----------------------------------------------------------------------
 * close()
 * --------------------------------------------------------------------- */
static PyObject *AdsPrepared_close(AdsPreparedObject *self, PyObject *Py_UNUSED(ignored))
{
    if (!self->closed && self->hStmt) {
        AdsCloseSQLStatement(self->hStmt);
        self->hStmt  = 0;
        self->closed = 1;
    }
    Py_RETURN_NONE;
}

/* -----------------------------------------------------------------------
 * param_count() -> int
 * --------------------------------------------------------------------- */
static PyObject *AdsPrepared_param_count(AdsPreparedObject *self, PyObject *Py_UNUSED(ignored))
{
    UNSIGNED16 usCount = 0;
    CHECK_PREP(self);
    AdsGetNumParams(self->hStmt, &usCount);
    return PyLong_FromLong((long)usCount);
}

/* -----------------------------------------------------------------------
 * bind_string(name, value) -> None
 * --------------------------------------------------------------------- */
static PyObject *AdsPrepared_bind_string(AdsPreparedObject *self, PyObject *args)
{
    const char *name, *value;
    Py_ssize_t  value_len;
    UNSIGNED32  ulRet;
    char        nbuf[256];
    const char *pname;

    CHECK_PREP(self);
    if (!PyArg_ParseTuple(args, "ss#", &name, &value, &value_len))
        return NULL;

    pname = prep_param_name(name, nbuf, sizeof(nbuf));
    ulRet = AdsSetString(self->hStmt, (UNSIGNED8 *)pname,
                         (UNSIGNED8 *)value, (UNSIGNED32)value_len);
    if (ulRet != AE_SUCCESS) {
        ads_set_error(ulRet, "AdsPreparedStatement.bind_string");
        return NULL;
    }
    Py_RETURN_NONE;
}

/* -----------------------------------------------------------------------
 * bind_int(name, value) -> None
 * --------------------------------------------------------------------- */
static PyObject *AdsPrepared_bind_int(AdsPreparedObject *self, PyObject *args)
{
    const char *name;
    long        value;
    UNSIGNED32  ulRet;
    char        nbuf[256];
    const char *pname;

    CHECK_PREP(self);
    if (!PyArg_ParseTuple(args, "sl", &name, &value))
        return NULL;

    pname = prep_param_name(name, nbuf, sizeof(nbuf));
    ulRet = AdsSetLong(self->hStmt, (UNSIGNED8 *)pname, (SIGNED32)value);
    if (ulRet != AE_SUCCESS) {
        ads_set_error(ulRet, "AdsPreparedStatement.bind_int");
        return NULL;
    }
    Py_RETURN_NONE;
}

/* -----------------------------------------------------------------------
 * bind_double(name, value) -> None
 * --------------------------------------------------------------------- */
static PyObject *AdsPrepared_bind_double(AdsPreparedObject *self, PyObject *args)
{
    const char *name;
    double      value;
    UNSIGNED32  ulRet;
    char        nbuf[256];
    const char *pname;

    CHECK_PREP(self);
    if (!PyArg_ParseTuple(args, "sd", &name, &value))
        return NULL;

    pname = prep_param_name(name, nbuf, sizeof(nbuf));
    ulRet = AdsSetDouble(self->hStmt, (UNSIGNED8 *)pname, (DOUBLE)value);
    if (ulRet != AE_SUCCESS) {
        ads_set_error(ulRet, "AdsPreparedStatement.bind_double");
        return NULL;
    }
    Py_RETURN_NONE;
}

/* -----------------------------------------------------------------------
 * bind_bool(name, value) -> None
 * --------------------------------------------------------------------- */
static PyObject *AdsPrepared_bind_bool(AdsPreparedObject *self, PyObject *args)
{
    const char *name;
    int         value;
    UNSIGNED32  ulRet;
    char        nbuf[256];
    const char *pname;

    CHECK_PREP(self);
    if (!PyArg_ParseTuple(args, "sp", &name, &value))
        return NULL;

    pname = prep_param_name(name, nbuf, sizeof(nbuf));
    ulRet = AdsSetLogical(self->hStmt, (UNSIGNED8 *)pname, (UNSIGNED16)(value ? 1 : 0));
    if (ulRet != AE_SUCCESS) {
        ads_set_error(ulRet, "AdsPreparedStatement.bind_bool");
        return NULL;
    }
    Py_RETURN_NONE;
}

/* -----------------------------------------------------------------------
 * bind_date(name, value) -> None
 * value must be "CCYYMMDD" (e.g. "20260521")
 * --------------------------------------------------------------------- */
static PyObject *AdsPrepared_bind_date(AdsPreparedObject *self, PyObject *args)
{
    const char *name, *value;
    Py_ssize_t  value_len;
    UNSIGNED32  ulRet;
    char        nbuf[256];
    const char *pname;

    CHECK_PREP(self);
    if (!PyArg_ParseTuple(args, "ss#", &name, &value, &value_len))
        return NULL;

    pname = prep_param_name(name, nbuf, sizeof(nbuf));
    ulRet = AdsSetDate(self->hStmt, (UNSIGNED8 *)pname,
                       (UNSIGNED8 *)value, (UNSIGNED16)value_len);
    if (ulRet != AE_SUCCESS) {
        ads_set_error(ulRet, "AdsPreparedStatement.bind_date");
        return NULL;
    }
    Py_RETURN_NONE;
}

/* -----------------------------------------------------------------------
 * bind_timestamp(name, value) -> None
 * value format: "YYYY-MM-DD HH:MM:SS"
 * --------------------------------------------------------------------- */
static PyObject *AdsPrepared_bind_timestamp(AdsPreparedObject *self, PyObject *args)
{
    const char *name, *value;
    Py_ssize_t  value_len;
    UNSIGNED32  ulRet;
    char        nbuf[256];
    const char *pname;

    CHECK_PREP(self);
    if (!PyArg_ParseTuple(args, "ss#", &name, &value, &value_len))
        return NULL;

    pname = prep_param_name(name, nbuf, sizeof(nbuf));
    ulRet = AdsSetString(self->hStmt, (UNSIGNED8 *)pname,
                         (UNSIGNED8 *)value, (UNSIGNED32)value_len);
    if (ulRet != AE_SUCCESS) {
        ads_set_error(ulRet, "AdsPreparedStatement.bind_timestamp");
        return NULL;
    }
    Py_RETURN_NONE;
}

/* -----------------------------------------------------------------------
 * bind_money(name, value) -> None
 * value is a SIGNED64 scaled integer (e.g. $10.00 = 100000 for 4-dp fields)
 * --------------------------------------------------------------------- */
static PyObject *AdsPrepared_bind_money(AdsPreparedObject *self, PyObject *args)
{
    const char  *name;
    long long    value;
    UNSIGNED32   ulRet;
    char         nbuf[256];
    const char  *pname;

    CHECK_PREP(self);
    if (!PyArg_ParseTuple(args, "sL", &name, &value))
        return NULL;

    pname = prep_param_name(name, nbuf, sizeof(nbuf));
    ulRet = AdsSetMoney(self->hStmt, (UNSIGNED8 *)pname, (SIGNED64)value);
    if (ulRet != AE_SUCCESS) {
        ads_set_error(ulRet, "AdsPreparedStatement.bind_money");
        return NULL;
    }
    Py_RETURN_NONE;
}

/* -----------------------------------------------------------------------
 * bind_binary(name, data, type=ADS_BINARY) -> None
 * data must be a bytes object; type selects ADS_BINARY/ADS_IMAGE/ADS_RAW
 * --------------------------------------------------------------------- */
static PyObject *AdsPrepared_bind_binary(AdsPreparedObject *self, PyObject *args)
{
    const char  *name;
    const char  *data;
    Py_ssize_t   data_len;
    int          btype = ADS_BINARY;
    UNSIGNED32   ulRet;
    char         nbuf[256];
    const char  *pname;

    CHECK_PREP(self);
    if (!PyArg_ParseTuple(args, "sy#|i", &name, &data, &data_len, &btype))
        return NULL;

    pname = prep_param_name(name, nbuf, sizeof(nbuf));
    ulRet = AdsSetBinary(self->hStmt, (UNSIGNED8 *)pname,
                         (UNSIGNED16)btype,
                         (UNSIGNED32)data_len, 0,
                         (UNSIGNED8 *)data, (UNSIGNED32)data_len);
    if (ulRet != AE_SUCCESS) {
        ads_set_error(ulRet, "AdsPreparedStatement.bind_binary");
        return NULL;
    }
    Py_RETURN_NONE;
}

/* -----------------------------------------------------------------------
 * bind_null(name) -> None
 * --------------------------------------------------------------------- */
static PyObject *AdsPrepared_bind_null(AdsPreparedObject *self, PyObject *args)
{
    const char *name;
    UNSIGNED32  ulRet;
    char        nbuf[256];
    const char *pname;

    CHECK_PREP(self);
    if (!PyArg_ParseTuple(args, "s", &name))
        return NULL;

    pname = prep_param_name(name, nbuf, sizeof(nbuf));
    ulRet = AdsSetNull(self->hStmt, (UNSIGNED8 *)pname);
    if (ulRet != AE_SUCCESS) {
        ads_set_error(ulRet, "AdsPreparedStatement.bind_null");
        return NULL;
    }
    Py_RETURN_NONE;
}

/* -----------------------------------------------------------------------
 * bind(name, value) -> None
 * Auto-detects Python type:
 *   None  → AdsSetNull
 *   bool  → AdsSetLogical  (must check before int; bool is subclass of int)
 *   int   → AdsSetLong
 *   float → AdsSetDouble
 *   str   → AdsSetString
 *   bytes → AdsSetBinary (ADS_BINARY)
 * --------------------------------------------------------------------- */
static PyObject *AdsPrepared_bind(AdsPreparedObject *self, PyObject *args)
{
    const char *name;
    PyObject   *value;
    UNSIGNED32  ulRet = AE_SUCCESS;
    char        nbuf[256];
    const char *pname;

    CHECK_PREP(self);
    if (!PyArg_ParseTuple(args, "sO", &name, &value))
        return NULL;

    pname = prep_param_name(name, nbuf, sizeof(nbuf));

    if (value == Py_None) {
        ulRet = AdsSetNull(self->hStmt, (UNSIGNED8 *)pname);
    } else if (PyBool_Check(value)) {
        ulRet = AdsSetLogical(self->hStmt, (UNSIGNED8 *)pname,
                              (UNSIGNED16)(value == Py_True ? 1 : 0));
    } else if (PyLong_Check(value)) {
        ulRet = AdsSetLong(self->hStmt, (UNSIGNED8 *)pname,
                           (SIGNED32)PyLong_AsLong(value));
    } else if (PyFloat_Check(value)) {
        ulRet = AdsSetDouble(self->hStmt, (UNSIGNED8 *)pname,
                             (DOUBLE)PyFloat_AsDouble(value));
    } else if (PyUnicode_Check(value)) {
        Py_ssize_t  slen;
        const char *sval = PyUnicode_AsUTF8AndSize(value, &slen);
        if (!sval) return NULL;
        ulRet = AdsSetString(self->hStmt, (UNSIGNED8 *)pname,
                             (UNSIGNED8 *)sval, (UNSIGNED32)slen);
    } else if (PyBytes_Check(value)) {
        Py_ssize_t   blen = PyBytes_GET_SIZE(value);
        const char  *bval = PyBytes_AS_STRING(value);
        ulRet = AdsSetBinary(self->hStmt, (UNSIGNED8 *)pname,
                             ADS_BINARY, (UNSIGNED32)blen, 0,
                             (UNSIGNED8 *)bval, (UNSIGNED32)blen);
    } else {
        PyErr_Format(AdsError,
            "AdsPreparedStatement.bind(): unsupported Python type '%s' for parameter '%s'",
            Py_TYPE(value)->tp_name, name);
        return NULL;
    }

    if (ulRet != AE_SUCCESS) {
        ads_set_error(ulRet, "AdsPreparedStatement.bind");
        return NULL;
    }
    Py_RETURN_NONE;
}

/* -----------------------------------------------------------------------
 * execute() -> AdsStatement | True
 * --------------------------------------------------------------------- */
static PyObject *AdsPrepared_execute(AdsPreparedObject *self, PyObject *Py_UNUSED(ignored))
{
    ADSHANDLE  hCursor = 0;
    UNSIGNED32 ulRet;

    CHECK_PREP(self);

    ulRet = AdsExecuteSQL(self->hStmt, &hCursor);
    if (ulRet != AE_SUCCESS) {
        ads_set_error(ulRet, "AdsPreparedStatement.execute");
        return NULL;
    }

    if (hCursor == 0) {
        /* DML/DDL — no result set; statement stays open for re-use */
        Py_RETURN_TRUE;
    }

    /* SELECT — wrap cursor in AdsStatement, transfer handle ownership */
    {
        UNSIGNED16         numFields = 0;
        AdsStatementObject *stmt;

        AdsGetNumFields(hCursor, &numFields);

        stmt = (AdsStatementObject *)AdsStatementType.tp_alloc(&AdsStatementType, 0);
        if (!stmt) {
            AdsCloseTable(hCursor);
            return NULL;
        }
        stmt->hStmt     = self->hStmt;
        stmt->hCursor   = hCursor;
        stmt->numFields = numFields;
        stmt->eof       = 0;

        /* Prepared object no longer owns the handle */
        self->hStmt  = 0;
        self->closed = 1;

        return (PyObject *)stmt;
    }
}

/* -----------------------------------------------------------------------
 * __enter__ / __exit__
 * --------------------------------------------------------------------- */
static PyObject *AdsPrepared_enter(AdsPreparedObject *self, PyObject *Py_UNUSED(ignored))
{
    CHECK_PREP(self);
    Py_INCREF(self);
    return (PyObject *)self;
}

static PyObject *AdsPrepared_exit(AdsPreparedObject *self, PyObject *args)
{
    PyObject *exc_type, *exc_val, *exc_tb;
    if (!PyArg_ParseTuple(args, "OOO", &exc_type, &exc_val, &exc_tb))
        return NULL;
    AdsPrepared_close(self, NULL);
    Py_RETURN_FALSE;
}

/* -----------------------------------------------------------------------
 * tp_repr
 * --------------------------------------------------------------------- */
static PyObject *AdsPrepared_repr(AdsPreparedObject *self)
{
    if (self->closed)
        return PyUnicode_FromString("<AdsPreparedStatement (closed)>");
    return PyUnicode_FromFormat("<AdsPreparedStatement handle=%p>", (void *)self->hStmt);
}

/* -----------------------------------------------------------------------
 * Method table
 * --------------------------------------------------------------------- */
static PyMethodDef AdsPrepared_methods[] = {
    {"bind_string",    (PyCFunction)AdsPrepared_bind_string,    METH_VARARGS, "bind_string(name, value) — bind a str/memo parameter."},
    {"bind_int",       (PyCFunction)AdsPrepared_bind_int,       METH_VARARGS, "bind_int(name, value) — bind an integer parameter."},
    {"bind_double",    (PyCFunction)AdsPrepared_bind_double,    METH_VARARGS, "bind_double(name, value) — bind a float parameter."},
    {"bind_bool",      (PyCFunction)AdsPrepared_bind_bool,      METH_VARARGS, "bind_bool(name, value) — bind a boolean parameter."},
    {"bind_date",      (PyCFunction)AdsPrepared_bind_date,      METH_VARARGS, "bind_date(name, value) — bind a date string 'CCYYMMDD'."},
    {"bind_timestamp", (PyCFunction)AdsPrepared_bind_timestamp, METH_VARARGS, "bind_timestamp(name, value) — bind 'YYYY-MM-DD HH:MM:SS'."},
    {"bind_money",     (PyCFunction)AdsPrepared_bind_money,     METH_VARARGS, "bind_money(name, value) — bind a SIGNED64 scaled money value."},
    {"bind_binary",    (PyCFunction)AdsPrepared_bind_binary,    METH_VARARGS, "bind_binary(name, data, type=ADS_BINARY) — bind bytes."},
    {"bind_null",      (PyCFunction)AdsPrepared_bind_null,      METH_VARARGS, "bind_null(name) — bind NULL."},
    {"bind",           (PyCFunction)AdsPrepared_bind,           METH_VARARGS, "bind(name, value) — auto-detect Python type and bind."},
    {"execute",        (PyCFunction)AdsPrepared_execute,        METH_NOARGS,  "execute() — run the prepared statement; returns AdsStatement or True."},
    {"param_count",    (PyCFunction)AdsPrepared_param_count,    METH_NOARGS,  "param_count() — return number of parameters."},
    {"close",          (PyCFunction)AdsPrepared_close,          METH_NOARGS,  "close() — close the prepared statement."},
    {"__enter__",      (PyCFunction)AdsPrepared_enter,          METH_NOARGS,  NULL},
    {"__exit__",       (PyCFunction)AdsPrepared_exit,           METH_VARARGS, NULL},
    {NULL, NULL, 0, NULL}
};

/* -----------------------------------------------------------------------
 * Type object
 * --------------------------------------------------------------------- */
PyTypeObject AdsPreparedType = {
    PyVarObject_HEAD_INIT(NULL, 0)
    .tp_name      = "ads.AdsPreparedStatement",
    .tp_basicsize = sizeof(AdsPreparedObject),
    .tp_itemsize  = 0,
    .tp_dealloc   = (destructor)AdsPrepared_dealloc,
    .tp_repr      = (reprfunc)AdsPrepared_repr,
    .tp_flags     = Py_TPFLAGS_DEFAULT,
    .tp_doc       = "AdsPreparedStatement — result of AdsConnection.prepare(sql).",
    .tp_methods   = AdsPrepared_methods,
    .tp_new       = AdsPrepared_new,
};
