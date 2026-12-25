import Generated.FsgClaims
import FsgClaims

namespace ClaimsCorrespondence

def backend : FsgClaims.Backend → ExtractedClaims.Backend
  | .openJml => .OpenJml | .framaC => .FramaC | .prusti => .Prusti
  | .kani => .Kani | .esbmc => .Esbmc | .other => .Other
def mode : FsgClaims.Mode → ExtractedClaims.Mode
  | .esc => .Esc | .parse => .Parse | .check => .Check | .compile => .Compile | .other => .Other
def status : FsgClaims.Status → ExtractedClaims.Status
  | .verified => .Verified | .parsed => .Parsed | .staticChecked => .StaticChecked
  | .rustChecked => .RustChecked | .cChecked => .CChecked | .compiled => .Compiled | .other => .Other
def completeness : FsgClaims.Completeness → ExtractedClaims.Completeness
  | .unknown => .Unknown | .complete => .Complete | .incomplete => .Incomplete
def claim : FsgClaims.Claim → ExtractedClaims.Claim
  | .noProof => .NoProof | .staticCheck => .StaticCheck | .boundedEvidence => .BoundedEvidence
  | .boundedCppProof => .BoundedCppProof | .deductiveProof => .DeductiveProof

def observation (o : FsgClaims.Observation) : ExtractedClaims.Observation :=
  ⟨backend o.backend, mode o.mode, status o.status, completeness o.completeness,
    o.completed, o.dropped, o.consistent, o.priorAllows, o.backendNoProof⟩

attribute [local simp] observation backend mode status completeness claim
  FsgClaims.decideClaim FsgClaims.satisfied FsgClaims.accepted FsgClaims.proofClaim
  ExtractedClaims.decide
  Aeneas.Std.core.cmp.PartialEq.ne.trait_default Aeneas.Std.core.cmp.PartialEq.ne.default
  ExtractedClaims.Mode.Insts.CoreCmpPartialEqMode.eq
  ExtractedClaims.Status.Insts.CoreCmpPartialEqStatus
  ExtractedClaims.Status.Insts.CoreCmpPartialEqStatus.eq
  ExtractedClaims.Completeness.Insts.CoreCmpPartialEqCompleteness.eq
  ExtractedClaims.Claim.Insts.CoreCmpPartialEqClaim
  ExtractedClaims.Claim.Insts.CoreCmpPartialEqClaim.eq
  Aeneas.Std.read_discriminant
  ExtractedClaims.Mode.read_discriminant ExtractedClaims.Status.read_discriminant
  ExtractedClaims.Completeness.read_discriminant ExtractedClaims.Claim.read_discriminant

/- This equality asserts successful termination and both output fields for every
   input. It does not assume that extraction returns successfully. -/
set_option maxHeartbeats 0 in
theorem decide_correct (o : FsgClaims.Observation) :
    ExtractedClaims.decide (observation o) =
      Aeneas.Std.Result.ok ⟨claim (FsgClaims.decideClaim o), FsgClaims.satisfied o⟩ := by
  rcases o with ⟨b, m, s, c, done, dropped, consistent, prior, narrow⟩
  cases done <;> cases consistent <;> cases prior <;> simp
  cases m <;> simp
  all_goals cases s <;> simp
  cases c <;> simp
  all_goals cases dropped <;> simp
  all_goals cases narrow <;> simp
  all_goals cases b <;> simp

#print axioms decide_correct

end ClaimsCorrespondence
