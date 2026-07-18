from sentence_transformers import SentenceTransformer

# Load the pre-trained model
model = SentenceTransformer("all-MiniLM-L6-v2")


def generate_embedding(text):
    """
    Converts text into a semantic embedding vector.

    Args:
        text (str): Resume text.

    Returns:
        numpy.ndarray: 384-dimensional embedding vector.
    """
    embedding = model.encode(text)

    return embedding