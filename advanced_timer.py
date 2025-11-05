import time
import threading
import keyboard
from datetime import timedelta

class AdvancedTimerButton:
    def __init__(self):
        self.remaining_time = timedelta(minutes=10)  # 初期値: 10分
        self.is_running = False
        self.button_pressed = False
        self.press_start_time = None
        self.long_press_threshold = 2.0  # 長押し判定時間（秒）
        self.add_minutes_amount = 3  # 長押し時の加算分数
        self.timer_thread = None
        self.stop_flag = threading.Event()
        
    def on_button_press(self):
        """ボタンが押された時の処理"""
        if not self.button_pressed:
            self.button_pressed = True
            self.press_start_time = time.time()
            print("ボタン押下開始...")
    
    def on_button_release(self):
        """ボタンが離された時の処理"""
        if self.button_pressed:
            self.button_pressed = False
            press_duration = time.time() - self.press_start_time if self.press_start_time else 0
            
            if press_duration >= self.long_press_threshold:
                self.handle_long_press()
            else:
                self.handle_short_press()
            
            self.press_start_time = None
    
    def handle_long_press(self):
        """長押し処理：残り時間に分を加算し、秒をクリア"""
        # 現在の分数を取得
        total_seconds = int(self.remaining_time.total_seconds())
        current_minutes = total_seconds // 60
        
        # 分を加算し、秒をクリアした新しい時間を設定
        new_minutes = current_minutes + self.add_minutes_amount
        self.remaining_time = timedelta(minutes=new_minutes)
        
        print(f"\n🔴 長押し検出！")
        print(f"   → {self.add_minutes_amount}分を加算")
        print(f"   → 秒をクリア")
        print(f"   → 新しい残り時間: {new_minutes}分00秒")
    
    def handle_short_press(self):
        """短押し処理：タイマーのスタート/ストップ"""
        if self.is_running:
            self.stop_timer()
            print("\n⏸️  タイマーを停止しました")
        else:
            if self.remaining_time.total_seconds() > 0:
                self.start_timer()
                print("\n▶️  タイマーを開始しました")
            else:
                print("\n❌ 残り時間が0です。長押しして時間を設定してください。")
    
    def start_timer(self):
        """タイマー開始"""
        if not self.is_running:
            self.is_running = True
            self.stop_flag.clear()
            self.timer_thread = threading.Thread(target=self._countdown_loop)
            self.timer_thread.daemon = True
            self.timer_thread.start()
    
    def stop_timer(self):
        """タイマー停止"""
        if self.is_running:
            self.is_running = False
            self.stop_flag.set()
            if self.timer_thread:
                self.timer_thread.join(timeout=1)
    
    def _countdown_loop(self):
        """カウントダウンループ"""
        while self.is_running and self.remaining_time.total_seconds() > 0:
            if self.stop_flag.wait(1):
                break
            
            self.remaining_time -= timedelta(seconds=1)
            self._display_current_time()
        
        # タイマー終了処理
        if self.remaining_time.total_seconds() <= 0:
            self.remaining_time = timedelta(0)
            self.is_running = False
            print("\n\n⏰ アラーム！タイマーが終了しました！ ⏰")
            self._play_alarm_sound()
        
        self.is_running = False
    
    def _display_current_time(self):
        """現在の残り時間を表示"""
        total_seconds = int(self.remaining_time.total_seconds())
        minutes = total_seconds // 60
        seconds = total_seconds % 60
        
        # タイマー動作中の表示
        status = "⏱️ " if self.is_running else "⏸️ "
        print(f"\r{status} 残り時間: {minutes:02d}:{seconds:02d} ", end="", flush=True)
    
    def _play_alarm_sound(self):
        """アラーム音（シミュレーション）"""
        for i in range(3):
            print("🔔 BEEP! ", end="", flush=True)
            time.sleep(0.5)
        print()
    
    def get_time_display(self):
        """現在の時間表示を取得"""
        total_seconds = int(self.remaining_time.total_seconds())
        minutes = total_seconds // 60
        seconds = total_seconds % 60
        return f"{minutes:02d}:{seconds:02d}"
    
    def set_initial_time(self, minutes):
        """初期時間を設定"""
        self.remaining_time = timedelta(minutes=minutes)
        print(f"初期時間を {minutes}分に設定しました")

def keyboard_demo():
    """キーボードを使ったデモ"""
    timer = AdvancedTimerButton()
    
    print("=== 高機能タイマーボタンのデモ ===")
    print(f"初期残り時間: {timer.get_time_display()}")
    print("\n📋 操作方法:")
    print("  🔘 スペースキー: ボタン押下/離す")
    print("  🔘 短押し: タイマー開始/停止")
    print("  🔘 長押し (2秒以上): 時間加算 + 秒クリア")
    print("  🔘 ESCキー: プログラム終了")
    print("  🔘 'r'キー: 残り時間リセット")
    
    try:
        while True:
            print(f"\n📊 現在状況:")
            print(f"   残り時間: {timer.get_time_display()}")
            print(f"   タイマー: {'🟢 動作中' if timer.is_running else '🔴 停止中'}")
            
            print("\n操作を待機中... (ESCで終了)")
            event = keyboard.read_event()
            
            if event.event_type == keyboard.KEY_DOWN:
                if event.name == 'space':
                    timer.on_button_press()
                elif event.name == 'esc':
                    timer.stop_timer()
                    print("\n👋 プログラムを終了します")
                    break
                elif event.name == 'r':
                    timer.stop_timer()
                    timer.set_initial_time(10)
                    print("タイマーをリセットしました")
            
            elif event.event_type == keyboard.KEY_UP:
                if event.name == 'space':
                    timer.on_button_release()
    
    except KeyboardInterrupt:
        timer.stop_timer()
        print("\n\n⚠️ プログラムが中断されました")

def simple_demo():
    """シンプルなコマンドラインデモ（keyboard モジュール不要）"""
    timer = AdvancedTimerButton()
    
    print("=== タイマーボタンのシンプルデモ ===")
    print(f"初期残り時間: {timer.get_time_display()}")
    print("\n操作方法:")
    print("  's' + Enter: 短押しシミュレート")
    print("  'l' + Enter: 長押しシミュレート")
    print("  'r' + Enter: 残り時間リセット")
    print("  'q' + Enter: 終了")
    
    try:
        while True:
            print(f"\n現在: {timer.get_time_display()} ({'動作中' if timer.is_running else '停止中'})")
            
            cmd = input("コマンド: ").strip().lower()
            
            if cmd == 'q':
                timer.stop_timer()
                print("終了します")
                break
            elif cmd == 's':
                # 短押しシミュレート
                timer.on_button_press()
                time.sleep(0.1)
                timer.on_button_release()
            elif cmd == 'l':
                # 長押しシミュレート
                timer.on_button_press()
                time.sleep(2.5)
                timer.on_button_release()
            elif cmd == 'r':
                timer.stop_timer()
                timer.set_initial_time(10)
            else:
                print("無効なコマンドです")
    
    except KeyboardInterrupt:
        timer.stop_timer()
        print("\nプログラム中断")

if __name__ == "__main__":
    # keyboard モジュールの利用可否をチェック
    try:
        import keyboard
        print("keyboard モジュールが利用できます。高機能デモを実行します。")
        keyboard_demo()
    except ImportError:
        print("keyboard モジュールが見つかりません。シンプルデモを実行します。")
        print("pip install keyboard でより高機能なデモが利用できます。")
        simple_demo()
