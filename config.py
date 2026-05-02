import os


ROOT_DIR = os.environ.get(
    "INS_APP_ROOT",
    "/Users/jayanthiboddu/Documents/Sartup Applications/Insurance Application",
)

OUTPUT_DIR = os.environ.get(
    "INS_APP_OUTPUT",
    os.path.join(ROOT_DIR, "outputs"),
)

INDEX_DIR = os.environ.get(
    "INS_APP_INDEX_DIR",
    os.path.join(OUTPUT_DIR, "index"),
)

RECORDS_DIR = os.environ.get(
    "INS_APP_RECORDS_DIR",
    os.path.join(OUTPUT_DIR, "ingestion", "records"),
)

INDEX_PATH = os.path.join(INDEX_DIR, "index.faiss")
META_PATH = os.path.join(INDEX_DIR, "metadata.json")



















