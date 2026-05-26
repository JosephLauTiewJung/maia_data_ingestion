# Implementation Plan: YAML-Driven LLM Mapping for Item Facets

## 1. Goal

Build a notebook-based Python pipeline that maps product data from an Excel file to item facets defined in a YAML file.

The workflow should:

1. Load the YAML facet definition.
2. Load the Excel product data.
3. Convert each Excel row into JSON.
4. Send the row and relevant YAML facet definitions to the LLM.
5. Map the item group.
6. Map the attributes for that item group.
7. Return the mapped result.
8. Validate the result.
9. Add confidence score and review flag.
10. Export the mapped result to Excel.

---

## 2. Updated Workflow

```text
1. Load YAML
2. Load Excel
3. Convert each row to JSON
4. Send row + relevant YAML facets to LLM
   4.1 Map item group
       - Try to map to the lowest-level item group first
       - If lowest-level mapping is null, activate Plan B:
         map to the nearest upper-level item group
       - Keep moving up the hierarchy until a valid group is found
       - If still null at the highest level, log for human review
   4.2 Map attributes
       - Use only attributes allowed for the selected item group
5. Return result
6. Validate result
   6.1 Exact search validation
       - Search extracted text values in the original Excel row
       - If the extracted value is not found, set confidence = 0
       - This means the LLM likely hallucinated the value
7. Add confidence score + review flag
8. Export mapped Excel
```

---

## 3. Input Files

### 3.1 Facet Definition YAML

File:

```text
faber-facet-def.yaml
```

This file defines:

* item groups
* item group hierarchy levels
* sections
* allowed attributes
* attribute data types
* attribute descriptions

Example structure:

```yaml
products:
  item_group: Products
  level: 0
  Stationery:
    item_group: Stationery
    level: 1
    Pen:
      item_group: Pen
      level: 2
      attributes:
        product_type:
          data_type: Text
          description: Type of product
```

---

### 3.2 Excel Sample Data

File:

```text
faber-material-list.xlsx
```

Expected columns:

```text
Material
Material Description
Field of Competence
Product line 1
Product line 2
Delivery unit
Tax Classification
```

---

## 4. Output File

Generate a mapped Excel file:

```text
mapped_item_facets.xlsx
```

Each output row should contain:

```text
item_code
item_name
original_material_description
original_row_json
classified_item_group
classified_item_group_level
classification_confidence
classification_reason
classification_needs_review
mapped_attributes_json
attribute_confidence
attribute_reason
attribute_needs_review
validation_errors_json
hallucinated_fields_json
needs_review
mapping_status
```

---

## 5. Recommended Notebook Structure

Implement this as a single Jupyter notebook instead of a complete Python project.

Notebook file:

```text
facet_mapping_implementation.ipynb
```

Keep the input and output files next to the notebook or use simple relative paths:

```text
facet_mapping_implementation.ipynb
faber-facet-def.yaml
faber-material-list.xlsx
mapped_item_facets.xlsx
```

Recommended notebook sections:

```text
1. Setup and dependencies
2. Configuration
3. Load YAML facet definition
4. Load Excel data
5. Prompt templates
6. LLM JSON client
7. Item group hierarchy helpers
8. Stage 1: lowest-level item group classification
9. Stage 1 validation
10. Stage 2: attribute extraction
11. Attribute validation
12. Exact search hallucination check
13. Confidence and review logic
14. Main notebook pipeline
15. Export mapped Excel
16. Smoke tests / sample row checks
```

The notebook should define small functions in code cells. Do not create a `src/`
package, test folder, README, or full project scaffold unless this notebook is
later promoted into a reusable package.

---

# 6. Core Pipeline

## Step 1: Load YAML Facet Definition

In notebook section `3. Load YAML facet definition`, define helper functions for:

Responsibilities:

* Read the YAML file.
* Parse all item groups.
* Preserve hierarchy level.
* Detect lowest-level item groups.
* Parse attributes for each item group.
* Return clean Python dictionaries.

Expected functions:

