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
# ============================================================
#  خلاص - تحت هذا الخط لا تعدل شي
# ============================================================

intents = discord.Intents.default()
intents.members = True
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

# ---------- قائمة الهويات ----------
class IdentityMenuView(discord.ui.View):
    def __init__(self): super().__init__(timeout=None)
    @discord.ui.button(label="عرض هويتي", style=discord.ButtonStyle.primary, custom_id="show_identity")
    async def show(self, interaction, button):
        d = load_data(); slot = d["active"].get(str(interaction.user.id))
        if slot is None:
            await interaction.response.send_message("❌ ما عندك شخصية مختارة. اضغط **انشاء هوية** اول.", ephemeral=True); return
        chars = d["identities"].get(str(interaction.user.id), [])
        ch = next((c for c in chars if c["slot"] == slot), None)
        if not ch: await interaction.response.send_message("❌ ما لقيت هويتك.", ephemeral=True); return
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
        await interaction.response.send_message(embed=emb, ephemeral=True)
    @discord.ui.button(label="انشاء هوية", style=discord.ButtonStyle.success, custom_id="create_identity")
    async def create(self, interaction, button):
        await interaction.response.send_message("اختر الشخصية اللي تبي تنشئها:", view=CharacterSelectView(mode="create"), ephemeral=True)
    @discord.ui.button(label="اعادة الاختيار", style=discord.ButtonStyle.secondary, custom_id="reselect_identity")
    async def reselect(self, interaction, button):
        await interaction.response.send_message("اختر الشخصية اللي تبي تلعب فيها:", view=CharacterSelectView(mode="select"), ephemeral=True)

class CharacterSelectView(discord.ui.View):
    def __init__(self, mode="select"): super().__init__(timeout=120); self.mode = mode
    @discord.ui.button(label="شخصية 1", style=discord.ButtonStyle.primary, custom_id="char_1")
    async def c1(self, interaction, button): await self._h(interaction, 1)
    @discord.ui.button(label="شخصية 2", style=discord.ButtonStyle.primary, custom_id="char_2")
    async def c2(self, interaction, button): await self._h(interaction, 2)
    @discord.ui.button(label="شخصية 3 🔒", style=discord.ButtonStyle.secondary, custom_id="char_3")
    async def c3(self, interaction, button): await self._h(interaction, 3)
    @discord.ui.button(label="شخصية 4 🔒", style=discord.ButtonStyle.secondary, custom_id="char_4")
    async def c4(self, interaction, button): await self._h(interaction, 4)
    async def _h(self, interaction, slot):
        if slot == 3 and not has_role(interaction.user, VIP_ROLE_3_ID):
            await interaction.response.send_message("🔒 **شخصية 3 مقفلة**\nتحتاج رتبة شخصية 3 عشان تفتحها.", ephemeral=True); return
        if slot == 4 and not has_role(interaction.user, VIP_ROLE_4_ID):
            await interaction.response.send_message("🔒 **شخصية 4 مقفلة**\nتحتاج رتبة شخصية 4 عشان تفتحها.", ephemeral=True); return
        d = load_data(); chars = d["identities"].get(str(interaction.user.id), [])
        exists = next((c for c in chars if c["slot"] == slot), None)
        if self.mode == "create":
            if exists: await interaction.response.send_message(f"❌ عندك شخصية {slot}: **{exists['name']}**", ephemeral=True); return
            await interaction.response.send_modal(CreateIdentityModal(slot))
        else:
            if not exists: await interaction.response.send_message(f"❌ ما عندك شخصية {slot}. انشئها اول.", ephemeral=True); return
            d["active"][str(interaction.user.id)] = slot; save_data(d)
            await interaction.response.send_message(f"✅ صرت تلعب الحين بـ **شخصية {slot} - {exists['name']}**\nكل فلوسك وبنكك الحين حق هذي الشخصية.", ephemeral=True)

