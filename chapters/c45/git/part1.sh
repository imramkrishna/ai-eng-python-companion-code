source /home/claude/work/c45/git/env.sh
cd /home/claude/work/c45/git
x 'git init atlas'
cd atlas
mkdir -p services/atlas_ai
printf '# Atlas\n\nDocument + data assistant for Pulse Labs.\n' > README.md
printf 'MODEL = "openai:gpt-5.4-mini"\nCHUNK_SIZE = 800\n' > services/atlas_ai/settings.py
x 'git status --short'
x 'git add README.md services/'
x 'git status --short'
tick; x 'git commit -m "chore: initial project skeleton"'
x 'git cat-file -t HEAD'
x 'git cat-file -p HEAD'
TREE=$(git rev-parse HEAD^{tree})
x "git cat-file -p ${TREE:0:7}"
x 'git cat-file -p HEAD:services'
x 'git cat-file -p HEAD:README.md'
x 'git hash-object README.md'
x 'echo "# Atlas" | git hash-object --stdin'
x 'find .git/objects -type f | sort'
x 'cat .git/HEAD'
x 'cat .git/refs/heads/main'
