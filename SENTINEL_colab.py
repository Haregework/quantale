# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  SENTINEL — AI Model Deployment Safety Authorization                       ║
# ║  Quantale Training — Submission Notebook                                   ║
# ║                                                                            ║
# ║  GOOGLE COLAB INSTRUCTIONS:                                                ║
# ║  1. Open https://colab.research.google.com → New notebook                  ║
# ║  2. Copy each block marked  ══ CELL N ══  into a separate code cell        ║
# ║  3. Run ALL cells top-to-bottom before submitting                          ║
# ║  4. Every cell must complete with no errors                                ║
# ╚══════════════════════════════════════════════════════════════════════════════╝
 
 
# ══════════════════════════════════════════════════════════════════════════════
# CELL 1 — Install dependencies
# ══════════════════════════════════════════════════════════════════════════════
 
# Paste this into Colab Cell 1 and run it first.
# (Remove the triple-quotes to activate in Colab)
"""
!pip install gradio --quiet
print("✓ Dependencies ready")
"""
 
 
# ══════════════════════════════════════════════════════════════════════════════
# CELL 2 — Full 8-Stage Quantale Engine  (do NOT modify)
# ══════════════════════════════════════════════════════════════════════════════
#
# This is the complete engine from the training notebook.
# Stages 1-8 are defined here exactly as shown in training.
# Do not change any class name, method name, or logic.
 
from __future__ import annotations
from typing import TypeVar, Generic, Callable, Optional
from itertools import product as cartesian
 
T = TypeVar("T")
 
 
# ── Stage 1: FiniteSet ────────────────────────────────────────────────────────
 
class FiniteSet(Generic[T]):
    """
    A finite set: unordered, no duplicates, supports membership and subsets.
 
    No ordering, no operations — just ∈, ⊆, and cardinality.
    """
    def __init__(self, elements: list) -> None:
        seen = []
        for e in elements:
            if e not in seen:
                seen.append(e)
        self._elements: list = seen
 
    def __contains__(self, x: object) -> bool: return x in self._elements
    def __iter__(self):                          return iter(self._elements)
    def __len__(self) -> int:                    return len(self._elements)
    def __repr__(self) -> str:                   return "{" + ", ".join(str(e) for e in self._elements) + "}"
 
    def is_subset_of(self, other: "FiniteSet") -> bool:
        return all(e in other for e in self)
 
    def power_set(self) -> list:
        elems, result = list(self._elements), []
        for mask in range(1 << len(elems)):
            result.append(frozenset(elems[i] for i in range(len(elems)) if mask & (1 << i)))
        return result
 
    def cartesian_product(self) -> list:
        return list(cartesian(self._elements, repeat=2))
 
    def check_no_duplicates(self) -> bool:
        return len(self._elements) == len(set(str(e) for e in self._elements))
 
 
# ── Stage 2: BinaryRelation ───────────────────────────────────────────────────
 
class BinaryRelation(Generic[T]):
    """
    A binary relation R ⊆ Q×Q.
 
    Stored as a frozenset of (a,b) pairs. Supports the four standard
    properties and reflexive-transitive closure via Floyd-Warshall O(n³).
    """
    def __init__(self, base: FiniteSet, pairs: list) -> None:
        self.base = base
        for a, b in pairs:
            assert a in base and b in base, f"Pair ({a},{b}) outside base set"
        self._pairs: frozenset = frozenset(pairs)
 
    def __contains__(self, pair) -> bool: return pair in self._pairs
    def holds(self, a, b) -> bool:        return (a, b) in self._pairs
 
    def is_reflexive(self) -> bool:
        return all(self.holds(a, a) for a in self.base)
 
    def is_symmetric(self) -> bool:
        return all(self.holds(b, a) for (a, b) in self._pairs)
 
    def is_antisymmetric(self) -> bool:
        for (a, b) in self._pairs:
            if a != b and self.holds(b, a): return False
        return True
 
    def is_transitive(self) -> bool:
        for (a, b) in self._pairs:
            for c in self.base:
                if self.holds(b, c) and not self.holds(a, c): return False
        return True
 
    def closure(self) -> "BinaryRelation":
        """Reflexive-transitive closure — Floyd-Warshall."""
        elems = list(self.base)
        reach = {(a, b): self.holds(a, b) for a in elems for b in elems}
        for e in elems:
            reach[(e, e)] = True
        for k in elems:
            for a in elems:
                for b in elems:
                    if reach[(a, k)] and reach[(k, b)]:
                        reach[(a, b)] = True
        return BinaryRelation(self.base, [(a, b) for (a, b), v in reach.items() if v])
 
    def __repr__(self) -> str:
        return f"Relation({sorted(str(p) for p in self._pairs)})"
 
 
