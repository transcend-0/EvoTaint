"""Lightweight AST/brace-balanced Java indexer + JDK/Library specification registry."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path

from benchmark.prepare_juliet import extract_top_level_methods


LIBRARY_SPEC_CARDS: dict[str, str] = {
    "java.util.HashMap.put": (
        "[Library Spec: java.util.HashMap.put(K key, V value) -> V]\n"
        "Stores value into the map under key. Taint semantics: if key or value is tainted, "
        "the map instance (base) becomes tainted (arg1 -> base). Returns previous value or null."
    ),
    "java.util.HashMap.get": (
        "[Library Spec: java.util.HashMap.get(Object key) -> V]\n"
        "Retrieves stored value for key. Taint semantics: if the map instance (base) is tainted, "
        "return value is tainted (base -> return). NOTE: Does not sanitize strings."
    ),
    "java.io.ByteArrayOutputStream.toByteArray": (
        "[Library Spec: java.io.ByteArrayOutputStream.toByteArray() -> byte[]]\n"
        "Returns a newly allocated byte array containing the written buffer. "
        "Taint semantics: if base stream has tainted bytes written to it, returns tainted byte[] (base -> return)."
    ),
    "java.io.ObjectOutputStream.writeObject": (
        "[Library Spec: java.io.ObjectOutputStream.writeObject(Object obj) -> void]\n"
        "Serializes obj to the underlying OutputStream wrapped in constructor ObjectOutputStream(out). "
        "Taint semantics: if arg0 (obj) is tainted, taint propagates to the ObjectOutputStream (base) "
        "and its wrapped OutputStream (arg0 -> base / wrapped stream)."
    ),
    "java.io.ByteArrayInputStream.<init>": (
        "[Library Spec: new java.io.ByteArrayInputStream(byte[] buf)]\n"
        "Creates an input stream backed by buf. Taint semantics: if arg0 (buf) is tainted, "
        "the ByteArrayInputStream instance (base) becomes tainted (arg0 -> base)."
    ),
    "java.io.ObjectInputStream.<init>": (
        "[Library Spec: new java.io.ObjectInputStream(InputStream in)]\n"
        "Creates an ObjectInputStream reading from in. Taint semantics: if arg0 (in) is tainted, "
        "the ObjectInputStream instance (base) becomes tainted (arg0 -> base)."
    ),
    "java.io.ObjectInputStream.readObject": (
        "[Library Spec: java.io.ObjectInputStream.readObject() -> Object]\n"
        "Deserializes an object from the stream. Taint semantics: if base stream is tainted, "
        "the returned deserialized object is tainted (base -> return)."
    ),
    "java.net.URLEncoder.encode": (
        "[Library Spec: java.net.URLEncoder.encode(String s, String enc) -> String]\n"
        "Hex-encodes special characters including CR/LF (\\r, \\n) and non-alphanumerics into %XX. "
        "Taint semantics: SANITIZER against HTTP Response Splitting / header & cookie injection (CWE-113)."
    ),
    "org.apache.commons.lang.StringEscapeUtils.escapeXml": (
        "[Library Spec: org.apache.commons.lang.StringEscapeUtils.escapeXml(String str) -> String]\n"
        "Escapes XML/XPath metacharacters (<, >, &, ', \") into XML entities. "
        "Taint semantics: SANITIZER against XML/XPath Injection (CWE-643) and HTML/XML injection."
    ),
    "java.lang.String.replaceAll": (
        "[Library Spec: java.lang.String.replaceAll(String regex, String replacement) -> String]\n"
        "Replaces each substring matching regex with replacement. "
        "Taint semantics: PROPAGATOR (base -> return). Note: single-pass regex removal such as "
        "replaceAll(\"(<script>)\", \"\") is an INCOMPLETE sanitizer (nested tags like <scr<script>ipt> bypass it)."
    ),
    "java.lang.String.split": (
        "[Library Spec: java.lang.String.split(String regex) -> String[]]\n"
        "Splits base string around matches of regex. Taint semantics: PROPAGATOR (base -> return array elements)."
    ),
    "java.lang.String.trim": (
        "[Library Spec: java.lang.String.trim() -> String]\n"
        "Removes leading/trailing whitespace only. Taint semantics: PROPAGATOR (base -> return)."
    ),
    "java.sql.Connection.prepareStatement": (
        "[Library Spec: java.sql.Connection.prepareStatement(String sql) -> PreparedStatement]\n"
        "Creates a parameterized PreparedStatement from SQL template arg0. "
        "If arg0 is a constant SQL template with '?' placeholders and user data is bound via setString(idx, data), "
        "it is SAFE against SQL Injection."
    ),
    "java.sql.PreparedStatement.setString": (
        "[Library Spec: java.sql.PreparedStatement.setString(int parameterIndex, String x) -> void]\n"
        "Binds x safely as a SQL literal parameter to '?' placeholder (does not alter SQL structure). "
        "Taint semantics: SANITIZER / SAFE_HELPER when used with PreparedStatement.execute() (no SQL concatenation)."
    ),
    "java.sql.PreparedStatement.execute": (
        "[Library Spec: java.sql.PreparedStatement.execute() -> boolean]\n"
        "Executes the pre-compiled parameterized SQL statement (0 arguments). Safe if SQL template is constant."
    ),
    "java.lang.System.getProperty": (
        "[Library Spec: java.lang.System.getProperty(String key) -> String]\n"
        "Reads JVM system property (e.g., os.name). Treated as trusted environment configuration (SAFE_HELPER)."
    ),
}

# Canonical aliases so short names resolve to full library keys
LIB_ALIASES: dict[str, str] = {
    "HashMap.put": "java.util.HashMap.put",
    "Map.put": "java.util.HashMap.put",
    "HashMap.get": "java.util.HashMap.get",
    "Map.get": "java.util.HashMap.get",
    "ByteArrayOutputStream.toByteArray": "java.io.ByteArrayOutputStream.toByteArray",
    "ObjectOutputStream.writeObject": "java.io.ObjectOutputStream.writeObject",
    "ObjectOutput.writeObject": "java.io.ObjectOutputStream.writeObject",
    "ByteArrayInputStream.<init>": "java.io.ByteArrayInputStream.<init>",
    "ByteArrayInputStream.ByteArrayInputStream": "java.io.ByteArrayInputStream.<init>",
    "ObjectInputStream.<init>": "java.io.ObjectInputStream.<init>",
    "ObjectInputStream.ObjectInputStream": "java.io.ObjectInputStream.<init>",
    "ObjectInputStream.readObject": "java.io.ObjectInputStream.readObject",
    "ObjectInput.readObject": "java.io.ObjectInputStream.readObject",
    "URLEncoder.encode": "java.net.URLEncoder.encode",
    "StringEscapeUtils.escapeXml": "org.apache.commons.lang.StringEscapeUtils.escapeXml",
    "String.replaceAll": "java.lang.String.replaceAll",
    "String.split": "java.lang.String.split",
    "String.trim": "java.lang.String.trim",
    "Connection.prepareStatement": "java.sql.Connection.prepareStatement",
    "PreparedStatement.setString": "java.sql.PreparedStatement.setString",
    "PreparedStatement.execute": "java.sql.PreparedStatement.execute",
    "System.getProperty": "java.lang.System.getProperty",
}


@dataclass
class MethodRecord:
    class_name: str
    method_name: str
    start_line: int
    end_line: int
    numbered_source: str
    raw_source: str
    is_abstract: bool
    leaf_body_hash: str | None = None


@dataclass
class ClassRecord:
    class_name: str
    package_name: str
    file_path: Path
    super_class: str | None
    fields: list[str] = field(default_factory=list)
    methods: dict[str, MethodRecord] = field(default_factory=dict)
    raw_lines: list[str] = field(default_factory=list)


class JavaIndexer:
    """Indexes sanitized Java sources for deterministic symbolic tool queries."""

    def __init__(self, src_root: Path):
        self.src_root = src_root
        self.classes: dict[str, ClassRecord] = {}
        self.subclasses: dict[str, list[str]] = {}
        self._build_index()

    def _build_index(self) -> None:
        for java_file in sorted(self.src_root.rglob("*.java")):
            text = java_file.read_text(encoding="utf-8", errors="replace")
            lines = text.splitlines()

            pkg_m = re.search(r"^\s*package\s+([^;]+);", text, re.M)
            pkg = pkg_m.group(1).strip() if pkg_m else ""

            cls_m = re.search(
                r"\b(?:public\s+)?(?:abstract\s+)?class\s+(\w+)(?:\s+extends\s+(\w+))?",
                text,
            )
            if not cls_m:
                continue
            cls_name = cls_m.group(1)
            super_cls = cls_m.group(2)

            fields: list[str] = []
            for idx, ln in enumerate(lines, 1):
                s = ln.strip()
                if re.match(r"^(?:public|private|protected)\s+(?:static\s+)?(?:final\s+)?[\w<>\[\]]+\s+\w+\s*(?:=|;)", s):
                    fields.append(f"L{idx}: {s}")

            rec = ClassRecord(
                class_name=cls_name,
                package_name=pkg,
                file_path=java_file,
                super_class=super_cls,
                fields=fields,
                raw_lines=lines,
            )
            if super_cls:
                self.subclasses.setdefault(super_cls, []).append(cls_name)

            for m in extract_top_level_methods(text):
                m_name = m["name"]
                start_line = text[: m["start"]].count("\n") + 1
                end_line = text[: m["end"]].count("\n") + 1
                m_lines = lines[start_line - 1 : end_line]
                numbered = "\n".join(
                    f"L{start_line + i}: {l}" for i, l in enumerate(m_lines)
                )
                raw_m = "\n".join(m_lines)
                is_abs = raw_m.rstrip().endswith(";")
                # Compute normalized AST/token body hash for leaf methods (no Case_ calls)
                leaf_hash = None
                if not is_abs and "Case_" not in raw_m:
                    norm = re.sub(r"\s+", " ", raw_m).strip()
                    leaf_hash = hashlib.md5(norm.encode("utf-8")).hexdigest()[:12]

                rec.methods[m_name] = MethodRecord(
                    class_name=cls_name,
                    method_name=m_name,
                    start_line=start_line,
                    end_line=end_line,
                    numbered_source=numbered,
                    raw_source=raw_m,
                    is_abstract=is_abs,
                    leaf_body_hash=leaf_hash,
                )

            self.classes[cls_name] = rec

    def resolve_lib_key(self, class_name: str, method_name: str) -> str | None:
        c = class_name.split(".")[-1]
        cand1 = f"{class_name}.{method_name}"
        cand2 = f"{c}.{method_name}"
        if cand1 in LIBRARY_SPEC_CARDS:
            return cand1
        if cand2 in LIB_ALIASES:
            return LIB_ALIASES[cand2]
        return None

    def get_method(self, class_name: str, method_name: str) -> MethodRecord | None:
        simple = class_name.split(".")[-1]
        cls = self.classes.get(simple)
        if not cls:
            return None
        return cls.methods.get(method_name)

    def get_field_accesses(self, class_name: str, field_name: str) -> list[str]:
        simple = class_name.split(".")[-1]
        # Search class_name and any sibling classes sharing the Case_NNN prefix
        prefix_m = re.match(r"^(Case_\d+)", simple)
        targets = (
            [c for c in sorted(self.classes) if c.startswith(prefix_m.group(1))]
            if prefix_m
            else [simple]
        )
        hits: list[str] = []
        pat = re.compile(rf"\b{re.escape(field_name)}\b")
        for cname in targets:
            crec = self.classes.get(cname)
            if not crec:
                continue
            for idx, ln in enumerate(crec.raw_lines, 1):
                if pat.search(ln):
                    hits.append(f"{cname}:L{idx}: {ln.strip()}")
        return hits

    def resolve_targets(self, expr_or_type: str) -> list[str]:
        q = expr_or_type.strip()
        simple = q.split(".")[-1].split("(")[0]
        results: list[str] = []
        # Check subclass hierarchy
        if simple in self.subclasses:
            for sub in sorted(self.subclasses[simple]):
                srec = self.classes[sub]
                for mname in sorted(srec.methods):
                    results.append(f"{sub}.{mname}")
        # Check Case_NNN_base pattern
        base_m = re.match(r"^(Case_\d+)", simple)
        if base_m and not results:
            prefix = base_m.group(1)
            for cname in sorted(self.classes):
                if cname.startswith(prefix) and cname != simple:
                    crec = self.classes[cname]
                    if crec.super_class and crec.super_class.startswith(prefix):
                        for mname in sorted(crec.methods):
                            results.append(f"{cname}.{mname}")
        # Factory / helper resolution
        if "getDBConnection" in q:
            results.append("testcasesupport.IO.getDBConnection() -> juliet.bench.BenchMocks.MockConnection")
        if "createStatement" in q:
            results.append("juliet.bench.BenchMocks.MockConnection.createStatement() -> MockStatement")
        if "prepareStatement" in q:
            results.append("juliet.bench.BenchMocks.MockConnection.prepareStatement(String) -> MockPreparedStatement")
        return results