class CreateIdentityModal(discord.ui.Modal, title="انشاء هوية جديدة"):
    def __init__(self, slot):
        super().__init__(); self.slot = slot
        self.name_input = discord.ui.TextInput(label="الاسم", placeholder="مثال: عبدالله الثقفي", required=True, max_length=30)
        self.age_input = discord.ui.TextInput(label="العمر", placeholder="مثال: 25", required=True, max_length=3)
        self.birth_input = discord.ui.TextInput(label="مكان الولادة", placeholder="مثال: جدة / الرياض / مكة", required=True, max_length=30)
        self.id_input = discord.ui.TextInput(label="رقم الهوية", placeholder="مثال: 1234567890", required=True, max_length=20)
        self.add_item(self.name_input); self.add_item(self.age_input); self.add_item(self.birth_input); self.add_item(self.id_input)
    async def on_submit(self, interaction):
        d = load_data(); uid = str(interaction.user.id)
        chars = d["identities"].get(uid, []); chars = [c for c in chars if c["slot"] != self.slot]
        chars.append({"slot": self.slot, "name": self.name_input.value.strip(), "age": self.age_input.value.strip(), "birth": self.birth_input.value.strip(), "id_number": self.id_input.value.strip(), "job": "مواطن", "cash": 1000, "created": datetime.datetime.now().strftime("%Y-%m-%d %H:%M")})
        d["identities"][uid] = chars; d["active"][uid] = self.slot; save_data(d)
        await interaction.response.send_message(f"✅ تم انشاء **شخصية {self.slot} - {self.name_input.value}**\n💵 جاك 1,000 $ كاش بداية\nالحين صرت تلعب فيها. روح انشئ حساب بنكي لها من قائمة البنك.", ephemeral=True)

# ---------- قائمة البنك - مربوط بالهوية ----------
class BankMenuView(discord.ui.View):
    def __init__(self): super().__init__(timeout=None)
    @discord.ui.button(label="انشاء حساب بنكي", style=discord.ButtonStyle.success, custom_id="bank_create")
    async def bank_create(self, interaction, button):
        await interaction.response.send_message("اختر الشخصية اللي تبي تربط فيها الحساب البنكي:\nكل شخصية لها حساب وفلوس لحالها.", view=BankCreateSelectView(), ephemeral=True)
    @discord.ui.button(label="عرض حسابي", style=discord.ButtonStyle.primary, custom_id="bank_show")
    async def bank_show(self, interaction, button):
        d = load_data(); slot = d["active"].get(str(interaction.user.id))
        if slot is None: await interaction.response.send_message("❌ اختر شخصية اول من قائمة الهويات.", ephemeral=True); return
        bank = d["banks"].get(f"{interaction.user.id}_{slot}")
        if not bank: await interaction.response.send_message("❌ هذي الشخصية ما عندها حساب بنكي.", ephemeral=True); return
        chars = d["identities"].get(str(interaction.user.id), []); ch = next((c for c in chars if c["slot"] == slot), None)
        emb = discord.Embed(title=f"🏦 حساب {ch['name'] if ch else ''} - شخصية {slot}", color=0x111111)
        emb.add_field(name="الرصيد", value=money(bank["balance"]), inline=True)
        emb.add_field(name="IBAN", value=f"`{bank['iban']}`", inline=True)
        emb.add_field(name="الكاش", value=money(ch.get("cash", 0) if ch else 0), inline=True)
        await interaction.response.send_message(embed=emb, ephemeral=True)
    @discord.ui.button(label="تحويل", style=discord.ButtonStyle.primary, custom_id="bank_transfer")
    async def bank_transfer(self, interaction, button): await interaction.response.send_modal(TransferModal())
    @discord.ui.button(label="ايداع / سحب", style=discord.ButtonStyle.secondary, custom_id="bank_deposit")
    async def bank_deposit(self, interaction, button): await interaction.response.send_message("اختر:", view=DepositWithdrawView(), ephemeral=True)
    @discord.ui.button(label="اعادة الاختيار", style=discord.ButtonStyle.secondary, custom_id="bank_reselect")
    async def bank_reselect(self, interaction, button):
        await interaction.response.send_message("اختر الشخصية اللي تبي تبدل عليها - بتشوف فلوسها لحالها:", view=CharacterSelectView(mode="select"), ephemeral=True)

