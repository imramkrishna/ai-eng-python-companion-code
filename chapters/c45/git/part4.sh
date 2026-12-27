source /home/claude/work/c45/git/env.sh
T=1741932000
cd /home/claude/work/c45/git/atlas
x 'git switch -c feat/sse-answers'
printf '"""Stream answers to the browser as server-sent events."""\n\nEVENT = "token"\n' > services/atlas_ai/stream.py
git add services/atlas_ai/stream.py; tick; x 'git commit -q -m "feat(api): stream answers over SSE"'
printf '"""Stream answers to the browser as server-sent events."""\n\nEVENT = "token"\nHEARTBEAT_S = 15\n' > services/atlas_ai/stream.py
tick; x 'git commit -q -am "feat(api): send SSE heartbeats"'
x 'git switch -q main'
export GIT_AUTHOR_NAME="Bikash Thapa" GIT_AUTHOR_EMAIL="bikash@pulselabs.example"
printf '# Atlas\n\nDocument + data assistant for Pulse Labs.\n\nRun `uv run pytest` before pushing.\n' > README.md
tick; x 'git commit -q -am "docs: explain how to run tests"'
unset GIT_AUTHOR_NAME GIT_AUTHOR_EMAIL
x 'git switch -q feat/sse-answers'
x 'git log --oneline --graph --all -5'
tick 60; x 'git rebase main'
x 'git log --oneline --graph --all -5'
# fixup + autosquash
mkdir -p tests; printf 'from services.atlas_ai.stream import EVENT\n\n\ndef test_event_name():\n    assert EVENT == "token"\n' > tests/test_stream.py
git add tests/test_stream.py; tick; x 'git commit -q --fixup=HEAD~1'
x 'git log --oneline -4'
tick 60; x 'GIT_SEQUENCE_EDITOR=true git rebase -i --autosquash main'
x 'git log --oneline -3'
x 'git show --stat --format="%h %s" HEAD~1 | cat'
x 'git switch -q main'
x 'git merge --ff-only feat/sse-answers'
x 'git log --oneline --graph -4'
