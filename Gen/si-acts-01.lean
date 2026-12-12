-- Generated shard si-acts-01.lean by tools/generate.py. Do not edit by hand.
import SiLaw.Basic
import SiLaw.Index

set_option maxRecDepth 8192
set_option maxHeartbeats 0

namespace SiLaw.Gen

def act_1 : Act := {
  sop := "1991-01-1409",
  acronym := "URS",
  title := "Ustava Republike Slovenije (pilotni vzorec)",
  articles := [{ ctx := "body", label := "1", repealed := false, subs := [] }, { ctx := "body", label := "2", repealed := false, subs := [] }, { ctx := "body", label := "3", repealed := false, subs := ["odst:(1)", "odst:(2)"] }, { ctx := "body", label := "3.a", repealed := false, subs := ["odst:(1)"] }],
  defs := [],
  internalRefs := [("body:3", "2", 1), ("body:3.a", "3", 2)],
  externalRefs := [],
  defRefs := []
}
theorem act_1_internal : internalFaults act_1 = [] := by decide
theorem act_1_repealed : repealedRefFaults act_1 = [] := by decide
theorem act_1_external : externalFaults nationalIndex act_1 = [] := by decide
theorem act_1_defrefs  : defRefFaults act_1 = [] := by decide

def act_2 : Act := {
  sop := "2013-01-0774",
  acronym := "ZDR-1",
  title := "Zakon o delovnih razmerjih (pilotni vzorec)",
  articles := [{ ctx := "body", label := "1", repealed := false, subs := ["odst:(1)", "odst:(2)"] }, { ctx := "body", label := "5", repealed := false, subs := ["odst:(1)", "odst:(2)", "def:delavec", "def:delodajalec"] }, { ctx := "body", label := "12", repealed := true, subs := [] }, { ctx := "body", label := "15.a", repealed := false, subs := ["odst:(1)", "odst:(2)", "odst:(3)"] }],
  defs := ["delavec", "delodajalec"],
  internalRefs := [("body:15.a", "5", 1), ("body:15.a", "1", 0), ("body:15.a", "12", 2), ("body:15.a", "99", 4)],
  externalRefs := [("body:1", "OZ", 3), ("body:15.a", "ZNEOBS-9", 6), ("body:15.a", "ZUP", 6)],
  defRefs := []
}
theorem act_2_internal : internalFaults act_2 = [("body:15.a", "99")] := by decide
theorem act_2_repealed : repealedRefFaults act_2 = [("body:15.a", "12")] := by decide
theorem act_2_external : externalFaults nationalIndex act_2 = [("body:15.a", "ZNEOBS-9"), ("body:15.a", "ZUP")] := by decide
theorem act_2_defrefs  : defRefFaults act_2 = [] := by decide

def act_3 : Act := {
  sop := "2008-01-2296",
  acronym := "OZ",
  title := "Obligacijski zakonik (pilotni vzorec)",
  articles := [{ ctx := "body", label := "1", repealed := false, subs := ["odst:(1)"] }, { ctx := "body", label := "2", repealed := false, subs := ["odst:(1)"] }, { ctx := "body", label := "3", repealed := false, subs := ["odst:(1)"] }],
  defs := [],
  internalRefs := [("body:2", "1", 0), ("body:2", "3", 2), ("body:2", "1", 0), ("body:3", "1", 0), ("body:3", "2", 1)],
  externalRefs := [("body:3", "ZDR-1", 5)],
  defRefs := []
}
theorem act_3_internal : internalFaults act_3 = [] := by decide
theorem act_3_repealed : repealedRefFaults act_3 = [] := by decide
theorem act_3_external : externalFaults nationalIndex act_3 = [] := by decide
theorem act_3_defrefs  : defRefFaults act_3 = [] := by decide

end SiLaw.Gen
