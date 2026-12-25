//! Test-only versioned line protocol. Not a production Python/Rust interface.
#![forbid(unsafe_code)]
use fsg_claims::*;
use std::io::{self, BufRead};

fn run(line: &str) -> Option<Decision> {
    let v: Vec<u8> = line
        .split_whitespace()
        .map(str::parse)
        .collect::<Result<_, _>>()
        .ok()?;
    if v.len() != 10 || v[0] != 1 || v[5..].iter().any(|x| *x > 1) {
        return None;
    }
    Some(decide(Observation {
        backend: *[
            Backend::OpenJml,
            Backend::FramaC,
            Backend::Prusti,
            Backend::Kani,
            Backend::Esbmc,
            Backend::Other,
        ]
        .get(v[1] as usize)?,
        mode: *[
            Mode::Esc,
            Mode::Parse,
            Mode::Check,
            Mode::Compile,
            Mode::Other,
        ]
        .get(v[2] as usize)?,
        status: *[
            Status::Verified,
            Status::Parsed,
            Status::StaticChecked,
            Status::RustChecked,
            Status::CChecked,
            Status::Compiled,
            Status::Other,
        ]
        .get(v[3] as usize)?,
        completeness: *[
            Completeness::Unknown,
            Completeness::Complete,
            Completeness::Incomplete,
        ]
        .get(v[4] as usize)?,
        tool_completed: v[5] == 1,
        dropped: v[6] == 1,
        consistent: v[7] == 1,
        prior_request_allows: v[8] == 1,
        backend_no_proof: v[9] == 1,
    }))
}
fn main() {
    for line in io::stdin().lock().lines() {
        match line.ok().and_then(|s| run(&s)) {
            Some(d) => println!(
                "{} {}",
                match d.claim {
                    Claim::NoProof => 0,
                    Claim::StaticCheck => 1,
                    Claim::BoundedEvidence => 2,
                    Claim::BoundedCppProof => 3,
                    Claim::DeductiveProof => 4,
                },
                u8::from(d.request_satisfied)
            ),
            None => println!("INVALID_REQUEST"),
        }
    }
}
