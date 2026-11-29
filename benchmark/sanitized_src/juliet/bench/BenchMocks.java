package juliet.bench;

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