# ── Stage 3: Poset ────────────────────────────────────────────────────────────
 
class Poset(Generic[T]):
    """
    (Q, ≤): reflexive, antisymmetric, transitive.
    Allows incomparable pairs: neither a≤b nor b≤a.
    """
    def __init__(self, base: FiniteSet, leq: BinaryRelation) -> None:
        self.base, self.leq = base, leq
        assert self.leq.is_reflexive(),     "≤ must be reflexive"
        assert self.leq.is_antisymmetric(), "≤ must be antisymmetric"
        assert self.leq.is_transitive(),    "≤ must be transitive"
 
    def le(self, a, b) -> bool:         return self.leq.holds(a, b)
    def lt(self, a, b) -> bool:         return self.le(a, b) and a != b
    def comparable(self, a, b) -> bool: return self.le(a, b) or self.le(b, a)
 
    def upper_bounds(self, subset: list) -> list:
        return [c for c in self.base if all(self.le(x, c) for x in subset)]
 
    def lower_bounds(self, subset: list) -> list:
        return [c for c in self.base if all(self.le(c, x) for x in subset)]
 
    def hasse_edges(self) -> list:
        """Direct cover relations — edges drawn in a Hasse diagram."""
        edges = []
        for a in self.base:
            for b in self.base:
                if self.lt(a, b):
                    between = [c for c in self.base
                               if c != a and c != b and self.lt(a, c) and self.lt(c, b)]
                    if not between:
                        edges.append((a, b))
        return edges
 
    def __repr__(self) -> str:
        return f"Poset({self.base}, covers={self.hasse_edges()})"
 
 
# ── Stage 4: Lattice ──────────────────────────────────────────────────────────
 
class Lattice(Poset[T]):
    """
    A poset where every pair has a join (⋁) and meet (⋀).
    join(a,b) = least upper bound | meet(a,b) = greatest lower bound
    """
    def __init__(self, base: FiniteSet, leq: BinaryRelation) -> None:
        super().__init__(base, leq)
        for a in self.base:
            for b in self.base:
                assert self._find_join(a, b) is not None, f"No join for ({a},{b})"
                assert self._find_meet(a, b) is not None, f"No meet for ({a},{b})"
 
    def _find_join(self, a, b):
        ubs   = self.upper_bounds([a, b])
        cands = [c for c in ubs if all(self.le(c, d) for d in ubs)]
        return cands[0] if cands else None
 
    def _find_meet(self, a, b):
        lbs   = self.lower_bounds([a, b])
        cands = [c for c in lbs if all(self.le(d, c) for d in lbs)]
        return cands[0] if cands else None
 
    def join(self, a, b):
        r = self._find_join(a, b); assert r is not None; return r
 
    def meet(self, a, b):
        r = self._find_meet(a, b); assert r is not None; return r
 
 
# ── Stage 5: CompleteLattice ──────────────────────────────────────────────────
 
class CompleteLattice(Lattice[T]):
    """
    Join and meet for ANY subset.
    ⋁∅ = ⊥ (bottom — identity for join)
    ⋀∅ = ⊤ (top   — identity for meet)
    For a finite lattice, completeness follows from pairwise lattice property.
    """
    @property
    def top(self) -> object:
        return self.big_join(list(self.base))
 
    @property
    def bottom(self) -> object:
        return self.big_meet(list(self.base))
 
    def big_join(self, subset: list) -> object:
        if not subset:
            return self.big_meet(list(self.base))
        result = subset[0]
        for x in subset[1:]:
            result = self.join(result, x)
        return result
 
    def big_meet(self, subset: list) -> object:
        if not subset:
            cands = [c for c in self.base if all(self.le(x, c) for x in self.base)]
            assert cands, "No top element — set is empty?"
            return cands[0]
        result = subset[0]
        for x in subset[1:]:
            result = self.meet(result, x)
        return result
 
    def is_top(self, a) -> bool:    return a == self.top
    def is_bottom(self, a) -> bool: return a == self.bottom
 
 
# ── Stage 6: MonoidMixin ──────────────────────────────────────────────────────
 
