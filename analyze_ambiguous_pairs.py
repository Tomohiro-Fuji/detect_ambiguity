import json
from openai_client import client
import time
from datetime import datetime
import random
from pathlib import Path
import glob

def extract_appropriateness(llm_analysis):
    """
    LLM分析結果から適切性を抽出する関数
    
    Args:
        llm_analysis (str): LLMの分析結果テキスト
    
    Returns:
        str: "適切" または "不適切" または "不明"
    """
    if not llm_analysis or llm_analysis.startswith("エラー:"):
        return "不明"
    
    # 適切性の判定を抽出
    if "適切性: 適切" in llm_analysis:
        return "適切"
    elif "適切性: 不適切" in llm_analysis:
        return "不適切"
    else:
        return "不明"

def format_and_display_results(json_file_path):
    """
    LLM分析結果のJSONファイルを読み込んで、見やすい形式で表示する
    
    Args:
        json_file_path (str): 分析結果JSONファイルのパス
    """
    try:
        with open(json_file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError) as e:
        print(f"エラー: 結果ファイルの読み込みに失敗しました - {e}")
        return

    print("\n" + "=" * 80)
    print("LLM分析結果 - 整形表示")
    print("=" * 80)
    
    total_pairs = 0
    appropriate_count = 0
    inappropriate_count = 0
    
    for function_data in data:
        function_name = function_data.get("function", "機能名なし")
        rs_list = function_data.get("RS", [])
        
        if not rs_list:
            continue
            
        print(f"\n📋 機能: {function_name}")
        print("-" * 60)
        
        for i, rs_item in enumerate(rs_list, 1):
            total_pairs += 1
            
            original = rs_item.get("original", "")
            ambiguous = rs_item.get("ambiguous", "")
            llm_analysis = rs_item.get("llm_analysis", "")
            result = rs_item.get("result", "不明")
            
            print(f"\n[{i}] 要求文ペア:")
            print(f"元の要求文:")
            print(f"  {original}")
            print(f"曖昧化された要求文:")
            print(f"  {ambiguous}")
            
            print("\n🔍 LLM分析結果:")
            if llm_analysis:
                # \nを実際の改行に変換して表示
                formatted_analysis = llm_analysis.replace('\\n', '\n').replace('\\t', '  ')
                
                # 分析結果を行ごとに処理して見やすくする
                lines = formatted_analysis.split('\n')
                for line in lines:
                    if line.strip():
                        print(f"  {line}")
                    else:
                        print()
            else:
                print("  分析結果がありません")
            
            # 判定結果を表示
            print(f"\n📊 判定結果: {result}")
            
            # 適切性をカウント
            if result == "適切":
                appropriate_count += 1
            elif result == "不適切":
                inappropriate_count += 1
            
            print("\n" + "─" * 60)
    
    # 統計情報を表示
    print(f"\n📊 分析統計:")
    print(f"  総ペア数: {total_pairs}")
    print(f"  適切な曖昧化: {appropriate_count} ({appropriate_count/total_pairs*100:.1f}%)" if total_pairs > 0 else "  適切な曖昧化: 0")
    print(f"  不適切な曖昧化: {inappropriate_count} ({inappropriate_count/total_pairs*100:.1f}%)" if total_pairs > 0 else "  不適切な曖昧化: 0")
    print("=" * 80)

def find_ambiguous_requirements_files():
    """
    ワークスペース内のambiguous_requirements_with_*.jsonファイルを検索する関数
    
    Returns:
        list: 見つかったJSONファイルのパスリスト
    """
    patterns = [
        "ambiguous_requirements_with_*.json",
        "ambiguous_requirements_*.json"
    ]
    
    found_files = []
    for pattern in patterns:
        matching_files = glob.glob(pattern)
        found_files.extend(matching_files)
    
    # 重複を除去してソート
    found_files = sorted(list(set(found_files)))
    return found_files

