cd /home/claude/openbox
(python3 openbox.py Y015 full 64 1500; python3 openbox.py Y234 full 64 1500) > a.log 2>&1 &
(python3 openbox.py Y015 40 3000; python3 openbox.py Y015 48 3000; python3 openbox.py Y234 48 3000; python3 openbox.py Y263 48 3000; python3 openbox.py Y015 56 3000) > b.log 2>&1 &
wait