```python
def load_facet_yaml(path: str) -> dict:
    pass


def extract_item_groups(facet_def: dict) -> list[dict]:
    """
    Return item groups with hierarchy metadata.

    Example:
    [
        {"item_group": "Products", "level": 0, "path": "Products"},
        {"item_group": "Stationery", "level": 1, "path": "Products > Stationery"},
        {"item_group": "Pen", "level": 2, "path": "Products > Stationery > Pen"}
    ]
    """
    pass


def extract_lowest_level_item_groups(facet_def: dict) -> list[dict]:
    """
    Return only item groups that do not have child item groups.
    These are the preferred target groups for Stage 1 classification.
    """
    pass


def get_parent_item_group(
    item_groups: list[dict],
    item_group: str
) -> dict | None:
    pass


def get_attributes_for_item_group(facet_def: dict, item_group: str) -> dict:
    pass
```

---

## Step 2: Load Excel Data

In notebook section `4. Load Excel data`, define helper functions for:

Responsibilities:

* Read Excel using pandas.
* Normalize column names.
* Convert rows to JSON/dictionaries.
* Keep the full original row for validation.

Expected function:

```python
def load_excel_rows(path: str) -> list[dict]:
    pass
```

Each row should become:

```json
{
  "Material": "100-025-671",
  "Material Description": "Ball pen 1444 0.5 pastel blue 100x bulk",
  "Field of Competence": "Writing",
  "Product line 1": "Pens",
  "Product line 2": "Ball pens",
  "Delivery unit": 100,
  "Tax Classification": "..."
}
```

---

# 7. Stage 1: Lowest-Level Item Group Classification

## 7.1 Purpose

Classify each Excel row into the most specific item group available in the YAML.

The preferred behavior is:

```text
Map to the lowest-level item group first.
```

Example:

```text
Products > Stationery > Pen
```

The LLM should choose `Pen`, not just `Stationery`.

---

## 7.2 Lowest-Level First Rule

The classifier should first receive only the lowest-level item groups.

Example allowed target groups:

```json
[
  {
    "item_group": "Pen",
    "level": 2,
    "path": "Products > Stationery > Pen"
  },
  {
    "item_group": "Eraser",
    "level": 2,
    "path": "Products > Stationery > Eraser"
  },
  {
    "item_group": "Marker",
    "level": 2,
    "path": "Products > Stationery > Marker"
  }
]
```

The LLM must either:

1. Pick one valid lowest-level item group, or
2. Return `null` if no group is suitable.

---

## 7.3 Null Handling

If the LLM returns:

```json
{
  "item_group": null
}
```

Then mark the row as:

```json
{
  "needs_review": true,
  "mapping_status": "needs_human_item_group_review"
}
```

This means a human should check the correct item group.

---

## 7.4 Plan B: Upper-Level Fallback

If lowest-level classification returns `null`, immediately activate Plan B for
that row.

Plan B:

```text
Try to map the product to the nearest upper-level item group.
```

Example:

```text
If cannot map to Pen / Eraser / Marker,
then try to map to Stationery.
```

Fallback rule:

1. First try the lowest-level item groups.
2. If the result is `null`, try the direct parent level.
3. If still `null`, continue moving up the hierarchy.
4. Stop when a valid item group is found.
5. If the highest available level is reached and the result is still `null`,
   log the row for human review.

This reduces manual review while still preventing unsupported guesses.

---

## 7.5 Stage 1 Prompt

Define this in notebook section `5. Prompt templates`:

```python
ITEM_GROUP_CLASSIFICATION_PROMPT = """
You are a product classification assistant.

Task:
Classify the product into the most specific item group.

Rules:
1. Choose only from the allowed item groups.
2. Prefer the lowest-level item group.
3. Do not create a new item group.
4. Use Material Description, Product line 1, Product line 2, and Field of Competence.
5. If no item group is suitable, return item_group as null.
6. Do not guess.
7. Return JSON only.
8. Do not include markdown.

Allowed item groups:
{item_groups}

Product row:
{product_row}

Return JSON in this format:
{
  "item_code": "",
  "item_group": null,
  "item_group_path": null,
  "item_group_level": null,
  "confidence": 0.0,
  "needs_review": false,
  "reason": ""
}
"""
```

---

## 7.6 Upper-Level Fallback Prompt

Use this for every row where lowest-level classification returned `null`.

```python
UPPER_LEVEL_CLASSIFICATION_PROMPT = """
You are a product classification assistant.

Task:
The product could not be mapped to a lowest-level item group.
Map it to the closest valid upper-level item group.

Rules:
1. Choose only from the allowed upper-level item groups.
2. Do not create a new item group.
3. Use Material Description, Product line 1, Product line 2, and Field of Competence.
4. If no group is suitable, return item_group as null.
5. Return JSON only.
6. Do not include markdown.

Allowed upper-level item groups for the current fallback level:
{upper_level_item_groups}

Product row:
{product_row}

Return JSON in this format:
{
  "item_code": "",
  "item_group": null,
  "item_group_path": null,
  "item_group_level": null,
  "confidence": 0.0,
  "needs_review": true,
  "reason": ""
}
"""
```

