import json
from openai_client import client
import time
from datetime import datetime
import random
from pathlib import Path
import glob

# load_ambiguity_types関数は削除（ゼロショット学習のため曖昧性タイプの事前知識は与えない）

def find_json_files():
    """
    ワークスペース内のJSONファイルを検索する関数
    
    Returns:
        list: 見つかったJSONファイルのパスリスト
    """
    patterns = [
        "requirements*.json",
        "extracted_*.json",
        "*_requirements*.json",
        "*.json"
    ]
    
    found_files = []
    for pattern in patterns:
        matching_files = glob.glob(pattern)
        found_files.extend(matching_files)
    
    # 重複を除去し、一般的でないファイルを除外
    excluded_files = ['config.json', 'package.json', 'package-lock.json', 'tsconfig.json']
    excluded_patterns = ['ambiguous_', '_detection_', 'output']
    found_files = [f for f in found_files if not any(p in f for p in excluded_patterns)]
    found_files = [f for f in found_files if f not in excluded_files]
    
    # 重複を除去してソート
    found_files = sorted(list(set(found_files)))
    return found_files

def detect_ambiguous_expressions(requirement_text, model="gpt-4o"):
    """
    要求文に含まれる曖昧な表現を検出する関数
    
    Args:
        requirement_text (str): 分析対象の要求文
        model (str): 使用するAIモデル名
    
    Returns:
        str: AIからのレスポンス（JSON文字列）
    """

    """
                {
                    "role": "system", 
                    "content": f"あなたはソフトウェア要求文に含まれる曖昧な表現を検出する専門システムです。"
                },
                {
                    "role": "user", 
                    "content": f以下の要求文に含まれる曖昧な表現を検出してください。JSON形式で回答してください：\n\n{requirement_text}
示されたソフトウェア要求文に曖昧さや不明確な記述はありますか？

**重要：必ず以下のJSON形式で出力してください。他の文字は一切含めないでください。**

出力形式：
{{
  "original_text": "元の要求文",
  "detected_ambiguities": [
    {{
      "ambiguous_phrase": "検出された曖昧な表現",
      "position": "要求文内での位置（【】で囲んで示す）",
      "reason": "なぜこの表現が曖昧なのかの詳細な理由"
    }}
  ],
  "ambiguity_count": "検出された曖昧な表現の数",
  "overall_assessment": "要求文全体の曖昧性に関する総合評価"
}}

**注意事項:**
- 曖昧な表現が見つからない場合は、detected_ambiguities を空配列にしてください
- ambiguity_count は detected_ambiguities の配列の長さと一致させてください  
- position では曖昧な表現を【】で囲んで示してください
- reason では具体的にどのような問題があるかを詳しく説明してください
- 一つの要求文で複数の曖昧な表現が見つかった場合は、すべてを配列に含めてください
"""
    
    try:
        
        api_params = {
            "model": model,
            "response_format": {"type": "json_object"},
            "messages": [
                {
                    "role": "system", 
                    "content": f"あなたはソフトウェア要求文に含まれる曖昧な表現を検出する専門システムです。与えられた要求文を分析し、曖昧な表現を特定してください。"
                },
                {
                    "role": "user", 
                    "content": f"""以下の要求文に含まれる曖昧な表現を検出してください。JSON形式で回答してください：\n\n{requirement_text}
示されたソフトウェア要求文に曖昧さや不明確な記述はありますか？

出力形式：
{{
  "original_text": "元の要求文",
  "detected_ambiguities": [
    {{
      "ambiguous_phrase": "検出された曖昧な表現",
      "position": "要求文内での位置（【】で囲んで示す）",
      "reason": "なぜこの表現が曖昧なのかの詳細な理由"
    }}
  ],
  "ambiguity_count": "検出された曖昧な表現の数",
  "overall_assessment": "要求文全体の曖昧性に関する総合評価"
}}

**注意事項:**
- 曖昧な表現が見つからない場合は、detected_ambiguities を空配列にしてください
- ambiguity_count は detected_ambiguities の配列の長さと一致させてください  
- position では曖昧な表現を【】で囲んで示してください
- reason では具体的にどのような問題があるかを詳しく説明してください
- 一つの要求文で複数の曖昧な表現が見つかった場合は、すべてを配列に含めてください
"""
                }
            ],
            "max_tokens": 1000,
            "temperature": 0.1
        }
        
        response = client.chat.completions.create(**api_params)
        result = response.choices[0].message.content
        
        if not result or result.strip() == "":
            return f"エラーが発生しました: APIから空の応答が返されました (model: {model})"
        
        return result
        
    except Exception as e:
        error_msg = str(e).lower()
        if any(keyword in error_msg for keyword in ['rate limit', 'too many requests', 'quota exceeded']):
            return f"エラーが発生しました: RPM制限またはクォータ制限に達しました - {str(e)}"
        else:
            return f"エラーが発生しました: {str(e)}"

