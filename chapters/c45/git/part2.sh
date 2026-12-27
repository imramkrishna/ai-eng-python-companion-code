source /home/claude/work/c45/git/env.sh
T=1741925700
cd /home/claude/work/c45/git/atlas
mkdir -p data/raw models .venv/bin services/atlas_ai/__pycache__
echo 'k' > .venv/bin/python; echo x > services/atlas_ai/__pycache__/settings.cpython-313.pyc
echo 'OPENAI_API_KEY=sk-test-not-real' > .env
head -c 2000 /dev/urandom > models/reranker.onnx; echo 'a,b' > data/raw/air_kathmandu_2025.csv
echo "# Day-to-day notes" > notes.md
x 'git status --short'
cat > .gitignore <<'GI'
# --- Python ---
__pycache__/
*.py[cod]
.venv/
.pytest_cache/
.ruff_cache/
.mypy_cache/
*.egg-info/
dist/
build/
.ipynb_checkpoints/

# --- Secrets: never commit; ship .env.example instead ---
.env
.env.*
!.env.example

# --- Data and models: large, regenerable, or private ---
data/raw/
data/interim/
*.parquet
models/*
!models/README.md
mlruns/
wandb/

# --- Editors and OS ---
.vscode/
.idea/
.DS_Store
GI
printf 'OPENAI_API_KEY=\nDATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/atlas\n' > .env.example
x 'git status --short'
x 'git check-ignore -v .env models/reranker.onnx services/atlas_ai/__pycache__/settings.cpython-313.pyc'
x 'git check-ignore -v .env.example || echo "not ignored"'
x 'git add .gitignore .env.example'
tick; x 'git commit -q -m "chore: add gitignore for python, secrets and data"'
# staging demo
printf 'MODEL = "openai:gpt-5.4-mini"\nCHUNK_SIZE = 800\nTOP_K = 6\n' > services/atlas_ai/settings.py
x 'git add services/atlas_ai/settings.py'
printf 'MODEL = "openai:gpt-5.4-mini"\nCHUNK_SIZE = 800\nTOP_K = 6\nDEBUG = True\n' > services/atlas_ai/settings.py
x 'git status --short'
x 'git diff --staged'
x 'git diff'
x 'git restore services/atlas_ai/settings.py'
x 'git status --short'
tick; x 'git commit -m "feat(rag): retrieve six chunks per query"'
x 'git log --oneline'
