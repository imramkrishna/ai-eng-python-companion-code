export GIT_CONFIG_GLOBAL=/home/claude/work/c45/git/gitconfig GIT_CONFIG_NOSYSTEM=1
export GIT_PAGER=cat PAGER=cat TZ=Asia/Kathmandu
x() { echo "\$ $*"; eval "$*" 2>&1; }
# fixed, advancing timestamps so the history looks like a real week of work
T=1741924800  # 2025-03-14 10:00 +0545
tick() { T=$((T + ${1:-900})); export GIT_AUTHOR_DATE="@$T +0545" GIT_COMMITTER_DATE="@$T +0545"; }
