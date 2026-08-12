from ddgs import DDGS

RESULT_PAGE = 10
PAGES = 5

def search_scrape(search):
    all_results = []
    try:
        raw = list(DDGS().text(search, max_results=PAGES * RESULT_PAGE, region="in-en"))
        for r in raw:
            item = {
                "title": r.get("title", "").strip(),
                "link": r.get("href", "").strip(),
            }
            all_results.append(item)
    except Exception as e:
        print(f"Error: {e}")
    return all_results


def skip_web(all_results):
    no_need = [
        "justdial.com", "indiamart.com", "tradeindia.com", "youtube.com",
        "instagram.com", "amazon.in", "flipkart.com", "exportersindia.com",
        "cnbctv18.com", "hamleys.in", "cardekho.com", "video-bookmark.com",
        "indianyellowpages.com", "distributorsearchindia.net", "www.jiomart.com", "in.linkedin.com",
        "www.eindiabusiness.com", "www.quora.com", "www.incometax.gov.in",
        "www.google.com", "www.sitelike.org", "www.accio.com", "http://www.sanplast.in/","www.agroinfomart.com",
        "www.plasticcontainers.in", "www.msmeonline.tn.gov.in", "www.gadgets360.com", "www.vijaysales.com",
        "www.traderexporter.com", "en.wikipedia.org1",
        
    ]
    return [
        item for item in all_results
        if item["link"].startswith("http") and not any(bad in item["link"] for bad in no_need)
    ]


def get_search_results(query):
    results = search_scrape(query)
    results = skip_web(results)
    return results
