# Vietnamese Legal LLM Dataset Builder

End-to-end pipeline for building instruction-tuning datasets for Vietnamese legal language models.

## Overview

This project crawls official Vietnamese legal sources, cleans and normalizes the text, and generates instruction-tuning datasets in JSONL format suitable for fine-tuning small models (Mistral/Qwen 3B-7B).

## Data Sources

All content is sourced from official/public Vietnamese legal databases (verified December 2025):

| Source | URL | Content Type |
|--------|-----|--------------|
| VBPL (National Legal DB) | https://vbpl.vn | Laws, Decrees, Circulars |
| Ministry of Justice | https://htpldn.moj.gov.vn | Enterprise legal support, Forms |
| MOJ Public Services | https://dichvucong.moj.gov.vn | Public service forms |
| LuatVietnam | https://luatvietnam.vn/bieu-mau.html | Sample contracts, Templates |
| Supreme Court (TATC) | https://toaan.gov.vn | Supreme Court documents |
| Court Precedents (Án lệ) | https://anle.toaan.gov.vn | Court case precedents |

## Project Structure

```
scraper-dataset-builder/
├── sources/                      # Crawler modules
│   ├── __init__.py
│   ├── vbpl_crawler.py          # VBPL national legal database crawler
│   ├── moj_crawler.py           # Ministry of Justice crawler
│   ├── luatvietnam_crawler.py   # LuatVietnam templates crawler
│   └── toaan_crawler.py         # Supreme Court & Court Precedent crawler
├── raw/                         # Raw crawled text files
│   ├── vbpl/                    # Raw VBPL documents
│   ├── moj/                     # Raw MOJ documents
│   ├── luatvietnam/             # Raw LuatVietnam templates
│   └── toaan/                   # Raw court documents & precedents
│       ├── anle/                # Court case precedents (Án lệ)
│       └── vbpq/                # Supreme Court legal documents
├── cleaning/                    # Text normalization module
│   ├── __init__.py
│   └── normalize_text.py        # Clean and normalize Vietnamese legal text
├── clean/                       # Cleaned text files
│   ├── vbpl/
│   ├── moj/
│   ├── luatvietnam/
│   └── toaan/
├── dataset/                     # Dataset generation
│   ├── __init__.py
│   ├── build_instruction_dataset.py
│   └── legal_instructions.jsonl # Final instruction dataset
└── README.md
```

## Installation

### Requirements

```bash
pip install requests beautifulsoup4 cloudscraper
```

### Optional (for enhanced Cloudflare bypass)

```bash
pip install undetected-chromedriver selenium
```

### Optional (for PDF/DOCX extraction)

```bash
pip install PyMuPDF python-docx
```

## Usage

### Step 1: Crawl Legal Documents

Run each crawler to fetch raw legal documents:

```bash
# Crawl VBPL (National Legal Database)
python sources/vbpl_crawler.py

# Crawl MOJ (Ministry of Justice templates)
python sources/moj_crawler.py

# Crawl LuatVietnam (contract templates)
python sources/luatvietnam_crawler.py

# Crawl Supreme Court & Court Precedents (án lệ)
python sources/toaan_crawler.py
```

**Output:** Raw text files in `raw/vbpl/`, `raw/moj/`, `raw/luatvietnam/`, `raw/toaan/`

### Step 2: Clean and Normalize Text

Process raw files to remove boilerplate and normalize formatting:

```bash
# Clean all sources
python -m cleaning.normalize_text

# Or clean specific source
python -m cleaning.normalize_text --source vbpl
python -m cleaning.normalize_text --source moj
python -m cleaning.normalize_text --source luatvietnam
python -m cleaning.normalize_text --source toaan

# Clean single file
python -m cleaning.normalize_text --input raw/vbpl/95942.txt --output clean/vbpl/95942.txt
```

**Output:** Cleaned text files in `clean/vbpl/`, `clean/moj/`, `clean/luatvietnam/`, `clean/toaan/`

### Step 3: Build Instruction Dataset

Generate the instruction-tuning dataset in JSONL format:

```bash
python dataset/build_instruction_dataset.py
```

**Output:** `dataset/legal_instructions.jsonl`

## Dataset Format

The output is JSONL format with one JSON object per line:

