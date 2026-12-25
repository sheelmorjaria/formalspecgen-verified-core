//! Pure claim selection over normalized observations. No parsing or IO authority.
#![no_std]
#![forbid(unsafe_code)]

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Backend {
    OpenJml,
    FramaC,
    Prusti,
    Kani,
    Esbmc,
    Other,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Mode {
    Esc,
    Parse,
    Check,
    Compile,
    Other,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Status {
    Verified,
    Parsed,
    StaticChecked,
    RustChecked,
    CChecked,
    Compiled,
    Other,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Completeness {
    Unknown,
    Complete,
    Incomplete,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Claim {
    NoProof,
    StaticCheck,
    BoundedEvidence,
    BoundedCppProof,
    DeductiveProof,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Observation {
    pub backend: Backend,
    pub mode: Mode,
    pub status: Status,
    pub completeness: Completeness,
    /// Already combines exit success and the prior tool-completed observation.
    pub tool_completed: bool,
    /// Already combines retained output markers and the explicit dropped flag.
    pub dropped: bool,
    /// All contradictions have already been collected by the normalizer.
    pub consistent: bool,
    pub prior_request_allows: bool,
    /// True exactly when a supplied backend claim is NO_PROOF.
    pub backend_no_proof: bool,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Decision {
    pub claim: Claim,
    pub request_satisfied: bool,
}

pub fn decide(o: Observation) -> Decision {
    let accepted = o.tool_completed && o.consistent && o.prior_request_allows;
    let claim = if !accepted {
        Claim::NoProof
    } else {
        match o.mode {
            Mode::Esc => {
                if o.status != Status::Verified
                    || o.completeness == Completeness::Incomplete
                    || o.dropped
                    || o.backend_no_proof
                {
                    Claim::NoProof
                } else {
                    match o.backend {
                        Backend::OpenJml | Backend::FramaC | Backend::Prusti => {
                            Claim::DeductiveProof
                        }
                        Backend::Kani => Claim::BoundedEvidence,
                        Backend::Esbmc => Claim::BoundedCppProof,
                        Backend::Other => Claim::NoProof,
                    }
                }
            }
            Mode::Check | Mode::Compile => {
                let common = matches!(
                    o.status,
                    Status::StaticChecked | Status::RustChecked | Status::CChecked
                );
                let specific = match o.mode {
                    Mode::Check => o.status == Status::Verified,
                    _ => o.status == Status::Compiled,
                };
                if common || specific {
                    Claim::StaticCheck
                } else {
                    Claim::NoProof
                }
            }
            _ => Claim::NoProof,
        }
    };
    let parsed =
        accepted && o.mode == Mode::Parse && matches!(o.status, Status::Verified | Status::Parsed);
    Decision {
        claim,
        request_satisfied: claim != Claim::NoProof || parsed,
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn good() -> Observation {
        Observation {
            backend: Backend::OpenJml,
            mode: Mode::Esc,
            status: Status::Verified,
            completeness: Completeness::Unknown,
            tool_completed: true,
            dropped: false,
            consistent: true,
            prior_request_allows: true,
            backend_no_proof: false,
        }
    }
    #[test]
    fn unknown_completeness_preserves_compatibility() {
        assert_eq!(decide(good()).claim, Claim::DeductiveProof);
        assert_eq!(
            decide(Observation {
                completeness: Completeness::Incomplete,
                ..good()
            })
            .claim,
            Claim::NoProof
        );
    }
    #[test]
    fn parse_success_has_no_proof() {
        assert_eq!(
            decide(Observation {
                mode: Mode::Parse,
                ..good()
            }),
            Decision {
                claim: Claim::NoProof,
                request_satisfied: true
            }
        );
    }
    #[test]
    fn negative_evidence_blocks_esc() {
        for o in [
            Observation {
                dropped: true,
                ..good()
            },
            Observation {
                consistent: false,
                ..good()
            },
            Observation {
                backend_no_proof: true,
                ..good()
            },
            Observation {
                prior_request_allows: false,
                ..good()
            },
            Observation {
                tool_completed: false,
                ..good()
            },
        ] {
            assert_eq!(
                decide(o),
                Decision {
                    claim: Claim::NoProof,
                    request_satisfied: false
                }
            );
        }
    }
}
