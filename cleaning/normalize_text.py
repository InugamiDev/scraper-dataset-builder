#!/usr/bin/env python3
"""
Text normalization module for Vietnamese legal documents.

This module provides functions to clean raw legal text files, removing boilerplate,
normalizing whitespace/unicode, and splitting documents into articles.
"""

import re
import unicodedata
import argparse
import logging
from pathlib import Path
from typing import List

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Project directories
PROJECT_ROOT = Path(__file__).parent.parent
RAW_DIR = PROJECT_ROOT / "raw"
CLEAN_DIR = PROJECT_ROOT / "clean"

# Boilerplate patterns to remove (Vietnamese government document headers)
BOILERPLATE_PATTERNS = [
    # National header
    r'CỘNG\s*HÒA\s*XÃ\s*HỘI\s*CHỦ\s*NGHĨA\s*VIỆT\s*NAM',
    r'SOCIALIST\s*REPUBLIC\s*OF\s*VIET\s*NAM',
    # Independence slogan
    r'Độc\s*lập\s*[-–—]\s*Tự\s*do\s*[-–—]\s*Hạnh\s*phúc',
    r'Independence\s*[-–—]\s*Freedom\s*[-–—]\s*Happiness',
    # Document number pattern
    r'^Số:\s*[\d/\-]+[A-Za-z\-/]+',
    r'^Số:\s*\d+/\d+/[A-Z\-]+',
    # Date header pattern (Vietnamese)
    r'(Hà\s*Nội|TP\.?\s*Hồ\s*Chí\s*Minh|[A-Za-zÀ-ỹ\s]+),?\s*ngày\s*\d+\s*tháng\s*\d+\s*năm\s*\d+',
    # Issuing authority headers
    r'^QUỐC\s*HỘI\s*$',
    r'^CHÍNH\s*PHỦ\s*$',
    r'^THỦ\s*TƯỚNG\s*CHÍNH\s*PHỦ\s*$',
    r'^BỘ\s*[A-ZÀ-Ỹ\s]+$',
    # Signature blocks
    r'^\s*KT\.\s*[A-ZÀ-Ỹ\s]+',
    r'^\s*TM\.\s*[A-ZÀ-Ỹ\s]+',
    r'^\s*Q\.\s*[A-ZÀ-Ỹ\s]+',
    r'^Nơi\s*nhận:',
    r'^\s*[-–]\s*Như\s*trên',
    r'^\s*[-–]\s*Lưu:?\s*',
    # Common footer patterns
    r'^\s*Đã\s*ký\s*$',
    r'^\s*\(Đã\s*ký\)\s*$',
]

# Patterns for signature names (typically UPPERCASE Vietnamese names at end)
SIGNATURE_NAME_PATTERN = r'^[A-ZÀÁẠẢÃÂẦẤẬẨẪĂẰẮẶẲẴĐÈÉẸẺẼÊỀẾỆỂỄÌÍỊỈĨÒÓỌỎÕÔỒỐỘỔỖƠỜỚỢỞỠÙÚỤỦŨƯỪỨỰỬỮỲÝỴỶỸ\s]{5,50}$'


def normalize_unicode(text: str) -> str:
    """
    Normalize Unicode to NFC form for consistent Vietnamese text handling.

    Args:
        text: Input text

    Returns:
        NFC-normalized text
    """
    return unicodedata.normalize('NFC', text)


def remove_html_tags(text: str) -> str:
    """
    Remove any remaining HTML tags from text.

    Args:
        text: Input text possibly containing HTML

    Returns:
        Text with HTML tags removed
    """
    # Remove HTML tags
    text = re.sub(r'<[^>]+>', ' ', text)
    # Decode common HTML entities
    text = text.replace('&nbsp;', ' ')
    text = text.replace('&amp;', '&')
    text = text.replace('&lt;', '<')
    text = text.replace('&gt;', '>')
    text = text.replace('&quot;', '"')
    text = text.replace('&#39;', "'")
    return text


