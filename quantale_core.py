"""
quantale_core.py
================
SENTINEL — AI Model Deployment Safety Authorization
Importable quantale domain module.
 
Domain
------
Q = { sandbox, experimental, restricted, supervised, certified, unrestricted }
≤ = total order (chain):
    sandbox < experimental < restricted < supervised < certified < unrestricted
⊗ = meet (min on chain)   — composed pipeline trust = weakest component
unit = unrestricted (top) — integral quantale
 
Key residual:
    right_residual(orchestrator_tier, env_cap) = max sub-model tier callable
    such that the composed pipeline stays within the environment's policy ceiling.
"""
 
from __future__ import annotations
from typing import TypeVar, Generic, Callable
from itertools import product as cartesian
 
T = TypeVar("T")
 
 
# ══════════════════════════════════════════════════════════════════════════════
# Stages 1–8  (verbatim from training engine)
# ══════════════════════════════════════════════════════════════════════════════
 
class FiniteSet(Generic[T]):
    def __init__(self, elements):
        seen = []
        for e in elements:
            if e not in seen: seen.append(e)
        self._elements = seen
    def __contains__(self, x): return x in self._elements
    def __iter__(self):         return iter(self._elements)
    def __len__(self):          return len(self._elements)
    def __repr__(self):         return "{" + ", ".join(str(e) for e in self._elements) + "}"
    def power_set(self):
        elems, result = list(self._elements), []
        for mask in range(1 << len(elems)):
            result.append(frozenset(elems[i] for i in range(len(elems)) if mask & (1 << i)))
        return result
    def cartesian_product(self): return list(cartesian(self._elements, repeat=2))
 
 
class BinaryRelation(Generic[T]):
    def __init__(self, base, pairs):
        self.base = base
        for a, b in pairs: assert a in base and b in base
        self._pairs = frozenset(pairs)
    def __contains__(self, pair): return pair in self._pairs
    def holds(self, a, b):        return (a, b) in self._pairs
    def is_reflexive(self):       return all(self.holds(a, a) for a in self.base)
    def is_symmetric(self):       return all(self.holds(b, a) for (a, b) in self._pairs)
    def is_antisymmetric(self):
        for (a, b) in self._pairs:
            if a != b and self.holds(b, a): return False
        return True
    def is_transitive(self):
        for (a, b) in self._pairs:
            for c in self.base:
                if self.holds(b, c) and not self.holds(a, c): return False
        return True
    def closure(self):
        elems = list(self.base)
        reach = {(a, b): self.holds(a, b) for a in elems for b in elems}
        for e in elems: reach[(e, e)] = True
        for k in elems:
            for a in elems:
                for b in elems:
                    if reach[(a, k)] and reach[(k, b)]: reach[(a, b)] = True
        return BinaryRelation(self.base, [(a, b) for (a, b), v in reach.items() if v])
 
 
class Poset(Generic[T]):
    def __init__(self, base, leq):
        self.base, self.leq = base, leq
        assert leq.is_reflexive() and leq.is_antisymmetric() and leq.is_transitive()
    def le(self, a, b): return self.leq.holds(a, b)
    def lt(self, a, b): return self.le(a, b) and a != b
    def comparable(self, a, b): return self.le(a, b) or self.le(b, a)
    def upper_bounds(self, sub): return [c for c in self.base if all(self.le(x, c) for x in sub)]
    def lower_bounds(self, sub): return [c for c in self.base if all(self.le(c, x) for x in sub)]
    def hasse_edges(self):
        edges = []
        for a in self.base:
            for b in self.base:
                if self.lt(a, b):
                    mid = [c for c in self.base if c != a and c != b
                           and self.lt(a, c) and self.lt(c, b)]
                    if not mid: edges.append((a, b))
        return edges
 
 
