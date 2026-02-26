# Men's Product Image Generator

Generate product images from category, subcategory, item type, and variation attributes. Uses Google's Gemini for image generation. No template images required.

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Set your Gemini API key (get one at https://aistudio.google.com/apikey)
export GEMINI_API_KEY="your-gemini-api-key-here"

# 3. Generate an image
python main.py --generate-from-selection \
  --category Tops --subcategory Tshirts --item-type Henley \
  --color Navy --pattern Solid
```

Output is saved to `mens_product_images/generated/tops/tshirts/henley/navy.png`.

## How It Works

1. **Select item**: Category, Subcategory, Item type (e.g., Tops > Tshirts > Henley)
2. **Specify variation**: Color, pattern (Solid, Striped, etc.), optional texture
3. **Prompt lookup**: Uses `item_prompts.json` if the item exists, otherwise Gemini generates a prompt
4. **Image generation**: Gemini 2.5 Flash Image creates the product photo

## item_prompts.json

Pre-defined prompts for common items. Add entries to avoid Gemini calls. Key format: `Category/Sub Category/Item Type`.

```json
{
  "Tops/Tshirts/Henley": "A photorealistic... {{DESIGN_VARIATION}} men's long-sleeve Henley shirt...",
  "Tops/Casual Shirts/Oxford Shirt": "..."
}
```

## Command-Line Options

| Option | Description |
|--------|-------------|
| `--generate-from-selection` | Required - generate from category/subcategory/item-type |
| `--category` | Category (e.g., Tops, Bottoms) |
| `--subcategory` | Subcategory (e.g., Tshirts, Casual Shirts) |
| `--item-type` | Item type (e.g., Henley, Oxford Shirt) |
| `--color` | Color (e.g., Navy, Black) |
| `--pattern` | Pattern (default: Solid) |
| `--texture` | Optional texture (e.g., Cotton, Fuzzy Fleece) |
| `--output-image` | Custom output path |
| `--item-prompts` | Path to item_prompts.json |
| `--print-prompt` | Print prompt sent to Gemini |
| `--save-prompt` | Save prompt to file |

## Output Structure

```
mens_product_images/
  generated/
    {category}/
      {sub_category}/
        {item_type}/
          {color}.png
          {color}_with_{pattern}.png
```

## Requirements

- Python 3.10+
- `google-genai` package
- Gemini API key
