import feedparser
import requests
import json
import time
import os
from datetime import datetime

# --- CONFIGURATION (සැකසුම්) ---
# 1. Groq API Key - සිංහල පෝස්ට් නිර්මාණයට
GROQ_API_KEY = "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"
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"

# 2. Hugging Face API Token - Image නිර්මාණයට
# https://huggingface.co/settings/tokens වෙත ගොස් 'write' access ඇති token එකක් ගන්න
HF_API_TOKEN = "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"
# අපි පාවිච්චි කරන Image Generation Model එක (මේක හොදට වැඩ කරන free model එකක්)
HF_IMAGE_MODEL_URL = "https://router.huggingface.co/hf-inference/models/stabilityai/stable-diffusion-xl-base-1.0"

# 3. පුවත් මූලාශ්‍ර 8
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

# 4. අපිට අවශ්‍ය විශේෂ මාතෘකා
target_keywords = ["AI", "Artificial Intelligence", "Software", "Development", "Science", "Space", "Robot", "Tech", "Future", "Apple", "Google", "Tesla", "Nvidia"]

# --- HELPER FUNCTIONS (උදව්කාරක functions) ---

def get_all_news():
    """වෙබ් අඩවි 8ම පරීක්ෂා කර පුවත් ලැයිස්තුවක් සාදයි"""
    print("🔎 වෙබ් අඩවි පරීක්ෂා කරමින් පවතී. කරුණාකර රැඳී සිටින්න...")
    news_list = []
    seen_titles = set()

    for url in news_sources:
        try:
            feed = feedparser.parse(url)
            source_name = feed.feed.get('title', 'Tech Source')
            
            for entry in feed.entries[:2]:
                title = entry.title
                summary = entry.get('summary', '')
                
                if title not in seen_titles:
                    if any(key.lower() in title.lower() or key.lower() in summary.lower() for key in target_keywords):
                        news_list.append({
                            "source": source_name,
                            "title": title,
                            "summary": summary[:600]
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

def generate_image(prompt_text, image_name, target_folder):
    headers = {"Authorization": f"Bearer {HF_API_TOKEN}"}
    payload = {"inputs": prompt_text}

    # පින්තූරය save විය යුතු නිවැරදි path එක හදමු
    full_image_path = os.path.join(target_folder, f"{image_name}.png")

    print(f"🖼️ Image එක නිර්මාණය කරමින්: '{prompt_text[:50]}...'")
    
    # Model එක load වෙනකම් උපරිම 3 පාරක් try කරන්න (Error 503 සඳහා)
    for attempt in range(3):
        response = requests.post(HF_IMAGE_MODEL_URL, headers=headers, json=payload)
        if response.status_code == 200:
            with open(full_image_path, "wb") as f:
                f.write(response.content)
            print(f"✅ Image එක සේව් කළා: {full_image_path}")
            return full_image_path
        elif response.status_code == 503:
            print("⏳ Model එක load වෙනවා... තත්පර 20ක් ඉමු...")
            time.sleep(20)
        else:
            print(f"❌ Image Error ({response.status_code}): {response.text}")
            break
    return None

# --- MAIN PROCESS (ප්‍රධාන ක්‍රියාවලිය) ---
if __name__ == "__main__":
    current_date = datetime.now().strftime("%Y-%m-%d")
    output_folder = "daily_posts"
    if not os.path.exists(output_folder):
        os.makedirs(output_folder)
        
    posts_file_path = os.path.join(output_folder, f"posts_{current_date}.txt")
    images_folder_path = os.path.join(output_folder, "images")
    if not os.path.exists(images_folder_path):
        os.makedirs(images_folder_path)

    all_extracted_news = get_all_news()
    total = len(all_extracted_news)
    
    print(f"✅ පුවත් {total} ක් හමු වුණා. පෝස්ට් සහ Images නිර්මාණය කිරීම අරඹනවා...\n")

    for i, news in enumerate(all_extracted_news):
        print(f"\n--- Processing Post {i+1}/{total} ---")
        print(f"⏳ පෝස්ට් එක ලියමින්: {news['title'][:50]}...")
        
        final_post_text = generate_fb_post(news)
        
        # Image prompt එක සිංහලෙන් ඉංග්‍රීසි වලට හරවමු
        # (Groq API එකෙන් කෙටි Image prompt එකක් හදමු)
        image_prompt_gen_payload = {
            "model": "llama-3.3-70b-versatile",
            "messages": [{"role": "user", "content": f"Create a short (max 15 words) English image generation prompt from this news title: {news['title']}. Focus on futuristic, technology, or AI themes. Example: 'futuristic robot working in data center, vibrant colors'."}],
            "temperature": 0.5
        }
        headers_groq = {"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"}
        
        try:
            image_prompt_response = requests.post(GROQ_URL, headers=headers_groq, json=image_prompt_gen_payload)
            if image_prompt_response.status_code == 200:
                image_prompt_en = image_prompt_response.json()['choices'][0]['message']['content'].strip()
                print(f"⚡ Image Prompt (EN): {image_prompt_en}")
                # Main process එක ඇතුළේ image generate කරන පේළිය මෙහෙම වෙන්න ඕනේ:
                image_path = generate_image(image_prompt_en, f"post_{i+1}_{current_date}", images_folder_path)
            else:
                image_path = None
                print(f"❌ Could not generate English prompt: {image_prompt_response.text}")
        except Exception as e:
            image_path = None
            print(f"❌ Error in generating English prompt: {e}")


        # Terminal එකේ පෙන්වීම
        print(f"\n📢 --- POST {i+1} ---")
        print(final_post_text)
        if image_path:
            print(f"🖼️ Image Path: {image_path}")
        print("=" * 70 + "\n")

        # File එකට සේව් කිරීම
        with open(posts_file_path, "a", encoding="utf-8") as f:
            f.write(f"--- POST {i+1} ({datetime.now().strftime('%H:%M')}) ---\n")
            f.write(f"Source: {news['source']}\nTitle: {news['title']}\n")
            if image_path:
                f.write(f"Image File: {image_path}\n")
            f.write(f"\n{final_post_text}\n\n{'='*50}\n\n")

        # Rate limit එකෙන් බේරීමට තත්පර 5ක විවේකයක් (Image Gen එකට වැඩිපුර වෙලා යනවා)
        time.sleep(10)

    print(f"\n✨ වැඩේ ඉවරයි! පෝස්ට් {total} ම නිර්මාණය කර '{posts_file_path}' ගොනුවේ සුරැකුවා.")
    print(f"සියලුම Images '{images_folder_path}' ෆෝල්ඩරයේ තියෙනවා.")