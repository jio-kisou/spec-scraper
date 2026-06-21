import json
import re
from pathlib import Path
from bs4 import BeautifulSoup


def extract_text(element):
    """Extract and clean text from an element."""
    if element is None:
        return ""
    text = element.get_text(strip=True)
    # Normalize whitespace
    text = re.sub(r'\s+', ' ', text)
    return text.strip()


def scrape_washing_machine_specs(html_file: str, output_file: str) -> None:
    """
    Scrape washing machine specifications from Panasonic comparison table HTML.
    
    Args:
        html_file: Path to the HTML file
        output_file: Path to output JSON file
    """
    # Read HTML file
    with open(html_file, 'r', encoding='utf-8') as f:
        html_content = f.read()
    
    # Parse HTML
    soup = BeautifulSoup(html_content, 'html.parser')
    
    # Find the comparison table
    table = soup.find('table', class_='comparison__resultTable')
    if not table:
        print("Could not find comparison table!")
        return
    
    # Extract product information from thead
    thead = table.find('thead')
    if not thead:
        print("Could not find table header section!")
        return
    th_headers = thead.find_all('th')
    
    products = []
    spec_mapping = {
        '色': 'color',
        '洗濯･脱水容量 / 乾燥容量': 'washing_drying_capacity',
        '総外形寸法（幅×奥行×高さ）給･排水ホースを含む（約）': 'size',
        'ボディ幅 排水ホース含まず（約）': 'width_exclude_hose',
        '対応防水フロアー※1': 'compatible_waterproof_flooring_size',
    }
    
    # First header cell is empty, extract product info from the rest
    for th in th_headers[1:]:
        product_number_elem = th.find(class_='c-product__number')
        product_name_elem = th.find(class_='c-product__name')
        
        if product_number_elem and product_name_elem:
            product_id = extract_text(product_number_elem)
            name = extract_text(product_name_elem)
            
            # Clean HTML tags from name (remove <br> tags representation)
            name = name.replace('<br>', ' / ')
            
            products.append({
                'product_id': product_id,
                'name': name,
            })
    
    # Extract specs from tbody
    tbody = table.find('tbody')
    if not tbody:
        print("Could not find table body section!")
        return
    rows = tbody.find_all('tr')
    
    for row in rows:
        cells = row.find_all(['th', 'td'])
        
        # First cell contains the spec name
        spec_name_elem = cells[0].find(class_='comparison__tableTitle')
        if spec_name_elem is None:
            continue
            
        spec_name = extract_text(spec_name_elem)
        
        # Clean up spec name (remove footnote references)
        spec_name = re.sub(r'※\d+', '', spec_name).strip()
        
        # Get the JSON key for this spec
        json_key = None
        for html_spec, json_spec in spec_mapping.items():
            if spec_name.startswith(html_spec.replace('※1', '').replace('※2', '').replace('※3', '').strip()):
                json_key = json_spec
                break
        
        # Extract values for each product
        values = []
        for cell in cells[1:]:
            # Handle <br> tags by replacing with space
            cell_html = str(cell)
            cell_text = extract_text(cell)
            # Preserve <br> representation in the text
            if '<br' in cell_html:
                # Extract text with br preservation
                parts = []
                for string in cell.strings:
                    parts.append(string.strip())
                cell_text = ' / '.join([p for p in parts if p])
            values.append(cell_text)
        
        # Add spec data to products
        if json_key and len(values) == len(products):
            for i, product in enumerate(products):
                if values[i]:  # Only add non-empty values
                    product[json_key] = values[i]
    
    # Create output structure
    output_data = {
        'version': 1,
        'products': products
    }
    
    # Create output directory if needed
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Write JSON file
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(output_data, f, ensure_ascii=False, indent=4)
    
    print(f"Successfully scraped {len(products)} products!")
    print(f"Output saved to: {output_file}")


def main():
    # Define file paths
    html_file = Path(__file__).parent / "sample" / "洗濯機・衣類乾燥機 _ 比較表 _ Panasonic.html"
    output_file = Path(__file__).parent / "output" / "laundry-panasonic" / "laundry_panasonic.json"
    
    # Scrape and convert
    scrape_washing_machine_specs(str(html_file), str(output_file))


if __name__ == "__main__":
    main()
