"""
AI Text Generator for creating realistic text variations.
Uses Google's Gemini 2.0 Flash API to generate diverse variations of input text.
"""

import google.generativeai as genai
from typing import List, Optional
import time
import random


class AITextGenerator:
    """Generates text variations using Google Gemini 2.0 Flash API."""

    def __init__(self, api_key: str):
        """
        Initialize the AI text generator.

        Args:
            api_key: Google Gemini API key

        Raises:
            ValueError: If API key is invalid or empty
        """
        if not api_key or len(api_key) < 20:
            raise ValueError("Invalid API key provided")

        try:
            genai.configure(api_key=api_key)
            self.model = genai.GenerativeModel('gemini-2.0-flash')
            self._api_key = api_key
        except Exception as e:
            raise ValueError(f"Failed to initialize Gemini API: {e}")

    def generate_variations(
        self,
        original_text: str,
        num_variations: int = 3,
        max_retries: int = 3
    ) -> List[str]:
        """
        Generate variations of the input text.

        Args:
            original_text: The text to create variations from
            num_variations: Number of variations to generate (1-5)
            max_retries: Maximum retry attempts on failure

        Returns:
            List of text variations (may be fewer than requested if API fails)

        Raises:
            ValueError: If original_text is empty or num_variations is invalid
        """
        if not original_text or not original_text.strip():
            raise ValueError("Original text cannot be empty")

        if num_variations < 1 or num_variations > 5:
            raise ValueError("Number of variations must be between 1 and 5")

        # Craft a detailed prompt for high-quality variations
        prompt = self._create_variation_prompt(original_text, num_variations)

        variations = []
        for attempt in range(max_retries):
            try:
                response = self.model.generate_content(
                    prompt,
                    generation_config=genai.types.GenerationConfig(
                        temperature=0.9,  # Higher for more creativity
                        top_p=0.95,
                        top_k=40,
                        max_output_tokens=2048,
                    )
                )

                # Parse the response to extract variations
                variations = self._parse_variations(response.text, num_variations)

                if variations:
                    return variations

                # If parsing failed, retry
                print(f"Attempt {attempt + 1}: Failed to parse variations, retrying...")
                time.sleep(1)

            except Exception as e:
                print(f"Attempt {attempt + 1}: API error: {e}")
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)  # Exponential backoff
                else:
                    # On final failure, return fallback variations
                    return self._create_fallback_variations(original_text, num_variations)

        return self._create_fallback_variations(original_text, num_variations)

    def _create_variation_prompt(self, original_text: str, num_variations: int) -> str:
        """
        Create a detailed prompt for generating text variations.

        Args:
            original_text: The original text
            num_variations: Number of variations needed

        Returns:
            Formatted prompt string
        """
        prompt = f"""You are a skilled writer creating variations of a text. Your task is to generate {num_variations} different versions of the following text. Each variation should:

1. Maintain the EXACT same core meaning and message
2. Use different sentence structures and word choices
3. Vary in tone (e.g., one formal, one casual, one neutral)
4. Be approximately the same length (±20%)
5. Sound natural and human-written

Original text:
{original_text}

Please provide {num_variations} variations, each clearly separated by "---VARIATION---" on its own line.

Format your response exactly like this:
---VARIATION---
[First variation here]
---VARIATION---
[Second variation here]
---VARIATION---
[Third variation here]
(and so on...)

Begin generating variations now:"""

        return prompt

    def _parse_variations(self, response_text: str, expected_count: int) -> List[str]:
        """
        Parse variations from the API response.

        Args:
            response_text: Raw response from Gemini API
            expected_count: Expected number of variations

        Returns:
            List of parsed variations
        """
        # Split by the delimiter
        parts = response_text.split("---VARIATION---")

        # Filter out empty parts and clean up
        variations = []
        for part in parts:
            cleaned = part.strip()
            if cleaned and len(cleaned) > 20:  # Ignore very short fragments
                # Remove any leading/trailing quotes or markers
                cleaned = cleaned.strip('"\'`')
                variations.append(cleaned)

        # Return up to the expected count
        return variations[:expected_count]

    def _create_fallback_variations(
        self,
        original_text: str,
        num_variations: int
    ) -> List[str]:
        """
        Create simple fallback variations if API fails.
        Uses basic text manipulation techniques.

        Args:
            original_text: The original text
            num_variations: Number of variations to create

        Returns:
            List of fallback variations
        """
        variations = []

        # Variation 1: Add introductory phrase
        if num_variations >= 1:
            intros = [
                "To put it simply, ",
                "In essence, ",
                "Essentially, ",
                "Fundamentally, ",
                "At its core, "
            ]
            var1 = random.choice(intros) + original_text[0].lower() + original_text[1:]
            variations.append(var1)

        # Variation 2: Add concluding phrase
        if num_variations >= 2:
            conclusions = [
                " This is a crucial point to consider.",
                " That's the essential message here.",
                " This remains an important consideration.",
                " These are key points to remember.",
                " This understanding is fundamental."
            ]
            var2 = original_text + random.choice(conclusions)
            variations.append(var2)

        # Variation 3: Rephrase with synonyms (simple version)
        if num_variations >= 3:
            var3 = original_text.replace(" is ", " represents ")
            var3 = var3.replace(" and ", " as well as ")
            var3 = var3.replace(" but ", " however ")
            var3 = var3.replace(" very ", " extremely ")
            if var3 != original_text:
                variations.append(var3)
            else:
                variations.append("It's important to note that " + original_text[0].lower() + original_text[1:])

        # Variation 4: Add context
        if num_variations >= 4:
            contexts = [
                "From a practical standpoint, ",
                "Looking at this objectively, ",
                "Considering the broader picture, ",
                "Taking everything into account, ",
                "When we examine this closely, "
            ]
            var4 = random.choice(contexts) + original_text[0].lower() + original_text[1:]
            variations.append(var4)

        # Variation 5: Simple rephrasing
        if num_variations >= 5:
            var5 = original_text.replace(".", " -").replace("!", ".")
            if var5 == original_text:
                var5 = "What we need to understand is that " + original_text[0].lower() + original_text[1:]
            variations.append(var5)

        return variations[:num_variations]

    def test_connection(self) -> tuple[bool, str]:
        """
        Test the API connection and key validity.

        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            # Try a simple generation to test the connection
            response = self.model.generate_content(
                "Say 'Hello' in one word.",
                generation_config=genai.types.GenerationConfig(
                    max_output_tokens=10,
                )
            )

            if response.text:
                return True, "API connection successful"
            else:
                return False, "API responded but returned empty content"

        except Exception as e:
            error_msg = str(e)
            if "API key not valid" in error_msg or "API_KEY_INVALID" in error_msg:
                return False, "Invalid API key. Please check your Gemini API key."
            elif "quota" in error_msg.lower() or "rate limit" in error_msg.lower():
                return False, "API quota exceeded or rate limit reached. Please try again later."
            elif "network" in error_msg.lower() or "connection" in error_msg.lower():
                return False, "Network error. Please check your internet connection."
            else:
                return False, f"API error: {error_msg}"


def validate_api_key_format(api_key: str) -> bool:
    """
    Validate the format of a Gemini API key.

    Args:
        api_key: The API key to validate

    Returns:
        True if format appears valid, False otherwise
    """
    if not api_key or not isinstance(api_key, str):
        return False

    # Remove whitespace
    api_key = api_key.strip()

    # Gemini API keys typically start with "AIza" and are 39 characters
    if api_key.startswith("AIza") and len(api_key) == 39:
        return True

    # Also accept longer keys (some API keys vary)
    if len(api_key) >= 30 and api_key.isalnum():
        return True

    return False
