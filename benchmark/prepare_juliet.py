#!/usr/bin/env python3
"""Prepare the stratified 96-unit Juliet Test Suite for Java v1.3 subset.

Downloads (if missing) or reads .tools/juliet-java-v1.3.zip, extracts the
6 Core CWEs x 8 Flow-Variant Families (48 case groups, 96 entry units),
strips all comments while preserving line structure, bijectively anonymizes
all leaky CWE/bad/good identifiers, generates BenchMocks & BenchDriverMain,
compiles with JDK 17 (--release 8 -g) into benchmark/build/juliet-subset.jar,
and outputs benchmark/ground_truth.json + benchmark/symbol_map.json.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ZIP_PATH = Path(os.getenv("JULIET_ZIP", str(ROOT / ".tools" / "juliet-java-v1.3.zip")))
JULIET_URL = "https://samate.nist.gov/SARD/downloads/test-suites/2017-10-01-juliet-test-suite-for-java-v1-3.zip"
OUT_SRC = ROOT / "benchmark" / "sanitized_src"
BUILD_DIR = ROOT / "benchmark" / "build"
CLASSES_DIR = BUILD_DIR / "classes"
LIB_DIR = ROOT / "benchmark" / "lib"


def resolve_jdk_tool(tool_name: str) -> str:
    """Resolve javac/jar from JDK17_HOME, JAVA_HOME, local .tools/jdk17, or PATH."""
    for env_var in ("JDK17_HOME", "JAVA_HOME"):
        base = os.getenv(env_var)
        if base:
            cand = Path(base) / "bin" / tool_name
            if cand.exists():
                return str(cand)
    local_cand = ROOT / ".tools" / "jdk17" / "bin" / tool_name
    if local_cand.exists():
        return str(local_cand)
    found = shutil.which(tool_name)
    if found:
        return found
    raise RuntimeError(f"Could not find JDK tool '{tool_name}'. Please install JDK 17+ or set JAVA_HOME.")

CWES = [
    {
        "cwe": "CWE89",
        "cwe_name": "SQL_Injection",
        "zip_dir": "Java/src/testcases/CWE89_SQL_Injection/s03",
        "stem": "CWE89_SQL_Injection__getParameter_Servlet_execute_",
        "has_goodB2G": True,
        "sink_patterns": [r"\bsqlStatement\.execute\s*\("],
    },
    {
        "cwe": "CWE78",
        "cwe_name": "OS_Command_Injection",
        "zip_dir": "Java/src/testcases/CWE78_OS_Command_Injection",
        "stem": "CWE78_OS_Command_Injection__getParameter_Servlet_",
        "has_goodB2G": False,
        "sink_patterns": [r"\.exec\s*\("],
    },
    {
        "cwe": "CWE80",
        "cwe_name": "XSS",
        "zip_dir": "Java/src/testcases/CWE80_XSS/s01",
        "stem": "CWE80_XSS__CWE182_Servlet_getParameter_Servlet_",
        "has_goodB2G": False,
        "sink_patterns": [r"\.println\s*\("],
    },
    {
        "cwe": "CWE23",
        "cwe_name": "Relative_Path_Traversal",
        "zip_dir": "Java/src/testcases/CWE23_Relative_Path_Traversal",
        "stem": "CWE23_Relative_Path_Traversal__getParameter_Servlet_",
        "has_goodB2G": False,
        "sink_patterns": [r"new\s+FileInputStream\s*\("],
    },
    {
        "cwe": "CWE113",
        "cwe_name": "HTTP_Response_Splitting",
        "zip_dir": "Java/src/testcases/CWE113_HTTP_Response_Splitting/s02",
        "stem": "CWE113_HTTP_Response_Splitting__getParameter_Servlet_addCookieServlet_",
        "has_goodB2G": True,
        "sink_patterns": [r"\.addCookie\s*\("],
    },
    {
        "cwe": "CWE643",
        "cwe_name": "Xpath_Injection",
        "zip_dir": "Java/src/testcases/CWE643_Xpath_Injection",
        "stem": "CWE643_Xpath_Injection__getParameter_Servlet_",
        "has_goodB2G": True,
        "sink_patterns": [r"\bxPath\.evaluate\s*\("],
    },
]

# 8 Flow-Variant Families
CATEGORIES = [
    ("branch_predicate", "11"),
    ("correlated_flag", "22"),
    ("deep_call_chain", "54"),
    ("field_and_alias", "67_or_68"),
    ("arrays", "66"),
    ("collections", "74"),
    ("serialization", "75"),
    ("polymorphism", "81"),
]

COMMENT_OR_STR_RE = re.compile(
    r'("(?:\\.|[^"\\])*")'
    r"|('(?:\\.|[^'\\])*')"
    r"|(/\*[\s\S]*?\*/)"
    r"|(//[^\r\n]*)"
)


def strip_comments_preserve_lines(code: str) -> str:
    def _repl(m: re.Match) -> str:
        if m.group(1) is not None or m.group(2) is not None:
            return m.group(0)
        comment = m.group(3) if m.group(3) is not None else m.group(4)
        return "\n" * comment.count("\n")

    return COMMENT_OR_STR_RE.sub(_repl, code)


def find_matching_brace(text: str, open_idx: int) -> int:
    depth = 0
    i = open_idx
    n = len(text)
    in_sq = False
    in_dq = False
    while i < n:
        ch = text[i]
        if ch == "\\" and (in_sq or in_dq):
            i += 2
            continue
        if ch == '"' and not in_sq:
            in_dq = not in_dq
        elif ch == "'" and not in_dq:
            in_sq = not in_sq
        elif not in_sq and not in_dq:
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return i
        i += 1
    raise ValueError("Unbalanced braces")


def extract_top_level_methods(class_text: str) -> list[dict]:
    """Find top-level method declarations inside the outermost class body."""
    class_m = re.search(r"\b(?:public\s+)?(?:abstract\s+)?class\s+\w+[^{]*\{", class_text)
    if not class_m:
        return []
    body_start = class_m.end() - 1
    body_end = find_matching_brace(class_text, body_start)

    methods = []
    # Scan for method headers at depth == 1 (direct children of outer class)
    sig_re = re.compile(
        r"(?:public|private|protected)\s+(?:static\s+)?(?:abstract\s+)?"
        r"[\w<>\[\]]+\s+(\w+)\s*\([^)]*\)\s*(?:throws\s+[\w\s,]+)?\s*(\{|;)"
    )
    depth = 0
    i = body_start
    n = body_end
    in_sq = False
    in_dq = False
    pos_depth = {}
    while i <= n:
        ch = class_text[i]
        if ch == "\\" and (in_sq or in_dq):
            i += 2
            continue
        if ch == '"' and not in_sq:
            in_dq = not in_dq
        elif ch == "'" and not in_dq:
            in_sq = not in_sq
        elif not in_sq and not in_dq:
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
        pos_depth[i] = depth
        i += 1

    for m in sig_re.finditer(class_text, body_start + 1, body_end):
        if pos_depth.get(m.start(), -1) != 1:
            continue
        name = m.group(1)
        term = m.group(2)
        if term == "{":
            brace_idx = m.end() - 1
            end_idx = find_matching_brace(class_text, brace_idx)
            methods.append({"name": name, "start": m.start(), "end": end_idx + 1})
        else:
            methods.append({"name": name, "start": m.start(), "end": m.end()})
    return methods


def remove_methods(text: str, keep_names: set[str] | None, drop_names: set[str]) -> str:
    methods = extract_top_level_methods(text)
    spans = []
    for meth in methods:
        n = meth["name"]
        if n in drop_names or (keep_names is not None and n not in keep_names):
            spans.append((meth["start"], meth["end"]))
    if not spans:
        return text
    out = []
    last = 0
    for s, e in sorted(spans):
        out.append(text[last:s])
        # Preserve line count with blank lines
        out.append("\n" * text[s:e].count("\n"))
        last = e
    out.append(text[last:])
    return "".join(out)


def rewrite_package_and_header(text: str) -> str:
    text = re.sub(r"^\s*package\s+[^;]+;", "package juliet.bench.cases;", text, count=1, flags=re.M)
    text = text.replace("extends AbstractTestCaseServlet", "")
    text = text.replace("extends AbstractTestCase", "")
    # Ensure static Servlet/IO imports are available
    if "import juliet.bench.BenchMocks;" not in text:
        text = text.replace(
            "package juliet.bench.cases;",
            "package juliet.bench.cases;\nimport juliet.bench.BenchMocks;",
            1,
        )
    return text


def get_variant_files(cwe_cfg: dict, cat_name: str, variant: str) -> tuple[str, list[str], str]:
    """Return (resolved_variant_id, list_of_suffixes, selected_good_name)."""
    cwe = cwe_cfg["cwe"]
    has_b2g = cwe_cfg["has_goodB2G"]
    if variant == "67_or_68":
        v = "67" if cwe in ("CWE89", "CWE78", "CWE80") else "68"
    else:
        v = variant

    if v == "11":
        suffixes = ["11.java"]
        good = "goodB2G1" if has_b2g else "goodG2B1"
    elif v == "22":
        suffixes = ["22a.java", "22b.java"]
        good = "goodB2G1" if has_b2g else "goodG2B1"
    elif v == "54":
        suffixes = ["54a.java", "54b.java", "54c.java", "54d.java", "54e.java"]
        good = "goodB2G" if has_b2g else "goodG2B"
    elif v in ("66", "67", "74", "75"):
        suffixes = [f"{v}a.java", f"{v}b.java"]
        good = "goodB2G" if has_b2g else "goodG2B"
    elif v == "68":
        suffixes = ["68a.java", "68b.java"]
        # Use goodG2B on 68 so both bad & good write to the static field -> exposes flow-insensitive FP in Tai-e
        good = "goodG2B"
    elif v == "81":
        good = "goodB2G" if has_b2g else "goodG2B"
        suffixes = ["81a.java", "81_base.java", "81_bad.java", f"81_{good}.java"]
    else:
        raise ValueError(f"Unknown variant {v}")
    return v, suffixes, good


def make_mocks_and_io(zf: zipfile.ZipFile) -> None:
    io_orig = zf.read("Java/src/testcasesupport/IO.java").decode("utf-8", errors="replace")
    # Patch getDBConnection to return concrete MockConnection so Tai-e resolves SQL statements
    io_patched = io_orig.replace(
        "return DriverManager.getConnection(dbUrl, dbUsername, dbPassword);",
        "return new juliet.bench.BenchMocks.MockConnection();",
    )
    io_dir = OUT_SRC / "testcasesupport"
    io_dir.mkdir(parents=True, exist_ok=True)
    (io_dir / "IO.java").write_text(io_patched, encoding="utf-8")

    # Also extract AbstractTestCase* just in case anything references them, though we strip extends
    bench_dir = OUT_SRC / "juliet" / "bench"
    bench_dir.mkdir(parents=True, exist_ok=True)

    mocks_code = """package juliet.bench;

