import json
import random
from pathlib import Path
import base64
from datetime import date
import requests
import time
from google import genai
from google.genai import types
from config import GEMINI_API_KEY, WP_SITE_URL, WP_USERNAME, WP_APP_PASSWORD


client = genai.Client(api_key=GEMINI_API_KEY)
auth_str = f"{WP_USERNAME}:{WP_APP_PASSWORD}"
encoded_auth = base64.b64encode(auth_str.encode()).decode()

def get_wp_display_name():
    url = f"{WP_SITE_URL}/wp-json/wp/v2/users/me"
    res = requests.get(
        url,
        headers={"Authorization": f"Basic {encoded_auth}"},
        timeout=20
    )
    res.raise_for_status()
    user = res.json()
    return user.get("name")  


def generate_formatted_content(topic_json):
    topic = topic_json["topic"]
    source_url = topic_json["source_url"]
    tags_dict = get_all_tags()
    existing_tag_names = ", ".join(tags_dict.keys())
    categories_str = "qa, skillup, lifeincompany, security, lifeinjapan, device, smalltalk"
    prompt = f"""
    1. 主題 '{topic}' に基づいて、会社のブログ記事（HTML形式）を日本語で作成してください。
    2. ブログ記事の内容に基づいて、適切で分かりやすい【日本語のタイトル】を1つ作成してください。
    3. 記事には大見出し・小見出しを含めてください。
    4. CSS（styleタグ・style属性・class属性）は一切使用しないでください。
    レイアウト制御（幅・余白・中央寄せ等）は含めないでください。
    5. 使用してよいHTMLタグは以下のみです：
    h1, h2, h3, p, ul, ol, li, strong, em, blockquote
    6. Unsplash検索用の英語キーワードを3つ出してください。
    7. さらに、この記事のカバー画像として、具体的にどのような画像を生成すべきか、1文で【日本語で】描写してください。
       例：「穏やかな雰囲気の日本庭園で、桜が咲き誇り、鳥がさえずっている様子。」
    8.カテゴリーについての説明：
        Q&A・困ったときは　Q&A・困ったときは　qa
        ナレッジ共有　—　skillup
        会社での生活　社会人マナー・ルール　lifeincompany
        情報セキュリティ　情報セキュリティと会社のルール　security
        日本での生活　生活とことば　	lifeinjapan
        社内の設備とマナー　設備ごとの利用ガイド　device
        雑談　雑談　smalltalk
    9.以下のルールを必ず守ってください。
        ・自分に言及する場合は、
        　必ず「{get_wp_display_name()}」を使用してください。
        ・自分の会社名に言及する場合は、必ず「株式会社ユー・シー・エル」を使用してください。
        ・日付や「本日」「現在」などの表現を使う場合は、
        　すべて【今日の日付】を指すものとして記述してください。
    10.記事の内容に含める情報は、可能な限り**2026年1月のIT/AI分野の最新ニュース・ツール・製品・コミュニティでの話題**を調べ、事実として引用してください。
        - 記事の説得力や信頼性を高めるため、公式発表、ニュースサイト、GitHubなどの情報を反映させてください。
        - 推測や架空情報は使わず、公開されている情報のみを参照してください。
    11. 注意：
        - 記事には必ず **最新のIT/AIホットトピックやニュース** を織り込むこと。
        - 情報源は公式サイトや信頼できるニュース・GitHubなどの公開情報に基づくこと。
        - 架空の情報や推測は避けること。
    12.以下のチェックリストをすべて満たすように執筆してください。
        【必須要件】
        冒頭で「なぜ今この話題が重要なのか」を1段落で明確に述べる
        技術的な仕組み・背景を必ず1セクション入れる
        企業・実務視点でのメリット／リスクを具体例付きで説明する
        「結局、会社としてどう向き合うべきか」を結論として示す
        抽象論だけで終わらせず、判断材料を提示する
        見出しの数を絞り、各セクションの内容を深掘りしてください。
        「汎用的な説明」ではなく、具体的なメリットや技術的な詳細を盛り込んで、1つのセクションあたり少なくとも300文字程度で記述してください。
        一つの見出しに対して、短すぎる文章で終わらせないでください。
        読者が一目で重要ポイントを理解できるよう、重要なキーワードや文章は太字
        「結論→理由→具体例」の順で段落（パラグラフ）を構成し、論理的な文章を心がけてください
        視覚的な主従関係をはっきりさせてください。大見出し（H1）は1つ、中見出し（H2）は3つ程度に抑え、小見出し（H3）を適切に使って構造化してください。

        【禁止事項】
        ・表面的な流行紹介で終わらせること
        ・中身のないポエム調の文章
        ・意味のない未来予測
        ・事実関係が曖昧な断定

        【文体】
        ・社内ブログ向け
        ・過度に煽らない
        ・読み手は一般的なITリテラシーを持つ社員
    13.記事の最後に、内容に関連する信頼性の高い参考リンク（公式サイトや技術ドキュメントなど）を3〜5つ程度、「参考文献」としてリストアップしてください。
        リンクの引用: リンクは自ら生成（捏造）せず、必ず提供された以下のURLを最優先で引用してください：『 {source_url} 』
        各リンクには、サイトのタイトルとURLを含めてください。
        参考文献のセクションでは、各リソースを必ずハイパーリンク（<a href="...">タグ）にしてください
        URLをそのまま表示するのではなく、タイトルをリンクテキストにしてください。
        「参考文献」セクションは、本文と明確に区別するため、前に<br><br>または<hr>（水平線）を挿入して十分な余白を設けてください。
        各トピックについて、その話題が注目されるきっかけとなった一次情報（公式発表、大手ニュースサイトの記事、またはGitHubのリポジトリなど）を特定し、必ずリンクに含めてください。
        単にサイトのトップページではなく、そのニュースや技術解説が掲載されている具体的な個別ページのURL（パーマリンク）を記載してください。
    14.全部が8000字以下
    15. 以下のフォーマットで返してください。余計な解説は一切不要です：
    
    CATEGORY_START
    [ここから1つ選んだslugのみを記載: {categories_str}]
    CATEGORY_END

    TAG_START
    [ここから選んだslugのみを記載【1つ以上、最大3つまで】: {existing_tag_names}]
    TAG_END

    TITLE_START
    [ここにブログタイトルのみ]
    TITLE_END

    CONTENT_START
    [本文HTMLのみ]
    CONTENT_END
    
    KEYWORD_START
    [ここに英語のキーワード1つ]
    KEYWORD_END
    
    IMAGE_DESCRIPTION_START
    [ここに日本語の画像描写]
    IMAGE_DESCRIPTION_END
    """

    try:
        response = client.models.generate_content(
            model="gemini-2.5-pro", 
            contents=prompt
        )
        full_text = response.text

        import re
        cat_match = re.search(r'CATEGORY_START(.*?)CATEGORY_END', full_text, re.DOTALL)
        tag_match = re.search(r'TAG_START(.*?)TAG_END', full_text, re.DOTALL)
        title_match = re.search(r'TITLE_START(.*?)TITLE_END', full_text, re.DOTALL)
        content_match = re.search(r'CONTENT_START(.*?)CONTENT_END', full_text, re.DOTALL)
        keyword_match = re.search(r'KEYWORD_START(.*?)KEYWORD_END', full_text, re.DOTALL)
        image_desc_match = re.search(r'IMAGE_DESCRIPTION_START(.*?)IMAGE_DESCRIPTION_END', full_text, re.DOTALL)

        if content_match and keyword_match and image_desc_match and cat_match and title_match:
            title = title_match.group(1).strip()    
            category_slug = cat_match.group(1).strip()
            tag_slugs = tag_match.group(1).strip() if tag_match else ""
            content = content_match.group(1).strip()
            keyword = keyword_match.group(1).strip()
            image_description = image_desc_match.group(1).strip()
            content = content.replace("```html", "").replace("```", "").strip()
            print(f"📁 判定されたカテゴリ: {category_slug}")
            print(f"📝 生成された内容: {content}")
            print(f"📄 生成されたタイトル: {title}")
            print(f"🔑 生成されたキーワード: {keyword}")
            print(f"🖼️ 生成された画像描写: {image_description}")
            return content, keyword, image_description,category_slug, tag_slugs, title
        else:
            print(f"⚠️ 解析に失敗しました。AIの返却内容はこちら：\n{full_text}")
            return None, None, None, None, None, None
    except Exception as e:
        print(f"❌ Gemini生成に失敗しました: {e}")
        return None, None, None, None, None, None