---

## 7.7 Stage 1 Output Example

```json
{
  "item_code": "100-025-671",
  "item_group": "Pen",
  "item_group_path": "Products > Stationery > Pen",
  "item_group_level": 2,
  "confidence": 0.95,
  "needs_review": false,
  "reason": "The description contains 'Ball pen', which belongs to the Pen item group."
}
```

---

## 7.8 Stage 1 Validator

Define this in notebook section `9. Stage 1 validation`:

Validation rules:

1. `item_group` can be a valid YAML item group or `null`.
2. If `item_group` is not `null`, it must exist in the YAML item groups.
3. `item_group_level` must match the YAML level.
4. `item_group_path` must match the YAML path.
5. `confidence` must be between `0` and `1`.
6. `needs_review` must be boolean.
7. If `item_group` is invalid, set `mapping_status = "failed_classification"`.
8. If `item_group` is `null`, set `mapping_status = "needs_human_item_group_review"`.

Expected function:

```python
def validate_item_group_classification(
    result: dict,
    allowed_item_groups: list[dict]
) -> dict:
    pass
```

---

# 8. Stage 2: Attribute Extraction

## 8.1 Purpose

After the item group is known, extract only the attributes allowed for that item group.

If item group is:

```text
Pen
```

Then only use the attributes related to `Pen`.

Do **not** extract unrelated attributes.

---

## 8.2 Attribute Extraction Rule

Only run Stage 2 if Stage 1 returns a valid item group.

If Stage 1 returns `null`, skip Stage 2 and mark the row for human review.

---

## 8.3 Stage 2 Prompt

Define this in notebook section `5. Prompt templates`:

```python
ATTRIBUTE_EXTRACTION_PROMPT = """
You are a product attribute extraction assistant.

Task:
Extract product attributes for the selected item group.

Rules:
1. Use only the allowed attributes.
2. Do not create new attributes.
3. Do not guess missing values.
4. If a value is not found, return null.
5. Keep the correct data type based on the attribute definition.
6. Extract values only from the product row.
7. Return JSON only.
8. Do not include markdown.

Selected item group:
{item_group}

Allowed attributes:
{allowed_attributes}

Product row:
{product_row}

Return JSON in this format:
{
  "item_code": "",
  "item_group": "",
  "attributes": {},
  "confidence": 0.0,
  "needs_review": false,
  "reason": ""
}
"""
```

---

## 8.4 Stage 2 Output Example

```json
{
  "item_code": "100-025-671",
  "item_group": "Pen",
  "attributes": {
    "product_type": "Ball pen",
    "series_name": "1444",
    "point_size": 0.5,
    "colour": "pastel blue",
    "pack_size": "100x",
    "pack_format": "bulk"
  },
  "confidence": 0.92,
  "needs_review": false,
  "reason": "The description clearly contains product type, series, point size, colour, and packaging."
}
```

---

# 9. Validation Layer

The validation layer should run after the LLM returns results.

Validation has two main purposes:

1. Check whether the result follows the YAML schema.
2. Check whether the LLM hallucinated values.

---

## 9.1 Attribute Schema Validation

Define this in notebook section `11. Attribute validation`:

Validation rules:

1. Every extracted attribute must exist in the selected item group's YAML definition.
2. No extra attributes are allowed.
3. Data type must match the YAML definition.
4. Missing values should be `null`, not guessed.
5. If confidence is below `0.8`, set `needs_review = true`.
6. If any required validation fails, set `mapping_status = "needs_review"`.

Expected function:

```python
def validate_attribute_extraction(
    result: dict,
    allowed_attributes: dict
) -> dict:
    pass
```

---

## 9.2 Exact Search Hallucination Check

Define this in notebook section `12. Exact search hallucination check`.

Purpose:

```text
Check whether each extracted attribute value can be found in the original Excel row.
```

Rule:

```text
If an extracted text value cannot be found in the original Excel row,
set that field's confidence to 0.
```

This means the LLM likely hallucinated the value.

