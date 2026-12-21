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

# 뉴스 제목에 반드시 하나 이상 포함되어야 하는 핵심 키워드
MUST_KEYWORDS = ["이벤트", "할인", "프로모션", "세일", "쿠폰", "신메뉴", "혜택", "캐시백", "페이백", "지원금", "무료"]

CATEGORIES = {
    "gov": {
        "name": "정부/청년지원금",
        "direct_urls": [
            "https://www.youthcenter.go.kr/jynEmpSptNew/jynEmpSptList.do",
            "https://www.gov.kr/portal/rcvfvrSvc/main",
            "https://hyetaekmoa.kr/"
        ],
        "brands": ["청년지원금", "보조금24", "온통청년"]
    },
    "card": {
        "name": "카드 캐시백·페이백",
        "direct_urls": [
            "https://www.wooricard.com/dcmw/yh1/bnf/bnf01/M1BNF101S00.do",
            "https://www.hanacard.co.kr/OPI41000000D.web"
        ],
        "brands": ["신한카드", "현대카드", "우리카드", "하나카드"]
    },
    "life": {
        "name": "교통·통신·생활비",
        "direct_urls": [
            "https://korea-pass.kr/"
        ],
        "brands": ["K-패스", "알뜰폰", "통신사 멤버십"]
    },
    "culture": {
        "name": "문화·여행",
        "direct_urls": [
            "https://korean.visitkorea.or.kr/main/main.do"
        ],
        "brands": ["고궁 무료입장", "숙박세일", "CGV", "롯데시네마", "메가박스"]
    },
    "cafe": {
        "name": "카페",
        "direct_urls": [
            "https://www.mega-mgccoffee.com/bbs/?bbs_category=3",
            "https://composecoffee.com/event",
            "https://mmthcoffee.com/#new",
            "https://www.baristapaulbassett.co.kr/whatsNews/event/List.pb",
            "https://paikdabang.com/news/?cate=event",
            "https://sulbing.com/index.php",
            "https://www.gong-cha.co.kr/brand/content/eventlist"
        ],
        "brands": ["메가커피", "컴포즈커피", "매머드커피", "스타벅스", "폴바셋", "빽다방", "설빙", "공차"]
    },
    "bakery": {
        "name": "간식/베이커리",
        "direct_urls": [
            "https://www.paris.co.kr/",
            "https://www.paris.co.kr/promotion/",
            "https://www.tlj.co.kr:7008/community/event_tpl/list.asp",
            "https://www.sungsimdang.co.kr/51"
        ],
        "brands": ["파리바게뜨", "뚜레쥬르", "성심당", "아티제"]
    },
    "food": {
        "name": "외식(식당)",
        "direct_urls": [
            "https://www.mcdonalds.co.kr/kor/promotion/list",
            "https://www.burgerking.co.kr/event/ongoing",
            "https://www.lotteeatz.com/event/main",
            "https://momstouch.co.kr/promotion/list.php",
            "https://blog.naver.com/smartbaedal"
        ],
        "brands": ["맥도날드", "버거킹", "롯데리아", "맘스터치", "배달의민족", "쿠팡이츠", "요기요"]
    },
    "fashion": {
        "name": "패션",
        "direct_urls": [
            "https://www.musinsa.com/main/musinsa/sale?gf=A",
            "https://www.29cm.co.kr/store/event",
            "https://mobile.a-bly.com/",
            "https://www.uniqlo.com/kr/ko/feature/limited-offers/women",
            "https://www.uniqlo.com/kr/ko/feature/sale/women",
            "https://display-topten10.goodwearmall.com/event/list",
            "https://www.spao.com/"
        ],
        "brands": ["무신사", "29CM", "에이블리", "지그재그", "유니클로", "탑텐", "스파오"]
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
        f"다음은 '{source_name}' 공식 홈페이지/이벤트 페이지 텍스트입니다. "
        "실제 진행 중인 이벤트, 할인, 프로모션, 신메뉴 정보만 골라 1~2문장으로 핵심만 요약해 주세요. "
        "만약 메뉴 이름이나 로그인 안내 등 쓸데없는 내용뿐이라면 '공식 이벤트 페이지에서 최신 혜택을 확인하세요.'라고만 답하세요.\n\n"
        f"텍스트:\n{raw_text[:2800]}"
    )
    payload = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}]
    }).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=15) as res:
            data = json.loads(res.read().decode("utf-8"))
            return data["candidates"][0]["content"]["parts"][0]["text"].strip()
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
            if len(text) < 100:
                print(f"[Direct Fetch Skipped - Too Short] {url}")
                return None
            summary = summarize_with_gemini(text, title)
            print(f"[Direct Fetch OK] {url}")
            return {
                "source": "공식 홈페이지",
                "title": f"[{domain}] {title[:40]}",
                "desc": summary or "공식 이벤트 페이지에서 최신 신메뉴·할인·이벤트 정보를 직접 확인하세요.",
                "link": url,
                "pubDate": datetime.now(KST).strftime("%Y-%m-%d 기준")
            }
    except Exception as e:
        print(f"[Direct Fetch Skipped] {url}: {e}")
        return None

def fetch_google_rss_strict(brand, limit=2):
    # 해당업체 + (이벤트 OR 할인 OR 프로모션 OR 세일 OR 신메뉴) 최근 7일 검색
    rss_query = f'"{brand}" (이벤트 OR 할인 OR 프로모션 OR 세일 OR 신메뉴) when:7d'
    url = f"https://news.google.com/rss/search?q={urllib.parse.quote(rss_query)}&hl=ko&gl=KR&ceid=KR:ko"
    items = []
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=10) as res:
            root = ET.fromstring(res.read())
            for item in root.findall(".//item"):
                title = clean_text(item.findtext("title"))
                link = item.findtext("link")
                pub = item.findtext("pubDate")

                # 제목에 브랜드명과 핵심 키워드가 모두 들어있는 진짜 소식만 통과
                if brand.replace(" ", "") not in title.replace(" ", ""):
                    continue
                if not any(kw in title for kw in MUST_KEYWORDS):
                    continue

                items.append({
                    "source": "최근 7일 뉴스",
                    "title": title,
                    "desc": f"'{brand}' 관련 최근 7일 이내 이벤트·할인 소식입니다.",
                    "link": link,
                    "pubDate": pub or ""
                })
                if len(items) >= limit:
                    break
    except Exception as e:
        print(f"[Google RSS Error] {brand}: {e}")
    return items

def main():
    result = {
        "updatedAt": datetime.now(KST).strftime("%Y-%m-%d %H:%M KST"),
        "categories": {}
    }

    for cat_id, info in CATEGORIES.items():
        collected = []

        # 1순위: 공식 홈페이지 직접 수집 + Gemini 요약
        for url in info.get("direct_urls", []):
            item = fetch_direct_page(url)
            if item:
                collected.append(item)

        # 2순위: 업체명 + 핵심 키워드 필터링이 적용된 최근 7일 뉴스
        seen_titles = set()
        for brand in info["brands"]:
            for item in fetch_google_rss_strict(brand, limit=2):
                key = item["title"][:25]
                if key and key not in seen_titles:
                    seen_titles.add(key)
                    collected.append(item)

        result["categories"][cat_id] = collected[:18]

    with open("events.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print("events.json updated successfully!")

if __name__ == "__main__":
    main()