def generate_and_upload_image(image_description):
    print(f"🎨 Gemini が画像を生成中: {image_description}")
    image_description_full = f"""
                主題: {image_description}
                芸術スタイル:
                写実的なデジタルイラスト。商用ブログのカバー画像として自然で信頼感のある表現。

                光と雰囲気:
                柔らかい間接光。コントラストは強すぎず、知的で落ち着いた雰囲気。
                未来感はあるがSFになりすぎない。

                構図とカメラ:
                三分割構図。主体は中央またはやや左寄り。
                カメラは目線〜やや俯瞰。広角すぎない自然なパース。

                被写界深度:
                浅めの被写界深度。背景は軽くぼかし、主体を明確に強調。

                主体の詳細:
                {image_description} を中心に、主要要素が一目で分かるように描写。
                質感（素材・表面・光の反射）や動きが伝わる表現。
                抽象的になりすぎず、現実に存在しそうな描写。

                背景:
                IT・テクノロジーを連想させる環境（抽象化されたオフィス、データの流れ、デジタル要素など）。
                背景は主張しすぎず、主題を邪魔しない。

                禁止事項:
                ・文字やロゴを含めない
                ・人物の顔を極端に強調しない
                ・過度に派手な色使い
                """.strip()
    try:
        response = client.models.generate_content(
            model="gemini-3-pro-image-preview",
            
            contents=image_description_full,
            config=types.GenerateContentConfig(
                response_modalities=[types.Modality.TEXT, types.Modality.IMAGE],
                image_config=types.ImageConfig(
                    aspect_ratio="16:9",
                    image_size="1K"
                )
            )
        )
     
        for part in response.candidates[0].content.parts:
            if part.inline_data:
                image_bytes = part.inline_data.data
               
                return upload_to_wp_from_bytes(image_bytes)
        print("⚠️ 画像が生成されませんでした。Noneを返します")
        return None
    except Exception as e:
        print(f"❌ Geminiによる画像生成に失敗しました: {e}")
        return None


