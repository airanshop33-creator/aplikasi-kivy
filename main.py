import os
import json
import random
import csv
import requests
import threading
from io import StringIO

from kivymd.app import MDApp
from kivymd.uix.screen import MDScreen
from kivymd.uix.screenmanager import MDScreenManager
from kivymd.uix.button import MDRectangleFlatButton, MDRaisedButton, MDRoundFlatButton
from kivymd.uix.label import MDLabel
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.textfield import MDTextField
from kivymd.uix.card import MDCard
from kivymd.uix.toolbar import MDTopAppBar
from kivy.metrics import dp
from kivy.uix.scrollview import ScrollView
from kivy.clock import Clock

# Configuration
SPREADSHEET_ID = "1x5zvzoFVjGsDixQpIYijpbouoSWmVNLTjOdjGqU1xjE"
SESSION_FILE = "user_session.json"

SHEET_GIDS = {
    "Sheet1": "0",
    "Sheet2": "1",
    "Sheet3": "2",
    "Sheet4": "3"
}

def get_csv_url(sheet_name):
    return f"https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}/gviz/tq?tqx=out:csv&sheet={sheet_name}"

def load_questions_from_sheet(sheet_name):
    questions = []
    url = get_csv_url(sheet_name)
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            csv_data = StringIO(response.content.decode('utf-8-sig'))
            reader = csv.DictReader(csv_data)
            vocab_list = list(reader)
            
            all_translations = []
            for row in vocab_list:
                trans = row.get('Bahasa') or row.get('translation') or row.get('trans')
                if trans:
                    all_translations.append(trans.strip())
            
            for row in vocab_list:
                term = (row.get('English') or row.get('term') or '').strip()
                correct_ans = (row.get('Bahasa') or row.get('translation') or '').strip()
                
                if term and correct_ans:
                    wrong_answers = [t for t in all_translations if t != correct_ans]
                    selected_wrong = random.sample(wrong_answers, min(3, len(wrong_answers)))
                    
                    options = [correct_ans] + selected_wrong
                    random.shuffle(options)
                    
                    questions.append({
                        "question": f"Apa arti dari '{term}'?",
                        "options": options,
                        "answer": correct_ans
                    })
    except Exception as e:
        print(f"Error loading sheet {sheet_name}: {e}")
    
    if not questions:
        questions = [{
            "question": "Gagal memuat data online / Koneksi terputus.",
            "options": ["Jawaban A", "Jawaban B", "Jawaban C", "Jawaban D"],
            "answer": "Jawaban A"
        }]
    return questions


