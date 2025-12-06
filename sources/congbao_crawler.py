#!/usr/bin/env python3
"""
Official Gazette Crawler - Fetches legal documents from congbao.chinhphu.vn.

This crawler downloads documents from Vietnam's Official Gazette (Công báo),
which publishes all official legal documents including laws, decrees, circulars.

As of Dec 2025: ~1,600+ documents published in 2025 alone.

Source: https://congbao.chinhphu.vn
"""

import re
import time
import json
import logging
import argparse
from pathlib import Path
from typing import List, Dict, Optional, Set
from datetime import datetime

import requests
from bs4 import BeautifulSoup

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Constants
BASE_URL = "https://congbao.chinhphu.vn"

# Headers
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8,en;q=0.7",
}

# Output directories
PROJECT_ROOT = Path(__file__).parent.parent
OUTPUT_DIR = PROJECT_ROOT / "raw" / "congbao"
METADATA_DIR = PROJECT_ROOT / "metadata"
CHECKPOINT_FILE = METADATA_DIR / "congbao_checkpoint.json"

# Document type keywords for categorization
DOC_TYPES = {
    "luat": "Luật",
    "nghi-dinh": "Nghị định",
    "thong-tu": "Thông tư",
    "quyet-dinh": "Quyết định",
    "nghi-quyet": "Nghị quyết",
    "chi-thi": "Chỉ thị",
    "phap-lenh": "Pháp lệnh",
}