def generate_timestamped_filename(base_filename):
    """
    ベースファイル名に終了時刻のタイムスタンプを付加した新しいファイル名を生成
    
    Args:
        base_filename (str): ベースファイル名
    
    Returns:
        str: タイムスタンプ付きファイル名
    """
    name_part, ext_part = base_filename.rsplit('.', 1)
    current_time = datetime.now()
    timestamp = current_time.strftime("%Y%m%d_%H%M%S")
    timestamped_filename = f"{name_part}_{timestamp}.{ext_part}"
    return timestamped_filename

def analyze_requirements_for_ambiguity(input_path, output_path, model="gpt-4o", wait_time=0.5, max_retries=3):
    """
    JSONファイルを読み込み、各要求文の曖昧な表現を検出し、
    結果を新しいJSONファイルに保存する関数
    
    Args:
        input_path (str): 入力JSONファイルのパス
        output_path (str): 出力JSONファイルのパス
        model (str): 使用するAIモデル名
        wait_time (float): API呼び出し間の基本待機時間（秒）
        max_retries (int): RPM制限等のエラー時の最大リトライ回数
    """
    try:
        with open(input_path, 'r', encoding='utf-8') as f:
            requirements = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError) as e:
        print(f"エラー: {input_path} の読み込みに失敗しました - {e}")
        return

    # データ構造をデバッグ
    print(f"読み込んだデータの型: {type(requirements)}")
    if isinstance(requirements, list) and len(requirements) > 0:
        print(f"最初の要素の型: {type(requirements[0])}")
        print(f"最初の要素の内容: {requirements[0]}")
        if "RS" in requirements[0]:
            rs_sample = requirements[0]["RS"]
            print(f"RSの型: {type(rs_sample)}")
            if isinstance(rs_sample, list) and len(rs_sample) > 0:
                print(f"RS[0]の型: {type(rs_sample[0])}")
                print(f"RS[0]の内容: {rs_sample[0]}")

    results_data = []
    
    # 全体の要求文数をカウント
    total_requirements = sum(len(item.get("RS", [])) for item in requirements)
    processed_requirements = 0
    
    print(f"曖昧な表現検出処理開始")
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
            
            # requirement_textが文字列でない場合の処理
            if not isinstance(requirement_text, str):
                # 辞書の場合、'original'キーや他のキーから文字列を取得を試みる
                if isinstance(requirement_text, dict):
                    if 'original' in requirement_text:
                        requirement_text = requirement_text['original']
                        print(f"  情報: 辞書から'original'キーの値を使用します")
                    elif 'text' in requirement_text:
                        requirement_text = requirement_text['text']
                        print(f"  情報: 辞書から'text'キーの値を使用します")
                    else:
                        print(f"  警告: 辞書に'original'または'text'キーが見つかりません: {requirement_text}")
                        continue
                else:
                    print(f"  警告: 要求文が文字列でありません。スキップします: {type(requirement_text)} - {requirement_text}")
                    continue
            
            # 再度文字列チェック
            if not isinstance(requirement_text, str):
                print(f"  警告: 変換後も文字列でありません。スキップします: {type(requirement_text)}")
                continue
            
            progress_percent = (processed_requirements / total_requirements) * 100
            print(f"  [{req_index}/{len(rs_list)}] ({processed_requirements}/{total_requirements}, {progress_percent:.1f}%)")
            print(f"    要求文: {requirement_text[:50]}...")
            
            # RPM制限を考慮したリトライ処理付きのAPI呼び出し
            retry_count = 0
            while retry_count <= max_retries:
                try:
                    # AIに曖昧な表現検出を依頼
                    response_json_str = detect_ambiguous_expressions(requirement_text, model)
                    
                    # RPM制限エラーかどうかをチェック
                    if "rate limit" in response_json_str.lower() or "too many requests" in response_json_str.lower():
                        raise Exception("RPM制限に達しました")
                    
                    # 成功した場合はループを抜ける
                    break
                    
                except Exception as e:
                    retry_count += 1
                    if retry_count <= max_retries:
                        # RPM制限対応のバックオフ戦略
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
            
            # AIからのJSON文字列をパース
            try:
                cleaned_response = response_json_str.strip()
                
                if cleaned_response.startswith("エラーが発生しました:") or "Error code:" in cleaned_response:
                    print(f"    APIエラーが発生しました: {cleaned_response}")
                    detected_ambiguities = []
                    ambiguity_count = 0
                    overall_assessment = "APIエラー"
                else:
                    # JSON文字列をPythonの辞書に変換
                    response_data = json.loads(cleaned_response)

                    # 辞書から各値を取得
                    detected_ambiguities = response_data.get("detected_ambiguities", [])
                    ambiguity_count = int(response_data.get("ambiguity_count", 0)) if response_data.get("ambiguity_count") is not None else 0
                    overall_assessment = response_data.get("overall_assessment", "評価なし")

                    if "error" in response_data:
                        req_end_time = time.time()
                        req_duration = req_end_time - req_start_time
                        print(f"    エラー: {response_data['error']} (処理時間: {req_duration:.2f}秒)")
                    else:
                        req_end_time = time.time()
                        req_duration = req_end_time - req_start_time
                        print(f"    ✅ 検出完了: {ambiguity_count}個の曖昧な表現を検出 (処理時間: {req_duration:.2f}秒)")
                        if ambiguity_count > 0:
                            for amb in detected_ambiguities:
                                print(f"      🔍 {amb.get('ambiguous_phrase', 'N/A')}")

            except json.JSONDecodeError as e:
                req_end_time = time.time()
                req_duration = req_end_time - req_start_time
                
                print(f"    ❌ JSON解析エラー: {str(e)} (処理時間: {req_duration:.2f}秒)")
                print(f"    応答内容: {response_json_str[:100]}...")
                
                # JSONの修復を試みる
                try:
                    import re
                    json_match = re.search(r'\{.*\}', response_json_str, re.DOTALL)
                    if json_match:
                        json_part = json_match.group(0)
                        response_data = json.loads(json_part)
                        detected_ambiguities = response_data.get("detected_ambiguities", [])
                        ambiguity_count = int(response_data.get("ambiguity_count", 0)) if response_data.get("ambiguity_count") is not None else 0
                        overall_assessment = response_data.get("overall_assessment", "修復成功")
                        print(f"    🔧 JSON修復成功: {ambiguity_count}個検出")
                    else:
                        raise ValueError("JSON部分が見つかりません")
                        
                except (json.JSONDecodeError, ValueError):
                    detected_ambiguities = []
                    ambiguity_count = 0
                    overall_assessment = "変換エラー"
                    print(f"    ❌ 修復失敗: 変換エラーとして処理します")

            # 検出結果を辞書に格納
            new_rs_item = {
                "original": requirement_text,
                "detected_ambiguities": detected_ambiguities,
                "ambiguity_count": ambiguity_count,
                "overall_assessment": overall_assessment
            }
            new_rs_list.append(new_rs_item)
            
            # RPM制限対応の待機時間
            dynamic_wait = wait_time + random.uniform(0.0, 0.5)
            if wait_time >= 1.0:
                print(f"    ⏱️ {dynamic_wait:.1f}秒待機中...")
            time.sleep(dynamic_wait)
        
        # 機能処理完了時間の表示
        function_end_time = time.time()
        function_duration = function_end_time - function_start_time
        total_ambiguities = sum(int(item.get("ambiguity_count", 0)) if item.get("ambiguity_count") is not None else 0 for item in new_rs_list)
        print(f"  📋 機能 '{function_name}' 完了 - {len(rs_list)}件処理, {total_ambiguities}個の曖昧な表現検出 (所要時間: {function_duration:.2f}秒)\n")
        
        results_data.append({
            "function": function_name,
            "RS": new_rs_list
        })
    
    try:
        # タイムスタンプ付きファイル名を生成
        timestamped_output_path = generate_timestamped_filename(output_path)
        
        save_start_time = time.time()
        with open(timestamped_output_path, 'w', encoding='utf-8') as f:
            json.dump(results_data, f, ensure_ascii=False, indent=2)
        save_end_time = time.time()
        save_duration = save_end_time - save_start_time
        
        # 統計情報の計算
        total_ambiguities_found = 0
        for function_data in results_data:
            for rs_item in function_data.get("RS", []):
                total_ambiguities_found += int(rs_item.get("ambiguity_count", 0)) if rs_item.get("ambiguity_count") is not None else 0
        
        print(f"💾 結果を {timestamped_output_path} に保存完了 (保存時間: {save_duration:.2f}秒)")
        print(f"📊 検出統計: {total_requirements}件の要求文から{total_ambiguities_found}個の曖昧な表現を検出しました。")
        print(f"📁 履歴保存: 元ファイル名 '{output_path}' → タイムスタンプ付き '{timestamped_output_path}'")
    except IOError as e:
        print(f"❌ エラー: ファイル {timestamped_output_path if 'timestamped_output_path' in locals() else output_path} の書き込みに失敗しました - {e}")

