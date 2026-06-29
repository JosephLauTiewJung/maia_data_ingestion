# Intern Handover Guide

Welcome to the MAIA data ingestion repo. This project prepares customer and item data from raw Excel/CSV files, maps it into the expected MAIA/ERPNext upload format, and optionally uploads the generated CSVs through backend APIs.

The project is notebook-driven. Most transformation logic lives in Jupyter notebooks, while `main.py` provides an interactive command-line runner around those notebooks.

## Setup And Run The Project

Follow this section when setting up the project on a new machine or running it for the first time.

### 1. Open The Project

Go to the project root:

```bash
cd /path/to/maia_data_ingestion_v2
```

Most commands in this guide assume you are running them from the project root.

### 2. Create A Python Virtual Environment

Use Python 3. The notebooks in this repo were created with Python 3.10, so Python 3.10 or a nearby version is preferred.

```bash
python3 -m venv .venv
source .venv/bin/activate
```

After activation, your terminal prompt should show `.venv`.

### 3. Install Dependencies

```bash
pip install -r requirement.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root:

```bash
touch .env
```

Add the required backend and OpenAI values:

```text
BASE_URL=
SITE_HOST=
USERNAME=
PASSWORD=
ACCESS_TOKEN=
OPENAI_API_KEY=
```

Do not commit `.env`. It may contain real credentials.

### 5. Add Source Files

Place customer or item source files in the `raw/` folder.

Supported input formats are mainly:

- `.xlsx`
- `.csv`

Use small mock files first when testing a new setup.

### 6. Run The Interactive Pipeline

From the project root:

```bash
python3 main.py
```

Then follow the prompts:

1. Choose `1` for customer ingestion or `2` for item ingestion.
2. Pick the source file from the displayed `raw/` file list.
3. For item ingestion, enter the exact company name.
4. Wait for the notebook execution to finish.
5. Review the generated files before uploading.
6. Answer the upload prompt only when you are ready to upload to the backend.

### 7. Review Outputs

Customer ingestion usually writes:

- `output/customer_output.csv`
- `report/report.csv` after upload or error handling

Item ingestion usually writes:

- `output/item_output.csv`
- `output/mapped_item_facets.csv`
- `staging/mapped_item_facets.csv`
- `staging/human_review_log.csv`
- `report/report.csv` after upload or error handling

Review rows marked for human review before uploading production data.

### 8. Optional: Run Notebooks Directly

You can also inspect or run notebooks manually:

```bash
jupyter notebook
```

Important notebooks:

- `notebook/customer_data_preparation.ipynb`
- `notebook/item_data_preparation.ipynb`
- `notebook/facet_mapping.ipynb`

When running notebooks directly, make sure required variables such as file paths and company names are set correctly in the notebook cells.

## What This Repo Does

The ingestion workflow has two main paths:

1. Customer ingestion
   - Reads a raw customer file from `raw/`.
   - Normalizes source columns using the customer schema.
   - Validates customer fields such as email, phone, TIN, address, and payment-related values.
   - Writes the upload-ready file to `output/customer_output.csv`.
   - Can upload the CSV to the backend bulk customer upload API.

2. Item ingestion
   - Reads a raw item file from `raw/`.
   - Normalizes source columns using the item schema.
   - Validates and enriches item data such as UOM, warehouse, item group, price, and stock fields.
   - Runs the facet mapping notebook to classify item groups and extract item facet values.
   - Writes the upload-ready file to `output/item_output.csv`.
   - Can upload the CSV to the backend bulk item upload API.

There is also a facet mapping workflow that uses `config/facet_definition.yaml` and an LLM to classify item groups and extract allowed facet attributes. It writes mapped facet data and review logs for human checking.

## Important Files And Folders

| Path | Purpose |
| --- | --- |
| `main.py` | Interactive runner for customer/item ingestion. Executes notebooks with Papermill and optionally uploads generated CSVs. |
| `helper/api.py` | API helper functions for login, company lookup, warehouse lookup, and generic doctype data fetches. |
| `helper/batch_upload.py` | Handles presigned S3 upload, bulk upload API calls, job polling, and report writing. |
| `notebook/customer_data_preparation.ipynb` | Main customer transformation notebook. |
| `notebook/item_data_preparation.ipynb` | Main item transformation notebook. |
| `notebook/facet_mapping.ipynb` | LLM-assisted item group and facet mapping notebook. |
| `config/customer_source_schema.json` | Target customer fields, source aliases, required fields, defaults, and validation hints. |
| `config/item_source_schema.json` | Target item fields, source aliases, defaults, and validation hints. |
| `config/facet_definition.yaml` | Item group hierarchy and allowed facet definitions. |
| `raw/` | Put source Excel/CSV files here before running ingestion. |
| `staging/` | Intermediate files, mapped facet files, and human review logs. |
| `output/` | Final generated CSVs for upload. |
| `report/report.csv` | Final upload job report or error report. |

## Customer Ingestion Notes

The customer notebook maps source columns into the schema in `config/customer_source_schema.json`.

Typical fields include:

- `customer_code`
- `customer_name`
- `registered_name`
- `tin_no`
- `identification_type`
- `identification_code`
- address fields
- `email_id`
- `contact_phone`
- `customer_group`
- `payment_terms`
- `credit_limit`

Watch for:

- Missing required address fields.o
- Invalid email formats.
- Bad phone number formats.
- Wrong or unmapped customer groups.
- Source files with unexpected column names.

## Item Ingestion Notes

The item notebook maps source columns into the schema in `config/item_source_schema.json`.

Typical fields include:

- `company`
- `item_code`
- `item_name`
- `item_group`
- `stock_uom`
- `valuation_rate`
- `warehouse`
- item pricing/UOM fields
- facet values from the facet mapping workflow

Watch for:

- Item codes being interpreted as numbers instead of strings.
- Missing or invalid UOM values.
- Warehouses that do not exist for the selected company.
- Company names that do not match backend company records.
- Item groups that cannot be confidently classified.

## Facet Mapping Notes

Facet mapping is handled by `notebook/facet_mapping.ipynb`.

The main inputs are:

- `config/facet_definition.yaml`
- item rows prepared by the item workflow

The workflow:

1. Loads the YAML facet definition.
2. Extracts item group hierarchy and allowed attributes.
3. Uses an LLM to classify each item into an item group.
4. Falls back to upper-level item groups if a lowest-level group cannot be found.
5. Extracts allowed attributes for the chosen group.
6. Validates extracted values against the original source row to reduce hallucinations.
7. Adds confidence scores and review flags.
8. Exports mapped facet rows and review logs.

Important review fields:

- `classification_confidence`
- `attribute_confidence`
- `final_confidence`
- `needs_review`
- `mapping_status`
- `validation_errors_json`
- `hallucinated_fields_json`

Rows with low confidence or `needs_review=True` should be manually checked before upload.

## Backend/API Dependency Notes

This repo depends on the MAIA/ERPNext backend for lookup data and bulk uploads. If the backend is unavailable or the `.env` values are wrong, parts of the pipeline may fail even when the source file is valid.

Main backend-dependent behavior:

- Login and token retrieval.
- Company validation before item ingestion.
- Warehouse lookup for item ingestion.
- Doctype lookups such as UOM, customer groups, or other reference data.
- Presigned S3 upload URL generation.
- Bulk customer upload.
- Bulk item upload.
- Upload job status polling.
- Final upload report retrieval.

When debugging backend/API issues:

1. Confirm `.env` values are correct.
2. Confirm the backend is running and reachable.
3. Confirm the `SITE_HOST` matches the backend site.
4. Check whether login succeeds.
5. Check whether the company, warehouse, UOM, or doctype record exists in the backend.
6. Check `report/report.csv` after upload attempts.
7. Read the terminal output for HTTP status codes and response bodies.

Do not hardcode credentials or tokens in source files. Use `.env` instead.

## How To Update Facet Definition

Facet definitions live in:

```text
config/facet_definition.yaml
```

This file controls the item group hierarchy and which facet attributes are allowed for each item group.

Important reminder: the owners for this definition are Fariha and Wansin. Before changing `config/facet_definition.yaml`, follow up with Fariha and Wansin to confirm the business meaning, naming, hierarchy, and allowed facet values.

Typical fields in the YAML:

- `item_group`
  - The display name of the item group.
- `level`
  - The hierarchy depth. Higher numbers are more specific groups.
- `section`
  - UI or business grouping for related facets.
- `attributes`
  - Facet fields allowed for that item group.
- `item_facet`
  - Human-readable facet label.
- `facet_description`
  - Description used to guide mapping.
- `data_type`
  - Expected value type, such as `Text`, `Boolean`, `Enum`, or `URL`.
- `values`
  - Allowed values for enum fields.
- `default_value`
  - Optional fallback value.
- `doctypes`
  - Backend document types where the facet may apply.

Safe update process:

1. Confirm the requested change with Fariha and Wansin.
2. Make a small, focused YAML change.
3. Preserve indentation carefully. YAML is indentation-sensitive.
4. Keep `item_group` names consistent with expected backend item groups.
5. If adding an enum facet, define the allowed `values`.
6. If changing an existing facet key, check whether outputs or notebooks depend on the old key.
7. Run item ingestion on a small test file.
8. Review `staging/mapped_item_facets.csv` and `staging/human_review_log.csv`.
9. Check rows marked `needs_review=True`.

Be careful with broad item groups. If the hierarchy is too vague, the LLM may classify items inconsistently. If the hierarchy is too narrow, many rows may fall into human review.

## How To Add Or Update A Schema Field

Schema files define the target fields and source column aliases used during data preparation.

Customer schema:

```text
config/customer_source_schema.json
```

Item schema:

```text
config/item_source_schema.json
```

Common reasons to update a schema:

- A new source column needs to be mapped.
- A target output field needs to be added.
- A source vendor uses a different column name.
- A field needs a default value.
- A field should become required or optional.
- Validation rules need to change.

Safe update process:

1. Identify whether the change is for customer data or item data.
2. Open the matching schema file in `config/`.
3. Add or update the field under `properties`.
4. Add useful `source_aliases` for possible source column names.
5. Add or update `description`, `title`, `type`, `default`, or `enum` as needed.
6. If the field is required, add it to the schema's `required` list.
7. Check the matching notebook for logic that may need to reference the field:
   - `notebook/customer_data_preparation.ipynb`
   - `notebook/item_data_preparation.ipynb`
8. Run the pipeline with a small test file.
9. Review the generated CSV in `output/`.
10. Check review logs in `staging/`.

When adding a schema field, do not assume the schema change alone is enough. Some fields may also need notebook logic for cleaning, validation, formatting, defaults, backend lookup, or output column ordering.

Example schema field shape:

```json
{
  "new_field_name": {
    "description": "Short explanation of what this field means.",
    "source_aliases": ["Source Column Name", "Alternative Source Name"],
    "title": "New Field Name",
    "type": ["string", "null"],
    "default": null
  }
}
```

## Upload Flow

Uploads are handled by `helper/batch_upload.py`.

The upload sequence is:

1. Login and get an access token.
2. Request a presigned upload URL.
3. Upload the generated CSV to S3.
4. Call the matching bulk upload API.
5. Poll the backend job status.
6. Write the final report to `report/report.csv`.

Customer upload uses:

- `output/customer_output.csv`
- customer bulk upload endpoint

Item upload uses:

- `output/item_output.csv`
- item bulk upload endpoint

If upload fails, check `report/report.csv` first, then the terminal output.

## Common Troubleshooting

### Missing environment variable

Error example:

```text
RuntimeError: Missing required environment variable: BASE_URL
```

Fix:

- Check `.env`.
- Make sure the variable is present and not empty.

### Company does not exist

The item flow checks the company against backend data before running the notebook.

Fix:

- Confirm the exact company name in ERPNext/MAIA.
- Watch for spelling and whitespace differences.

### Notebook execution fails

Fix:

- Open the executed notebook, such as `notebook/item_data_preparation_executed.ipynb`.
- Search for the failed cell.
- Check whether the input file has unexpected columns or missing required values.

### Bad CSV output

Fix:

- Compare the source file in `raw/` against the schema in `config/`.
- Check review logs in `staging/`.
- Confirm that IDs, item codes, and postal codes are preserved as strings.

### LLM mapping is unreliable

Fix:

- Review `staging/human_review_log.csv`.
- Check `config/facet_definition.yaml` for missing or overly broad item groups.
- Confirm the source row contains enough product description data.

## Safe Working Practices

- Do not commit `.env` or real credentials.
- Do not overwrite raw source files unless asked.
- Keep a copy of the original source file in `raw/`.
- Review `output/` and `staging/` files before upload.
- Treat executed notebooks as generated artifacts unless the team wants to preserve their outputs.
- When changing schemas, update the matching notebook logic if needed.
- When changing API payloads, verify the expected backend contract first.


## Quick Mental Model

Think of the project as four layers:

1. Raw data comes in through `raw/`.
2. Notebooks normalize and validate the data.
3. Output CSVs are written to `output/`, with review artifacts in `staging/`.
4. Helper scripts upload the CSVs and write final reports.

When something breaks, first identify which layer failed. That usually points to the right file quickly.
