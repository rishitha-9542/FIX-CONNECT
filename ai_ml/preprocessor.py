"""
FIXCONNECT - Multilingual Text Preprocessor & Normalizer
Provides 100% offline, local NLP preprocessing for English, Telugu, and Hindi:
- Script detection (Latin, Telugu Unicode 0x0C00-0x0C7F, Devanagari Unicode 0x0900-0x097F)
- Punctuation stripping & whitespace normalization
- Multilingual tokenization preserving Indian script compound words
- Pure Python stopword filtering for English, Telugu, and Hindi (no internet downloads)
"""

import re
import unicodedata
from typing import List, Tuple

# Built-in English Stopwords
STOPWORDS_EN = {
    'i', 'me', 'my', 'myself', 'we', 'our', 'ours', 'ourselves', 'you', "you're",
    "you've", "you'll", "you'd", 'your', 'yours', 'yourself', 'yourselves', 'he',
    'him', 'his', 'himself', 'she', "she's", 'her', 'hers', 'herself', 'it', "it's",
    'its', 'itself', 'they', 'them', 'their', 'theirs', 'themselves', 'what', 'which',
    'who', 'whom', 'this', 'that', "that'll", 'these', 'those', 'am', 'is', 'are',
    'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had', 'having', 'do',
    'does', 'did', 'doing', 'a', 'an', 'the', 'and', 'but', 'if', 'or', 'because',
    'as', 'until', 'while', 'of', 'at', 'by', 'for', 'with', 'about', 'against',
    'between', 'into', 'through', 'during', 'before', 'after', 'above', 'below',
    'to', 'from', 'up', 'down', 'in', 'out', 'on', 'off', 'over', 'under', 'again',
    'further', 'then', 'once', 'here', 'there', 'when', 'where', 'why', 'how', 'all',
    'any', 'both', 'each', 'few', 'more', 'most', 'other', 'some', 'such', 'no',
    'nor', 'not', 'only', 'own', 'same', 'so', 'than', 'too', 'very', 's', 't',
    'can', 'will', 'just', 'don', "don't", 'should', "should've", 'now', 'd', 'll',
    'm', 'o', 're', 've', 'y', 'ain', 'aren', 'couldn', 'didn', 'doesn', 'hadn',
    'hasn', 'haven', 'isn', 'ma', 'mightn', 'mustn', 'needn', 'shan', 'shouldn',
    'wasn', 'weren', 'won', 'wouldn', 'please', 'sir', 'madam', 'facing', 'got',
    'help', 'urgent', 'kindly', 'today', 'yesterday'
}

# Built-in Telugu Stopwords
STOPWORDS_TE = {
    'నా', 'మా', 'మాకు', 'నాకు', 'మేము', 'నేను', 'నువ్వు', 'మీరు', 'ఆయన', 'ఆమె',
    'వారు', 'ఇది', 'అది', 'ఇవి', 'అవి', 'ఉంది', 'ఉన్నాయి', 'లేదు', 'లేవు', 'కాదు',
    'మరియు', 'కానీ', 'అయితే', 'లేదా', 'కోసం', 'నుండి', 'లో', 'పై', 'క్రింద',
    'దగ్గర', 'ఇక్కడ', 'అక్కడ', 'ఎప్పుడు', 'ఎక్కడ', 'ఎందుకు', 'ఎలా', 'చాలా',
    'కొంచెం', 'అన్నీ', 'ఏమి', 'ఒక', 'ఈ', 'ఆ', 'దయచేసి', 'చూడండి', 'సార్'
}

# Built-in Hindi Stopwords
STOPWORDS_HI = {
    'मैं', 'मुझे', 'मेरा', 'हम', 'हमारा', 'तू', 'तुम', 'तुम्हारा', 'आप', 'आपका',
    'वह', 'उसका', 'वे', 'उनका', 'यह', 'इसका', 'ये', 'इनका', 'है', 'हैं', 'था',
    'थी', 'थे', 'होगा', 'होगी', 'होंगे', 'हो', 'रहा', 'रही', 'रहे', 'कर', 'करता',
    'करती', 'करते', 'करना', 'और', 'लेकिन', 'किंतु', 'परंतु', 'या', 'अथवा', 'के',
    'लिए', 'से', 'में', 'पर', 'ऊपर', 'नीचे', 'पास', 'यहाँ', 'वहाँ', 'कब', 'कहाँ',
    'क्यों', 'कैसे', 'बहुत', 'थोड़ा', 'सब', 'कुछ', 'क्या', 'एक', 'यह', 'वह',
    'कृपया', 'देखें', 'सर', 'जी'
}


class MultilingualPreprocessor:
    """Performs language detection, normalization, and tokenization."""

    @staticmethod
    def detect_language(text: str) -> str:
        """
        Detects primary script in the input text:
        - 'te' for Telugu (Unicode 0x0C00 - 0x0C7F)
        - 'hi' for Hindi / Devanagari (Unicode 0x0900 - 0x097F)
        - 'en' for English / Latin default
        """
        if not text or not isinstance(text, str):
            return 'en'

        te_count = sum(1 for c in text if 0x0C00 <= ord(c) <= 0x0C7F)
        hi_count = sum(1 for c in text if 0x0900 <= ord(c) <= 0x097F)
        total_alpha = sum(1 for c in text if c.isalpha())

        if total_alpha == 0:
            return 'en'

        if te_count > hi_count and te_count >= 2:
            return 'te'
        elif hi_count > te_count and hi_count >= 2:
            return 'hi'
        return 'en'

    @staticmethod
    def clean_text(text: str) -> str:
        """Normalizes unicode characters, lowercases Latin text, and removes noise."""
        if not text:
            return ""
        # Unicode NFKC normalization
        normalized = unicodedata.normalize('NFKC', str(text))
        # Keep letters, numbers, spaces, and Indian script characters
        cleaned = re.sub(r'[^\w\s\u0900-\u097F\u0C00-\u0C7F]', ' ', normalized)
        # Collapse multiple spaces
        cleaned = re.sub(r'\s+', ' ', cleaned).strip().lower()
        return cleaned

    @classmethod
    def tokenize(cls, text: str, remove_stopwords: bool = True) -> List[str]:
        """
        Splits text into tokens and filters stopwords according to detected script.
        """
        cleaned = cls.clean_text(text)
        if not cleaned:
            return []

        lang = cls.detect_language(text)
        tokens = cleaned.split()

        if not remove_stopwords:
            return tokens

        if lang == 'te':
            return [t for t in tokens if t not in STOPWORDS_TE and len(t) > 1]
        elif lang == 'hi':
            return [t for t in tokens if t not in STOPWORDS_HI and len(t) > 1]
        else:
            return [t for t in tokens if t not in STOPWORDS_EN and len(t) > 1]

    @classmethod
    def preprocess_pipeline(cls, text: str) -> str:
        """
        Unified preprocessing string for Scikit-Learn TF-IDF vectorizer.
        Returns cleaned, stopword-filtered string.
        """
        tokens = cls.tokenize(text, remove_stopwords=True)
        return " ".join(tokens)
