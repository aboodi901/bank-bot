import discord
from discord.ext import commands
import json, os, random, datetime

# ============================================================
#  BLACK CITY - البوت الكامل 24 ساعة
#  عبي الخانات اللي تحت بس - لا تعدل شي ثاني
# ============================================================
# 1) توكن البوت - من موقع Discord Developer Portal > Bot > Reset Token
TOKEN = os.getenv("DISCORD_TOKEN")

# 2) ايدي السيرفر - كليك يمين على اسم السيرفر > نسخ المعرف
GUILD_ID = 1534388625440243713

# 3) رتبة شخصية 3 لحالها - كليك يمين على الرتبة > نسخ المعرف
VIP_ROLE_3_ID = 1577394872665772062

# 4) رتبة شخصية 4 لحالها - كليك يمين على الرتبة > نسخ المعرف
VIP_ROLE_4_ID = 1577394959328346213

# 5) رتبة تحكم بنك المدينة - اللي يشوف قائمة بنك المدينة
BANK_ADMIN_ROLE_ID = 1535471333780103252

# 6) روم بنك المدينة الخاص - كليك يمين على الروم > نسخ المعرف
CITY_BANK_CHANNEL_ID = 1535297338694701158

# 7) روم الهويات - اختياري: اذا حطيت ايديه، /setup بيرسل قائمة الهويات هناك تلقائي
# كليك يمين على روم الهويات > نسخ المعرف - اذا ما تبيه اتركه 0
IDENTITY_CHANNEL_ID = 0

# 8) روم البنك - اختياري: اذا حطيت ايديه، /setup بيرسل قائمة البنك هناك تلقائي
# كليك يمين على روم البنك > نسخ المعرف - اذا ما تبيه اتركه 0
BANK_CHANNEL_ID = 0

# ---------- حفظ رومات الهويات والبنك - عشان ما يضيعون بعد اعادة التشغيل ----------
import json as _json
CONFIG_FILE = "config.json"
def load_config():
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f: return _json.load(f)
    except Exception: return {}
def save_config(c):
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f: _json.dump(c, f, ensure_ascii=False, indent=2)
    except Exception: pass
_cfg = load_config()
if _cfg.get("identity_channel"): IDENTITY_CHANNEL_ID = int(_cfg["identity_channel"])
if _cfg.get("bank_channel"): BANK_CHANNEL_ID = int(_cfg["bank_channel"])
def set_room(kind, channel_id):
    global IDENTITY_CHANNEL_ID, BANK_CHANNEL_ID
    _c = load_config()
    if kind == "identity": IDENTITY_CHANNEL_ID = channel_id; _c["identity_channel"] = channel_id
    else: BANK_CHANNEL_ID = channel_id; _c["bank_channel"] = channel_id
    save_config(_c)
# ============================================================
#  خلاص - تحت هذا الخط لا تعدل شي
# ============================================================

intents = discord.Intents.default()
intents.members = True
intents.voice_states = True
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)
DATA_FILE = "data.json"

def load_data():
    if not os.path.exists(DATA_FILE):
        return {"identities": {}, "banks": {}, "loans": [], "active": {}}
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f: return json.load(f)
    except: return {"identities": {}, "banks": {}, "loans": [], "active": {}}