import java.io.*;
import java.sql.*;
import java.util.*;
import javax.servlet.*;
import javax.servlet.http.*;

public class BenchMocks {

    public static class MockHttpServletRequest implements HttpServletRequest {
        private String param = "tainted_input";
        public String getParameter(String name) { return param; }
        public String[] getParameterValues(String name) { return new String[]{param}; }
        public Enumeration getParameterNames() { return Collections.enumeration(Collections.singletonList("name")); }
        public Map getParameterMap() { return Collections.emptyMap(); }
        public String getQueryString() { return "name=" + param; }
        public Cookie[] getCookies() { return new Cookie[]{new Cookie("c", param)}; }
        public String getHeader(String name) { return param; }
        public Enumeration getHeaders(String name) { return Collections.enumeration(Collections.singletonList(param)); }
        public Enumeration getHeaderNames() { return Collections.emptyEnumeration(); }
        public int getIntHeader(String name) { return 0; }
        public long getDateHeader(String name) { return 0L; }
        public String getAuthType() { return null; }
        public String getMethod() { return "GET"; }
        public String getPathInfo() { return null; }
        public String getPathTranslated() { return null; }
        public String getContextPath() { return ""; }
        public String getRemoteUser() { return null; }
        public boolean isUserInRole(String role) { return false; }
        public java.security.Principal getUserPrincipal() { return null; }
        public String getRequestedSessionId() { return null; }
        public String getRequestURI() { return "/"; }
        public StringBuffer getRequestURL() { return new StringBuffer("http://localhost/"); }
        public String getServletPath() { return "/"; }
        public HttpSession getSession(boolean create) { return null; }
        public HttpSession getSession() { return null; }
        public boolean isRequestedSessionIdValid() { return false; }
        public boolean isRequestedSessionIdFromCookie() { return false; }
        public boolean isRequestedSessionIdFromURL() { return false; }
        public boolean isRequestedSessionIdFromUrl() { return false; }
        public Object getAttribute(String name) { return null; }
        public Enumeration getAttributeNames() { return Collections.emptyEnumeration(); }
        public String getCharacterEncoding() { return "UTF-8"; }
        public void setCharacterEncoding(String env) {}
        public int getContentLength() { return 0; }
        public String getContentType() { return "text/html"; }
        public ServletInputStream getInputStream() { return null; }
        public String getProtocol() { return "HTTP/1.1"; }
        public String getScheme() { return "http"; }
        public String getServerName() { return "localhost"; }
        public int getServerPort() { return 80; }
        public BufferedReader getReader() { return null; }
        public String getRemoteAddr() { return "127.0.0.1"; }
        public String getRemoteHost() { return "localhost"; }
        public void setAttribute(String name, Object o) {}
        public void removeAttribute(String name) {}
        public Locale getLocale() { return Locale.US; }
        public Enumeration getLocales() { return Collections.emptyEnumeration(); }
        public boolean isSecure() { return false; }
        public RequestDispatcher getRequestDispatcher(String path) { return null; }
        public String getRealPath(String path) { return null; }
        public int getRemotePort() { return 0; }
        public String getLocalName() { return "localhost"; }
        public String getLocalAddr() { return "127.0.0.1"; }
        public int getLocalPort() { return 80; }
    }