---

## 9.3 How Exact Search Works

Combine all searchable values from the original Excel row into one text string.

Example:

```python
search_text = " ".join(str(value) for value in row.values() if value is not None).lower()
```

Then check each extracted attribute value.

Example:

```python
if extracted_value.lower() not in search_text:
    field_confidence = 0
    hallucinated = True
```

---

## 9.4 Exact Search Function

Expected function:

```python
def check_extracted_values_exist_in_source(
    original_row: dict,
    extracted_attributes: dict
) -> dict:
    """
    Return validation result showing which fields are supported by source text
    and which fields appear hallucinated.
    """
    pass
```

Expected output:

```json
{
  "field_checks": {
    "product_type": {
      "value": "Ball pen",
      "found_in_source": true,
      "field_confidence": 1.0
    },
    "series_name": {
      "value": "1444",
      "found_in_source": true,
      "field_confidence": 1.0
    },
    "colour": {
      "value": "pastel purple",
      "found_in_source": false,
      "field_confidence": 0.0
    }
  },
  "hallucinated_fields": ["colour"],
  "has_hallucination": true
}
```

---

## 9.5 Exact Search Limitations

Exact search is useful, but it can be too strict.

Example:

```text
Source text: BP RX5 blue 120x bulk
LLM output: Ball pen
```

Exact search will not find `Ball pen` because the source says `BP`.

So use exact search as a **hallucination signal**, not the only truth.

Recommended handling:

```text
If exact search fails, mark confidence = 0 for that field.
But keep the row for human review instead of deleting the value immediately.
```

Future Plan B:

```text
Add abbreviation dictionary.
Example:
BP = Ball pen
w/o = without
pcs = pieces
```

---

# 10. Confidence Score and Review Flag

## 10.1 Field-Level Confidence

Each extracted attribute should have a field-level confidence.

Recommended rule:

```text
If value is null:
  field_confidence = null

If value is found in source row:
  field_confidence = 1.0

If value is not found in source row:
  field_confidence = 0.0
```

---

## 10.2 Row-Level Confidence

Calculate row-level confidence from:

1. Classification confidence from LLM.
2. Attribute extraction confidence from LLM.
3. Exact search validation result.

Example formula:

```python
row_confidence = min(
    classification_confidence,
    attribute_confidence,
    average_field_confidence
)
```

Use `min()` because one bad layer should reduce the final confidence.

---

## 10.3 Review Flag Rule

Use this simple rule:

```python
needs_review = (
    classification_confidence < 0.8
    or attribute_confidence < 0.8
    or has_hallucination
    or validation_errors_exist
    or item_group is None
)
```

Mapping status options:

```text
mapped
needs_review
needs_human_item_group_review
failed_classification
failed_attribute_extraction
```

---

# 11. LLM Client

Define this in notebook section `6. LLM JSON client`.

Responsibilities:

* Send prompt to the LLM.
* Receive JSON response.
* Parse JSON safely.
* Retry if invalid JSON.

Expected function:

```python
def call_llm_json(prompt: str) -> dict:
    pass
```

Requirements:

1. Use structured JSON output if available.
2. Set temperature to `0` for consistent mapping.
3. Retry up to `2` times if JSON is invalid.
4. Never continue silently if the result is invalid.

---

# 12. Main Pipeline

Define this in notebook section `14. Main notebook pipeline`.

Pseudo-code:

