import os
import re
import json
import time
from firecrawl import Firecrawl
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("FIRECRAWL_API_KEY", "YOUR_API_KEY_HERE")

def scrape_tawuniya_products():
    if API_KEY == "YOUR_API_KEY_HERE":
        print("⚠️  Warning: Please replace 'YOUR_API_KEY_HERE' with your actual Firecrawl API key.")
        print("You can also set it in a .env file: FIRECRAWL_API_KEY=your_key")
        return

    print("Initializing Firecrawl...")
    app = Firecrawl(api_key=API_KEY)  # ✅ v2: Firecrawl, not FirecrawlApp

    # The starting URL to crawl
    target_url = "https://www.tawuniya.com/ar"
    output_file = "tawuniya_products_data.json"
    
    # We will limit the crawl to avoid massive billing limits during testing (e.g. 50 pages).
    # You can remove limit=50 or increase it to crawl the whole entire site.
    print(f"Starting to crawl the entire website starting from: {target_url}...")
    
    try:
        # ✅ v2: app.crawl() recursively finds pages.
        # We pass scrape_options similarly to how we configured app.scrape()
        crawl_result = app.crawl(
            target_url,
            limit=50, # Optional: Limit to 50 pages to start with
            scrape_options={
                "formats": ["markdown"],
                "excludeTags": ["img", "svg", "icon", "i", "picture", "figure", "nav", "footer"]
            }
        )

        scraped_data = []
        
        # In v2, crawl returns a CrawlJob object which contains a list of results in crawl_result.data
        pages = getattr(crawl_result, "data", [])
        
        if not pages:
             # Just in case crawl_result is a dict or some other structure in the SDK
            if isinstance(crawl_result, dict):
                pages = crawl_result.get("data", [])
            elif hasattr(crawl_result, "items"):
                pages = crawl_result.items # some versions do this
                
        print(f"✅ Crawl completed! Found {len(pages)} pages.")

        for index, page in enumerate(pages, 1):
            # For each page the attributes can be accessed like object attributes or dictionary keys
            # Let's extract metadata and markdown safely
            metadata = getattr(page, "metadata", {})
            if isinstance(page, dict):
                metadata = page.get("metadata", {})
                markdown_text = page.get("markdown", "")
            else:
                markdown_text = getattr(page, "markdown", "")

            # Try to get the URL from metadata or page directly
            source_url = ""
            if isinstance(metadata, dict):
                source_url = metadata.get("source_url") or metadata.get("sourceURL") or metadata.get("url")
                title = metadata.get("title", 'No Title')
                desc = metadata.get("description", '')
            else:
                source_url = getattr(metadata, "source_url", "") or getattr(metadata, "sourceURL", "") or getattr(metadata, "url", "")
                title = getattr(metadata, "title", "No Title")
                desc = getattr(metadata, "description", "")

            # Fallbacks if it is directly on the page object
            if not source_url:
                if isinstance(page, dict):
                    source_url = page.get("url") or page.get("source_url") or ""
                else:
                    source_url = getattr(page, "url", "") or getattr(page, "source_url", "")
            
            content = markdown_text or ""
            # Clean up the exact same way as before
            # 1. Remove markdown images entirely (e.g. ![AltText](URL))
            content = re.sub(r'!\[[^\]]*\]\([^\)]*\)', '', content)
            
            # 2. Remove markdown links but keep the text for cleaner RAG chunking
            content = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', content)
            
            # 3. Remove bare http/https URLs that weren't caught by the markdown link regex
            content = re.sub(r'https?://[^\s]+', '', content)
            
            # 4. Remove leftover standalone `!` marks that were attached to orphaned text (like !icon)
            content = re.sub(r'![a-zA-Z0-9_-]+', '', content)
            
            page_data = {
                "source_url": source_url,
                "title": title,
                "description": desc,
                "content_markdown": content,
            }

            scraped_data.append(page_data)

        # Save to JSON
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(scraped_data, f, ensure_ascii=False, indent=2)
            
        print(f"\n🎉 Process complete! Cleaned and saved {len(scraped_data)} pages.")
        print(f"💾 Data saved to: {output_file}")

    except Exception as e:
        print(f"❌ Failed to crawl {target_url}. Error: {e}")

if __name__ == "__main__":
    scrape_tawuniya_products()