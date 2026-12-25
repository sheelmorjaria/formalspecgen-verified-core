import Lake
open Lake DSL

package ClaimsExtraction

require FsgClaims from "../lean"
require aeneas from "../../tools/aeneas/backends/lean"

lean_lib Generated
@[default_target] lean_lib Correctness
