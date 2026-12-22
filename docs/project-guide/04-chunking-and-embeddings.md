# 04. Chunking and embeddings

## Why chunk

- A whole policy is too long to search well, so it is cut into small pieces.
- Small pieces let the search find the exact rule.

## How it is cut

- The project uses LangChain's `RecursiveCharacterTextSplitter`.
- A chunk is at most 500 characters.
- Neighbouring chunks can repeat up to 60 characters, so a sentence on the edge is not lost.
- The splitter tries paragraph breaks first, then line breaks, then spaces.
- Every chunk keeps its `source`, `policy_category` and `blob_path`.
- The 10 sample HR policies make 69 chunks.

## Embeddings

- An embedding is a list of numbers that describes what a text means.
- Texts with similar meaning get similar numbers.
- The model is the Azure OpenAI deployment `text-embedding-3-small`.
- Each embedding has 1,536 numbers.
- The same model embeds the chunks, the search question and the cache lookup.

## Changing the settings

| Setting in `settings.yaml` | Value |
| --- | --- |
| `chunking.chunk_size` | 500 |
| `chunking.chunk_overlap` | 60 |
| `azure_openai.embedding_deployment` | `text-embedding-3-small` |
| `azure_openai.embedding_dimensions` | 1536 |

- The overlap must be smaller than the chunk size.
- After changing any of these, delete the Qdrant collections and ingest again.
