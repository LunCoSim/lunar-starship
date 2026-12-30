#!/bin/sh
# Run every verification case, two at a time; the one on the ground also checks that no parts pass through each other: LUNCOSIM=/path/to/luncosim tools/test.sh. Logs go to .cache/tests.
cd "$(dirname "$0")/.."; mkdir -p .cache/tests
one() { scene=$1 case=$2; shift 2; "${LUNCOSIM:-luncosim}" test --scene "sim/scenes/tests/$scene.usda" --verification "LunarStarship::$case" "$@" > ".cache/tests/$scene.log" 2>&1; code=$?
  [ $code = 0 ] && echo "PASS $case" || echo "FAIL $case (exit $code, .cache/tests/$scene.log)"; grep -a -o '\[\(landing\|operations\|nozzle\)\] .*' ".cache/tests/$scene.log" | tail -1; return $code; }
bad=0
one verify_landing SoftLanding & a=$!; one verify_divert DivertedLanding & b=$!; wait $a || bad=1; wait $b || bad=1
one verify_hard_landing HardLandingIsFound & a=$!; one verify_operations SurfaceOperations --check-overlaps --overlap-allow sim/scenes/tests/overlaps_allowed.txt & b=$!; wait $a || bad=1; wait $b || bad=1
one verify_nozzle NozzleMatchesFormula || bad=1
exit $bad