```python
def run_mapping_pipeline():
    facet_def = load_facet_yaml("faber-facet-def.yaml")

    all_item_groups = extract_item_groups(facet_def)
    lowest_level_item_groups = extract_lowest_level_item_groups(facet_def)

    rows = load_excel_rows("faber-material-list.xlsx")

    mapped_results = []
    human_review_log = []

    for row in rows:
        # Stage 1: classify to lowest-level item group first
        classification_prompt = build_item_group_prompt(
            row=row,
            item_groups=lowest_level_item_groups
        )

        classification_result = call_llm_json(classification_prompt)

        classification_result = validate_item_group_classification(
            classification_result,
            lowest_level_item_groups
        )

        if classification_result["item_group"] is None:
            classification_result = run_upper_level_fallback(
                row=row,
                lowest_level_result=classification_result,
                all_item_groups=all_item_groups,
                facet_def=facet_def
            )

            if classification_result["item_group"] is None:
                human_review_log.append(
                    create_human_review_log_entry(row, classification_result)
                )
                mapped_results.append(create_human_review_result(row, classification_result))
                continue

        item_group = classification_result["item_group"]

        # Stage 2: get attributes for this item group
        allowed_attributes = get_attributes_for_item_group(
            facet_def,
            item_group
        )

        attribute_prompt = build_attribute_prompt(
            row=row,
            item_group=item_group,
            allowed_attributes=allowed_attributes
        )

        attribute_result = call_llm_json(attribute_prompt)

        attribute_result = validate_attribute_extraction(
            attribute_result,
            allowed_attributes
        )

        hallucination_result = check_extracted_values_exist_in_source(
            original_row=row,
            extracted_attributes=attribute_result["attributes"]
        )

        final_result = merge_results(
            row=row,
            classification_result=classification_result,
            attribute_result=attribute_result,
            hallucination_result=hallucination_result
        )

        mapped_results.append(final_result)

    export_to_excel(mapped_results, "mapped_item_facets.xlsx")
    export_to_excel(human_review_log, "human_review_log.xlsx")

    return mapped_results


mapped_results = run_mapping_pipeline()
```

---

# 13. Final Result Format

Each final result should look like this:

```json
{
  "item_code": "100-025-671",
  "item_name": "Ball pen 1444 0.5 pastel blue 100x bulk",
  "original_material_description": "Ball pen 1444 0.5 pastel blue 100x bulk",
  "original_row_json": {
    "Material": "100-025-671",
    "Material Description": "Ball pen 1444 0.5 pastel blue 100x bulk",
    "Product line 1": "Pens",
    "Product line 2": "Ball pens",
    "Delivery unit": 100
  },
  "classified_item_group": "Pen",
  "classified_item_group_level": 2,
  "classification_confidence": 0.95,
  "classification_reason": "The description contains Ball pen.",
  "mapped_attributes": {
    "product_type": "Ball pen",
    "series_name": "1444",
    "point_size": 0.5,
    "colour": "pastel blue",
    "pack_size": "100x",
    "pack_format": "bulk"
  },
  "field_confidence": {
    "product_type": 1.0,
    "series_name": 1.0,
    "point_size": 1.0,
    "colour": 1.0,
    "pack_size": 1.0,
    "pack_format": 1.0
  },
  "hallucinated_fields": [],
  "attribute_confidence": 0.92,
  "final_confidence": 0.92,
  "needs_review": false,
  "mapping_status": "mapped"
}
```

---

# 14. Important Edge Cases

## 14.1 Cannot Map to Lowest-Level Item Group

Input:

```text
Special display stand 20x
```

Expected:

```text
Run upper-level fallback for this row.
```

If the row still cannot be mapped at the highest level:

```json
{
  "classified_item_group": null,
  "needs_review": true,
  "mapping_status": "needs_human_item_group_review"
}
```

---

## 14.2 Upper-Level Fallback

If any row returns `null` at the lowest level, activate Plan B for that row.

Expected behavior:

```text
Run upper-level classification level by level until a valid group is found.
```

Example:

```text
Cannot classify to Pen, Eraser, Marker.
Fallback classification maps it to Stationery.
```

If no upper-level group is suitable, add the row to `human_review_log.xlsx`.

---

## 14.3 Hallucinated Attribute

Source row:

```text
Ball pen 1444 0.5 pastel blue 100x bulk
```

LLM output:

```json
{
  "colour": "pastel purple"
}
```

Expected:

```json
{
  "field_confidence": {
    "colour": 0.0
  },
  "hallucinated_fields": ["colour"],
  "needs_review": true,
  "mapping_status": "needs_review"
}
```

---

## 14.4 Abbreviation Exact Search Issue

Source row:

```text
BP RX5 blue 120x bulk
```

LLM output:

```json
{
  "product_type": "Ball pen"
}
```

Exact search will not find `Ball pen`.

Expected:

```json
{
  "field_confidence": {
    "product_type": 0.0
  },
  "needs_review": true
}
```

Future improvement:

```python
ABBREVIATION_MAP = {
    "BP": "Ball pen"
}
```

---

## 14.5 Missing Attributes

Input:

```text
Ball pen 1444
```

Expected:

```json
{
  "point_size": null,
  "colour": null,
  "needs_review": true
}
```

Do not guess.

---

## 14.6 Wrong Data Type

LLM output:

```json
{
  "point_size": "0.5mm"
}
```

