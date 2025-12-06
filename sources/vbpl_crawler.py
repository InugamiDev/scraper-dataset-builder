#!/usr/bin/env python3
"""
VBPL Comprehensive Crawler - Fetches ALL legal documents from vbpl.vn.

This crawler systematically downloads the entire Vietnamese national legal database.
As of Dec 2025: ~45,700+ documents available across 1,500+ pages.

Source: https://vbpl.vn (Vietnam National Legal Database)

Usage:
    # Crawl recent 2024-2025 documents
    python sources/vbpl_crawler.py --mode recent --max-pages 200

    # Crawl ALL documents (will take hours)
    python sources/vbpl_crawler.py --mode all

    # Crawl by year ranges (prioritizes recent)
    python sources/vbpl_crawler.py --mode by-year --max-pages 50
"""

import re
import time
import json
import logging
import argparse
from pathlib import Path
from typing import List, Dict, Optional, Tuple, Set
from datetime import datetime
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Constants
BASE_URL = "https://vbpl.vn"
SEARCH_URL = "https://vbpl.vn/VBQPPL_UserControls/Publishing/TimKiem/pKetQuaTimKiem.aspx"
FULL_TEXT_URL = "https://vbpl.vn/TW/Pages/vbpq-toanvan.aspx"
ALT_TEXT_URL = "https://vbpl.vn/TW/Pages/vbpq-van-ban-goc.aspx"

# Headers to mimic browser
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8,en;q=0.7",
    "Referer": "https://vbpl.vn/TW/Pages/vbpq-timkiem.aspx",
}

# Output directories
PROJECT_ROOT = Path(__file__).parent.parent
OUTPUT_DIR = PROJECT_ROOT / "raw" / "vbpl"
ATTACHMENTS_DIR = OUTPUT_DIR / "attachments"
METADATA_DIR = PROJECT_ROOT / "metadata"
CHECKPOINT_FILE = METADATA_DIR / "vbpl_checkpoint.json"

# Document type codes (loại văn bản)
DOC_TYPES = {
    1: "Hiến pháp",           # Constitution
    2: "Bộ luật",             # Code
    3: "Luật",                # Law
    4: "Nghị quyết",          # Resolution
    5: "Pháp lệnh",           # Ordinance
    6: "Lệnh",                # Order
    7: "Nghị định",           # Decree
    8: "Quyết định",          # Decision
    9: "Chỉ thị",             # Directive
    10: "Thông tư",           # Circular
    11: "Thông tư liên tịch", # Joint Circular
}

# Priority document types (most important for legal training)
PRIORITY_DOC_TYPES = [2, 3, 7, 10, 4, 5]  # Codes, Laws, Decrees, Circulars, Resolutions, Ordinances

# Year ranges for filtering (recent first)
YEAR_RANGES = [
    (2024, 2025),  # Most recent - highest priority
    (2020, 2023),
    (2015, 2019),
    (2010, 2014),
    (2005, 2009),
    (2000, 2004),
    (1990, 1999),
    (1945, 1989),
]


