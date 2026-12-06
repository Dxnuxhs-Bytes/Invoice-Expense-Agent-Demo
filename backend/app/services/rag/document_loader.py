from pathlib import Path

from docx import Document as DocxDocument
from langchain_core.documents import Document
from pypdf import PdfReader

from app.core.config import settings


SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}


def load_policy_documents(
    directory: str | Path | None = None,
) -> list[Document]:
    """
    Load policy documents from the configured policy directory.

    PDF files produce one LangChain Document per page.
    DOCX, TXT and Markdown files produce one Document per file.
    """

    policy_directory = Path(
        directory or settings.POLICY_DIRECTORY
    )

    if not policy_directory.exists():
        raise FileNotFoundError(
            f"Policy directory does not exist: {policy_directory}"
        )

    if not policy_directory.is_dir():
        raise NotADirectoryError(
            f"Policy path is not a directory: {policy_directory}"
        )

    documents: list[Document] = []

    for file_path in sorted(policy_directory.rglob("*")):
        if not file_path.is_file():
            continue

        extension = file_path.suffix.lower()

        if extension not in SUPPORTED_EXTENSIONS:
            continue

        relative_source = file_path.relative_to(
            policy_directory
        ).as_posix()

        try:
            if extension == ".pdf":
                reader = PdfReader(str(file_path))

                for page_number, page in enumerate(
                    reader.pages, start=1
                ):
                    page_text = page.extract_text() or ""

                    if page_text.strip():
                        documents.append(
                            Document(
                                page_content=page_text,
                                metadata={
                                    "source": relative_source,
                                    "file_name": file_path.name,
                                    "file_type": extension,
                                    "page": page_number,
                                },
                            )
                        )

            elif extension == ".docx":
                docx_file = DocxDocument(str(file_path))

                text = "\n".join(
                    paragraph.text
                    for paragraph in docx_file.paragraphs
                    if paragraph.text.strip()
                )

                if text.strip():
                    documents.append(
                        Document(
                            page_content=text,
                            metadata={
                                "source": relative_source,
                                "file_name": file_path.name,
                                "file_type": extension,
                            },
                        )
                    )

            else:
                text = file_path.read_text(
                    encoding="utf-8-sig"
                )

                if text.strip():
                    documents.append(
                        Document(
                            page_content=text,
                            metadata={
                                "source": relative_source,
                                "file_name": file_path.name,
                                "file_type": extension,
                            },
                        )
                    )

        except Exception as exc:
            raise RuntimeError(
                f"Failed to load policy file "
                f"'{relative_source}': {exc}"
            ) from exc

    return documents