def remove_boilerplate(text: str) -> str:
    """
    Remove common government document boilerplate from Vietnamese legal text.

    Args:
        text: Input legal text

    Returns:
        Text with boilerplate removed
    """
    lines = text.split('\n')
    cleaned_lines = []

    for line in lines:
        stripped = line.strip()

        # Skip empty lines (will be normalized later)
        if not stripped:
            cleaned_lines.append('')
            continue

        # Check against boilerplate patterns
        is_boilerplate = False
        for pattern in BOILERPLATE_PATTERNS:
            if re.match(pattern, stripped, re.IGNORECASE | re.MULTILINE):
                is_boilerplate = True
                break

        # Check for signature names (ALL CAPS Vietnamese names)
        if re.match(SIGNATURE_NAME_PATTERN, stripped):
            is_boilerplate = True

        if not is_boilerplate:
            cleaned_lines.append(line)

    return '\n'.join(cleaned_lines)


def normalize_whitespace(text: str) -> str:
    """
    Normalize whitespace: multiple newlines to single, trim lines.

    Args:
        text: Input text

    Returns:
        Text with normalized whitespace
    """
    # Replace multiple spaces with single space
    text = re.sub(r'[ \t]+', ' ', text)

    # Normalize line endings
    text = text.replace('\r\n', '\n').replace('\r', '\n')

    # Replace 3+ consecutive newlines with 2
    text = re.sub(r'\n{3,}', '\n\n', text)

    # Strip whitespace from each line
    lines = [line.strip() for line in text.split('\n')]
    text = '\n'.join(lines)

    # Strip leading/trailing whitespace
    return text.strip()


def clean_legal_text(raw_text: str) -> str:
    """
    Clean raw legal text by removing boilerplate and normalizing.

    This function performs the following operations:
    1. Normalize Unicode to NFC
    2. Remove HTML tags
    3. Remove government document boilerplate
    4. Normalize whitespace

    Args:
        raw_text: Raw legal document text

    Returns:
        Cleaned and normalized text
    """
    # Step 1: Normalize Unicode
    text = normalize_unicode(raw_text)

    # Step 2: Remove HTML tags
    text = remove_html_tags(text)

    # Step 3: Remove boilerplate
    text = remove_boilerplate(text)

    # Step 4: Normalize whitespace
    text = normalize_whitespace(text)

    return text


def split_into_articles(clean_text: str) -> List[str]:
    """
    Split cleaned legal text into individual articles.

    Vietnamese legal documents are structured with "Điều X" (Article X) markers.
    This function splits the text at these markers.

    Args:
        clean_text: Cleaned legal document text

    Returns:
        List of article strings, or [clean_text] if no articles found
    """
    # Pattern to match article headers: "Điều 1", "Điều 2.", "Điều 10:", etc.
    article_pattern = r'^(Điều\s+\d+[.:]*\s*)'

    # Find all article positions
    lines = clean_text.split('\n')
    article_starts = []

    for i, line in enumerate(lines):
        if re.match(article_pattern, line.strip(), re.IGNORECASE):
            article_starts.append(i)

    # If no articles found, return the whole text
    if not article_starts:
        return [clean_text] if clean_text.strip() else []

    # Split into articles
    articles = []

    for i, start_idx in enumerate(article_starts):
        # End index is start of next article or end of document
        if i + 1 < len(article_starts):
            end_idx = article_starts[i + 1]
        else:
            end_idx = len(lines)

        article_lines = lines[start_idx:end_idx]
        article_text = '\n'.join(article_lines).strip()

        if article_text:
            articles.append(article_text)

    return articles