class Lattice(Poset[T]):
    def __init__(self, base, leq):
        super().__init__(base, leq)
        for a in self.base:
            for b in self.base:
                assert self._find_join(a, b) is not None
                assert self._find_meet(a, b) is not None
    def _find_join(self, a, b):
        ubs = self.upper_bounds([a, b])
        c   = [c for c in ubs if all(self.le(c, d) for d in ubs)]
        return c[0] if c else None
    def _find_meet(self, a, b):
        lbs = self.lower_bounds([a, b])
        c   = [c for c in lbs if all(self.le(d, c) for d in lbs)]
        return c[0] if c else None
    def join(self, a, b): r = self._find_join(a, b); assert r is not None; return r
    def meet(self, a, b): r = self._find_meet(a, b); assert r is not None; return r
 
 
class CompleteLattice(Lattice[T]):
    @property
    def top(self):    return self.big_join(list(self.base))
    @property
    def bottom(self): return self.big_meet(list(self.base))
    def big_join(self, subset):
        if not subset: return self.big_meet(list(self.base))
        r = subset[0]
        for x in subset[1:]: r = self.join(r, x)
        return r
    def big_meet(self, subset):
        if not subset:
            c = [c for c in self.base if all(self.le(x, c) for x in self.base)]
            return c[0]
        r = subset[0]
        for x in subset[1:]: r = self.meet(r, x)
        return r
    def is_top(self, a):    return a == self.top
    def is_bottom(self, a): return a == self.bottom
 
 
class MonoidMixin(Generic[T]):
    def __init__(self, mul_fn, unit):
        self._mul_fn, self._unit = mul_fn, unit
    def mul(self, a, b): return self._mul_fn(a, b)
    @property
    def unit(self): return self._unit
    def check_monoid(self, base):
        elems = list(base)
        res   = {"closure": True, "associativity": True, "identity": True, "counterexamples": []}
        for a in elems:
            for b in elems:
                if self.mul(a, b) not in base: res["closure"] = False
        for a in elems:
            for b in elems:
                for c in elems:
                    if self.mul(self.mul(a,b),c) != self.mul(a,self.mul(b,c)):
                        res["associativity"] = False
        for a in elems:
            if self.mul(self._unit,a) != a or self.mul(a,self._unit) != a:
                res["identity"] = False
        return res
 
 
class Quantale(CompleteLattice[T], MonoidMixin[T]):
    def __init__(self, base, leq, mul_fn, unit):
        CompleteLattice.__init__(self, base, leq)
        MonoidMixin.__init__(self, mul_fn, unit)
        self._validate_quantale()
    def _validate_quantale(self):
        for a in self.base:
            for b in self.base:
                for c in self.base:
                    jbc = self.join(b, c)
                    assert self.mul(a,jbc) == self.join(self.mul(a,b), self.mul(a,c))
                    assert self.mul(jbc,a) == self.join(self.mul(b,a), self.mul(c,a))
    def is_commutative(self): return all(self.mul(a,b)==self.mul(b,a) for a in self.base for b in self.base)
    def is_idempotent(self):  return all(self.mul(a,a)==a for a in self.base)
    def is_integral(self):    return self.unit == self.top
    def check_distributivity_report(self):
        failures = []
        for a in self.base:
            for b in self.base:
                for c in self.base:
                    jbc = self.join(b, c)
                    if self.mul(a,jbc) != self.join(self.mul(a,b),self.mul(a,c)): failures.append(f"L:{a}")
                    if self.mul(jbc,a) != self.join(self.mul(b,a),self.mul(c,a)): failures.append(f"R:{a}")
        return {"distributivity": len(failures)==0, "failures": failures}
 
 