def select_input_file():
    """
    ユーザーに入力JSONファイルを選択してもらう関数
    
    Returns:
        str: 選択されたファイルのパス
    """
    ambiguous_files = find_ambiguous_requirements_files()
    
    print("\n分析対象のambiguous_requirements_with_*.jsonファイルを選択してください：")
    
    if ambiguous_files:
        for i, file_path in enumerate(ambiguous_files, 1):
            file_size = Path(file_path).stat().st_size
            file_size_kb = file_size / 1024
            print(f"{i}. {file_path} ({file_size_kb:.1f}KB)")
        print(f"{len(ambiguous_files) + 1}. カスタムファイルパスを入力")
        
        while True:
            file_choice = input(f"選択肢を入力してください (1-{len(ambiguous_files) + 1}): ").strip()
            
            if file_choice.isdigit():
                choice_num = int(file_choice)
                if 1 <= choice_num <= len(ambiguous_files):
                    return ambiguous_files[choice_num - 1]
                elif choice_num == len(ambiguous_files) + 1:
                    input_path = input("JSONファイルのパスを入力してください: ").strip()
                    if not Path(input_path).exists():
                        print(f"ファイル '{input_path}' が見つかりません。")
                        continue
                    return input_path
                else:
                    print(f"無効な選択です。1-{len(ambiguous_files) + 1} を入力してください。")
            else:
                print(f"無効な選択です。1-{len(ambiguous_files) + 1} を入力してください。")
    else:
        print("利用可能なambiguous_requirements_with_*.jsonファイルが見つかりませんでした。")
        input_path = input("JSONファイルのパスを入力してください: ").strip()
        if not Path(input_path).exists():
            print(f"ファイル '{input_path}' が見つかりません。")
            exit(1)
        return input_path

def select_model():
    """
    ユーザーにAIモデルを選択してもらう関数
    
    Returns:
        str: 選択されたモデル名
    """
    print("\n使用するAIモデルを選択してください：")
    print("1. gpt-4.1-mini")
    print("2. gpt-4o")
    
    while True:
        model_choice = input("モデルを選択してください (1-2): ").strip()
        if model_choice == "1":
            return "gpt-4.1-mini"
        elif model_choice == "2":
            return "gpt-4o"
        else:
            print("無効な選択です。1 または 2 を入力してください。")

def get_analysis_prompt():
    """
    要求文ペア分析用の埋め込みプロンプトを返す関数
    
    Returns:
        str: 分析用プロンプトテンプレート
    """
    return """以下の要求文のペアを分析してください。元の要求文から曖昧化された要求文が作成されています。

【元の要求文】
{original}

【曖昧化された要求文】
{ambiguous}

次の観点から詳細に分析し、最終的に曖昧化が適切か不適切かを判定してください：
要求には構文が存在しています．例えば以下のようなものです．

[条件：返却期限を過ぎたら，][主体：システムは][対象：利用者あての督促状を][動作の制約：1分以内に][動作：送信しなければならない．]
[主体：自身検知システムは][動作の制約：自身は検出後1秒以内に][動作：警告しなければならない．]

動作の制約や条件をぼかしている場合は適切な曖昧化であると判断し，動作や対象を別のものに書き換えているものは不適切な曖昧化であると判断してください．
以下の形式で回答してください：

適切性: [適切 または 不適切]
判定理由: [適切性判定の理由]"""

def analyze_pair_with_llm(original_text, ambiguous_text, prompt_template, model="gpt-4o"):
    """
    originalとambiguousのペアをLLMで分析する関数
    
    Args:
        original_text (str): 元の要求文
        ambiguous_text (str): 曖昧化された要求文
        prompt_template (str): プロンプトテンプレート
        model (str): 使用するAIモデル名
    
    Returns:
        str: AIからのレスポンス
    """
    try:
        # プロンプトテンプレートに値を埋め込み
        filled_prompt = prompt_template.format(
            original=original_text,
            ambiguous=ambiguous_text
        )
        
        api_params = {
            "model": model,
            "messages": [
                {
                    "role": "system",
                    "content": "あなたは要求文の分析を行う専門家です。与えられた指示に従って分析を実行してください。"
                },
                {
                    "role": "user",
                    "content": filled_prompt
                }
            ],
            "max_tokens": 2000,
            "temperature": 0.1
        }
        
        response = client.chat.completions.create(**api_params)
        result = response.choices[0].message.content
        
        if not result or result.strip() == "":
            return f"エラー: APIから空の応答が返されました (model: {model})"
        
        return result.strip()
        
    except Exception as e:
        error_msg = str(e).lower()
        if any(keyword in error_msg for keyword in ['rate limit', 'too many requests', 'quota exceeded']):
            return f"エラー: RPM制限またはクォータ制限に達しました - {str(e)}"
        else:
            return f"エラー: {str(e)}"

