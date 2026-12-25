//! Unverified Python ABI adapter. The policy implementation lives in fsg-claims.
use fsg_claims::*;
use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;

#[pyfunction]
#[allow(clippy::too_many_arguments)]
fn decide_v1(
    backend: u8,
    mode: u8,
    status: u8,
    completeness: u8,
    completed: bool,
    dropped: bool,
    consistent: bool,
    prior_allows: bool,
    backend_no_proof: bool,
) -> PyResult<(u8, bool)> {
    let invalid = || PyValueError::new_err("invalid normalized claim discriminator");
    let o = Observation {
        backend: *[
            Backend::OpenJml,
            Backend::FramaC,
            Backend::Prusti,
            Backend::Kani,
            Backend::Esbmc,
            Backend::Other,
        ]
        .get(backend as usize)
        .ok_or_else(invalid)?,
        mode: *[
            Mode::Esc,
            Mode::Parse,
            Mode::Check,
            Mode::Compile,
            Mode::Other,
        ]
        .get(mode as usize)
        .ok_or_else(invalid)?,
        status: *[
            Status::Verified,
            Status::Parsed,
            Status::StaticChecked,
            Status::RustChecked,
            Status::CChecked,
            Status::Compiled,
            Status::Other,
        ]
        .get(status as usize)
        .ok_or_else(invalid)?,
        completeness: *[
            Completeness::Unknown,
            Completeness::Complete,
            Completeness::Incomplete,
        ]
        .get(completeness as usize)
        .ok_or_else(invalid)?,
        tool_completed: completed,
        dropped,
        consistent,
        prior_request_allows: prior_allows,
        backend_no_proof,
    };
    let d = decide(o);
    let claim = match d.claim {
        Claim::NoProof => 0,
        Claim::StaticCheck => 1,
        Claim::BoundedEvidence => 2,
        Claim::BoundedCppProof => 3,
        Claim::DeductiveProof => 4,
    };
    Ok((claim, d.request_satisfied))
}

#[pymodule]
fn fsg_verified_claims(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add("POLICY_SCHEMA", 1)?;
    module.add_function(wrap_pyfunction!(decide_v1, module)?)?;
    Ok(())
}
