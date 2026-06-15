import streamlit as st
import pandas as pd
import uuid
from datetime import datetime
import requests
import json
import time

# === НАСТРОЙКА СТРАНИЦЫ ===
st.set_page_config(
    page_title="Официант",
    page_icon="🍕",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# === КОНСТАНТЫ ===
TELEGRAM_BOT_TOKEN = "8895293528:AAHX6k1TCDBSw_019BvrSU0jQYXyMTek7pY"
TELEGRAM_CHAT_ID = "6017544408"

FALLBACK_MENU = [
    {"Блюдо": "Маргарита",           "Категория": "Пиццы",   "Цена продажи (₸)": 2500},
    {"Блюдо": "Диавола",             "Категория": "Пиццы",   "Цена продажи (₸)": 3200},
    {"Блюдо": "Четыре сыра",         "Категория": "Пиццы",   "Цена продажи (₸)": 3500},
    {"Блюдо": "Карбонара",           "Категория": "Пиццы",   "Цена продажи (₸)": 3600},
    {"Блюдо": "Каприччоза",          "Категория": "Пиццы",   "Цена продажи (₸)": 3800},
    {"Блюдо": "Брускетта",           "Категория": "Закуски", "Цена продажи (₸)": 1200},
    {"Блюдо": "Фриттура Миста",      "Категория": "Закуски", "Цена продажи (₸)": 2200},
    {"Блюдо": "Капрезе",             "Категория": "Салаты",  "Цена продажи (₸)": 1800},
    {"Блюдо": "Руккола с пармезаном","Категория": "Салаты",  "Цена продажи (₸)": 1600},
    {"Блюдо": "Лимонад",             "Категория": "Напитки", "Цена продажи (₸)": 500},
    {"Блюдо": "Тирамису",            "Категория": "Десерты", "Цена продажи (₸)": 750},
    {"Блюдо": "Панна Котта",         "Категория": "Десерты", "Цена продажи (₸)": 650},
]

# === CSS ===
st.markdown("""
<style>
    .main .block-container {
        padding: 0.8rem !important;
        max-width: 100% !important;
    }

    .stButton button {
        min-height: 44px !important;
        font-size: 15px !important;
        border-radius: 24px !important;
        margin: 2px !important;
        transition: transform 0.08s ease, background 0.15s ease !important;
    }
    .stButton button:active {
        transform: scale(0.94) !important;
    }

    .stTextInput input,
    .stNumberInput input,
    .stTextArea textarea,
    .stSelectbox select {
        font-size: 16px !important;
        padding: 10px !important;
        min-height: 44px !important;
    }

    .cart-badge {
        display: inline-block;
        background: #e74c3c;
        color: white;
        border-radius: 12px;
        padding: 1px 8px;
        font-size: 12px;
        font-weight: 700;
        margin-left: 6px;
        vertical-align: middle;
    }

    @keyframes toastAnim {
        0%   { opacity: 0; transform: translateX(-50%) translateY(8px); }
        15%  { opacity: 1; transform: translateX(-50%) translateY(0); }
        80%  { opacity: 1; }
        100% { opacity: 0; }
    }
    .toast {
        position: fixed;
        bottom: 72px;
        left: 50%;
        transform: translateX(-50%);
        background: #27ae60;
        color: white;
        padding: 9px 22px;
        border-radius: 30px;
        font-weight: 600;
        font-size: 14px;
        z-index: 9999;
        animation: toastAnim 2s ease forwards;
        white-space: nowrap;
        pointer-events: none;
    }
    .toast.err { background: #e74c3c; }

    .confirm-box {
        background: rgba(231,76,60,0.1);
        border: 1px solid rgba(231,76,60,0.4);
        border-radius: 12px;
        padding: 14px;
        margin-top: 10px;
    }

    @media (max-width: 480px) {
        h1 { font-size: 20px !important; }
        h2, h3 { font-size: 15px !important; }
    }
</style>
""", unsafe_allow_html=True)


# === УТИЛИТЫ ===

def show_toast(message: str, error: bool = False):
    css_class = "toast err" if error else "toast"
    st.markdown(f'<div class="{css_class}">{message}</div>', unsafe_allow_html=True)


@st.cache_data(ttl=300, show_spinner=False)
def load_menu() -> pd.DataFrame:
    try:
        import gspread
        from oauth2client.service_account import ServiceAccountCredentials

        if "google" not in st.secrets:
            raise ValueError("Нет секретов Google")

        creds_dict = dict(st.secrets["google"])
        scope = [
            "https://spreadsheets.google.com/feeds",
            "https://www.googleapis.com/auth/drive",
        ]
        creds = ServiceAccountCredentials.from_json_keyfile_dict(creds_dict, scope)
        client = gspread.authorize(creds)

        workbook_name = st.secrets.get("GOOGLE_SHEET_NAME", "Cafe_System")
        sheet = client.open(workbook_name).worksheet("МЕНЮ")
        records = sheet.get_all_records()
        df = pd.DataFrame(records)
        if df.empty:
            raise ValueError("Пустое меню")
        return df
    except Exception:
        return pd.DataFrame(FALLBACK_MENU)


def send_to_telegram(text: str) -> bool:
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        resp = requests.post(
            url,
            json={"chat_id": TELEGRAM_CHAT_ID, "text": text, "parse_mode": "HTML"},
            timeout=10,
        )
        return resp.ok
    except Exception:
        return False


def save_order_to_google(order: dict) -> bool:
    try:
        import gspread
        from oauth2client.service_account import ServiceAccountCredentials

        if "google" not in st.secrets:
            return False

        creds_dict = dict(st.secrets["google"])
        scope = [
            "https://spreadsheets.google.com/feeds",
            "https://www.googleapis.com/auth/drive",
        ]
        creds = ServiceAccountCredentials.from_json_keyfile_dict(creds_dict, scope)
        client = gspread.authorize(creds)

        workbook_name = st.secrets.get("GOOGLE_SHEET_NAME", "Cafe_System")
        wb = client.open(workbook_name)

        try:
            ws = wb.worksheet("ЗАКАЗЫ")
        except Exception:
            ws = wb.add_worksheet(title="ЗАКАЗЫ", rows="1000", cols="20")
            headers = [
                "ID", "Дата", "Время", "Столик", "Гости",
                "Официант", "Блюда", "Сумма (₸)", "Оплата", "Примечание",
                "Статус", "Создано",
            ]
            ws.update("A1", [headers])

        ws.append_row([
            order["id"], order["date"], order["time"],
            order["table"], order["guests"], order["waiter"],
            order["dishes_text"], order["total"], order["payment"],
            order["comment"], "Новый", order["created"],
        ])
        return True
    except Exception:
        return False


def build_order_data(cart: dict, table: int, guests: int,
                     waiter: str, payment: str, comment: str) -> dict:
    dishes_list = [f"{v['quantity']}x {v['name']}" for v in cart.values()]
    total = sum(v["price"] * v["quantity"] for v in cart.values())
    now = datetime.now()
    return {
        "id":          uuid.uuid4().hex[:10].upper(),
        "date":        now.strftime("%d.%m.%Y"),
        "time":        now.strftime("%H:%M"),
        "table":       table,
        "guests":      guests,
        "waiter":      waiter,
        "dishes_text": ", ".join(dishes_list),
        "total":       total,
        "payment":     payment,
        "comment":     comment,
        "created":     now.strftime("%d.%m.%Y %H:%M"),
    }


def build_telegram_text(order: dict) -> str:
    return (
        f"🍕 <b>НОВЫЙ ЗАКАЗ!</b>\n\n"
        f"👤 <b>Официант:</b> {order['waiter']}\n"
        f"🍽️ <b>Столик:</b> {order['table']}\n"
        f"👥 <b>Гостей:</b> {order['guests']}\n\n"
        f"📋 <b>Состав:</b>\n{order['dishes_text']}\n\n"
        f"💰 <b>Сумма:</b> {order['total']:,} ₸\n"
        f"💳 <b>Оплата:</b> {order['payment']}\n"
        f"📝 <b>Примечание:</b> {order['comment'] or '—'}\n\n"
        f"🕐 {order['created']}"
    )


# === ИНИЦИАЛИЗАЦИЯ SESSION STATE ===
defaults = {
    "cart":           {},
    "waiter_name":    "",
    "order_history":  [],
    "confirm_open":   False,
}
for key, val in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = val


# =====================================================================
# ШАПКА
# =====================================================================
cart_count = sum(v["quantity"] for v in st.session_state.cart.values())
badge = f'<span class="cart-badge">{cart_count}</span>' if cart_count else ""
st.markdown(f"# 👨‍🍳 Официант&nbsp;{badge}", unsafe_allow_html=True)

if not st.session_state.waiter_name:
    name_input = st.text_input(
        "Введите ваше имя, чтобы начать работу",
        placeholder="Иван",
        key="name_input_main",
    )
    if name_input:
        st.session_state.waiter_name = name_input
        st.rerun()
    st.stop()
else:
    col_name, col_change = st.columns([5, 1])
    with col_name:
        st.caption(f"👤 Официант: **{st.session_state.waiter_name}**")
    with col_change:
        if st.button("Сменить", key="change_waiter"):
            st.session_state.waiter_name = ""
            st.session_state.cart = {}
            st.session_state.order_history = []
            st.session_state.confirm_open = False
            st.rerun()

st.markdown("---")

# =====================================================================
# БОКОВАЯ ПАНЕЛЬ СО СТАТИСТИКОЙ
# =====================================================================
with st.sidebar:
    st.markdown("### 🍕 Информация")
    st.markdown(f"**Официант:** {st.session_state.waiter_name}")
    st.markdown("---")
    st.markdown("**📖 Инструкция:**")
    st.markdown("1️⃣ Выберите блюда из меню")
    st.markdown("2️⃣ Укажите столик")
    st.markdown("3️⃣ Нажмите «Отправить заказ»")
    st.markdown("---")
    
    # ===== СТАТИСТИКА ЗА СМЕНУ =====
    st.markdown("### 📊 Статистика за смену")
    
    history = st.session_state.order_history
    if history:
        total_orders = len(history)
        total_revenue = sum(o["total"] for o in history)
        
        col1, col2 = st.columns(2)
        with col1:
            st.metric("📋 Заказов", total_orders)
        with col2:
            st.metric("💰 Выручка", f"{total_revenue:,} ₸")
        
        avg_check = total_revenue // total_orders if total_orders > 0 else 0
        st.caption(f"📈 Средний чек: {avg_check:,} ₸")
        
        # Кнопка завершения смены
        if st.button("✅ Завершить смену", use_container_width=True):
            st.session_state.order_history = []
            st.session_state.cart = {}
            st.session_state.confirm_open = False
            st.rerun()
    else:
        st.info("⏳ Нет заказов за смену")


# =====================================================================
# ОСНОВНОЙ МАКЕТ
# =====================================================================
col_menu, col_cart = st.columns([2, 1])

# -----------------------------------------------------------------------
# ЛЕВАЯ КОЛОНКА — МЕНЮ
# -----------------------------------------------------------------------
with col_menu:
    st.markdown("### 🍽️ Меню")

    with st.spinner("Загрузка меню..."):
        menu_df = load_menu()

    categories = (
        menu_df["Категория"].unique().tolist()
        if "Категория" in menu_df.columns
        else ["Все"]
    )

    tabs = st.tabs(categories)

    for tab_idx, (tab, category) in enumerate(zip(tabs, categories)):
        with tab:
            items = (
                menu_df[menu_df["Категория"] == category]
                if "Категория" in menu_df.columns
                else menu_df
            )
            if items.empty:
                st.info("Нет блюд в этой категории")
                continue

            cols = st.columns(3)
            for item_idx, (_, row) in enumerate(items.iterrows()):
                dish  = row["Блюдо"]
                price = int(row.get("Цена продажи (₸)", 0))
                qty   = st.session_state.cart.get(dish, {}).get("quantity", 0)

                col = cols[item_idx % 3]
                with col:
                    st.markdown(f"**{dish}**")
                    st.caption(f"{price:,} ₸")

                    btn_add = f"add_t{tab_idx}_i{item_idx}"
                    btn_sub = f"sub_t{tab_idx}_i{item_idx}"

                    c1, c2, c3 = st.columns([1, 1, 1])
                    with c1:
                        if st.button("➕", key=btn_add):
                            cart = st.session_state.cart
                            if dish in cart:
                                cart[dish]["quantity"] += 1
                            else:
                                cart[dish] = {"name": dish, "price": price, "quantity": 1}
                            show_toast(f"✓ {dish}")
                            st.rerun()
                    with c2:
                        if st.button("➖", key=btn_sub):
                            cart = st.session_state.cart
                            if dish in cart:
                                if cart[dish]["quantity"] > 1:
                                    cart[dish]["quantity"] -= 1
                                else:
                                    del cart[dish]
                                show_toast(f"− {dish}")
                                st.rerun()
                    with c3:
                        if qty > 0:
                            st.markdown(f"<div style='padding-top:8px;font-weight:700;'>{qty}</div>",
                                        unsafe_allow_html=True)


# -----------------------------------------------------------------------
# ПРАВАЯ КОЛОНКА — КОРЗИНА
# -----------------------------------------------------------------------
with col_cart:
    cart_label = "🛒 Корзина"
    if cart_count:
        cart_label += f" ({cart_count})"
    st.markdown(f"### {cart_label}")

    table_number   = st.number_input("🍽️ Столик",    min_value=1, max_value=50, value=1)
    guests         = st.number_input("👥 Гостей",     min_value=1, max_value=20, value=2)
    payment_method = st.selectbox("💳 Оплата", ["Наличные", "Карта", "Kaspi", "Перевод"])
    comment        = st.text_area("📝 Примечание", placeholder="Без лука, острое...", height=80)

    st.markdown("---")

    if not st.session_state.cart:
        st.info("Корзина пуста — добавьте блюда из меню.")
    else:
        total = 0
        for dish_name, item in list(st.session_state.cart.items()):
            subtotal = item["price"] * item["quantity"]
            total += subtotal

            c_info, c_qty, c_del = st.columns([3, 1, 1])
            with c_info:
                st.markdown(f"**{item['name']}**  \n{item['price']:,} ₸")
            with c_qty:
                new_qty = st.number_input(
                    "",
                    min_value=0,
                    max_value=50,
                    value=item["quantity"],
                    key=f"qty_{dish_name}",
                    label_visibility="collapsed",
                )
                if new_qty != item["quantity"]:
                    if new_qty == 0:
                        del st.session_state.cart[dish_name]
                    else:
                        st.session_state.cart[dish_name]["quantity"] = new_qty
                    st.rerun()
            with c_del:
                if st.button("🗑️", key=f"del_{dish_name}"):
                    del st.session_state.cart[dish_name]
                    show_toast(f"Удалено: {dish_name}", error=True)
                    st.rerun()

            st.caption(f"= {subtotal:,} ₸")

        st.markdown("---")
        st.markdown(f"### 💰 {total:,} ₸")

        if st.button("🗑 Очистить всё", use_container_width=True):
            st.session_state.cart = {}
            st.session_state.confirm_open = False
            st.rerun()

        # --- Кнопка «Отправить заказ» / подтверждение ---
        if not st.session_state.confirm_open:
            if st.button("✅ Отправить заказ", use_container_width=True, type="primary"):
                st.session_state.confirm_open = True
                st.rerun()
        else:
            st.markdown('<div class="confirm-box">', unsafe_allow_html=True)
            st.markdown(
                f"**Подтвердите заказ:**  \n"
                f"Стол **{table_number}**, гостей **{guests}**  \n"
                f"Итого **{total:,} ₸** · {payment_method}"
            )
            c_yes, c_no = st.columns(2)
            with c_yes:
                if st.button("✅ Да, отправить", use_container_width=True, type="primary"):
                    order = build_order_data(
                        st.session_state.cart,
                        table_number, guests,
                        st.session_state.waiter_name,
                        payment_method, comment,
                    )
                    with st.spinner("Отправка..."):
                        tg_ok  = send_to_telegram(build_telegram_text(order))
                        gs_ok  = save_order_to_google(order)

                    if tg_ok or gs_ok:
                        st.session_state.order_history.append(order)
                        st.session_state.cart = {}
                        st.session_state.confirm_open = False
                        st.success(f"✅ Заказ #{order['id']} отправлен! Стол {table_number}")
                        st.balloons()
                        time.sleep(1)
                        st.rerun()
                    else:
                        st.error("❌ Ошибка отправки. Попробуйте ещё раз.")
                        st.session_state.confirm_open = False

            with c_no:
                if st.button("✖ Отмена", use_container_width=True):
                    st.session_state.confirm_open = False
                    st.rerun()
            st.markdown("</div>", unsafe_allow_html=True)


# =====================================================================
# ИСТОРИЯ ЗАКАЗОВ ЗА СМЕНУ
# =====================================================================
if st.session_state.order_history:
    st.markdown("---")
    with st.expander(f"📋 История заказов ({len(st.session_state.order_history)} заказов)"):
        shift_total = sum(o["total"] for o in st.session_state.order_history)
        st.markdown(f"**💰 Итого за смену: {shift_total:,} ₸**")
        st.markdown(f"**📋 Всего заказов: {len(st.session_state.order_history)}**")
        for o in reversed(st.session_state.order_history):
            st.markdown(
                f'**#{o["id"]}** · Стол {o["table"]} · {o["time"]}  \n'
                f'{o["dishes_text"]}  \n'
                f'💰 {o["total"]:,} ₸ · {o["payment"]}'
                f'{" · 📝 " + o["comment"] if o["comment"] else ""}'
                f'  \n---',
                unsafe_allow_html=True,
            )

st.markdown("---")
st.caption("☕ Система учёта кафе · Официант · © 2026")
