cd /home/claude/openspace
for p in 0 1; do pgrep -f "python3 twoch.py $p 2" >/dev/null || nohup python3 twoch.py $p 2 >> twoch_$p.log 2>&1 & done
sleep 1; pgrep -fa "python3 twoch" | cut -c1-60
