import urllib.parse
import re
from fastapi import FastAPI, HTTPException
from playwright.sync_api import sync_playwright

app = FastAPI()

def transform_url(raw_ts_url):
    parsed_url = urllib.parse.urlparse(raw_ts_url)
    query_params = urllib.parse.parse_qs(parsed_url.query)
    m_value = query_params.get('m', [None])[0]
    clean_path = re.sub(r'_\d+\.ts$', '.m3u8', parsed_url.path)
    new_url = f"{parsed_url.scheme}://{parsed_url.netloc}{clean_path}"
    if m_value:
        new_url += f"?start={m_value}"
    return new_url

@app.get("/extract")
def extract(url: str):
    if not url:
        raise HTTPException(status_code=400, detail="No URL provided")

    with sync_playwright() as p:
        # Optimized for Render's limited resources
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        context = browser.new_context()
        page = context.new_page()

        found_url = {"result": None}

        def intercept_request(request):
            if "RolexCoderZ.php" in request.url:
                params = urllib.parse.parse_qs(urllib.parse.urlparse(request.url).query)
                if 'path' in params:
                    found_url["result"] = transform_url(params['path'][0])

        page.on("request", intercept_request)
        
        try:
            page.goto(url, wait_until="load", timeout=30000)
            page.wait_for_timeout(5000) 
        except Exception:
            pass # We return what we found regardless of page timeout

        browser.close()
        
        if found_url["result"]:
            return {"status": "success", "extracted_url": found_url["result"]}
        else:
            return {"status": "error", "message": "Link not found"}