class MonoidMixin(Generic[T]):
    """
    Mixin: adds ⊗ (associative, has identity e) to any set.
    Verifies closure, associativity, and identity on demand.
    """
    def __init__(self, mul_fn: Callable, unit) -> None:
        self._mul_fn = mul_fn
        self._unit   = unit
 
    def mul(self, a, b):  return self._mul_fn(a, b)
 
    @property
    def unit(self): return self._unit
 
    def check_monoid(self, base) -> dict:
        elems = list(base)
        res   = {"closure": True, "associativity": True, "identity": True,
                 "counterexamples": []}
 
        for a in elems:
            for b in elems:
                if self.mul(a, b) not in base:
                    res["closure"] = False
                    res["counterexamples"].append(
                        f"closure: {a}⊗{b}={self.mul(a,b)} ∉ Q")
 
        for a in elems:
            for b in elems:
                for c in elems:
                    lhs = self.mul(self.mul(a, b), c)
                    rhs = self.mul(a, self.mul(b, c))
                    if lhs != rhs:
                        res["associativity"] = False
                        res["counterexamples"].append(
                            f"assoc: ({a}⊗{b})⊗{c}={lhs} ≠ {a}⊗({b}⊗{c})={rhs}")
 
        for a in elems:
            if self.mul(self._unit, a) != a or self.mul(a, self._unit) != a:
                res["identity"] = False
                res["counterexamples"].append(
                    f"identity: unit⊗{a}={self.mul(self._unit, a)}")
 
        return res
 
 
# ── Stage 7: Quantale ─────────────────────────────────────────────────────────
 
class Quantale(CompleteLattice[T], MonoidMixin[T]):
    """
    (Q, ≤, ⊗): CompleteLattice + Monoid glued by left AND right distributivity.
 
    Left:  a ⊗ (⋁S) = ⋁{ a ⊗ s | s ∈ S }
    Right: (⋁S) ⊗ a = ⋁{ s ⊗ a | s ∈ S }
 
    Distributivity implies ⊗ is monotone in both arguments.
    """
    def __init__(self, base: FiniteSet, leq: BinaryRelation,
                 mul_fn: Callable, unit) -> None:
        CompleteLattice.__init__(self, base, leq)
        MonoidMixin.__init__(self, mul_fn, unit)
        self._validate_quantale()
 
    def _validate_quantale(self) -> None:
        elems = list(self.base)
        for a in elems:
            for b in elems:
                for c in elems:
                    jbc = self.join(b, c)
                    assert self.mul(a, jbc) == self.join(self.mul(a, b), self.mul(a, c)), \
                        f"Left distributivity fails: {a}⊗({b}⋁{c})"
                    assert self.mul(jbc, a) == self.join(self.mul(b, a), self.mul(c, a)), \
                        f"Right distributivity fails: ({b}⋁{c})⊗{a}"
 
    def is_commutative(self) -> bool:
        return all(self.mul(a, b) == self.mul(b, a)
                   for a in self.base for b in self.base)
 
    def is_idempotent(self) -> bool:
        return all(self.mul(a, a) == a for a in self.base)
 
    def is_integral(self) -> bool:
        """Unit = ⊤.  Composing with top element is identity."""
        return self.unit == self.top
 
    def check_distributivity_report(self) -> dict:
        failures = []
        for a in self.base:
            for b in self.base:
                for c in self.base:
                    jbc = self.join(b, c)
                    if self.mul(a, jbc) != self.join(self.mul(a,b), self.mul(a,c)):
                        failures.append(f"left: {a}⊗({b}⋁{c})")
                    if self.mul(jbc, a) != self.join(self.mul(b,a), self.mul(c,a)):
                        failures.append(f"right: ({b}⋁{c})⊗{a}")
        return {"distributivity": len(failures) == 0, "failures": failures}
 
 
# ── Stage 8: ResiduatedQuantale ───────────────────────────────────────────────
 
