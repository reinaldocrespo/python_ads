#ifndef ADS_H
#define ADS_H

/* ace.h requires these before inclusion */
#ifndef WIN32
#define WIN32
#endif
#ifndef x64
#define x64
#endif

#define PY_SSIZE_T_CLEAN
#include <Python.h>

/* ace.h uses ULONGLONG/LONGLONG from windows.h */
#include <windows.h>
#include "ace.h"

/* -----------------------------------------------------------------------
 * Exception
 * --------------------------------------------------------------------- */
extern PyObject *AdsError;

/* -----------------------------------------------------------------------
 * Forward-declared type objects (definitions live in each .c file)
 * --------------------------------------------------------------------- */
extern PyTypeObject AdsConnectionType;
extern PyTypeObject AdsStatementType;
extern PyTypeObject AdsTableType;
extern PyTypeObject AdsTransactionType;
extern PyTypeObject AdsDictionaryType;
extern PyTypeObject AdsPreparedType;

/* -----------------------------------------------------------------------
 * Internal object structs — PyObject_HEAD must be the first member
 * --------------------------------------------------------------------- */
typedef struct {
    PyObject_HEAD
    ADSHANDLE hConn;
    int       closed;
} AdsConnectionObject;

typedef struct {
    PyObject_HEAD
    ADSHANDLE  hStmt;
    ADSHANDLE  hCursor;
    UNSIGNED16 numFields;
    int        eof;
} AdsStatementObject;

typedef struct {
    PyObject_HEAD
    ADSHANDLE hTable;
    int       closed;
} AdsTableObject;

typedef struct {
    PyObject_HEAD
    ADSHANDLE hConn;   /* borrowed — connection owns it */
    int       active;
} AdsTransactionObject;

typedef struct {
    PyObject_HEAD
    ADSHANDLE hDict;
    int       owned;   /* 1 = owns handle and must disconnect; 0 = borrowed */
} AdsDictionaryObject;

typedef struct {
    PyObject_HEAD
    ADSHANDLE hStmt;
    int       closed;
} AdsPreparedObject;

/* -----------------------------------------------------------------------
 * Shared helpers (defined in ads_module.c)
 * --------------------------------------------------------------------- */
/* Set AdsError from an ACE error code + context string */
void ads_set_error(UNSIGNED32 code, const char *ctx);

/* Read one field from an open cursor/table handle into a new PyObject */
PyObject *ads_field_to_pyobject(ADSHANDLE hCursor, const char *fieldName);

/* Build a dict of all fields for the current record of hCursor */
PyObject *ads_cursor_row_dict(ADSHANDLE hCursor, UNSIGNED16 numFields);

#endif /* ADS_H */
