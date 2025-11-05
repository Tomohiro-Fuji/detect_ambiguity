import json
from openai_client import generate_response, get_ambiguity_type_list
import time
from datetime import datetime
import random
import glob
from pathlib import Path

def generate_timestamped_filename(base_filename):
    """
    ベースファイル名に終了時刻のタイムスタンプを付加した新しいファイル名を生成.
    
    Args:
        base_filename (str): ベースファイル名（例: 'ambiguous_requirements_with_type_4o.json'）
    
    Returns:
        str: タイムスタンプ付きファイル名（例: 'ambiguous_requirements_with_type_4o_20250920_143052.json'）
    """
    # ファイル名と拡張子を分離
    name_part, ext_part = base_filename.rsplit('.', 1)
    
    # 現在時刻を取得してフォーマット
    current_time = datetime.now()
    timestamp = current_time.strftime("%Y%m%d_%H%M%S")
    
    # タイムスタンプ付きファイル名を生成
    timestamped_filename = f"{name_part}_{timestamp}.{ext_part}"
    
    return timestamped_filename

def find_json_files():
    """
    ワークスペース内のJSONファイルを検索する関数
    
    Returns:
        list: 見つかったJSONファイルのパスリスト
    """
    patterns = [
        "requirements*.json",
        "*_requirements*.json",
        "*.json"
    ]
    
    found_files = []
    for pattern in patterns:
        matching_files = glob.glob(pattern)
        found_files.extend(matching_files)
    
    # 一般的でないファイルを除外
    excluded_files = ['package.json', 'config.json', 'ambiguity_types.json', 'API.json']
    excluded_patterns = ['ambiguous_', '_detection_', 'output', '_analysis_']
    found_files = [f for f in found_files if Path(f).name not in excluded_files]
    found_files = [f for f in found_files if not any(p in f for p in excluded_patterns)]
    # 重複を除去してソート
    found_files = sorted(list(set(found_files)))
    return found_files

def select_input_file():
    """
    ユーザーに入力JSONファイルを選択してもらう関数
    
    Returns:
        str: 選択されたファイルのパス
    """
    json_files = find_json_files()
    
    print("\n曖昧化対象のJSONファイルを選択してください：")
    
    if json_files:
        for i, file_path in enumerate(json_files, 1):
            file_size = Path(file_path).stat().st_size
            file_size_kb = file_size / 1024
            print(f"{i}. {file_path} ({file_size_kb:.1f}KB)")
        print(f"{len(json_files) + 1}. カスタムファイルパスを入力")
        
        while True:
            file_choice = input(f"選択肢を入力してください (1-{len(json_files) + 1}): ").strip()
            
            if file_choice.isdigit():
                choice_num = int(file_choice)
                if 1 <= choice_num <= len(json_files):
                    return json_files[choice_num - 1]
                elif choice_num == len(json_files) + 1:
                    input_path = input("JSONファイルのパスを入力してください: ").strip()
                    if not Path(input_path).exists():
                        print(f"ファイル '{input_path}' が見つかりません。")
                        continue
                    return input_path
                else:
                    print(f"無効な選択です。1-{len(json_files) + 1} を入力してください。")
            else:
                print(f"無効な選択です。1-{len(json_files) + 1} を入力してください。")
    else:
        print("利用可能なJSONファイルが見つかりませんでした。")
        input_path = input("JSONファイルのパスを入力してください: ").strip()
        if not Path(input_path).exists():
            print(f"ファイル '{input_path}' が見つかりません。")
            exit(1)
        return input_path

def select_model():
    """ユーザーにモデルを選択してもらう関数"""
    print("\n使用するAIモデルを選択してください：")
    print("1. gpt-4.1-mini")
    print("2. gpt-4o")
    print("3. gpt-5")
    
    while True:
        choice = input("選択肢を入力してください (1 または 2): ").strip()
        if choice == "1":
            return "gpt-4.1-mini"
        elif choice == "2":
            return "gpt-4o"
        elif choice == "3":
            return "gpt-5"
        else:
            print("無効な選択です。1 または 2 を入力してください。")