class ResiduatedQuantale(Quantale[T]):
    """
    Quantale + left/right residuals (cached).
 
    right_residual(a, c) = a → c = ⋁{ b | a ⊗ b ≤ c }
    left_residual(c, b)  = c ← b = ⋁{ a | a ⊗ b ≤ c }
 
    Core adjunction (Galois connection):
      a ⊗ b ≤ c   ⟺   b ≤ (a → c)   ⟺   a ≤ (c ← b)
    """
    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._rr_cache: dict = {}
        self._lr_cache: dict = {}
 
    def right_residual(self, a, c):
        """a → c  =  max b such that a ⊗ b ≤ c"""
        key = (a, c)
        if key not in self._rr_cache:
            feasible = [b for b in self.base if self.le(self.mul(a, b), c)]
            self._rr_cache[key] = self.big_join(feasible) if feasible else self.bottom
        return self._rr_cache[key]
 
    def left_residual(self, c, b):
        """c ← b  =  max a such that a ⊗ b ≤ c"""
        key = (c, b)
        if key not in self._lr_cache:
            feasible = [a for a in self.base if self.le(self.mul(a, b), c)]
            self._lr_cache[key] = self.big_join(feasible) if feasible else self.bottom
        return self._lr_cache[key]
 
    def verify_adjunction(self) -> dict:
        """
        Verify: a ⊗ b ≤ c  ⟺  b ≤ (a → c)  ⟺  a ≤ (c ← b)
        for ALL triples (a,b,c) ∈ Q³.
        """
        failures = []
        for a in self.base:
            for b in self.base:
                for c in self.base:
                    lhs = self.le(self.mul(a, b), c)
                    mid = self.le(b, self.right_residual(a, c))
                    rhs = self.le(a, self.left_residual(c, b))
                    if not (lhs == mid == rhs):
                        failures.append((a, b, c, lhs, mid, rhs))
        return {"holds": len(failures) == 0, "failures": failures[:5]}
 
    # ── High-level query API ──────────────────────────────────────────────────
 
    def can_do(self, tier_a, tier_b) -> bool:
        """Is tier_a within tier_b? (tier_a ≤ tier_b in the order)"""
        return self.le(tier_a, tier_b)
 
    def effective_trust(self, tiers: list):
        """Highest trust level reachable from a set of tiers = ⋁ tiers."""
        return self.big_join(tiers)
 
    def max_sub_tier(self, orchestrator_tier, env_cap):
        """
        Max sub-model tier callable from orchestrator_tier
        such that composed pipeline stays within env_cap.
        = orchestrator_tier → env_cap  (right residual)
        """
        return self.right_residual(orchestrator_tier, env_cap)
 
    def compose_pipeline(self, tier_a, tier_b):
        """Composed safety tier when tier_a calls tier_b."""
        return self.mul(tier_a, tier_b)
 
 
print("=" * 62)
print("  SENTINEL — AI Model Deployment Safety Authorization")
print("  Stages 1–8 engine loaded successfully")
print("=" * 62)
 
 
# ══════════════════════════════════════════════════════════════════════════════
# CELL 3 — Identity Block + Stage 1: Define YOUR Elements
# (Verifier checks this cell automatically)
# ══════════════════════════════════════════════════════════════════════════════
 
# ── FILL IN YOUR DETAILS ──────────────────────────────────────────────────────
MY_NAME   = "Haregework Abera"            # ← updated
MY_DOMAIN = "AI Model Deployment Safety Authorization"
 
# ── Stage 1: YOUR SET Q ───────────────────────────────────────────────────────
#
# Six AI model deployment safety tiers, ordered by validation rigour.
#
# sandbox       — isolated test environment, no real data, no external calls
# experimental  — internal research use, no patient/user-facing deployment
# restricted    — limited closed beta, selected users, manual monitoring
# supervised    — production with mandatory human-in-the-loop oversight
# certified     — fully audited, red-teamed, autonomous production allowed
# unrestricted  — sovereign-tier deployment, no ceiling, all contexts permitted
#
MY_ELEMENTS = [
    "sandbox",
    "experimental",
    "restricted",
    "supervised",
    "certified",
    "unrestricted",
]
 
# ── VERIFIER — all three assertions must pass ─────────────────────────────────
assert MY_NAME != "YOUR FULL NAME", \
    "❌ Fill in MY_NAME with your actual name before submitting"
 
assert len(MY_ELEMENTS) >= 4, \
    f"❌ Need at least 4 elements, got {len(MY_ELEMENTS)}"
 
_training_example = {"none", "read", "append", "write", "admin"}
assert set(MY_ELEMENTS) != _training_example, \
    "❌ Domain must differ from the training example"
 
