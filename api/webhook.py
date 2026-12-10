import os
from fastapi import FastAPI, Request, Response
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes
from telegram.constants import ParseMode

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
app = FastAPI()
tg_app = Application.builder().token(BOT_TOKEN).build()

CART = {}

PRODUCTS = {
    "p1": {"name": "🎮 شدّة Free Fire", "price": 500, "desc": "1000 جوهرة"},
    "p2": {"name": "💎 باقة الماس", "price": 1200, "desc": "5000 جوهرة"},
    "p3": {"name": "🔥 باس الموسم", "price": 800, "desc": "Elite Pass"},
    "p4": {"name": "🎁 صندوق عشوائي", "price": 300, "desc": "سكن نادر"},
}

def main_menu():
    kb = [
        [InlineKeyboardButton("🛍️ المتجر", callback_data="shop")],
        [InlineKeyboardButton("🛒 السلة", callback_data="cart"), InlineKeyboardButton("📦 طلباتي", callback_data="orders")],
        [InlineKeyboardButton("💳 الدفع", callback_data="pay"), InlineKeyboardButton("ℹ️ مساعدة", callback_data="help")],
    ]
    return InlineKeyboardMarkup(kb)

def shop_menu():
    kb = [[InlineKeyboardButton(f"{p['name']} — {p['price']} دج", callback_data=f"view_{pid}")] for pid, p in PRODUCTS.items()]
    kb.append([InlineKeyboardButton("🔙 رجوع", callback_data="home")])
    return InlineKeyboardMarkup(kb)

def product_menu(pid):
    p = PRODUCTS[pid]
    kb = [[InlineKeyboardButton("➕ زيد للسلة", callback_data=f"add_{pid}")], [InlineKeyboardButton("🔙 رجوع", callback_data="shop")]]
    return InlineKeyboardMarkup(kb), p

def cart_menu(uid):
    items = CART.get(uid, [])
    if not items:
        return "🛒 السلة فارغة.", InlineKeyboardMarkup([[InlineKeyboardButton("🔙 رجوع", callback_data="home")]])
    total = sum(PRODUCTS[i]["price"] for i in items)
    txt = "🛒 **السلة:**\n\n" + "\n".join(f"• {PRODUCTS[i]['name']} — {PRODUCTS[i]['price']} دج" for i in items) + f"\n\n**المجموع: {total} دج**"
    kb = [[InlineKeyboardButton("✅ تأكيد الطلب", callback_data="confirm")], [InlineKeyboardButton("🗑️ تفريغ السلة", callback_data="clear")], [InlineKeyboardButton("🔙 رجوع", callback_data="home")]]
    return txt, InlineKeyboardMarkup(kb)

async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("**🛍️ مرحبا في المتجر**\n\nاختار من الأزرار تحت:", reply_markup=main_menu(), parse_mode=ParseMode.MARKDOWN)

async def help_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("**ℹ️ مساعدة**\n\n/start — القائمة\n/shop — المتجر\n/cart — السلة\n/help — المساعدة", parse_mode=ParseMode.MARKDOWN)

async def on_button(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    data = q.data
    if data == "home":
        await q.edit_message_text("**🛍️ المتجر**\n\nاختار:", reply_markup=main_menu(), parse_mode=ParseMode.MARKDOWN)
    elif data == "shop":
        await q.edit_message_text("**🛍️ المنتجات:**", reply_markup=shop_menu(), parse_mode=ParseMode.MARKDOWN)
    elif data.startswith("view_"):
        kb, p = product_menu(data.split("_")[1])
        await q.edit_message_text(f"**{p['name']}**\n\n{p['desc']}\n\n💰 السعر: **{p['price']} دج**", reply_markup=kb, parse_mode=ParseMode.MARKDOWN)
    elif data.startswith("add_"):
        CART.setdefault(uid, []).append(data.split("_")[1])
        await q.answer("✅ زدت للسلة", show_alert=False)
    elif data == "cart":
        txt, kb = cart_menu(uid)
        await q.edit_message_text(txt, reply_markup=kb, parse_mode=ParseMode.MARKDOWN)
    elif data == "clear":
        CART[uid] = []
        await q.edit_message_text("🗑️ تفريغت السلة.", reply_markup=main_menu())
    elif data == "confirm":
        items = CART.get(uid, [])
        if not items:
            await q.answer("السلة فارغة", show_alert=True)
            return
        total = sum(PRODUCTS[i]["price"] for i in items)
        CART[uid] = []
        await q.edit_message_text(f"✅ **تأكيد الطلب**\n\n📦 عدد المنتجات: {len(items)}\n💰 المجموع: {total} دج\n\n📞 غادي نتواصلو معاك للدفع.", reply_markup=main_menu(), parse_mode=ParseMode.MARKDOWN)
    elif data == "pay":
        await q.edit_message_text("**💳 الدفع**\n\n• CCP: 0000000000\n• Baridimob: 0000000000\n\nبعد الدفع، ابعث صورة الوصل.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 رجوع", callback_data="home")]]), parse_mode=ParseMode.MARKDOWN)
    elif data == "orders":
        await q.edit_message_text("📦 **طلباتك:**\n\nماكانش طلبات بعد.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 رجوع", callback_data="home")]]), parse_mode=ParseMode.MARKDOWN)
    elif data == "help":
        await q.edit_message_text("**ℹ️ مساعدة**\n\n• اختار منتج من المتجر\n• زيدو للسلة\n• أكد الطلب\n• ادفع وابعت الوصل", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 رجوع", callback_data="home")]]), parse_mode=ParseMode.MARKDOWN)

tg_app.add_handler(CommandHandler("start", start))
tg_app.add_handler(CommandHandler("help", help_cmd))
tg_app.add_handler(CallbackQueryHandler(on_button))

@app.post("/webhook")
async def webhook(request: Request):
    data = await request.json()
    update = Update.de_json(data, tg_app.bot)
    await tg_app.initialize()
    await tg_app.process_update(update)
    return Response(status_code=200)

@app.get("/")
async def root():
    return {"status": "ok", "bot": "shop-bot"}
