import faiss
import numpy as np


def create_faiss_index(embeddings):
    """
    Creates a FAISS index using Cosine Similarity.
    """

    # Convert to float32
    embeddings = np.array(embeddings).astype("float32")

    # Normalize embeddings
    faiss.normalize_L2(embeddings)

    # Embedding dimension
    dimension = embeddings.shape[1]

    # Inner Product Index (used for cosine similarity)
    index = faiss.IndexFlatIP(dimension)

    # Add embeddings
    index.add(embeddings)

    return index