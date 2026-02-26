#!/usr/bin/env python3
"""Main entry point - generate product images from category, subcategory, item type, and variation."""

import os
import argparse
from services import AssetLibraryGenerator


def main():
    parser = argparse.ArgumentParser(
        description="Generate product images from category, subcategory, item type, and variation attributes",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py --gemini-api-key YOUR_KEY --generate-from-selection \\
    --category Tops --subcategory Tshirts --item-type Henley \\
    --color Navy --pattern Solid

  # With texture
  python main.py --gemini-api-key YOUR_KEY --generate-from-selection \\
    --category Tops --subcategory Tshirts --item-type Henley \\
    --color Navy --texture "Fuzzy Fleece"

  # Print and save prompt
  python main.py --gemini-api-key YOUR_KEY --generate-from-selection \\
    --category Tops --subcategory Tshirts --item-type Henley \\
    --color Navy --print-prompt --save-prompt prompt.txt
        """,
    )
    parser.add_argument("--gemini-api-key", type=str, default=os.getenv("GEMINI_API_KEY"),
        help="Gemini API key (or set GEMINI_API_KEY)")
    parser.add_argument("--images-dir", type=str, default="mens_product_images",
        help="Output directory for generated images (default: mens_product_images)")
    parser.add_argument("--generate-from-selection", action="store_true",
        help="Generate image from category, subcategory, item type, and variation")
    parser.add_argument("--category", type=str, help="Category (e.g., Tops, Bottoms)")
    parser.add_argument("--subcategory", type=str, help="Subcategory (e.g., Tshirts, Casual Shirts)")
    parser.add_argument("--item-type", type=str, help="Item type (e.g., Henley, Oxford Shirt)")
    parser.add_argument("--color", type=str, help="Color (e.g., Navy, Black)")
    parser.add_argument("--pattern", type=str, default="Solid", help="Pattern (default: Solid)")
    parser.add_argument("--texture", type=str, help="Optional texture (e.g., Cotton, Fuzzy Fleece)")
    parser.add_argument("--fit", type=str, default="Regular", help="Fit (default: Regular)")
    parser.add_argument("--output-image", type=str, help="Output image path")
    parser.add_argument("--item-prompts", type=str, help="Path to item_prompts.json")
    parser.add_argument("--print-prompt", action="store_true", help="Print prompt sent to Gemini")
    parser.add_argument("--save-prompt", type=str, help="Save prompt to file")

    args = parser.parse_args()

    if not args.gemini_api_key:
        print("Error: GEMINI_API_KEY required. Set env var or use --gemini-api-key")
        parser.print_help()
        return 1

    if not args.generate_from_selection:
        print("Error: --generate-from-selection is required")
        parser.print_help()
        return 1

    if not all([args.category, args.subcategory, args.item_type, args.color]):
        print("Error: --generate-from-selection requires --category, --subcategory, --item-type, and --color")
        parser.print_help()
        return 1

    try:
        generator = AssetLibraryGenerator(
            images_dir=args.images_dir,
            gemini_api_key=args.gemini_api_key
        )
        generator.generate_from_selection(
            category=args.category,
            sub_category=args.subcategory,
            item_type=args.item_type,
            color=args.color,
            pattern=args.pattern or "Solid",
            fit=args.fit or "Regular",
            texture=args.texture,
            output_path=args.output_image,
            item_prompts_path=args.item_prompts,
            print_prompt=args.print_prompt,
            save_prompt_path=args.save_prompt,
        )
        return 0
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit(main())