```json
{"instruction": "Thời hiệu khởi kiện tranh chấp hợp đồng dân sự là bao lâu?", "input": "", "output": "Theo Điều 429 Bộ luật Dân sự 2015, thời hiệu khởi kiện..."}
{"instruction": "Tóm tắt nội dung pháp lý sau:", "input": "Điều 429. Thời hiệu khởi kiện...", "output": "Điều luật quy định thời hạn khởi kiện tranh chấp hợp đồng là 3 năm..."}
{"instruction": "Soạn thảo hợp đồng vay tiền giữa hai cá nhân.", "input": "- Bên cho vay: Nguyễn Văn A...", "output": "HỢP ĐỒNG VAY TIỀN\n\nCăn cứ Bộ luật Dân sự 2015..."}
```

### Dataset Types

The dataset includes four types of examples:

1. **Legal QA** (`input` is empty)
   - Questions about legal definitions, time limits, conditions
   - Example: "Người lao động được nghỉ phép năm bao nhiêu ngày?"

2. **Summarization** (`instruction` contains "Tóm tắt")
   - Summarize legal articles into plain Vietnamese
   - Input: Full article text
   - Output: 1-4 sentence summary

3. **Reasoning Scenarios** (`instruction` contains situation-based question)
   - Apply law to factual situations
   - Input: Scenario description
   - Output: Legal analysis

4. **Contract Generation** (`instruction` contains "Soạn thảo")
   - Draft contracts from requirements
   - Input: Bullet list of facts (parties, amounts, terms)
   - Output: Structured contract document

## Legal Document Coverage

### VBPL Documents (verified ItemIDs as of Dec 2025)

