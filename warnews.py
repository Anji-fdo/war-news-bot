import feedparser
import requests
import json
import time
import os
from datetime import datetime

# --- CONFIGURATION (සැකසුම්) ---
GROQ_API_KEY = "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"
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
HF_API_TOKEN = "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"
# අලුත්ම Router URL එක මෙන්න
HF_IMAGE_MODEL_URL = "https://router.huggingface.co/hf-inference/models/stabilityai/stable-diffusion-xl-base-1.0"

# යුද පුවත් සඳහා විශ්වාසවන්ත මූලාශ්‍ර
news_sources = [
    "https://www.aljazeera.com/xml/rss/all.xml",
    "http://feeds.bbci.co.uk/news/world/middle_east/rss.xml",
    "https://www.reutersagency.com/feed/",
    "https://www.france24.com/en/middle-east/rss"
]

target_keywords = ["Iran", "Israel", "US", "War", "Conflict", "Missile", "Attack", "Hezbollah", "Tehran", "Gaza", "Military", "Pentagon"]

# --- FUNCTIONS ---

def get_all_news():
    print("🔎 යුද පුවත් පරීක්ෂා කරමින් පවතී...")
    news_list = []
    seen_titles = set()

    for url in news_sources:
        try:
            feed = feedparser.parse(url)
            source_name = feed.feed.get('title', 'Global News')
            for entry in feed.entries[:3]:
                title = entry.title
                summary = entry.get('summary', '')
                
                # Real Image URL එක සොයාගැනීම
                img_url = None
                if 'media_content' in entry:
                    img_url = entry.media_content[0]['url']
                elif 'links' in entry:
                    for link in entry.links:
                        if 'image' in link.get('type', ''):
                            img_url = link.href

                if title not in seen_titles:
                    if any(key.lower() in title.lower() or key.lower() in summary.lower() for key in target_keywords):
                        news_list.append({
                            "source": source_name,
                            "title": title,
                            "summary": summary[:600],
                            "real_image": img_url
                        })
                        seen_titles.add(title)
        except Exception as e:
            print(f"⚠️ Error: {url} කියවීමට නොහැක.")
    return news_list

def generate_fb_post(news_item):
    prompt = f"""
    ඔබ ජාත්‍යන්තර පුවත් විශ්ලේෂකයෙක්. පහත යුද පුවත ඇසුරෙන් බරපතල සහ ආකර්ෂණීය සිංහල පෝස්ට් එකක් ලියන්න.
    මූලාශ්‍රය: {news_item['source']} | මාතෘකාව: {news_item['title']}
    
    1. 'BREAKING NEWS' වැනි ප්‍රබල ආරම්භයක් ගන්න.
    2. පුවතේ වැදගත්කම සහ ලෝකයට වන බලපෑම පැහැදිලි කරන්න.
    3. අවසානයේEngagement ප්‍රශ්නයක් සහ Hashtags 5-8ක් දමන්න.
    """
    headers = {"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"}
    payload = {"model": "llama-3.3-70b-versatile", "messages": [{"role": "user", "content": prompt}], "temperature": 0.6}
    
    response = requests.post(GROQ_URL, headers=headers, json=payload)
    return response.json()['choices'][0]['message']['content'] if response.status_code == 200 else "Post generation failed."

def download_real_image(url, path):
    try:
        res = requests.get(url, timeout=15)
        if res.status_code == 200:
            with open(path, 'wb') as f: f.write(res.content)
            return True
    except: return False
    return False

def generate_ai_image(prompt_text, path):
    headers = {"Authorization": f"Bearer {HF_API_TOKEN}"}
    payload = {"inputs": f"{prompt_text}, cinematic news photo, dramatic, 8k"}
    for attempt in range(2):
        res = requests.post(HF_IMAGE_MODEL_URL, headers=headers, json=payload)
        if res.status_code == 200:
            with open(path, 'wb') as f: f.write(res.content)
            return True
        time.sleep(15)
    return False

# --- MAIN ---
if __name__ == "__main__":
    current_date = datetime.now().strftime("%Y-%m-%d")
    output_folder = "war_posts"
    img_folder = os.path.join(output_folder, "images")
    if not os.path.exists(img_folder): os.makedirs(img_folder)

    news_items = get_all_news()
    print(f"✅ පුවත් {len(news_items)} ක් හමු වුණා.\n")

    for i, news in enumerate(news_items):
        print(f"--- Processing {i+1}/{len(news_items)} ---")
        post_text = generate_fb_post(news)
        img_name = f"war_post_{i+1}_{current_date}.png"
        img_path = os.path.join(img_folder, img_name)

        success = False
        if news['real_image']:
            print("📸 Real Image එකක් බාගත කරමින්...")
            success = download_real_image(news['real_image'], img_path)
        
        if not success:
            print("🤖 AI Image එකක් සාදමින්...")
            success = generate_ai_image(news['title'], img_path)

        print(f"\n📢 POST {i+1}:\n{post_text}\n{'='*40}")
        time.sleep(5)

        # File එකට සේව් කිරීම (මේ කොටස loop එක ඇතුළට දාන්න)
        posts_file_path = os.path.join(output_folder, f"war_posts_{current_date}.txt")
        with open(posts_file_path, "a", encoding="utf-8") as f:
            f.write(f"--- POST {i+1} ---\n")
            f.write(f"Source: {news['source']}\nTitle: {news['title']}\n")
            f.write(f"Image Path: {img_path}\n\n")
            f.write(f"{post_text}\n\n{'='*50}\n\n")