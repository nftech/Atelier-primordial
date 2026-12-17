cd /home/claude/dtdx
while kill -0 549 2>/dev/null; do sleep 10; done
sh runall.sh "Y015 ref" "Y173 ref" "Y173 half"