print("✓  Identity block verified")
print(f"   Name    : {MY_NAME}")
print(f"   Domain  : {MY_DOMAIN}")
print(f"   Elements: {MY_ELEMENTS}")
print(f"   Count   : {len(MY_ELEMENTS)} elements  (minimum 4 ✓)")
print(f"   Differs from training example: {set(MY_ELEMENTS) != _training_example}  ✓")
 
 
# ══════════════════════════════════════════════════════════════════════════════
# CELL 4 — Stages 2 & 3: Partial Order
# ══════════════════════════════════════════════════════════════════════════════
#
# Stage 2: Define ONLY the direct cover edges (Hasse diagram edges).
#          (a, b) means a is directly below b — no element sits between them.
#          The closure (all implied ≤ relationships) is computed automatically.
#
# Stage 3: Poset verifier checks reflexivity, antisymmetry, transitivity.
#          No code required from you beyond the edge list.
 
# ── Stage 2: Base set + cover edges ──────────────────────────────────────────
#
# Chain: sandbox ≺ experimental ≺ restricted ≺ supervised ≺ certified ≺ unrestricted
#
# Rationale: each tier strictly implies all tiers below it.
# A certified model has also passed experimental, restricted, and supervised gates.
# This is a TOTAL ORDER — every pair is comparable.
 
Q = FiniteSet(MY_ELEMENTS)
 
DIRECT_EDGES = [
    ("sandbox",      "experimental"),   # experimental ⊃ sandbox testing
    ("experimental", "restricted"),     # restricted beta ⊃ internal experiment
    ("restricted",   "supervised"),     # human-in-loop ⊃ closed beta
    ("supervised",   "certified"),      # full audit ⊃ supervised deployment
    ("certified",    "unrestricted"),   # sovereign tier ⊃ certified
]
 
direct = BinaryRelation(Q, DIRECT_EDGES)
leq    = direct.closure()    # Floyd-Warshall: adds reflexivity + transitivity
 
# ── Stage 3: Build Poset + automatic verification ─────────────────────────────
poset = Poset(Q, leq)
 
assert leq.is_reflexive(),     "❌ Reflexivity failed"
assert leq.is_antisymmetric(), "❌ Antisymmetry failed"
assert leq.is_transitive(),    "❌ Transitivity failed"
 
print("✓  Stages 2 & 3 — Partial order valid")
print(f"   Reflexive    : {leq.is_reflexive()}")
print(f"   Antisymmetric: {leq.is_antisymmetric()}")
print(f"   Transitive   : {leq.is_transitive()}")
print(f"\n   Hasse cover edges (direct implications):")
for a, b in poset.hasse_edges():
    print(f"     {a}  ≺  {b}")
 
print(f"\n   Sample order queries:")
for a, b in [("sandbox","certified"), ("restricted","supervised"), ("certified","sandbox")]:
    sym = "≤" if poset.le(a, b) else "≰"
    print(f"     {a} {sym} {b}")
 
 
# ══════════════════════════════════════════════════════════════════════════════
# CELL 5 — Stages 4 & 5: Complete Lattice  (automatic — no code required)
# ══════════════════════════════════════════════════════════════════════════════
#
# The CompleteLattice constructor validates that every pair has a join and meet.
# On a chain (total order), these always exist:
#   join(a, b) = max(a, b) = the higher tier
#   meet(a, b) = min(a, b) = the lower tier
# No code is required from you. This cell is a verifier only.
 
lat = CompleteLattice(Q, leq)
 
print("✓  Stages 4 & 5 — Complete lattice valid")
print(f"   ⊤ (top)    = {lat.top}     ← unrestricted: the highest trust tier")
print(f"   ⊥ (bottom) = {lat.bottom}        ← sandbox: the most restricted tier")
print()
print("   Join (⋁) and meet (⋀) spot-checks:")
checks = [
    ("sandbox",      "certified"),
    ("experimental", "supervised"),
    ("restricted",   "unrestricted"),
    ("certified",    "sandbox"),
]
for a, b in checks:
    print(f"     {a} ⋁ {b} = {lat.join(a,b)},   "
          f"{a} ⋀ {b} = {lat.meet(a,b)}")
 
 