def generate_timestamped_filename(base_filename):
    """
    ベースファイル名にタイムスタンプを付加した新しいファイル名を生成
    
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

def analyze_ambiguous_requirements(input_path, output_path, prompt_template, model="gpt-4o", wait_time=0.5, max_retries=3):
    """
    ambiguous_requirements_with_*.jsonファイルを読み込み、各ペアをLLMで分析し、
    結果を新しいJSONファイルに保存する関数
    
    Args:
        input_path (str): 入力JSONファイルのパス
        output_path (str): 出力JSONファイルのパス
        prompt_template (str): プロンプトテンプレート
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

    results_data = []
    
    # 全体のペア数をカウント
    total_pairs = sum(len(item.get("RS", [])) for item in requirements)
    processed_pairs = 0
    
    print(f"LLM分析処理開始")
    print(f"処理対象: {len(requirements)}個の機能、{total_pairs}個のペア")
    print("-" * 50)

    for function_index, item in enumerate(requirements, 1):
        function_name = item.get("function", "機能名なし")
        function_start_time = time.time()
        
        print(f"[{function_index}/{len(requirements)}] 機能: {function_name} を処理中...")
        
        new_rs_list = []
        rs_list = item.get("RS", [])
        
        for req_index, rs_item in enumerate(rs_list, 1):
            processed_pairs += 1
            req_start_time = time.time()
            
            # データ型チェック
            if not isinstance(rs_item, dict):
                print(f"  警告: RS項目が辞書でありません。スキップします: {type(rs_item)} - {rs_item}")
                continue
            
            # 必要なフィールドを取得
            original_text = rs_item.get("original", "")
            ambiguous_text = rs_item.get("ambiguous", "")
            ambiguity_type = rs_item.get("ambiguity_type_used", "")
            explanation = rs_item.get("explanation", "")
            
            if not original_text or not ambiguous_text:
                print(f"  警告: originalまたはambiguousフィールドが空です。スキップします。")
                continue
            
            progress_percent = (processed_pairs / total_pairs) * 100
            print(f"  [{req_index}/{len(rs_list)}] ({processed_pairs}/{total_pairs}, {progress_percent:.1f}%)")
            print(f"    元文: {original_text[:50]}...")
            print(f"    曖昧文: {ambiguous_text[:50]}...")
            
            # RPM制限を考慮したリトライ処理付きのAPI呼び出し
            retry_count = 0
            while retry_count <= max_retries:
                try:
                    # LLMに分析を依頼
                    analysis_result = analyze_pair_with_llm(
                        original_text, ambiguous_text, prompt_template, model
                    )
                    
                    # RPM制限エラーかどうかをチェック
                    if "rate limit" in analysis_result.lower() or "too many requests" in analysis_result.lower():
                        if retry_count < max_retries:
                            exponential_wait = wait_time * (2 ** retry_count) + random.uniform(0, 1)
                            print(f"    ⚠️  RPM制限エラー (試行 {retry_count + 1}/{max_retries + 1}). {exponential_wait:.1f}秒待機中...")
                            time.sleep(exponential_wait)
                            retry_count += 1
                            continue
                        else:
                            print(f"    ❌ 最大リトライ回数に達しました。エラー結果として記録します。")
                            break
                    
                    # 成功した場合の処理
                    req_end_time = time.time()
                    req_duration = req_end_time - req_start_time
                    print(f"    ✅ 分析完了 (所要時間: {req_duration:.2f}秒)")
                    
                    # 結果を保存（original、ambiguous、llm_analysis、resultを含む）
                    appropriateness = extract_appropriateness(analysis_result)
                    result_item = {
                        "original": rs_item.get("original", ""),
                        "ambiguous": rs_item.get("ambiguous", ""),
                        "llm_analysis": analysis_result,
                        "result": appropriateness
                    }
                    
                    new_rs_list.append(result_item)
                    break
                    
                except Exception as e:
                    if retry_count < max_retries:
                        exponential_wait = wait_time * (2 ** retry_count) + random.uniform(0, 1)
                        print(f"    ⚠️  APIエラー (試行 {retry_count + 1}/{max_retries + 1}): {str(e)[:100]}...")
                        print(f"    {exponential_wait:.1f}秒待機してリトライします...")
                        time.sleep(exponential_wait)
                        retry_count += 1
                    else:
                        print(f"    ❌ 最大リトライ回数に達しました: {str(e)}")
                        # エラー結果として記録（original、ambiguous、llm_analysis、resultを含む）
                        error_analysis = f"エラー: {str(e)}"
                        result_item = {
                            "original": rs_item.get("original", ""),
                            "ambiguous": rs_item.get("ambiguous", ""),
                            "llm_analysis": error_analysis,
                            "result": extract_appropriateness(error_analysis)
                        }
                        new_rs_list.append(result_item)
                        break
            
            # 基本待機時間（RPM制限回避）
            if retry_count == 0:  # エラーなしの場合のみ
                dynamic_wait = wait_time + random.uniform(0, 0.1)
                time.sleep(dynamic_wait)
        
        function_end_time = time.time()
        function_duration = function_end_time - function_start_time
        print(f"  📋 機能 '{function_name}' 完了 - {len(new_rs_list)}件処理 (所要時間: {function_duration:.2f}秒)\n")
        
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
        
        print(f"💾 結果を {timestamped_output_path} に保存完了 (保存時間: {save_duration:.2f}秒)")
        print(f"📊 処理統計: {total_pairs}件のペアを分析しました。")
        print(f"📁 履歴保存: 元ファイル名 '{output_path}' → タイムスタンプ付き '{timestamped_output_path}'")
    except IOError as e:
        print(f"❌ エラー: ファイル {timestamped_output_path if 'timestamped_output_path' in locals() else output_path} の書き込みに失敗しました - {e}")

