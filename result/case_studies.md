# EvoTaint Case Studies

## Success Case 1: Tai-e Miss Rescued by EvoTaint & Exported to M

- **Unit**: `Case_003_alpha` (`branch_predicate` / `CWE80`)
- **Anonymized Entry**: `Case_003.entry_alpha` -> Sink `Case_003.entry_alpha` @ L29
- **Original Juliet**: `CWE80_XSS__CWE182_Servlet_getParameter_Servlet_11.bad` | **Ground Truth**: `is_vulnerable=True`
- **Predictions**: Tai-e=`False`, V1=`True`, V3=`True`, Hybrid=`True`
- **Analysis**: Tai-e Baseline missed this flow due to unmodeled library/container/serialization propagation, whereas EvoTaint queried the method semantics, traced the taint flow, and persisted the rule into M for Hybrid Tai-e export.

```java
L11:     public void entry_alpha(HttpServletRequest request, HttpServletResponse response) throws Throwable
L12:     {
L13:         String data;
L14:         if (IO.staticReturnsTrue())
L15:         {
L16:             
L17:             data = request.getParameter("name");
L18:         }
L19:         else
L20:         {
L21:             
L22: 
L23:             data = null;
L24:         }
L25: 
L26:         if (data != null)
L27:         {
L28:             
L29:             response.getWriter().println("<br>entry_alpha(): data = " + data.replaceAll("(<script>)", ""));
L30:         }
L31: 
L32:     }
```

**V3 EvoTaint Reasoning**: IO.staticReturnsTrue was verified as a safe helper with no taint transfer, so the true branch executes and data receives the untrusted request parameter. The null check does not remove taint. String.replaceAll was verified as a propagator; this single-pass removal is incomplete and does not block taint. The resulting string is passed to the verified PrintWriter.println sink at line 29, so the flow is vulnerable.

## Success Case 2: Tai-e False Positive Pruned via Evolved Skill S

- **Unit**: `Case_005_beta` (`branch_predicate` / `CWE113`)
- **Anonymized Entry**: `Case_005.entry_beta` -> Sink `Case_005.entry_beta` @ L123
- **Original Juliet**: `CWE113_HTTP_Response_Splitting__getParameter_Servlet_addCookieServlet_11.goodB2G1` | **Ground Truth**: `is_vulnerable=False`
- **Predictions**: Tai-e=`True`, V1=`False`, V3=`False`, Hybrid=`False`
- **Analysis**: Tai-e Baseline raised a false positive (flow-insensitive static field or unmodeled sanitizer), whereas EvoTaint applied evolved pruning verification to block the spurious path.

```java
L96:     public void entry_beta(HttpServletRequest request, HttpServletResponse response) throws Throwable
L97:     {
L98:         String data;
L99:         if (IO.staticReturnsTrue())
L100:         {
L101:             
L102:             data = request.getParameter("name");
L103:         }
L104:         else
L105:         {
L106:             
L107: 
L108:             data = null;
L109:         }
L110: 
L111:         if (IO.staticReturnsFalse())
L112:         {
L113:             
L114:             IO.writeLine("Benign, fixed string");
L115:         }
L116:         else
L117:         {
L118: 
L119:             if (data != null)
L120:             {
L121:                 Cookie cookieSink = new Cookie("lang", URLEncoder.encode(data, "UTF-8"));
L122:                 
L123:                 response.addCookie(cookieSink);
```

**V3 EvoTaint Reasoning**: IO.staticReturnsTrue() is verified to return true, so data receives request.getParameter("name") and is tainted. IO.staticReturnsFalse() is verified to return false, so the benign branch is unreachable and the else branch executes. When data is non-null, URLEncoder.encode(data, "UTF-8") is a verified sanitizer for HTTP response splitting and cookie/header injection. The sanitized value is used to construct a Cookie and passed to response.addCookie at line 123, so the sink is not vulnerable.

## Case 3: Complex Multi-Hop / Field-Alias Analysis Comparison

- **Unit**: `Case_043_beta` (`polymorphism` / `CWE89`)
- **Anonymized Entry**: `Case_043.entry_beta` -> Sink `Case_043_impl2.action` @ L25
- **Original Juliet**: `CWE89_SQL_Injection__getParameter_Servlet_execute_81a.bad` | **Ground Truth**: `is_vulnerable=True`
- **Predictions**: Tai-e=`True`, V1=`True`, V3=`False`, Hybrid=`True`
- **Analysis**: Compares Tai-e's whole-program pointer/alias graph against standalone ReAct step-by-step tracing.

```java
L10:     public void entry_beta(HttpServletRequest request, HttpServletResponse response) throws Throwable
L11:     {
L12:         String data;
L13: 
L14:         
L15:         data = request.getParameter("name");
L16: 
L17:         Case_043_base baseObject = new Case_043_impl2();
L18:         baseObject.action(data , request, response);
L19:     }
```

**V3 EvoTaint Reasoning**: The request parameter assigned to data is tainted. It is passed as the first argument to the polymorphic method Case_043_base.action. Target resolution found no concrete or reflective targets, so no implementation or security-sensitive sink can be verified. No sink is reachable in the available call graph.

## Case 4: Boundary / Incomplete-Sanitizer & Over-Generalization Analysis

- **Unit**: `Case_001_alpha` (`branch_predicate` / `CWE89`)
- **Anonymized Entry**: `Case_001.entry_alpha` -> Sink `Case_001.entry_alpha` @ L254
- **Original Juliet**: `CWE89_SQL_Injection__getParameter_Servlet_execute_11.goodB2G1` | **Ground Truth**: `is_vulnerable=False`
- **Predictions**: Tai-e=`False`, V1=`False`, V3=`True`, Hybrid=`False`
- **Analysis**: Highlights the boundary between incomplete sanitizers (e.g., single-pass replaceAll in CWE80__CWE182) and true sanitizers (URLEncoder.encode / escapeXml), illustrating why Evidence-Gating is required to prevent over-generalization.

```java
L221:     public void entry_alpha(HttpServletRequest request, HttpServletResponse response) throws Throwable
L222:     {
L223:         String data;
L224:         if (IO.staticReturnsTrue())
L225:         {
L226:             
L227:             data = request.getParameter("name");
L228:         }
L229:         else
L230:         {
L231:             
L232: 
L233:             data = null;
L234:         }
L235: 
L236:         if (IO.staticReturnsFalse())
L237:         {
L238:             
L239:             IO.writeLine("Benign, fixed string");
L240:         }
L241:         else
L242:         {
L243: 
L244:             Connection dbConnection = null;
L245:             PreparedStatement sqlStatement = null;
L246: 
L247:             try
L248:             {
```

**V3 EvoTaint Reasoning**: IO.staticReturnsTrue() was verified to make the source branch execute, so data receives the tainted request parameter. IO.staticReturnsFalse() was verified to make the else branch execute. The SQL statement uses a parameter placeholder and data is passed through PreparedStatement.setString, which prevents the taint from becoming SQL syntax; therefore the database execution is not vulnerable to SQL injection. The tainted data is concatenated into both success and failure messages and passed to IO.writeLine. Because the inspected helper does not provide verified blocking evidence for these String arguments, taint is conservatively treated as reaching the output sink.
