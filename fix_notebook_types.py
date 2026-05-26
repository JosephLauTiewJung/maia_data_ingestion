import json
from pathlib import Path

def fix_notebook_path_type(notebook_path):
    notebook_path = Path(notebook_path)
    with open(notebook_path, "r", encoding="utf-8") as f:
        nb = json.load(f)
        
    # Find the parameters cell index
    params_index = -1
    cells = nb.get("cells", [])
    for idx, cell in enumerate(cells):
        if "parameters" in cell.get("metadata", {}).get("tags", []):
            params_index = idx
            break
            
    if params_index == -1:
        print(f"Could not find parameters cell in {notebook_path.name}")
        return
        
    # Find the next code cell after params_index
    target_cell = None
    for cell in cells[params_index + 1:]:
        if cell.get("cell_type") == "code":
            target_cell = cell
            break
            
    if not target_cell:
        print(f"Could not find subsequent code cell in {notebook_path.name}")
        return
        
    source = target_cell.get("source", [])
    source_text = "".join(source)
    
    # Check if we already added the conversion to avoid duplicate prepends
    if "Path(file_path)" not in source_text:
        new_source = [
            "from pathlib import Path\n",
            "file_path = Path(file_path)\n"
        ] + source
        target_cell["source"] = new_source
        
        with open(notebook_path, "w", encoding="utf-8") as f:
            json.dump(nb, f, indent=1)
        print(f"Successfully prepended Path conversion to subsequent cell in {notebook_path.name}")
    else:
        print(f"Path conversion already exists in {notebook_path.name}")

def main():
    fix_notebook_path_type("notebook/customer_data_preparation.ipynb")
    fix_notebook_path_type("notebook/item_data_preparation.ipynb")

if __name__ == "__main__":
    main()
