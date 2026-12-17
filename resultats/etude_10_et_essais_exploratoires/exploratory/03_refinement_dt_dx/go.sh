cd /home/claude/dtdx
sh runall.sh "Y015 ref" "Y173 ref" "Y015 half" "Y173 half" > a.log 2>&1 &
sh runall.sh "Y015 fine" "Y173 fine" > b.log 2>&1 &
wait