class VBPLCrawler:
    """Comprehensive crawler for VBPL legal database."""

    def __init__(self, output_dir: Path = OUTPUT_DIR):
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)
        METADATA_DIR.mkdir(parents=True, exist_ok=True)
        ATTACHMENTS_DIR.mkdir(parents=True, exist_ok=True)

        self.session = requests.Session()
        self.session.headers.update(HEADERS)

        # Track progress
        self.downloaded_ids = self._load_checkpoint()
        self.stats = {
            "total_found": 0,
            "downloaded": 0,
            "skipped": 0,
            "failed": 0,
            "empty": 0,
        }

    def _load_checkpoint(self) -> Set[str]:
        """Load previously downloaded ItemIDs from checkpoint."""
        if CHECKPOINT_FILE.exists():
            try:
                with open(CHECKPOINT_FILE, 'r') as f:
                    data = json.load(f)
                    return set(data.get("downloaded_ids", []))
            except:
                pass
        # Also check existing files
        existing = set()
        for f in self.output_dir.glob("*.txt"):
            existing.add(f.stem)
        return existing

    def _save_checkpoint(self):
        """Save progress to checkpoint file."""
        with open(CHECKPOINT_FILE, 'w') as f:
            json.dump({
                "downloaded_ids": list(self.downloaded_ids),
                "last_updated": datetime.now().isoformat(),
                "stats": self.stats,
            }, f, ensure_ascii=False, indent=2)

    def fetch_search_page(self, page: int = 1, per_page: int = 50,
                          doc_type: int = None, from_year: int = None,
                          to_year: int = None) -> Optional[str]:
        """Fetch a search results page from VBPL."""
        params = {
            "dvid": 13,  # Central database
            "IsVietNamese": "True",
            "type": 0,
            "pag": page,
            "soluong": per_page,
        }

        if doc_type:
            params["idLoaiVanBan"] = doc_type
        if from_year:
            params["fromyear"] = from_year
        if to_year:
            params["toyear"] = to_year

        try:
            response = self.session.get(SEARCH_URL, params=params, timeout=30)
            response.raise_for_status()
            response.encoding = 'utf-8'
            return response.text
        except Exception as e:
            logger.error(f"Failed to fetch search page {page}: {e}")
            return None

    def parse_search_results(self, html: str) -> Tuple[List[Dict], int]:
        """Parse search results to extract document metadata."""
        soup = BeautifulSoup(html, 'html.parser')
        documents = []

        # Find total count
        total = 0
        total_match = re.search(r'Tìm thấy[^\d]*(\d+)', html)
        if total_match:
            total = int(total_match.group(1))

        # Find document links
        for link in soup.find_all('a', href=True):
            href = link['href']
            if 'ItemID=' in href:
                match = re.search(r'ItemID=(\d+)', href)
                if match:
                    item_id = match.group(1)
                    title = link.get_text(strip=True)

                    # Skip navigation text
                    if len(title) < 5 or title in ['Chi tiết', 'Xem', 'Tải', 'Download']:
                        continue

                    documents.append({
                        "item_id": item_id,
                        "title": title[:500],  # Truncate long titles
                        "url": f"{FULL_TEXT_URL}?ItemID={item_id}&dvid=13",
                    })

        # Deduplicate
        seen = set()
        unique_docs = []
        for doc in documents:
            if doc["item_id"] not in seen:
                seen.add(doc["item_id"])
                unique_docs.append(doc)

        return unique_docs, total

    def fetch_document(self, item_id: str) -> Optional[str]:
        """Fetch full text of a document by ItemID."""
        url = f"{FULL_TEXT_URL}?ItemID={item_id}&dvid=13"

        try:
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            response.encoding = 'utf-8'
            content = self._extract_content(response.text, item_id)

            # If minimal content, try alternate URL
            if len(content) < 500 or 'Xin xem file kèm theo' in content:
                alt_url = f"{ALT_TEXT_URL}?ItemID={item_id}"
                alt_response = self.session.get(alt_url, timeout=30)
                alt_response.encoding = 'utf-8'
                alt_content = self._extract_content(alt_response.text, item_id)
                if len(alt_content) > len(content):
                    content = alt_content

                # Try to get attachments
                self._download_attachments(response.text, item_id)

            return content
        except Exception as e:
            logger.error(f"Failed to fetch document {item_id}: {e}")
            return None

    def _extract_content(self, html: str, item_id: str) -> str:
        """Extract main legal text content from document page."""
        soup = BeautifulSoup(html, 'html.parser')

        # Remove scripts, styles, navigation
        for tag in soup.find_all(['script', 'style', 'nav', 'header', 'footer', 'aside']):
            tag.decompose()

        # Content selectors
        content_selectors = [
            {'class': 'content1'},
            {'class': 'toanvancontent'},
            {'class': 'toanvan'},
            {'class': 'box_ct_vb'},
            {'class': 'vbContent'},
            {'class': 'fulltext'},
            {'id': 'toanvancontent'},
            {'id': 'divContent'},
        ]

        content_div = None
        for selector in content_selectors:
            content_div = soup.find('div', selector)
            if content_div and len(content_div.get_text(strip=True)) > 200:
                break

        # Fallback: find by content indicators
        if not content_div:
            for div in soup.find_all('div'):
                text = div.get_text(strip=True)
                if any(ind in text for ind in ['Điều 1', 'ĐIỀU 1', 'Chương I', 'CHƯƠNG I']):
                    if len(text) > 500:
                        content_div = div
                        break

        if content_div:
            text = content_div.get_text(separator='\n', strip=True)
            lines = [line.strip() for line in text.split('\n') if line.strip()]
            return '\n'.join(lines)

        return ""

    def _download_attachments(self, html: str, item_id: str):
        """Download PDF/DOC attachments for a document."""
        soup = BeautifulSoup(html, 'html.parser')
        file_extensions = ('.pdf', '.doc', '.docx')

        for link in soup.find_all('a', href=True):
            href = link['href']
            if any(href.lower().endswith(ext) for ext in file_extensions):
                try:
                    full_url = urljoin(FULL_TEXT_URL, href)
                    filename = href.split('/')[-1]
                    output_path = ATTACHMENTS_DIR / f"{item_id}_{filename}"

                    if not output_path.exists():
                        response = self.session.get(full_url, timeout=60, stream=True)
                        response.raise_for_status()
                        with open(output_path, 'wb') as f:
                            for chunk in response.iter_content(8192):
                                f.write(chunk)
                        logger.info(f"Downloaded attachment: {output_path.name}")
                except Exception as e:
                    logger.warning(f"Failed to download attachment: {e}")

    def download_document(self, doc: Dict) -> bool:
        """Download and save a single document."""
        item_id = doc["item_id"]

        # Skip if already downloaded
        if item_id in self.downloaded_ids:
            self.stats["skipped"] += 1
            return True

        # Check if file exists
        output_path = self.output_dir / f"{item_id}.txt"
        if output_path.exists() and output_path.stat().st_size > 100:
            self.downloaded_ids.add(item_id)
            self.stats["skipped"] += 1
            return True

        # Fetch content
        content = self.fetch_document(item_id)

        if not content or len(content) < 100:
            self.stats["empty"] += 1
            return False

        # Save to file
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(f"# ItemID: {item_id}\n")
            f.write(f"# Title: {doc.get('title', 'Unknown')}\n")
            f.write(f"# Source: vbpl.vn\n")
            f.write(f"# Downloaded: {datetime.now().isoformat()}\n")
            f.write("#" + "=" * 60 + "\n\n")
            f.write(content)

        self.downloaded_ids.add(item_id)
        self.stats["downloaded"] += 1
        logger.info(f"Downloaded: {item_id} ({len(content)} chars)")
        return True

    def crawl_all(self, start_page: int = 1, max_pages: int = None,
                  per_page: int = 50, from_year: int = None, to_year: int = None,
                  doc_type: int = None):
        """Crawl all documents from VBPL."""
        logger.info(f"Starting VBPL crawl: year={from_year}-{to_year}, type={doc_type}")

        page = start_page
        consecutive_empty = 0

        while True:
            if max_pages and page > start_page + max_pages - 1:
                break

            logger.info(f"Fetching page {page}...")
            html = self.fetch_search_page(
                page=page, per_page=per_page,
                doc_type=doc_type, from_year=from_year, to_year=to_year
            )

            if not html:
                consecutive_empty += 1
                if consecutive_empty >= 3:
                    break
                page += 1
                time.sleep(2)
                continue

            documents, total = self.parse_search_results(html)
            consecutive_empty = 0

            if page == start_page:
                self.stats["total_found"] += total
                logger.info(f"Total documents in filter: {total}")

            if not documents:
                break

            logger.info(f"Page {page}: {len(documents)} documents")

            for doc in documents:
                self.download_document(doc)
                time.sleep(0.3)

            # Save checkpoint every 10 pages
            if page % 10 == 0:
                self._save_checkpoint()
                logger.info(f"Checkpoint saved. Downloaded: {self.stats['downloaded']}")

            page += 1
            time.sleep(0.5)

        self._save_checkpoint()

    def crawl_by_year_priority(self, max_pages_per_range: int = 100):
        """Crawl documents by year, prioritizing recent years."""
        for from_year, to_year in YEAR_RANGES:
            logger.info(f"\n{'='*60}")
            logger.info(f"Crawling {from_year}-{to_year}")
            logger.info(f"{'='*60}")
            self.crawl_all(from_year=from_year, to_year=to_year, max_pages=max_pages_per_range)

    def crawl_by_doc_type_priority(self, max_pages_per_type: int = 50):
        """Crawl priority document types first."""
        for doc_type in PRIORITY_DOC_TYPES:
            logger.info(f"\n{'='*60}")
            logger.info(f"Crawling: {DOC_TYPES.get(doc_type, doc_type)}")
            logger.info(f"{'='*60}")
            self.crawl_all(doc_type=doc_type, max_pages=max_pages_per_type)

    def crawl_recent(self, max_pages: int = 200):
        """Crawl only 2024-2025 documents."""
        logger.info("Crawling recent documents (2024-2025)...")
        self.crawl_all(from_year=2024, to_year=2025, max_pages=max_pages)