    public static class MockHttpServletResponse implements HttpServletResponse {
        private PrintWriter pw = new PrintWriter(new StringWriter());
        public PrintWriter getWriter() { return pw; }
        public void addCookie(Cookie cookie) {}
        public boolean containsHeader(String name) { return false; }
        public String encodeURL(String url) { return url; }
        public String encodeRedirectURL(String url) { return url; }
        public String encodeUrl(String url) { return url; }
        public String encodeRedirectUrl(String url) { return url; }
        public void sendError(int sc, String msg) {}
        public void sendError(int sc) {}
        public void sendRedirect(String location) {}
        public void setDateHeader(String name, long date) {}
        public void addDateHeader(String name, long date) {}
        public void setHeader(String name, String value) {}
        public void addHeader(String name, String value) {}
        public void setIntHeader(String name, int value) {}
        public void addIntHeader(String name, int value) {}
        public void setStatus(int sc) {}
        public void setStatus(int sc, String sm) {}
        public String getCharacterEncoding() { return "UTF-8"; }
        public String getContentType() { return "text/html"; }
        public ServletOutputStream getOutputStream() { return null; }
        public void setCharacterEncoding(String charset) {}
        public void setContentLength(int len) {}
        public void setContentType(String type) {}
        public void setBufferSize(int size) {}
        public int getBufferSize() { return 0; }
        public void flushBuffer() {}
        public void resetBuffer() {}
        public boolean isCommitted() { return false; }
        public void reset() {}
        public void setLocale(Locale loc) {}
        public Locale getLocale() { return Locale.US; }
    }

