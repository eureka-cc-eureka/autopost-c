import gspread
from oauth2client.service_account import ServiceAccountCredentials
import requests
from bs4 import BeautifulSoup
from datetime import datetime

# --- 1. Google Sheets の設定 ---
def setup_google_sheets(sheet_name, worksheet_name):
    scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
    # ダウンロードした JSON 鍵ファイルの名前を指定
    creds = ServiceAccountCredentials.from_json_keyfile_name("github-tracker-486608-bbff830fc350.json", scope)
    client = gspread.authorize(creds)
    # スプレッドシートを開く
    spreadsheet = client.open(sheet_name)
    
    # 「Github Trends」という名前のワークシートを選択する
    # もしシートが存在しないとエラーになるので注意してください
    try:
        return spreadsheet.worksheet(worksheet_name)
    except gspread.exceptions.WorksheetNotFound:
        ws = spreadsheet.add_worksheet(title=worksheet_name, rows="1000", cols="6")
        return ws

# --- 2. requests と BeautifulSoup でテキストを抽出 ---
def scrape_github_trending(start_id):
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }
    current_month = datetime.now().strftime("%Y-%m")
    
    try:
        response = requests.get("https://github.com/trending?since=monthly", headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        repos = soup.find_all('article', class_='Box-row')
        
        trending_list = []
        
        for index, repo in enumerate(repos[:33]):
            h2 = repo.find('h2')
            if h2:
                # 1. Repo Name
                repo_name = h2.get_text(strip=True)
                # 2. Repo URL
                a_tag = h2.find('a')
                repo_url = "https://github.com" + a_tag['href']
                # 3. Repo Desc
                p_tag = repo.find('p', class_='col-9')
                repo_desc = p_tag.get_text(strip=True) if p_tag else None
                
                trending_list.append([
                    index + start_id ,         
                    current_month,  
                    repo_name,      
                    repo_desc,     
                    repo_url,        
                    0
                ])
        
        return trending_list
    except Exception as e:
        print(f"データ取得エラー: {e}")
        return []
    
def scrape_papers_trending(start_id):
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }
    current_month = datetime.now().strftime("%Y-%m")
    
    try:
        response = requests.get(f"https://huggingface.co/papers/month/{current_month}", headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        repos = soup.find_all('article', class_='relative flex flex-col overflow-hidden rounded-xl border')
        
        trending_list = []
        
        for index, repo in enumerate(repos[:33]):
            h3 = repo.find('h3')
            if h3:
                # 1. Repo Name
                repo_name = h3.get_text(strip=True)
                # 2. Repo URL
                a_tag = h3.find('a')
                repo_url = "https://huggingface.co" + a_tag['href']
                
                trending_list.append([
                    index + start_id ,         
                    current_month,  
                    repo_name,         
                    repo_url,        
                    0
                ])
        
        return trending_list
    except Exception as e:
        print(f"データ取得エラー: {e}")
        return []
    

# --- 3. メイン処理 ---
def main():
    try:
        gitsheet = setup_google_sheets("Topics", "Github Trends")
        git_existing_records = gitsheet.get_all_values()
        header = ['ID', '年月', 'Repo Name', 'Repo Description', 'Repo URL', '公開Flag']

        if not git_existing_records:
            gitsheet.append_row(header)
            start_id = 1
        elif git_existing_records[0] != header:
            # ヘッダーが存在しない場合、ヘッダーを追加
            gitsheet.insert_row(header, 1)
            start_id = 1
        else:
            # 既存データがある場合、最後のIDを取得して次のIDを決定
            if len(git_existing_records) == 1:
                start_id = 1
            else:
                try:
                    last_id_str = git_existing_records[-1][0]
                    start_id = int(last_id_str) + 1
                except (ValueError, IndexError):
                    start_id = 1

        data = scrape_github_trending(start_id)
        
        if data:
            gitsheet.append_rows(data)
        else:
            print("❌ データの取得に失敗しました。")
        
        papersheet = setup_google_sheets("Topics", "AI Research Papers")
        paper_existing_records = papersheet.get_all_values()
        header = ['ID', '年月', 'Paper Name',  'Paper URL', '公開Flag']

        if not paper_existing_records:
            papersheet.append_row(header)
            start_id = 1
        elif paper_existing_records[0] != header:
            # ヘッダーが存在しない場合、ヘッダーを追加
            papersheet.insert_row(header, 1)
            start_id = 1
        else:
            # 既存データがある場合、最後のIDを取得して次のIDを決定
            if len(paper_existing_records) == 1:
                start_id = 1
            else:
                try:
                    last_id_str = paper_existing_records[-1][0]
                    start_id = int(last_id_str) + 1
                except (ValueError, IndexError):
                    start_id = 1

        data = scrape_papers_trending(start_id)
        
        if data:
            papersheet.append_rows(data)
        else:
            print("❌ データの取得に失敗しました。")
        
    except Exception as e:
        print(f"❌ エラー: {e}")

if __name__ == "__main__":
    main()