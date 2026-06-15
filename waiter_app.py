import streamlit as st
import pandas as pd
import uuid
from datetime import datetime
import requests
import json
import re
import time

# === НАСТРОЙКА СТРАНИЦЫ (АДАПТИРОВАНО ПОД ТЕЛЕФОН) ===
st.set_page_config(
    page_title="Официант - Кафе Учет",
    page_icon="👨‍🍳",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# === МОБИЛЬНАЯ АДАПТАЦИЯ (CSS ДЛЯ ТЕЛЕФОНОВ) ===
st.markdown("""
<style>
    .main .block-container {
        padding: 0.8rem !important;
        max-width: 100% !important;
    }
    
    .stButton button {
        min-height: 44px !important;
        min-width: 44px !important;
        font-size: 16px !important;
        border-radius: 30px !important;
        margin: 2px !important;
    }
    
    .stTextInput input, 
    .stNumberInput input, 
    .stTextArea textarea, 
    .stSelectbox select {
        font-size: 16px !important;
        padding: 10px !important;
        min-height: 44px !important;
    }
    
    .row-widget.stColumns {
        flex-wrap: wrap !important;
        gap: 6px !important;
    }
    
    .stButton button:active {
        transform: scale(0.96) !important;
        background: #b8834f !important;
        transition: 0.05s !important;
    }
    
    /* Стили для корзины с удалением */
    .cart-item {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 10px 0;
        border-bottom: 1px solid #d4a373;
        margin-bottom: 5px;
    }
    .cart-item-info {
        flex: 2;
    }
    .cart-item-name {
        font-weight: 600;
        font-size: 14px;
    }
    .cart-item-price {
        color: #d4a373;
        font-size: 12px;
    }
    .cart-item-remove {
        background: #e74c3c;
        color: white;
        border: none;
        border-radius: 20px;
        padding: 5px 12px;
        cursor: pointer;
        font-size: 12px;
        min-width: 60px;
    }
    .cart-item-remove:active {
        transform: scale(0.95);
    }
    
    /* Анимация добавления */
    @keyframes fadeInOut {
        0% { opacity: 0; transform: translateY(-10px); }
        15% { opacity: 1; transform: translateY(0); }
        85% { opacity: 1; transform: translateY(0); }
        100% { opacity: 0; transform: translateY(-10px); visibility: hidden; }
    }
    .toast-notification {
        position: fixed;
        bottom: 70px;
        left: 50%;
        transform: translateX(-50%);
        background: #2ecc71;
        color: white;
        padding: 10px 20px;
        border-radius: 30px;
        font-weight: bold;
        z-index: 9999;
        animation: fadeInOut 2s ease forwards;
        white-space: nowrap;
    }
    .toast-error {
        background: #e74c3c;
    }
    
    @media (max-width: 480px) {
        .main .block-container { padding: 0.5rem !important; }
        h1 { font-size: 22px !important; }
        h2, h3 { font-size: 16px !important; }
        .cart-item-remove { padding: 3px 8px; font-size: 10px; min-width: 50px; }
    }
</style>
""", unsafe_allow_html=True)

# === ФУНКЦИЯ ДЛЯ ВСПЛЫВАЮЩИХ УВЕДОМЛЕНИЙ ===
def show_toast(message, is_error=False):
    """Показывает всплывающее уведомление"""
    toast_html = f'<div class="toast-notification {"toast-error" if is_error else ""}">{message}</div>'
    st.markdown(toast_html, unsafe_allow_html=True)
    time.sleep(0.5)

# === ПОДКЛЮЧЕНИЕ К ТЕЛЕГРАМ ===
TELEGRAM_BOT_TOKEN = "8895293528:AAHX6k1TCDBSw_019BvrSU0jQYXyMTek7pY"
TELEGRAM_CHAT_ID = "6017544408"

# === ФУНКЦИИ ДЛЯ РАБОТЫ С GOOGLE SHEETS ===
def load_menu_from_google():
    """Загружает меню из Google Sheets"""
    try:
        import gspread
        from oauth2client.service_account import ServiceAccountCredentials
        
        if "google" not in st.secrets:
            return create_fallback_menu(), pd.DataFrame()
        
        creds_dict = st.secrets["google"]
        scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
        creds = ServiceAccountCredentials.from_json_keyfile_dict(creds_dict, scope)
        client = gspread.authorize(creds)
        
        workbook_name = st.secrets.get("GOOGLE_SHEET_NAME", "Cafe_System")
        workbook = client.open(workbook_name)
        
        menu_sheet = workbook.worksheet("МЕНЮ")
        records = menu_sheet.get_all_records()
        menu_df = pd.DataFrame(records)
        
        return menu_df, pd.DataFrame()
    except Exception as e:
        return create_fallback_menu(), pd.DataFrame()

def create_fallback_menu():
    """Резервное меню"""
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
        
        try:
            orders_sheet = workbook.worksheet("ЗАКАЗЫ")
        except:
            orders_sheet = workbook.add_worksheet(title="ЗАКАЗЫ", rows="1000", cols="20")
            headers = ["ID", "Дата", "Время", "Столик", "Гости", "Официант", "Блюда", "Сумма (₸)", "Оплата", "Примечание", "Статус", "Создано"]
            orders_sheet.update("A1", [headers])
        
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
        return False

# === ЗАГОЛОВОК ===
st.title("👨‍🍳 Официант")

# === ИНИЦИАЛИЗАЦИЯ СЕССИИ ===
if "cart" not in st.session_state:
    st.session_state.cart = {}
if "waiter_name" not in st.session_state:
    st.session_state.waiter_name = ""

# === БОКОВАЯ ПАНЕЛЬ ===
with st.sidebar:
    st.markdown("### 🍕 Информация")
    new_name = st.text_input("👤 Ваше имя", value=st.session_state.waiter_name, placeholder="Иван")
    if new_name != st.session_state.waiter_name:
        st.session_state.waiter_name = new_name
        st.rerun()
    st.markdown("---")
    st.markdown("**📖 Инструкция:**")
    st.markdown("1️⃣ Выберите блюда из меню")
    st.markdown("2️⃣ Укажите столик")
    st.markdown("3️⃣ Нажмите «Отправить»")
    st.markdown("---")
    if st.session_state.waiter_name:
        st.success(f"✅ {st.session_state.waiter_name}")

# === ОСНОВНОЙ ЭКРАН ===
col_left, col_right = st.columns([2, 1])

with col_left:
    st.markdown("### 🍽️ Меню")
    
    with st.spinner("Загрузка..."):
        menu_df, _ = load_menu_from_google()
    
    if menu_df.empty:
        st.warning("⚠️ Меню не загружено")
    else:
        if "Категория" in menu_df.columns:
            categories = menu_df["Категория"].unique().tolist()
        else:
            categories = ["Пиццы", "Закуски", "Салаты", "Напитки", "Десерты"]
        
        tabs = st.tabs(categories)
        
        for i, category in enumerate(categories):
            with tabs[i]:
                if "Категория" in menu_df.columns:
                    category_items = menu_df[menu_df["Категория"] == category]
                else:
                    category_items = menu_df
                
                if category_items.empty:
                    st.info("Нет блюд")
                    continue
                
                cols = st.columns(3)
                for idx, (_, item) in enumerate(category_items.iterrows()):
                    dish_name = item["Блюдо"]
                    price = item.get("Цена продажи (₸)", 0)
                    current_qty = st.session_state.cart.get(dish_name, {}).get("quantity", 0)
                    
                    with cols[idx % 3]:
                        st.markdown(f"**{dish_name}**")
                        st.caption(f"{price:,.0f} ₸")
                        
                        col_a, col_b, col_c = st.columns([1, 1, 1])
                        with col_a:
                            if st.button("➕", key=f"add_{i}_{idx}"):
                                if dish_name in st.session_state.cart:
                                    st.session_state.cart[dish_name]["quantity"] += 1
                                else:
                                    st.session_state.cart[dish_name] = {"name": dish_name, "price": price, "quantity": 1}
                                show_toast(f"✓ {dish_name} добавлена")
                                st.rerun()
                        with col_b:
                            if st.button("➖", key=f"remove_{i}_{idx}"):
                                if dish_name in st.session_state.cart:
                                    if st.session_state.cart[dish_name]["quantity"] > 1:
                                        st.session_state.cart[dish_name]["quantity"] -= 1
                                        show_toast(f"✓ {dish_name} x{st.session_state.cart[dish_name]['quantity']}")
                                    else:
                                        del st.session_state.cart[dish_name]
                                        show_toast(f"✗ {dish_name} удалена")
                                st.rerun()
                        with col_c:
                            if current_qty > 0:
                                st.markdown(f"**{current_qty}**")

with col_right:
    st.markdown("### 🛒 Корзина")
    
    table_number = st.number_input("🍽️ Столик", min_value=1, max_value=50, value=1)
    guests = st.number_input("👥 Гостей", min_value=1, max_value=20, value=2)
    payment_method = st.selectbox("💳 Оплата", ["Наличные", "Карта", "Kaspi", "Перевод"])
    comment = st.text_area("📝 Примечание", placeholder="Без лука, острое...")
    
    st.markdown("---")
    
    if not st.session_state.cart:
        st.info("🛒 Корзина пуста")
    else:
        total = 0
        for item_name, item_data in st.session_state.cart.items():
            subtotal = item_data["price"] * item_data["quantity"]
            total += subtotal
            # Отображаем каждый элемент корзины с кнопкой удаления
            col_item, col_remove = st.columns([3, 1])
            with col_item:
                st.markdown(f"**{item_data['name']}** x{item_data['quantity']} = {subtotal:,.0f} ₸")
            with col_remove:
                if st.button("🗑️", key=f"del_{item_name}"):
                    del st.session_state.cart[item_name]
                    show_toast(f"✗ {item_name} удалена")
                    st.rerun()
        
        st.markdown("---")
        st.markdown(f"### 💰 ИТОГО: {total:,.0f} ₸")
        st.markdown(f"**📦 Всего позиций:** {len(st.session_state.cart)}")
        
        # Кнопка отправки заказа
        if st.button("✅ Отправить заказ", use_container_width=True):
            if not st.session_state.waiter_name:
                st.error("❌ Введите ваше имя в боковой панели!")
            elif not st.session_state.cart:
                st.error("❌ Корзина пуста!")
            else:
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
                
                telegram_text = f"""
🍕 <b>НОВЫЙ ЗАКАЗ!</b>

👤 <b>Официант:</b> {order_data['waiter']}
🍽️ <b>Столик:</b> {order_data['table']}
👥 <b>Гостей:</b> {order_data['guests']}

📋 <b>Состав:</b>
{order_data['dishes_text']}

💰 <b>Сумма:</b> {order_data['total']:,} ₸
💳 <b>Оплата:</b> {order_data['payment']}
📝 <b>Примечание:</b> {order_data['comment'] or '—'}

🕐 {order_data['created']}
                """
                
                with st.spinner("Отправка заказа..."):
                    telegram_ok = send_to_telegram(telegram_text)
                    sheets_ok = save_order_to_google(order_data)
                
                if telegram_ok or sheets_ok:
                    st.success(f"✅ ЗАКАЗ ОТПРАВЛЕН! Стол {table_number}, сумма: {total:,.0f} ₸")
                    st.balloons()
                    st.session_state.cart = {}
                    time.sleep(1)
                    st.rerun()
                else:
                    st.error("❌ Ошибка отправки заказа. Попробуйте ещё раз!")

st.markdown("---")
st.caption("☕ Система учета кафе | Официант | © 2026")