if __name__ == "__main__":
    # プログラム開始時刻の記録
    start_time = time.time()
    start_datetime = datetime.now()
    
    print("=" * 60)
    print("ソフトウェア要求文曖昧表現検出プログラム（Zero-shot学習）")
    print("=" * 60)
    print(f"開始時刻: {start_datetime.strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    # AIモデルの選択
    print("\n使用するAIモデルを選択してください：")
    print("1. gpt-4.1-mini")
    print("2. gpt-4o")
    
    while True:
        model_choice = input("モデルを選択してください (1-2): ").strip()
        if model_choice == "1":
            selected_model = "gpt-4.1-mini"
            break
        elif model_choice == "2":
            selected_model = "gpt-4o"
            break
        else:
            print("無効な選択です。1 または 2 を入力してください。")
    
    # 入力ファイルの選択
    # 利用可能なJSONファイルを検索
    json_files = find_json_files()
    
    print("\n入力ファイルを選択してください：")
    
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
                    input_json_path = json_files[choice_num - 1]
                    break
                elif choice_num == len(json_files) + 1:
                    input_json_path = input("JSONファイルのパスを入力してください: ").strip()
                    if not Path(input_json_path).exists():
                        print(f"ファイル '{input_json_path}' が見つかりません。")
                        continue
                    break
                else:
                    print(f"無効な選択です。1-{len(json_files) + 1} を入力してください。")
            else:
                print(f"無効な選択です。1-{len(json_files) + 1} を入力してください。")
    else:
        print("利用可能なJSONファイルが見つかりませんでした。")
        input_json_path = input("JSONファイルのパスを入力してください: ").strip()
        if not Path(input_json_path).exists():
            print(f"ファイル '{input_json_path}' が見つかりません。")
            exit(1)
    
    # RPM制限回避のための設定
    print("\nRPM制限回避設定:")
    print("1. 高速 (待機時間: 0.1秒)")
    print("2. 標準 (待機時間: 0.5秒)")
    print("3. 安全 (待機時間: 1.0秒)")
    print("4. 保守的 (待機時間: 2.0秒)")
    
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
    
    # 出力ファイル名の決定（モデル名を含める）
    model_suffix = selected_model.replace(".", "")  # "gpt-4.1-mini" -> "gpt-41-mini"
    output_json_path = f'ambiguity_detection_zeroshot_{model_suffix}_results.json'

    output_dir = Path('zeroshot')
    output_dir.mkdir(parents=True, exist_ok=True)
    output_json_path = str(output_dir / output_json_path)
    
    print(f"\n使用モデル: {selected_model} (ゼロショット学習)")
    print(f"入力ファイル: {input_json_path}")
    print(f"出力ファイル: {output_json_path}")
    print(f"RPM設定: 基本待機時間 {wait_time}秒")
    
    # 処理時間の予測を表示
    try:
        with open(input_json_path, 'r', encoding='utf-8') as f:
            temp_requirements = json.load(f)
        total_reqs = sum(len(item.get("RS", [])) for item in temp_requirements)
        estimated_time_minutes = (total_reqs * wait_time) / 60
        estimated_hours = int(estimated_time_minutes // 60)
        estimated_mins = int(estimated_time_minutes % 60)
        
        print(f"📊 処理予測:")
        print(f"   - 要求文数: {total_reqs}件")
        print(f"   - 推定実行時間: 約{estimated_hours}時間{estimated_mins}分")
        
        if wait_time >= 1.0:
            confirm = input("\n続行しますか？ (y/N): ").strip().lower()
            if confirm != 'y':
                print("処理をキャンセルしました。")
                exit()
        else:
            print(f"\n⚡ 高速処理モード: 待機時間{wait_time}秒で実行します")
        
        print("曖昧な表現検出処理を開始します...\n")
        
        # メイン処理実行（選択されたモデルを使用）
        analyze_requirements_for_ambiguity(input_json_path, output_json_path, selected_model, wait_time)

    except Exception as e:
        import traceback
        print(f"エラー: 処理中にエラーが発生しました - {e}")
        print("詳細なスタックトレース:")
        traceback.print_exc()
    
    # プログラム終了時刻の記録と実行時間計算
    end_time = time.time()
    end_datetime = datetime.now()
    execution_time = end_time - start_time
    
    hours = int(execution_time // 3600)
    minutes = int((execution_time % 3600) // 60)
    seconds = execution_time % 60
    
    print("\n" + "=" * 60)
    print("曖昧な表現検出処理完了")
    print("=" * 60)
    print(f"開始時刻: {start_datetime.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"終了時刻: {end_datetime.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"実行時間: {hours:02d}時間 {minutes:02d}分 {seconds:05.2f}秒")
    print("=" * 60)