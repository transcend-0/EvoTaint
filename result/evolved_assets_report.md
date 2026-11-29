# Evolved Assets Report (`memory/method_summaries.json` & `memory/pruning_skills.json`)

## 1. Declarative Method Summaries $\mathcal{M}$ (72 entries)

| Signature | Role | Transfer Rule | Cache Hits |
|---|---|---|---:|
| `IO.staticReturnsTrue` | SAFE_HELPER | `none` | 11 |
| `IO.staticReturnsFalse` | SAFE_HELPER | `none` | 5 |
| `java.sql.PreparedStatement.setString` | SANITIZER | `none` | 7 |
| `IO.writeLine` | PROPAGATOR | `arg0 -> base` | 12 |
| `java.lang.String.replaceAll` | PROPAGATOR | `base -> return` | 13 |
| `java.net.URLEncoder.encode` | SANITIZER | `none` | 5 |
| `java.lang.String.split` | PROPAGATOR | `arg0 -> return` | 14 |
| `org.apache.commons.lang.StringEscapeUtils.escapeXml` | SANITIZER | `none` | 6 |
| `Case_008b.sourceStep_1` | SAFE_HELPER | `none` | 0 |
| `Case_008b.sourceStep_2` | PROPAGATOR | `arg0 -> return` | 0 |
| `Case_009b.sourceStep_1` | SAFE_HELPER | `none` | 0 |
| `Case_009b.sourceStep_2` | PROPAGATOR | `arg0 -> return` | 0 |
| `Case_010b.sourceStep_1` | PROPAGATOR | `arg0 -> return` | 0 |
| `Case_010b.sourceStep_2` | SAFE_HELPER | `none` | 0 |
| `Case_011b.sinkStep_1` | PROPAGATOR | `arg0 -> base` | 0 |
| `Case_011b.sinkStep_2` | SAFE_HELPER | `none` | 0 |
| `Case_013b.sinkStep_1` | PROPAGATOR | `arg0 -> arg0` | 0 |
| `Case_013c.sinkStep_1` | PROPAGATOR | `arg0 -> arg0` | 0 |
| `Case_013d.sinkStep_1` | PROPAGATOR | `arg0 -> arg0` | 0 |
| `Case_013e.sinkStep_1` | PROPAGATOR | `arg0 -> base` | 0 |
| `Case_014b.sinkStep_2` | PROPAGATOR | `arg0 -> arg0` | 0 |
| `Case_014c.sinkStep_2` | PROPAGATOR | `arg0 -> arg0` | 0 |
| `Case_014d.sinkStep_2` | PROPAGATOR | `arg0 -> arg0` | 0 |
| `Case_015b.sinkStep_2` | PROPAGATOR | `arg0 -> arg0` | 0 |
| `Case_015c.sinkStep_2` | PROPAGATOR | `arg0 -> arg0` | 0 |
| `Case_015d.sinkStep_2` | PROPAGATOR | `arg0 -> arg0` | 0 |
| `Case_015e.sinkStep_2` | PROPAGATOR | `arg0 -> return` | 0 |
| `Case_016b.sinkStep_2` | REFLECTIVE_TARGET | `arg0 -> base` | 0 |
| `Case_016c.sinkStep_2` | REFLECTIVE_TARGET | `arg0 -> base` | 0 |
| `Case_016d.sinkStep_2` | REFLECTIVE_TARGET | `arg0 -> base` | 0 |
| `Case_016e.sinkStep_2` | PROPAGATOR | `arg0 -> base` | 0 |
| `Case_017b.sinkStep_2` | PROPAGATOR | `arg0 -> base` | 0 |
| `Case_017c.sinkStep_2` | PROPAGATOR | `arg0 -> base` | 0 |
| `Case_017d.sinkStep_2` | PROPAGATOR | `arg0 -> base` | 0 |
| `Case_017e.sinkStep_2` | PROPAGATOR | `arg0 -> base` | 0 |
| `Case_018b.sinkStep_1` | SAFE_HELPER | `arg0 -> base` | 0 |
| `Case_018c.sinkStep_1` | SAFE_HELPER | `arg0 -> base` | 0 |
| `Case_018d.sinkStep_1` | SAFE_HELPER | `arg0 -> base` | 0 |
| `Case_018e.sinkStep_1` | SAFE_HELPER | `arg0 -> base` | 0 |
| `Case_019b.sinkStep_1` | PROPAGATOR | `arg0 -> base` | 0 |
| `Case_020b.sinkStep_2` | PROPAGATOR | `arg0 -> base` | 0 |
| `Case_023b.sinkStep_1` | SAFE_HELPER | `none` | 0 |
| `Case_025b.sinkStep_1` | PROPAGATOR | `arg0 -> base` | 0 |
| `Case_025b.sinkStep_2` | SAFE_HELPER | `arg0 -> none` | 0 |
| `Case_026b.sinkStep_1` | PROPAGATOR | `arg0 -> base` | 0 |
| `Case_026b.sinkStep_2` | PROPAGATOR | `arg0 -> base` | 0 |
| `Case_027b.sinkStep_2` | PROPAGATOR | `arg0 -> base` | 0 |
| `Case_028b.sinkStep_1` | PROPAGATOR | `arg0 -> base` | 0 |
| `Case_029b.sinkStep_1` | SAFE_HELPER | `arg0 -> base` | 0 |
| `Case_029b.sinkStep_2` | PROPAGATOR | `arg0 -> base` | 0 |
| `Case_031b.sinkStep_1` | SAFE_HELPER | `none` | 0 |
| `java.util.HashMap.get` | PROPAGATOR | `base -> return` | 9 |
| `java.util.HashMap.put` | PROPAGATOR | `arg1 -> base` | 5 |
| `Case_032b.sinkStep_1` | PROPAGATOR | `arg0 -> return` | 0 |
| `Case_034b.sinkStep_2` | SAFE_HELPER | `none` | 0 |
| `Case_035b.sinkStep_1` | SAFE_HELPER | `arg0 -> base` | 0 |
| `Case_035b.sinkStep_2` | PROPAGATOR | `arg0 -> base` | 0 |
| `java.io.ObjectOutputStream.writeObject` | PROPAGATOR | `arg0 -> base` | 11 |
| `java.io.ObjectInputStream.readObject` | PROPAGATOR | `base -> return` | 11 |
| `Case_037b.sinkStep_1` | PROPAGATOR | `arg0 -> base` | 0 |
| `Case_037b.sinkStep_2` | SAFE_HELPER | `arg0 -> field` | 0 |
| `Case_038b.sinkStep_1` | PROPAGATOR | `arg0 -> base` | 0 |
| `Case_038b.sinkStep_2` | PROPAGATOR | `arg0 -> base` | 0 |
| `Case_040b.sinkStep_2` | PROPAGATOR | `arg0 -> base` | 0 |
| `Case_041b.sinkStep_2` | PROPAGATOR | `arg0 -> return` | 0 |
| `Case_042b.sinkStep_1` | PROPAGATOR | `arg0 -> base` | 0 |
| `Case_042b.sinkStep_2` | PROPAGATOR | `arg0 -> field` | 0 |
| `Case_043_impl1.action` | PROPAGATOR | `arg0 -> base` | 0 |
| `Case_044_impl1.action` | PROPAGATOR | `arg0 -> base` | 1 |
| `Case_046_impl2.action` | PROPAGATOR | `arg0 -> base` | 0 |
| `Case_047_impl2.action` | PROPAGATOR | `arg0 -> base` | 0 |
| `Case_048_impl1.action` | SAFE_HELPER | `none` | 0 |

