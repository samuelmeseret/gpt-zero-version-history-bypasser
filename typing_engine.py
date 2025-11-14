"""
Typing Engine for realistic human-like typing simulation.
Uses pynput to inject keystrokes with natural variations, typos, and pauses.
"""

import time
import random
from typing import Optional, Callable, List
from pynput.keyboard import Controller, Key
import threading


class TypingEngine:
    """Simulates realistic human typing with errors, pauses, and corrections."""

    # Keyboard adjacency map for realistic typos
    ADJACENT_KEYS = {
        'a': ['s', 'q', 'w', 'z'],
        'b': ['v', 'g', 'h', 'n'],
        'c': ['x', 'd', 'f', 'v'],
        'd': ['s', 'e', 'r', 'f', 'c', 'x'],
        'e': ['w', 'r', 'd', 's'],
        'f': ['d', 'r', 't', 'g', 'v', 'c'],
        'g': ['f', 't', 'y', 'h', 'b', 'v'],
        'h': ['g', 'y', 'u', 'j', 'n', 'b'],
        'i': ['u', 'o', 'k', 'j'],
        'j': ['h', 'u', 'i', 'k', 'n', 'm'],
        'k': ['j', 'i', 'o', 'l', 'm'],
        'l': ['k', 'o', 'p'],
        'm': ['n', 'j', 'k'],
        'n': ['b', 'h', 'j', 'm'],
        'o': ['i', 'p', 'l', 'k'],
        'p': ['o', 'l'],
        'q': ['w', 'a'],
        'r': ['e', 't', 'f', 'd'],
        's': ['a', 'w', 'e', 'd', 'x', 'z'],
        't': ['r', 'y', 'g', 'f'],
        'u': ['y', 'i', 'j', 'h'],
        'v': ['c', 'f', 'g', 'b'],
        'w': ['q', 'e', 's', 'a'],
        'x': ['z', 's', 'd', 'c'],
        'y': ['t', 'u', 'h', 'g'],
        'z': ['a', 's', 'x'],
    }

    def __init__(
        self,
        wpm: int = 120,
        pause_range: tuple[float, float] = (0.5, 2.0),
        typo_probability: float = 0.20,
        deletion_probability: float = 0.10,
        flow_variability: float = 0.35,
        micro_pause_chance: float = 0.25,
        burst_length_range: tuple[int, int] = (12, 28)
    ):
        """
        Initialize the typing engine.

        Args:
            wpm: Words per minute typing speed (50-200)
            pause_range: Min and max random pause duration in seconds
            typo_probability: Probability of making a typo (0.0-1.0)
            deletion_probability: Probability of deleting and retyping (0.0-1.0)
            flow_variability: Magnitude of slow/fast drift in the typing flow
            micro_pause_chance: Likelihood of short "breather" pauses between bursts
            burst_length_range: Range of characters between breather opportunities
        """
        self.wpm = max(50, min(200, wpm))
        self.pause_range = pause_range
        self.typo_probability = typo_probability
        self.deletion_probability = deletion_probability
        self.flow_variability = max(0.0, min(0.8, flow_variability))
        self.micro_pause_chance = max(0.0, min(1.0, micro_pause_chance))

        burst_min = max(4, burst_length_range[0])
        burst_max = max(burst_min + 1, burst_length_range[1])
        self.burst_length_range = (burst_min, burst_max)

        self.keyboard = Controller()
        self._stop_flag = False
        self._is_typing = False

        # Calculate base delay from WPM (average word = 5 chars)
        chars_per_second = (self.wpm * 5) / 60
        self.base_delay = 1.0 / chars_per_second

        self._flow_multiplier = 1.0
        self._flow_target = 1.0
        self._flow_segment_remaining = 0
        self._burst_remaining = random.randint(*self.burst_length_range)

    def stop(self):
        """Signal the typing engine to stop."""
        self._stop_flag = True

    def is_typing(self) -> bool:
        """Check if currently typing."""
        return self._is_typing

    def type_text(
        self,
        text: str,
        progress_callback: Optional[Callable[[int, int], None]] = None,
        status_callback: Optional[Callable[[str], None]] = None
    ) -> bool:
        """
        Type the given text with human-like behavior.

        Args:
            text: Text to type
            progress_callback: Optional callback(current_char, total_chars)
            status_callback: Optional callback(status_message)

        Returns:
            True if completed successfully, False if stopped
        """
        self._is_typing = True
        self._stop_flag = False
        self._reset_flow_state()

        try:
            total_chars = len(text)
            chars_typed = 0

            # Track when to inject random pauses
            pause_points = self._generate_pause_points(text)

            for i, char in enumerate(text):
                if self._stop_flag:
                    if status_callback:
                        status_callback("Stopped by user")
                    return False

                # Maybe make a typo
                if self._should_make_typo(char):
                    self._type_with_typo(char)
                else:
                    self._type_single_char(char)

                chars_typed += 1

                # Update progress
                if progress_callback:
                    progress_callback(chars_typed, total_chars)

                # Random pause at designated points
                just_had_pause = False
                if i in pause_points:
                    pause_duration = random.uniform(*self.pause_range)
                    if status_callback:
                        status_callback(f"Pausing ({pause_duration:.1f}s)...")
                    time.sleep(pause_duration)
                    just_had_pause = True

                self._maybe_micro_pause(just_had_pause, status_callback)

                # Calculate delay based on character type
                delay = self._get_char_delay(char, text, i)
                time.sleep(delay)

            if status_callback:
                status_callback("Typing complete")
            return True

        finally:
            self._is_typing = False

    def type_with_deletion(
        self,
        text: str,
        completion_percentage: float = 1.0,
        progress_callback: Optional[Callable[[int, int], None]] = None,
        status_callback: Optional[Callable[[str], None]] = None
    ) -> bool:
        """
        Type text, then randomly delete and retype portions.

        Args:
            text: Text to type
            completion_percentage: How much of the text to complete (0.0-1.0)
            progress_callback: Optional progress callback
            status_callback: Optional status callback

        Returns:
            True if completed, False if stopped
        """
        chars_to_type = int(len(text) * completion_percentage)
        partial_text = text[:chars_to_type]

        # Type the text
        success = self.type_text(partial_text, progress_callback, status_callback)
        if not success or self._stop_flag:
            return False

        # Maybe delete and retype a portion
        if random.random() < self.deletion_probability and len(partial_text) > 20:
            # Delete last 5-15 words
            words = partial_text.split()
            if len(words) > 5:
                delete_word_count = random.randint(5, min(15, len(words)))
                chars_to_delete = sum(len(w) + 1 for w in words[-delete_word_count:])

                if status_callback:
                    status_callback(f"Deleting and retyping...")

                # Delete characters
                for _ in range(chars_to_delete):
                    if self._stop_flag:
                        return False
                    self.keyboard.press(Key.backspace)
                    time.sleep(self.base_delay * random.uniform(0.25, 0.55))
                    self.keyboard.release(Key.backspace)
                    time.sleep(self.base_delay * random.uniform(0.35, 0.7))

                # Pause before retyping
                time.sleep(random.uniform(0.5, 1.5))

                # Retype differently (simulate thinking)
                deleted_portion = ' '.join(words[-delete_word_count:])
                self.type_text(deleted_portion, progress_callback, status_callback)

        return True

    def delete_all_text(
        self,
        estimated_length: int,
        status_callback: Optional[Callable[[str], None]] = None
    ) -> bool:
        """
        Delete all typed text with realistic timing.

        Args:
            estimated_length: Estimated number of characters to delete
            status_callback: Optional status callback

        Returns:
            True if completed, False if stopped
        """
        if status_callback:
            status_callback("Deleting text...")

        # Use Ctrl+A to select all, then delete
        self.keyboard.press(Key.ctrl)
        self.keyboard.press('a')
        time.sleep(0.05)
        self.keyboard.release('a')
        self.keyboard.release(Key.ctrl)
        time.sleep(0.1)

        self.keyboard.press(Key.backspace)
        self.keyboard.release(Key.backspace)
        time.sleep(0.2)

        return not self._stop_flag

    def _type_single_char(self, char: str):
        """Type a single character."""
        try:
            self.keyboard.type(char)
        except Exception as e:
            # Fallback for special characters
            print(f"Warning: Could not type character '{char}': {e}")

    def _type_with_typo(self, intended_char: str):
        """Type a character with a typo, then correct it with varied timing."""
        typo_char = self._get_typo_char(intended_char)

        # Type the wrong character
        self._type_single_char(typo_char)
        notice_delay = self.base_delay * random.uniform(0.5, 1.6)
        notice_delay += random.uniform(0.02, 0.12)
        if random.random() < 0.35:
            notice_delay += random.uniform(0.05, 0.25)
        time.sleep(notice_delay)

        # Correct at a human pace (press, hesitate, release)
        self.keyboard.press(Key.backspace)
        time.sleep(self.base_delay * random.uniform(0.25, 0.7))
        self.keyboard.release(Key.backspace)
        if random.random() < 0.4:
            time.sleep(random.uniform(0.05, 0.18))

        correction_delay = self.base_delay * random.uniform(0.6, 1.5)
        correction_delay += random.uniform(0.01, 0.12)
        time.sleep(correction_delay)

        self._type_single_char(intended_char)
        if random.random() < 0.25:
            time.sleep(self.base_delay * random.uniform(0.3, 0.7))

    def _reset_flow_state(self):
        """Reset flow and burst timing between typing sessions."""
        self._flow_multiplier = 1.0
        self._flow_target = 1.0
        self._flow_segment_remaining = 0
        self._burst_remaining = random.randint(*self.burst_length_range)

    def _update_flow_state(self) -> float:
        """Slowly drift typing speed up/down to mimic natural tempo changes."""
        if self.flow_variability <= 0.0:
            return 1.0

        if self._flow_segment_remaining <= 0:
            drift = random.uniform(-self.flow_variability, self.flow_variability)
            self._flow_target = max(0.65, min(1.4, 1.0 + drift))
            self._flow_segment_remaining = random.randint(12, 40)

        easing = random.uniform(0.08, 0.18)
        self._flow_multiplier += (self._flow_target - self._flow_multiplier) * easing
        self._flow_segment_remaining -= 1

        return max(0.6, min(1.5, self._flow_multiplier))

    def _maybe_micro_pause(
        self,
        recent_pause: bool = False,
        status_callback: Optional[Callable[[str], None]] = None
    ):
        """
        Inject short breathers between bursts of characters.

        Args:
            recent_pause: True if a larger pause just occurred
            status_callback: Optional callback for status updates
        """
        if self.micro_pause_chance <= 0:
            return

        self._burst_remaining -= 1
        if self._burst_remaining > 0:
            return

        self._burst_remaining = random.randint(*self.burst_length_range)
        if recent_pause or random.random() > self.micro_pause_chance:
            return

        pause = random.uniform(0.12, 0.35) + random.uniform(0.0, self.base_delay * 0.6)
        if status_callback and random.random() < 0.12:
            status_callback("Taking a quick breath...")
        time.sleep(pause)

    def _get_typo_char(self, char: str) -> str:
        """Get a realistic typo character (adjacent key)."""
        char_lower = char.lower()
        if char_lower in self.ADJACENT_KEYS:
            typo = random.choice(self.ADJACENT_KEYS[char_lower])
            # Preserve case
            return typo.upper() if char.isupper() else typo
        return char

    def _should_make_typo(self, char: str) -> bool:
        """Determine if a typo should be made for this character."""
        # Don't make typos on spaces or special characters
        if not char.isalpha():
            return False

        # Only make typos if we have adjacent keys defined
        if char.lower() not in self.ADJACENT_KEYS:
            return False

        return random.random() < self.typo_probability

    def _get_char_delay(self, char: str, text: str, index: int) -> float:
        """
        Calculate delay after typing a character.

        Args:
            char: The character just typed
            text: Full text being typed
            index: Current position in text

        Returns:
            Delay in seconds
        """
        delay = self.base_delay * self._update_flow_state()

        # Longer pause for punctuation
        if char in '.,!?;:':
            delay *= random.uniform(2.0, 3.0)
        # Moderate pause for spaces (word boundaries)
        elif char.isspace():
            delay *= random.uniform(1.3, 1.7)
        # Natural variation for letters
        else:
            delay *= random.uniform(0.8, 1.2)

        # Extra pause after sentence endings
        if char in '.!?' and index < len(text) - 1:
            delay += random.uniform(0.2, 0.5)

        if self._should_hesitate(text, index):
            delay += random.uniform(0.08, 0.22)

        return delay

    def _should_hesitate(self, text: str, index: int) -> bool:
        """Determine if an extra hesitation pause makes sense."""
        if index >= len(text) - 1:
            return False

        next_char = text[index + 1]

        # Breath before hitting enter/newline or quotes
        if next_char == '\n' or next_char in '"\'':
            return True

        # Slight hesitation before dashes or parentheses
        if next_char in '-()':
            return True

        # Pause before long words to simulate thinking
        if text[index].isspace():
            word_len = 0
            j = index + 1
            while j < len(text) and text[j].isalpha():
                word_len += 1
                if word_len >= 9:
                    return True
                j += 1

        return False

    def _generate_pause_points(self, text: str) -> set:
        """
        Generate random positions in text where longer pauses occur.

        Args:
            text: The text being typed

        Returns:
            Set of character indices where pauses should occur
        """
        # Create 2-3 random pause points per paragraph
        paragraphs = text.split('\n')
        pause_points = set()

        current_pos = 0
        for para in paragraphs:
            if len(para) > 50:  # Only add pauses to substantial paragraphs
                # 2-3 pauses per paragraph
                num_pauses = random.randint(2, 3)
                para_len = len(para)

                for _ in range(num_pauses):
                    # Random position in middle 60% of paragraph
                    relative_pos = int(para_len * random.uniform(0.2, 0.8))
                    pause_points.add(current_pos + relative_pos)

            current_pos += len(para) + 1  # +1 for newline

        return pause_points


