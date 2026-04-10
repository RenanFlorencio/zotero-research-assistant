import os
import json
from langchain_text_splitters import MarkdownTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain.tools import tool
zotero_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "zotero_files")

def create_chunks(splitter, markdown_dir=f"{zotero_dir}/markdowns") -> list:
    all_chunks = []
    for article in os.listdir(markdown_dir):
        article = article.replace(".md", "")

        with open(f"{markdown_dir}/{article}.md", "r", encoding="utf-8") as f:
            md_text = f.read()

        chunks = splitter.create_documents([md_text])
        print(f"Created {len(chunks)} chunks for {article}." )

        metadata = f"{zotero_dir}/metadata/{article}.json"
        with open(metadata, "r", encoding="utf-8") as f:
            metadata_json = json.load(f)

        for ch in chunks:
            ch.metadata = metadata_json.copy()

        all_chunks.extend(chunks)

    return all_chunks


def build_vectorstore(directory="./zoterochroma_db", chunk_size=2000, chunk_overlap=300, embedding_model="all-MiniLM-L6-v2") -> Chroma:
    if os.path.exists(directory):
        print("Loading existing vectorstore...")
        vectorstore = Chroma(collection_name="optimization-articles", persist_directory=directory)
        return vectorstore
    
    splitter = MarkdownTextSplitter(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    chunks = create_chunks(splitter)

    embedding = HuggingFaceEmbeddings(model_name=embedding_model)

    vectorstore = Chroma.from_documents(
        chunks, embedding, collection_name="optimization-articles",
        persist_directory=directory
    )

    return vectorstore

def create_database_tool(custom_vectorstore):

    @tool
    def query_database(query: str, title_filter: str | None = None, year_filter: str | None = None, k: int = 5) -> list:
        """
        Searches the user's private Zotero database for academic papers.
        Args:
            query (str): The search query, which can include keywords, phrases, or questions related to the user's research interests or specific information they are looking for.
            title_filter (str, optional): A string to filter results by article title. Defaults to None.
            year_filter (str, optional): A string to filter results by publication year. Defaults to None.
            k (int, optional): The number of relevant documents to return. Defaults to 5.
        Returns:
            list: A list of documents relevant to the query, with metadata and content.
        """
        filters = {}
        if title_filter:
            filters["title"] = title_filter
        if year_filter:
            filters["year"] = year_filter

        # It uses the custom_vectorstore passed into the factory function
        results = custom_vectorstore.similarity_search(query, k=k, filter=filters)
        return results

    return query_database