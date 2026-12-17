# start (or restart) everything that is not running
cd /home/claude/openspace
n=$(pgrep -fc "python3 knockout.py")
if ! pgrep -f runqueue.py >/dev/null && [ ! -f /home/claude/dtdx/clips/dt_dx_Y116_Heleites_thalassula.mp4 ]; then
  (cd /home/claude/dtdx && rm -f /tmp/.X*-lock; nohup python3 runqueue.py >> queue5.log 2>&1 &)
fi
if pgrep -f runqueue.py >/dev/null; then want=1; else want=2; fi
while [ "$n" -lt "$want" ]; do
  if [ "$n" -eq 0 ]; then nohup python3 knockout.py Y015 Y234 Y263 Y212 Y062 Y048 Y140 Y077 Y116 >> koA.log 2>&1 &
  else nohup python3 knockout.py Y116 Y077 Y140 Y048 Y062 Y212 Y263 Y234 Y015 >> koB.log 2>&1 & fi
  n=$((n+1)); sleep 1
done
pgrep -fa "python3 (knockout|cmp)" | cut -c1-70
