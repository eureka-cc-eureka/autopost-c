# generate_monthly_topics.py

import json
import os
from datetime import date, timedelta
from calendar import monthrange
import re

from google import genai
from google.genai import types
from config import GEMINI_API_KEY


# =========================
# 1. 初始化 Gemini Client
# =========================
client = genai.Client(api_key=GEMINI_API_KEY)


# =========================
# 2. clean数据
# =========================
def extract_json_array(text: str) -> str:
    """
    从模型输出中提取第一个 JSON 数组 [...]
    """
    match = re.search(r"\[\s*{.*?}\s*\]", text, re.S)
    if not match:
        raise RuntimeError("❌ JSON配列が見つかりません")
    return match.group(0)

# =========================
# 3. 生成topics
# =========================
def build_topics(target_year: int, target_month: int) -> list:
    days_in_month = monthrange(target_year, target_month)[1]
    print(f"📅 {target_year}年{target_month}月の日数: {days_in_month}")

    prompt = f"""
        タスク：
        - 2026年1月に日本およびグローバルで**爆火したIT・AI・テクノロジーの話題・製品・サービス・ニュース・コミュニティ現象**をもとに、
        毎日投稿用のブログタイトルとして使える**JSONリストを33件**生成してください。

        要件：
        1. Techカテゴリ：**25件以上**。内容は全て **IT/AIの当月爆火現象、話題の製品、ニュース、話題ツール** であること。
        2. Socialカテゴリ：**5件以下**。内容は**最も炸裂・最も熱い社会話題**に限定。
        3. ニュース・製品・サービス・コミュニティ話題など「当月爆火のホットトピック」を中心にする
            ・同一重要テーマは、異なる切り口で3件以上出す（例：Clawbot/Moltbot/OpenClaw）
        4. JSONのみで出力。**説明文、前置き、コードブロックは一切不要**。
        5. タイトルはそのままブログで使用可能な品質にすること。
        6. 最新の2026年1月に実際に注目・熱度が高かった内容を優先すること。
        7.内容を裏付ける【実在かつ有効な関連リンク】を1〜3件提示すること
         【厳守事項】
        ・リンクは必ず現在も有効で、実際に内容が確認できるもののみ使用すること  
        ・存在しないプロダクト名、団体名、イベント名を作らないこと  
        ・情報が不確かな場合は無理に生成せず、そのトピックは除外すること  
        ・推測や一般論ではなく、確認可能な事実を基に判断すること

        注意：ニュース速報ではなく、**当月最も話題になったホットなIT現象・製品・ツール・イベント**を中心にしてください。

        目的：
        今月（直近30日間）に日本およびグローバルで話題になったトピックをもとに、
        {target_year}年{target_month}月1日〜{days_in_month}日まで毎日投稿するための
        ブログテーマを33件作成してください。

        要件：
        ・合計33件
        ・以下の内訳を必ず守ること
        - 社会・エンタメ・一般話題：最大5件まで
        - テクノロジー・IT・AI・セキュリティ分野：最低25件
        ・ニュースの羅列ではなく「企業ブログとして価値がある切り口」にすること
        ・{target_year}年{target_month - 1}月に実際に話題・注目を集めた内容を優先すること
        ・ローカルAI、生成AI、クラウド、業務効率化、セキュリティ、開発環境を特に重視する

        出力形式：
        以下のJSON形式のみで出力してください。

        [
        {{
            "topic": "ブログタイトル（日本語）",
            "source_url": "その話題の根拠となる一次情報の直達URL"
        }}
        ]

        ルール：
        ・topicはそのままブログのタイトルとして使える品質にすること
        ・説明文、前置き、コードブロックは一切出力しないこと
    """.strip()

    try:
        response = client.models.generate_content(
            model="gemini-3-pro-preview", 
            contents=prompt,
            config=types.GenerateContentConfig(
                tools=[types.Tool(
                    google_search=types.GoogleSearch() # 这里改成了 google_search
                )]
            )
        )
        full_text = response.text.strip()
        json_text = extract_json_array(full_text)
        topics = json.loads(json_text)

    except json.JSONDecodeError as e:
        raise RuntimeError(f"JSON解析に失敗しました:\n{json_text}") from e

    return topics
# =========================
# 4. バリデーション（最低限）
# =========================
def validate_topics(topics: list):
    today = date.today()
    days_in_month = monthrange(today.year, today.month)[1]
    if len(topics) < days_in_month:
        raise ValueError(f"トピック数が{days_in_month}件ではありません: {len(topics)}")

# =========================
# 5. 保存
# =========================
def save_topics(topics: list, year: int, month: int):
    os.makedirs("output", exist_ok=True)
    path = f"output/topics_{year}_{month:02d}.json"

    with open(path, "w", encoding="utf-8") as f:
        json.dump(topics, f, ensure_ascii=False, indent=2)

    print(f"✅ 保存完了: {path}")


# =========================
# 6. メイン処理
# =========================
def main():
    today = date.today()- timedelta(days=4)

    # 来月を対象にする
    if today.month == 12:
        target_year = today.year + 1
        target_month = 1
    else:
        target_year = today.year
        target_month = today.month 

    print(f"📅 対象月: {target_year}-{target_month:02d}")

    topics = build_topics(target_year, target_month)
    validate_topics(topics)
    save_topics(topics, target_year, target_month)

    print("🎉 月次トピック生成 完了")


if __name__ == "__main__":
    main()