    public static class MockStatement implements Statement {
        public ResultSet executeQuery(String sql) { return null; }
        public int executeUpdate(String sql) { return 0; }
        public void close() {}
        public int getMaxFieldSize() { return 0; }
        public void setMaxFieldSize(int max) {}
        public int getMaxRows() { return 0; }
        public void setMaxRows(int max) {}
        public void setEscapeProcessing(boolean enable) {}
        public int getQueryTimeout() { return 0; }
        public void setQueryTimeout(int seconds) {}
        public void cancel() {}
        public SQLWarning getWarnings() { return null; }
        public void clearWarnings() {}
        public void setCursorName(String name) {}
        public boolean execute(String sql) { return false; }
        public ResultSet getResultSet() { return null; }
        public int getUpdateCount() { return 0; }
        public boolean getMoreResults() { return false; }
        public void setFetchDirection(int direction) {}
        public int getFetchDirection() { return 0; }
        public void setFetchSize(int rows) {}
        public int getFetchSize() { return 0; }
        public int getResultSetConcurrency() { return 0; }
        public int getResultSetType() { return 0; }
        public void addBatch(String sql) {}
        public void clearBatch() {}
        public int[] executeBatch() { return new int[0]; }
        public Connection getConnection() { return null; }
        public boolean getMoreResults(int current) { return false; }
        public ResultSet getGeneratedKeys() { return null; }
        public int executeUpdate(String sql, int autoGeneratedKeys) { return 0; }
        public int executeUpdate(String sql, int[] columnIndexes) { return 0; }
        public int executeUpdate(String sql, String[] columnNames) { return 0; }
        public boolean execute(String sql, int autoGeneratedKeys) { return false; }
        public boolean execute(String sql, int[] columnIndexes) { return false; }
        public boolean execute(String sql, String[] columnNames) { return false; }
        public int getResultSetHoldability() { return 0; }
        public boolean isClosed() { return false; }
        public void setPoolable(boolean poolable) {}
        public boolean isPoolable() { return false; }
        public void closeOnCompletion() {}
        public boolean isCloseOnCompletion() { return false; }
        public <T> T unwrap(Class<T> iface) { return null; }
        public boolean isWrapperFor(Class<?> iface) { return false; }
    }

