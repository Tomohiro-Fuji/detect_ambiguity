import json
import glob
from pathlib import Path
from datetime import datetime
import os

def extract_ambiguous_requirements(input_file_path, output_file_path):
    """
    曖昧化された要求文JSONファイルから"ambiguous"の内容のみを抽出する関数
    
    Args:
        input_file_path (str): 入力JSONファイルのパス
        output_file_path (str): 出力JSONファイルのパス
    
    Returns:
        dict: 抽出結果の統計情報
    """
    try:
        with open(input_file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError) as e:
        print(f"エラー: {input_file_path} の読み込みに失敗しました - {e}")
        return None

    extracted_data = []
    total_functions = 0
    total_requirements = 0
    
    print(f"📄 処理ファイル: {input_file_path}")
    
    for function_item in data:
        function_name = function_item.get("function", "機能名なし")
        rs_list = function_item.get("RS", [])
        
        total_functions += 1
        function_requirements = []
        
        for rs_item in rs_list:
            # "ambiguous"フィールドを抽出
            ambiguous_text = rs_item.get("ambiguous", "")
            
            if ambiguous_text:
                function_requirements.append(ambiguous_text)
                total_requirements += 1
        
        # 機能に曖昧化された要求文がある場合のみ追加
        if function_requirements:
            extracted_data.append({
                "function": function_name,
                "RS": function_requirements
            })
    
    # 結果をJSONファイルに保存
    try:
        with open(output_file_path, 'w', encoding='utf-8') as f:
            json.dump(extracted_data, f, ensure_ascii=False, indent=2)
        
        print(f"✅ 抽出完了: {output_file_path}")
        print(f"   - 機能数: {total_functions}")
        print(f"   - 抽出された要求文数: {total_requirements}")
        
        return {
            "input_file": input_file_path,
            "output_file": output_file_path,
            "total_functions": total_functions,
            "total_requirements": total_requirements
        }
        
    except IOError as e:
        print(f"❌ エラー: {output_file_path} の書き込みに失敗しました - {e}")
        return None

def generate_output_filename(input_filename):
    """
    入力ファイル名から出力ファイル名を生成する関数
    
    Args:
        input_filename (str): 入力ファイル名
    
    Returns:
        str: 出力ファイル名
    """
    # ファイル名と拡張子を分離
    name_part = Path(input_filename).stem
    
    # "ambiguous_requirements_with_type_" を "extracted_ambiguous_" に置換
    if name_part.startswith("ambiguous_requirements_with_type_"):
        output_name = name_part.replace("ambiguous_requirements_with_type_", "extracted_ambiguous_")
    else:
        output_name = f"extracted_{name_part}"
    
    return f"{output_name}.json"

def find_ambiguous_files():
    """
    ワークスペース内のambiguous_requirements_*.jsonファイルを検索する関数
    
    Returns:
        list: 見つかったファイルのパスリスト
    """
    patterns = [
        "ambiguous_requirements_with_type_*.json",
        "ambiguous_requirements_*.json"
    ]
    
    found_files = []
    for pattern in patterns:
        matching_files = glob.glob(pattern)
        found_files.extend(matching_files)
    
    # 重複を除去してソート
    found_files = sorted(list(set(found_files)))
    return found_files

def create_combined_output(extraction_results, combined_output_path):
    """
    複数のファイルから抽出した結果を統合したJSONファイルを作成する関数
    
    Args:
        extraction_results (list): 抽出結果のリスト
        combined_output_path (str): 統合出力ファイルのパス
    """
    combined_data = {
        "extraction_info": {
            "extraction_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "total_files_processed": len(extraction_results),
            "total_functions": sum(result["total_functions"] for result in extraction_results if result),
            "total_requirements": sum(result["total_requirements"] for result in extraction_results if result)
        },
        "extracted_by_file": []
    }
    
    for result in extraction_results:
        if result:
            # 各ファイルから抽出したデータを読み込み
            try:
                with open(result["output_file"], 'r', encoding='utf-8') as f:
                    file_data = json.load(f)
                
                combined_data["extracted_by_file"].append({
                    "source_file": result["input_file"],
                    "extraction_stats": {
                        "functions": result["total_functions"],
                        "requirements": result["total_requirements"]
                    },
                    "data": file_data
                })
            except Exception as e:
                print(f"⚠️ 警告: {result['output_file']} の読み込みでエラー - {e}")
    
    # 統合結果を保存
    try:
        with open(combined_output_path, 'w', encoding='utf-8') as f:
            json.dump(combined_data, f, ensure_ascii=False, indent=2)
        print(f"📊 統合ファイル作成完了: {combined_output_path}")
    except IOError as e:
        print(f"❌ エラー: 統合ファイルの書き込みに失敗しました - {e}")