class CongBaoCrawler:
    """Crawler for Vietnam Official Gazette."""

    def __init__(self, output_dir: Path = OUTPUT_DIR):
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)
        METADATA_DIR.mkdir(parents=True, exist_ok=True)

        self.session = requests.Session()
        self.session.headers.update(HEADERS)

        self.downloaded_ids = self._load_checkpoint()
        self.stats = {
            "total_found": 0,
            "downloaded": 0,
            "skipped": 0,
            "failed": 0,
        }

    def _load_checkpoint(self) -> Set[str]:
        """Load checkpoint data."""
        if CHECKPOINT_FILE.exists():
            try:
                with open(CHECKPOINT_FILE, 'r') as f:
                    data = json.load(f)
                    return set(data.get("downloaded_ids", []))
            except:
                pass
        # Check existing files
        existing = set()
        for f in self.output_dir.glob("*.txt"):
            existing.add(f.stem)
        return existing

    def _save_checkpoint(self):
        """Save checkpoint data."""
        with open(CHECKPOINT_FILE, 'w') as f:
            json.dump({
                "downloaded_ids": list(self.downloaded_ids),
                "last_updated": datetime.now().isoformat(),
                "stats": self.stats,
            }, f, ensure_ascii=False, indent=2)

    def fetch_page(self, url: str) -> Optional[str]:
        """Fetch a page with error handling."""
        try:
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            response.encoding = 'utf-8'
            return response.text
        except Exception as e:
            logger.error(f"Failed to fetch {url}: {e}")
            return None

    def get_gazette_issues(self, year: int = 2025, max_issues: int = 100) -> List[Dict]:
        """
        Get list of gazette issues for a year.

        Returns list of dicts with 'url', 'issue_number', 'date'
        """
        issues = []

        # Try main page to find gazette issue links
        url = f"{BASE_URL}/cong-bao/nam-{year}"
        html = self.fetch_page(url)

        if not html:
            # Try alternate URL pattern
            url = BASE_URL
            html = self.fetch_page(url)

        if not html:
            return issues

        soup = BeautifulSoup(html, 'html.parser')

        # Find gazette issue links
        for link in soup.find_all('a', href=True):
            href = link['href']
            text = link.get_text(strip=True)

            # Look for gazette issue patterns
            # Pattern: /cong-bao-so-XXX-nam-YYYY-ID
            if 'cong-bao-so' in href and str(year) in href:
                # Extract issue number
                match = re.search(r'cong-bao-so-(\d+)', href)
                if match:
                    issue_num = match.group(1)
                    full_url = href if href.startswith('http') else BASE_URL + href

                    issues.append({
                        "url": full_url,
                        "issue_number": issue_num,
                        "title": text,
                    })

        # Deduplicate
        seen = set()
        unique = []
        for issue in issues:
            if issue["url"] not in seen:
                seen.add(issue["url"])
                unique.append(issue)

        logger.info(f"Found {len(unique)} gazette issues for {year}")
        return unique[:max_issues]

    def get_documents_from_issue(self, issue_url: str) -> List[Dict]:
        """Extract document links from a gazette issue page."""
        documents = []
        html = self.fetch_page(issue_url)

        if not html:
            return documents

        soup = BeautifulSoup(html, 'html.parser')

        # Find document links
        for link in soup.find_all('a', href=True):
            href = link['href']
            text = link.get_text(strip=True)

            # Look for document detail pages
            if 'noi-dung-van-ban' in href or 'chi-tiet' in href:
                full_url = href if href.startswith('http') else BASE_URL + href

                # Extract document ID from URL
                match = re.search(r'-(\d+)$', href.split('?')[0])
                doc_id = match.group(1) if match else href.split('/')[-1]

                documents.append({
                    "url": full_url,
                    "doc_id": doc_id,
                    "title": text[:300],
                })

        # Deduplicate
        seen = set()
        unique = []
        for doc in documents:
            if doc["doc_id"] not in seen:
                seen.add(doc["doc_id"])
                unique.append(doc)

        return unique

    def extract_document_content(self, html: str) -> str:
        """Extract document text from detail page."""
        soup = BeautifulSoup(html, 'html.parser')

        # Remove unwanted elements
        for tag in soup.find_all(['script', 'style', 'nav', 'header', 'footer', 'aside']):
            tag.decompose()

        # Content selectors for congbao
        content_selectors = [
            {'class': 'noi-dung'},
            {'class': 'content'},
            {'class': 'van-ban'},
            {'class': 'detail-content'},
            {'id': 'noi-dung'},
            {'id': 'content'},
        ]

        content_div = None
        for selector in content_selectors:
            content_div = soup.find('div', selector)
            if content_div and len(content_div.get_text(strip=True)) > 200:
                break

        # Fallback: find by legal indicators
        if not content_div:
            for div in soup.find_all('div'):
                text = div.get_text(strip=True)
                if any(ind in text for ind in ['Điều 1', 'ĐIỀU 1', 'Căn cứ', 'CĂN CỨ']):
                    if len(text) > 500:
                        content_div = div
                        break

        if content_div:
            text = content_div.get_text(separator='\n', strip=True)
            lines = [line.strip() for line in text.split('\n') if line.strip()]
            return '\n'.join(lines)

        return ""

    def download_document(self, doc: Dict) -> bool:
        """Download and save a single document."""
        doc_id = doc["doc_id"]

        if doc_id in self.downloaded_ids:
            self.stats["skipped"] += 1
            return True

        output_path = self.output_dir / f"{doc_id}.txt"
        if output_path.exists() and output_path.stat().st_size > 100:
            self.downloaded_ids.add(doc_id)
            self.stats["skipped"] += 1
            return True

        html = self.fetch_page(doc["url"])
        if not html:
            self.stats["failed"] += 1
            return False

        content = self.extract_document_content(html)

        if not content or len(content) < 100:
            self.stats["failed"] += 1
            return False

        # Save
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(f"# DocID: {doc_id}\n")
            f.write(f"# Title: {doc.get('title', 'Unknown')}\n")
            f.write(f"# Source: congbao.chinhphu.vn\n")
            f.write(f"# Downloaded: {datetime.now().isoformat()}\n")
            f.write("#" + "=" * 60 + "\n\n")
            f.write(content)

        self.downloaded_ids.add(doc_id)
        self.stats["downloaded"] += 1
        logger.info(f"Downloaded: {doc_id} ({len(content)} chars)")
        return True

    def crawl_by_doc_type(self, doc_type: str, max_pages: int = 20):
        """Crawl documents by type (luat, nghi-dinh, thong-tu, etc.)."""
        logger.info(f"Crawling documents of type: {doc_type}")

        for page in range(1, max_pages + 1):
            url = f"{BASE_URL}/{doc_type}?page={page}"
            html = self.fetch_page(url)

            if not html:
                break

            soup = BeautifulSoup(html, 'html.parser')
            documents = []

            # Find document links
            for link in soup.find_all('a', href=True):
                href = link['href']
                text = link.get_text(strip=True)

                if len(text) > 10 and ('noi-dung' in href or doc_type in href):
                    full_url = href if href.startswith('http') else BASE_URL + href
                    match = re.search(r'-(\d+)$', href.split('?')[0])
                    doc_id = match.group(1) if match else str(hash(href))[-8:]

                    documents.append({
                        "url": full_url,
                        "doc_id": f"{doc_type}_{doc_id}",
                        "title": text,
                    })

            if not documents:
                break

            logger.info(f"Page {page}: Found {len(documents)} documents")

            for doc in documents:
                self.download_document(doc)
                time.sleep(0.3)

            time.sleep(0.5)

    def crawl_all_types(self, max_pages_per_type: int = 10):
        """Crawl all document types."""
        for doc_type in DOC_TYPES.keys():
            logger.info(f"\n{'='*50}")
            logger.info(f"Crawling: {DOC_TYPES[doc_type]}")
            logger.info(f"{'='*50}")
            self.crawl_by_doc_type(doc_type, max_pages=max_pages_per_type)
            self._save_checkpoint()

    def crawl_recent_issues(self, year: int = 2025, max_issues: int = 50):
        """Crawl recent gazette issues."""
        logger.info(f"Crawling gazette issues for {year}...")

        issues = self.get_gazette_issues(year, max_issues)

        for issue in issues:
            logger.info(f"Processing issue: {issue.get('title', issue['issue_number'])}")

            documents = self.get_documents_from_issue(issue["url"])
            logger.info(f"Found {len(documents)} documents in issue")

            for doc in documents:
                self.download_document(doc)
                time.sleep(0.3)

            time.sleep(0.5)

        self._save_checkpoint()
        logger.info(f"Final stats: {self.stats}")


def main():
    parser = argparse.ArgumentParser(description='Official Gazette Crawler')
    parser.add_argument('--mode', choices=['types', 'issues', 'all'],
                        default='types', help='Crawling mode')
    parser.add_argument('--max-pages', type=int, default=10, help='Max pages per type')
    parser.add_argument('--year', type=int, default=2025, help='Year for issues')

    args = parser.parse_args()
    crawler = CongBaoCrawler()

    if args.mode == 'types':
        crawler.crawl_all_types(max_pages_per_type=args.max_pages)
    elif args.mode == 'issues':
        crawler.crawl_recent_issues(year=args.year, max_issues=args.max_pages * 5)
    elif args.mode == 'all':
        crawler.crawl_all_types(max_pages_per_type=args.max_pages)
        crawler.crawl_recent_issues(year=args.year)

    logger.info(f"\nFinal stats: {crawler.stats}")
    logger.info(f"Documents saved to: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