# ==========================================
# 1. LAYAR SIGN IN
# ==========================================
class SignInScreen(MDScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        
        layout = MDBoxLayout(orientation='vertical', padding=dp(30), spacing=dp(20), pos_hint={'center_y': 0.5})
        
        title = MDLabel(
            text="Maritime English App",
            halign="center",
            font_style="H4",
            size_hint_y=None,
            height=dp(50)
        )
        subtitle = MDLabel(
            text="Silakan masuk untuk memulai latihan",
            halign="center",
            font_style="Subtitle1",
            theme_text_color="Hint",
            size_hint_y=None,
            height=dp(30)
        )
        
        self.username_input = MDTextField(
            hint_text="Username",
            icon_right="account",
            size_hint_x=None,
            width=dp(280),
            pos_hint={'center_x': 0.5}
        )
        
        self.gmail_input = MDTextField(
            hint_text="Email Gmail",
            icon_right="email",
            size_hint_x=None,
            width=dp(280),
            pos_hint={'center_x': 0.5}
        )
        
        btn_submit = MDRaisedButton(
            text="SIGN IN",
            pos_hint={'center_x': 0.5},
            on_release=self.save_user_session
        )
        
        layout.add_widget(title)
        layout.add_widget(subtitle)
        layout.add_widget(self.username_input)
        layout.add_widget(self.gmail_input)
        layout.add_widget(btn_submit)
        
        self.add_widget(layout)

    def save_user_session(self, instance):
        username = self.username_input.text.strip()
        gmail = self.gmail_input.text.strip()
        
        if username and gmail:
            session_data = {"username": username, "gmail": gmail}
            with open(SESSION_FILE, "w") as f:
                json.dump(session_data, f)
            
            app = MDApp.get_running_app()
            app.show_menu_screen(username)


# ==========================================
# 2. LAYAR MENU UTAMA
# ==========================================
class MainMenuScreen(MDScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        
        self.main_layout = MDBoxLayout(orientation='vertical')
        
        self.toolbar = MDTopAppBar(
            title="Halo, Pelaut!",
            right_action_items=[["logout", lambda x: self.logout()]]
        )
        self.main_layout.add_widget(self.toolbar)
        
        scroll = ScrollView()
        cards_layout = MDBoxLayout(orientation='vertical', padding=dp(20), spacing=dp(15), size_hint_y=None)
        cards_layout.bind(minimum_height=cards_layout.setter('height'))
        
        menu_items = [
            {
                "title": "Kosa Kata Umum",
                "subtitle": "Lancar kosa kata keseharian di kapal",
                "sheet": "Sheet1"
            },
            {
                "title": "Kosa Kata Keselamatan",
                "subtitle": "Lancar kosa kata keselamatan di kapal",
                "sheet": "Sheet2"
            },
            {
                "title": "Kosa Kata Kenavigasian",
                "subtitle": "Lancar bicara sebagai kru deck",
                "sheet": "Sheet3"
            },
            {
                "title": "Kosa Kata Permesinan Kapal",
                "subtitle": "Lancar bicara sebagai kru mesin",
                "sheet": "Sheet4"
            }
        ]
        
        for item in menu_items:
            card = MDCard(
                orientation='vertical',
                padding=dp(15),
                spacing=dp(5),
                size_hint=(1, None),
                height=dp(90),
                radius=[15, 15, 15, 15],
                elevation=2,
                on_release=lambda x, s=item["sheet"], t=item["title"]: self.start_quiz(s, t)
            )
            
            lbl_title = MDLabel(
                text=item["title"],
                font_style="H6",
                bold=True
            )
            lbl_sub = MDLabel(
                text=item["subtitle"],
                font_style="Caption",
                theme_text_color="Hint"
            )
            
            card.add_widget(lbl_title)
            card.add_widget(lbl_sub)
            cards_layout.add_widget(card)
            
        scroll.add_widget(cards_layout)
        self.main_layout.add_widget(scroll)
        self.add_widget(self.main_layout)

    def set_username(self, username):
        self.toolbar.title = f"Halo, {username}!"

    def start_quiz(self, sheet_name, title):
        app = MDApp.get_running_app()
        app.start_quiz_screen(sheet_name, title)

    def logout(self):
        if os.path.exists(SESSION_FILE):
            os.remove(SESSION_FILE)
        app = MDApp.get_running_app()
        app.show_signin_screen()


# ==========================================
# 3. LAYAR KUIS
# ==========================================
class QuizScreen(MDScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.sheet_name = "Sheet1"
        self.category_title = ""
        self.current_index = 0
        self.score = 0
        self.questions_data = []

        layout = MDBoxLayout(orientation='vertical', padding=dp(20), spacing=dp(15))
        
        header_layout = MDBoxLayout(orientation='horizontal', size_hint_y=None, height=dp(40))
        btn_back = MDRoundFlatButton(text="< Kembali", on_release=self.go_back)
        self.score_label = MDLabel(text="Skor: 0", halign="right", font_style="Subtitle1")
        header_layout.add_widget(btn_back)
        header_layout.add_widget(self.score_label)
        layout.add_widget(header_layout)

        self.question_label = MDLabel(
            text="Memuat soal...", 
            halign="center", 
            font_style="H5",
            size_hint_y=None, 
            height=dp(100)
        )
        layout.add_widget(self.question_label)

        self.options_layout = MDBoxLayout(orientation='vertical', spacing=dp(10))
        layout.add_widget(self.options_layout)

        self.add_widget(layout)

    def setup_quiz(self, sheet_name, category_title):
        self.sheet_name = sheet_name
        self.category_title = category_title
        self.current_index = 0
        self.score = 0
        self.score_label.text = "Skor: 0"
        self.question_label.text = "Mengambil data dari Google Sheets..."
        self.options_layout.clear_widgets()

        # Ambil data secara asynchronous (background thread)
        threading.Thread(target=self._fetch_questions_thread, daemon=True).start()

    def _fetch_questions_thread(self):
        data = load_questions_from_sheet(self.sheet_name)
        Clock.schedule_once(lambda dt: self._on_questions_loaded(data))

    def _on_questions_loaded(self, data):
        self.questions_data = data
        self.load_question()

    def load_question(self):
        self.options_layout.clear_widgets()
        if self.current_index < len(self.questions_data):
            data = self.questions_data[self.current_index]
            self.question_label.text = data["question"]
            
            for opt in data["options"]:
                btn = MDRectangleFlatButton(
                    text=opt,
                    size_hint=(1, None),
                    height=dp(50),
                    on_release=lambda x, choice=opt: self.check_answer(choice)
                )
                self.options_layout.add_widget(btn)
        else:
            self.question_label.text = f"Kuis Selesai!\nSkor Akhir: {self.score}/{len(self.questions_data)}"
            btn_finish = MDRaisedButton(
                text="KEMBALI KE MENU",
                pos_hint={'center_x': 0.5},
                on_release=self.go_back
            )
            self.options_layout.add_widget(btn_finish)

    def check_answer(self, selected_option):
        correct_answer = self.questions_data[self.current_index]["answer"]
        if selected_option == correct_answer:
            self.score += 1
            self.score_label.text = f"Skor: {self.score}"

        self.current_index += 1
        self.load_question()

    def go_back(self, instance=None):
        app = MDApp.get_running_app()
        app.show_menu_screen()


# ==========================================
# APLIKASI UTAMA
# ==========================================
class MaritimeEnglishApp(MDApp):
    def build(self):
        self.theme_cls.primary_palette = "Blue"
        
        # Screen Manager
        self.sm = MDScreenManager()
        
        self.signin_screen = SignInScreen(name="signin")
        self.menu_screen = MainMenuScreen(name="menu")
        self.quiz_screen = QuizScreen(name="quiz")
        
        self.sm.add_widget(self.signin_screen)
        self.sm.add_widget(self.menu_screen)
        self.sm.add_widget(self.quiz_screen)
        
        # Cek Session Pengguna
        if os.path.exists(SESSION_FILE):
            try:
                with open(SESSION_FILE, "r") as f:
                    data = json.load(f)
                    username = data.get("username", "Pelaut")
                    self.menu_screen.set_username(username)
                    self.sm.current = "menu"
                    return self.sm
            except Exception:
                pass
        
        self.sm.current = "signin"
        return self.sm

    def show_menu_screen(self, username=None):
        if username:
            self.menu_screen.set_username(username)
        self.sm.current = "menu"

    def show_signin_screen(self):
        self.sm.current = "signin"

    def start_quiz_screen(self, sheet_name, title):
        self.quiz_screen.setup_quiz(sheet_name, title)
        self.sm.current = "quiz"

if __name__ == "__main__":
    MaritimeEnglishApp().run()