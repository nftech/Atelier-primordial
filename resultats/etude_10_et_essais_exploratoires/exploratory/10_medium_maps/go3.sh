cd /home/claude/openspace
pgrep -f "python3 medium_runs.py$" >/dev/null || nohup python3 medium_runs.py >> medium_A.log 2>&1 &
sleep 1; pgrep -fa "medium_runs|twoch" | cut -c1-60
