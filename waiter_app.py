import streamlit as st
import pandas as pd
import uuid
from datetime import datetime
import requests
import json
import re

# === НАСТРОЙКА СТРАНИЦЫ ===
st.set_page_config(
    page_title="Официант - Кафе Учет",
    page_icon="👨‍🍳",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# === ПОДКЛЮЧЕНИЕ К ТЕЛЕГРАМ ===
# ⚠️ ЗАМЕНИТЕ НА ВАШИ ДАННЫЕ ⚠️
TELEGRAM_BOT_TOKEN = "8895293528:AAHX6k1TCDBSw_019BvrSU0jQYXyMTek7pY"
TELEGRAM_CHAT_ID = "6017544408"

# === ФУНКЦИИ ДЛЯ РАБОТЫ С GOOGLE SHEETS ===
def load_menu_from_google():
    """Загружает меню из Google Sheets"""
    try:
        import gspread
        from oauth2client.service_account import ServiceAccountCredentials
        
        # Проверяем наличие секретов
        if "google" not in st.secrets:
            st.warning("Секреты Google не настроены. Использую резервное меню.")
            return create_fallback_menu(), pd.DataFrame()
        
        creds_dict = st.secrets["google"]
        scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
        creds = ServiceAccountCredentials.from_json_keyfile_dict(creds_dict, scope)
        client = gspread.authorize(creds)
        
        workbook_name = st.secrets.get("GOOGLE_SHEET_NAME", "Cafe_System")
        workbook = client.open(workbook_name)
        
        # Загружаем меню
        menu_sheet = workbook.worksheet("МЕНЮ")
        records = menu_sheet.get_all_records()
        menu_df = pd.DataFrame(records)
        
        return menu_df, pd.DataFrame()
    except Exception as e:
        st.warning(f"Не удалось загрузить из Google Sheets: {e}")
        return create_fallback_menu(), pd.DataFrame()

def create_fallback_menu():
    """Резервное меню, если Google Sheets недоступен"""
    return pd.DataFrame([
        {"Блюдо": "Маргарита", "Категория": "Пиццы", "Цена продажи (₸)": 2500},
        {"Блюдо": "Диавола", "Категория": "Пиццы", "Цена продажи (₸)": 3200},
        {"Блюдо": "Четыре сыра", "Категория": "Пиццы", "Цена продажи (₸)": 3500},
        {"Блюдо": "Карбонара", "Категория": "Пиццы", "Цена продажи (₸)": 3600},
        {"Блюдо": "Каприччоза", "Категория": "Пиццы", "Цена продажи (₸)": 3800},
        {"Блюдо": "Брускетта", "Категория": "Закуски", "Цена продажи (₸)": 1200},
        {"Блюдо": "Фриттура Миста", "Категория": "Закуски", "Цена продажи (₸)": 2200},
        {"Блюдо": "Капрезе", "Категория": "Салаты", "Цена продажи (₸)": 1800},
        {"Блюдо": "Руккола с пармезаном", "Категория": "Салаты", "Цена продажи (₸)": 1600},
        {"Блюдо": "Лимонад", "Категория": "Напитки", "Цена продажи (₸)": 500},
        {"Блюдо": "Тирамису", "Категория": "Десерты", "Цена продажи (₸)": 750},
        {"Блюдо": "Панна Котта", "Категория": "Десерты", "Цена продажи (₸)": 650},
    ])

def send_to_telegram(order_text):
    """Отправляет заказ в Telegram"""
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        payload = {
            "chat_id": TELEGRAM_CHAT_ID,
            "text": order_text,
            "parse_mode": "HTML"
        }
        response = requests.post(url, json=payload, timeout=10)
        return response.ok
    except Exception as e:
        st.error(f"Ошибка отправки в Telegram: {e}")
        return False

def save_order_to_google(order_data):
    """Сохраняет заказ в Google Sheets"""
    try:
        import gspread
        from oauth2client.service_account import ServiceAccountCredentials
        
        if "google" not in st.secrets:
            return False
        
        creds_dict = st.secrets["google"]
        scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
        creds = ServiceAccountCredentials.from_json_keyfile_dict(creds_dict, scope)
        client = gspread.authorize(creds)
        
        workbook_name = st.secrets.get("GOOGLE_SHEET_NAME", "Cafe_System")
        workbook = client.open(workbook_name)
        
        # Получаем лист заказов
        try:
            orders_sheet = workbook.worksheet("ЗАКАЗЫ")
        except:
            orders_sheet = workbook.add_worksheet(title="ЗАКАЗЫ", rows="1000", cols="20")
            headers = ["ID", "Дата", "Время", "Столик", "Гости", "Официант", "Блюда", "Сумма (₸)", "Оплата", "Примечание", "Статус", "Создано"]
            orders_sheet.update("A1", [headers])
        
        # Добавляем новую строку
        new_row = [
            order_data["id"],
            order_data["date"],
            order_data["time"],
            order_data["table"],
            order_data["guests"],
            order_data["waiter"],
            order_data["dishes_text"],
            order_data["total"],
            order_data["payment"],
            order_data["comment"],
            "Новый",
            order_data["created"]
        ]
        orders_sheet.append_row(new_row)
        return True
    except Exception as e:
        st.warning(f"Не удалось сохранить в Google Sheets: {e}")
        return False

# === CSS СТИЛИ ===
st.markdown("""
<style>
    .stApp { background: linear-gradient(135deg, #2d2b2a 0%, #1a1a1a 100%); }
    .stButton > button { background: #d4a373; color: #1a1a1a; border-radius: 30px; font-weight: bold; }
    .stButton > button:hover { background: #b8834f; color: white; }
    div[data-testid="stExpander"] { background: #2a2a2a; border-radius: 15px; border: 1px solid #d4a373; }
    h1, h2, h3 { color: #d4a373 !important; }
    .stSelectbox > div, .stNumberInput > div, .stTextArea > div { background: #2a2a2a; border-radius: 10px; }
    label { color: #d4a373 !important; }
</style>
""", unsafe_allow_html=True)

# === ЗАГОЛОВОК ===
st.title("👨‍🍳 Официант - Система заказов")

# === ИНИЦИАЛИЗАЦИЯ СЕССИИ ===
if "cart" not in st.session_state:
    st.session_state.cart = {}
if "waiter_name" not in st.session_state:
    st.session_state.waiter_name = ""

# === БОКОВАЯ ПАНЕЛЬ ===
with st.sidebar:
    st.markdown("### 🍕 Информация")
    st.session_state.waiter_name = st.text_input("👤 Ваше имя", value=st.session_state.waiter_name, placeholder="Иван")
    st.markdown("---")
    st.markdown("**📖 Инструкция:**")
    st.markdown("1️⃣ Выберите блюда из меню")
    st.markdown("2️⃣ Укажите номер столика")
    st.markdown("3️⃣ Нажмите «Отправить заказ»")
    st.markdown("---")
    st.caption(f"👨‍🍳 Текущий официант: {st.session_state.waiter_name or 'не указан'}")

# === ОСНОВНОЙ ЭКРАН ===
col_left, col_right = st.columns([2, 1])

with col_left:
    st.markdown("### 🍽️ Меню")
    
    # Загрузка меню
    with st.spinner("Загрузка меню..."):
        menu_df, _ = load_menu_from_google()
    
    if menu_df.empty:
        st.warning("⚠️ Меню не загружено. Проверьте подключение к Google Sheets или настройте секреты.")
    else:
        # Получаем уникальные категории
        if "Категория" in menu_df.columns:
            categories = menu_df["Категория"].unique().tolist()
        else:
            categories = ["Пиццы", "Закуски", "Салаты", "Напитки", "Десерты"]
        
        # Отображаем категории вкладками
        tabs = st.tabs(categories)
        
        for i, category in enumerate(categories):
            with tabs[i]:
                # Фильтруем блюда по категории
                if "Категория" in menu_df.columns:
                    category_items = menu_df[menu_df["Категория"] == category]
                else:
                    category_items = menu_df
        
                if category_items.empty:
                    st.info("Нет блюд в этой категории")
                    continue
                
                # Отображаем блюда в сетке
                cols = st.columns(3)
                for idx, (_, item) in enumerate(category_items.iterrows()):
                    dish_name = item["Блюдо"]
                    price = item.get("Цена продажи (₸)", 0)
                    
                    with cols[idx % 3]:
                        with st.container():
                            st.markdown(f"**{dish_name}**")
                            st.caption(f"{price:,.0f} ₸")
                            
                            col_btn1, col_btn2 = st.columns(2)
                            with col_btn1:
                                if st.button("➕", key=f"add_{category}_{idx}_{dish_name}"):
                                    if dish_name in st.session_state.cart:
                                        st.session_state.cart[dish_name]["quantity"] += 1
                                    else:
                                        st.session_state.cart[dish_name] = {"name": dish_name, "price": price, "quantity": 1}
                                    st.rerun()
                            with col_btn2:
                                if st.button("➖", key=f"remove_{category}_{idx}_{dish_name}"):
                                    if dish_name in st.session_state.cart:
                                        if st.session_state.cart[dish_name]["quantity"] > 1:
                                            st.session_state.cart[dish_name]["quantity"] -= 1
                                        else:
                                            del st.session_state.cart[dish_name]
                                    st.rerun()

with col_right:
    st.markdown("### 🛒 Корзина")
    
    # Информация о заказе
    table_number = st.number_input("🍽️ Номер столика", min_value=1, max_value=50, value=1)
    guests = st.number_input("👥 Количество гостей", min_value=1, max_value=20, value=2)
    payment_method = st.selectbox("💳 Способ оплаты", ["Наличные", "Карта", "Kaspi", "Перевод"])
    comment = st.text_area("📝 Примечание", placeholder="Без лука, острое...")
    
    st.markdown("---")
    
    # Отображение корзины
    if not st.session_state.cart:
        st.info("🛒 Корзина пуста. Добавьте блюда из меню.")
    else:
        total = 0
        for item in st.session_state.cart.values():
            subtotal = item["price"] * item["quantity"]
            total += subtotal
            st.markdown(f"**{item['name']}** x{item['quantity']} = {subtotal:,.0f} ₸")
        
        st.markdown("---")
        st.markdown(f"### 💰 ИТОГО: {total:,.0f} ₸")
        
        # Кнопка отправки заказа
        if st.button("✅ Отправить заказ", use_container_width=True):
            if not st.session_state.waiter_name:
                st.error("❌ Введите ваше имя в боковой панели!")
            elif not st.session_state.cart:
                st.error("❌ Корзина пуста!")
            else:
                # Формируем заказ
                dishes_list = [f"{item['quantity']}x {item['name']}" for item in st.session_state.cart.values()]
                dishes_text = ", ".join(dishes_list)
                
                order_data = {
                    "id": uuid.uuid4().hex[:10].upper(),
                    "date": datetime.now().strftime("%d.%m.%Y"),
                    "time": datetime.now().strftime("%H:%M"),
                    "table": table_number,
                    "guests": guests,
                    "waiter": st.session_state.waiter_name,
                    "dishes_text": dishes_text,
                    "total": total,
                    "payment": payment_method,
                    "comment": comment,
                    "created": datetime.now().strftime("%d.%m.%Y %H:%M")
                }
                
                # Отправка в Telegram
                telegram_text = f"""
🍕 <b>НОВЫЙ ЗАКАЗ ОТ ОФИЦИАНТА!</b>

👤 <b>Официант:</b> {order_data['waiter']}
🍽️ <b>Столик:</b> {order_data['table']}
👥 <b>Гостей:</b> {order_data['guests']}

📋 <b>Состав заказа:</b>
{order_data['dishes_text']}

💰 <b>Сумма:</b> {order_data['total']:,} ₸
💳 <b>Оплата:</b> {order_data['payment']}

📝 <b>Примечание:</b> {order_data['comment'] if order_data['comment'] else '—'}

🕐 {order_data['created']}
                """
                
                with st.spinner("Отправка заказа..."):
                    telegram_ok = send_to_telegram(telegram_text)
                    sheets_ok = save_order_to_google(order_data)
                
                if telegram_ok or sheets_ok:
                    st.success(f"✅ Заказ отправлен! Стол {table_number}, сумма: {total:,.0f} ₸")
                    st.balloons()
                    st.session_state.cart = {}
                    st.rerun()
                else:
                    st.error("❌ Ошибка отправки заказа. Попробуйте ещё раз.")

# === ПОСЛЕДНИЕ ЗАКАЗЫ ===
with st.expander("📜 Последние заказы"):
    try:
        import gspread
        from oauth2client.service_account import ServiceAccountCredentials
        
        if "google" in st.secrets:
            creds_dict = st.secrets["google"]
            scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
            creds = ServiceAccountCredentials.from_json_keyfile_dict(creds_dict, scope)
            client = gspread.authorize(creds)
            
            workbook_name = st.secrets.get("GOOGLE_SHEET_NAME", "Cafe_System")
            workbook = client.open(workbook_name)
            
            try:
                orders_sheet = workbook.worksheet("ЗАКАЗЫ")
                records = orders_sheet.get_all_records()
                if records:
                    df = pd.DataFrame(records).tail(10)
                    st.dataframe(df[["Столик", "Официант", "Блюда", "Сумма (₸)", "Статус"]], use_container_width=True)
                else:
                    st.info("Нет заказов")
            except:
                st.info("Лист заказов пока пуст")
        else:
            st.info("Google Sheets не настроен. Заказы сохраняются только в Telegram.")
    except Exception as e:
        st.info(f"Не удалось загрузить последние заказы: {e}")

# === ПОДВАЛ ===
st.markdown("---")
st.caption("☕ Система учета кафе | Официант v1.0 | © 2026")