class BankCreateSelectView(discord.ui.View):
    def __init__(self): super().__init__(timeout=120)
    @discord.ui.button(label="شخصية 1", style=discord.ButtonStyle.primary, custom_id="bchar_1")
    async def b1(self, interaction, button): await self._h(interaction, 1)
    @discord.ui.button(label="شخصية 2", style=discord.ButtonStyle.primary, custom_id="bchar_2")
    async def b2(self, interaction, button): await self._h(interaction, 2)
    @discord.ui.button(label="شخصية 3 🔒", style=discord.ButtonStyle.secondary, custom_id="bchar_3")
    async def b3(self, interaction, button): await self._h(interaction, 3)
    @discord.ui.button(label="شخصية 4 🔒", style=discord.ButtonStyle.secondary, custom_id="bchar_4")
    async def b4(self, interaction, button): await self._h(interaction, 4)
    async def _h(self, interaction, slot):
        if slot == 3 and not has_role(interaction.user, VIP_ROLE_3_ID):
            await interaction.response.send_message("🔒 شخصية 3 مقفلة - تحتاج رتبة شخصية 3.", ephemeral=True); return
        if slot == 4 and not has_role(interaction.user, VIP_ROLE_4_ID):
            await interaction.response.send_message("🔒 شخصية 4 مقفلة - تحتاج رتبة شخصية 4.", ephemeral=True); return
        d = load_data(); chars = d["identities"].get(str(interaction.user.id), [])
        ch = next((c for c in chars if c["slot"] == slot), None)
        if not ch: await interaction.response.send_message(f"❌ ما عندك شخصية {slot}. انشئها اول.", ephemeral=True); return
        key = f"{interaction.user.id}_{slot}"
        if key in d["banks"]: await interaction.response.send_message(f"❌ شخصية {slot} - {ch['name']} عندها حساب.\nIBAN: `{d['banks'][key]['iban']}`", ephemeral=True); return
        iban = new_iban(); d["banks"][key] = {"iban": iban, "balance": 0, "owner_name": ch["name"], "slot": slot}; d["active"][str(interaction.user.id)] = slot; save_data(d)
        await interaction.response.send_message(f"✅ تم انشاء حساب بنكي لـ **{ch['name']} - شخصية {slot}**\n🏦 IBAN: `{iban}`\n💰 الرصيد: 0 $\nصرت الحين تلعب بهذي الشخصية وفلوسك حقتها.", ephemeral=True)

class DepositWithdrawView(discord.ui.View):
    def __init__(self): super().__init__(timeout=120)
    @discord.ui.button(label="ايداع (كاش -> بنك)", style=discord.ButtonStyle.success)
    async def dep(self, interaction, button): await interaction.response.send_modal(DepositModal())
    @discord.ui.button(label="سحب (بنك -> كاش)", style=discord.ButtonStyle.danger)
    async def wd(self, interaction, button): await interaction.response.send_modal(WithdrawModal())

class DepositModal(discord.ui.Modal, title="ايداع"):
    def __init__(self): super().__init__(); self.amount = discord.ui.TextInput(label="المبلغ", placeholder="مثال: 500", required=True); self.add_item(self.amount)
    async def on_submit(self, interaction):
        try: amt = int(self.amount.value)
        except: await interaction.response.send_message("❌ اكتب رقم صحيح.", ephemeral=True); return
        d = load_data(); uid = str(interaction.user.id); slot = d["active"].get(uid)
        if slot is None: await interaction.response.send_message("❌ اختر شخصية اول.", ephemeral=True); return
        chars = d["identities"].get(uid, []); ch = next((c for c in chars if c["slot"] == slot), None)
        bank = d["banks"].get(f"{uid}_{slot}")
        if not bank: await interaction.response.send_message("❌ ما عندك حساب بنكي.", ephemeral=True); return
        if ch.get("cash", 0) < amt: await interaction.response.send_message("❌ ما معك كاش كافي.", ephemeral=True); return
        ch["cash"] -= amt; bank["balance"] += amt; save_data(d)
        await interaction.response.send_message(f"✅ اودعت {money(amt)} في حساب **{ch['name']}**\n🏦 البنك: {money(bank['balance'])} | 💵 الكاش: {money(ch['cash'])}", ephemeral=True)

