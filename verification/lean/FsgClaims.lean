import Std

/- A handwritten policy model. This is NOT Aeneas-generated Rust semantics. -/
namespace FsgClaims

inductive Backend where
  | openJml | framaC | prusti | kani | esbmc | other
  deriving DecidableEq
inductive Mode where
  | esc | parse | check | compile | other
  deriving DecidableEq
inductive Status where
  | verified | parsed | staticChecked | rustChecked | cChecked | compiled | other
  deriving DecidableEq
inductive Completeness where
  | unknown | complete | incomplete
  deriving DecidableEq
inductive Claim where
  | noProof | staticCheck | boundedEvidence | boundedCppProof | deductiveProof
  deriving DecidableEq

structure Observation where
  backend : Backend
  mode : Mode
  status : Status
  completeness : Completeness
  completed : Bool
  dropped : Bool
  consistent : Bool
  priorAllows : Bool
  backendNoProof : Bool

def accepted (o : Observation) : Bool := o.completed && o.consistent && o.priorAllows

def proofClaim : Backend → Claim
  | .openJml | .framaC | .prusti => .deductiveProof
  | .kani => .boundedEvidence
  | .esbmc => .boundedCppProof
  | .other => .noProof

def decideClaim (o : Observation) : Claim :=
  if !accepted o then .noProof else
  match o.mode with
  | .esc =>
    if o.status != .verified || o.completeness == .incomplete || o.dropped || o.backendNoProof
    then .noProof else proofClaim o.backend
  | .check =>
    if o.status == .verified || o.status == .staticChecked ||
       o.status == .rustChecked || o.status == .cChecked
    then .staticCheck else .noProof
  | .compile =>
    if o.status == .compiled || o.status == .staticChecked ||
       o.status == .rustChecked || o.status == .cChecked
    then .staticCheck else .noProof
  | _ => .noProof

def satisfied (o : Observation) : Bool :=
  decideClaim o != .noProof ||
  (accepted o && o.mode == .parse && (o.status == .verified || o.status == .parsed))

/- Independently stated eligibility: this does not call decideClaim. Unknown
   completeness is deliberately permitted by the existing production policy. -/
def DeductiveEligible (o : Observation) : Prop :=
  o.completed = true ∧ o.consistent = true ∧ o.priorAllows = true ∧
  o.mode = .esc ∧ o.status = .verified ∧ o.completeness ≠ .incomplete ∧
  o.dropped = false ∧ o.backendNoProof = false ∧
  (o.backend = .openJml ∨ o.backend = .framaC ∨ o.backend = .prusti)

theorem deductive_iff_eligible (o : Observation) :
    decideClaim o = .deductiveProof ↔ DeductiveEligible o := by
  rcases o with ⟨backend, mode, status, completeness, completed, dropped, consistent, prior, narrow⟩
  cases completed <;> cases consistent <;> cases prior <;>
    simp_all [decideClaim, accepted, DeductiveEligible]
  all_goals
    cases mode <;> cases dropped <;> cases narrow <;>
      cases completeness <;> cases status <;> cases backend <;>
      simp [proofClaim]

theorem incomplete_esc_no_proof (o : Observation)
    (hm : o.mode = .esc) (hc : o.completeness = .incomplete) :
    decideClaim o = .noProof := by
  simp [decideClaim, hm, hc]

theorem dropped_esc_no_proof (o : Observation)
    (hm : o.mode = .esc) (hd : o.dropped = true) :
    decideClaim o = .noProof := by
  simp [decideClaim, hm, hd]

theorem inconsistent_no_proof (o : Observation) (h : o.consistent = false) :
    decideClaim o = .noProof := by
  simp [decideClaim, accepted, h]

theorem prior_denial_no_proof (o : Observation) (h : o.priorAllows = false) :
    decideClaim o = .noProof := by
  simp [decideClaim, accepted, h]

theorem parse_no_proof (o : Observation) (h : o.mode = .parse) :
    decideClaim o = .noProof := by
  simp [decideClaim, h]

/- Positive behavior excludes a vacuous always-reject policy. -/
def positiveExample : Observation :=
  ⟨.openJml, .esc, .verified, .unknown, true, false, true, true, false⟩

theorem unknown_completeness_can_succeed :
    decideClaim positiveExample = .deductiveProof ∧ satisfied positiveExample = true := by
  decide

#print axioms deductive_iff_eligible
#print axioms incomplete_esc_no_proof
#print axioms dropped_esc_no_proof
#print axioms inconsistent_no_proof
#print axioms prior_denial_no_proof
#print axioms parse_no_proof
#print axioms unknown_completeness_can_succeed

end FsgClaims