class ResiduatedQuantale(Quantale[T]):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._rr_cache, self._lr_cache = {}, {}
    def right_residual(self, a, c):
        key = (a, c)
        if key not in self._rr_cache:
            fs = [b for b in self.base if self.le(self.mul(a,b), c)]
            self._rr_cache[key] = self.big_join(fs) if fs else self.bottom
        return self._rr_cache[key]
    def left_residual(self, c, b):
        key = (c, b)
        if key not in self._lr_cache:
            fs = [a for a in self.base if self.le(self.mul(a,b), c)]
            self._lr_cache[key] = self.big_join(fs) if fs else self.bottom
        return self._lr_cache[key]
    def verify_adjunction(self):
        failures = []
        for a in self.base:
            for b in self.base:
                for c in self.base:
                    l1 = self.le(self.mul(a,b), c)
                    l2 = self.le(b, self.right_residual(a,c))
                    l3 = self.le(a, self.left_residual(c,b))
                    if not (l1==l2==l3): failures.append((a,b,c,l1,l2,l3))
        return {"holds": len(failures)==0, "failures": failures[:5]}
    def can_do(self, a, b):                  return self.le(a, b)
    def effective_trust(self, tiers):         return self.big_join(tiers)
    def max_sub_tier(self, orch, cap):        return self.right_residual(orch, cap)
    def compose_pipeline(self, a, b):         return self.mul(a, b)
 
 
# ══════════════════════════════════════════════════════════════════════════════
# SENTINEL Domain Definition
# ══════════════════════════════════════════════════════════════════════════════
 
LEVELS = [
    "sandbox",
    "experimental",
    "restricted",
    "supervised",
    "certified",
    "unrestricted",
]
 
LEVEL_IDX = {v: i for i, v in enumerate(LEVELS)}
 
LEVEL_META = {
    "sandbox":      {
        "rank": "L0", "label": "Sandbox",
        "desc": "Isolated test environment. No real data. No external calls.",
        "color_key": "l0",
    },
    "experimental": {
        "rank": "L1", "label": "Experimental",
        "desc": "Internal research use only. No user-facing deployment.",
        "color_key": "l1",
    },
    "restricted": {
        "rank": "L2", "label": "Restricted",
        "desc": "Closed beta. Selected users. Manual monitoring required.",
        "color_key": "l2",
    },
    "supervised": {
        "rank": "L3", "label": "Supervised",
        "desc": "Production with mandatory human-in-the-loop oversight.",
        "color_key": "l3",
    },
    "certified": {
        "rank": "L4", "label": "Certified",
        "desc": "Fully audited and red-teamed. Autonomous production allowed.",
        "color_key": "l4",
    },
    "unrestricted": {
        "rank": "L5", "label": "Unrestricted",
        "desc": "Sovereign deployment. All contexts permitted. No ceiling.",
        "color_key": "l5",
    },
}
 
 
def build_quantale() -> ResiduatedQuantale:
    """Build and return the SENTINEL AI Safety Quantale."""
    Q      = FiniteSet(LEVELS)
    edges  = [(LEVELS[i], LEVELS[i+1]) for i in range(len(LEVELS)-1)]
    direct = BinaryRelation(Q, edges)
    leq    = direct.closure()
    lat    = CompleteLattice(Q, leq)
    return ResiduatedQuantale(Q, leq, lambda a, b: lat.meet(a, b), unit="unrestricted")
 
 
# Singleton instances for import
quantale         = build_quantale()
residual_matrix  = {a: {c: quantale.right_residual(a, c) for c in LEVELS} for a in LEVELS}
 
 
if __name__ == "__main__":
    q = quantale
    print("SENTINEL — AI Model Deployment Safety Authorization")
    print("=" * 52)
    print(f"Elements : {LEVELS}")
    print(f"Bottom ⊥ : {q.bottom}  (most restricted)")
    print(f"Top    ⊤ : {q.top}  (no ceiling)")
    print(f"Commutative: {q.is_commutative()}  Idempotent: {q.is_idempotent()}  Integral: {q.is_integral()}")
    adj = q.verify_adjunction()
    print(f"Adjunction holds for all {len(LEVELS)**3} triples: {adj['holds']}")
    print()
    print("Right residual samples:")
    for a, c in [("certified","supervised"), ("supervised","restricted"), ("unrestricted","certified")]:
        print(f"  {a} → {c}  =  {q.right_residual(a,c)}")
