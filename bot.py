import discord
from discord.ext import commands
import sqlite3
import random
import string

import os
TOKEN = os.getenv("DISCORD_TOKEN")
ROLE_VIP_ID = 123456789

intents = discord.Intents.default()
intents.members = True
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

db = sqlite3.connect("bank.db")
cur = db.cursor()
cur.execute("CREATE TABLE IF NOT EXISTS accounts (user_id INTEGER, account_num INTEGER, name TEXT, national_id TEXT, password TEXT, balance INTEGER DEFAULT 0, iban TEXT, frozen INTEGER DEFAULT 0, loan INTEGER DEFAULT 0)")
db.commit()

ACCOUNTS = {
    1: {"name": "بنك شخصية 1", "locked": False, "role": None},
    2: {"name": "بنك شخصية 2", "locked": False, "role": None},
    3: {"name": "بنك شخصية 3", "locked": True, "role": ROLE_VIP_ID},
    4: {"name": "بنك شخصية 4", "locked": True, "role": ROLE_VIP_ID},
}

def make_iban():
    return "SA" + "".join(random.choice(string.digits) for _ in range(22))

def get_account(user_id):
    cur.execute("SELECT * FROM accounts WHERE user_id=?", (user_id,))
    return cur.fetchone()

class BankModal(discord.ui.Modal, title="انشاء حساب بنكي"):
    def __init__(self, account_num):
        super().__init__()
        self.account_num = account_num
        self.add_item(discord.ui.TextInput(label="الاسم", placeholder="اكتب اسمك الكامل", max_length=30))
        self.add_item(discord.ui.TextInput(label="رقم الهوية", placeholder="10xxxxxxxx", max_length=10, min_length=10))
        self.add_item(discord.ui.TextInput(label="كلمة المرور", placeholder="4 ارقام على الاقل", max_length=10))
        self.add_item(discord.ui.TextInput(label="تأكيد كلمة المرور", placeholder="اكتبها مرة ثانية", max_length=10))
    async def on_submit(self, interaction: discord.Interaction):
        name = self.children[0].value
        nid = self.children[1].value
        pw = self.children[2].value
        pw2 = self.children[3].value
        if pw != pw2:
            await interaction.response.send_message("❌ كلمة المرور مو متطابقة!", ephemeral=True)
            return
        if not nid.isdigit():
            await interaction.response.send_message("❌ رقم الهوية لازم ارقام بس!", ephemeral=True)
            return
        iban = make_iban()
        cur.execute("INSERT INTO accounts VALUES (?,?,?,?,?,0,?,0,0)", (interaction.user.id, self.account_num, name, nid, pw, iban))
        db.commit()
        embed = discord.Embed(title="✅ تم انشاء حسابك!", color=0x7b2ff7)
        embed.add_field(name="نوع الحساب", value=ACCOUNTS[self.account_num]["name"], inline=False)
        embed.add_field(name="الاسم", value=name, inline=False)
        embed.add_field(name="رقم الايبان", value=iban, inline=False)
        await interaction.response.send_message(embed=embed, ephemeral=True)
        try:
            dm = discord.Embed(title="🏦 معلومات حسابك البنكي - سري", color=0x7b2ff7)
            dm.add_field(name="الايبان الخاص بك", value=f"`{iban}`", inline=False)
            dm.add_field(name="الرصيد", value="0 ريال", inline=False)
            dm.add_field(name="تنبيه", value="لا تشارك الايبان مع احد الا اذا تبي يحول لك", inline=False)
            await interaction.user.send(embed=dm)
        except:
            pass

class LoginModal(discord.ui.Modal, title="دخول حسابك"):
    def __init__(self):
        super().__init__()
        self.add_item(discord.ui.TextInput(label="رقم الهوية", max_length=10))
        self.add_item(discord.ui.TextInput(label="كلمة المرور", max_length=10))
    async def on_submit(self, interaction: discord.Interaction):
        nid = self.children[0].value
        pw = self.children[1].value
        cur.execute("SELECT * FROM accounts WHERE user_id=? AND national_id=? AND password=?", (interaction.user.id, nid, pw))
        acc = cur.fetchone()
        if not acc:
            await interaction.response.send_message("❌ الهوية او كلمة المرور غلط!", ephemeral=True)
            return
        if acc[7] == 1:
            await interaction.response.send_message("⛔ خدماتك موقوفة! تواصل مع الادارة", ephemeral=True)
            return
        embed = discord.Embed(title=f"🏦 مرحبا {acc[2]}", color=0x00ff00)
        embed.add_field(name="الرصيد", value=f"{acc[5]} ريال", inline=True)
        embed.add_field(name="الايبان", value=acc[6], inline=False)
        embed.add_field(name="القرض", value=f"{acc[8]} ريال", inline=True)
        await interaction.response.send_message(embed=embed, ephemeral=True)
        try:
            alert = discord.Embed(title="⚠️ تنبيه دخول", description="هناك شخص دخل حسابك البنكي الان\nاذا لم يكن انت، بلغ الادارة فورا!", color=0xff0000)
            await interaction.user.send(embed=alert)
        except:
            pass

