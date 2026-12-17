cd /home/claude/openbox
while pgrep -f "for c in Y234 Y263 Y048 Y015" >/dev/null; do sleep 20; done
python3 openbox.py Y015 48 3000 0 0 0.0071
for c in Y234 Y263 Y048; do python3 openbox.py $c 48 3000; done