| Document | Law Number | ItemID | URL |
|----------|------------|--------|-----|
| Civil Code 2015 | 91/2015/QH13 | 95942 | [Link](https://vbpl.vn/TW/Pages/vbpq-toanvan.aspx?ItemID=95942) |
| Criminal Code 2015 | 100/2015/QH13 | 96122 | [Link](https://vbpl.vn/TW/Pages/vbpq-toanvan.aspx?ItemID=96122) |
| Labor Code 2019 | 45/2019/QH14 | 139264 | [Link](https://vbpl.vn/TW/Pages/vbpq-van-ban-goc.aspx?ItemID=139264) |
| Enterprise Law 2020 | 59/2020/QH14 | 142881 | [Link](https://vbpl.vn/TW/Pages/vbpq-toanvan.aspx?ItemID=142881) |
| Investment Law 2020 | 61/2020/QH14 | 142845 | [Link](https://vbpl.vn/TW/Pages/vbpq-van-ban-goc.aspx?ItemID=142845) |
| Civil Procedure Code 2015 | 92/2015/QH13 | 96115 | [Link](https://vbpl.vn/boyte/Pages/vbpq-toanvan.aspx?ItemID=96115) |
| Marriage & Family Law 2014 | 52/2014/QH13 | 36243 | [Link](https://vbpl.vn/TW/Pages/vbpq-toanvan.aspx?ItemID=36243) |
| Land Law 2013 | 45/2013/QH13 | 32833 | [Link](https://vbpl.vn/TW/Pages/vbpq-toanvan.aspx?ItemID=32833) |
| Housing Law 2014 | 65/2014/QH13 | 46583 | [Link](https://vbpl.vn/TW/Pages/vbpq-toanvan.aspx?ItemID=46583) |

### LuatVietnam Templates (verified Dec 2025)

| Template Type | Vietnamese Name | URL |
|---------------|-----------------|-----|
| House Rental Contract | Hợp đồng thuê nhà | [Link](https://luatvietnam.vn/bieu-mau/mau-hop-dong-thue-nha-571-19399-article.html) |
| Labor Contract | Hợp đồng lao động | [Link](https://luatvietnam.vn/bieu-mau/mau-hop-dong-lao-dong-571-19352-article.html) |
| Economic Contract | Hợp đồng kinh tế | [Link](https://luatvietnam.vn/bieu-mau/mau-hop-dong-kinh-te-571-24970-article.html) |
| Premises Lease | Hợp đồng thuê mặt bằng | [Link](https://luatvietnam.vn/bieu-mau/hop-dong-thue-mat-bang-571-32242-article.html) |
| Real Estate Sale | Hợp đồng mua bán nhà đất | [Link](https://luatvietnam.vn/dat-dai-nha-o/hop-dong-mua-ban-nha-dat-567-25348-article.html) |
| Collaborator Contract | Hợp đồng cộng tác viên | [Link](https://luatvietnam.vn/bieu-mau/mau-hop-dong-cong-tac-vien-moi-nhat-571-19507-article.html) |
| Memorandum | Biên bản ghi nhớ | [Link](https://luatvietnam.vn/bieu-mau/mau-bien-ban-ghi-nho-571-89473-article.html) |
| Cooperation Agreement | Thỏa thuận hợp tác | [Link](https://luatvietnam.vn/bieu-mau/mau-bien-ban-thoa-thuan-hop-tac-571-34061-article.html) |

### Court Precedents - Án lệ (verified Dec 2025)

Sample court precedent cases covering common legal scenarios:

| Case Type | Vietnamese Name | Description |
|-----------|-----------------|-------------|
| Contract Disputes | Án lệ về hợp đồng vay | Loan contract enforcement, interest rates |
| Inheritance | Án lệ về thừa kế di sản | Estate division, heir rights |
| Labor Disputes | Án lệ về lao động | Wrongful termination, compensation |
| Business/Commerce | Án lệ về kinh doanh thương mại | Joint venture disputes |
| Criminal | Án lệ hình sự về lừa đảo | Fraud, criminal liability |

Source: [anle.toaan.gov.vn](https://anle.toaan.gov.vn/webcenter/portal/anle/home)

## Expected Output

After running all steps, you should have:

```
raw/
├── vbpl/
│   ├── 95942.txt      # Civil Code 2015
│   ├── 96122.txt      # Criminal Code 2015
│   ├── 139264.txt     # Labor Code 2019
│   └── ...
├── moj/
│   ├── hop-dong-lao-dong-mau.txt
│   ├── hop-dong-vay-tien-mau.txt
│   └── ...
├── luatvietnam/
│   ├── hop-dong-thue-nha.txt
│   ├── hop-dong-lao-dong.txt
│   └── ...
└── toaan/
    └── anle/
        ├── anle-01-hop-dong-vay.txt
        ├── anle-02-thua-ke-di-san.txt
        └── ...

clean/
├── vbpl/
│   └── [cleaned versions]
├── moj/
│   └── [cleaned versions]
├── luatvietnam/
│   └── [cleaned versions]
└── toaan/
    └── [cleaned versions]

dataset/
└── legal_instructions.jsonl   # Final instruction dataset (~55+ examples)
```

## Next Steps: Fine-tuning

The `legal_instructions.jsonl` file is ready for fine-tuning small language models. Recommended approaches:

### Using Unsloth (Recommended for efficiency)

```python
from unsloth import FastLanguageModel

model, tokenizer = FastLanguageModel.from_pretrained(
    model_name="unsloth/Qwen2.5-3B",
    max_seq_length=2048,
    load_in_4bit=True,
)

# Load your dataset
from datasets import load_dataset
dataset = load_dataset("json", data_files="dataset/legal_instructions.jsonl")

# Fine-tune with QLoRA
# See Unsloth documentation for full training script
```

### Using Hugging Face Transformers

```python
from transformers import AutoModelForCausalLM, AutoTokenizer, TrainingArguments
from trl import SFTTrainer
from peft import LoraConfig

# Load model (Qwen2.5-3B or Mistral-7B)
model = AutoModelForCausalLM.from_pretrained(
    "Qwen/Qwen2.5-3B",
    torch_dtype="auto",
    device_map="auto"
)

# Configure LoRA
lora_config = LoraConfig(
    r=16,
    lora_alpha=32,
    target_modules=["q_proj", "v_proj"],
    lora_dropout=0.05,
)

# Train with SFTTrainer
trainer = SFTTrainer(
    model=model,
    train_dataset=dataset,
    peft_config=lora_config,
    # ... additional config
)
```

## Notes

- All crawlers include polite delays (1-3 seconds) between requests
- LuatVietnam crawler uses `cloudscraper` to bypass Cloudflare protection
- PDF/DOCX extraction is stubbed - install PyMuPDF/python-docx to enable
- The dataset includes 25+ hand-crafted high-quality seed examples
- All Vietnamese legal content remains in Vietnamese; code comments are in English
- Court precedents (án lệ) from toaan.gov.vn include sample cases when live crawling fails due to SSL issues

## License

This project collects publicly available legal documents from official Vietnamese government sources. Please respect the terms of service of each source website.

## Acknowledgments

- [VBPL](https://vbpl.vn) - Vietnam National Legal Database
- [Ministry of Justice](https://moj.gov.vn) - Enterprise Legal Support Portal
- [LuatVietnam](https://luatvietnam.vn) - Legal Templates and Resources
- [Supreme Court (TATC)](https://toaan.gov.vn) - Supreme People's Court of Vietnam
- [Court Precedents (Án lệ)](https://anle.toaan.gov.vn) - Vietnamese Court Case Database
