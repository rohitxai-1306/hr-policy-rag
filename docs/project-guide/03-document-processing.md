# 03. Document processing

## Flow

```mermaid
flowchart LR
    L["data/ and data/noise/"] -->|upload| R[("raw-documents")]
    R -->|".txt as is"| H["hr_policies collection"]
    R -->|parse| C[("cleaned-documents (JSON)")] --> N["hr_policies_noisy_demo collection"]
```

## Upload

- `data/*.txt` goes to the `hr-policies/` folder of the raw container.
- `data/noise/*` goes to the `other-data/` folder of the raw container.
- An upload overwrites a blob with the same name.
- An upload never deletes a blob whose local file you removed.

## Two collections

- `hr_policies` holds only the HR policies, and the app searches this one.
- `hr_policies_noisy_demo` also holds unrelated company files, to test search against noise.
- `hr_policies` is built from `.txt` files only, so a PDF or Word policy put in `hr-policies/` is skipped.

## Parsing

| File type | Library | What is read |
| --- | --- | --- |
| `.txt` | none | The text, as UTF-8 |
| `.pdf` | `pypdf` | The text of every page |
| `.docx` | `python-docx` | Paragraphs only, not tables |
| `.pptx` | `python-pptx` | Slide titles and text boxes, not tables |

- A scanned PDF has no text to read, because there is no OCR.
- Parsed files are saved as JSON with `source`, `policy_category`, `text` and `raw_blob_path`.

## Category label

- Each policy file needs a `Policy Category:` or `Category:` line in its first 5 lines.
- A file without it is labelled `Unknown`, and the app's search never returns it.

## Commands

| Command | What it does |
| --- | --- |
| `python -m src.cli.ingest` | Fills empty collections. |
| `python -m src.cli.ingest --force` | Rebuilds the collections. |
| `python -m src.cli.ingest --hr-only` | Only the HR collection. |
| `python -m src.cli.ingest --noisy-only` | Only the noisy collection. |
| `python -m src.cli.ingest --no-upload` | Skips the upload. |

## Changing or removing a policy

- After you edit a policy, run `python -m src.cli.ingest --force`.
- `--force` writes all chunks again, then deletes the old ones from the collection.
- If you removed a policy, delete its blob first, because the upload never deletes blobs.
- For the noisy collection, also delete its JSON file in `cleaned-documents`.
- Then clear the saved answers in the app's Settings, or old answers can show for up to an hour.