def main():
    parser = argparse.ArgumentParser(description='VBPL Comprehensive Legal Crawler')
    parser.add_argument('--mode', choices=['all', 'recent', 'by-year', 'by-type'],
                        default='recent', help='Crawling mode')
    parser.add_argument('--max-pages', type=int, default=None, help='Max pages per filter')
    parser.add_argument('--start-page', type=int, default=1, help='Starting page')
    parser.add_argument('--from-year', type=int, help='Filter from year')
    parser.add_argument('--to-year', type=int, help='Filter to year')
    parser.add_argument('--doc-type', type=int, help='Document type code')

    args = parser.parse_args()
    crawler = VBPLCrawler()

    if args.mode == 'all':
        crawler.crawl_all(
            start_page=args.start_page,
            max_pages=args.max_pages,
            from_year=args.from_year,
            to_year=args.to_year,
            doc_type=args.doc_type,
        )
    elif args.mode == 'recent':
        crawler.crawl_recent(max_pages=args.max_pages or 200)
    elif args.mode == 'by-year':
        crawler.crawl_by_year_priority(max_pages_per_range=args.max_pages or 100)
    elif args.mode == 'by-type':
        crawler.crawl_by_doc_type_priority(max_pages_per_type=args.max_pages or 50)

    logger.info(f"\nFinal stats: {crawler.stats}")
    logger.info(f"Documents saved to: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
