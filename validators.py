"""Validation utilities for variation attributes"""

from constants import VALID_COLORS, VALID_PATTERNS


def is_valid_color(color: str) -> bool:
    """Check if a string is a valid color name"""
    if not color:
        return False
    color_lower = color.lower().strip()
    # Check if it's in our known colors
    if color_lower in VALID_COLORS:
        return True
    # Check if it contains color-like words
    color_keywords = ["blue", "red", "green", "yellow", "orange", "purple", 
                     "pink", "brown", "black", "white", "gray", "grey"]
    return any(keyword in color_lower for keyword in color_keywords)


def is_valid_pattern(pattern: str) -> bool:
    """Check if a string is a valid pattern name"""
    if not pattern:
        return False
    pattern_lower = pattern.lower().strip()
    return pattern_lower in VALID_PATTERNS


def validate_variation_attributes(color: str, pattern: str) -> tuple:
    """
    Validate and fix color/pattern attributes if they're swapped
    
    Returns:
        Tuple of (corrected_color, corrected_pattern)
    """
    color_lower = color.lower().strip() if color else ""
    pattern_lower = pattern.lower().strip() if pattern else ""
    
    # Check if color is actually a pattern
    if is_valid_pattern(color_lower) and not is_valid_color(color_lower):
        # Color field contains a pattern - swap them
        print(f"    ⚠ Warning: '{color}' appears to be a pattern, not a color. Swapping color and pattern fields.")
        return pattern, color
    
    # Check if pattern is actually a color
    if is_valid_color(pattern_lower) and not is_valid_pattern(pattern_lower):
        # Pattern field contains a color - swap them
        print(f"    ⚠ Warning: '{pattern}' appears to be a color, not a pattern. Swapping color and pattern fields.")
        return pattern, color
    
    # If both are invalid, try to infer
    if not is_valid_color(color_lower) and not is_valid_pattern(color_lower):
        # Color is invalid - check if pattern could be color
        if is_valid_color(pattern_lower):
            print(f"    ⚠ Warning: Invalid color '{color}'. Using pattern '{pattern}' as color and setting pattern to 'Solid'.")
            return pattern, "Solid"
    
    # Default: return as-is if both seem valid
    return color, pattern

