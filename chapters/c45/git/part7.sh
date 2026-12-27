source /home/claude/work/c45/git/env.sh
T=1741944000
cd /home/claude/work/c45/git
rm -rf origin.git bikash
git init -q --bare origin.git
cd atlas
x 'git remote add origin ../origin.git'
x 'git push -u origin main --tags'
x 'git switch -c feat/reranker'
printf '"""Cross-encoder reranking stage for retrieved chunks."""\n\nRERANK_TOP_N = 4\n' > services/atlas_ai/rag/rerank.py
git add services/atlas_ai/rag/rerank.py; tick; git commit -q -m "feat(rag): add reranker stage" >/dev/null 2>&1
x 'git push -u origin feat/reranker'
cd ..; git clone -q origin.git bikash; cd bikash
export GIT_AUTHOR_NAME="Bikash Thapa" GIT_AUTHOR_EMAIL="bikash@pulselabs.example"
git switch -q feat/reranker; sed -i 's/RERANK_TOP_N = 4/RERANK_TOP_N = 5/' services/atlas_ai/rag/rerank.py
tick; git commit -q -am "fix(rag): rerank top five"; git push -q origin feat/reranker 2>&1
unset GIT_AUTHOR_NAME GIT_AUTHOR_EMAIL
cd ../atlas
printf 'from services.atlas_ai.rag.rerank import RERANK_TOP_N\n\n\ndef test_top_n_positive():\n    assert RERANK_TOP_N > 0\n' > tests/test_rerank.py
git add tests/test_rerank.py; tick; git commit -q -m "test(rag): cover reranker settings" > /dev/null 2>&1
x 'git push'
tick; x 'git pull --rebase'
x 'git log --oneline --graph -4'
x 'git push'
# squash own two commits into one before review: rewrite history
printf '    assert RERANK_TOP_N <= 10\n' >> tests/test_rerank.py
tick; x 'git commit -q -a --amend --no-edit > /dev/null 2>&1'
x 'git log --oneline -3'
x 'git push --force-with-lease'
# teammate pushes again; Asha rewrites without fetching
cd ../bikash; git fetch -q; git reset -q --hard origin/feat/reranker
export GIT_AUTHOR_NAME="Bikash Thapa" GIT_AUTHOR_EMAIL="bikash@pulselabs.example"
echo "# Tuned on the Chapter 35 eval set." >> services/atlas_ai/rag/rerank.py
tick; git commit -q -am "docs(rag): note where top-n came from"; git push -q origin feat/reranker 2>&1
unset GIT_AUTHOR_NAME GIT_AUTHOR_EMAIL
cd ../atlas
tick; git commit -q --amend -m "test(rag): cover reranker top-n bounds" > /dev/null 2>&1
x 'git push --force-with-lease'
x 'git push --force'
x 'git log --oneline -3 origin/feat/reranker'
