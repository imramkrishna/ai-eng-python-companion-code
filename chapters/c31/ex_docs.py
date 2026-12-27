from langchain_text_splitters import (
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter,
)

from atlas_lc.loaders import MarkdownDirectoryLoader

docs = MarkdownDirectoryLoader("data/docs").load()
print(len(docs), "documents;", docs[0].metadata)

headers = MarkdownHeaderTextSplitter(
    headers_to_split_on=[("#", "h1"), ("##", "h2")], strip_headers=False
)
chars = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=100)

chunks = []
for doc in docs:
    for section in headers.split_text(doc.page_content):
        section.metadata |= doc.metadata
        chunks.extend(chars.split_documents([section]))

for i, chunk in enumerate(chunks):
    chunk.metadata["chunk_index"] = i
print(len(chunks), "chunks")
sizes = [len(c.page_content) for c in chunks]
print("min/mean/max chars:", min(sizes), sum(sizes) // len(sizes), max(sizes))
c = chunks[30]
print(c.metadata)
print(c.page_content[:160])
