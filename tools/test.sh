#!/bin/sh
# Check that moving parts run clear, then run every verification case, two at a time: LUNCOSIM=/path/to/luncosim tools/test.sh. Logs go to .cache/tests.
cd "$(dirname "$0")/.."; mkdir -p .cache/tests
one() { "${LUNCOSIM:-luncosim}" test --scene "sim/scenes/tests/$1.usda" --verification "LunarStarship::$2" > ".cache/tests/$1.log" 2>&1; code=$?
  [ $code = 0 ] && echo "PASS $2" || echo "FAIL $2 (exit $code, .cache/tests/$1.log)"; grep -a -o '\[\(landing\|operations\)\] .*' ".cache/tests/$1.log" | tail -1; return $code; }
bad=0; python3 tools/check_clearance.py || bad=1      # doors, gantry and cargo against the ship
one verify_landing SoftLanding & a=$!; one verify_divert DivertedLanding & b=$!; wait $a || bad=1; wait $b || bad=1
one verify_hard_landing HardLandingIsFound & a=$!; one verify_operations SurfaceOperations & b=$!; wait $a || bad=1; wait $b || bad=1
exit $bad
