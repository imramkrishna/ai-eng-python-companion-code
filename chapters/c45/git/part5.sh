source /home/claude/work/c45/git/env.sh
T=1741936000
cd /home/claude/work/c45/git/atlas
rm -f notes.md
# stash
printf '"""Stream answers to the browser as server-sent events."""\n\nEVENT = "token"\nHEARTBEAT_S = 15\nMAX_TOKENS = 1024\n' > services/atlas_ai/stream.py
echo "draft" > services/atlas_ai/limits.py
x 'git status --short'
tick; x 'git stash push -u -m "wip: token limits"'
x 'git status --short'
x 'git stash list'
x 'git switch -q -c hotfix/top-k'
sed -i 's/TOP_K = 6/TOP_K = 8/' services/atlas_ai/settings.py
tick; x 'git commit -q -am "fix(rag): raise top_k to 8 for long questions"'
x 'git switch -q main && git merge -q --ff-only hotfix/top-k'
x 'git stash pop'
x 'git status --short'
x 'git stash push -q -u -m "wip: token limits"'
x 'git stash show -p --include-untracked stash@{0} | head -12'
x 'git stash drop'
# tags
tick; x 'git tag -a v0.1.0 -m "Atlas 0.1.0: hybrid RAG with SSE answers"'
x 'git tag -l "v*"'
x 'git show v0.1.0 --no-patch'
x 'git describe --tags'
tick; echo "TIMEOUT_S = 30" >> services/atlas_ai/settings.py; git commit -q -am "feat: add request timeout"
x 'git describe --tags'
# reflog recovery
x 'git log --oneline -3'
tick; x 'git reset --hard HEAD~2'
x 'git log --oneline -2'
x 'git reflog -5'
x 'git reset --hard HEAD@{1}'
x 'git log --oneline -3'
x 'git branch -D hotfix/top-k'
x 'git reflog show --format="%h %gd %gs" -3 | cat'
x 'git branch hotfix/top-k 46e87e5'
x 'git branch --list "hotfix/*" -v'
