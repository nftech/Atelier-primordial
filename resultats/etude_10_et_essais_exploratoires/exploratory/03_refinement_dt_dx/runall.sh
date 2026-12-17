cd /home/claude/dtdx
for job in "$@"; do set -- $job
  [ -f out/$1_$2/info.json ] && continue
  QT_SCALE_FACTOR=2 xvfb-run -a -s "-screen 0 1920x1080x24" python3 cmp.py $1 $2 /home/claude/dtdx/out > log_$1_$2.txt 2>&1
  echo "$1 $2 $(tail -1 log_$1_$2.txt)"
done