class WithdrawModal(discord.ui.Modal, title="سحب"):
    def __init__(self): super().__init__(); self.amount = discord.ui.TextInput(label="المبلغ", placeholder="مثال: 500", required=True); self.add_item(self.amount)
    async def on_submit(self, interaction):
        try: amt = int(self.amount.value)
        except: await interaction.response.send_message("❌ اكتب رقم صحيح.", ephemeral=True); return
        d = load_data(); uid = str(interaction.user.id); slot = d["active"].get(uid)
        if slot is None: await interaction.response.send_message("❌ اختر شخصية اول.", ephemeral=True); return
        chars = d["identities"].get(uid, []); ch = next((c for c in chars if c["slot"] == slot), None)
        bank = d["banks"].get(f"{uid}_{slot}")
        if not bank: await interaction.response.send_message("❌ ما عندك حساب بنكي.", ephemeral=True); return
        if bank["balance"] < amt: await interaction.response.send_message("❌ رصيدك ما يكفي.", ephemeral=True); return
        bank["balance"] -= amt; ch["cash"] += amt; save_data(d)
        await interaction.response.send_message(f"✅ سحبت {money(amt)} من حساب **{ch['name']}**\n🏦 البنك: {money(bank['balance'])} | 💵 الكاش: {money(ch['cash'])}", ephemeral=True)

class TransferModal(discord.ui.Modal, title="تحويل بنكي"):
    def __init__(self):
        super().__init__(); self.iban = discord.ui.TextInput(label="IBAN المستلم", placeholder="SA...", required=True); self.amount = discord.ui.TextInput(label="المبلغ", placeholder="مثال: 500", required=True); self.add_item(self.iban); self.add_item(self.amount)
    async def on_submit(self, interaction):
        try: amt = int(self.amount.value)
        except: await interaction.response.send_message("❌ اكتب رقم صحيح.", ephemeral=True); return
        d = load_data(); uid = str(interaction.user.id); slot = d["active"].get(uid)
        if slot is None: await interaction.response.send_message("❌ اختر شخصية اول.", ephemeral=True); return
        sender = d["banks"].get(f"{uid}_{slot}")
        if not sender: await interaction.response.send_message("❌ ما عندك حساب بنكي.", ephemeral=True); return
        if sender.get("suspended"): await interaction.response.send_message("🔴 خدماتك موقفة.", ephemeral=True); return
        if sender["balance"] < amt: await interaction.response.send_message("❌ رصيدك ما يكفي.", ephemeral=True); return
        target_key = None; target = None
        for k, b in d["banks"].items():
            if b["iban"] == self.iban.value.strip(): target_key = k; target = b; break
        if not target: await interaction.response.send_message("❌ ما لقيت حساب بهذا الـ IBAN.", ephemeral=True); return
        if target_key == f"{uid}_{slot}": await interaction.response.send_message("❌ ما تقدر تحول لنفسك.", ephemeral=True); return
        sender["balance"] -= amt; target["balance"] += amt; save_data(d)
        await interaction.response.send_message(f"✅ حولت {money(amt)} الى `{target['iban']}`\n🏦 رصيدك الحين: {money(sender['balance'])}", ephemeral=True)
        try:
            u = await bot.fetch_user(int(target_key.split("_")[0])); await u.send(f"💸 وصلك تحويل {money(amt)} من {sender['owner_name']} - شخصية {slot}")
        except: pass

# ---------- قائمة تحكم بنك المدينة ----------
class CityBankView(discord.ui.View):
    def __init__(self): super().__init__(timeout=None)
    @discord.ui.button(label="كشف حساب", style=discord.ButtonStyle.primary, custom_id="city_statement")
    async def statement(self, interaction, button): await interaction.response.send_modal(CityStatementModal())
    @discord.ui.button(label="اضافة أموال", style=discord.ButtonStyle.success, custom_id="city_add")
    async def add(self, interaction, button): await interaction.response.send_modal(CityAddMoneyModal())
    @discord.ui.button(label="إزالة أموال", style=discord.ButtonStyle.danger, custom_id="city_remove")
    async def remove(self, interaction, button): await interaction.response.send_modal(CityRemoveMoneyModal())
    @discord.ui.button(label="توزيع راتب", style=discord.ButtonStyle.primary, custom_id="city_salary")
    async def salary(self, interaction, button): await interaction.response.send_modal(CitySalaryModal())
    @discord.ui.button(label="اعطاء قرض", style=discord.ButtonStyle.primary, custom_id="city_loan")
    async def loan(self, interaction, button): await interaction.response.send_modal(CityLoanModal())
    @discord.ui.button(label="القروض", style=discord.ButtonStyle.secondary, custom_id="city_loans")
    async def loans(self, interaction, button):
        d = load_data()
        if not d["loans"]: await interaction.response.send_message("ما فيه قروض.", ephemeral=True); return
        txt = "\n".join([f"• {l['to_name']} - {money(l['amount'])} - من {l['by']}" for l in d["loans"]])
        await interaction.response.send_message(f"📋 **القروض:**\n{txt}", ephemeral=True)
    @discord.ui.button(label="ايقاف خدمات", style=discord.ButtonStyle.danger, custom_id="city_stop")
    async def stop(self, interaction, button): await interaction.response.send_modal(CitySuspendModal(stop=True))
    @discord.ui.button(label="فتح خدمات", style=discord.ButtonStyle.success, custom_id="city_open")
    async def open_s(self, interaction, button): await interaction.response.send_modal(CitySuspendModal(stop=False))
    @discord.ui.button(label="تصفير البنوك والكاش", style=discord.ButtonStyle.danger, custom_id="city_reset")
    async def reset(self, interaction, button): await interaction.response.send_modal(CityResetModal())
    @discord.ui.button(label="اعادة الاختيار", style=discord.ButtonStyle.secondary, custom_id="city_reselect")
    async def reselect(self, interaction, button): await interaction.response.send_message("رجعت للقائمة الرئيسية لبنك المدينة:", view=CityBankView(), ephemeral=True)

