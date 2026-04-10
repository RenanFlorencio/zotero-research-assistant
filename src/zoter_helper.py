import os
import pathlib
from dotenv import load_dotenv
import pymupdf4llm
from pyzotero import Zotero
import json
zotero_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "zotero_files")

def get_lib_from_name(zot, lib_name) -> str:
    collections = zot.collections()
    for collection in collections:
        if collection['data']['name'] == lib_name:
            return collection['data']['key']
    raise ValueError(f"Library with name '{lib_name}' not found.")


def get_pdf_from_item(zot, item) -> bytes:
    if 'attachment' in item['links']:
        attachment = item['links']['attachment']
        if attachment['attachmentType'] == 'application/pdf':
            return zot.file(attachment['href'].split('/')[-1])  # Get the filename from the URL
    raise ValueError(f"No PDF attachment found for item.")


def save_pdfs(items, zot) -> None:
    print("Getting item PDFs...")
    for i, item in enumerate(items):
        title = item['data']['title']
        if title in ["Snapshot", "Preprint PDF"]:
            continue # This is not an article

        file_name = item['data']['title'].strip().lower().replace(' ', '-').replace(' ', '-')[:20]
        if os.path.exists(f'{zotero_dir}/pdfs/{file_name}.pdf'):
            print(f"PDF for {title} already exists. Skipping")
            continue

        try:
            item_pdf = get_pdf_from_item(zot,item)
        except Exception as e:
            print(f"PDF not found for item {i}: {title}. Skipping.")
            continue

        print(f"Saving PDF for {title}...")
        with open(f"{zotero_dir}/pdfs/{file_name}.pdf", "wb") as f:
            f.write(item_pdf)


def get_markdowns(pdfs_path) -> None:
    """
    Converts PDFs to markdowns and saves them in the markdowns folder.
    """

    print("Getting markdowns...")
    for pdf in os.listdir(f"{zotero_dir}/{pdfs_path}"):
        if not pdf.endswith(".pdf"):
            continue

        md_file_name = pdf.replace(".pdf", ".md")
        if os.path.exists(f'{zotero_dir}/markdowns/{md_file_name}'):
            print(f"Markdown for {pdf} already exists. Skipping")
            continue

        print(f"Parsing {pdf} to markdown...")
        md_text = pymupdf4llm.to_markdown(os.path.join(f"{zotero_dir}/{pdfs_path}", pdf))

        pathlib.Path(f"{zotero_dir}/markdowns/{md_file_name}").write_bytes(md_text.encode("utf-8")) # type: ignore


def save_metadata(items) -> None:
    """
    Saves metadata of items in the metadata folder.
    """

    print("Saving metadata...")
    for item in items:
        title = item['data']['title']
        if title in ["Snapshot", "Preprint PDF"]:
            continue # This is not an article

        file_name = item['data']['title'].strip().lower().replace(' ', '-').replace(' ', '-')[:20]
        if os.path.exists(f'{zotero_dir}/metadata/{file_name}.json'):
            print(f"Metadata for {title} already exists. Skipping")
            continue

        creators = [' '.join([creator['firstName'], creator['lastName']]) for creator in item['data']['creators']]
        item['data']['creators'] = creators

        tags = [' '.join([tag['tag']]) for tag in item['data']['tags']]
        item['data']['tags'] = tags

        date = item['data'].get('date', '')
        item['data']['year'] = date[:4] # Keep only the year

        keep = ["title", "creators", "abstractNote", "tags", "year", "shortTitle", "url"]
        remove = [key for key in item['data'].keys() if key not in keep]

        for key in remove:
            item['data'].pop(key, None)

        print(f"Saving metadata for {title}...")
        with open(f"{zotero_dir}/metadata/{file_name}.json", "w") as f:
            json.dump(item['data'], f, indent=4)


def get_items(library_name, limit=5):
    """Gets items from a Zotero library, saves their PDFs, markdowns and metadata.
    Args:
        library_name (str): The name of the Zotero library to get items from.
        limit (int, optional): The maximum number of items to get. Defaults to 5.
    Returns:
        list: A list of items from the Zotero library.
    """

    load_dotenv()  # Load environment variables from .env file
    library_type = "user"
    library_id = os.getenv("ZOTERO_USER_ID")
    zotero_api_key = os.getenv("ZOTERO_KEY")
    zot = Zotero(library_id, library_type, zotero_api_key)
    items = zot.collection_items(get_lib_from_name(zot, library_name), limit=limit)

    save_pdfs(items, zot) # Saves to pdfs folder
    get_markdowns("pdfs") # Saves to markdowns folder
    save_metadata(items) # Saves to metadata folder

    return items
