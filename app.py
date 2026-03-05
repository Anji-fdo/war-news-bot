import feedparser
import requests
import json
import time
import os

# --- 1. CONFIGURATION (සැකසුම්) ---
# මෙතැනට ඔයාගේ Groq API Key එක ඇතුළත් කරන්න
GROQ_API_KEY = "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"
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"

# පුවත් මූලාශ්‍ර 8
news_sources = [
    "https://techcrunch.com/feed/",
    "https://www.theverge.com/rss/index.xml",
    "https://openai.com/news/rss.xml",
    "https://thenextweb.com/feed",
    "https://www.wired.com/feed/rss",
    "https://news.ycombinator.com/rss",
    "https://phys.org/rss-feed/",
    "https://www.technologyreview.com/feed/"
]

# අපිට අවශ්‍ය විශේෂ මාතෘකා
target_keywords = ["AI", "Artificial Intelligence", "Software", "Development", "Science", "Space", "Robot", "Tech", "Future", "Apple", "Google", "Tesla", "Nvidia"]

def get_all_news():
    """වෙබ් අඩවි 8ම පරීක්ෂා කර පුවත් ලැයිස්තුවක් සාදයි"""
    print("🔎 වෙබ් අඩවි පරීක්ෂා කරමින් පවතී. කරුණාකර රැඳී සිටින්න...")
    news_list = []
    seen_titles = set()

    for url in news_sources:
        try:
            feed = feedparser.parse(url)
            source_name = feed.feed.get('title', 'Tech Source')
            
            for entry in feed.entries[:8]: # එක අඩවියකින් පුවත් 8ක් දක්වා බලමු
                title = entry.title
                summary = entry.get('summary', '')
                
                # එකම පුවත නැවත ගැනීම වැළැක්වීම සහ Keywords පරීක්ෂාව
                if title not in seen_titles:
                    if any(key.lower() in title.lower() or key.lower() in summary.lower() for key in target_keywords):
                        news_list.append({
                            "source": source_name,
                            "title": title,
                            "summary": summary[:600] # AI එකට විස්තරාත්මකව ලිවීමට සාරාංශය ලබා දීම
                        })
                        seen_titles.add(title)
        except Exception as e:
            print(f"⚠️ Error reading {url}: {e}")
            continue
            
    return news_list

def generate_fb_post(news_item):
    """එක් පුවතක් ගෙන එයට අදාළ සම්පූර්ණ Facebook පෝස්ට් එකක් සාදයි"""
    prompt = f"""
    ඔබ ජනප්‍රිය තාක්ෂණික ලේඛකයෙක් සහ Facebook Influencer කෙනෙක්. 
    පහත දක්වා ඇති පුවත ඇසුරෙන් ආකර්ෂණීය සහ Viral විය හැකි සිංහල Facebook පෝස්ට් එකක් නිර්මාණය කරන්න.

    පුවතේ විස්තර:
    - මූලාශ්‍රය: {news_item['source']}
    - මාතෘකාව: {news_item['title']}
    - සාරාංශය: {news_item['summary']}

    පෝස්ට් එකේ තිබිය යුතු ගුණාංග:
    1. මුලින්ම ඉතා ආකර්ෂණීය සිංහල Hook එකක් (Emoji සමඟ).
    2. ඉතා ස්වභාවික, මිත්‍රශීලී (Professional Casual) සිංහල භාෂාව භාවිතා කරන්න.
    3. මෙම තාක්ෂණය හෝ පුවත සාමාන්‍ය අපිට හෝ මෘදුකාංග ක්ෂේත්‍රයට වැදගත් වෙන්නේ ඇයි කියලා පැහැදිලි කරන්න.
    4. අවසානයේදී පාඨකයන්ගෙන් ප්‍රශ්නයක් අසන්න (Engagement) සහ අදාළ Hashtags 5-8ක් එකතු කරන්න.
    """
    
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": "llama-3.3-70b-versatile",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.7
    }
    
    try:
        response = requests.post(GROQ_URL, headers=headers, json=payload)
        if response.status_code == 200:
            return response.json()['choices'][0]['message']['content']
        else:
            return f"❌ AI Error ({response.status_code}): {response.text}"
    except Exception as e:
        return f"❌ Request Error: {e}"

# --- 2. MAIN PROCESS (ප්‍රධාන ක්‍රියාවලිය) ---
if __name__ == "__main__":
    # පරණ ෆයිල් එකක් තිබේ නම් එය ඉවත් කරමු
    if os.path.exists("today_posts.txt"):
        os.remove("today_posts.txt")

    all_extracted_news = get_all_news()
    total = len(all_extracted_news)
    
    print(f"✅ පුවත් {total} ක් හමු වුණා. පෝස්ට් නිර්මාණය කිරීම අරඹනවා...\n")

    for i, news in enumerate(all_extracted_news):
        print(f"⏳ [{i+1}/{total}] පෝස්ට් එක ලියමින් පවතී: {news['title'][:50]}...")
        
        final_post = generate_fb_post(news)
        
        # Terminal එකේ පෙන්වීම
        print(f"\n📢 --- POST {i+1} ---")
        print(final_post)
        print("-" * 60)

        # File එකට සේව් කිරීම
        with open("today_posts.txt", "a", encoding="utf-8") as f:
            f.write(f"--- POST {i+1} ---\nSource: {news['source']}\nTitle: {news['title']}\n\n{final_post}\n\n{'='*40}\n\n")

        # Rate limit එකෙන් බේරීමට තත්පර 2ක විවේකයක්
        time.sleep(2)

    print(f"\n✨ වැඩේ ඉවරයි! පෝස්ට් {total} ම නිර්මාණය කර 'today_posts.txt' ගොනුවේ සුරැකුවා.")