class CityStatementModal(discord.ui.Modal, title="كشف حساب"):
    def __init__(self): super().__init__(); self.iban = discord.ui.TextInput(label="IBAN الحساب", placeholder="SA...", required=True); self.add_item(self.iban)
    async def on_submit(self, interaction):
        d = load_data()
        for b in d["banks"].values():
            if b["iban"] == self.iban.value.strip():
                await interaction.response.send_message(f"📄 **كشف حساب**\nالاسم: {b['owner_name']} - شخصية {b['slot']}\nIBAN: `{b['iban']}`\nالرصيد: {money(b['balance'])}", ephemeral=True); return
        await interaction.response.send_message("❌ ما لقيت حساب.", ephemeral=True)

class CityAddMoneyModal(discord.ui.Modal, title="اضافة أموال"):
    def __init__(self): super().__init__(); self.iban = discord.ui.TextInput(label="IBAN", placeholder="SA...", required=True); self.amount = discord.ui.TextInput(label="المبلغ", placeholder="مثال: 1000", required=True); self.add_item(self.iban); self.add_item(self.amount)
    async def on_submit(self, interaction):
        try: amt = int(self.amount.value)
        except: await interaction.response.send_message("❌ اكتب رقم.", ephemeral=True); return
        d = load_data()
        for b in d["banks"].values():
            if b["iban"] == self.iban.value.strip(): b["balance"] += amt; save_data(d); await interaction.response.send_message(f"✅ اضفت {money(amt)} لـ {b['owner_name']}\nالرصيد: {money(b['balance'])}", ephemeral=True); return
        await interaction.response.send_message("❌ ما لقيت حساب.", ephemeral=True)

class CityRemoveMoneyModal(discord.ui.Modal, title="إزالة أموال"):
    def __init__(self): super().__init__(); self.iban = discord.ui.TextInput(label="IBAN", placeholder="SA...", required=True); self.amount = discord.ui.TextInput(label="المبلغ", placeholder="مثال: 1000", required=True); self.add_item(self.iban); self.add_item(self.amount)
    async def on_submit(self, interaction):
        try: amt = int(self.amount.value)
        except: await interaction.response.send_message("❌ اكتب رقم.", ephemeral=True); return
        d = load_data()
        for b in d["banks"].values():
            if b["iban"] == self.iban.value.strip(): b["balance"] = max(0, b["balance"] - amt); save_data(d); await interaction.response.send_message(f"✅ شلت {money(amt)} من {b['owner_name']}\nالرصيد: {money(b['balance'])}", ephemeral=True); return
        await interaction.response.send_message("❌ ما لقيت حساب.", ephemeral=True)

class CitySalaryModal(discord.ui.Modal, title="توزيع راتب"):
    def __init__(self): super().__init__(); self.amount = discord.ui.TextInput(label="راتب كل شخصية", placeholder="مثال: 500", required=True); self.add_item(self.amount)
    async def on_submit(self, interaction):
        try: amt = int(self.amount.value)
        except: await interaction.response.send_message("❌ اكتب رقم.", ephemeral=True); return
        d = load_data(); count = 0
        for b in d["banks"].values(): b["balance"] += amt; count += 1
        save_data(d); await interaction.response.send_message(f"✅ وزعت راتب {money(amt)} على {count} حساب.", ephemeral=True)