def save_data(d):
    with open(DATA_FILE, "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False, indent=2)

def new_iban(): return "SA" + "".join(str(random.randint(0, 9)) for _ in range(20))
def has_role(m, rid): return bool(rid) and any(r.id == rid for r in getattr(m, "roles", []))
def money(n): return f"{n:,} $"

# ---------- حماية من الارسال مرتين ----------
# لو ضغطت /setup مرتين بسرعة، او البوت شغال مرتين، الثاني ينرفض
import time as _time
_last_setup = {}
def _is_double(key):
    now = _time.time()
    last = _last_setup.get(key, 0)
    if now - last < 10:  # اقل من 10 ثواني = تكرار، لا ترسل
        return True
    _last_setup[key] = now
    return False


# ---------- حماية من خطأ 10062 Unknown interaction ----------
# السبب: ديسكورد يقفل التفاعل بعد 3 ثواني، أو الزر من رسالة قديمة قبل اعادة تشغيل البوت
# الحل: كل رد يمر من هنا - لو التفاعل منتهي ما يطيح البوت ولا يطلع خطأ احمر
async def safe_reply(interaction, *args, **kwargs):
    # لو التفاعل انتهى، لا ترسل شي ابدا - لا رسالة ولا خاص (عشان ما يصير سبام)
    try:
        if interaction.response.is_done():
            await interaction.followup.send(*args, **kwargs)
        else:
            await interaction.response.send_message(*args, **kwargs)
    except discord.errors.NotFound:
        pass
    except Exception:
        pass

async def safe_modal(interaction, modal):
    try:
        if interaction.response.is_done():
            pass
        else:
            await interaction.response.send_modal(modal)
    except discord.errors.NotFound:
        pass
    except Exception:
        pass

async def safe_defer(interaction, ephemeral=True):
    try:
        if not interaction.response.is_done():
            await interaction.response.defer(ephemeral=ephemeral)
    except Exception:
        pass



# ---------- حماية من التكرار: نفس الضغطة ما تنحسب مرتين ----------
_seen_interactions = set()
def _already_seen(interaction):
    iid = interaction.id
    if iid in _seen_interactions:
        return True
    _seen_interactions.add(iid)
    if len(_seen_interactions) > 500:
        _seen_interactions.clear()
    return False

# ---------- قائمة الهويات ----------
class IdentityMenuView(discord.ui.View):
    def __init__(self): super().__init__(timeout=None)
    @discord.ui.button(label="عرض هويتي", style=discord.ButtonStyle.primary, custom_id="show_identity")
    async def show(self, interaction, button):
        d = load_data(); slot = d["active"].get(str(interaction.user.id))
        if slot is None:
            await safe_reply(interaction, "❌ ما عندك شخصية مختارة. اضغط **انشاء هوية** اول.", ephemeral=True); return
        chars = d["identities"].get(str(interaction.user.id), [])
        ch = next((c for c in chars if c["slot"] == slot), None)
        if not ch: await safe_reply(interaction, "❌ ما لقيت هويتك.", ephemeral=True); return
        bank = d["banks"].get(f"{interaction.user.id}_{slot}")
        bank_txt = f"🏦 البنك: {money(bank['balance'])} | IBAN: `{bank['iban']}`" if bank else "🏦 ما عندك حساب بنكي لهذي الشخصية"
        emb = discord.Embed(title=f"🪪 هوية {ch['name']}", color=0x111111)
        emb.add_field(name="الاسم", value=ch["name"], inline=True)
        emb.add_field(name="العمر", value=str(ch["age"]), inline=True)
        emb.add_field(name="مكان الولادة", value=ch.get("birth", "غير محدد"), inline=True)
        emb.add_field(name="رقم الهوية", value=ch.get("id_number", "غير محدد"), inline=True)
        emb.add_field(name="الشخصية", value=f"شخصية {slot}", inline=True)
        emb.add_field(name="الكاش", value=money(ch.get("cash", 0)), inline=True)
        emb.add_field(name="البنك", value=bank_txt, inline=False)
        emb.set_footer(text="BLACK CITY")
        await safe_reply(interaction, embed=emb, ephemeral=True)
    @discord.ui.button(label="انشاء هوية", style=discord.ButtonStyle.success, custom_id="create_identity")
    async def create(self, interaction, button):
        await safe_reply(interaction, "اختر الشخصية اللي تبي تنشئها:", view=CharacterSelectView(mode="create"), ephemeral=True)
    @discord.ui.button(label="اعادة الاختيار", style=discord.ButtonStyle.secondary, custom_id="reselect_identity")
    async def reselect(self, interaction, button):
        await safe_reply(interaction, "اختر الشخصية اللي تبي تلعب فيها:", view=CharacterSelectView(mode="select"), ephemeral=True)

class CharacterSelectView(discord.ui.View):
    # إصلاح الضغط مرتين: ازرار الانشاء لها ايدي مختلف تماما عن ازرار الاختيار
    # + ذكي: لو الشخصية مو موجودة يفتح نموذج الانشاء مباشرة مهما كان الزر اللي ضغطته
    def __init__(self, mode="select"): super().__init__(timeout=None); self.mode = mode
    @discord.ui.button(label="شخصية 1", style=discord.ButtonStyle.primary, custom_id="char_create_1" if False else "char_1")
    async def c1(self, interaction, button): await self._h(interaction, 1)
    @discord.ui.button(label="شخصية 2", style=discord.ButtonStyle.primary, custom_id="char_2")
    async def c2(self, interaction, button): await self._h(interaction, 2)
    @discord.ui.button(label="شخصية 3 🔒", style=discord.ButtonStyle.secondary, custom_id="char_3")
    async def c3(self, interaction, button): await self._h(interaction, 3)
    @discord.ui.button(label="شخصية 4 🔒", style=discord.ButtonStyle.secondary, custom_id="char_4")
    async def c4(self, interaction, button): await self._h(interaction, 4)
    async def _h(self, interaction, slot):
        if _already_seen(interaction): return
        if slot == 3 and not has_role(interaction.user, VIP_ROLE_3_ID):
            await safe_reply(interaction, "🔒 **شخصية 3 مقفلة**\nتحتاج رتبة شخصية 3 عشان تفتحها.", ephemeral=True); return
        if slot == 4 and not has_role(interaction.user, VIP_ROLE_4_ID):
            await safe_reply(interaction, "🔒 **شخصية 4 مقفلة**\nتحتاج رتبة شخصية 4 عشان تفتحها.", ephemeral=True); return
        d = load_data(); chars = d["identities"].get(str(interaction.user.id), [])
        exists = next((c for c in chars if c["slot"] == slot), None)
        if not exists:
            # الحل: مهما ضغطت (انشاء او اختيار) لو مو موجودة يفتح النموذج على طول - ما عاد يقول "انشئها اول"
            await safe_modal(interaction, CreateIdentityModal(slot)); return
        # موجودة: فعلها على طول سواء ضغطت انشاء او اختيار
        d["active"][str(interaction.user.id)] = slot; save_data(d)
        await safe_reply(interaction, f"✅ صرت تلعب الحين بـ **شخصية {slot} - {exists['name']}**\nكل فلوسك وبنكك الحين حق هذي الشخصية.", ephemeral=True)

class CreateIdentityModal(discord.ui.Modal, title="انشاء هوية جديدة"):
    def __init__(self, slot):
        super().__init__(); self.slot = slot
        self.name_input = discord.ui.TextInput(label="الاسم (اسمين فقط)", placeholder="مثال: فلان الفلاني", required=True, max_length=30)
        self.age_input = discord.ui.TextInput(label="العمر (رقمين فقط)", placeholder="مثال: 25", required=True, max_length=2)
        self.birth_input = discord.ui.TextInput(label="المدينة / الدولة", placeholder="المدينة / الدولة", required=True, max_length=30)
        self.id_input = discord.ui.TextInput(label="رقم الهوية (4 ارقام فقط)", placeholder="مثال: 2231", required=True, max_length=4)
        self.add_item(self.name_input); self.add_item(self.age_input); self.add_item(self.birth_input); self.add_item(self.id_input)
    async def on_submit(self, interaction):
        # تحقق: الاسم اسمين فقط
        _name = self.name_input.value.strip()
        if len(_name.split()) != 2:
            await safe_reply(interaction, "❌ **الاسم لازم يكون اسمين فقط**\nمثال: `فلان الفلاني`\nارجع عبي النموذج من جديد.", ephemeral=True); return
        # تحقق: العمر رقمين فقط
        _age = self.age_input.value.strip()
        if not _age.isdigit() or len(_age) != 2:
            await safe_reply(interaction, "❌ **العمر لازم يكون رقمين فقط**\nمثال: `25`", ephemeral=True); return
        # تحقق: رقم الهوية 4 ارقام فقط
        _idn = self.id_input.value.strip()
        if not _idn.isdigit() or len(_idn) != 4:
            await safe_reply(interaction, "❌ **رقم الهوية لازم يكون 4 ارقام فقط**\nمثال: `2231`", ephemeral=True); return
        d = load_data(); uid = str(interaction.user.id)
        chars = d["identities"].get(uid, []); chars = [c for c in chars if c["slot"] != self.slot]
        chars.append({"slot": self.slot, "name": self.name_input.value.strip(), "age": self.age_input.value.strip(), "birth": self.birth_input.value.strip(), "id_number": self.id_input.value.strip(), "job": "مواطن", "cash": 1000, "created": datetime.datetime.now().strftime("%Y-%m-%d %H:%M")})
        d["identities"][uid] = chars; d["active"][uid] = self.slot; save_data(d)
        await safe_reply(interaction, f"✅ تم انشاء **شخصية {self.slot} - {self.name_input.value}**\n💵 جاك 1,000 $ كاش بداية\nالحين صرت تلعب فيها. روح انشئ حساب بنكي لها من قائمة البنك.", ephemeral=True)

# ---------- قائمة البنك - مربوط بالهوية ----------
class BankMenuView(discord.ui.View):
    def __init__(self): super().__init__(timeout=None)
    @discord.ui.button(label="انشاء حساب بنكي", style=discord.ButtonStyle.success, custom_id="bank_create")
    async def bank_create(self, interaction, button):
        await safe_reply(interaction, "اختر الشخصية اللي تبي تربط فيها الحساب البنكي:\nكل شخصية لها حساب وفلوس لحالها.", view=BankCreateSelectView(), ephemeral=True)
    @discord.ui.button(label="عرض حسابي", style=discord.ButtonStyle.primary, custom_id="bank_show")
    async def bank_show(self, interaction, button):
        d = load_data(); slot = d["active"].get(str(interaction.user.id))
        if slot is None: await safe_reply(interaction, "❌ اختر شخصية اول من قائمة الهويات.", ephemeral=True); return
        bank = d["banks"].get(f"{interaction.user.id}_{slot}")
        if not bank: await safe_reply(interaction, "❌ هذي الشخصية ما عندها حساب بنكي.", ephemeral=True); return
        chars = d["identities"].get(str(interaction.user.id), []); ch = next((c for c in chars if c["slot"] == slot), None)
        emb = discord.Embed(title=f"🏦 حساب {ch['name'] if ch else ''} - شخصية {slot}", color=0x111111)
        emb.add_field(name="الرصيد", value=money(bank["balance"]), inline=True)
        emb.add_field(name="IBAN", value=f"`{bank['iban']}`", inline=True)
        emb.add_field(name="الكاش", value=money(ch.get("cash", 0) if ch else 0), inline=True)
        await safe_reply(interaction, embed=emb, ephemeral=True)
    @discord.ui.button(label="تحويل", style=discord.ButtonStyle.primary, custom_id="bank_transfer")
    async def bank_transfer(self, interaction, button): await safe_modal(interaction, TransferModal())
    @discord.ui.button(label="ايداع / سحب", style=discord.ButtonStyle.secondary, custom_id="bank_deposit")
    async def bank_deposit(self, interaction, button): await safe_reply(interaction, "اختر:", view=DepositWithdrawView(), ephemeral=True)
    @discord.ui.button(label="اعادة الاختيار", style=discord.ButtonStyle.secondary, custom_id="bank_reselect")
    async def bank_reselect(self, interaction, button):
        await safe_reply(interaction, "اختر الشخصية اللي تبي تبدل عليها - بتشوف فلوسها لحالها:", view=CharacterSelectView(mode="select"), ephemeral=True)

class BankCreateSelectView(discord.ui.View):
    def __init__(self): super().__init__(timeout=None)
    @discord.ui.button(label="شخصية 1", style=discord.ButtonStyle.primary, custom_id="bchar_1")
    async def b1(self, interaction, button): await self._h(interaction, 1)
    @discord.ui.button(label="شخصية 2", style=discord.ButtonStyle.primary, custom_id="bchar_2")
    async def b2(self, interaction, button): await self._h(interaction, 2)
    @discord.ui.button(label="شخصية 3 🔒", style=discord.ButtonStyle.secondary, custom_id="bchar_3")
    async def b3(self, interaction, button): await self._h(interaction, 3)
    @discord.ui.button(label="شخصية 4 🔒", style=discord.ButtonStyle.secondary, custom_id="bchar_4")
    async def b4(self, interaction, button): await self._h(interaction, 4)
    async def _h(self, interaction, slot):
        if _already_seen(interaction): return
        if slot == 3 and not has_role(interaction.user, VIP_ROLE_3_ID):
            await safe_reply(interaction, "🔒 شخصية 3 مقفلة - تحتاج رتبة شخصية 3.", ephemeral=True); return
        if slot == 4 and not has_role(interaction.user, VIP_ROLE_4_ID):
            await safe_reply(interaction, "🔒 شخصية 4 مقفلة - تحتاج رتبة شخصية 4.", ephemeral=True); return
        d = load_data(); chars = d["identities"].get(str(interaction.user.id), [])
        ch = next((c for c in chars if c["slot"] == slot), None)
        if not ch: await safe_reply(interaction, f"❌ ما عندك شخصية {slot}. انشئها اول.", ephemeral=True); return
        key = f"{interaction.user.id}_{slot}"
        if key in d["banks"]: await safe_reply(interaction, f"❌ شخصية {slot} - {ch['name']} عندها حساب.\nIBAN: `{d['banks'][key]['iban']}`", ephemeral=True); return
        iban = new_iban(); d["banks"][key] = {"iban": iban, "balance": 0, "owner_name": ch["name"], "slot": slot}; d["active"][str(interaction.user.id)] = slot; save_data(d)
        await safe_reply(interaction, f"✅ تم انشاء حساب بنكي لـ **{ch['name']} - شخصية {slot}**\n🏦 IBAN: `{iban}`\n💰 الرصيد: 0 $\nصرت الحين تلعب بهذي الشخصية وفلوسك حقتها.", ephemeral=True)

class DepositWithdrawView(discord.ui.View):
    def __init__(self): super().__init__(timeout=None)
    @discord.ui.button(label="ايداع (كاش -> بنك)", style=discord.ButtonStyle.success)
    async def dep(self, interaction, button): await safe_modal(interaction, DepositModal())
    @discord.ui.button(label="سحب (بنك -> كاش)", style=discord.ButtonStyle.danger)
    async def wd(self, interaction, button): await safe_modal(interaction, WithdrawModal())

class DepositModal(discord.ui.Modal, title="ايداع"):
    def __init__(self): super().__init__(); self.amount = discord.ui.TextInput(label="المبلغ", placeholder="مثال: 500", required=True); self.add_item(self.amount)
    async def on_submit(self, interaction):
        try: amt = int(self.amount.value)
        except: await safe_reply(interaction, "❌ اكتب رقم صحيح.", ephemeral=True); return
        d = load_data(); uid = str(interaction.user.id); slot = d["active"].get(uid)
        if slot is None: await safe_reply(interaction, "❌ اختر شخصية اول.", ephemeral=True); return
        chars = d["identities"].get(uid, []); ch = next((c for c in chars if c["slot"] == slot), None)
        bank = d["banks"].get(f"{uid}_{slot}")
        if not bank: await safe_reply(interaction, "❌ ما عندك حساب بنكي.", ephemeral=True); return
        if ch.get("cash", 0) < amt: await safe_reply(interaction, "❌ ما معك كاش كافي.", ephemeral=True); return
        ch["cash"] -= amt; bank["balance"] += amt; save_data(d)
        await safe_reply(interaction, f"✅ اودعت {money(amt)} في حساب **{ch['name']}**\n🏦 البنك: {money(bank['balance'])} | 💵 الكاش: {money(ch['cash'])}", ephemeral=True)

class WithdrawModal(discord.ui.Modal, title="سحب"):
    def __init__(self): super().__init__(); self.amount = discord.ui.TextInput(label="المبلغ", placeholder="مثال: 500", required=True); self.add_item(self.amount)
    async def on_submit(self, interaction):
        try: amt = int(self.amount.value)
        except: await safe_reply(interaction, "❌ اكتب رقم صحيح.", ephemeral=True); return
        d = load_data(); uid = str(interaction.user.id); slot = d["active"].get(uid)
        if slot is None: await safe_reply(interaction, "❌ اختر شخصية اول.", ephemeral=True); return
        chars = d["identities"].get(uid, []); ch = next((c for c in chars if c["slot"] == slot), None)
        bank = d["banks"].get(f"{uid}_{slot}")
        if not bank: await safe_reply(interaction, "❌ ما عندك حساب بنكي.", ephemeral=True); return
        if bank["balance"] < amt: await safe_reply(interaction, "❌ رصيدك ما يكفي.", ephemeral=True); return
        bank["balance"] -= amt; ch["cash"] += amt; save_data(d)
        await safe_reply(interaction, f"✅ سحبت {money(amt)} من حساب **{ch['name']}**\n🏦 البنك: {money(bank['balance'])} | 💵 الكاش: {money(ch['cash'])}", ephemeral=True)

class TransferModal(discord.ui.Modal, title="تحويل بنكي"):
    def __init__(self):
        super().__init__(); self.iban = discord.ui.TextInput(label="IBAN المستلم", placeholder="SA...", required=True); self.amount = discord.ui.TextInput(label="المبلغ", placeholder="مثال: 500", required=True); self.add_item(self.iban); self.add_item(self.amount)
    async def on_submit(self, interaction):
        try: amt = int(self.amount.value)
        except: await safe_reply(interaction, "❌ اكتب رقم صحيح.", ephemeral=True); return
        d = load_data(); uid = str(interaction.user.id); slot = d["active"].get(uid)
        if slot is None: await safe_reply(interaction, "❌ اختر شخصية اول.", ephemeral=True); return
        sender = d["banks"].get(f"{uid}_{slot}")
        if not sender: await safe_reply(interaction, "❌ ما عندك حساب بنكي.", ephemeral=True); return
        if sender.get("suspended"): await safe_reply(interaction, "🔴 خدماتك موقفة.", ephemeral=True); return
        if sender["balance"] < amt: await safe_reply(interaction, "❌ رصيدك ما يكفي.", ephemeral=True); return
        target_key = None; target = None
        for k, b in d["banks"].items():
            if b["iban"] == self.iban.value.strip(): target_key = k; target = b; break
        if not target: await safe_reply(interaction, "❌ ما لقيت حساب بهذا الـ IBAN.", ephemeral=True); return
        if target_key == f"{uid}_{slot}": await safe_reply(interaction, "❌ ما تقدر تحول لنفسك.", ephemeral=True); return
        sender["balance"] -= amt; target["balance"] += amt; save_data(d)
        await safe_reply(interaction, f"✅ حولت {money(amt)} الى `{target['iban']}`\n🏦 رصيدك الحين: {money(sender['balance'])}", ephemeral=True)
        try:
            u = await bot.fetch_user(int(target_key.split("_")[0])); await u.send(f"💸 وصلك تحويل {money(amt)} من {sender['owner_name']} - شخصية {slot}")
        except: pass

# ---------- قائمة تحكم بنك المدينة ----------
class CityBankView(discord.ui.View):
    def __init__(self): super().__init__(timeout=None)
    @discord.ui.button(label="كشف حساب", style=discord.ButtonStyle.primary, custom_id="city_statement")
    async def statement(self, interaction, button): await safe_modal(interaction, CityStatementModal())
    @discord.ui.button(label="اضافة أموال", style=discord.ButtonStyle.success, custom_id="city_add")
    async def add(self, interaction, button): await safe_modal(interaction, CityAddMoneyModal())
    @discord.ui.button(label="إزالة أموال", style=discord.ButtonStyle.danger, custom_id="city_remove")
    async def remove(self, interaction, button): await safe_modal(interaction, CityRemoveMoneyModal())
    @discord.ui.button(label="توزيع راتب", style=discord.ButtonStyle.primary, custom_id="city_salary")
    async def salary(self, interaction, button): await safe_modal(interaction, CitySalaryModal())
    @discord.ui.button(label="اعطاء قرض", style=discord.ButtonStyle.primary, custom_id="city_loan")
    async def loan(self, interaction, button): await safe_modal(interaction, CityLoanModal())
    @discord.ui.button(label="القروض", style=discord.ButtonStyle.secondary, custom_id="city_loans")
    async def loans(self, interaction, button):
        d = load_data()
        if not d["loans"]: await safe_reply(interaction, "ما فيه قروض.", ephemeral=True); return
        txt = "\n".join([f"• {l['to_name']} - {money(l['amount'])} - من {l['by']}" for l in d["loans"]])
        await safe_reply(interaction, f"📋 **القروض:**\n{txt}", ephemeral=True)
    @discord.ui.button(label="ايقاف خدمات", style=discord.ButtonStyle.danger, custom_id="city_stop")
    async def stop(self, interaction, button): await safe_modal(interaction, CitySuspendModal(stop=True))
    @discord.ui.button(label="فتح خدمات", style=discord.ButtonStyle.success, custom_id="city_open")
    async def open_s(self, interaction, button): await safe_modal(interaction, CitySuspendModal(stop=False))
    @discord.ui.button(label="تصفير البنوك والكاش", style=discord.ButtonStyle.danger, custom_id="city_reset")
    async def reset(self, interaction, button): await safe_modal(interaction, CityResetModal())
    @discord.ui.button(label="اعادة الاختيار", style=discord.ButtonStyle.secondary, custom_id="city_reselect")
    async def reselect(self, interaction, button): await safe_reply(interaction, "رجعت للقائمة الرئيسية لبنك المدينة:", view=CityBankView(), ephemeral=True)

class CityStatementModal(discord.ui.Modal, title="كشف حساب"):
    def __init__(self): super().__init__(); self.iban = discord.ui.TextInput(label="IBAN الحساب", placeholder="SA...", required=True); self.add_item(self.iban)
    async def on_submit(self, interaction):
        d = load_data()
        for b in d["banks"].values():
            if b["iban"] == self.iban.value.strip():
                await safe_reply(interaction, f"📄 **كشف حساب**\nالاسم: {b['owner_name']} - شخصية {b['slot']}\nIBAN: `{b['iban']}`\nالرصيد: {money(b['balance'])}", ephemeral=True); return
        await safe_reply(interaction, "❌ ما لقيت حساب.", ephemeral=True)

class CityAddMoneyModal(discord.ui.Modal, title="اضافة أموال"):
    def __init__(self): super().__init__(); self.iban = discord.ui.TextInput(label="IBAN", placeholder="SA...", required=True); self.amount = discord.ui.TextInput(label="المبلغ", placeholder="مثال: 1000", required=True); self.add_item(self.iban); self.add_item(self.amount)
    async def on_submit(self, interaction):
        try: amt = int(self.amount.value)
        except: await safe_reply(interaction, "❌ اكتب رقم.", ephemeral=True); return
        d = load_data()
        for b in d["banks"].values():
            if b["iban"] == self.iban.value.strip(): b["balance"] += amt; save_data(d); await safe_reply(interaction, f"✅ اضفت {money(amt)} لـ {b['owner_name']}\nالرصيد: {money(b['balance'])}", ephemeral=True); return
        await safe_reply(interaction, "❌ ما لقيت حساب.", ephemeral=True)

class CityRemoveMoneyModal(discord.ui.Modal, title="إزالة أموال"):
    def __init__(self): super().__init__(); self.iban = discord.ui.TextInput(label="IBAN", placeholder="SA...", required=True); self.amount = discord.ui.TextInput(label="المبلغ", placeholder="مثال: 1000", required=True); self.add_item(self.iban); self.add_item(self.amount)
    async def on_submit(self, interaction):
        try: amt = int(self.amount.value)
        except: await safe_reply(interaction, "❌ اكتب رقم.", ephemeral=True); return
        d = load_data()
        for b in d["banks"].values():
            if b["iban"] == self.iban.value.strip(): b["balance"] = max(0, b["balance"] - amt); save_data(d); await safe_reply(interaction, f"✅ شلت {money(amt)} من {b['owner_name']}\nالرصيد: {money(b['balance'])}", ephemeral=True); return
        await safe_reply(interaction, "❌ ما لقيت حساب.", ephemeral=True)

class CitySalaryModal(discord.ui.Modal, title="توزيع راتب"):
    def __init__(self): super().__init__(); self.amount = discord.ui.TextInput(label="راتب كل شخصية", placeholder="مثال: 500", required=True); self.add_item(self.amount)
    async def on_submit(self, interaction):
        try: amt = int(self.amount.value)
        except: await safe_reply(interaction, "❌ اكتب رقم.", ephemeral=True); return
        d = load_data(); count = 0
        for b in d["banks"].values(): b["balance"] += amt; count += 1
        save_data(d); await safe_reply(interaction, f"✅ وزعت راتب {money(amt)} على {count} حساب.", ephemeral=True)

class CityLoanModal(discord.ui.Modal, title="اعطاء قرض"):
    def __init__(self): super().__init__(); self.iban = discord.ui.TextInput(label="IBAN", placeholder="SA...", required=True); self.amount = discord.ui.TextInput(label="مبلغ القرض", placeholder="مثال: 5000", required=True); self.add_item(self.iban); self.add_item(self.amount)
    async def on_submit(self, interaction):
        try: amt = int(self.amount.value)
        except: await safe_reply(interaction, "❌ اكتب رقم.", ephemeral=True); return
        d = load_data()
        for b in d["banks"].values():
            if b["iban"] == self.iban.value.strip():
                b["balance"] += amt; d["loans"].append({"to_name": b["owner_name"], "iban": b["iban"], "amount": amt, "by": interaction.user.name, "time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M")}); save_data(d)
                await safe_reply(interaction, f"✅ اعطيت قرض {money(amt)} لـ {b['owner_name']}", ephemeral=True); return
        await safe_reply(interaction, "❌ ما لقيت حساب.", ephemeral=True)