if __name__ == "__main__":
    # プログラム開始時刻の記録
    start_time = time.time()
    start_datetime = datetime.now()
    
    print("=" * 70)
    print("ambiguous_requirements_with_*.json LLM分析プログラム")
    print("=" * 70)
    print(f"開始時刻: {start_datetime.strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70)
    
    try:
        # AIモデル選択
        selected_model = select_model()
        
        # 入力ファイル選択
        input_json_path = select_input_file()
        
        # 分析プロンプト取得
        prompt_template = get_analysis_prompt()
        
        # RPM制限設定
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
        
        # 出力ファイル名の決定
        model_suffix = selected_model.replace(".", "")
        output_json_path = f'llm_analysis_{model_suffix}_results.json'
        
        print(f"\n設定確認:")
        print(f"使用モデル: {selected_model}")
        print(f"入力ファイル: {input_json_path}")
        print(f"出力ファイル: {output_json_path}")
        print(f"RPM設定: 基本待機時間 {wait_time}秒")
        
        # プロンプト確認
        print(f"\nプロンプトテンプレート:")
        print("-" * 40)
        print(prompt_template)
        print("-" * 40)
        
        # 処理時間の予測を表示
        with open(input_json_path, 'r', encoding='utf-8') as f:
            temp_requirements = json.load(f)
        total_pairs = sum(len(item.get("RS", [])) for item in temp_requirements)
        estimated_time_minutes = (total_pairs * wait_time) / 60
        estimated_hours = int(estimated_time_minutes // 60)
        estimated_mins = int(estimated_time_minutes % 60)
        
        print(f"\n📊 処理予測:")
        print(f"   - ペア数: {total_pairs}件")
        print(f"   - 推定実行時間: 約{estimated_hours}時間{estimated_mins}分")
        
        # 確認
        if wait_time >= 1.0:
            confirm = input("\n続行しますか？ (y/N): ").strip().lower()
            if confirm != 'y':
                print("処理をキャンセルしました。")
                exit()
        else:
            print(f"\n⚡ 高速処理モード: 待機時間{wait_time}秒で実行します")
        
        print("LLM分析処理を開始します...\n")
        
        # メイン処理実行
        analyze_ambiguous_requirements(input_json_path, output_json_path, prompt_template, selected_model, wait_time)
        
        # 結果の整形表示
        format_and_display_results(output_json_path)
        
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
    
    print("\n" + "=" * 70)
    print("LLM分析処理完了")
    print("=" * 70)
    print(f"開始時刻: {start_datetime.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"終了時刻: {end_datetime.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"実行時間: {hours:02d}時間 {minutes:02d}分 {seconds:05.2f}秒")
    if 'output_json_path' in locals():
        print(f"出力ファイル: {output_json_path}")
    print("=" * 70)