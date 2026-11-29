"""Three deterministic read-only symbolic tools exposed to EvoTaint."""

from __future__ import annotations

from typing import Any, TYPE_CHECKING

from .indexer import LIBRARY_SPEC_CARDS, JavaIndexer

if TYPE_CHECKING:
    from .harness import HarnessState


class SymbolicTools:
    """Implements inspect_method (with M cache interception), resolve_target, inspect_field_access."""

    def __init__(self, indexer: JavaIndexer, state: HarnessState):
        self.indexer = indexer
        self.state = state

    def call(self, name: str, args: dict[str, Any]) -> tuple[str, str, bool]:
        """Execute tool and return (full_observation, compacted_1line_summary, is_cache_hit)."""
        if name == "inspect_method":
            cls = str(args.get("class_name", "")).strip()
            meth = str(args.get("method_name", "")).strip()
            return self.inspect_method(cls, meth)
        if name == "resolve_target":
            expr = str(args.get("expr_or_type", "")).strip()
            return self.resolve_target(expr)
        if name == "inspect_field_access":
            cls = str(args.get("class_name", "")).strip()
            fld = str(args.get("field_name", "")).strip()
            return self.inspect_field_access(cls, fld)
        return (
            f"[ERROR] Unknown tool '{name}'. Available tools: inspect_method, resolve_target, inspect_field_access.",
            f"Unknown tool {name}",
            False,
        )

    def inspect_method(self, class_name: str, method_name: str) -> tuple[str, str, bool]:
        # 1. Check Library Spec Registry & Memory Interception first
        lib_key = self.indexer.resolve_lib_key(class_name, method_name)
        m_rec = self.indexer.get_method(class_name, method_name)
        leaf_hash = m_rec.leaf_body_hash if m_rec else None

        cached = self.state.lookup_memory(
            class_name=class_name,
            method_name=method_name,
            lib_key=lib_key,
            leaf_body_hash=leaf_hash,
        )
        if cached is not None:
            cached["hit_count"] = cached.get("hit_count", 0) + 1
            self.state.save_memory()
            sinks = cached.get("internal_sinks") or []
            sinks_str = f" | internal_sinks={sinks}" if sinks else ""
            callee_str = f" | resolved_callee={cached['resolved_callee']}" if cached.get("resolved_callee") else ""
            obs = (
                f"[MEMORY CACHE HIT] signature={cached['signature']} | "
                f"role={cached['role']} | transfer_rule={cached['transfer_rule']}"
                f"{callee_str}{sinks_str}"
            )
            compact = f"inspect_method({class_name}.{method_name}) -> CACHE HIT: {cached['role']} ({cached['transfer_rule']})"
            return obs, compact, True

        # 2. Cache miss -> return library spec card or numbered Java source
        if lib_key and lib_key in LIBRARY_SPEC_CARDS:
            spec = LIBRARY_SPEC_CARDS[lib_key]
            compact = f"inspect_method({lib_key}) -> Library spec retrieved"
            return spec, compact, False

        if m_rec is not None:
            obs = (
                f"// {m_rec.class_name}.{m_rec.method_name} "
                f"(L{m_rec.start_line}-L{m_rec.end_line})\n{m_rec.numbered_source}"
            )
            compact = f"inspect_method({m_rec.class_name}.{m_rec.method_name}) -> expanded L{m_rec.start_line}-L{m_rec.end_line}"
            return obs, compact, False

        return (
            f"[NOT FOUND] Method {class_name}.{method_name} not found in benchmark index or library registry.",
            f"inspect_method({class_name}.{method_name}) -> NOT FOUND",
            False,
        )

    def resolve_target(self, expr_or_type: str) -> tuple[str, str, bool]:
        targets = self.indexer.resolve_targets(expr_or_type)
        if not targets:
            return (
                f"[NO TARGETS] No polymorphic subtypes or reflective targets found for '{expr_or_type}'.",
                f"resolve_target({expr_or_type}) -> 0 targets",
                False,
            )
        lines = [f"Candidate targets for '{expr_or_type}':"]
        for t in targets:
            parts = t.split(" -> ")[0].split(".")
            cached = None
            if len(parts) >= 2:
                cached = self.state.lookup_memory(parts[-2], parts[-1], None, None)
            if cached:
                cached["hit_count"] = cached.get("hit_count", 0) + 1
                self.state.save_memory()
                lines.append(f"  - {t}  [MEMORY CACHED: role={cached['role']}, rule={cached['transfer_rule']}]")
            else:
                lines.append(f"  - {t}")
        obs = "\n".join(lines)
        compact = f"resolve_target({expr_or_type}) -> {len(targets)} candidate(s): {', '.join(targets[:3])}"
        return obs, compact, False

    def inspect_field_access(self, class_name: str, field_name: str) -> tuple[str, str, bool]:
        hits = self.indexer.get_field_accesses(class_name, field_name)
        if not hits:
            return (
                f"[NO ACCESSES] Field '{field_name}' has no recorded reads/writes in '{class_name}'.",
                f"inspect_field_access({class_name}.{field_name}) -> 0 hits",
                False,
            )
        obs = f"Field accesses for '{field_name}' (across {class_name} group):\n" + "\n".join(hits)
        compact = f"inspect_field_access({class_name}.{field_name}) -> {len(hits)} read/write lines"
        return obs, compact, False