def split_into_clauses(article_text: str) -> List[str]:
    """
    Split an article into individual clauses (khoản).

    Vietnamese legal articles are often subdivided into numbered clauses.

    Args:
        article_text: Single article text

    Returns:
        List of clause strings
    """
    # Pattern for clause markers: "1.", "2.", etc. at start of line
    clause_pattern = r'^(\d+\.\s+)'

    lines = article_text.split('\n')
    clause_starts = [0]  # Include article header

    for i, line in enumerate(lines):
        if i > 0 and re.match(clause_pattern, line.strip()):
            clause_starts.append(i)

    # If only header (no numbered clauses), return as single item
    if len(clause_starts) == 1:
        return [article_text] if article_text.strip() else []

    # Split into clauses
    clauses = []

    for i, start_idx in enumerate(clause_starts):
        if i + 1 < len(clause_starts):
            end_idx = clause_starts[i + 1]
        else:
            end_idx = len(lines)

        clause_lines = lines[start_idx:end_idx]
        clause_text = '\n'.join(clause_lines).strip()

        if clause_text:
            clauses.append(clause_text)

    return clauses


def process_file(input_path: Path, output_path: Path) -> bool:
    """
    Process a single raw file: clean and save to output directory.

    Args:
        input_path: Path to raw input file
        output_path: Path to cleaned output file

    Returns:
        True if successful, False otherwise
    """
    try:
        # Read raw file
        with open(input_path, 'r', encoding='utf-8') as f:
            raw_text = f.read()

        # Clean the text
        clean_text = clean_legal_text(raw_text)

        # Skip if result is too short
        if len(clean_text) < 50:
            logger.warning(f"Skipping {input_path.name}: cleaned content too short")
            return False

        # Ensure output directory exists
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Write cleaned file
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(clean_text)

        logger.info(f"Cleaned: {input_path.name} -> {output_path.name} ({len(clean_text)} chars)")
        return True

    except Exception as e:
        logger.error(f"Error processing {input_path}: {e}")
        return False


def process_directory(source_name: str) -> tuple:
    """
    Process all files in a raw source directory (including subdirectories).

    Args:
        source_name: Name of the source (vbpl, moj, luatvietnam, toaan)

    Returns:
        Tuple of (success_count, fail_count)
    """
    raw_dir = RAW_DIR / source_name
    clean_dir = CLEAN_DIR / source_name

    if not raw_dir.exists():
        logger.warning(f"Source directory does not exist: {raw_dir}")
        return 0, 0

    success = 0
    fail = 0

    # Use recursive glob to find .txt files in subdirectories too
    for raw_file in raw_dir.glob('**/*.txt'):
        output_file = clean_dir / raw_file.name

        if process_file(raw_file, output_file):
            success += 1
        else:
            fail += 1

    return success, fail


def main():
    """Main entry point for text normalization CLI."""
    parser = argparse.ArgumentParser(
        description='Clean and normalize Vietnamese legal documents'
    )
    parser.add_argument(
        '--source',
        choices=['vbpl', 'moj', 'luatvietnam', 'toaan', 'all'],
        default='all',
        help='Source to process (default: all)'
    )
    parser.add_argument(
        '--input',
        type=Path,
        help='Process a single input file'
    )
    parser.add_argument(
        '--output',
        type=Path,
        help='Output file path (required if --input is specified)'
    )

    args = parser.parse_args()

    # Single file mode
    if args.input:
        if not args.output:
            args.output = CLEAN_DIR / args.input.name
        success = process_file(args.input, args.output)
        return 0 if success else 1

    # Batch mode
    sources = ['vbpl', 'moj', 'luatvietnam', 'toaan'] if args.source == 'all' else [args.source]

    total_success = 0
    total_fail = 0

    for source in sources:
        logger.info(f"Processing source: {source}")
        success, fail = process_directory(source)
        total_success += success
        total_fail += fail
        logger.info(f"  {source}: {success} succeeded, {fail} failed")

    logger.info(f"Total: {total_success} succeeded, {total_fail} failed")
    logger.info(f"Cleaned files saved to: {CLEAN_DIR}")

    return 0


if __name__ == "__main__":
    exit(main())