class CityLoanModal(discord.ui.Modal, title="اعطاء قرض"):
    def __init__(self): super().__init__(); self.iban = discord.ui.TextInput(label="IBAN", placeholder="SA...", required=True); self.amount = discord.ui.TextInput(label="مبلغ القرض", placeholder="مثال: 5000", required=True); self.add_item(self.iban); self.add_item(self.amount)
    async def on_submit(self, interaction):
        try: amt = int(self.amount.value)
        except: await interaction.response.send_message("❌ اكتب رقم.", ephemeral=True); return
        d = load_data()
        for b in d["banks"].values():
            if b["iban"] == self.iban.value.strip():
                b["balance"] += amt; d["loans"].append({"to_name": b["owner_name"], "iban": b["iban"], "amount": amt, "by": interaction.user.name, "time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M")}); save_data(d)
                await interaction.response.send_message(f"✅ اعطيت قرض {money(amt)} لـ {b['owner_name']}", ephemeral=True); return
        await interaction.response.send_message("❌ ما لقيت حساب.", ephemeral=True)

class CitySuspendModal(discord.ui.Modal, title="ايقاف / فتح خدمات"):
    def __init__(self, stop=True):
        super().__init__(title="ايقاف خدمات" if stop else "فتح خدمات"); self.stop = stop; self.iban = discord.ui.TextInput(label="IBAN", placeholder="SA...", required=True); self.add_item(self.iban)
    async def on_submit(self, interaction):
        d = load_data()
        for b in d["banks"].values():
            if b["iban"] == self.iban.value.strip(): b["suspended"] = self.stop; save_data(d); await interaction.response.send_message(f"{'🔴 تم ايقاف خدمات' if self.stop else '🟢 تم فتح خدمات'} {b['owner_name']}", ephemeral=True); return
        await interaction.response.send_message("❌ ما لقيت حساب.", ephemeral=True)

class CityResetModal(discord.ui.Modal, title="تصفير البنوك والكاش"):
    def __init__(self): super().__init__(); self.confirm = discord.ui.TextInput(label="اكتب تصفير للتأكيد", placeholder="تصفير", required=True); self.add_item(self.confirm)
    async def on_submit(self, interaction):
        if self.confirm.value.strip() != "تصفير": await interaction.response.send_message("❌ اكتب تصفير بالضبط.", ephemeral=True); return
        d = load_data()
        for b in d["banks"].values(): b["balance"] = 0
        for chars in d["identities"].values():
            for c in chars: c["cash"] = 0
        d["loans"] = []; save_data(d); await interaction.response.send_message("✅ تم تصفير كل البنوك والكاش والقروض.", ephemeral=True)

@bot.event
async def on_ready():
    print(f"✅ البوت شغال: {bot.user}")
    bot.add_view(IdentityMenuView()); bot.add_view(BankMenuView()); bot.add_view(CityBankView())
    try:
        await bot.tree.sync(); print("✅ تم مزامنة أوامر السلاش")
    except Exception as e: print(f"Slash sync error: {e}")

@bot.command(name="سيتاب")
@commands.has_permissions(administrator=True)
async def setup_cmd(ctx):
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
@bot.tree.command(name="setup", description="نشر قائمتي الهويات والبنك للكل في الروم")
async def slash_setup(interaction: discord.Interaction):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ هذا الامر بس للأدمن.", ephemeral=True); return
    # رد مخفي لك انت بس، والقوائم تنرسل للكل في الروم
    await interaction.response.send_message("✅ تم نشر القوائم للكل في هذا الروم.", ephemeral=True)
    emb1 = discord.Embed(title="🪪 نظام الهويات - BLACK CITY", description="**الكل يقدر ينشئ هويته من هنا - ما يحتاج تكتب امر**\n\n**عرض هويتي** - تشوف هويتك الحالية\n**انشاء هوية** - تنشئ شخصية جديدة\n**اعادة الاختيار** - تبدل بين شخصياتك", color=0x111111)
    await interaction.channel.send(embed=emb1, view=IdentityMenuView())
    emb2 = discord.Embed(title="🏦 نظام البنك - BLACK CITY", description="**الكل يقدر يستخدم البنك من هنا - ما يحتاج تكتب امر**\n\nالبنك مربوط بالهوية!\nكل شخصية لها حساب وفلوس لحالها.\n\n**انشاء حساب بنكي** - اختر اي شخصية تربط فيها الحساب\n**عرض حسابي** - رصيد الشخصية اللي تلعب فيها الحين\n**تحويل** - حول بالـ IBAN\n**ايداع / سحب** - بين الكاش والبنك", color=0x111111)
    await interaction.channel.send(embed=emb2, view=BankMenuView())