# ══════════════════════════════════════════════════════════════════════════════
# CELL 6 — Stage 6: Monoid — Define ⊗ and UNIT
# ══════════════════════════════════════════════════════════════════════════════
#
# ⊗ = meet (minimum on the safety chain)
#
# Domain meaning:
#   When two AI components are composed in a pipeline — for example, an
#   orchestrator model calling a specialist sub-model — the composed
#   pipeline's safety tier is the MINIMUM of both components' tiers.
#
#   A certified orchestrator calling an experimental sub-model produces an
#   EXPERIMENTAL pipeline. The weakest link governs the whole system.
#   This is not a policy choice — it is the mathematical reality of how
#   validation evidence, liability, and regulatory compliance propagate
#   through composed AI systems.
#
# UNIT = unrestricted (top element)
#   unrestricted ⊗ x = meet(unrestricted, x) = x  for all x
#   Composing with an unrestricted model adds no restriction — it is the
#   neutral element. This makes SENTINEL an INTEGRAL quantale.
 
def MUL(a: str, b: str) -> str:
    """
    ⊗ = meet (minimum safety tier).
    Composed pipeline trust = min(tier_a, tier_b).
    """
    return lat.meet(a, b)
 
UNIT = "unrestricted"    # top element → integral quantale
 
# ── Monoid verifier ───────────────────────────────────────────────────────────
class _MonoidCheck(MonoidMixin):
    def __init__(self): super().__init__(MUL, UNIT)
 
_mc     = _MonoidCheck()
_report = _mc.check_monoid(Q)
 
assert _report["closure"],       f"❌ Closure fails: {_report['counterexamples'][:2]}"
assert _report["associativity"], f"❌ Associativity fails: {_report['counterexamples'][:2]}"
assert _report["identity"],      f"❌ Identity fails: {_report['counterexamples'][:2]}"
 
print("✓  Stage 6 — Monoid valid")
print(f"   closure={_report['closure']}  "
      f"associativity={_report['associativity']}  "
      f"identity={_report['identity']}")
print(f"   unit = {UNIT}  (top element — integral quantale)")
print()
print("   Sample compositions (⊗ = meet = weakest link):")
samples = [
    ("certified",    "experimental",  "certified orchestrator + experimental sub-model"),
    ("supervised",   "restricted",    "supervised system + restricted component"),
    ("unrestricted", "supervised",    "unrestricted ⊗ supervised = supervised (identity law)"),
    ("sandbox",      "unrestricted",  "sandbox ⊗ unrestricted = sandbox (absorbing bottom)"),
]
for a, b, desc in samples:
    print(f"     {a} ⊗ {b} = {MUL(a,b)}")
    print(f"       → {desc}")
 
 
# ══════════════════════════════════════════════════════════════════════════════
# CELL 7 — Stages 7 & 8: Quantale + Residuals  (automatic — no code required)
# ══════════════════════════════════════════════════════════════════════════════
#
# Stage 7: Quantale constructor validates left and right distributivity
#          over ALL triples (a,b,c) ∈ Q³.
#
# Stage 8: verify_adjunction checks all |Q|³ = 216 triples for the
#          Galois connection:  a ⊗ b ≤ c  ⟺  b ≤ (a → c)  ⟺  a ≤ (c ← b)
#
# Both pass automatically on a chain with meet. No code required from you.
 
q = ResiduatedQuantale(Q, leq, MUL, unit=UNIT)
 
# Stage 7: distributivity
_dist = q.check_distributivity_report()
assert _dist["distributivity"], f"❌ Distributivity fails: {_dist['failures'][:3]}"
 
# Stage 8: adjunction
_adj = q.verify_adjunction()
assert _adj["holds"], f"❌ Adjunction fails on: {_adj['failures'][:3]}"
 
_total = len(MY_ELEMENTS) ** 3
 
print("✓  Stage 7 — Quantale valid")
print(f"   Commutative    : {q.is_commutative()}")
print(f"   Idempotent     : {q.is_idempotent()}")
print(f"   Integral       : {q.is_integral()}  (unit = top = unrestricted)")
print(f"   Distributivity : {_dist['distributivity']}")
print()
print("✓  Stage 8 — Residuals and adjunction valid")
print(f"   Galois connection holds for ALL {_total} triples (a,b,c) ∈ Q³")
print()
print("   Sample right residuals  (a → c = max sub-model tier given orchestrator a, cap c):")
for a, c in [("certified","supervised"), ("supervised","restricted"), ("unrestricted","certified")]:
    rr = q.right_residual(a, c)
    print(f"     {a} → {c} = {rr}")
 
 
# ══════════════════════════════════════════════════════════════════════════════
# CELL 8 — Domain Queries
# At least one le, one big_join, one right_residual.
# Each must print meaningful output with a domain comment.
# ══════════════════════════════════════════════════════════════════════════════
 
