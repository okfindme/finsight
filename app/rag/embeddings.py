from langchain_huggingface import HuggingFaceEmbeddings
import numpy as np 

def get_embedding_model():
    model = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

    return model

if  __name__ == "__main__":
    model = get_embedding_model()
    embedding = model.embed_query("revenue grew 20%")

    print("------->> embedding length <<-------")
    print(len(embedding))
    print("\n\n")

    embeddings = model.embed_documents(["revenue grew 20%", "sales increased in Q4", "the cat sat on the mat"])
    print("---->> cosine similarity <<------")
    cosin_0 = np.dot(embeddings[0],embeddings[1])/(np.linalg.norm(embeddings[0])*np.linalg.norm(embeddings[1]))
    cosin_1 = np.dot(embeddings[0],embeddings[2])/(np.linalg.norm(embeddings[0])*np.linalg.norm(embeddings[2]))
    print(cosin_0)
    print(cosin_1)