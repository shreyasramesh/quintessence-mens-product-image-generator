"""Main service for selection-based image generation"""

import json
import time
from pathlib import Path
from typing import Dict, List, Optional

from models import VariationAttributes
from validators import validate_variation_attributes, is_valid_color, is_valid_pattern
from rate_limiter import GeminiRateLimiter
import prompts


class AssetLibraryGenerator:
    """Generates product images from category, subcategory, item type, and variation attributes."""

    def __init__(self, images_dir: str = "mens_product_images", gemini_api_key: Optional[str] = None):
        if not gemini_api_key:
            raise ValueError(
                "Gemini API key is REQUIRED. Set GEMINI_API_KEY environment variable or pass --gemini-api-key."
            )

        try:
            from google import genai
            from google.genai import types
            self.gemini_client = genai.Client(api_key=gemini_api_key)
            self.gemini_types = types
        except ImportError:
            raise ImportError("google-genai package not installed. Install with: pip install google-genai")
        except Exception as e:
            raise ValueError(f"Failed to initialize Gemini client: {str(e)}")

        images_path = Path(images_dir)
        if not images_path.exists():
            script_dir = Path(__file__).parent
            alt_path = script_dir / images_dir
            if alt_path.exists():
                images_path = alt_path
            else:
                images_path.mkdir(parents=True, exist_ok=True)

        self.images_dir = images_path.resolve()
        script_dir = Path(__file__).parent
        stats_dir = script_dir / "rate_limit_stats"
        stats_dir.mkdir(parents=True, exist_ok=True)

        self.understanding_limiter = GeminiRateLimiter(
            rpm_limit=1000, rpd_limit=10000,
            stats_file=str(stats_dir / "understanding.json")
        )
        self.generation_limiter = GeminiRateLimiter(
            rpm_limit=500, rpd_limit=2000,
            stats_file=str(stats_dir / "generation.json")
        )

        self.understanding_model = "gemini-2.5-flash"
        self.generation_model = "gemini-2.5-flash-image"
        self.templates_dir = self.images_dir / "templates"
        self.generated_dir = self.images_dir / "generated"
        self.generated_dir.mkdir(parents=True, exist_ok=True)

    def _clean_prompt_response(self, raw_response: str) -> str:
        """Clean Gemini response to remove disclaimers and meta-commentary."""
        lines = raw_response.split('\n')
        cleaned_lines = []
        skip_until_prompt = False

        for line in lines:
            line_lower = line.lower().strip()
            if any(phrase in line_lower for phrase in [
                "i'm unable to see", "i'll base my response", "but i'll base",
                "from the sketch", "general understanding"
            ]):
                skip_until_prompt = True
                continue

            if skip_until_prompt and (
                "photorealistic" in line_lower or "flat-lay" in line_lower or
                "product photography" in line_lower or line_lower.startswith(("a ", "an "))
            ):
                skip_until_prompt = False

            if not skip_until_prompt:
                cleaned_lines.append(line)

        cleaned_prompt = '\n'.join(cleaned_lines).strip()
        if "i'm unable to see" in cleaned_prompt.lower() or "i'll base my response" in cleaned_prompt.lower():
            for marker in ["A photorealistic", "An photorealistic", "A high-fidelity", "photorealistic, high-fidelity"]:
                idx = cleaned_prompt.find(marker)
                if idx != -1:
                    cleaned_prompt = cleaned_prompt[idx:].strip()
                    break

        cleaned_prompt = cleaned_prompt.strip()
        if cleaned_prompt.lower().startswith(("i'm ", "i'll ")):
            for sentence in cleaned_prompt.split('.'):
                sentence = sentence.strip()
                if sentence.lower().startswith(('a ', 'an ')) and ('photorealistic' in sentence.lower() or 'flat-lay' in sentence.lower()):
                    idx = cleaned_prompt.find(sentence)
                    if idx != -1:
                        cleaned_prompt = cleaned_prompt[idx:].strip()
                        break

        return cleaned_prompt if cleaned_prompt else raw_response

    def _load_item_prompts(self) -> Dict[str, str]:
        """Load item_prompts.json if it exists."""
        prompts_path = Path(__file__).parent / "item_prompts.json"
        if prompts_path.exists():
            with open(prompts_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return {k: v for k, v in data.items() if not k.startswith("_")}
        return {}

    def _get_prompt_key(self, category: str, sub_category: str, item_type: str) -> str:
        return f"{category}/{sub_category}/{item_type}"

    def generate_base_prompt_from_taxonomy(
        self, category: str, sub_category: str, item_type: str,
        item_prompts_path: Optional[str] = None
    ) -> str:
        """Get base prompt from item_prompts.json or generate via Gemini."""
        prompts_map = {}
        if item_prompts_path and Path(item_prompts_path).exists():
            with open(item_prompts_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            prompts_map = {k: v for k, v in data.items() if not k.startswith("_")}
        else:
            prompts_map = self._load_item_prompts()

        key = self._get_prompt_key(category, sub_category, item_type)
        if key in prompts_map:
            base_prompt = prompts_map[key]
            if "{{DESIGN_VARIATION}}" not in base_prompt:
                base_prompt = base_prompt.replace("image of a ", "image of a {{DESIGN_VARIATION}} ", 1)
            print(f"  ✓ Using prompt from item_prompts.json for {item_type}")
            return base_prompt

        print(f"  Generating base prompt via Gemini for {item_type}...")
        self.understanding_limiter.wait_if_needed()

        system_prompt = prompts.get_base_prompt_from_taxonomy_system()
        user_prompt = prompts.get_base_prompt_from_taxonomy_user(item_type, category, sub_category)
        response = self.gemini_client.models.generate_content(
            model=self.understanding_model,
            contents=[f"{system_prompt}\n\n{user_prompt}"]
        )
        self.understanding_limiter.record_request()

        raw_response = ""
        if hasattr(response, 'parts') and response.parts:
            for part in response.parts:
                if hasattr(part, 'text') and part.text:
                    raw_response += part.text
        elif hasattr(response, 'text'):
            raw_response = response.text

        if not raw_response:
            raise ValueError("Gemini returned empty response for prompt generation")

        base_prompt = self._clean_prompt_response(raw_response.strip())
        if "{{DESIGN_VARIATION}}" not in base_prompt:
            base_prompt = base_prompt.replace("image of a ", "image of a {{DESIGN_VARIATION}} ", 1)
        return base_prompt

    def reconstruct_prompt_with_requirements(
        self, base_prompt: str, color: str, pattern: str, fit: str,
        texture: Optional[str], item_type: str, is_custom: bool = False
    ) -> str:
        """Replace {{DESIGN_VARIATION}} with actual color/pattern/texture."""
        if "/" in color:
            primary_color, secondary_color = color.split("/", 1)
            primary_color = primary_color.strip()
            secondary_color = secondary_color.strip()
            design_variation = f"{primary_color} with {secondary_color} accents" if pattern.lower() == "solid" else f"{primary_color} with {secondary_color} accents in {pattern.lower()}"
        elif pattern.lower() == "solid":
            design_variation = f"{color} {texture}" if texture else f"{color}"
        else:
            design_variation = f"{color} {pattern}"
            if texture:
                design_variation = f"{design_variation} {texture}"

        if "{{DESIGN_VARIATION}}" in base_prompt:
            final_prompt = base_prompt.replace("{{DESIGN_VARIATION}}", design_variation)
        else:
            print(f"  ⚠ Warning: {{DESIGN_VARIATION}} token not found, using Gemini reconstruction")
            self.understanding_limiter.wait_if_needed()
            pattern_desc = design_variation if pattern.lower() != "solid" else ""
            reconstruction_prompt = prompts.get_reconstruct_prompt_system() + "\n\n" + prompts.get_reconstruct_prompt_user(
                base_prompt, color, pattern, item_type, pattern_desc, is_custom
            )
            response = self.gemini_client.models.generate_content(
                model=self.understanding_model, contents=[reconstruction_prompt]
            )
            self.understanding_limiter.record_request()
            raw_response = ""
            if hasattr(response, 'parts') and response.parts:
                for part in response.parts:
                    if hasattr(part, 'text') and part.text:
                        raw_response += part.text
            elif hasattr(response, 'text'):
                raw_response = response.text
            final_prompt = self._clean_prompt_response(raw_response.strip()) if raw_response else base_prompt.replace("white", color.lower()).replace("White", color)

        pattern_details = []
        if pattern.lower() != "solid":
            pattern_lower = pattern.lower()
            if "stripe" in pattern_lower:
                pattern_details.append(f"The {pattern} runs clearly across the fabric.")
            elif "plaid" in pattern_lower:
                pattern_details.append(f"The {pattern} features intersecting lines forming a distinct grid pattern.")
            elif "checked" in pattern_lower or "check" in pattern_lower or "gingham" in pattern_lower:
                pattern_details.append(f"The {pattern} displays a clear checkered grid design.")
            elif "polka" in pattern_lower or "dot" in pattern_lower:
                pattern_details.append(f"The {pattern} features distinct dots scattered across the surface.")
            elif "camo" in pattern_lower:
                pattern_details.append(f"The {pattern} shows a camouflage design with organic shapes.")
            elif "leopard" in pattern_lower:
                pattern_details.append(f"The {pattern} displays an animal print pattern.")
            elif "tartan" in pattern_lower:
                pattern_details.append(f"The {pattern} shows intersecting colored bands in a traditional pattern.")

        if texture:
            pattern_details.append(f"The fabric has a {texture} texture and appearance.")

        if pattern.lower() == "solid":
            pattern_details.append(f"The color is {color} - solid {color} throughout, NOT white, NOT grey, NOT any other color.")
        else:
            pattern_details.append(f"The base color is {color} with the {pattern} pattern clearly visible and accurate.")

        if "footwear" in item_type.lower() or "shoe" in item_type.lower() or "boot" in item_type.lower():
            pattern_details.append("The footwear is upright in side profile view.")
        else:
            pattern_details.append("The item is perfectly vertically aligned and centered.")

        if is_custom:
            pattern_details.insert(0,
                "ABSOLUTELY CRITICAL - NO BRANDING: The item must be 100% blank with ZERO text, ZERO logos, ZERO brand names, "
                "ZERO words, ZERO letters, ZERO emblems, ZERO embroidery, ZERO prints, ZERO graphics. "
                "DO NOT add any text. The item should be completely plain and undecorated."
            )

        return final_prompt.rstrip('.') + ". " + " ".join(pattern_details)

    def generate_image_variation(self, prompt: str, output_path: Path, is_custom: bool = False) -> bool:
        """Generate image using Gemini 2.5 Flash Image."""
        self.generation_limiter.wait_if_needed()

        enhanced_prompt = prompt
        if "folded" not in prompt.lower():
            enhanced_prompt = prompt.rstrip('.') + ". CRITICAL: The garment is completely flat and spread out in an e-commerce style flat-lay photograph, NOT folded like in retail stores, NOT arranged in a square fold, NOT bunched up. All sleeves, legs, collars, and parts are fully extended and clearly visible."

        if is_custom:
            enhanced_prompt = "ABSOLUTELY CRITICAL - BLANK ITEM WITH ZERO TEXT OR LOGOS: " + enhanced_prompt.rstrip('.') + ". MANDATORY: This item must be 100% blank with NO text, NO logos, NO brand names, NO words, NO letters. The entire item must be completely plain and undecorated."

        max_retries = 3
        retry_delay = 1.0

        for attempt in range(max_retries):
            try:
                try:
                    from google.genai import types
                    response = self.gemini_client.models.generate_content(
                        model=self.generation_model,
                        contents=[enhanced_prompt],
                        config=types.GenerationConfig(response_modalities=[types.ResponseModality.IMAGE])
                    )
                except (AttributeError, TypeError, ImportError, ValueError):
                    try:
                        response = self.gemini_client.models.generate_content(
                            model=self.generation_model,
                            contents=[enhanced_prompt],
                            config={"response_modalities": ["IMAGE"]}
                        )
                    except (TypeError, AttributeError):
                        response = self.gemini_client.models.generate_content(
                            model=self.generation_model, contents=[enhanced_prompt]
                        )

                self.generation_limiter.record_request()

                if hasattr(response, 'parts') and response.parts:
                    for part in response.parts:
                        if hasattr(part, 'inline_data') and part.inline_data is not None:
                            image = part.as_image()
                            output_path.parent.mkdir(parents=True, exist_ok=True)
                            image.save(str(output_path))
                            return True

                print(f"    ✗ Gemini response missing image data")
                return False

            except Exception as error:
                error_str = str(error).lower()
                error_msg = str(error)
                if "content_policy" in error_msg or "safety" in error_str:
                    print(f"    ✗ Content policy violation - prompt rejected")
                    return False
                if "rate limit" in error_str or "429" in error_str or "quota" in error_str:
                    if attempt < max_retries - 1:
                        wait_time = retry_delay * (2 ** attempt)
                        print(f"    ⚠ Rate limit hit, waiting {wait_time:.1f}s before retry")
                        time.sleep(wait_time)
                        self.generation_limiter.wait_if_needed()
                        continue
                    print(f"    ✗ Rate limit exceeded")
                    return False
                print(f"    ✗ Gemini API error: {error_msg[:200]}")
                return False

        return False

    def variation_to_filename(self, attributes: VariationAttributes) -> str:
        """Convert variation attributes to filename."""
        color_snake = attributes.color.lower().replace(" ", "_")
        pattern_snake = attributes.pattern.lower().replace(" ", "_")
        parts = [color_snake]
        if pattern_snake != "solid":
            parts.append(f"with_{pattern_snake}")
        return "_".join(parts) + ".png"

    def generate_from_selection(
        self,
        category: str,
        sub_category: str,
        item_type: str,
        color: str,
        pattern: str = "Solid",
        fit: str = "Regular",
        texture: Optional[str] = None,
        output_path: Optional[str] = None,
        item_prompts_path: Optional[str] = None,
        print_prompt: bool = False,
        save_prompt_path: Optional[str] = None,
    ) -> str:
        """Generate image from category, subcategory, item type, and variation. No template required."""
        color, pattern = validate_variation_attributes(color, pattern)
        if not is_valid_color(color.lower()):
            raise ValueError(f"Invalid color: {color}. Use colors from constants.py")
        if not is_valid_pattern(pattern.lower()):
            pattern = "Solid"

        print(f"\nGenerating: {item_type} ({category} > {sub_category})")
        print(f"  Variation: {color} {pattern}" + (f" {texture}" if texture else ""))

        base_prompt = self.generate_base_prompt_from_taxonomy(
            category, sub_category, item_type, item_prompts_path
        )

        attrs = VariationAttributes(color=color, pattern=pattern, fit=fit, texture=texture)
        specific_prompt = self.reconstruct_prompt_with_requirements(
            base_prompt, color, pattern, fit, texture, item_type, is_custom=False
        )

        category_snake = category.lower().replace(" ", "_")
        sub_category_snake = sub_category.lower().replace(" ", "_")
        item_name_snake = item_type.lower().replace(" ", "_").replace("-", "_")

        if output_path:
            out_path = Path(output_path)
        else:
            filename = self.variation_to_filename(attrs)
            out_path = self.generated_dir / category_snake / sub_category_snake / item_name_snake / filename

        out_path.parent.mkdir(parents=True, exist_ok=True)

        if print_prompt:
            print(f"\n  --- PROMPT SENT TO GEMINI ---")
            print(specific_prompt)
            print(f"  --- END PROMPT ---\n")
        if save_prompt_path:
            Path(save_prompt_path).write_text(specific_prompt, encoding="utf-8")
            print(f"  Prompt saved to: {save_prompt_path}")

        print(f"  Generating image...")
        success = self.generate_image_variation(specific_prompt, out_path, is_custom=False)

        if not success:
            raise ValueError("Image generation failed")

        print(f"  ✓ Saved: {out_path}")
        return str(out_path)