class CitySuspendModal(discord.ui.Modal, title="ايقاف / فتح خدمات"):
    def __init__(self, stop=True):
        super().__init__(title="ايقاف خدمات" if stop else "فتح خدمات"); self.stop = stop; self.iban = discord.ui.TextInput(label="IBAN", placeholder="SA...", required=True); self.add_item(self.iban)
    async def on_submit(self, interaction):
        d = load_data()
        for b in d["banks"].values():
            if b["iban"] == self.iban.value.strip(): b["suspended"] = self.stop; save_data(d); await safe_reply(interaction, f"{'🔴 تم ايقاف خدمات' if self.stop else '🟢 تم فتح خدمات'} {b['owner_name']}", ephemeral=True); return
        await safe_reply(interaction, "❌ ما لقيت حساب.", ephemeral=True)

class CityResetModal(discord.ui.Modal, title="تصفير البنوك والكاش"):
    def __init__(self): super().__init__(); self.confirm = discord.ui.TextInput(label="اكتب تصفير للتأكيد", placeholder="تصفير", required=True); self.add_item(self.confirm)
    async def on_submit(self, interaction):
        if self.confirm.value.strip() != "تصفير": await safe_reply(interaction, "❌ اكتب تصفير بالضبط.", ephemeral=True); return
        d = load_data()
        for b in d["banks"].values(): b["balance"] = 0
        for chars in d["identities"].values():
            for c in chars: c["cash"] = 0
        d["loans"] = []; save_data(d); await safe_reply(interaction, "✅ تم تصفير كل البنوك والكاش والقروض.", ephemeral=True)