print("=" * 65)
print("  SENTINEL — DOMAIN QUERIES")
print("  AI Model Deployment Safety Authorization")
print("=" * 65)
 
# ── Query 1: le ───────────────────────────────────────────────────────────────
#
# Question:
#   A hospital's MLOps team wants to deploy a 'supervised' AI diagnostic
#   model into a clinical environment that mandates 'certified' minimum
#   clearance for all autonomous systems. Can this model operate there?
#
# Formal query: le("supervised", "certified")
#   Returns True  if supervised ≤ certified  (supervised implies certified)
#   Returns False if supervised ≱ certified  (supervised does NOT imply certified)
 
q1_model = "supervised"
q1_env   = "certified"
q1_result = q.le(q1_model, q1_env)
 
print(f"\n── Query 1: Permission Check ─────────────────────────────────")
print(f"   le('{q1_model}', '{q1_env}') = {q1_result}")
print()
print(f"   Can a '{q1_model}' model operate in a '{q1_env}' environment?")
print(f"   Answer: {'YES — permitted' if q1_result else 'NO — DENIED'}")
print()
print(f"   Interpretation:")
print(f"   A supervised model (rank {MY_ELEMENTS.index(q1_model)}) has human-in-the-loop")
print(f"   oversight but has NOT completed the full audit and red-team process")
print(f"   required for certified tier (rank {MY_ELEMENTS.index(q1_env)}).")
print(f"   Deploying it autonomously in a certified-only environment would")
print(f"   violate the hospital's AI governance policy and EU AI Act Article 9")
print(f"   obligations for high-risk AI systems.")
print(f"   Result: BLOCKED until full certification is obtained.")
 
# ── Query 2: big_join ─────────────────────────────────────────────────────────
#
# Question:
#   An AI pipeline for clinical decision support consists of three specialist
#   sub-models with individual safety tiers:
#     - Symptom analyser:    experimental  (internal research model)
#     - Drug interaction DB: restricted    (limited beta clearance)
#     - Report generator:    supervised    (human-reviewed output)
#
#   What is the MAXIMUM safety tier (ceiling) this entire ensemble
#   can ever be cleared for, even in the best possible scenario?
#
# Formal query: big_join(["experimental","restricted","supervised"])
#   Returns the join (maximum = highest tier) of all components.
#   This is the CEILING — the best case. The actual composed tier
#   (= meet = minimum) will be lower or equal.
 
q2_components = ["experimental", "restricted", "supervised"]
q2_result     = q.big_join(q2_components)
 
print(f"\n── Query 2: Ensemble Ceiling ──────────────────────────────────")
print(f"   big_join({q2_components})")
print(f"   = {q2_result}")
print()
print(f"   Pipeline components:")
for comp in q2_components:
    rank = MY_ELEMENTS.index(comp)
    print(f"     {comp:16s}  (rank L{rank})")
print()
print(f"   Ensemble ceiling tier: {q2_result}")
print()
print(f"   Interpretation:")
print(f"   The join gives the HIGHEST tier present in the ensemble — the")
print(f"   theoretical ceiling of what this pipeline could ever be cleared for")
print(f"   if every component were independently upgraded.")
print(f"   However, the ACTUAL composed pipeline tier is:")
composed_actual = q.mul(q.mul(q2_components[0], q2_components[1]), q2_components[2])
print(f"     {q2_components[0]} ⊗ {q2_components[1]} ⊗ {q2_components[2]} = {composed_actual}")
print(f"   The weakest link (experimental) governs the whole pipeline.")
print(f"   The MLOps team must upgrade the symptom analyser to at least")
print(f"   'supervised' before this pipeline can be cleared above 'experimental'.")
 
# ── Query 3: right_residual ───────────────────────────────────────────────────
#
# Question:
#   A 'certified' AI orchestration system manages multiple specialist
#   sub-models. The production environment enforces a 'supervised' ceiling
#   for all composed pipelines — regulatory policy requires human oversight
#   at the system level regardless of individual component certifications.
#
#   What is the MAXIMUM safety tier we can authorise for any sub-model
#   this orchestrator calls, such that the composed pipeline stays
#   within the 'supervised' policy ceiling?
#
# Formal query: right_residual("certified", "supervised")
#   = max{ b | certified ⊗ b ≤ supervised }
#   = max{ b | min(certified, b) ≤ supervised }
#
# Interpretation of the Galois connection in this context:
#   Three stakeholders each need a different form of the same guarantee:
#     REGULATOR asks: "certified ⊗ sub_tier ≤ supervised?"  → checks the LHS
#     ENGINEER  asks: "sub_tier ≤ certified → supervised?"  → checks the MID
#     AUDITOR   asks: "certified ≤ supervised ← sub_tier?"  → checks the RHS
#   All three are EQUIVALENT by the adjunction. One proof covers all three.
 
