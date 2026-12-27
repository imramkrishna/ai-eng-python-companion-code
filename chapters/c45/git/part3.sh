source /home/claude/work/c45/git/env.sh
T=1741927500
cd /home/claude/work/c45/git/atlas
x 'git switch -c feat/hybrid-retrieval'
x 'cat .git/HEAD'
mkdir -p services/atlas_ai/rag
printf '"""Hybrid retrieval: pgvector + full-text, fused with RRF."""\n\nRRF_K = 60\n' > services/atlas_ai/rag/retrieve.py
x 'git add services/atlas_ai/rag/retrieve.py'
tick; x 'git commit -q -m "feat(rag): add hybrid retrieval module"'
x 'git branch -v'
x 'git switch main'
x 'git merge feat/hybrid-retrieval'
x 'git log --oneline --graph'
x 'git branch -d feat/hybrid-retrieval'
# now a conflict: two branches change CHUNK_SIZE
x 'git switch -c exp/chunk-size'
sed -i 's/CHUNK_SIZE = 800/CHUNK_SIZE = 500/' services/atlas_ai/settings.py
tick; x 'git commit -q -am "perf(rag): smaller chunks score higher on eval set"'
x 'git switch main'
sed -i 's/CHUNK_SIZE = 800/CHUNK_SIZE = 1000  # long policy sections/' services/atlas_ai/settings.py
export GIT_AUTHOR_NAME="Bikash Thapa" GIT_AUTHOR_EMAIL="bikash@pulselabs.example"
tick; x 'git commit -q -am "fix(rag): keep policy sections in one chunk"'
unset GIT_AUTHOR_NAME GIT_AUTHOR_EMAIL
x 'git log --oneline --graph --all'
tick; x 'git merge exp/chunk-size'
x 'git status --short'
x 'cat services/atlas_ai/settings.py'
x 'git diff'
printf 'MODEL = "openai:gpt-5.4-mini"\n# 500 won the eval in Chapter 35; policy docs override per-type.\nCHUNK_SIZE = 500\nPOLICY_CHUNK_SIZE = 1000\nTOP_K = 6\n' > services/atlas_ai/settings.py
x 'git add services/atlas_ai/settings.py'
x 'git status --short'
x 'git commit --no-edit'
x 'git log --oneline --graph'
x 'git cat-file -p HEAD | head -4'
