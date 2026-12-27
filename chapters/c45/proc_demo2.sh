cd /home/claude/work/c45/lab/pulse-lab
python3 scripts/sleeper.py & P=$!; sleep 0.3
echo "\$ python3 scripts/sleeper.py &"; echo "[1] $P"
echo "\$ kill $P"; kill $P; wait $P; S=$?; echo '$ echo $?'; echo $S
python3 scripts/stubborn.py & P=$!; sleep 0.3
echo "\$ python3 scripts/stubborn.py &"; echo "[1] $P"
echo "\$ kill $P"; kill $P; sleep 0.5; echo "\$ ps -o pid,stat,etime,cmd -p $P"; ps -o pid,stat,etime,cmd -p $P
echo "\$ kill -9 $P"; kill -9 $P; wait $P 2>/dev/null; S=$?; echo '$ echo $?'; echo $S
