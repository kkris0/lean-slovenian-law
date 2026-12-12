/-!
# SiLaw.Basic: core types for formalised Slovenian legislation (Layer 1)

Inspired by `lexifina/lean-us-law` and `richardsondx/lean-canadian-law`,
adapted for Slovenian consolidated statutes (NPB — neuradna prečiščena
besedila) from PISRS. Core Lean 4 only, no Mathlib dependency.
-/

namespace SiLaw

/-- One numbered subdivision inside an article (člen).
    Encoded as `"kind:label"`, e.g.:
    - `"odst:(1)"` for an odstavek (paragraph)
    - `"tocka:1."` or `"tocka:a)"` for a točka (point)
    - `"def:delavec"` for a locally defined term. -/
abbrev Sub := String

/-- One article (člen) of a Slovenian legal act.
    - `ctx`: `"body"` or `"prilogaN"` for schedules/annexes.
    - `label`: normalized article number, e.g. `"1"`, `"15.a"`, `"124.b"`.
    - `repealed`: `true` if the article is marked `(črtan)` or
      `(prenehal veljati)` in the consolidated text (NPB). -/
structure Article where
  ctx : String
  label : String
  repealed : Bool
  subs : List Sub
  deriving DecidableEq, Repr

/-- One consolidated Slovenian legal instrument (Zakon, Uredba, Pravilnik,
    Ustava, ...) represented as structural data.

    Each cross-reference is a `(site, target, position)` triple:
    - `site`: `"ctx:label"` of the citing article (e.g. `"body:14"`).
    - `target`: the referenced article label, act acronym/SOP, or defined term.
    - `position`: the precomputed index in the lookup list (`articles`,
      `nationalIndex`, or `defs`), or `list.length` when absent.

    Carrying `position` lets the Lean kernel verify each reference in O(1)
    list lookup + one string comparison, avoiding kernel OOM on large codes
    such as OZ, KZ-1, or ZGD-1. -/
structure Act where
  sop : String
  acronym : String
  title : String
  articles : List Article
  defs : List String
  internalRefs : List (String × String × Nat)
  externalRefs : List (String × String × Nat)
  defRefs : List (String × String × Nat)
  deriving DecidableEq, Repr

/-- Flat list of article labels of an act. -/
def labels (a : Act) : List String :=
  a.articles.map fun art => art.label

/-- Internal references that name no article in this act.
    Empty list = pass. Proved per act in generated shards via `by decide`. -/
def internalFaults (a : Act) : List (String × String) :=
  let ls := labels a
  a.internalRefs.filterMap fun r =>
    if ls[r.2.2]? == some r.2.1 then none else some (r.1, r.2.1)

/-- Internal references from live provisions that resolve to an article
    marked `(črtan)` / `(prenehal veljati)` in the consolidated text. -/
def repealedRefFaults (a : Act) : List (String × String) :=
  a.internalRefs.filterMap fun r =>
    match a.articles[r.2.2]? with
    | some art =>
      if art.label == r.2.1 && art.repealed then some (r.1, r.2.1) else none
    | none => none

/-- External references whose target acronym or SOP identifier does not
    appear at the claimed position in the national index of Slovenian acts. -/
def externalFaults (nationalIndex : List String) (a : Act) : List (String × String) :=
  a.externalRefs.filterMap fun r =>
    if nationalIndex[r.2.2]? == some r.2.1 then none else some (r.1, r.2.1)

/-- Definition references whose term is not defined locally in this act. -/
def defRefFaults (a : Act) : List (String × String) :=
  a.defRefs.filterMap fun r =>
    if a.defs[r.2.2]? == some r.2.1 then none else some (r.1, r.2.1)

end SiLaw