def upload_to_wp_from_bytes(image_bytes):
    media_url = f"{WP_SITE_URL}/wp-json/wp/v2/media"
    media_headers = {
        "Authorization": f"Basic {encoded_auth}",
        "Content-Type": "image/jpeg",
        "Content-Disposition": f'attachment; filename="ai_art_{int(time.time())}.jpg"'
    }
    res = requests.post(media_url, headers=media_headers, data=image_bytes, timeout=40)
    return res.json().get('id') if res.status_code == 201 else None

def get_category_mapping():
    url = f"{WP_SITE_URL}/wp-json/wp/v2/categories?per_page=100"
    res = requests.get(url, headers={"Authorization": f"Basic {encoded_auth}"})
    if res.status_code == 200:
        # 创建 {slug: id} 的字典，例如 {'smalltalk': 15, 'qa': 12...}
        return {cat['slug']: cat['id'] for cat in res.json()}
    return {}

def post_to_wordpress(title, content,category_slug, tag_slugs, media_id=None):
    api_url = f"{WP_SITE_URL}/wp-json/wp/v2/posts"
    mapping = get_category_mapping()
    cat_id = mapping.get(category_slug)
    tags_dict = get_all_tags()
    tag_ids = []
    if tag_slugs:
        # 将 AI 返回的 "技术, 现场" 切割为列表 ["技术", "现场"]
        tag_names = [t.strip() for t in tag_slugs.split(",")]
        
        # 在 tags_dict 中查找对应的 ID
        for name in tag_names:
            tid = tags_dict.get(name)
            if tid:
                tag_ids.append(tid)
            else:
                print(f"⚠️ 警告: 标签 '{name}' 在系统内未找到匹配 ID，已跳过。")
    data = {
        "title": title,
        "content": content,
        "status": "publish", 
        "categories": [cat_id],
        "tags": tag_ids
    }
    if media_id:
        data["featured_media"] = media_id

    print(f"📤 WordPress に投稿中...")
    res = requests.post(api_url, headers={"Authorization": f"Basic {encoded_auth}"}, json=data, timeout=30)
    
    if res.status_code == 201:
        print(f"✅ 投稿成功！ID: {res.json().get('id')}")
    else:
        print(f"❌ 投稿失敗: {res.text}")

def get_all_tags():
    # 假设标签不多（42个），per_page=100 足够一次取完
    api_url = f"{WP_SITE_URL}/wp-json/wp/v2/tags?per_page=100"
    res = requests.get(api_url, headers={"Authorization": f"Basic {encoded_auth}"})
    
    if res.status_code == 200:
        # 返回格式：{'标签名': ID}
        return {tag['name']: tag['id'] for tag in res.json()}
    else:
        print(f"❌ 获取标签失败: {res.text}")
        return {}

def pop_daily_topic(json_path: str) -> dict:
    path = Path(json_path)

    if not path.exists():
        raise FileNotFoundError(f"找不到文件: {json_path}")

    # 1️⃣ 读取 JSON
    with path.open("r", encoding="utf-8") as f:
        topics = json.load(f)

    if not topics:
        raise RuntimeError("❌ 话题已经用完了")

    # 2️⃣ 随机抽 1 个
    topic = random.choice(topics)

    # 3️⃣ 从列表中删除
    topics.remove(topic)

    # 4️⃣ 写回文件（覆盖）
    with path.open("w", encoding="utf-8") as f:
        json.dump(topics, f, ensure_ascii=False, indent=2)

    # 5️⃣ 返回今天的话题
    return topic

if __name__ == "__main__":
    today = date.today()
    blog_topic = pop_daily_topic(f"output/topics_{today.year}_{today.month:02d}.json")
    body, ai_keyword, image_desc, category_slug, tag_slugs, title = generate_formatted_content(blog_topic)
    
    if body:
        mid = generate_and_upload_image(image_desc)
        
        # publish
        post_to_wordpress(title, body, category_slug, tag_slugs, mid)