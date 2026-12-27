cd /home/claude/work/c45/lab/pulse-lab
nohup python3 scripts/etl.py > logs/etl.out 2>&1 &
echo '$ nohup python3 scripts/etl.py > logs/etl.out 2>&1 &'; echo "[1] $!"
sleep 1.5
echo '$ pgrep -af "^python3 scripts/etl"'; pgrep -af "^python3 scripts/etl"
PID=$(pgrep -f "^python3 scripts/etl")
echo "\$ ps -o pid,ppid,stat,etime,%cpu,rss,cmd -p $PID"; ps -o pid,ppid,stat,etime,%cpu,rss,cmd -p $PID
echo "\$ kill $PID"; kill $PID; sleep 0.5
echo '$ cat logs/etl.out'; cat logs/etl.out
python3 -c "import time; time.sleep(60)" & P=$!; sleep 0.3
echo "\$ kill $P"; kill $P; wait $P; S=$?; echo '$ echo $?'; echo $S
python3 -c "import signal,time; signal.signal(signal.SIGTERM, signal.SIG_IGN); time.sleep(60)" & P=$!; sleep 0.3
echo "\$ kill $P"; kill $P; sleep 0.3; echo "\$ ps -o pid,stat,cmd -p $P"; ps -o pid,stat,cmd -p $P
echo "\$ kill -9 $P"; kill -9 $P; wait $P; S=$?; echo '$ echo $?'; echo $S
