import json
import re
import os
import html
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

# 각 카테고리별: 공식 이벤트 페이지(직접 시도) + 최근 7일 구글 뉴스(보완)
CATEGORIES = {
    "gov": {
        "name": "정부/청년지원금",
        "direct_urls": [
            "https://www.youthcenter.go.kr/jynEmpSptNew/jynEmpSptList.do",
            "https://www.gov.kr/portal/rcvfvrSvc/main"
        ],
        "queries": ["청년 지원금 신청", "보조금24 혜택", "온통청년 지원"]
    },
    "card": {
        "name": "카드 캐시백·페이백",
        "direct_urls": [
            "https://www.wooricard.com/dcmw/yh1/bnf/bnf01/M1BNF101S00.do",
            "https://www.hanacard.co.kr/OPI41000000D.web"
        ],
        "queries": ["신한카드 캐시백 이벤트", "현대카드 이벤트 캐시백", "우리카드 하나카드 이벤트"]
    },
    "life": {
        "name": "교통·통신·생활비",
        "direct_urls": [
            "https://korea-pass.kr/"
        ],
        "queries": ["K-패스 교통비 환급", "알뜰폰 특가 이벤트", "통신사 멤버십 할인"]
    },
    "culture": {
        "name": "문화·여행",
        "direct_urls": [
            "https://korean.visitkorea.or.kr/main/main.do"
        ],
        "queries": ["무료 전시 고궁 무료입장", "숙박세일 항공권 특가", "영화관 할인 쿠폰"]
    },
    "cafe": {
        "name": "카페",
        "direct_urls": [
            "https://www.mega-mgccoffee.com/bbs/?bbs_category=1",
            "https://composecoffee.com/notice"
        ],
        "queries": ["메가커피 컴포즈 할인 이벤트", "스타벅스 할인 이벤트", "매머드 텐퍼센트 할인"]
    },
    "bakery": {
        "name": "간식/베이커리",
        "direct_urls": [
            "https://www.paris.co.kr/promotion/",
            "https://www.tlj.co.kr:7008/community/news/list.asp"
        ],
        "queries": ["파리바게뜨 뚜레쥬르 할인 이벤트", "성심당 아티제 이벤트"]
    },
    "food": {
        "name": "외식(식당)",
        "direct_urls": [],
        "queries": ["외식 프랜차이즈 할인 이벤트", "배달의민족 쿠팡이츠 쿠폰"]
    },
    "fashion": {
        "name": "패션",
        "direct_urls": [],
        "queries": ["무신사 세일 쿠폰 이벤트", "에이블리 29CM 크림 세일", "유니클로 탑텐 자라 스파오 세일"]
    }
}

def clean_text(text):
    if not text:
        return ""
    text = html.unescape(text)
    text = re.sub(r"<script[^>]*>.*?</script>", " ", text, flags=re.S | re.I)
    text = re.sub(r"<style[^>]*>.*?</style>", " ", text, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()

def summarize_with_gemini(raw_text, source_name):
    if not GEMINI_API_KEY or not raw_text:
        return None
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent?key={urllib.parse.quote(GEMINI_API_KEY)}"
    prompt = (
        f"다음은 '{source_name}' 이벤트/할인 페이지에서 추출한 텍스트입니다. "
        "실제 진행 중인 이벤트나 할인·혜택 정보만 골라 1~2문장으로 핵심만 요약해 주세요. "
        "기간이나 할인율이 보이면 꼭 포함하고, 이벤트 내용을 찾기 어려우면 '공식 이벤트 페이지에서 최신 혜택을 확인하세요.'라고만 답하세요.\n\n"
        f"텍스트:\n{raw_text[:2500]}"
    )
    payload = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}]
    }).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=15) as res:
            data = json.loads(res.read().decode("utf-8"))
            summary = data["candidates"][0]["content"]["parts"][0]["text"].strip()
            return summary
    except Exception as e:
        print(f"[Gemini API Error] {source_name}: {e}")
        return None

def fetch_direct_page(url):
    domain = urllib.parse.urlparse(url).netloc
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=10) as res:
            raw_html = res.read().decode("utf-8", errors="ignore")
            title_match = re.search(r"<title[^>]*>(.*?)</title>", raw_html, flags=re.S | re.I)
            title = clean_text(title_match.group(1)) if title_match else domain
            text = clean_text(raw_html)
            if len(text) < 80:
                return None
            summary = summarize_with_gemini(text, title)
            return {
                "source": "공식 홈페이지",
                "title": f"[{domain}] {title[:40]}",
                "desc": summary or "공식 이벤트 페이지에서 최신 할인·혜택 정보를 직접 확인하세요.",
                "link": url,
                "pubDate": datetime.now(KST).strftime("%Y-%m-%d 기준")
            }
    except Exception as e:
        print(f"[Direct Fetch Skipped] {url}: {e}")
        return None

def fetch_google_rss_7d(query, limit=3):
    # when:7d 를 붙여 최근 7일 이내 기사만 수집
    rss_query = f"{query} when:7d"
    url = f"https://news.google.com/rss/search?q={urllib.parse.quote(rss_query)}&hl=ko&gl=KR&ceid=KR:ko"
    items = []
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=10) as res:
            root = ET.fromstring(res.read())
            for item in root.findall(".//item")[:limit]:
                title = clean_text(item.findtext("title"))
                link = item.findtext("link")
                pub = item.findtext("pubDate")
                items.append({
                    "source": "최근 7일 뉴스",
                    "title": title,
                    "desc": f"'{query}' 관련 최근 7일 이내 소식입니다.",
                    "link": link,
                    "pubDate": pub or ""
                })
    except Exception as e:
        print(f"[Google RSS Error] {query}: {e}")
    return items

def main():
    result = {
        "updatedAt": datetime.now(KST).strftime("%Y-%m-%d %H:%M KST"),
        "categories": {}
    }

    for cat_id, info in CATEGORIES.items():
        collected = []

        # 1순위: 공식 홈페이지 직접 시도
        for url in info.get("direct_urls", []):
            item = fetch_direct_page(url)
            if item:
                collected.append(item)

        # 2순위: 최근 7일 이내 구글 뉴스 보완
        seen_titles = set()
        for q in info["queries"]:
            for item in fetch_google_rss_7d(q, limit=3):
                key = item["title"][:25]
                if key and key not in seen_titles:
                    seen_titles.add(key)
                    collected.append(item)

        result["categories"][cat_id] = collected[:12]

    with open("events.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print("events.json updated successfully!")

if __name__ == "__main__":
    main()