@bot.event
async def on_ready():
    print(f"✅ البوت شغال: {bot.user}")
    # سجل كل القوائم الدائمة - عشان الازرار القديمة تشتغل حتى بعد اعادة التشغيل
    # فقط القوائم الدائمة اللي تنرسل بـ /سيتاب و /تكت تتسجل هنا
    # CharacterSelectView و BankCreateSelectView و DepositWithdrawView قوائم مؤقتة (تطلع مع كل رسالة) - لو سجلناها هنا تتكرر كل ضغطة مرتين
    bot.add_view(IdentityMenuView()); bot.add_view(BankMenuView()); bot.add_view(CityBankView()); bot.add_view(TicketPanelView())
    bot.add_view(TicketControlView("0"))  # لتسجيل ازرار استلام/قفل التكتات القديمة بعد اعادة التشغيل
    try:
        # مزامنة لسيرفرك مباشرة = تطلع الأوامر فورا (العالمية تاخذ ساعة)
        synced = await bot.tree.sync(guild=discord.Object(id=GUILD_ID))
        print(f"✅ تمت مزامنة {len(synced)} امر سلاش لسيرفرك")
        # ونظف الأوامر العالمية القديمة عشان ما تتكرر
        try:
            await bot.tree.sync()
        except Exception:
            pass
    except Exception as e:
        print(f"⚠️ sync failed: {e}")

@bot.tree.error
async def on_tree_error(interaction, error):
    # لا تخلي اي خطأ يطيح البوت - رد للمستخدم برسالة واضحة
    try:
        await safe_reply(interaction, "❌ صار خطأ، حاول مرة ثانية. اذا تكرر، سوي /setup من جديد عشان تتجدد القوائم.", ephemeral=True)
    except Exception:
        pass
    print(f"Tree error: {error}")
    try:
        await bot.tree.sync(guild=discord.Object(id=GUILD_ID)); print("✅ تم مزامنة أوامر السلاش")
    except Exception as e: print(f"Slash sync error: {e}")

@bot.command(name="سيتاب")
@commands.has_permissions(administrator=True)
async def setup_cmd(ctx):
    if _is_double(f"setup_prefix_{ctx.channel.id}"): return
    emb1 = discord.Embed(title="🪪 نظام الهويات - BLACK CITY", description="**عرض هويتي** - تشوف هويتك الحالية\n**انشاء هوية** - تنشئ شخصية جديدة\n**اعادة الاختيار** - تبدل بين شخصياتك", color=0x111111)
    await ctx.send(embed=emb1, view=IdentityMenuView())
    emb2 = discord.Embed(title="🏦 نظام البنك - BLACK CITY", description="البنك مربوط بالهوية!\nكل شخصية لها حساب وفلوس لحالها.\n\n**انشاء حساب بنكي** - اختر اي شخصية تربط فيها الحساب\n**عرض حسابي** - رصيد الشخصية اللي تلعب فيها الحين\n**تحويل** - حول بالـ IBAN\n**ايداع / سحب** - بين الكاش والبنك", color=0x111111)
    await ctx.send(embed=emb2, view=BankMenuView())
    await ctx.send("✅ تم انشاء قوائم الهويات والبنك. قائمة بنك المدينة تنرسل في رومها الخاص بـ `!بنك_المدينة`")

@bot.command(name="بنك_المدينة")
async def city_bank_cmd(ctx):
    if CITY_BANK_CHANNEL_ID and ctx.channel.id != CITY_BANK_CHANNEL_ID:
        try: await ctx.message.delete()
        except: pass
        await ctx.send("❌ قائمة بنك المدينة بس في رومها الخاص.", delete_after=5); return
    if not has_role(ctx.author, BANK_ADMIN_ROLE_ID):
        await ctx.send("❌ هذي القائمة بس للي معه رتبة بنك المدينة.", delete_after=5); return
    emb = discord.Embed(title="🏛️ تحكم بنك المدينة - BLACK CITY", description="**خاص بإدارة بنك المدينة فقط**\n\nكشف حساب / اضافة أموال / إزالة أموال\nتوزيع راتب / اعطاء قرض / القروض\nايقاف خدمات / فتح خدمات / تصفير البنوك والكاش", color=0x8a2be2)
    await ctx.send(embed=emb, view=CityBankView())