@bot.tree.command(name="identity", description="قائمة الهويات")
async def slash_identity(interaction: discord.Interaction):
    await interaction.response.send_message("🪪 قائمة الهويات:", view=IdentityMenuView(), ephemeral=True)

@bot.tree.command(name="bank", description="قائمة البنك")
async def slash_bank(interaction: discord.Interaction):
    await interaction.response.send_message("🏦 قائمة البنك:", view=BankMenuView(), ephemeral=True)

@bot.tree.command(name="balance", description="رصيدي")
async def slash_balance(interaction: discord.Interaction):
    d = load_data(); slot = d["active"].get(str(interaction.user.id))
    if slot is None:
        await interaction.response.send_message("❌ اختر شخصية اول بـ `/identity`", ephemeral=True); return
    bank = d["banks"].get(f"{interaction.user.id}_{slot}")
    chars = d["identities"].get(str(interaction.user.id), []); ch = next((c for c in chars if c["slot"] == slot), None)
    if not bank:
        await interaction.response.send_message("❌ ما عندك حساب بنكي لهذي الشخصية.", ephemeral=True); return
    await interaction.response.send_message(f"🏦 **{ch['name']} - شخصية {slot}**\nالبنك: {money(bank['balance'])} | الكاش: {money(ch.get('cash',0))} | IBAN: `{bank['iban']}`", ephemeral=True)

@bot.tree.command(name="citybank", description="تحكم بنك المدينة")
async def slash_citybank(interaction: discord.Interaction):
    if CITY_BANK_CHANNEL_ID and interaction.channel_id != CITY_BANK_CHANNEL_ID:
        await interaction.response.send_message("❌ قائمة بنك المدينة بس في رومها الخاص.", ephemeral=True); return
    if not has_role(interaction.user, BANK_ADMIN_ROLE_ID):
        await interaction.response.send_message("❌ هذي القائمة بس للي معه رتبة بنك المدينة.", ephemeral=True); return
    emb = discord.Embed(title="🏛️ تحكم بنك المدينة - BLACK CITY", description="**خاص بإدارة بنك المدينة فقط**", color=0x8a2be2)
    await interaction.response.send_message(embed=emb, view=CityBankView(), ephemeral=True)



# ---------- ارسال رسالة للجميع بالخاص ----------
@bot.tree.command(name="broadcast", description="ارسال رسالة للكل بالخاص DM - للأدمن بس")
@discord.app_commands.describe(message="نص الرسالة اللي تبي ترسلها للكل بالخاص")
async def slash_broadcast(interaction: discord.Interaction, message: str):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ هذا الامر بس للأدمن.", ephemeral=True); return
    await interaction.response.send_message("📤 جاري ارسال الرسالة للكل بالخاص... بياخذ شوي وقت.", ephemeral=True)
    guild = interaction.guild
    sent = 0; failed = 0
    for member in guild.members:
        if member.bot:
            continue
        try:
            emb = discord.Embed(title="📩 رسالة من إدارة BLACK CITY", description=message, color=0x111111)
            emb.set_footer(text=f"من: {interaction.user.display_name} | BLACK CITY")
            await member.send(embed=emb)
            sent += 1
        except Exception:
            failed += 1
    await interaction.followup.send(f"✅ تم الارسال لـ **{sent}** شخص بالخاص.\n❌ ما قدرنا نرسل لـ **{failed}** (مقفلين الخاص).", ephemeral=True)

@bot.tree.command(name="announce", description="ارسال اعلان للكل بالخاص + في الروم - للأدمن بس")
@discord.app_commands.describe(message="نص الاعلان")
async def slash_announce(interaction: discord.Interaction, message: str):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ هذا الامر بس للأدمن.", ephemeral=True); return
    await interaction.response.send_message("📤 جاري الارسال...", ephemeral=True)
    emb = discord.Embed(title="📢 اعلان BLACK CITY", description=message, color=0x111111)
    emb.set_footer(text=f"من: {interaction.user.display_name} | BLACK CITY")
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


bot.run(TOKEN)
