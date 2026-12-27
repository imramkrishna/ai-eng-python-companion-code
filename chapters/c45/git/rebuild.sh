cd /home/claude/work/c45/git; rm -rf atlas
bash part1.sh > out1.txt 2>&1; bash part2.sh > out2.txt 2>&1; bash part3.sh > out3.txt 2>&1
bash part4.sh 2>&1 | sed 's/\r/\n/g; s/\x1b\[K//g' > out4.txt; bash part5.sh > out5.txt 2>&1
cp /home/claude/work/c45/.pre-commit-config.yaml atlas/; mkdir -p atlas/scripts; cp /home/claude/work/c45/check_commit_msg.py atlas/scripts/
bash part6.sh > out6.txt 2>&1
bash part7.sh 2>&1 | sed "s/\r/\n/g; s/\x1b\[K//g" > out7.txt
