from src import zoter_helper
from src import db_helper  

if __name__ == "__main__":
    library_name = "Optimization"
    items = zoter_helper.get_items(library_name, limit=5)
    vectorstore = db_helper.build_vectorstore("./zoterochroma_db")

    query = "What are the datasets cited in StepFun-Prover Preview: Let's Think and Verify Step by Step?"
    results = vectorstore.similarity_search(
        query, 
        k=1,
        filter={"title": "StepFun-Prover Preview: Let's Think and Verify Step by Step"}
    )
    print(results)
    print("Vectorstore built successfully.")