    public static class MockPreparedStatement extends MockStatement implements PreparedStatement {
        public ResultSet executeQuery() { return null; }
        public int executeUpdate() { return 0; }
        public void setNull(int parameterIndex, int sqlType) {}
        public void setBoolean(int parameterIndex, boolean x) {}
        public void setByte(int parameterIndex, byte x) {}
        public void setShort(int parameterIndex, short x) {}
        public void setInt(int parameterIndex, int x) {}
        public void setLong(int parameterIndex, long x) {}
        public void setFloat(int parameterIndex, float x) {}
        public void setDouble(int parameterIndex, double x) {}
        public void setBigDecimal(int parameterIndex, java.math.BigDecimal x) {}
        public void setString(int parameterIndex, String x) {}
        public void setBytes(int parameterIndex, byte[] x) {}
        public void setDate(int parameterIndex, java.sql.Date x) {}
        public void setTime(int parameterIndex, java.sql.Time x) {}
        public void setTimestamp(int parameterIndex, java.sql.Timestamp x) {}
        public void setAsciiStream(int parameterIndex, InputStream x, int length) {}
        public void setUnicodeStream(int parameterIndex, InputStream x, int length) {}
        public void setBinaryStream(int parameterIndex, InputStream x, int length) {}
        public void clearParameters() {}
        public void setObject(int parameterIndex, Object x, int targetSqlType) {}
        public void setObject(int parameterIndex, Object x) {}
        public boolean execute() { return false; }
        public void addBatch() {}
        public void setCharacterStream(int parameterIndex, Reader reader, int length) {}
        public void setRef(int parameterIndex, Ref x) {}
        public void setBlob(int parameterIndex, Blob x) {}
        public void setClob(int parameterIndex, Clob x) {}
        public void setArray(int parameterIndex, Array x) {}
        public ResultSetMetaData getMetaData() { return null; }
        public void setDate(int parameterIndex, java.sql.Date x, Calendar cal) {}
        public void setTime(int parameterIndex, java.sql.Time x, Calendar cal) {}
        public void setTimestamp(int parameterIndex, java.sql.Timestamp x, Calendar cal) {}
        public void setNull(int parameterIndex, int sqlType, String typeName) {}
        public void setURL(int parameterIndex, java.net.URL x) {}
        public ParameterMetaData getParameterMetaData() { return null; }
        public void setRowId(int parameterIndex, RowId x) {}
        public void setNString(int parameterIndex, String value) {}
        public void setNCharacterStream(int parameterIndex, Reader value, long length) {}
        public void setNClob(int parameterIndex, NClob value) {}
        public void setClob(int parameterIndex, Reader reader, long length) {}
        public void setBlob(int parameterIndex, InputStream inputStream, long length) {}
        public void setNClob(int parameterIndex, Reader reader, long length) {}
        public void setSQLXML(int parameterIndex, SQLXML xmlObject) {}
        public void setObject(int parameterIndex, Object x, int targetSqlType, int scaleOrLength) {}
        public void setAsciiStream(int parameterIndex, InputStream x, long length) {}
        public void setBinaryStream(int parameterIndex, InputStream x, long length) {}
        public void setCharacterStream(int parameterIndex, Reader reader, long length) {}
        public void setAsciiStream(int parameterIndex, InputStream x) {}
        public void setBinaryStream(int parameterIndex, InputStream x) {}
        public void setCharacterStream(int parameterIndex, Reader reader) {}
        public void setNCharacterStream(int parameterIndex, Reader value) {}
        public void setClob(int parameterIndex, Reader reader) {}
        public void setBlob(int parameterIndex, InputStream inputStream) {}
        public void setNClob(int parameterIndex, Reader reader) {}
    }