If YAML says `Float`, convert it to:

```json
{
  "point_size": 0.5
}
```

---

## 14.7 YAML Typo

If YAML contains:

```text
seried_name
```

But the expected meaning is:

```text
series_name
```

Do not silently rename it unless configured.

Add a mapping config in notebook section `2. Configuration`:

```python
ATTRIBUTE_ALIASES = {
    "seried_name": "series_name"
}
```

---

# 15. Notebook Smoke Test Plan

## Test 1: Happy Path

Input:

```text
Ball pen 1444 0.5 pastel blue 100x bulk
```

Expected:

```text
item_group = Pen
product_type = Ball pen
series_name = 1444
point_size = 0.5
colour = pastel blue
pack_size = 100x
pack_format = bulk
mapping_status = mapped
```

---

## Test 2: Lowest-Level Null Classification With Fallback

Input:

```text
Special promotional item 10x
```

Expected:

```text
run upper-level fallback
if fallback maps successfully, use the upper-level item group
if fallback still returns null at the highest level, log for human review
```

---

## Test 3: Upper-Level Fallback

Condition:

```text
Lowest-level classification returns null for a row.
```

Expected:

```text
Run fallback classification using the nearest upper-level item groups.
Continue upward until a valid group is found or the highest level is exhausted.
```

---

## Test 4: Missing Attribute

Input:

```text
Ball pen 1444 bulk
```

Expected:

```text
point_size = null
colour = null
needs_review = true
```

---

## Test 5: Invalid Attribute From LLM

If LLM returns:

```json
{
  "ink_color": "blue"
}
```

But YAML only allows:

```text
colour
```

Expected:

```text
Reject ink_color
Add validation error
needs_review = true
```

---

## Test 6: Hallucinated Attribute

Source row:

```text
Ball pen 1444 blue
```

LLM returns:

```json
{
  "colour": "red"
}
```

Expected:

```text
colour field_confidence = 0
hallucinated_fields contains colour
needs_review = true
```

---

## Test 7: Invalid Data Type

If LLM returns:

```json
{
  "point_size": "0.5mm"
}
```

Expected:

```text
point_size = 0.5
```

---

# 16. Notebook Dependencies

Install these packages in the notebook setup cell if they are not already available:

```text
pandas
openpyxl
pyyaml
pydantic
python-dotenv
```

If using OpenAI API, also add:

```text
openai
```

---

# 17. Notebook Run Instructions

Add these instructions near the top of the notebook:

```text
1. Put YAML file next to the notebook as faber-facet-def.yaml
2. Put Excel file next to the notebook as faber-material-list.xlsx
3. Add API key to .env
4. Open facet_mapping_implementation.ipynb
5. Run notebook cells from top to bottom
6. Output will be saved to mapped_item_facets.xlsx
```

---

# 18. Implementation Priority

## Phase 1: Build Working Pipeline

Implement:

```text
YAML loader
Excel loader
row-to-JSON converter
lowest-level item group classifier
attribute extractor
LLM caller
Excel exporter
```

---

## Phase 2: Add Validation

Implement:

```text
item group validation
attribute validation
data type checking
exact search hallucination checking
needs_review logic
```

---

## Phase 3: Add Plan B Fallback

Implement:

```text
null classification tracking
upper-level fallback classification
fallback result merging
human review log
```

---

## Phase 4: Add Notebook Smoke Tests

Implement:

```text
sample row checks
edge case cells
hallucination checker assertions
fallback assertions
```

---

## Phase 5: Improve Production Quality

Implement:

```text
logging
retry logic
batch processing
cost tracking
human review sheet
abbreviation dictionary
```

---

# 19. Final Instruction for Codex

Please implement this as a single Jupyter notebook following the section layout above.

Focus on:

* clean, readable code
* type hints
* small functions
* no hardcoded item groups
* no hardcoded attributes
* YAML-driven behavior
* lowest-level-first item group classification
* upper-level fallback for every null lowest-level classification
* human review logging if no item group can be mapped at the highest level
* safe JSON parsing
* validation after every LLM response
* exact search hallucination checking
* confidence score and review flag

The system must support any future YAML facet definition file, not only this sample.

---

# 20. Key Design Principle

Use this rule:

```text
LLM = smart extractor
Python = strict judge
Human = final reviewer for unclear rows
```

The LLM should help extract meaning, but Python must validate the result before saving it.
