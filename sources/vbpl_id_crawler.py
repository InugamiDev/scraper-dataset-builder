#!/usr/bin/env python3
"""
VBPL ID-Range Crawler - Crawls ALL documents by iterating through ItemID ranges.

This bypasses the broken search pagination by directly accessing documents by ID.
ID range: ~1 to ~185000+ (with gaps - roughly 50% density)

Usage:
    python sources/vbpl_id_crawler.py --start 1 --end 50000
    python sources/vbpl_id_crawler.py --start 50000 --end 100000
    python sources/vbpl_id_crawler.py --start 100000 --end 185000
"""

import re
import time
import json
import logging
import argparse
from pathlib import Path
from typing import Optional, Set
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests
from bs4 import BeautifulSoup

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Constants
BASE_URL = "https://vbpl.vn/TW/Pages/vbpq-toanvan.aspx"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept-Language": "vi-VN,vi;q=0.9",
}

PROJECT_ROOT = Path(__file__).parent.parent
OUTPUT_DIR = PROJECT_ROOT / "raw" / "vbpl"
METADATA_DIR = PROJECT_ROOT / "metadata"
CHECKPOINT_FILE = METADATA_DIR / "vbpl_id_checkpoint.json"


class VBPLIDCrawler:
    """Crawls VBPL by iterating through document ID ranges."""

    def __init__(self, workers: int = 5):
        self.output_dir = OUTPUT_DIR
        self.output_dir.mkdir(parents=True, exist_ok=True)
        METADATA_DIR.mkdir(parents=True, exist_ok=True)

        self.session = requests.Session()
        self.session.headers.update(HEADERS)
        self.workers = workers

        self.checkpoint = self._load_checkpoint()
        self.stats = {"checked": 0, "downloaded": 0, "skipped": 0, "empty": 0}

    def _load_checkpoint(self) -> dict:
        if CHECKPOINT_FILE.exists():
            try:
                with open(CHECKPOINT_FILE, 'r') as f:
                    return json.load(f)
            except:
                pass
        return {"downloaded_ids": [], "last_id": 0}

    def _save_checkpoint(self):
        self.checkpoint["last_updated"] = datetime.now().isoformat()
        self.checkpoint["stats"] = self.stats
        with open(CHECKPOINT_FILE, 'w') as f:
            json.dump(self.checkpoint, f, ensure_ascii=False, indent=2)

    def fetch_document(self, item_id: int) -> Optional[str]:
        """Fetch a document by ItemID."""
        url = f"{BASE_URL}?ItemID={item_id}&dvid=13"
        try:
            response = self.session.get(url, timeout=20)
            if response.status_code != 200:
                return None
            response.encoding = 'utf-8'
            return self._extract_content(response.text)
        except:
            return None

    def _extract_content(self, html: str) -> str:
        """Extract legal text content."""
        soup = BeautifulSoup(html, 'html.parser')

        # Remove noise
        for tag in soup.find_all(['script', 'style', 'nav', 'header', 'footer']):
            tag.decompose()

        # Find content
        selectors = [
            {'class': 'content1'},
            {'class': 'toanvancontent'},
            {'class': 'fulltext'},
            {'id': 'toanvancontent'},
        ]

        for sel in selectors:
            div = soup.find('div', sel)
            if div and len(div.get_text(strip=True)) > 300:
                text = div.get_text(separator='\n', strip=True)
                lines = [l.strip() for l in text.split('\n') if l.strip()]
                return '\n'.join(lines)

        # Fallback - look for legal indicators
        for div in soup.find_all('div'):
            text = div.get_text(strip=True)
            if any(ind in text for ind in ['Điều 1', 'ĐIỀU 1', 'Căn cứ']) and len(text) > 500:
                lines = [l.strip() for l in div.get_text(separator='\n').split('\n') if l.strip()]
                return '\n'.join(lines)

        return ""

    def download_by_id(self, item_id: int) -> bool:
        """Download a single document by ID."""
        self.stats["checked"] += 1

        # Skip if already downloaded
        output_path = self.output_dir / f"{item_id}.txt"
        if output_path.exists() and output_path.stat().st_size > 100:
            self.stats["skipped"] += 1
            return True

        if str(item_id) in self.checkpoint.get("downloaded_ids", []):
            self.stats["skipped"] += 1
            return True

        content = self.fetch_document(item_id)

        if not content or len(content) < 100:
            self.stats["empty"] += 1
            return False

        # Skip "attached file only" documents
        if 'Xin xem file kèm theo' in content and len(content) < 500:
            self.stats["empty"] += 1
            return False

        # Save
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(f"# ItemID: {item_id}\n")
            f.write(f"# Source: vbpl.vn\n")
            f.write(f"# Downloaded: {datetime.now().isoformat()}\n")
            f.write("#" + "=" * 60 + "\n\n")
            f.write(content)

        self.checkpoint["downloaded_ids"].append(str(item_id))
        self.stats["downloaded"] += 1
        return True

    def crawl_range(self, start_id: int, end_id: int, batch_size: int = 100):
        """Crawl a range of document IDs."""
        logger.info(f"Crawling ID range: {start_id} to {end_id}")

        current = start_id
        while current < end_id:
            batch_end = min(current + batch_size, end_id)
            ids = list(range(current, batch_end))

            downloaded = 0
            with ThreadPoolExecutor(max_workers=self.workers) as executor:
                futures = {executor.submit(self.download_by_id, id): id for id in ids}
                for future in as_completed(futures):
                    if future.result():
                        downloaded += 1

            logger.info(f"IDs {current}-{batch_end}: {downloaded} docs, Total: {self.stats['downloaded']}")

            self.checkpoint["last_id"] = batch_end
            if current % 1000 == 0:
                self._save_checkpoint()

            current = batch_end
            time.sleep(0.5)  # Brief pause between batches

        self._save_checkpoint()
        logger.info(f"Complete! Stats: {self.stats}")


def main():
    parser = argparse.ArgumentParser(description='VBPL ID-Range Crawler')
    parser.add_argument('--start', type=int, default=1, help='Start ID')
    parser.add_argument('--end', type=int, default=185000, help='End ID')
    parser.add_argument('--workers', type=int, default=5, help='Parallel workers')
    parser.add_argument('--batch', type=int, default=100, help='Batch size')

    args = parser.parse_args()

    crawler = VBPLIDCrawler(workers=args.workers)
    crawler.crawl_range(args.start, args.end, args.batch)


if __name__ == "__main__":
    main()