def analyze_and_save_requirements(input_path, output_path, model=None, wait_time=0.5, max_retries=3, force_type=True): # ⬅️ 引数追加
    """
    JSONファイルを読み込み、各要求文をAIで曖昧化し、
    使用した曖昧化タイプと共に結果を新しいJSONファイルに保存する関数
    
    Args:
        input_path (str): 入力JSONファイルのパス
        output_path (str): 出力JSONファイルのパス
        model (str): 使用するAIモデル名（None の場合はデフォルトモデル）
        wait_time (float): API呼び出し間の基本待機時間（秒）
        max_retries (int): RPM制限等のエラー時の最大リトライ回数
        force_type (bool): 曖昧化タイプを指定するかどうか
    """
    try:
        with open(input_path, 'r', encoding='utf-8') as f:
            requirements = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError) as e:
        print(f"エラー: {input_path} の読み込みに失敗しました - {e}")
        return

    results_data = []
    
    # 全体の要求文数をカウント
    total_requirements = sum(len(item.get("RS", [])) for item in requirements)
    processed_requirements = 0
    
    # --- ⬇️ タイプ指定ロジックを追加 ⬇️ ---
    types_to_generate = []
    if force_type:
        print("✅ 曖昧化タイプの指定（均等化）が有効です。")
        # タイプのリストを取得
        ambiguity_type_list = get_ambiguity_type_list()
        if not ambiguity_type_list or len(ambiguity_type_list) == 0:
            print("❌ 曖昧化タイプのリスト取得に失敗。タイプ指定を無効にします。")
            force_type = False
        else:
            # 要求文総数に対して、タイプが均等にいきわたるようにリストを作成
            num_types = len(ambiguity_type_list)
            # (総数 // タイプ数) + 1 で、総数を超える最小のタイプ倍数を作成
            repeat_count = (total_requirements // num_types) + 1
            types_to_generate = (ambiguity_type_list * repeat_count)[:total_requirements] # 総数ぴったりにスライス
            
            # 偏りをなくすためにシャッフル
            random.shuffle(types_to_generate)
            print(f"   - {total_requirements}件の要求に対し、{len(types_to_generate)}個のタイプ指定を準備しました。")
            # タイプの分布を簡易表示
            type_dist = {t: types_to_generate.count(t) for t in ambiguity_type_list}
            print(f"   - タイプ分布 (例): '{ambiguity_type_list[0]}' が {type_dist.get(ambiguity_type_list[0], 0)}回")
    else:
        print("⚠️ 曖昧化タイプの指定は無効です。モデルがタイプを選択します。")
    # --- ⬆️ タイプ指定ロジック終了 ⬆️ ---

    print(f"処理対象: {len(requirements)}個の機能、{total_requirements}個の要求文")
    print("-" * 50)

    for function_index, item in enumerate(requirements, 1):
        function_name = item.get("function", "機能名なし")
        function_start_time = time.time()
        
        print(f"[{function_index}/{len(requirements)}] 機能: {function_name} を処理中...")
        
        new_rs_list = []
        rs_list = item.get("RS", [])
        
        for req_index, requirement_text in enumerate(rs_list, 1):
            processed_requirements += 1
            req_start_time = time.time()
            
            progress_percent = (processed_requirements / total_requirements) * 100
            print(f"  [{req_index}/{len(rs_list)}] ({processed_requirements}/{total_requirements}, {progress_percent:.1f}%)")
            print(f"    要求文: {requirement_text[:50]}...")
            
            # --- ⬇️ タイプ指定を渡す ⬇️ ---
            target_type = None
            if force_type and types_to_generate:
                target_type = types_to_generate.pop(0) # リストの先頭から取り出す
                print(f"    👉 指定タイプ: {target_type}")
            # --- ⬆️ タイプ指定を渡す ⬆️ ---

            retry_count = 0
            while retry_count <= max_retries:
                try:
                    # 修正：target_typeを渡す
                    response_json_str = generate_response(requirement_text, model, target_type=target_type) 
                    
                    if "rate limit" in response_json_str.lower() or "too many requests" in response_json_str.lower():
                        raise Exception("RPM制限に達しました")
                    
                    break
                    
                except Exception as e:
                    retry_count += 1
                    if retry_count <= max_retries:
                        # RPM制限(5000/min)対応のバックオフ戦略
                        if wait_time < 1.0:
                            backoff_time = wait_time * (3 ** retry_count) + random.uniform(0.5, 2.0)
                        else:
                            backoff_time = max(5.0, wait_time * (2 ** retry_count)) + random.uniform(0, 3)
                        
                        print(f"    ⚠️ エラー発生 (試行 {retry_count}/{max_retries}): {str(e)}")
                        print(f"    ⏰ {backoff_time:.1f}秒待機してリトライします...")
                        time.sleep(backoff_time)
                    else:
                        print(f"    ❌ 最大リトライ回数に達しました: {str(e)}")
                        response_json_str = "エラーが発生しました: 最大リトライ回数に達しました"
            
            # ★★★ AIからのJSON文字列をパース ★★★
            try:
                cleaned_response = response_json_str.strip()
                
                if cleaned_response.startswith("エラーが発生しました:") or "Error code:" in cleaned_response:
                    print(f"    APIエラーが発生しました: {cleaned_response}")
                    ambiguous_text = "APIエラー"
                    ambiguity_type = "APIエラー"
                    explanation = "APIエラー"
                else:
                    response_data = json.loads(cleaned_response)

                    ambiguous_text = response_data.get("ambiguous_text", "取得失敗")
                    ambiguity_type = response_data.get("ambiguity_type", "取得失敗")
                    explanation = response_data.get("explanation", "説明なし")

                    if "error" in response_data:
                        req_end_time = time.time()
                        req_duration = req_end_time - req_start_time
                        print(f"    エラー: {response_data['error']} (処理時間: {req_duration:.2f}秒)")
                    else:
                        req_end_time = time.time()
                        req_duration = req_end_time - req_start_time
                        print(f"    ✅ 成功: {ambiguity_type} タイプで曖昧化完了 (処理時間: {req_duration:.2f}秒)")
                        print(f"    📝 説明: {explanation[:60]}...") # 説明が長い場合があるので短縮

            except json.JSONDecodeError as e:
                req_end_time = time.time()
                req_duration = req_end_time - req_start_time
                
                print(f"    ❌ JSON解析エラー: {str(e)} (処理時間: {req_duration:.2f}秒)")
                print(f"    応答内容: {response_json_str[:100]}...")
                
                try:
                    import re
                    json_match = re.search(r'\{.*\}', response_json_str, re.DOTALL)
                    if json_match:
                        json_part = json_match.group(0)
                        response_data = json.loads(json_part)
                        ambiguous_text = response_data.get("ambiguous_text", "修復成功")
                        ambiguity_type = response_data.get("ambiguity_type", "修復成功")
                        explanation = response_data.get("explanation", "修復成功")
                        print(f"    🔧 JSON修復成功: {ambiguity_type}")
                    else:
                        raise ValueError("JSON部分が見つかりません")
                        
                except (json.JSONDecodeError, ValueError):
                    ambiguous_text = "変換エラー"
                    ambiguity_type = "変換エラー"
                    explanation = "変換エラー"
                    print(f"    ❌ 修復失敗: 変換エラーとして処理します")

            new_rs_item = {
                "original": requirement_text,
                "ambiguous": ambiguous_text,
                "ambiguity_type_used": ambiguity_type,
                "explanation": explanation
            }
            new_rs_list.append(new_rs_item)
            
            if wait_time < 1.0:
                dynamic_wait = wait_time + random.uniform(0.0, 0.1)
            else:
                dynamic_wait = wait_time + random.uniform(0.0, 0.5)
            
            if wait_time >= 1.0:
                print(f"    ⏱️ {dynamic_wait:.1f}秒待機中...")
            time.sleep(dynamic_wait)
        
        function_end_time = time.time()
        function_duration = function_end_time - function_start_time
        print(f"  📋 機能 '{function_name}' 完了 - {len(rs_list)}件処理 (所要時間: {function_duration:.2f}秒)\n")
        
        results_data.append({
            "function": function_name,
            "RS": new_rs_list
        })
    
    try:
        timestamped_output_path = generate_timestamped_filename(output_path)
        
        save_start_time = time.time()
        with open(timestamped_output_path, 'w', encoding='utf-8') as f:
            json.dump(results_data, f, ensure_ascii=False, indent=2)
        save_end_time = time.time()
        save_duration = save_end_time - save_start_time
        
        print(f"💾 結果を {timestamped_output_path} に保存完了 (保存時間: {save_duration:.2f}秒)")
        print(f"📊 処理統計: {total_requirements}件の要求文を処理しました。")
        print(f"📁 履歴保存: 元ファイル名 '{output_path}' → タイムスタンプ付き '{timestamped_output_path}'")
    except IOError as e:
        print(f"❌ エラー: ファイル {timestamped_output_path if 'timestamped_output_path' in locals() else output_path} の書き込みに失敗しました - {e}")

if __name__ == "__main__":
    # ============================================
    # プログラム開始時刻の記録
    # ============================================
    start_time = time.time()
    start_datetime = datetime.now()
    
    print("=" * 60)
    print("ソフトウェア要求文曖昧化プログラム")
    print("=" * 60)
    print(f"開始時刻: {start_datetime.strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    # ユーザーに入力ファイルを選択してもらう
    input_json_path = select_input_file()
    
    # ユーザーにモデルを選択してもらう
    selected_model = select_model()
    
    # RPM制限回避のための設定
    print("\nRPM制限回避設定 (上限: 5000 requests/minute):")
    print("1. 高速 (待機時間: 0.1秒) - 最高速度")
    print("2. 標準 (待機時間: 0.5秒) - バランス重視")
    print("3. 安全 (待機時間: 1.0秒) - 安定性重視")
    print("4. 保守的 (待機時間: 2.0秒) - 確実性重視")
    
    while True:
        rpm_choice = input("RPM設定を選択してください (1-4): ").strip()
        if rpm_choice == "1":
            wait_time = 0.1
            break
        elif rpm_choice == "2":
            wait_time = 0.5
            break
        elif rpm_choice == "3":
            wait_time = 1.0
            break
        elif rpm_choice == "4":
            wait_time = 2.0
            break
        else:
            print("無効な選択です。1, 2, 3, または 4 を入力してください。")

    # --- ⬇️ タイプ指定の選択肢を追加 ⬇️ ---
    print("\n曖昧化タイプ指定（均等化）:")
    print("1. 有効 (タイプ指定を強制し、偏りをなくす) [推奨]")
    print("2. 無効 (モデルの自由に選択させる)")
    
    force_type_enabled = True
    while True:
        type_choice = input("タイプ指定を選択してください (1-2): ").strip()
        if type_choice == "1":
            force_type_enabled = True
            break
        elif type_choice == "2":
            force_type_enabled = False
            break
        else:
            print("無効な選択です。1 または 2 を入力してください。")
    # --- ⬆️ タイプ指定の選択肢を追加 ⬆️ ---
    
    # 選択したモデルに応じて出力ファイル名を決定
    if selected_model == "gpt-4.1-mini":
        output_json_path = 'ambiguous_requirements_with_type_4.1-mini.json'
    elif selected_model == "gpt-4o":
        output_json_path = 'ambiguous_requirements_with_type_4o.json'
    elif selected_model == "gpt-5":
        output_json_path = 'ambiguous_requirements_with_type_5.json'
    else:
        output_json_path = f'ambiguous_requirements_with_type_{selected_model}.json'
    
    # 出力先フォルダを ambiguous_requirements に固定（なければ自動作成）
    output_dir = Path('ambiguous_requirements')
    output_dir.mkdir(parents=True, exist_ok=True)
    output_json_path = str(output_dir / output_json_path)

    print(f"\n選択されたファイル: {input_json_path}")
    print(f"選択されたモデル: {selected_model}")
    print(f"出力ファイル: {output_json_path}")
    print(f"RPM設定: 基本待機時間 {wait_time}秒")
    print(f"タイプ指定: {'有効' if force_type_enabled else '無効'}") # ⬅️ 追加
    
    # 処理時間の予測を表示
    with open(input_json_path, 'r', encoding='utf-8') as f:
        temp_requirements = json.load(f)
    total_reqs = sum(len(item.get("RS", [])) for item in temp_requirements)
    estimated_time_minutes = (total_reqs * wait_time) / 60
    estimated_hours = int(estimated_time_minutes // 60)
    estimated_mins = int(estimated_time_minutes % 60)
    
    print(f"📊 処理予測:")
    print(f"   - 要求文数: {total_reqs}件")
    print(f"   - 推定実行時間: 約{estimated_hours}時間{estimated_mins}分")
    print(f"   - RPM制限: 5000 requests/minute")
    
    if wait_time >= 1.0:
        confirm = input("\n続行しますか？ (y/N): ").strip().lower()
        if confirm != 'y':
            print("処理をキャンセルしました。")
            exit()
    else:
        print(f"\n⚡ 高速処理モード: 待機時間{wait_time}秒で実行します")
    
    print("処理を開始します...\n")
    
    # メイン処理実行 (引数を追加)
    analyze_and_save_requirements(input_json_path, output_json_path, selected_model, wait_time, force_type=force_type_enabled) # ⬅️ 修正
    
    # ============================================
    # プログラム終了時刻の記録と実行時間計算
    # ============================================
    end_time = time.time()
    end_datetime = datetime.now()
    execution_time = end_time - start_time
    
    hours = int(execution_time // 3600)
    minutes = int((execution_time % 3600) // 60)
    seconds = execution_time % 60
    
    print("\n" + "=" * 60)
    print("プログラム実行完了")
    print("=" * 60)
    print(f"開始時刻: {start_datetime.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"終了時刻: {end_datetime.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"実行時間: {hours:02d}時間 {minutes:02d}分 {seconds:05.2f}秒")
    print(f"総秒数: {execution_time:.2f}秒")
    print("=" * 60)