    public static class MockConnection implements Connection {
        public Statement createStatement() { return new MockStatement(); }
        public PreparedStatement prepareStatement(String sql) { return new MockPreparedStatement(); }
        public CallableStatement prepareCall(String sql) { return null; }
        public String nativeSQL(String sql) { return sql; }
        public void setAutoCommit(boolean autoCommit) {}
        public boolean getAutoCommit() { return true; }
        public void commit() {}
        public void rollback() {}
        public void close() {}
        public boolean isClosed() { return false; }
        public DatabaseMetaData getMetaData() { return null; }
        public void setReadOnly(boolean readOnly) {}
        public boolean isReadOnly() { return false; }
        public void setCatalog(String catalog) {}
        public String getCatalog() { return null; }
        public void setTransactionIsolation(int level) {}
        public int getTransactionIsolation() { return 0; }
        public SQLWarning getWarnings() { return null; }
        public void clearWarnings() {}
        public Statement createStatement(int a, int b) { return new MockStatement(); }
        public PreparedStatement prepareStatement(String sql, int a, int b) { return new MockPreparedStatement(); }
        public CallableStatement prepareCall(String sql, int a, int b) { return null; }
        public Map<String, Class<?>> getTypeMap() { return null; }
        public void setTypeMap(Map<String, Class<?>> map) {}
        public void setHoldability(int holdability) {}
        public int getHoldability() { return 0; }
        public Savepoint setSavepoint() { return null; }
        public Savepoint setSavepoint(String name) { return null; }
        public void rollback(Savepoint savepoint) {}
        public void releaseSavepoint(Savepoint savepoint) {}
        public Statement createStatement(int a, int b, int c) { return new MockStatement(); }
        public PreparedStatement prepareStatement(String sql, int a, int b, int c) { return new MockPreparedStatement(); }
        public CallableStatement prepareCall(String sql, int a, int b, int c) { return null; }
        public PreparedStatement prepareStatement(String sql, int autoGeneratedKeys) { return new MockPreparedStatement(); }
        public PreparedStatement prepareStatement(String sql, int[] columnIndexes) { return new MockPreparedStatement(); }
        public PreparedStatement prepareStatement(String sql, String[] columnNames) { return new MockPreparedStatement(); }
        public Clob createClob() { return null; }
        public Blob createBlob() { return null; }
        public NClob createNClob() { return null; }
        public SQLXML createSQLXML() { return null; }
        public boolean isValid(int timeout) { return true; }
        public void setClientInfo(String name, String value) {}
        public void setClientInfo(Properties properties) {}
        public String getClientInfo(String name) { return null; }
        public Properties getClientInfo() { return null; }
        public Array createArrayOf(String typeName, Object[] elements) { return null; }
        public Struct createStruct(String typeName, Object[] attributes) { return null; }
        public void setSchema(String schema) {}
        public String getSchema() { return null; }
        public void abort(java.util.concurrent.Executor executor) {}
        public void setNetworkTimeout(java.util.concurrent.Executor executor, int milliseconds) {}
        public int getNetworkTimeout() { return 0; }
        public <T> T unwrap(Class<T> iface) { return null; }
        public boolean isWrapperFor(Class<?> iface) { return false; }
    }
}
"""
    (bench_dir / "BenchMocks.java").write_text(mocks_code, encoding="utf-8")


def main() -> None:
    if not ZIP_PATH.exists():
        print(f"Downloading {JULIET_URL}...")
        urllib.request.urlretrieve(JULIET_URL, ZIP_PATH)

    if OUT_SRC.exists():
        shutil.rmtree(OUT_SRC)
    OUT_SRC.mkdir(parents=True, exist_ok=True)
    cases_dir = OUT_SRC / "juliet" / "bench" / "cases"
    cases_dir.mkdir(parents=True, exist_ok=True)

    ground_truth: list[dict] = []
    symbol_map: dict[str, dict] = {}
    driver_calls: list[str] = []

    with zipfile.ZipFile(ZIP_PATH) as zf:
        make_mocks_and_io(zf)

        case_idx = 0
        for cat_name, cat_variant in CATEGORIES:
            for cwe_cfg in CWES:
                case_idx += 1
                case_id = f"Case_{case_idx:03d}"
                v_id, suffixes, good_name = get_variant_files(cwe_cfg, cat_name, cat_variant)

                # Deterministic per-case flip so entry_alpha is vulnerable ~50% of the time
                flip = int(hashlib.md5(case_id.encode()).hexdigest()[:8], 16) % 2 == 1
                bad_alias = "entry_beta" if flip else "entry_alpha"
                good_alias = "entry_alpha" if flip else "entry_beta"
                sink_bad_alias = "sinkStep_2" if flip else "sinkStep_1"
                sink_good_alias = "sinkStep_1" if flip else "sinkStep_2"
                flag_bad_alias = "flag_2" if flip else "flag_1"
                flag_good_alias = "flag_1" if flip else "flag_2"

                # Build class renaming map for all files in this case group
                stem = cwe_cfg["stem"]
                class_renames: dict[str, str] = {}
                raw_files: dict[str, str] = {}
                for suf in suffixes:
                    zip_member = f"{cwe_cfg['zip_dir']}/{stem}{suf}"
                    orig_cls = f"{stem}{suf[:-5]}"
                    if suf.endswith(f"{v_id}.java"):
                        anon_cls = case_id
                    elif suf.endswith(f"{v_id}a.java"):
                        anon_cls = case_id
                    else:
                        tail = suf[len(v_id):-5]  # e.g., b, c, d, e, _base, _bad, _goodG2B
                        if tail == "_bad":
                            anon_cls = f"{case_id}_{'impl2' if flip else 'impl1'}"
                        elif tail.startswith("_good"):
                            anon_cls = f"{case_id}_{'impl1' if flip else 'impl2'}"
                        else:
                            anon_cls = f"{case_id}{tail}"
                    class_renames[orig_cls] = anon_cls
                    raw_files[orig_cls] = zf.read(zip_member).decode("utf-8", errors="replace")

                # Determine which sink class holds the sink for bad vs good
                if v_id == "11" or (v_id == "22" and not cwe_cfg["has_goodB2G"]):
                    bad_sink_cls = class_renames[f"{stem}{v_id}{'a' if v_id == '22' else ''}"]
                    good_sink_cls = bad_sink_cls
                elif v_id == "54":
                    bad_sink_cls = class_renames[f"{stem}54e"]
                    good_sink_cls = bad_sink_cls
                elif v_id == "81":
                    bad_sink_cls = class_renames[f"{stem}81_bad"]
                    good_sink_cls = class_renames[f"{stem}81_{good_name}"]
                else:
                    bad_sink_cls = class_renames[f"{stem}{v_id}b"]
                    good_sink_cls = bad_sink_cls

                entry_orig_cls = f"{stem}{v_id}" if v_id == "11" else f"{stem}{v_id}a"
                entry_anon_cls = class_renames[entry_orig_cls]

                # Process and sanitize each file in this group
                anon_files_content: dict[str, str] = {}
                for orig_cls, src in raw_files.items():
                    anon_cls = class_renames[orig_cls]
                    s = strip_comments_preserve_lines(src)
                    s = rewrite_package_and_header(s)

                    # Prune unwanted methods
                    if orig_cls == entry_orig_cls:
                        # Keep only bad and selected good_name
                        s = remove_methods(s, keep_names={"bad", good_name}, drop_names=set())
                    else:
                        # Sink/intermediate classes: drop unselected good*Sink / good*Source methods
                        drop = set()
                        for meth in extract_top_level_methods(s):
                            mn = meth["name"]
                            if mn.startswith("good") and mn not in (f"{good_name}Sink", f"{good_name}Source", "action"):
                                drop.add(mn)
                        s = remove_methods(s, keep_names=None, drop_names=drop)

                    # Bijective identifier renaming (longest tokens first)
                    ident_map = {
                        **class_renames,
                        "badPublicStatic": flag_bad_alias,
                        f"{good_name}PublicStatic": flag_good_alias,
                        "goodB2G1PublicStatic": "flag_unused_1",
                        "goodB2G2PublicStatic": "flag_unused_2",
                        "goodG2B1PublicStatic": "flag_unused_3",
                        "goodG2B2PublicStatic": "flag_unused_4",
                        "goodG2BPublicStatic": "flag_unused_5",
                        "goodB2GPublicStatic": "flag_unused_6",
                        "badSink": sink_bad_alias,
                        f"{good_name}Sink": sink_good_alias,
                        "badSource": f"sourceStep_{'2' if flip else '1'}",
                        f"{good_name}Source": f"sourceStep_{'1' if flip else '2'}",
                        "bad": bad_alias,
                        good_name: good_alias,
                    }
                    for k in sorted(ident_map.keys(), key=len, reverse=True):
                        s = re.sub(rf"\b{re.escape(k)}\b", ident_map[k], s)

                    # Ensure entry methods are public so BenchDriverMain can call them
                    s = re.sub(r"\bprivate\s+void\s+(entry_(?:alpha|beta))\b", r"public void \1", s)

                    # Scrub leaky string literals
                    s = s.replace("bad(): ", "out: ")
                    s = s.replace("good(): ", "out: ")
                    s = s.replace("badSink.txt", "out1.txt")
                    s = s.replace("goodSink.txt", "out2.txt")

                    (cases_dir / f"{anon_cls}.java").write_text(s, encoding="utf-8")
                    anon_files_content[anon_cls] = s

                # Locate exact sink lines in sanitized files
                def find_sink_line(cls_name: str, method_name: str) -> int:
                    txt = anon_files_content[cls_name]
                    meths = {m["name"]: m for m in extract_top_level_methods(txt)}
                    m_info = meths[method_name]
                    snippet = txt[m_info["start"]:m_info["end"]]
                    base_line = txt[:m_info["start"]].count("\n") + 1
                    for idx, line in enumerate(snippet.splitlines()):
                        for pat in cwe_cfg["sink_patterns"]:
                            if re.search(pat, line):
                                return base_line + idx
                    raise RuntimeError(f"Sink line not found in {cls_name}.{method_name}")

                if v_id == "11" or (v_id == "22" and not cwe_cfg["has_goodB2G"]):
                    bad_sink_meth = bad_alias
                    good_sink_meth = good_alias
                elif v_id == "81":
                    bad_sink_meth = "action"
                    good_sink_meth = "action"
                else:
                    bad_sink_meth = sink_bad_alias
                    good_sink_meth = sink_good_alias

                bad_sink_line = find_sink_line(bad_sink_cls, bad_sink_meth)
                good_sink_line = find_sink_line(good_sink_cls, good_sink_meth)

                # Order units deterministically (entry_alpha then entry_beta)
                units_pair = [
                    {
                        "unit_id": f"{case_id}_alpha",
                        "case_group": case_id,
                        "category": cat_name,
                        "flow_variant": v_id,
                        "cwe": cwe_cfg["cwe"],
                        "entry_class": entry_anon_cls,
                        "entry_method": "entry_alpha",
                        "sink_class": good_sink_cls if flip else bad_sink_cls,
                        "sink_method": good_sink_meth if flip else bad_sink_meth,
                        "sink_line": good_sink_line if flip else bad_sink_line,
                        "is_vulnerable": False if flip else True,
                        "orig_class": entry_orig_cls,
                        "orig_method": good_name if flip else "bad",
                    },
                    {
                        "unit_id": f"{case_id}_beta",
                        "case_group": case_id,
                        "category": cat_name,
                        "flow_variant": v_id,
                        "cwe": cwe_cfg["cwe"],
                        "entry_class": entry_anon_cls,
                        "entry_method": "entry_beta",
                        "sink_class": bad_sink_cls if flip else good_sink_cls,
                        "sink_method": bad_sink_meth if flip else good_sink_meth,
                        "sink_line": bad_sink_line if flip else good_sink_line,
                        "is_vulnerable": True if flip else False,
                        "orig_class": entry_orig_cls,
                        "orig_method": "bad" if flip else good_name,
                    },
                ]
                ground_truth.extend(units_pair)
                symbol_map[case_id] = {
                    "category": cat_name,
                    "flow_variant": v_id,
                    "cwe": cwe_cfg["cwe"],
                    "flip_alpha_is_good": flip,
                    "class_renames": class_renames,
                    "entry_map": {"bad": bad_alias, good_name: good_alias},
                }

                driver_calls.append(
                    f"        new juliet.bench.cases.{entry_anon_cls}().entry_alpha("
                    f"new BenchMocks.MockHttpServletRequest(), new BenchMocks.MockHttpServletResponse());"
                )
                driver_calls.append(
                    f"        new juliet.bench.cases.{entry_anon_cls}().entry_beta("
                    f"new BenchMocks.MockHttpServletRequest(), new BenchMocks.MockHttpServletResponse());"
                )

    # Write BenchDriverMain.java
    driver_code = (
        "package juliet.bench;\n\n"
        "public class BenchDriverMain {\n"
        "    public static void main(String[] args) throws Throwable {\n"
        + "\n".join(driver_calls)
        + "\n    }\n}\n"
    )
    (OUT_SRC / "juliet" / "bench" / "BenchDriverMain.java").write_text(driver_code, encoding="utf-8")

    # Save ground_truth.json & symbol_map.json
    (ROOT / "benchmark" / "ground_truth.json").write_text(
        json.dumps(ground_truth, indent=2), encoding="utf-8"
    )
    (ROOT / "benchmark" / "symbol_map.json").write_text(
        json.dumps(symbol_map, indent=2), encoding="utf-8"
    )

    # Compile with JDK 17 (--release 8 -g)
    if CLASSES_DIR.exists():
        shutil.rmtree(CLASSES_DIR)
    CLASSES_DIR.mkdir(parents=True, exist_ok=True)
    java_files = sorted(str(p) for p in OUT_SRC.rglob("*.java"))
    cp = ":".join(str(p) for p in sorted(LIB_DIR.glob("*.jar")))
    sources_txt = BUILD_DIR / "sources.txt"
    sources_txt.write_text("\n".join(java_files), encoding="utf-8")

    javac_bin = resolve_jdk_tool("javac")
    jar_bin = resolve_jdk_tool("jar")
    cmd = [
        javac_bin,
        "--release", "8",
        "-g",
        "-encoding", "UTF-8",
        "-cp", cp,
        "-d", str(CLASSES_DIR),
        f"@{sources_txt}",
    ]
    print(f"Compiling {len(java_files)} Java files with {javac_bin} --release 8 -g ...")
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print("JAVAC STDOUT:", res.stdout)
        print("JAVAC STDERR:", res.stderr)
        raise SystemExit(res.returncode)

    jar_path = BUILD_DIR / "juliet-subset.jar"
    jar_res = subprocess.run(
        [jar_bin, "cf", str(jar_path), "-C", str(CLASSES_DIR), "."],
        capture_output=True, text=True,
    )
    if jar_res.returncode != 0:
        raise SystemExit(jar_res.returncode)

    pos = sum(1 for x in ground_truth if x["is_vulnerable"])
    neg = len(ground_truth) - pos
    print(f"Done! Units={len(ground_truth)} (Pos={pos}, Neg={neg}), Jar={jar_path}")


if __name__ == "__main__":
    main()
