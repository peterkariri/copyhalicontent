import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import os
import json
import time

BASE_URL = "https://haliaccess.org/"
VISITED = set()

# folders
os.makedirs("output/images", exist_ok=True)
os.makedirs("output/content", exist_ok=True)


def get_soup(url):
    try:
        res = requests.get(url, timeout=10)
        res.raise_for_status()
        return BeautifulSoup(res.text, "html.parser")
    except:
        return None


def save_image(img_url, index):
    try:
        img_data = requests.get(img_url, timeout=10).content
        filename = f"output/images/img_{index}.jpg"
        with open(filename, "wb") as f:
            f.write(img_data)
        return filename
    except:
        return None


def extract_content(soup, url):
    data = {
        "url": url,
        "title": soup.title.string if soup.title else "",
        "headings": [],
        "paragraphs": [],
        "images": []
    }

    # headings
    for tag in ["h1", "h2", "h3"]:
        for h in soup.find_all(tag):
            text = h.get_text(strip=True)
            if text:
                data["headings"].append(text)

    # paragraphs
    for p in soup.find_all("p"):
        text = p.get_text(strip=True)
        if text:
            data["paragraphs"].append(text)

    # images
    imgs = soup.find_all("img")
    for i, img in enumerate(imgs):
        src = img.get("src") or img.get("data-src")
        if not src:
            continue

        full_url = urljoin(url, src)
        saved = save_image(full_url, f"{len(data['images'])}_{i}")
        if saved:
            data["images"].append(saved)

    return data


def get_internal_links(soup, base_url):
    links = set()
    for a in soup.find_all("a", href=True):
        href = a["href"]
        full_url = urljoin(base_url, href)

        # only same domain
        if urlparse(full_url).netloc == urlparse(BASE_URL).netloc:
            if "#" not in full_url:
                links.add(full_url)

    return links


def crawl(url, depth=2):
    if depth == 0 or url in VISITED:
        return

    print(f"Scraping: {url}")
    VISITED.add(url)

    soup = get_soup(url)
    if not soup:
        return

    # extract content
    data = extract_content(soup, url)

    # save JSON
    filename = url.replace("https://", "").replace("/", "_")
    with open(f"output/content/{filename}.json", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

    # find more links
    links = get_internal_links(soup, url)

    time.sleep(1)  # be respectful

    for link in links:
        crawl(link, depth - 1)


if __name__ == "__main__":
    crawl(BASE_URL, depth=2)
    print("✅ Done scraping")