@bot.command(name="هويتي")
async def my_identity(ctx): await ctx.send("🪪 قائمة الهويات:", view=IdentityMenuView())
@bot.command(name="بنك")
async def my_bank(ctx): await ctx.send("🏦 قائمة البنك:", view=BankMenuView())
@bot.command(name="رصيدي")
async def my_balance(ctx):
    d = load_data(); slot = d["active"].get(str(ctx.author.id))
    if slot is None: await ctx.send("❌ اختر شخصية اول بـ `!هويتي`"); return
    bank = d["banks"].get(f"{ctx.author.id}_{slot}")
    chars = d["identities"].get(str(ctx.author.id), []); ch = next((c for c in chars if c["slot"] == slot), None)
    if not bank: await ctx.send("❌ ما عندك حساب بنكي لهذي الشخصية."); return
    await ctx.send(f"🏦 **{ch['name']} - شخصية {slot}**\nالبنك: {money(bank['balance'])} | الكاش: {money(ch.get('cash',0))} | IBAN: `{bank['iban']}`")


# ---------- أوامر سلاش / ----------
@bot.tree.command(name="setup", description="نشر الهويات في رومها والبنك في رومه")
async def slash_setup(interaction: discord.Interaction):
    if _is_double(f"setup_{interaction.channel_id}"):
        await safe_reply(interaction, "⚠️ توك مرسلها! انتظر 10 ثواني. القوائم انرسلت قبل شوي.", ephemeral=True); return
    if not interaction.user.guild_permissions.administrator:
        await safe_reply(interaction, "❌ هذا الامر بس للأدمن.", ephemeral=True); return
    # رد مخفي لك انت بس، والقوائم تنرسل للكل في الروم
    await safe_reply(interaction, "✅ تم نشر القوائم - الهويات في رومها والبنك في رومه.", ephemeral=True)
    emb1 = discord.Embed(title="🪪 نظام الهويات - BLACK CITY", description="**الكل يقدر ينشئ هويته من هنا - ما يحتاج تكتب امر**\n\n**عرض هويتي** - تشوف هويتك الحالية\n**انشاء هوية** - تنشئ شخصية جديدة\n**اعادة الاختيار** - تبدل بين شخصياتك", color=0x111111)
    emb2 = discord.Embed(title="🏦 نظام البنك - BLACK CITY", description="**الكل يقدر يستخدم البنك من هنا - ما يحتاج تكتب امر**\n\nالبنك مربوط بالهوية!\nكل شخصية لها حساب وفلوس لحالها.\n\n**انشاء حساب بنكي** - اختر اي شخصية تربط فيها الحساب\n**عرض حسابي** - رصيد الشخصية اللي تلعب فيها الحين\n**تحويل** - حول بالـ IBAN\n**ايداع / سحب** - بين الكاش والبنك", color=0x111111)
    # اذا حطيت ايديهات الرومات فوق، كل قائمة تروح رومها - اذا لا، الاثنين يروحون نفس الروم
    id_ch = interaction.guild.get_channel(IDENTITY_CHANNEL_ID) if IDENTITY_CHANNEL_ID else None
    bank_ch = interaction.guild.get_channel(BANK_CHANNEL_ID) if BANK_CHANNEL_ID else None
    await (id_ch or interaction.channel).send(embed=emb1, view=IdentityMenuView())
    await (bank_ch or interaction.channel).send(embed=emb2, view=BankMenuView())

@bot.tree.command(name="setup_identity", description="نشر قائمة الهويات بس - في روم الهويات")
async def slash_setup_identity(interaction: discord.Interaction):
    if _menu_already_sent(f"identity_{interaction.channel_id}"):
        await safe_reply(interaction, "⚠️ هذي القائمة توها انرسلت هنا! انتظر 10 ثواني.", ephemeral=True); return
    if _is_double(f"setup_identity_{interaction.channel_id}"):
        await safe_reply(interaction, "⚠️ توك مرسلها! انتظر 10 ثواني.", ephemeral=True); return
    if not interaction.user.guild_permissions.administrator:
        await safe_reply(interaction, "❌ هذا الامر بس للأدمن.", ephemeral=True); return
    await safe_reply(interaction, "✅ تم نشر قائمة الهويات في هذا الروم.", ephemeral=True)
    emb = discord.Embed(title="🪪 نظام الهويات - BLACK CITY", description="**الكل يقدر ينشئ هويته من هنا - ما يحتاج تكتب امر**\n\n**عرض هويتي** - تشوف هويتك الحالية\n**انشاء هوية** - تنشئ شخصية جديدة\n**اعادة الاختيار** - تبدل بين شخصياتك", color=0x111111)
    await interaction.channel.send(embed=emb, view=IdentityMenuView())

@bot.tree.command(name="setup_bank", description="نشر قائمة البنك بس - في روم البنك")
async def slash_setup_bank(interaction: discord.Interaction):
    if _menu_already_sent(f"bank_{interaction.channel_id}"):
        await safe_reply(interaction, "⚠️ هذي القائمة توها انرسلت هنا! انتظر 10 ثواني.", ephemeral=True); return
    if _is_double(f"setup_bank_{interaction.channel_id}"):
        await safe_reply(interaction, "⚠️ توك مرسلها! انتظر 10 ثواني.", ephemeral=True); return
    if not interaction.user.guild_permissions.administrator:
        await safe_reply(interaction, "❌ هذا الامر بس للأدمن.", ephemeral=True); return
    await safe_reply(interaction, "✅ تم نشر قائمة البنك في هذا الروم.", ephemeral=True)
    emb = discord.Embed(title="🏦 نظام البنك - BLACK CITY", description="**الكل يقدر يستخدم البنك من هنا - ما يحتاج تكتب امر**\n\nالبنك مربوط بالهوية!\nكل شخصية لها حساب وفلوس لحالها.\n\n**انشاء حساب بنكي** - اختر اي شخصية تربط فيها الحساب\n**عرض حسابي** - رصيد الشخصية اللي تلعب فيها الحين\n**تحويل** - حول بالـ IBAN\n**ايداع / سحب** - بين الكاش والبنك", color=0x111111)
    await interaction.channel.send(embed=emb, view=BankMenuView())

@bot.tree.command(name="identity", description="قائمة الهويات")
async def slash_identity(interaction: discord.Interaction):
    await safe_reply(interaction, "🪪 قائمة الهويات:", view=IdentityMenuView(), ephemeral=True)

@bot.tree.command(name="bank", description="قائمة البنك")
async def slash_bank(interaction: discord.Interaction):
    await safe_reply(interaction, "🏦 قائمة البنك:", view=BankMenuView(), ephemeral=True)

@bot.tree.command(name="balance", description="رصيدي")
async def slash_balance(interaction: discord.Interaction):
    d = load_data(); slot = d["active"].get(str(interaction.user.id))
    if slot is None:
        await safe_reply(interaction, "❌ اختر شخصية اول بـ `/identity`", ephemeral=True); return
    bank = d["banks"].get(f"{interaction.user.id}_{slot}")
    chars = d["identities"].get(str(interaction.user.id), []); ch = next((c for c in chars if c["slot"] == slot), None)
    if not bank:
        await safe_reply(interaction, "❌ ما عندك حساب بنكي لهذي الشخصية.", ephemeral=True); return
    await safe_reply(interaction, f"🏦 **{ch['name']} - شخصية {slot}**\nالبنك: {money(bank['balance'])} | الكاش: {money(ch.get('cash',0))} | IBAN: `{bank['iban']}`", ephemeral=True)

@bot.tree.command(name="citybank", description="تحكم بنك المدينة")
async def slash_citybank(interaction: discord.Interaction):
    await safe_defer(interaction, ephemeral=True)
    if CITY_BANK_CHANNEL_ID and interaction.channel_id != CITY_BANK_CHANNEL_ID:
        await safe_reply(interaction, "❌ قائمة بنك المدينة بس في رومها الخاص.", ephemeral=True); return
    if not has_role(interaction.user, BANK_ADMIN_ROLE_ID):
        await safe_reply(interaction, "❌ هذي القائمة بس للي معه رتبة بنك المدينة.", ephemeral=True); return
    emb = discord.Embed(title="🏛️ تحكم بنك المدينة - BLACK CITY", description="**خاص بإدارة بنك المدينة فقط**", color=0x8a2be2)
    await safe_reply(interaction, embed=emb, view=CityBankView(), ephemeral=True)




# ---------- تحديد روم البنك / روم الهويات ----------
@bot.tree.command(name="تحديد_روم_البنك", description="حدد هذا الروم كروم البنك - ويرسل قائمة البنك هنا بس")
async def slash_set_bank_room(interaction: discord.Interaction):
    if not interaction.user.guild_permissions.administrator:
        await safe_reply(interaction, "❌ هذا الامر بس للأدمن.", ephemeral=True); return
    set_room("bank", interaction.channel_id)
    await safe_reply(interaction, f"✅ **تم تحديد هذا الروم كروم البنك** <#{interaction.channel_id}>\nبنرسل قائمة البنك هنا بس.", ephemeral=True)
    emb = discord.Embed(title="🏦 نظام البنك - BLACK CITY", description="**الكل يقدر يستخدم البنك من هنا - ما يحتاج تكتب امر**\n\nالبنك مربوط بالهوية!\nكل شخصية لها حساب وفلوس لحالها.\n\n**انشاء حساب بنكي** - اختر اي شخصية تربط فيها الحساب\n**عرض حسابي** - رصيد الشخصية اللي تلعب فيها الحين\n**تحويل** - حول بالـ IBAN\n**ايداع / سحب** - بين الكاش والبنك", color=0x111111)
    await interaction.channel.send(embed=emb, view=BankMenuView())

