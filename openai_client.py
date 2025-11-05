from openai import OpenAI
import json
import time
from pathlib import Path
import random

def load_api_key():
    """
    OpenAI APIキーを安全に読み込む関数
    優先順位: 1. .envファイル 2. config.jsonファイル
    
    Returns:
        str: APIキー
        
    Raises:
        ValueError: APIキーが見つからない場合
    """
    
    # 1. .envファイルからAPIキーを取得
    env_file = Path('.env')
    if env_file.exists():
        try:
            with open(env_file, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line.startswith('OPENAI_API_KEY='):
                        api_key = line.split('=', 1)[1].strip().strip('"\'')
                        if api_key:
                            print("✅ APIキーを.envファイルから読み込みました")
                            return api_key
        except Exception as e:
            print(f"⚠️ .envファイルの読み込みエラー: {e}")
    
    # 2. config.jsonファイルからAPIキーを取得
    config_file = Path('config.json')
    if config_file.exists():
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
                api_key = config.get('openai_api_key')
                if api_key:
                    print("✅ APIキーをconfig.jsonから読み込みました")
                    return api_key
        except Exception as e:
            print(f"⚠️ config.jsonファイルの読み込みエラー: {e}")
    
    # APIキーが見つからない場合のエラー
    error_msg = """
❌ OpenAI APIキーが見つかりません。以下のいずれかの方法でAPIキーを設定してください：

方法1: .envファイルを作成
  プロジェクトフォルダに.envファイルを作成し、以下を記述：
  OPENAI_API_KEY=your_api_key_here

方法2: config.jsonファイルを作成
  プロジェクトフォルダにconfig.jsonファイルを作成し、以下を記述：
  {
    "openai_api_key": "your_api_key_here"
  }

注意: .envやconfig.jsonファイルはGitにコミットしないでください！
"""
    raise ValueError(error_msg)

# APIキーを安全に読み込んでクライアントを初期化
try:
    api_key = load_api_key()
    client = OpenAI(api_key=api_key)
except ValueError as e:
    print(e)
    exit(1)

def load_ambiguity_types(file_path="ambiguity_types.json"):
    """
    曖昧な表現のタイプをJSONファイルから読み込む関数
    
    Args:
        file_path (str): JSONファイルのパス
    
    Returns:
        str: システムプロンプト用の曖昧な表現タイプの説明文字列
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            ambiguity_data = json.load(f)
        
        # JSONデータからシステムプロンプト用の文字列を生成
        types_text = "ソフトウェア要求に見られる曖昧な表現には以下のタイプが存在しています．\n"
        for item in ambiguity_data:
            types_text += f"・{item['type']}（例えば{item['example']}）\n"
        
        return types_text
        
    except (FileNotFoundError, json.JSONDecodeError) as e:
        print(f"警告: {file_path} の読み込みに失敗しました - {e}")
        # フォールバック：デフォルトのタイプリストを返す
        return "・曖昧な量詞（例えばいくつかの、多くの、少しの）\n・不明確な時間表現（例えば後で、すぐに、しばらく）\n・主観的な形容詞（例えば適切な、十分な、良い）"


def get_ambiguity_type_list(file_path="ambiguity_types.json"):
    """
    曖昧な表現のタイプのリストをJSONファイルから読み込む関数
    
    Args:
        file_path (str): JSONファイルのパス
    
    Returns:
        list: 曖昧な表現のタイプ名のリスト
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            ambiguity_data = json.load(f)
        
        # タイプの名前（'type'キー）だけをリストにして返す
        type_list = [item['type'] for item in ambiguity_data]
        return type_list
        
    except (FileNotFoundError, json.JSONDecodeError) as e:
        print(f"警告: {file_path} の読み込みに失敗しました - {e}")
        # フォールバック
        return [
            "最上級を表す用語", "主観的な用語", "あいまいな代名詞", 
            "副詞、形容詞などのあいまいな用語", "あいまいな論理文", 
            "制約のない、検証不能な用語", "比較級を表す語句", 
            "抜け穴", "全体を意味する用語", "不完全な参照"
        ]

def load_output_example(file_path="output_example3.json", k=15):
    """
    曖昧化の出力例をJSONファイルからランダムにk件サンプリングして読み込む関数
    
    Args:
        file_path (str): JSONファイルのパス
        k (int): サンプリングする例の数
    
    Returns:
        str: プロンプト用の出力例文字列（JSON配列形式）
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            example_data = json.load(f)
        
        # example_dataがリストであることを確認
        if not isinstance(example_data, list) or len(example_data) == 0:
            print(f"警告: {file_path} は空か、リスト形式ではありません。")
            raise json.JSONDecodeError("Invalid JSON format", file_path, 0)
        
        # サンプリングする数を決定
        # ファイル内の全件数よりkが大きい場合は、全件数（len）をサンプリング数とする
        actual_k = min(k, len(example_data))
        
        # ランダムにk件サンプリング
        samples = random.sample(example_data, actual_k)
        
        # サンプリングした例をJSON文字列に変換
        example_text = json.dumps(samples, ensure_ascii=False, indent=2)
        
        return example_text
        
    except (FileNotFoundError, json.JSONDecodeError) as e:
        print(f"警告: {file_path} の読み込みに失敗しました - {e}")
        # フォールバック：デフォルトの例を返す（1件のみ）
        return """[
{
  "original_text": "蓋が閉じられ、水量が適切なレベルに達したとき、沸騰を開始する。",
  "ambiguous_text": "蓋が閉じられ、水量がある程度のレベルに達したとき、沸騰を開始する。",
  "ambiguity_type": "主観的な用語",
  "explanation": "主観的な形容詞: 「適切な」を「ある程度の」に変更することで、水量の基準が不明確になり、解釈の幅が生まれた。"
}
]"""

def analyze_ambiguity_type_statistics(json_file_path):
    """
    曖昧化結果のJSONファイルから曖昧な表現タイプの統計を分析する関数
    
    Args:
        json_file_path (str): 分析対象のJSONファイルのパス
    
    Returns:
        dict: 各タイプの使用回数を含む統計辞書
    """
    try:
        with open(json_file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        type_counts = {}
        total_requirements = 0
        
        # JSONファイルの構造を自動判定
        if isinstance(data, list):
            # フラット構造かネスト構造かを判定
            if data and isinstance(data[0], dict):
                if 'function' in data[0] and 'RS' in data[0]:
                    # ネスト構造（process_requirements.pyの出力）
                    for function_group in data:
                        rs_list = function_group.get('RS', [])
                        for item in rs_list:
                            total_requirements += 1
                            ambiguity_type = item.get('ambiguity_type_used', '不明')
                            
                            # APIエラーや変換エラーを除外
                            if ambiguity_type not in ['APIエラー', '変換エラー']:
                                # セミコロンで区切られた複数のタイプを分割
                                individual_types = [t.strip() for t in ambiguity_type.split(';')]
                                
                                for individual_type in individual_types:
                                    if individual_type:  # 空文字列を除外
                                        if individual_type in type_counts:
                                            type_counts[individual_type] += 1
                                        else:
                                            type_counts[individual_type] = 1
                else:
                    # フラット構造（process_requirements_without_json.pyの出力）
                    for item in data:
                        total_requirements += 1
                        ambiguity_type = item.get('ambiguity_type_used', '不明')
                        
                        # APIエラーや変換エラーを除外
                        if ambiguity_type not in ['APIエラー', '変換エラー']:
                            # セミコロンで区切られた複数のタイプを分割
                            individual_types = [t.strip() for t in ambiguity_type.split(';')]
                            
                            for individual_type in individual_types:
                                if individual_type:  # 空文字列を除外
                                    if individual_type in type_counts:
                                        type_counts[individual_type] += 1
                                    else:
                                        type_counts[individual_type] = 1
        
        return {
            'type_counts': type_counts,
            'total_requirements': total_requirements,
            'successful_processing': sum(type_counts.values())
        }
        
    except (FileNotFoundError, json.JSONDecodeError) as e:
        print(f"エラー: {json_file_path} の読み込みに失敗しました - {e}")
        return None

def display_ambiguity_statistics(json_file_path):
    """
    曖昧化タイプの統計を表示する関数
    
    Args:
        json_file_path (str): 分析対象のJSONファイルのパス
    """
    print(f"\n" + "=" * 70)
    print(f"曖昧な表現タイプ別使用統計: {json_file_path}")
    print("=" * 70)
    
    stats = analyze_ambiguity_type_statistics(json_file_path)
    
    if stats is None:
        print("統計の生成に失敗しました。")
        return
    
    type_counts = stats['type_counts']
    total_requirements = stats['total_requirements']
    successful_processing = stats['successful_processing']
    
    if not type_counts:
        print("有効な曖昧化タイプが見つかりませんでした。")
        return
    
    # 使用回数順にソート
    sorted_types = sorted(type_counts.items(), key=lambda x: x[1], reverse=True)
    
    print(f"処理概要:")
    print(f"   - 総要求文数: {total_requirements}")
    print(f"   - 成功処理数: {successful_processing}")
    print(f"   - 処理成功率: {successful_processing/total_requirements*100:.1f}%")
    print(f"   - 使用タイプ数: {len(type_counts)}")
    
    print(f"\n曖昧な表現タイプ別使用回数:")
    print("-" * 50)
    
    # 使用回数と割合を表示
    for rank, (ambiguity_type, count) in enumerate(sorted_types, 1):
        percentage = (count / successful_processing) * 100
        print(f"  {rank:2d}. {ambiguity_type}: {count}回 ({percentage:.1f}%)")
    
    # 一行表示形式も提供
    print(f"\n一行表示形式:")
    one_line = ", ".join([f"{ambiguity_type}:{count}" for ambiguity_type, count in sorted_types])
    print(f"   {one_line}")
    
    print("=" * 70)

def generate_response(prompt, model="gpt-4.1-mini", target_type=None):
    """
    OpenAI APIを使用してレスポンスを生成する関数
    
    Args:
        prompt (str): 送信するプロンプト
        model (str): 使用するモデル名 (デフォルト: "gpt-4.1-mini")
        target_type (str, optional): 使用を強制する曖昧化タイプ. Noneの場合はモデルが選択.
    
    Returns:
        str: AIからのレスポンス
    """
    try:
        # 曖昧な表現タイプをJSONファイルから読み込み
        ambiguity_types = load_ambiguity_types()
        # 出力例をJSONファイルから読み込み (動的サンプリング k=3 を想定)
        output_example = load_output_example(k=3)
        
        # システムメッセージは共通
        system_message = {
            "role": "system", 
            "content": """
            あなたにはこれから、ソフトウェア要求文の曖昧化を行っていただきます。
            曖昧化とは、曖昧な表現を要求文中に注入する作業です。
            曖昧な表現とは、2通り以上の意味で解釈できてしまう表現のことを示します。
            """
        }
        
        # target_typeに基づいてユーザープロンプトの指示を動的に変更
        if target_type:
            # --- タイプ指定ありの場合 ---
            user_message_content = f"""**指定された曖昧な表現のタイプを必ず使用して**、以下の要求文を曖昧化してください。
JSON形式で回答してください。

**指定タイプ:** {target_type}
**要求文:** {prompt}

---
曖昧表現のタイプ（定義参考）：
{ambiguity_types}
---
出力例（参考）：
{output_example}
---

**重要：必ず以下のJSON形式で出力してください。他の文字は一切含めないでください。**
出力形式：
{{
    "original_text": "元の要求文",
    "ambiguous_text": "曖昧化された要求文",
    "ambiguity_type": "{target_type}",
    "explanation": "ambiguous_textがなぜ曖昧であるかの具体的な説明"
}}

注意：
- explanationフィールドには、冒頭に使用した曖昧な表現のタイプ（{target_type}）を必ず示し、元の文のどの部分をどのように変更したかを具体的に記述してください。
- 他のタイプと組み合わせる場合も、{target_type}を先頭に記載してください（例: {target_type}; 抜け穴）
"""
        else:
            # --- タイプ指定なしの場合 (元のプロンプトから矛盾した指示を削除) ---
            user_message_content = f"""次の要求文を曖昧化してください。JSON形式で回答してください：\n\n{prompt}

要求文に見られる曖昧表現のタイプには次に示す10種のタイプが存在します。
**曖昧な表現のタイプ：定義**
1. 最上級を表す用語：比較対象や評価基準を明示せずに「最も〜」「最高の」などの語で程度を強調する表現。
2. 主観的な用語：客観的な測定指標がなく、評価が読み手の感覚や価値観に依存する表現。
3. あいまいな代名詞：指示対象が文中で一意に特定できない代名詞。
4. 副詞、形容詞などのあいまいな用語：程度や頻度を定量的に示さず、相対的・主観的な感覚に基づく修飾語。
5. あいまいな論理文：接続詞や条件の関係が明示されず、包含・排他・依存関係が不確定な構文。
6. 制約のない、検証不能な用語：行為や条件が述べられているが、達成基準や制約条件が設定されていない表現。
7. 比較級を表す用語：比較対象や評価の基準を明示せず、「より〜」「一層〜」などの語を使って相対的に述べる表現。
8. 抜け穴：判断の条件や適用範囲を限定せずに述べることで、責任や対応の範囲を広く解釈できる表現。
9. 全体を意味する用語：「すべて」「必ず」など、例外を認めない包括的な表現。
10. 不完全な参照：他の文書や規格、要求などを参照しているが、日付・版数・節番号などの特定情報を欠いた表現。
それぞれのタイプの具体的な例は{ambiguity_types}等です。曖昧な表現のタイプと{output_example}を参考にして、要求文の曖昧化を行ってください。ただし、文の本質的な意味は保持してください。

**重要：必ず以下のJSON形式で出力してください。他の文字は一切含めないでください。**
出力形式：
{{
        "original_text": "元の要求文",
        "ambiguous_text": "曖昧化された要求文",
        "ambiguity_type": "使用した曖昧な表現のタイプ",
        "explanation": "ambiguous_textがなぜ曖昧であるかの具体的な説明"
}}

**重要：要求文を曖昧化するに当たって、複数の曖昧な用語のタイプを組み合わせる場合は、曖昧な表現のタイプの間を;で区切ってください。**

処理手順：
1. 入力された要求文を分析する
2. 10種類のタイプから、最も自然に適用できるタイプを1つ選択する
3. そのタイプに基づいて要求文を曖昧化する
4. 曖昧化した箇所とその理由を明確に説明する
5. 上記のJSON形式で結果を出力する
"""

        api_params = {
            "model": model,
            "response_format": {"type": "json_object"},
            "messages": [
                system_message,
                {"role": "user", "content": user_message_content}
            ],
            "max_tokens": 500,
            "temperature": 0.1
        }
        
        response = client.chat.completions.create(**api_params)
        result = response.choices[0].message.content
        
        # 空の応答をチェック
        if not result or result.strip() == "":
            return f"エラーが発生しました: APIから空の応答が返されました (model: {model})"
        
        return result
        
    except Exception as e:
        error_msg = str(e).lower()
        # RPM制限やその他のOpenAI API制限を検出
        if any(keyword in error_msg for keyword in ['rate limit', 'too many requests', 'quota exceeded']):
            return f"エラーが発生しました: RPM制限またはクォータ制限に達しました - {str(e)}"
        else:
            return f"エラーが発生しました: {str(e)}"

def test_json_response(test_prompt="蓋が閉じられ、水量が適切なレベルに達したとき、沸騰を開始する。"):

    """
    JSON応答のテスト関数
    """
    print("=== JSON応答テスト ===")
    print(f"テスト用プロンプト: {test_prompt}")
    
    response = generate_response(test_prompt)
    print(f"\nAIからの応答:")
    print(response)
    
    try:
        parsed_json = json.loads(response)
        print(f"\n✅ JSON解析成功:")
        print(f"  曖昧化された文: {parsed_json.get('ambiguous_text', 'N/A')}")
        print(f"  使用タイプ: {parsed_json.get('ambiguity_type', 'N/A')}")
        return True
    except json.JSONDecodeError as e:
        print(f"\n❌ JSON解析失敗: {e}")
        return False

def main():
    print("ChatGPTとの対話を開始します。'quit'と入力すると終了します。")
    
    # モデル選択
    print("\n使用するAIモデルを選択してください：")
    print("1. gpt-4.1-mini")
    print("2. gpt-4o")
    
    while True:
        choice = input("選択肢を入力してください (1 または 2): ").strip()
        if choice == "1":
            selected_model = "gpt-4.1-mini"
            break
        elif choice == "2":
            selected_model = "gpt-4o"
            break
        else:
            print("無効な選択です。1 または 2 を入力してください。")
    
    print(f"選択されたモデル: {selected_model}")
    
    # 曖昧な表現タイプをJSONファイルから読み込み
    ambiguity_types = load_ambiguity_types()
    # 出力例をJSONファイルから読み込み
    output_example = load_output_example()
    
    conversation_history = [
        {
                    "role": "system", 
                    "content": f"""あなたにはこれから、ソフトウェア要求文の曖昧化を行っていただきます。
曖昧化とは、要求文の内容を変えずに、不明瞭な要求文となるように曖昧な表現を要求文中に入れ込む作業です。
曖昧である要求とは、読者によって2通り以上の意味で解釈できてしまう要求のことを示します。
生成された曖昧化した要求文は、のちに要求文に含まれる曖昧な表現を検出する際に、LLMへの例示として使用されます。

"""
                },
                {
                    "role": "user", 
                    "content": f"""以下の要求文を曖昧化してください。JSON形式で回答してください：\n\n{prompt}
                    
要求文に見られる曖昧表現のタイプには次に示す10種のタイプが存在します。
**曖昧な表現のタイプ：定義**
1. 最上級を表す用語：比較対象や評価基準を明示せずに「最も〜」「最高の」などの語で程度を強調する表現。
2. 主観的な用語：客観的な測定指標がなく、評価が読み手の感覚や価値観に依存する表現。
3. あいまいな代名詞：指示対象が文中で一意に特定できない代名詞。
4. 副詞、形容詞などのあいまいな用語：程度や頻度を定量的に示さず、相対的・主観的な感覚に基づく修飾語。
5. あいまいな論理文：接続詞や条件の関係が明示されず、包含・排他・依存関係が不確定な構文。
6. 制約のない、検証不能な用語：行為や条件が述べられているが、達成基準や制約条件が設定されていない表現。
7. 比較級を表す用語：比較対象や評価の基準を明示せず、「より〜」「一層〜」などの語を使って相対的に述べる表現。
8. 抜け穴：判断の条件や適用範囲を限定せずに述べることで、責任や対応の範囲を広く解釈できる表現。
9. 全体を意味する用語：「すべて」「必ず」など、例外を認めない包括的な表現。
10. 不完全な参照：他の文書や規格、要求などを参照しているが、日付・版数・節番号などの特定情報を欠いた表現。


それぞれのタイプの具体的な例は次の通りです。
{ambiguity_types}

以上の曖昧な表現のタイプと{output_example}を参考にして、要求文の曖昧化を行ってください。
ただし、文の本質的な意味は保持してください。

**重要：必ず以下のJSON形式で出力してください。他の文字は一切含めないでください。**
出力形式：
{
    {
        "original_text": "元の要求文",
        "ambiguous_text": "曖昧化された要求文",
        "ambiguity_type": "使用した曖昧な表現のタイプ",
        "explanation": "どの部分をどのように曖昧化したかの具体的な説明"
    }
}

**重要：要求文を曖昧化するに当たって、複数の曖昧な用語のタイプを組み合わせる場合は、曖昧な表現のタイプの間を;で区切ってください。**
**重要：使用する曖昧な表現のタイプに偏りが生じないよう、各タイプを最低3回は必ず使用してください。**


処理手順：
1. 入力された要求文を分析する
2. 適用可能な曖昧な表現のタイプを選択する
3. そのタイプに基づいて要求文を曖昧化する
4. 曖昧化した箇所とその理由を明確に説明する
5. 上記のJSON形式で結果を出力する

注意：
- 説明文や前置きは不要です
- JSONのみを出力してください
- 必ずダブルクォートを使用してください
- 改行やインデントは自由ですが、有効なJSONにしてください
- explanationフィールドには、冒頭に使用した曖昧な表現のタイプを必ず示し、
元の文のどの部分をどのように変更したかを具体的に記述してください
- 可能な限り、10種類のタイプが均等になるように選択してください。偏りが出ないように、最近使用していないタイプを優先して選択してください。
- 曖昧化タイプはランダムに選択することを基本とし、全体として均等に分布するようにしてください。
"""
}]
    
    while True:
        prompt = input("\nあなた: ")
        if prompt.lower() == 'quit':
            print("対話を終了します。")
            break
            
        try:
            response = client.chat.completions.create(
                model=selected_model,  # 選択されたモデルを使用
                messages=conversation_history + [{"role": "user", "content": prompt}]
            )
            assistant_response = response.choices[0].message.content
            print(f"\nアシスタント: {assistant_response}")
            
            # 会話履歴を更新
            conversation_history.append({"role": "user", "content": prompt})
            conversation_history.append({"role": "assistant", "content": assistant_response})
        except Exception as e:
            print(f"\nエラーが発生しました: {str(e)}")

if __name__ == "__main__":
    print("プログラムを選択してください：")
    print("1. 対話モード")
    print("2. JSON応答テスト")
    print("3. 曖昧化タイプ統計表示")
    
    while True:
        choice = input("選択肢を入力してください (1-3): ").strip()
        if choice == "1":
            main()
            break
        elif choice == "2":
            test_json_response()
            break
        elif choice == "3":
            # 利用可能なJSONファイルを検索（タイムスタンプ付きファイルも含む）
            import glob
            
            json_patterns = [
                "ambiguous_requirements_with_type_4.1-mini*.json",
                "ambiguous_requirements_with_type_4o*.json", 
                "user_requirements_ambiguous_4.1-mini*.json",
                "user_requirements_ambiguous_4o*.json"
            ]
            
            print("\n分析対象のJSONファイルを選択してください：")
            available_files = []
            
            # パターンマッチングで全てのファイルを検索
            for pattern in json_patterns:
                matching_files = glob.glob(pattern)
                available_files.extend(matching_files)
            
            # 重複を除去してソート（新しいファイルが後に来るように）
            available_files = sorted(list(set(available_files)))
            
            for i, json_file in enumerate(available_files, 1):
                print(f"{i}. {json_file}")
            
            if not available_files:
                print("分析可能なJSONファイルが見つかりませんでした。")
                break
            
            print(f"{len(available_files)+1}. カスタムファイルパスを入力")
            
            while True:
                file_choice = input(f"選択肢を入力してください (1-{len(available_files)+1}): ").strip()
                
                if file_choice.isdigit():
                    file_idx = int(file_choice) - 1
                    if 0 <= file_idx < len(available_files):
                        selected_file = available_files[file_idx]
                        display_ambiguity_statistics(selected_file)
                        break
                    elif file_idx == len(available_files):
                        custom_path = input("JSONファイルのパスを入力してください: ").strip()
                        if Path(custom_path).exists():
                            display_ambiguity_statistics(custom_path)
                            break
                        else:
                            print(f"ファイル '{custom_path}' が見つかりません。")
                    else:
                        print(f"無効な選択です。1-{len(available_files)+1} を入力してください。")
                else:
                    print(f"無効な選択です。1-{len(available_files)+1} を入力してください。")
            break
        else:
            print("無効な選択です。1, 2, または 3 を入力してください。")
