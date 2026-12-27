"""Vector search through the Django ORM with pgvector.django."""

import django
from django.conf import settings

settings.configure(
    DATABASES={
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": "c29",
            "USER": "postgres",
            "PASSWORD": "postgres",
            "HOST": "localhost",
        }
    },
)
django.setup()

from django.db import models  # noqa: E402  (models need configured settings)
from pgvector.django import CosineDistance, HnswIndex, VectorField  # noqa: E402

from services.atlas_ai.rag.embeddings import HashingEmbeddings  # noqa: E402


class Chunk(models.Model):
    document_id = models.BigIntegerField()
    owner_id = models.BigIntegerField()
    chunk_index = models.IntegerField()
    content = models.TextField()
    metadata = models.JSONField(default=dict)
    embedding = VectorField(dimensions=1536)

    class Meta:
        app_label = "documents"
        db_table = "chunks"
        managed = False  # the AI service owns this table's DDL
        indexes = [
            HnswIndex(
                name="chunks_embedding_hnsw",
                fields=["embedding"],
                m=16,
                ef_construction=64,
                opclasses=["vector_cosine_ops"],
            )
        ]


query_vec = HashingEmbeddings().embed_query("Who approves a production backfill?")
hits = (
    Chunk.objects.filter(owner_id=1)
    .annotate(distance=CosineDistance("embedding", query_vec))
    .order_by("distance")[:3]
)
for chunk in hits:
    print(f"{chunk.distance:.3f}  {chunk.metadata['source']}")