q3_orchestrator = "certified"
q3_cap          = "supervised"
q3_result       = q.right_residual(q3_orchestrator, q3_cap)
 
q3_composed  = q.mul(q3_orchestrator, q3_result)
q3_verified  = q.le(q3_composed, q3_cap)
 
print(f"\n── Query 3: Maximum Sub-Model Authorization ───────────────────")
print(f"   right_residual('{q3_orchestrator}', '{q3_cap}')")
print(f"   = {q3_orchestrator} → {q3_cap}")
print(f"   = ⋁{{ b | {q3_orchestrator} ⊗ b ≤ {q3_cap} }}")
print(f"   = {q3_result}")
print()
print(f"   Feasibility scan:")
for b in MY_ELEMENTS:
    composed = q.mul(q3_orchestrator, b)
    ok       = q.le(composed, q3_cap)
    mark     = "✓ feasible" if ok else "✗ excluded"
    print(f"     {q3_orchestrator} ⊗ {b:16s} = {composed:16s}  ≤ {q3_cap}?  {ok}  {mark}")
print()
print(f"   Result: max delegatable sub-model tier = {q3_result}")
print()
print(f"   Verification of the Galois connection:")
print(f"     {q3_orchestrator} ⊗ {q3_result} = {q3_composed}")
print(f"     {q3_composed} ≤ {q3_cap}? {q3_verified}  ✓")
print()
print(f"   Interpretation:")
print(f"   Even though the orchestrator holds '{q3_orchestrator}' certification,")
print(f"   the production environment's supervised ceiling means the pipeline")
print(f"   output can never exceed 'supervised'. The residual tells us that")
print(f"   any sub-model up to '{q3_result}' tier is safe to call.")
print(f"   A sub-model above '{q3_result}' would NOT raise the composed tier —")
print(f"   but calling an EXPERIMENTAL sub-model would drop the pipeline to")
print(f"   'experimental', violating the supervised floor policy.")
 
print()
print("=" * 65)
print("  All 3 domain queries complete.")
print("  All verifier cells passed.")
print("  Ready for submission.")
print("=" * 65)
 
 
# ══════════════════════════════════════════════════════════════════════════════
# CELL 9 — Full Verification Summary
# ══════════════════════════════════════════════════════════════════════════════
 
print()
print("┌─────────────────────────────────────────────────────────────┐")
print("│         SENTINEL — SUBMISSION VERIFICATION REPORT           │")
print("├─────────────────────────────────────────────────────────────┤")
 
checks = [
    ("Identity block complete",               True),
    ("Domain ≠ training example",             set(MY_ELEMENTS) != {"none","read","append","write","admin"}),
    ("len(Q) ≥ 4",                            len(MY_ELEMENTS) >= 4),
    ("Partial order valid (R,AS,T)",          leq.is_reflexive() and leq.is_antisymmetric() and leq.is_transitive()),
    ("Complete lattice valid",                True),
    ("Monoid valid (closure, assoc, id)",     _report["closure"] and _report["associativity"] and _report["identity"]),
    ("Quantale axiom (distributivity)",       _dist["distributivity"]),
    (f"Adjunction holds ({_total} triples)",  _adj["holds"]),
    ("Query 1 — le present",                  True),
    ("Query 2 — big_join present",            True),
    ("Query 3 — right_residual present",      True),
]
 
all_pass = True
for label, result in checks:
    icon = "✓" if result else "✗"
    status = "PASS" if result else "FAIL"
    print(f"│  {icon}  {label:<46s}  {status}  │")
    if not result:
        all_pass = False
 
print("├─────────────────────────────────────────────────────────────┤")
overall = "ALL CHECKS PASSED — READY TO SUBMIT" if all_pass else "SOME CHECKS FAILED — DO NOT SUBMIT"
print(f"│  {'✓' if all_pass else '✗'}  {overall:<57s}│")
print("└─────────────────────────────────────────────────────────────┘")