if __name__ == "__main__":
    print("=" * 60)
    print("曖昧化要求文抽出プログラム")
    print("=" * 60)
    print(f"開始時刻: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    # ambiguous_requirements_*.jsonファイルを検索
    ambiguous_files = find_ambiguous_files()
    
    if not ambiguous_files:
        print("❌ ambiguous_requirements_*.jsonファイルが見つかりませんでした。")
        exit(1)
    
    print(f"\n🔍 見つかったファイル: {len(ambiguous_files)}個")
    for i, file_path in enumerate(ambiguous_files, 1):
        print(f"  {i}. {file_path}")
    
    # 処理モードの選択
    print("\n処理モードを選択してください：")
    print("1. 全てのファイルを自動処理")
    print("2. 特定のファイルを選択して処理")
    print("3. カスタムファイルパスを入力")
    
    while True:
        mode_choice = input("選択肢を入力してください (1-3): ").strip()
        if mode_choice in ["1", "2", "3"]:
            break
        else:
            print("無効な選択です。1, 2, または 3 を入力してください。")
    
    files_to_process = []
    
    if mode_choice == "1":
        # 全てのファイルを処理
        files_to_process = ambiguous_files
        print(f"\n⚡ 全{len(ambiguous_files)}個のファイルを処理します")
        
    elif mode_choice == "2":
        # 特定のファイルを選択
        print("\n処理するファイルを選択してください（複数選択可、カンマ区切り）:")
        
        while True:
            selection = input(f"ファイル番号を入力 (1-{len(ambiguous_files)}): ").strip()
            try:
                indices = [int(x.strip()) - 1 for x in selection.split(",")]
                if all(0 <= idx < len(ambiguous_files) for idx in indices):
                    files_to_process = [ambiguous_files[idx] for idx in indices]
                    break
                else:
                    print(f"無効な番号が含まれています。1-{len(ambiguous_files)}の範囲で入力してください。")
            except ValueError:
                print("無効な入力です。数字をカンマ区切りで入力してください。")
                
    elif mode_choice == "3":
        # カスタムファイルパス
        custom_path = input("JSONファイルのパスを入力してください: ").strip()
        if Path(custom_path).exists():
            files_to_process = [custom_path]
        else:
            print(f"ファイル '{custom_path}' が見つかりません。")
            exit(1)
    
    # 統合出力ファイルの作成確認
    create_combined = False
    if len(files_to_process) > 1:
        combined_choice = input("\n統合ファイルも作成しますか？ (y/N): ").strip().lower()
        create_combined = (combined_choice == 'y')
    
    # 抽出処理の実行
    print(f"\n🚀 抽出処理開始...")
    print("-" * 50)
    
    extraction_results = []
    
    for i, input_file in enumerate(files_to_process, 1):
        print(f"\n[{i}/{len(files_to_process)}] 処理中: {input_file}")
        
        # 出力ファイル名を生成
        output_file = generate_output_filename(input_file)
        
        # 抽出処理を実行
        result = extract_ambiguous_requirements(input_file, output_file)
        extraction_results.append(result)
    
    # 統合ファイルの作成
    if create_combined and extraction_results:
        print(f"\n📊 統合ファイルを作成中...")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        combined_output_path = f"extracted_ambiguous_combined_{timestamp}.json"
        create_combined_output(extraction_results, combined_output_path)
    
    # 処理結果の表示
    print("\n" + "=" * 60)
    print("抽出処理完了")
    print("=" * 60)
    
    successful_extractions = [r for r in extraction_results if r is not None]
    total_functions = sum(r["total_functions"] for r in successful_extractions)
    total_requirements = sum(r["total_requirements"] for r in successful_extractions)
    
    print(f"処理結果:")
    print(f"  - 処理ファイル数: {len(files_to_process)}")
    print(f"  - 成功: {len(successful_extractions)}")
    print(f"  - 失敗: {len(files_to_process) - len(successful_extractions)}")
    print(f"  - 総機能数: {total_functions}")
    print(f"  - 総要求文数: {total_requirements}")
    
    if successful_extractions:
        print(f"\n📁 作成されたファイル:")
        for result in successful_extractions:
            print(f"  - {result['output_file']}")
        
        if create_combined:
            print(f"  - {combined_output_path} (統合ファイル)")
    
    print("=" * 60)