## 2. Procedural Pruning Skills $\mathcal{S}$ — V3-Online (5 entries, max 8)

> Note: Trigger counts below are computed from per-unit `matched_skills` records in `result/v3_online.json` (which capture both Step-1 and Step-2+ post-tool-expansion triggers).

### `URL_ENCODED_COOKIE_VALUE_BLOCKS_INJECTION` (V3-Online Triggers: 5)
- **AST Trigger**: `URLEncoder\.encode\s*\([^,]+,\s*[^\)]+\)`
- **Verification Steps**: Confirm the tainted value is the first argument, the encoded result is used as the cookie or HTTP header value, and the encoder escapes CR/LF and special characters.

### `ESCAPED_XPATH_QUERY_INPUT` (V3-Online Triggers: 0)
- **AST Trigger**: `XPath\.evaluate\s*\([^;]*escapeXml\s*\(`
- **Verification Steps**: Verify every request-derived value interpolated into the XPath expression is passed through escapeXml before concatenation and that no unsanitized alias reaches the sink.

### `XML_ESCAPE_BLOCKS_XPATH_LITERAL_INJECTION` (V3-Online Triggers: 4)
- **AST Trigger**: `escapeXml\s*\(\s*[^)]*\)\s*;`
- **Verification Steps**: Confirm every attacker-controlled value interpolated into the XPath query is passed through the verified XML-escaping sanitizer before concatenation.

### `PREPARED_STATEMENT_PARAMETER_BINDING_BLOCKS_SQL_TAINT` (V3-Online Triggers: 0)
- **AST Trigger**: `PreparedStatement\.set[A-Za-z]+\s*\(`
- **Verification Steps**: Verify that tainted data reaches a PreparedStatement setter argument and is not concatenated into the SQL passed to prepareStatement.

### `CONSTANT_ONLY_SERIALIZATION_FLOW` (V3-Online Triggers: 0)
- **AST Trigger**: `ObjectOutputStream\.writeObject\s*\([^;]*\b(constant|string literal)\b`
- **Verification Steps**: Track the serialized value through deserialization and confirm that no source-derived value is assigned before the sink; classify the sink as non-vulnerable when its arguments remain constant.

## 3. Procedural Pruning Skills $\mathcal{S}$ — V3-Warmup / Held-out 80 (2 entries)

### `PREPARED_STATEMENT_BINDS_TAINTED_VALUES` (V3-HeldOut Triggers: 5)
- **AST Trigger**: `prepareStatement\s*\(\s*"[^"+]*"\s*\)[\s\S]*?\.setString\s*\(`
- **Verification Steps**: Verify the SQL passed to prepareStatement is constant and the tainted value is supplied only as a bound parameter before execute.

### `STATIC_FIELD_CONSTANT_OVERWRITE_BEFORE_READ` (V3-HeldOut Triggers: 15)
- **AST Trigger**: `data\s*=\s*"[^"]*"\s*;[\s\S]*?(?:\.\s*)?sinkStep_\w*\s*\(`
- **Verification Steps**: Confirm the constant assignment dominates the helper call, and that the helper reads the field only after that assignment without any intervening write.
