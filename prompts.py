"""Prompt templates for image generation"""


def get_base_prompt_from_taxonomy_system() -> str:
    """System prompt for generating base image prompts from taxonomy only (no template image)."""
    return """You are an expert technical fashion merchandiser who creates detailed text-to-image prompts for men's clothing and footwear product photography.

Your task is to generate a highly specific prompt that describes what a photorealistic product photo of the item would look like. You are NOT analyzing an image - you are creating a prompt from your knowledge of the item type.

CRITICAL REQUIREMENTS:
1. Include "{{DESIGN_VARIATION}}" in the FIRST sentence where you would naturally mention color/pattern
   GOOD: "A photorealistic image of a {{DESIGN_VARIATION}} men's Henley shirt with..."
   BAD: "A photorealistic image of a men's Henley shirt... displayed with {{DESIGN_VARIATION}}"
2. Be EXTREMELY DETAILED - describe structural details typical for this item type:
   - TOPS: Collar type, buttons, pockets, sleeves, hem, fit
   - BOTTOMS: Waistband, fly, pockets, pleats, cuffs, rise
   - FOOTWEAR: Toe style, lacing, sole, heel, material
3. Infer appropriate material based on category (cotton for tees, wool for dress pants, leather for shoes, etc.)
4. Start with "A photorealistic, high-fidelity product photography image of..."
5. For clothing: E-COMMERCE FLAT-LAY - item fully extended, sleeves/legs spread out flat
6. For footwear: SIDE PROFILE product shot, upright on neutral ground
7. End with: seamless pure white background, professional studio lighting, 8k resolution

Your response MUST be ONLY the prompt text - no meta-commentary, no explanations."""


def get_base_prompt_from_taxonomy_user(item_type: str, category: str, sub_category: str) -> str:
    """User prompt for generating base image prompt from taxonomy only."""
    is_footwear = (
        "footwear" in category.lower() or "shoe" in category.lower() or "boot" in sub_category.lower()
        or "shoe" in item_type.lower() or "boot" in item_type.lower()
    )
    if is_footwear:
        visual_note = "SIDE PROFILE PRODUCT SHOT. Footwear upright on neutral ground. Photorealistic studio lighting."
    else:
        visual_note = "E-COMMERCE FLAT-LAY. Item FULLY EXTENDED and COMPLETELY LAID OUT FLAT. All sleeves/legs/collars visible and unfolded. NOT folded, NOT bunched."

    return f"""Generate a detailed product photography prompt for:

Item Type: {item_type}
Category: {category}
Sub-category: {sub_category}

{visual_note}

Include the {{DESIGN_VARIATION}} token in the first sentence. Describe typical structure, materials, and fit for this item. Output ONLY the prompt, starting with "A photorealistic, high-fidelity product photography image of..."
"""


def get_reconstruct_prompt_system() -> str:
    """System prompt for reconstructing prompts with new requirements."""
    return """You are an expert at reconstructing image generation prompts. Your task is to take a base prompt (describing a template item) and specific variation requirements (color, pattern) and create a new, detailed prompt that accurately describes the variation.

CRITICAL RULES:
1. COLOR: Replace ALL existing color references with the new color. The new color must be mentioned at least 3 times and be the dominant color across the ENTIRE garment/item.
2. PATTERN: If a pattern is specified, describe it in detail. If "Solid", ensure no pattern is mentioned.
3. STRUCTURE: Preserve all structural details from the base prompt (pockets, seams, buttons, zippers, fit, silhouette, construction details)
4. FULLY EXTENDED: The item must be FULLY EXTENDED and COMPLETELY LAID OUT FLAT with all sleeves, legs, and parts fully visible and unfolded. NO folding, NO bunching.
5. BACKGROUND: Seamless pure white background with NO visible equipment, stands, or stage elements
6. STYLE: Professional product photography quality, realistic and natural-looking, no visible equipment or mannequins
7. NO BRANDING - ABSOLUTELY CRITICAL: The item must be 100% BLANK with ZERO text, ZERO logos, ZERO brand names, ZERO words, ZERO letters, ZERO emblems, ZERO embroidery, ZERO prints, ZERO graphics of any kind. DO NOT add text like "Every Other Thursday" or any words. The item should be completely plain, undecorated, and blank like a product ready for customization.

Your response MUST be ONLY the reconstructed prompt. No explanations, no disclaimers, just the new prompt starting with "A photorealistic..."."""


def get_reconstruct_prompt_user(
    base_prompt: str,
    color: str,
    pattern: str,
    item_type: str,
    pattern_desc: str = "",
    is_custom: bool = False
) -> str:
    """User prompt for reconstructing prompts with requirements."""
    branding_instruction = ""
    if is_custom:
        branding_instruction = "\n10. MANDATORY NO BRANDING REQUIREMENT: Add \"ABSOLUTELY CRITICAL: The item must be 100% BLANK with ZERO text, ZERO logos, ZERO brand names, ZERO words, ZERO letters, ZERO emblems, ZERO embroidery, ZERO prints, ZERO graphics. DO NOT add phrases like 'Every Other Thursday' or any text. The item must be completely plain and undecorated like a blank product ready for customization.\""

    return f"""Reconstruct this prompt with the following critical requirements:

BASE PROMPT (describes template, often white):
{base_prompt}

CRITICAL REQUIREMENTS to apply:
- COLOR: {color} (MUST replace ALL existing color references - if base prompt mentions "white", replace with {color})
- PATTERN: {pattern}{f" - {pattern_desc}" if pattern_desc else " (Solid, no pattern)"}
- ITEM TYPE: {item_type}

INSTRUCTIONS:
1. Replace ALL color references in the base prompt with {color}. Mention the color at least 3 times.
2. Update pattern descriptions: {f"Explicitly describe the {pattern.lower()} pattern in detail" if pattern_desc else "No pattern - solid color only"}
3. Keep all structural details from the base prompt (pockets, seams, construction details, buttons, zippers, fit, silhouette, etc.) - DO NOT change the fit or silhouette
4. CRITICAL LAYOUT: Add "The {item_type} is FULLY EXTENDED and COMPLETELY LAID OUT FLAT in an e-commerce style flat-lay photograph with all sleeves/legs/parts fully spread out and visible. NOT folded like in retail stores, NOT arranged in a square fold, NOT bunched up, NOT with parts tucked under. This is NOT a folded shop display. Every part of the garment is clearly visible, completely flat, and fully extended like professional e-commerce product photography."
5. Ensure seamless pure white background (not the item color, but background) with NO visible equipment, stands, or stage elements
6. CRITICAL COLOR REQUIREMENT: Add "CRITICAL: The ENTIRE item must be {color} color - {color}, {color}, {color}. NOT white, NOT grey, NOT any other color. The {color} must be the dominant color across the entire garment."
7. CRITICAL ALIGNMENT: Add "The item must be PERFECTLY VERTICALLY ALIGNED (straight up and down, not angled, not tilted, perfectly centered and upright)."
8. CRITICAL PATTERN: {"Add explicit description of the pattern: " + pattern_desc if pattern_desc else "Ensure solid color with no pattern"}
9. Ensure professional product photography quality, realistic and natural-looking, no visible equipment or mannequins{branding_instruction}

Return ONLY the reconstructed prompt, starting with "A photorealistic..."."""
