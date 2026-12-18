import json
import re
import html
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))

CATEGORIES = {
    "gov": {
        "name": "정부/청년지원금",
        "queries": ["청년 지원금 신청", "보조금24 혜택", "온통청년 지원"]
    },
    "card": {
        "name": "카드 캐시백·페이백",
        "queries": ["신한카드 캐시백 이벤트", "현대카드 이벤트 캐시백", "우리카드 하나카드 이벤트"]
    },
    "life": {
        "name": "교통·통신·생활비",
        "queries": ["K-패스 교통비 환급", "알뜰폰 특가 이벤트", "통신사 멤버십 할인"]
    },
    "culture": {
        "name": "문화·여행",
        "queries": ["무료 전시 고궁 무료입장", "숙박세일 항공권 특가", "영화관 할인 쿠폰"]
    },
    "cafe": {
        "name": "카페",
        "queries": ["메가커피 컴포즈 할인 이벤트", "스타벅스 할인 이벤트", "매머드 텐퍼센트 할인"]
    },
    "bakery": {
        "name": "간식/베이커리",
        "queries": ["파리바게뜨 뚜레쥬르 할인 이벤트", "성심당 아티제 이벤트"]
    },
    "food": {
        "name": "외식(식당)",
        "queries": ["외식 프랜차이즈 할인 이벤트", "배달의민족 쿠팡이츠 쿠폰"]
    },
    "fashion": {
        "name": "패션",
        "queries": ["무신사 세일 쿠폰 이벤트", "에이블리 29CM 크림 세일", "유니클로 탑텐 자라 스파오 세일"]
    }
}

def clean_text(text):
    if not text:
        return ""
    text = html.unescape(text)
    return re.sub(r"<[^>]+>", "", text).strip()

def fetch_google_rss(query, limit=3):
    url = f"https://news.google.com/rss/search?q={urllib.parse.quote(query)}&hl=ko&gl=KR&ceid=KR:ko"
    items = []
    try:
        with urllib.request.urlopen(url, timeout=10) as res:
            root = ET.fromstring(res.read())
            for item in root.findall(".//item")[:limit]:
                title = clean_text(item.findtext("title"))
                link = item.findtext("link")
                pub = item.findtext("pubDate")
                items.append({
                    "source": "구글 뉴스",
                    "query": query,
                    "title": title,
                    "desc": f"'{query}' 관련 최신 소식입니다.",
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
        seen_titles = set()
        for q in info["queries"]:
            for item in fetch_google_rss(q, limit=4):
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
