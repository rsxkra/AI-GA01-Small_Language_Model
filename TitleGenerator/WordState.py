import random as rand

class WordState:
    """
    Helper class representing a word and all its next words and frequencies.
    """
    def __init__(self):
        self._next_words: dict[str, int] = {} # A dict with all the next words and their frequencies.
        
    def add_next_word(self, next_word):
        """Introduces a new next word to the current word.
        If the word already exists in the dict, its count is incremented."""
        if not next_word:
            return
        self._next_words[next_word] = self._next_words.get(next_word, 0) + 1
            
    def has_next(self):
        """True if there are any more words following this one."""
        return bool(self._next_words)
        
    def get_next(self):
        """Returns a random next word based on probability (weighted by frequency)."""
        if not self._next_words:
            return None

        # Weighted sampling:
        total = sum(self._next_words.values())
        r = rand.random() * total  # r in [0, total)
        cumulative = 0.0
        for word, count in self._next_words.items():
            cumulative += count
            if r < cumulative:
                return word

        # Fallback (shouldn't be reached, but guards against FP edge cases)
        return next(iter(self._next_words))

            