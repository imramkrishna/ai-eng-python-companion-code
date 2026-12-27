source /home/claude/work/c45/git/env.sh
T=1741940000
cd /home/claude/work/c45/git/atlas
x 'pre-commit install'
x 'git add .pre-commit-config.yaml scripts/check_commit_msg.py'
tick; x 'git commit -m "added hooks"'
tick; x 'git commit -m "ci: add pre-commit hooks for lint, secrets and commit messages"'
printf 'import os,sys\ndef chunk(text,size = 500):\n    return [text[i:i+size] for i in range(0,len(text),size)]' > services/atlas_ai/rag/chunk.py
head -c 700000 /dev/urandom > services/atlas_ai/embeddings_cache.bin
printf -- '-----BEGIN OPENSSH PRIVATE KEY-----\nb3BlbnNzaC1rZXktdjEAAAAA\n-----END OPENSSH PRIVATE KEY-----\n' > deploy_key
x 'git add services/atlas_ai/rag/chunk.py services/atlas_ai/embeddings_cache.bin deploy_key'
tick; x 'git commit -m "feat(rag): add chunker"'
x 'git status --short'
x 'git diff services/atlas_ai/rag/chunk.py'
x 'git rm -q --cached services/atlas_ai/embeddings_cache.bin deploy_key'
rm services/atlas_ai/embeddings_cache.bin deploy_key
x 'git add services/atlas_ai/rag/chunk.py'
tick; x 'git commit -m "feat(rag): add chunker"'
x 'git log --oneline -3'