@bot.tree.command(name="تحديد_روم_الهويات", description="حدد هذا الروم كروم الهويات - ويرسل قائمة الهويات هنا بس")
async def slash_set_identity_room(interaction: discord.Interaction):
    if not interaction.user.guild_permissions.administrator:
        await safe_reply(interaction, "❌ هذا الامر بس للأدمن.", ephemeral=True); return
    set_room("identity", interaction.channel_id)
    await safe_reply(interaction, f"✅ **تم تحديد هذا الروم كروم الهويات** <#{interaction.channel_id}>\nبنرسل قائمة الهويات هنا بس.", ephemeral=True)
    emb = discord.Embed(title="🪪 نظام الهويات - BLACK CITY", description="**الكل يقدر ينشئ هويته من هنا - ما يحتاج تكتب امر**\n\n**عرض هويتي** - تشوف هويتك الحالية\n**انشاء هوية** - تنشئ شخصية جديدة\n**اعادة الاختيار** - تبدل بين شخصياتك", color=0x111111)
    await interaction.channel.send(embed=emb, view=IdentityMenuView())

# نفس الاوامر بالانجليزي - لو ديسكورد ما قبل العربي عندك
@bot.tree.command(name="set_bank_room", description="Set this channel as bank room - sends bank menu here only")
async def slash_set_bank_room_en(interaction: discord.Interaction):
    await slash_set_bank_room.callback(interaction)
@bot.tree.command(name="set_identity_room", description="Set this channel as identity room - sends identity menu here only")
async def slash_set_identity_room_en(interaction: discord.Interaction):
    await slash_set_identity_room.callback(interaction)

# ---------- ارسال رسالة للجميع بالخاص ----------
@bot.tree.command(name="broadcast", description="ارسال رسالة للكل بالخاص DM - للأدمن بس")
@discord.app_commands.describe(message="نص الرسالة اللي تبي ترسلها للكل بالخاص")
async def slash_broadcast(interaction: discord.Interaction, message: str):
    if not interaction.user.guild_permissions.administrator:
        await safe_reply(interaction, "❌ هذا الامر بس للأدمن.", ephemeral=True); return
    await safe_reply(interaction, "📤 جاري ارسال الرسالة للكل بالخاص... بياخذ شوي وقت.", ephemeral=True)
    guild = interaction.guild
    sent = 0; failed = 0
    for member in guild.members:
        if member.bot:
            continue
        try:
            emb = discord.Embed(title="◆ BLACK CITY ◆", description=f"━━━━━━━━━━━━━━━━━━━━\n\n📩 **رسالة من الإدارة**\n\n{message}\n\n━━━━━━━━━━━━━━━━━━━━", color=0x8a2be2)
            emb.add_field(name="🏙️ المدينة", value="BLACK CITY", inline=True)
            emb.add_field(name="👑 من الإدارة", value=interaction.user.display_name, inline=True)
            emb.set_footer(text="BLACK CITY • EST. 2026 ◆ لا ترد على هذي الرسالة هنا، افتح تذكرة في السيرفر")
            await member.send(embed=emb)
            sent += 1
        except Exception:
            failed += 1
    await interaction.followup.send(f"✅ تم الارسال لـ **{sent}** شخص بالخاص.\n❌ ما قدرنا نرسل لـ **{failed}** (مقفلين الخاص).", ephemeral=True)

@bot.tree.command(name="announce", description="ارسال اعلان للكل بالخاص + في الروم - للأدمن بس")
@discord.app_commands.describe(message="نص الاعلان")
async def slash_announce(interaction: discord.Interaction, message: str):
    if not interaction.user.guild_permissions.administrator:
        await safe_reply(interaction, "❌ هذا الامر بس للأدمن.", ephemeral=True); return
    await safe_reply(interaction, "📤 جاري الارسال...", ephemeral=True)
    emb = discord.Embed(title="◆ BLACK CITY ◆", description=f"━━━━━━━━━━━━━━━━━━━━\n\n📢 **إعلان رسمي**\n\n{message}\n\n━━━━━━━━━━━━━━━━━━━━", color=0x8a2be2)
    emb.add_field(name="🏙️ المدينة", value="BLACK CITY", inline=True)
    emb.add_field(name="👑 من الإدارة", value=interaction.user.display_name, inline=True)
    emb.set_footer(text="BLACK CITY • EST. 2026 ◆ افتح تذكرة لو عندك سؤال")
    await interaction.channel.send(embed=emb)
    sent = 0; failed = 0
    for member in interaction.guild.members:
        if member.bot:
            continue
        try:
            await member.send(embed=emb); sent += 1
        except Exception:
            failed += 1
    await interaction.followup.send(f"✅ تم النشر في الروم + الارسال لـ **{sent}** بالخاص.\n❌ ما قدرنا نرسل لـ **{failed}** (مقفلين الخاص).", ephemeral=True)




# ---------- البوت يتكلم صوتي في روم الصوتي ----------
# كيف يشتغل: البوت ما يسمع صوتكم (ديسكورد ما يسمح)، لكن اذا احد قال السلام في الكتابة وهو داخل روم صوتي، البوت يدخل رومه ويتكلم صوتيا
# او اكتب /ادخل عشان يدخل رومك، و /تكلم + رسالتك عشان ينطقها
import asyncio as _asyncio
import shutil
async def speak_in_voice(member, text):
    """ترجع (True,'') او (False, سبب واضح) - ما تكذب انها دخلت"""
    try:
        if not member.voice or not member.voice.channel:
            return (False, "انت مو داخل روم صوتي")
        channel = member.voice.channel
        # فحص صلاحيات البوت في هالروم بالذات قبل ما يحاول يدخل
        me = member.guild.me
        perms = channel.permissions_for(me)
        if not perms.connect:
            return (False, "ما عندي صلاحية Connect في هالروم - روح لصلاحيات الروم وفعّلها للبوت")
        if not perms.speak:
            return (False, "ما عندي صلاحية Speak في هالروم - روح لصلاحيات الروم وفعّلها للبوت")
        if not perms.view_channel:
            return (False, "ما عندي صلاحية View Channel في هالروم")
        if shutil.which("ffmpeg") is None:
            return (False, "ffmpeg مو مثبت في Railway - حط ملف nixpacks.toml اللي بعطيك اياه")
        vc = member.guild.voice_client
        try:
            if vc is None or not vc.is_connected():
                vc = await channel.connect()
            elif vc.channel != channel:
                await vc.move_to(channel)
        except Exception as e:
            return (False, f"ما قدرت اتصل بالروم: {e}")
        try:
            from gtts import gTTS
            tts = gTTS(text=text, lang="ar")
            tts.save("voice_reply.mp3")
        except Exception as e:
            return (False, f"فشل توليد الصوت gTTS: {e}")
        try:
            if vc.is_playing():
                vc.stop()
            vc.play(discord.FFmpegPCMAudio("voice_reply.mp3"))
            while vc.is_playing():
                await _asyncio.sleep(0.5)
        except Exception as e:
            return (False, f"فشل تشغيل الصوت FFmpeg: {e}")
        return (True, "")
    except Exception as e:
        return (False, f"خطأ غير متوقع: {e}")

@bot.tree.command(name="ادخل", description="البوت يدخل روم الصوتي اللي انت فيه")
async def slash_join_voice(interaction: discord.Interaction):
    if not interaction.user.voice or not interaction.user.voice.channel:
        await safe_reply(interaction, "❌ ادخل روم صوتي اول، بعدين سوي /ادخل", ephemeral=True); return
    await safe_reply(interaction, "🎤 جاري الدخول...", ephemeral=True)
    ok, reason = await speak_in_voice(interaction.user, "هلا والله نورت بلاك سيتي")
    if ok:
        await safe_reply(interaction, "✅ دخلت رومك الصوتي وتكلمت", ephemeral=True)
    else:
        await safe_reply(interaction, f"❌ ما دخلت. السبب الحقيقي:\n{reason}", ephemeral=True)

@bot.tree.command(name="اطلع", description="البوت يطلع من الروم الصوتي")
async def slash_leave_voice(interaction: discord.Interaction):
    vc = interaction.guild.voice_client
    if vc and vc.is_connected():
        await vc.disconnect()
        await safe_reply(interaction, "👋 طلعت من الروم الصوتي", ephemeral=True)
    else:
        await safe_reply(interaction, "❌ انا مو داخل اي روم صوتي", ephemeral=True)

