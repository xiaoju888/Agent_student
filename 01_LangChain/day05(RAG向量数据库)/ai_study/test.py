from langchain_docling.loader import DoclingLoader, ExportType

loader = DoclingLoader(
    file_path="./sample.txt",
    export_type=ExportType.MARKDOWN
)

documents = loader.load()