class TransferModal(discord.ui.Modal, title="تحويل اموال"):
    def __init__(self):
        super().__init__()
        self.add_item(discord.ui.TextInput(label="اسمك", placeholder="اكتب اسمك", max_length=30))
        self.add_item(discord.ui.TextInput(label="اسم اللي بتحول له", placeholder="اسم المستلم", max_length=30))
        self.add_item(discord.ui.TextInput(label="رقم الايبان للمستلم", placeholder="SA......................", max_length=24))
        self.add_item(discord.ui.TextInput(label="المبلغ", placeholder="مثال: 1000", max_length=10))
        self.add_item(discord.ui.TextInput(label="الغرض من التحويل", placeholder="مثال: سلف، شراء سيارة", max_length=50))
    async def on_submit(self, interaction: discord.Interaction):
        my_name = self.children[0].value
        to_name = self.children[1].value
        to_iban = self.children[2].value.strip()
        try:
            amount = int(self.children[3].value)
        except:
            await interaction.response.send_message("❌ المبلغ لازم يكون رقم!", ephemeral=True)
            return
        reason = self.children[4].value
        my_acc = get_account(interaction.user.id)
        if not my_acc:
            await interaction.response.send_message("❌ ما عندك حساب! اكتب !بنك وسو حساب", ephemeral=True)
            return
        if my_acc[7] == 1:
            await interaction.response.send_message("⛔ خدماتك موقوفة!", ephemeral=True)
            return
        if my_acc[5] < amount:
            await interaction.response.send_message("❌ رصيدك ما يكفي!", ephemeral=True)
            return
        cur.execute("SELECT * FROM accounts WHERE iban=? AND name=?", (to_iban, to_name))
        target = cur.fetchone()
        if not target:
            await interaction.response.send_message("❌ الايبان او الاسم غلط! تأكد من ايبان خويك", ephemeral=True)
            return
        if target[7] == 1:
            await interaction.response.send_message("⛔ حساب المستلم موقوف!", ephemeral=True)
            return
        cur.execute("UPDATE accounts SET balance=balance-? WHERE user_id=?", (amount, interaction.user.id))
        cur.execute("UPDATE accounts SET balance=balance+? WHERE iban=?", (amount, to_iban))
        db.commit()
        await interaction.response.send_message(f"✅ تم تحويل {amount} ريال الى {to_name} بنجاح!", ephemeral=True)
        try:
            sender_dm = discord.Embed(title="💸 تم التحويل", description=f"حولت {amount} ريال الى {to_name}\nالغرض: {reason}\nرصيدك الجديد: {my_acc[5]-amount} ريال", color=0xffa500)
            await interaction.user.send(embed=sender_dm)
            target_user = await bot.fetch_user(target[0])
            receiver_dm = discord.Embed(title="💰 وصلك تحويل!", description=f"تم التحويل من: **{my_name}**\nالمبلغ: **{amount} ريال**\nالغرض من التحويل: **{reason}**\nرصيدك الجديد: **{target[5]+amount} ريال**", color=0x00ff00)
            await target_user.send(embed=receiver_dm)
        except:
            pass

class BankView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        for num, info in ACCOUNTS.items():
            btn = discord.ui.Button(label=f"{info['name']} 🏦", style=discord.ButtonStyle.primary, custom_id=f"bank_{num}")
            async def callback(interaction, n=num):
                member = interaction.user
                cur.execute("SELECT * FROM accounts WHERE user_id=? AND account_num=?", (member.id, n))
                has = cur.fetchone()
                if has:
                    await interaction.response.send_message("✅ عندك هذا الحساب already!", ephemeral=True)
                    return
                has_role = True
                if ACCOUNTS[n]["role"]:
                    has_role = any(r.id == ACCOUNTS[n]["role"] for r in member.roles) if hasattr(member, 'roles') else False
                if ACCOUNTS[n]["locked"] and not has_role:
                    await interaction.response.send_message("🔒 هذا الحساب مقفل - لازم رتبة VIP", ephemeral=True)
                    return
                await interaction.response.send_modal(BankModal(n))
            btn.callback = callback
            self.add_item(btn)
        login_btn = discord.ui.Button(label="🔑 دخول حسابي", style=discord.ButtonStyle.success, custom_id="login_btn")
        async def login_cb(interaction):
            await interaction.response.send_modal(LoginModal())
        login_btn.callback = login_cb
        self.add_item(login_btn)
        trans_btn = discord.ui.Button(label="💸 تحويل", style=discord.ButtonStyle.secondary, custom_id="transfer_btn")
        async def trans_cb(interaction):
            await interaction.response.send_modal(TransferModal())
        trans_btn.callback = trans_cb
        self.add_item(trans_btn)