@bot.tree.command(name="تكلم", description="خلي البوت يتكلم صوتيا باللي تكتبه - للأدمن بس")
@discord.app_commands.describe(message="وش تبي البوت يقول بصوت؟")
async def slash_speak(interaction: discord.Interaction, message: str):
    if not interaction.user.guild_permissions.administrator:
        await safe_reply(interaction, "❌ هذا الامر بس للأدمن.", ephemeral=True); return
    if not interaction.user.voice or not interaction.user.voice.channel:
        await safe_reply(interaction, "❌ ادخل روم صوتي اول", ephemeral=True); return
    await safe_reply(interaction, "🎤 جاري الكلام...", ephemeral=True)
    ok, reason = await speak_in_voice(interaction.user, message)
    if not ok:
        await interaction.followup.send(f"❌ ما قدرت اتكلم. السبب:\n{reason}", ephemeral=True)

@bot.tree.command(name="فحص_الصوت", description="يفحص ليش البوت ما يدخل الصوت - يطلع لك السبب")
async def slash_check_voice(interaction: discord.Interaction):
    import shutil
    lines = []
    lines.append(f"ffmpeg مثبت؟ {'✅ نعم' if shutil.which('ffmpeg') else '❌ لا - هذا هو السبب، حط nixpacks.toml'}")
    try:
        import nacl; lines.append("PyNaCl (مكتبة الصوت): ✅")
    except Exception: lines.append("PyNaCl (مكتبة الصوت): ❌ مو مثبتة - حط requirements.txt الجديد")
    try:
        import gtts; lines.append("gTTS: ✅")
    except Exception: lines.append("gTTS: ❌ مو مثبتة")
    if interaction.user.voice and interaction.user.voice.channel:
        ch = interaction.user.voice.channel
        perms = ch.permissions_for(interaction.guild.me)
        lines.append(f"رومك: {ch.name}")
        lines.append(f"Connect: {'✅' if perms.connect else '❌'} | Speak: {'✅' if perms.speak else '❌'} | View: {'✅' if perms.view_channel else '❌'}")
    else:
        lines.append("انت مو داخل روم صوتي الحين - ادخل روم وبعدين سوي الامر")
    vc = interaction.guild.voice_client
    lines.append(f"البوت داخل روم؟ {'✅ ' + vc.channel.name if vc and vc.is_connected() else '❌ لا'}")
    await safe_reply(interaction, "\n".join(lines), ephemeral=True)


# ---------- رد السلام التلقائي في الروم العام ----------
# اذا احد قال السلام عليكم، البوت يرد عليه - بدون امر
import time as _gtime
_last_greet = {}
GREETINGS = [
    ("السلام عليكم ورحمة الله وبركاته", "وعليكم السلام ورحمة الله وبركاته 🌙 نورت BLACK CITY"),
    ("السلام عليكم", "وعليكم السلام ورحمة الله وبركاته 🌙 نورت"),
    ("سلام عليكم", "وعليكم السلام 🌙 نورت"),
    ("السلام", "وعليكم السلام 🌙"),
    ("صباح الخير", "صباح النور 🌞 نورت"),
    ("مساء الخير", "مساء النور 🌙 نورت"),
    ("هلا والله", "هلا والله فيك 🔥 نورت BLACK CITY"),
    ("هلا", "هلا والله 🔥 نورت"),
    ("اهلا", "اهلا وسهلا فيك 🔥 نورت"),
    ("كيف الحال", "الحمدلله بخير، وانت؟ 🌙"),
    ("شخبارك", "بخير الحمدلله، وانت شخبارك؟ 🔥"),
]

@bot.event
async def on_message(message):
    # لا يرد على نفسه ولا على البوتات
    if message.author.bot:
        return
    # مهم: عشان اوامر ! تشتغل مع الرد التلقائي
    # تحقق من السلام - بس رسالة قصيرة فيها سلام، مو اي رسالة فيها كلمة سلام
    text = message.content.strip().lower()
    # نظف التشكيل والعلامات
    clean = text.replace("!", "").replace("؟", "").replace("?", "").strip()
    # لو الرسالة طويلة مرة، لا يرد (عشان ما يزعج)
    if len(clean) <= 30:
        # رد مخصص ليوسف
        is_yusuf = "يوسف" in message.author.display_name or "يوسف" in message.author.name or "yusuf" in message.author.name.lower() or "yusuf" in message.author.display_name.lower()
        for trigger, reply in GREETINGS:
            if clean == trigger.lower() or clean.startswith(trigger.lower() + " "):
                # حماية من التكرار: نفس الشخص ما يرد عليه الا بعد 15 ثانية
                key = f"{message.author.id}_{trigger}"
                now = _gtime.time()
                if now - _last_greet.get(key, 0) < 15:
                    break
                _last_greet[key] = now
                if is_yusuf and "السلام" in trigger:
                    await message.channel.send(f"وعليكم السلام ورحمة الله وبركاته 🌙 هلا يوسف نورت BLACK CITY 🔥")
                    # اذا يوسف داخل روم صوتي، البوت يدخل ويرد عليه صوتيا
                    if message.author.voice and message.author.voice.channel:
                        await speak_in_voice(message.author, "وعليكم السلام ورحمة الله وبركاته هلا يوسف نورت بلاك سيتي")
                elif is_yusuf and trigger in ("هلا", "هلا والله", "اهلا"):
                    await message.channel.send(f"هلا والله يوسف 🔥 نورت")
                    if message.author.voice and message.author.voice.channel:
                        await speak_in_voice(message.author, "هلا والله يوسف نورت")
                else:
                    await message.channel.send(reply)
                    # اذا اللي سلم داخل روم صوتي، البوت يرد عليه صوتيا بعد
                    if "السلام" in trigger and message.author.voice and message.author.voice.channel:
                        await speak_in_voice(message.author, "وعليكم السلام ورحمة الله وبركاته نورت بلاك سيتي")
                break
    # لازم هذا السطر عشان اوامر ! تشتغل
    await bot.process_commands(message)



# ---------- البوت يدخل الروم الصوتي بنفسه اول ما تدخل انت ----------
@bot.event
async def on_voice_state_update(member, before, after):
    # لا يتفاعل مع نفسه
    if member.bot:
        return
    # احد دخل روم صوتي جديد (ما كان داخل قبل)
    if after.channel is not None and (before.channel is None or before.channel != after.channel):
        vc = member.guild.voice_client
        # اذا البوت مو داخل اي روم، يدخل روم اللي دخل
        if vc is None or not vc.is_connected():
            try:
                vc = await after.channel.connect()
                # سلم عليه صوتيا اول ما يدخل
                is_yusuf = "يوسف" in member.display_name or "يوسف" in member.name or "yusuf" in member.name.lower() or "yusuf" in member.display_name.lower()
                if is_yusuf:
                    await speak_in_voice(member, "هلا يوسف نورت بلاك سيتي")  # ترجع (ok,reason) وتتجاهلها هنا
                else:
                    await speak_in_voice(member, f"هلا {member.display_name} نورت بلاك سيتي")
            except Exception as e:
                print(f"Auto-join failed: {e}")
    # اذا طلع الكل من الروم، البوت يطلع معهم عشان ما يقعد لحاله
    if before.channel is not None and after.channel is None:
        vc = member.guild.voice_client
        if vc and vc.is_connected() and vc.channel == before.channel:
            # عد كم واحد باقي غير البوت
            humans = [m for m in before.channel.members if not m.bot]
            if len(humans) == 0:
                try:
                    await vc.disconnect()
                except Exception:
                    pass



# ============================================================
#  نظام التكت الأسطوري + نقاط الإداريين
#  نفس الصورة: قائمة منسدلة فيها 4 انواع
#  الاداري لما يدخل / يستلم التذكرة تنحسب له نقطة، والاجمالي = مجموع نقاطه
# ============================================================
TICKET_TYPES = {
    "inquiry": {"label": "استفسار عام", "desc": "استفسار عام", "emoji": "❓", "color": 0x5865F2},
    "buy": {"label": "شراء", "desc": "طلب شراء / متجر", "emoji": "🛒", "color": 0x57F287},
    "admin_report": {"label": "شكوى ضد إداري", "desc": "شكوى على كادر إداري", "emoji": "⚖️", "color": 0xFEE75C},
    "player_report": {"label": "شكوى ضد لاعب", "desc": "شكوى على لاعب", "emoji": "🚨", "color": 0xED4245},
}
def ticket_data():
    d = load_data()
    d.setdefault("tickets", {})
    d.setdefault("admin_points", {})
    d.setdefault("ticket_room", None)
    return d
def add_admin_point(admin, ticket_key):
    d = ticket_data(); uid = str(admin.id)
    entry = d["admin_points"].setdefault(uid, {"name": admin.display_name, "points": 0, "tickets": []})
    entry["name"] = admin.display_name
    if ticket_key in entry["tickets"]:
        return entry["points"], False  # قد انحسبت له هالتذكرة من قبل - عشان ما يغش بالتكرار
    entry["tickets"].append(ticket_key); entry["points"] += 1; save_data(d)
    return entry["points"], True