class TypingSequenceController:
    """Controls the multi-phase typing sequence with AI variations."""

    def __init__(
        self,
        engine: TypingEngine,
        original_text: str,
        variations: List[str]
    ):
        """
        Initialize the sequence controller.

        Args:
            engine: TypingEngine instance
            original_text: Original user text
            variations: List of AI-generated variations
        """
        self.engine = engine
        self.original_text = original_text
        self.variations = variations
        self._stop_requested = False

    def _should_stop(self) -> bool:
        """Check whether a stop has been requested."""
        return self._stop_requested or self.engine._stop_flag

    def _sleep_with_checks(self, duration: float, check_interval: float = 0.1) -> bool:
        """
        Sleep in short intervals so stop requests are honored quickly.

        Returns:
            True if the full duration elapsed without interruption.
        """
        if duration <= 0:
            return True

        end_time = time.time() + duration
        while time.time() < end_time:
            if self._should_stop():
                return False
            time.sleep(min(check_interval, end_time - time.time()))
        return True

    def execute_sequence(
        self,
        progress_callback: Optional[Callable[[int, int, str], None]] = None,
        status_callback: Optional[Callable[[str], None]] = None
    ) -> bool:
        """
        Execute the complete 5-phase typing sequence.

        Args:
            progress_callback: Callback(current_phase, total_phases, phase_name)
            status_callback: Callback(status_message)

        Returns:
            True if completed, False if stopped
        """
        total_phases = 5

        # Phase 1: Type first variation completely
        if progress_callback:
            progress_callback(1, total_phases, "Typing variation #1")
        if status_callback:
            status_callback("Phase 1: Typing first variation...")

        if not self.variations:
            if status_callback:
                status_callback("Error: No variations available")
            return False

        if self._should_stop():
            return False

        variation1 = self.variations[0] if len(self.variations) > 0 else self.original_text
        if not self.engine.type_text(variation1, status_callback=status_callback):
            return False

        if self._should_stop():
            return False

        # Phase 2: Delete all, pause
        if progress_callback:
            progress_callback(2, total_phases, "Deleting and pausing")
        if status_callback:
            status_callback("Phase 2: Deleting all text...")

        if not self._sleep_with_checks(random.uniform(0.5, 1.0), 0.05):
            return False
        if not self.engine.delete_all_text(len(variation1), status_callback):
            return False

        # Pause before next variation (thinking moment)
        pause_duration = random.uniform(1.0, 2.0)
        if status_callback:
            status_callback(f"Thinking... ({pause_duration:.1f}s)")
        if not self._sleep_with_checks(pause_duration, 0.08):
            return False

        # Phase 3: Type variation #2 to 60-80%
        if progress_callback:
            progress_callback(3, total_phases, "Typing variation #2 partially")
        if status_callback:
            status_callback("Phase 3: Typing second variation...")

        variation2 = self.variations[1] if len(self.variations) > 1 else variation1
        completion_pct = random.uniform(0.6, 0.8)
        if not self.engine.type_with_deletion(
            variation2,
            completion_pct,
            status_callback=status_callback
        ):
            return False

        if self._should_stop():
            return False

        # Phase 4: Delete to 40%, continue with variation #3
        if progress_callback:
            progress_callback(4, total_phases, "Partial delete and variation #3")
        if status_callback:
            status_callback("Phase 4: Deleting partially...")

        # Delete back to 40%
        chars_typed = int(len(variation2) * completion_pct)
        chars_to_delete = int(chars_typed * 0.6)  # Delete 60%, leaving 40%

        for _ in range(chars_to_delete):
            if self._should_stop():
                return False
            self.engine.keyboard.press(Key.backspace)
            self.engine.keyboard.release(Key.backspace)
            if not self._sleep_with_checks(
                self.engine.base_delay * random.uniform(0.35, 0.65),
                0.04
            ):
                return False

        if not self._sleep_with_checks(random.uniform(0.5, 1.0), 0.07):
            return False

        # Type variation #3 from the 40% point
        variation3 = self.variations[2] if len(self.variations) > 2 else variation2
        remaining_text = variation3[int(len(variation3) * 0.4):]
        if not self.engine.type_text(remaining_text, status_callback=status_callback):
            return False

        if self._should_stop():
            return False

        # Phase 5: Complete restart - delete all, long pause, type original
        if progress_callback:
            progress_callback(5, total_phases, "Final version")
        if status_callback:
            status_callback("Phase 5: Complete restart...")

        if not self._sleep_with_checks(random.uniform(0.8, 1.5), 0.05):
            return False
        if not self.engine.delete_all_text(len(variation3), status_callback):
            return False

        # Longer thinking pause before final version
        final_pause = random.uniform(2.0, 3.5)
        if status_callback:
            status_callback(f"Final pause... ({final_pause:.1f}s)")
        if not self._sleep_with_checks(final_pause, 0.1):
            return False

        # Type the original text (perfect version)
        if status_callback:
            status_callback("Typing final version (original text)...")

        if not self.engine.type_text(self.original_text, status_callback=status_callback):
            return False

        if self._should_stop():
            return False

        if status_callback:
            status_callback("Complete! ✓")

        return True

    def stop(self):
        """Stop the sequence execution."""
        self._stop_requested = True
        self.engine.stop()