@bot.command()
async def بنك(ctx):
    embed = discord.Embed(title="🏦 بنك Black City", description="انشئ حسابك، او ادخل، او حول فلوس", color=0x7b2ff7)
    await ctx.send(embed=embed, view=BankView())

@bot.command()
async def سيتاب(ctx):
    if not ctx.author.guild_permissions.administrator:
        await ctx.send("❌ السيتاب للادمن بس!")
        return
    embed = discord.Embed(title="🏦 بنك Black City", description="**اهلا بك في بنك المدينة**\n\nاختر الخدمة اللي تبيها من الازرار تحت 👇\n\n🏦 انشاء حساب بنكي\n🔑 دخول لحسابك\n💸 تحويل اموال", color=0x7b2ff7)
    embed.set_footer(text="Black City Bank | جميع حقوقك محفوظة")
    await ctx.send(embed=embed, view=BankView())
    await ctx.send("✅ تم انشاء قائمة البنك بنجاح!")

def is_admin(ctx):
    return ctx.author.guild_permissions.administrator

@bot.command()
async def اضافة_اموال(ctx, member: discord.Member, amount: int):
    if not is_admin(ctx):
        await ctx.send("❌ للادمن بس!")
        return
    cur.execute("UPDATE accounts SET balance=balance+? WHERE user_id=?", (amount, member.id))
    db.commit()
    await ctx.send(f"✅ تم اضافة {amount} ريال لـ {member.mention}")
    try:
        await member.send(f"💰 تم اضافة {amount} ريال لحسابك البنكي من قبل الادارة")
    except:
        pass

@bot.command()
async def اخذ_اموال(ctx, member: discord.Member, amount: int):
    if not is_admin(ctx):
        return
    cur.execute("UPDATE accounts SET balance=balance-? WHERE user_id=?", (amount, member.id))
    db.commit()
    await ctx.send(f"✅ تم اخذ {amount} ريال من {member.mention}")

@bot.command()
async def قرض(ctx, member: discord.Member, amount: int):
    if not is_admin(ctx):
        return
    cur.execute("UPDATE accounts SET balance=balance+?, loan=loan+? WHERE user_id=?", (amount, amount, member.id))
    db.commit()
    await ctx.send(f"✅ تم اعطاء قرض {amount} ريال لـ {member.mention}")
    try:
        await member.send(f"🏦 تم اعطاءك قرض بقيمة {amount} ريال")
    except:
        pass

@bot.command()
async def ايقاف(ctx, member: discord.Member):
    if not is_admin(ctx):
        return
    cur.execute("UPDATE accounts SET frozen=1 WHERE user_id=?", (member.id,))
    db.commit()
    await ctx.send(f"⛔ تم ايقاف خدمات {member.mention}")
    try:
        await member.send("⛔ تم ايقاف خدمات حسابك البنكي، تواصل مع الادارة")
    except:
        pass

@bot.command()
async def فك_ايقاف(ctx, member: discord.Member):
    if not is_admin(ctx):
        return
    cur.execute("UPDATE accounts SET frozen=0 WHERE user_id=?", (member.id,))
    db.commit()
    await ctx.send(f"✅ تم فك ايقاف خدمات {member.mention}")

@bot.command()
async def استعلام(ctx, member: discord.Member):
    if not is_admin(ctx):
        return
    acc = get_account(member.id)
    if not acc:
        await ctx.send("❌ ما عنده حساب!")
        return
    embed = discord.Embed(title=f"🏦 معلومات بنك {acc[2]}", color=0x7b2ff7)
    embed.add_field(name="الاسم", value=acc[2], inline=False)
    embed.add_field(name="الهوية", value=acc[3], inline=False)
    embed.add_field(name="الايبان", value=acc[6], inline=False)
    embed.add_field(name="الرصيد", value=f"{acc[5]} ريال", inline=True)
    embed.add_field(name="القرض", value=f"{acc[8]} ريال", inline=True)
    embed.add_field(name="الحالة", value="⛔ موقوف" if acc[7]==1 else "✅ شغال", inline=True)
    await ctx.send(embed=embed)

@bot.event
async def on_ready():
    print(f"البوت شغال {bot.user}")

bot.run(TOKEN)