class TicketDetailModal(discord.ui.Modal):
    def __init__(self, ttype):
        super().__init__(title=TICKET_TYPES[ttype]["label"])
        self.ttype = ttype
        self.detail = discord.ui.TextInput(label="اشرح مشكلتك / طلبك", placeholder="اكتب كل التفاصيل هنا...", required=True, max_length=1000, style=discord.TextStyle.paragraph)
        self.add_item(self.detail)
    async def on_submit(self, interaction):
        guild = interaction.guild
        info = TICKET_TYPES[self.ttype]
        d = ticket_data()
        # منع تذكرة ثانية مفتوحة من نفس النوع
        for k, tk in d["tickets"].items():
            if tk.get("owner") == interaction.user.id and tk.get("type") == self.ttype and tk.get("status") == "open":
                await safe_reply(interaction, f"❌ عندك تذكرة **{info['label']}** مفتوحة already. قفلها اول.", ephemeral=True); return
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            interaction.user: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True, attach_files=True),
            guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True, manage_channels=True, manage_messages=True),
        }
        # رتبة الادارة (بنك المدينة) تشوف كل التكتات
        if BANK_ADMIN_ROLE_ID:
            role = guild.get_role(BANK_ADMIN_ROLE_ID)
            if role: overwrites[role] = discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True)
        name = f"🎫・{info['label']}-{interaction.user.name}".lower().replace(" ", "-")[:90]
        try:
            ch = await guild.create_text_channel(name, overwrites=overwrites, reason=f"تذكرة {info['label']} - {interaction.user}")
        except Exception as e:
            await safe_reply(interaction, f"❌ ما قدرت انشئ روم التذكرة. تأكد البوت عنده صلاحية Manage Channels.\n{e}", ephemeral=True); return
        key = str(ch.id)
        d["tickets"][key] = {"owner": interaction.user.id, "owner_name": interaction.user.display_name, "type": self.ttype, "status": "open", "handler": None, "created": datetime.datetime.now().strftime("%Y-%m-%d %H:%M")}
        save_data(d)
        emb = discord.Embed(title=f"{info['emoji']} تذكرة {info['label']} - BLACK CITY", description=f"**صاحب التذكرة:** {interaction.user.mention}\n**النوع:** {info['label']}\n**التفاصيل:**\n{self.detail.value}\n\n⏳ انتظر الادارة، بيردون عليك هنا.", color=info["color"])
        emb.set_footer(text="BLACK CITY • اضغط استلام عشان تنحسب لك نقطة")
        await ch.send(content=f"{interaction.user.mention} | <@&{BANK_ADMIN_ROLE_ID}>" if BANK_ADMIN_ROLE_ID else interaction.user.mention, embed=emb, view=TicketControlView(key))
        await safe_reply(interaction, f"✅ تم فتح تذكرتك {info['emoji']} **{info['label']}**\nروح هنا: {ch.mention}", ephemeral=True)

class TicketSelect(discord.ui.Select):
    def __init__(self):
        options = [discord.SelectOption(label=v["label"], description=v["desc"], emoji=v["emoji"], value=k) for k, v in TICKET_TYPES.items()]
        super().__init__(placeholder="اختر نوع التذكرة...", options=options, custom_id="ticket_select", min_values=1, max_values=1)
    async def callback(self, interaction):
        await safe_modal(interaction, TicketDetailModal(self.values[0]))

class TicketPanelView(discord.ui.View):
    def __init__(self): super().__init__(timeout=None); self.add_item(TicketSelect())

class TicketControlView(discord.ui.View):
    def __init__(self, ticket_key): super().__init__(timeout=None); self.ticket_key = ticket_key
    def _key(self, interaction):
        # لو القائمة قديمة (بعد اعادة تشغيل)، خذ رقم الروم نفسه كمفتاح التذكرة
        return self.ticket_key if self.ticket_key != "0" else str(interaction.channel.id)
    @discord.ui.button(label="استلام التذكرة", emoji="✋", style=discord.ButtonStyle.success, custom_id="ticket_claim")
    async def claim(self, interaction, button):
        if _already_seen(interaction): return
        d = ticket_data(); tk = d["tickets"].get(self._key(interaction))
        if not tk: await safe_reply(interaction, "❌ هالتذكرة مو مسجلة.", ephemeral=True); return
        if tk.get("status") != "open": await safe_reply(interaction, "❌ هالتذكرة مقفلة.", ephemeral=True); return
        if tk.get("handler") and tk["handler"] != interaction.user.id:
            await safe_reply(interaction, f"❌ هالتذكرة مستلمها <@{tk['handler']}>.", ephemeral=True); return
        total, is_new = add_admin_point(interaction.user, self._key(interaction))
        tk["handler"] = interaction.user.id; save_data(d)
        if is_new:
            await safe_reply(interaction, f"✅ **استلمت التذكرة** ✋\n⭐ انحسبت لك **+1 نقطة**\n📊 **اجمالي نقاطك = {total}**", ephemeral=False)
        else:
            await safe_reply(interaction, f"✅ انت مستلم هالتذكرة already.\n📊 **اجمالي نقاطك = {total}**", ephemeral=True)
    @discord.ui.button(label="قفل التذكرة", emoji="🔒", style=discord.ButtonStyle.danger, custom_id="ticket_close")
    async def close(self, interaction, button):
        if _already_seen(interaction): return
        d = ticket_data(); tk = d["tickets"].get(self._key(interaction))
        if not tk: await safe_reply(interaction, "❌ هالتذكرة مو مسجلة.", ephemeral=True); return
        tk["status"] = "closed"; save_data(d)
        emb = discord.Embed(title="🔒 تم قفل التذكرة", description=f"قفلها: {interaction.user.mention}", color=0xED4245)
        await interaction.channel.send(embed=emb)
        try:
            await interaction.channel.edit(name="🔒・مغلقة-" + interaction.channel.name.replace("🎫・", "")[:80])
            await interaction.channel.set_permissions(interaction.guild.default_role, view_channel=False)
            if tk.get("owner"):
                m = interaction.guild.get_member(tk["owner"])
                if m: await interaction.channel.set_permissions(m, view_channel=False, send_messages=False)
        except Exception: pass
        await safe_reply(interaction, "🔒 تم قفل التذكرة.", ephemeral=True)

@bot.tree.command(name="تكت", description="ارسال لوحة التكتات (استفسار / شراء / شكوى) - للأدمن بس")
async def slash_ticket_panel(interaction: discord.Interaction):
    if not interaction.user.guild_permissions.administrator:
        await safe_reply(interaction, "❌ هذا الامر بس للأدمن.", ephemeral=True); return
    emb = discord.Embed(title="🎫 نظام التكتات - BLACK CITY", description="اختر نوع التذكرة من القائمة تحت 👇\n\n❓ **استفسار عام** - استفسار عام\n🛒 **شراء** - طلب شراء / متجر\n⚖️ **شكوى ضد إداري** - شكوى على كادر إداري\n🚨 **شكوى ضد لاعب** - شكوى على لاعب", color=0x111111)
    emb.set_footer(text="BLACK CITY • ردنا بيكون في روم خاص فيك")
    await safe_reply(interaction, embed=emb, view=TicketPanelView(), ephemeral=False)

@bot.tree.command(name="نقاطي", description="تشوف كم نقطة جمعت من التكتات")
async def slash_my_points(interaction: discord.Interaction):
    d = ticket_data(); e = d["admin_points"].get(str(interaction.user.id))
    if not e: await safe_reply(interaction, "⭐ ما عندك نقاط للحين. استلم تذكرة بزر **استلام التذكرة** عشان تنحسب لك نقطة.", ephemeral=True); return
    await safe_reply(interaction, f"⭐ **نقاطك:** {e['points']}\n🎫 **عدد التكتات اللي استلمتها:** {len(e['tickets'])}\n📊 **اجمالي النقاط = {e['points']}**", ephemeral=True)

@bot.tree.command(name="لوحة_النقاط", description="ترتيب الإداريين حسب نقاط التكتات")
async def slash_leaderboard(interaction: discord.Interaction):
    d = ticket_data()
    if not d["admin_points"]: await safe_reply(interaction, "⭐ ما فيه نقاط للحين.", ephemeral=True); return
    ranked = sorted(d["admin_points"].items(), key=lambda x: x[1]["points"], reverse=True)
    lines = []
    medals = ["🥇", "🥈", "🥉"]
    for i, (uid, e) in enumerate(ranked[:10]):
        m = medals[i] if i < 3 else f"{i+1}."
        lines.append(f"{m} **{e['name']}** — اجمالي النقاط = **{e['points']}** (🎫 {len(e['tickets'])} تذكرة)")
    emb = discord.Embed(title="🏆 لوحة نقاط الإداريين - BLACK CITY", description="\n".join(lines), color=0xFEE75C)
    await safe_reply(interaction, embed=emb, ephemeral=False)


bot.run(TOKEN)
