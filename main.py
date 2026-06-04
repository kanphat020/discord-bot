import discord

from discord.ext import commands
from discord import app_commands
import random
import json
import datetime
from pathlib import Path

TOKEN = "ใส่_TOKEN_ของคุณ_ตรงนี้"
DATA_FILE = "points.json"

SYMBOLS = ["💎", "7️⃣", "🍒", "⭐", "🍋", "🍊", "🍇", "🔔"]
WEIGHTS  = [  1,    3,    6,    8,   10,   12,   14,   16]
PAYOUTS  = {"💎":50,"7️⃣":20,"🍒":10,"⭐":8,"🍋":5,"🍊":3,"🍇":2,"🔔":2}
STARTING_POINTS = 1000
DAILY_BONUS = 500
LOAN_INTEREST = 1.3

def load_data():
    if Path(DATA_FILE).exists():
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def get_user(data, user_id):
    if user_id not in data:
        data[user_id] = {
            "points": STARTING_POINTS,
            "bank": 0,
            "total_spins": 0,
            "total_won": 0,
            "total_lost": 0,
            "loan": 0,
            "last_daily": None,
            "last_work": None,
            "daily_streak": 0,
        }
    # เพิ่ม field ใหม่ให้ user เก่า
    user = data[user_id]
    for key, default in [("bank",0),("loan",0),("total_lost",0),("daily_streak",0),("last_work",None)]:
        if key not in user:
            user[key] = default
    return user

def spin_reel():
    return random.choices(SYMBOLS, weights=WEIGHTS, k=1)[0]

def calculate_win(reels, bet):
    a, b, c = reels
    if a == b == c:
        mult = PAYOUTS[a]
        if mult >= 50:
            label = f"💎 JACKPOT!! × {mult}"
        elif mult >= 10:
            label = f"🎉 BIG WIN! × {mult}"
        else:
            label = f"✨ สามตัวเหมือน × {mult}"
        return int(bet * mult), label
    elif a == b or b == c or a == c:
        return int(bet * 1.5), "👍 คู่! × 1.5"
    return 0, "โดนแดก🫂"

intents = discord.Intents.default()
intents.message_content = True
intents.members = True
intents.guilds = True
intents.bans = True
bot = commands.Bot(command_prefix="!", intents=intents)

@bot.event
async def on_ready():
    await bot.tree.sync()
    print(f"✅ บอทพร้อมแล้ว! Login as {bot.user}")

# ==================== HELP ====================

@bot.tree.command(name="help", description="📖 ดูคำสั่งทั้งหมด")
async def slash_help(interaction: discord.Interaction):
    embed = discord.Embed(title="📖 คำสั่งทั้งหมด", color=0xFFD700)
    embed.description = (
        "**🎰 สล็อต & เกมเดี่ยว**\n"
        "`/spin <แต้ม>` — ปั่นสล็อต\n"
        "`/gamble <แต้ม>` — เดิมพัน 50/50\n"
        "`/coinflip <แต้ม> <หัว/ก้อย>` — โยนเหรียญ\n"
        "`/dice <แต้ม> <1-6>` — ทอยลูกเต๋า\n"
        "`/blackjack <แต้ม>` — ไพ่ 21\n"
        "`/roulette <แต้ม> <สี>` — รูเล็ต\n\n"
        "**👥 เกมหลายคน (ต้องยืนยันก่อนเล่น)**\n"
        "`/duel @คน <แต้ม>` — ดวล 1v1\n"
        "`/rps @คน <แต้ม>` — เป่ายิ้งฉุบ 1v1\n"
        "`/race <แต้ม> @p2 @p3 @p4` — แข่งม้า winner takes all\n"
        "`/bomb <แต้ม> @p2 @p3 @p4` — ส่งระเบิด ใครโดนจ่ายให้คนอื่น 💣\n\n"
        "**💰 เศรษฐกิจ**\n"
        "`/work` — ทำงานรับแต้ม (cooldown 1 ชม.)\n"
        "`/joblist` — ดูรายการงานทั้งหมด\n"
        "`/daily` — รับแต้มฟรีรายวัน\n"
        "`/rob @คน` — ปล้นแต้มเพื่อน\n"
        "`/gift @คน <แต้ม>` — โอนแต้มให้เพื่อน\n"
        "`/bank <ฝาก/ถอน> <แต้ม>` — ธนาคาร\n"
        "`/loan <แต้ม>` — กู้แต้ม (ดอกเบี้ย 30%)\n"
        "`/payback` — ชำระหนี้\n\n"
        "**📊 สถิติ**\n"
        "`/points` — ดูแต้มของตัวเอง\n"
        "`/profile` — ดูโปรไฟล์ครบ\n"
        "`/leaderboard` — อันดับแต้มสูงสุด\n"
        "`/topwins` — อันดับชนะสูงสุด\n"
        "`/paytable` — อัตราจ่ายสล็อต\n\n"
        "**🔇 ไมค์ (Admin)**\n"
        "`/mute @คน` — ปิดไมค์คนเดียว\n"
        "`/unmute @คน` — เปิดไมค์คนเดียว\n"
        "`/muteall` — ปิดไมค์ทุกคนในห้องเสียง\n"
        "`/unmuteall` — เปิดไมค์ทุกคนในห้องเสียง\n\n"
        "**🛡️ ความปลอดภัย (Admin)**\n"
        "`/lockdown` — ล็อกทุกห้องฉุกเฉิน\n"
        "`/unlock` — ปลดล็อกทุกห้อง\n"
        "`/ban @คน` — แบนสมาชิก\n"
        "`/kick @คน` — เตะสมาชิก\n"
        "`/timeout @คน <นาที>` — timeout สมาชิก\n\n"
        "**🤖 ระบบอัตโนมัติ**\n"
        "🚨 Anti-Raid — คนเข้าเกิน 5 คนใน 10 วิ → Lockdown\n"
        "🔇 Anti-Spam — ส่งข้อความเกิน 5 ครั้งใน 5 วิ → Timeout\n"
        "🔁 Anti-Duplicate — ส่งข้อความซ้ำ 3 ครั้ง → ลบ+เตือน\n"
        "🔗 Anti-Invite — ลบ invite link อัตโนมัติ\n"
        "⚠️ บัญชีอายุน้อยกว่า 7 วัน → แจ้งเตือน"
    )
    embed.set_footer(text="สนุกนะ! 🎉 | ต้องสร้างห้อง security-log ด้วยนะ!")
    await interaction.response.send_message(embed=embed)

# ==================== SPIN ====================

@bot.tree.command(name="spin", description="🎰 ปั่นสล็อต!")
@app_commands.describe(bet="จำนวนแต้มที่เดิมพัน (ขั้นต่ำ 10)")
async def slash_spin(interaction: discord.Interaction, bet: int = 10):
    data = load_data()
    uid = str(interaction.user.id)
    user = get_user(data, uid)
    if bet < 10:
        await interaction.response.send_message("❌ เดิมพันขั้นต่ำ 10 แต้ม!", ephemeral=True)
        return
    if bet > user["points"]:
        await interaction.response.send_message(f"❌ แต้มไม่พอ! มี {user['points']:,} แต้ม", ephemeral=True)
        return
    reels = [spin_reel() for _ in range(3)]
    win_amount, result_label = calculate_win(reels, bet)
    user["points"] -= bet
    user["points"] += win_amount
    user["total_spins"] += 1
    if win_amount > 0:
        user["total_won"] += win_amount
    else:
        user["total_lost"] += bet
    save_data(data)
    reel_display = " | ".join(reels)
    color = 0xFFD700 if win_amount > 0 else 0x555555
    embed = discord.Embed(color=color)
    embed.set_author(name=f"{interaction.user.display_name} ปั่นสล็อต!", icon_url=interaction.user.display_avatar.url)
    embed.add_field(name="🎰 ผลการปั่น", value=f"## {reel_display}", inline=False)
    embed.add_field(name="ผล", value=result_label, inline=True)
    embed.add_field(name="เดิมพัน", value=f"{bet:,} แต้ม", inline=True)
    if win_amount > 0:
        embed.add_field(name="ได้รับ", value=f"**+{win_amount:,}** แต้ม 🎉", inline=True)
    else:
        embed.add_field(name="เสีย", value=f"**-{bet:,}** แต้ม", inline=True)
    embed.set_footer(text=f"แต้มคงเหลือ: {user['points']:,} แต้ม | ปั่นไปแล้ว {user['total_spins']:,} ครั้ง")
    if win_amount >= bet * 20:
        embed.title = "🏆 JACKPOT!! 🏆"
    elif win_amount > 0:
        embed.title = "✨ ชนะ!"
    await interaction.response.send_message(embed=embed)

# ==================== GAMBLE ====================

@bot.tree.command(name="gamble", description="🎲 เดิมพัน 50/50!")
@app_commands.describe(bet="จำนวนแต้มที่เดิมพัน")
async def slash_gamble(interaction: discord.Interaction, bet: int):
    data = load_data()
    uid = str(interaction.user.id)
    user = get_user(data, uid)
    if bet < 10:
        await interaction.response.send_message("❌ เดิมพันขั้นต่ำ 10 แต้ม!", ephemeral=True)
        return
    if bet > user["points"]:
        await interaction.response.send_message(f"❌ แต้มไม่พอ! มี {user['points']:,} แต้ม", ephemeral=True)
        return
    win = random.random() < 0.5
    if win:
        user["points"] += bet
        user["total_won"] += bet
        result = f"✅ ชนะ! **+{bet:,}** แต้ม 🎉"
        color = 0x00FF88
    else:
        user["points"] -= bet
        user["total_lost"] += bet
        result = f"โดนแดก🫂 **-{bet:,}** แต้ม"
        color = 0xFF5555
    save_data(data)
    embed = discord.Embed(title="🎲 Gamble", description=result, color=color)
    embed.set_footer(text=f"แต้มคงเหลือ: {user['points']:,} แต้ม")
    await interaction.response.send_message(embed=embed)

# ==================== COINFLIP ====================

@bot.tree.command(name="coinflip", description="🪙 โยนเหรียญ!")
@app_commands.describe(bet="จำนวนแต้ม", choice="หัว หรือ ก้อย")
@app_commands.choices(choice=[
    app_commands.Choice(name="หัว", value="หัว"),
    app_commands.Choice(name="ก้อย", value="ก้อย"),
])
async def slash_coinflip(interaction: discord.Interaction, bet: int, choice: str):
    data = load_data()
    uid = str(interaction.user.id)
    user = get_user(data, uid)
    if bet < 10:
        await interaction.response.send_message("❌ เดิมพันขั้นต่ำ 10 แต้ม!", ephemeral=True)
        return
    if bet > user["points"]:
        await interaction.response.send_message(f"❌ แต้มไม่พอ! มี {user['points']:,} แต้ม", ephemeral=True)
        return
    result = random.choice(["หัว", "ก้อย"])
    win = result == choice
    if win:
        user["points"] += bet
        user["total_won"] += bet
        desc = f"🪙 ออก **{result}** — ถูก! **+{bet:,}** แต้ม 🎉"
        color = 0x00FF88
    else:
        user["points"] -= bet
        user["total_lost"] += bet
        desc = f"🪙 ออก **{result}** — โดนแดก🫂 **-{bet:,}** แต้ม"
        color = 0xFF5555
    save_data(data)
    embed = discord.Embed(title="🪙 Coin Flip", description=desc, color=color)
    embed.set_footer(text=f"แต้มคงเหลือ: {user['points']:,} แต้ม")
    await interaction.response.send_message(embed=embed)

# ==================== DICE ====================

@bot.tree.command(name="dice", description="🎲 ทอยลูกเต๋า!")
@app_commands.describe(bet="จำนวนแต้ม", guess="เดาเลข 1-6")
async def slash_dice(interaction: discord.Interaction, bet: int, guess: int):
    data = load_data()
    uid = str(interaction.user.id)
    user = get_user(data, uid)
    if bet < 10:
        await interaction.response.send_message("❌ เดิมพันขั้นต่ำ 10 แต้ม!", ephemeral=True)
        return
    if bet > user["points"]:
        await interaction.response.send_message(f"❌ แต้มไม่พอ!", ephemeral=True)
        return
    if guess < 1 or guess > 6:
        await interaction.response.send_message("❌ เดาเลข 1-6 เท่านั้น!", ephemeral=True)
        return
    result = random.randint(1, 6)
    dice_faces = ["", "1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣"]
    win = result == guess
    if win:
        prize = bet * 5
        user["points"] += prize
        user["total_won"] += prize
        desc = f"{dice_faces[result]} ออก **{result}** — ถูก! **+{prize:,}** แต้ม 🎉 (× 5)"
        color = 0x00FF88
    else:
        user["points"] -= bet
        user["total_lost"] += bet
        desc = f"{dice_faces[result]} ออก **{result}** — โดนแดก🫂 **-{bet:,}** แต้ม"
        color = 0xFF5555
    save_data(data)
    embed = discord.Embed(title="🎲 Dice", description=desc, color=color)
    embed.set_footer(text=f"แต้มคงเหลือ: {user['points']:,} แต้ม | ทายถูก = × 5")
    await interaction.response.send_message(embed=embed)

# ==================== BLACKJACK ====================

def card_value(card):
    if card in ["J", "Q", "K"]:
        return 10
    if card == "A":
        return 11
    return int(card)

def hand_total(hand):
    total = sum(card_value(c) for c in hand)
    aces = hand.count("A")
    while total > 21 and aces:
        total -= 10
        aces -= 1
    return total

def draw_card():
    cards = ["A","2","3","4","5","6","7","8","9","10","J","Q","K"]
    weights = [4,4,4,4,4,4,4,4,4,16,4,4,4]
    return random.choices(cards, weights=weights, k=1)[0]

def format_hand(hand):
    return " ".join(hand) + f" (รวม {hand_total(hand)})"

@bot.tree.command(name="blackjack", description="🃏 เล่นไพ่ 21!")
@app_commands.describe(bet="จำนวนแต้มที่เดิมพัน")
async def slash_blackjack(interaction: discord.Interaction, bet: int):
    data = load_data()
    uid = str(interaction.user.id)
    user = get_user(data, uid)
    if bet < 10:
        await interaction.response.send_message("❌ เดิมพันขั้นต่ำ 10 แต้ม!", ephemeral=True)
        return
    if bet > user["points"]:
        await interaction.response.send_message(f"❌ แต้มไม่พอ! มี {user['points']:,} แต้ม", ephemeral=True)
        return

    player = [draw_card(), draw_card()]
    dealer = [draw_card(), draw_card()]

    # ดีลเลอร์จั่วถ้า < 17
    while hand_total(dealer) < 17:
        dealer.append(draw_card())

    p_total = hand_total(player)
    d_total = hand_total(dealer)

    if p_total > 21:
        outcome = "bust"
    elif d_total > 21 or p_total > d_total:
        outcome = "win"
    elif p_total == d_total:
        outcome = "draw"
    else:
        outcome = "lose"

    if outcome == "win":
        prize = bet * 2
        user["points"] += bet
        user["total_won"] += prize
        desc = f"✅ ชนะ! **+{bet:,}** แต้ม 🎉"
        color = 0x00FF88
    elif outcome == "draw":
        desc = "🤝 เสมอ! คืนแต้มเดิมพัน"
        color = 0xAAAAAA
    elif outcome == "bust":
        user["points"] -= bet
        user["total_lost"] += bet
        desc = f"💥 Bust! เกิน 21 โดนแดก🫂 **-{bet:,}** แต้ม"
        color = 0xFF5555
    else:
        user["points"] -= bet
        user["total_lost"] += bet
        desc = f"โดนแดก🫂 แพ้! **-{bet:,}** แต้ม"
        color = 0xFF5555

    save_data(data)
    embed = discord.Embed(title="🃏 Blackjack", description=desc, color=color)
    embed.add_field(name="🧑 มือของคุณ", value=format_hand(player), inline=False)
    embed.add_field(name="🤖 มือดีลเลอร์", value=format_hand(dealer), inline=False)
    embed.set_footer(text=f"แต้มคงเหลือ: {user['points']:,} แต้ม")
    await interaction.response.send_message(embed=embed)

# ==================== ROULETTE ====================

@bot.tree.command(name="roulette", description="🎡 รูเล็ต!")
@app_commands.describe(bet="จำนวนแต้ม", color="แดง ดำ หรือ เขียว")
@app_commands.choices(color=[
    app_commands.Choice(name="🔴 แดง (× 2)", value="แดง"),
    app_commands.Choice(name="⚫ ดำ (× 2)", value="ดำ"),
    app_commands.Choice(name="🟢 เขียว (× 14)", value="เขียว"),
])
async def slash_roulette(interaction: discord.Interaction, bet: int, color: str):
    data = load_data()
    uid = str(interaction.user.id)
    user = get_user(data, uid)
    if bet < 10:
        await interaction.response.send_message("❌ เดิมพันขั้นต่ำ 10 แต้ม!", ephemeral=True)
        return
    if bet > user["points"]:
        await interaction.response.send_message(f"❌ แต้มไม่พอ!", ephemeral=True)
        return

    # 18 แดง 18 ดำ 2 เขียว
    outcomes = ["แดง"] * 18 + ["ดำ"] * 18 + ["เขียว"] * 2
    result = random.choice(outcomes)
    emoji = {"แดง": "🔴", "ดำ": "⚫", "เขียว": "🟢"}
    mult = {"แดง": 2, "ดำ": 2, "เขียว": 14}

    if result == color:
        prize = bet * mult[result]
        user["points"] += prize - bet
        user["total_won"] += prize
        desc = f"{emoji[result]} ออก **{result}** — ชนะ! **+{prize - bet:,}** แต้ม 🎉 (× {mult[result]})"
        color_hex = 0x00FF88
    else:
        user["points"] -= bet
        user["total_lost"] += bet
        desc = f"{emoji[result]} ออก **{result}** — โดนแดก🫂 **-{bet:,}** แต้ม"
        color_hex = 0xFF5555

    save_data(data)
    embed = discord.Embed(title="🎡 Roulette", description=desc, color=color_hex)
    embed.set_footer(text=f"แต้มคงเหลือ: {user['points']:,} แต้ม")
    await interaction.response.send_message(embed=embed)

# ==================== BANK ====================

@bot.tree.command(name="bank", description="🏦 ฝาก/ถอนแต้มธนาคาร (กันโดนปล้น)")
@app_commands.describe(action="ฝาก หรือ ถอน", amount="จำนวนแต้ม")
@app_commands.choices(action=[
    app_commands.Choice(name="ฝาก", value="ฝาก"),
    app_commands.Choice(name="ถอน", value="ถอน"),
])
async def slash_bank(interaction: discord.Interaction, action: str, amount: int):
    data = load_data()
    uid = str(interaction.user.id)
    user = get_user(data, uid)
    if amount <= 0:
        await interaction.response.send_message("❌ ใส่จำนวนมากกว่า 0!", ephemeral=True)
        return

    if action == "ฝาก":
        if amount > user["points"]:
            await interaction.response.send_message(f"❌ แต้มไม่พอ! มี {user['points']:,} แต้ม", ephemeral=True)
            return
        user["points"] -= amount
        user["bank"] += amount
        desc = f"✅ ฝาก **{amount:,}** แต้มเข้าธนาคารแล้ว!\n🏦 ในธนาคาร: **{user['bank']:,}** แต้ม"
        color = 0x00FF88
    else:
        if amount > user["bank"]:
            await interaction.response.send_message(f"❌ ในธนาคารมีแค่ {user['bank']:,} แต้ม", ephemeral=True)
            return
        user["bank"] -= amount
        user["points"] += amount
        desc = f"✅ ถอน **{amount:,}** แต้มจากธนาคารแล้ว!\n💰 ในมือ: **{user['points']:,}** แต้ม"
        color = 0x00CFFF

    save_data(data)
    embed = discord.Embed(title="🏦 ธนาคาร", description=desc, color=color)
    embed.add_field(name="💰 แต้มในมือ", value=f"{user['points']:,}", inline=True)
    embed.add_field(name="🏦 ในธนาคาร", value=f"{user['bank']:,}", inline=True)
    await interaction.response.send_message(embed=embed)

# ==================== LOAN ====================

@bot.tree.command(name="loan", description="💳 กู้แต้ม (ดอกเบี้ย 30%)")
@app_commands.describe(amount="จำนวนแต้มที่จะกู้ (พิมพ์ 0 เพื่อดูหนี้ / ชำระหนี้)")
async def slash_loan(interaction: discord.Interaction, amount: int):
    data = load_data()
    uid = str(interaction.user.id)
    user = get_user(data, uid)

    # ดูหนี้
    if amount == 0:
        if user["loan"] == 0:
            await interaction.response.send_message("✅ ตอนนี้ไม่มีหนี้อยู่!", ephemeral=True)
        else:
            embed = discord.Embed(title="💳 หนี้คงเหลือ", description=f"ต้องชำระ **{user['loan']:,}** แต้ม\nใช้ `/payback` เพื่อชำระหนี้", color=0xFF5555)
            await interaction.response.send_message(embed=embed, ephemeral=True)
        return

    if user["loan"] > 0:
        await interaction.response.send_message(f"❌ ยังมีหนี้อยู่ {user['loan']:,} แต้ม ชำระก่อนนะ! ใช้ `/payback`", ephemeral=True)
        return
    if amount < 100:
        await interaction.response.send_message("❌ กู้ขั้นต่ำ 100 แต้ม!", ephemeral=True)
        return
    if amount > 5000:
        await interaction.response.send_message("❌ กู้ได้สูงสุด 5,000 แต้ม!", ephemeral=True)
        return

    debt = int(amount * LOAN_INTEREST)
    user["points"] += amount
    user["loan"] = debt
    save_data(data)

    embed = discord.Embed(title="💳 กู้แต้มสำเร็จ!", color=0xFFAA00)
    embed.description = f"ได้รับ **{amount:,}** แต้ม\nต้องคืน **{debt:,}** แต้ม (รวมดอกเบี้ย 30%)"
    embed.set_footer(text="ใช้ /payback เพื่อชำระหนี้")
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="payback", description="💳 ชำระหนี้")
async def slash_payback(interaction: discord.Interaction):
    data = load_data()
    uid = str(interaction.user.id)
    user = get_user(data, uid)

    if user["loan"] == 0:
        await interaction.response.send_message("✅ ไม่มีหนี้อยู่แล้ว!", ephemeral=True)
        return
    if user["points"] < user["loan"]:
        await interaction.response.send_message(f"❌ แต้มไม่พอชำระหนี้! ต้องการ {user['loan']:,} แต้ม แต่มีแค่ {user['points']:,} แต้ม", ephemeral=True)
        return

    debt = user["loan"]
    user["points"] -= debt
    user["loan"] = 0
    save_data(data)

    embed = discord.Embed(title="✅ ชำระหนี้สำเร็จ!", description=f"ชำระ **{debt:,}** แต้มแล้ว!\nแต้มคงเหลือ: **{user['points']:,}** แต้ม", color=0x00FF88)
    await interaction.response.send_message(embed=embed)

# ==================== POINTS ====================

@bot.tree.command(name="points", description="💰 ดูแต้มของคุณ")
async def slash_points(interaction: discord.Interaction):
    data = load_data()
    uid = str(interaction.user.id)
    user = get_user(data, uid)
    save_data(data)
    embed = discord.Embed(title="💰 แต้มของคุณ", color=0xFFD700)
    embed.set_author(name=interaction.user.display_name, icon_url=interaction.user.display_avatar.url)
    embed.add_field(name="💰 ในมือ", value=f"**{user['points']:,}** แต้ม", inline=True)
    embed.add_field(name="🏦 ในธนาคาร", value=f"**{user['bank']:,}** แต้ม", inline=True)
    embed.add_field(name="💳 หนี้", value=f"**{user['loan']:,}** แต้ม", inline=True)
    await interaction.response.send_message(embed=embed)

# ==================== PROFILE ====================

@bot.tree.command(name="profile", description="📊 ดูโปรไฟล์ครบ")
async def slash_profile(interaction: discord.Interaction):
    data = load_data()
    uid = str(interaction.user.id)
    user = get_user(data, uid)
    save_data(data)

    total = user["total_won"] + user["total_lost"]
    winrate = f"{(user['total_won'] / total * 100):.1f}%" if total > 0 else "N/A"

    embed = discord.Embed(title=f"📊 โปรไฟล์ของ {interaction.user.display_name}", color=0x7289DA)
    embed.set_thumbnail(url=interaction.user.display_avatar.url)
    embed.add_field(name="💰 แต้มในมือ", value=f"{user['points']:,}", inline=True)
    embed.add_field(name="🏦 ในธนาคาร", value=f"{user['bank']:,}", inline=True)
    embed.add_field(name="💳 หนี้", value=f"{user['loan']:,}", inline=True)
    embed.add_field(name="🎰 ปั่นทั้งหมด", value=f"{user['total_spins']:,} ครั้ง", inline=True)
    embed.add_field(name="✅ ชนะทั้งหมด", value=f"{user['total_won']:,} แต้ม", inline=True)
    embed.add_field(name="❌ เสียทั้งหมด", value=f"{user['total_lost']:,} แต้ม", inline=True)
    embed.add_field(name="📈 Win Rate", value=winrate, inline=True)
    embed.add_field(name="🔥 Daily Streak", value=f"{user['daily_streak']} วัน", inline=True)
    await interaction.response.send_message(embed=embed)

# ==================== DAILY ====================

@bot.tree.command(name="daily", description="🎁 รับแต้มฟรีรายวัน")
async def slash_daily(interaction: discord.Interaction):
    data = load_data()
    uid = str(interaction.user.id)
    use = get_user(data, uid)
    today = str(datetime.date.today())
    yesterday = str(datetime.date.today() - datetime.timedelta(days=1))

    if user["last_daily"] == today:
        await interaction.response.send_message("⏰ รับแต้มรายวันไปแล้ววันนี้ กลับมาพรุ่งนี้นะ!", ephemeral=True)
        return

    if user["last_daily"] == yesterday:
        user["daily_streak"] += 1
    else:
        user["daily_streak"] = 1

    bonus = DAILY_BONUS + (user["daily_streak"] - 1) * 50
    user["points"] += bonus
    user["last_daily"] = today
    save_data(data)

    embed = discord.Embed(title="🎁 รับแต้มรายวันสำเร็จ!", color=0x00FF88)
    embed.description = f"ได้รับ **{bonus:,}** แต้ม!\n🔥 Streak: **{user['daily_streak']} วัน** (+{(user['daily_streak']-1)*50} โบนัส)\nแต้มปัจจุบัน: **{user['points']:,}** แต้ม"
    await interaction.response.send_message(embed=embed)

# ==================== LEADERBOARD ====================

@bot.tree.command(name="leaderboard", description="🏆 อันดับแต้มสูงสุด")
async def slash_leaderboard(interaction: discord.Interaction):
    data = load_data()
    if not data:
        await interaction.response.send_message("ยังไม่มีข้อมูล!", ephemeral=True)
        return
    sorted_users = sorted(data.items(), key=lambda x: x[1]["points"] + x[1].get("bank", 0), reverse=True)[:10]
    embed = discord.Embed(title="🏆 อันดับแต้มสูงสุด", color=0xFFD700)
    medals = ["🥇", "🥈", "🥉"]
    lines = []
    for i, (uid, udata) in enumerate(sorted_users):
        medal = medals[i] if i < 3 else f"`{i+1}.`"
        try:
            member = await bot.fetch_user(int(uid))
            name = member.display_name
        except:
            name = f"User#{uid[:4]}"
        total = udata["points"] + udata.get("bank", 0)
        lines.append(f"{medal} **{name}** — {total:,} แต้ม")
    embed.description = "\n".join(lines)
    embed.set_footer(text="รวมแต้มในมือ + ในธนาคาร")
    await interaction.response.send_message(embed=embed)

# ==================== TOP WINS ====================

@bot.tree.command(name="topwins", description="🏅 อันดับชนะสูงสุด")
async def slash_topwins(interaction: discord.Interaction):
    data = load_data()
    if not data:
        await interaction.response.send_message("ยังไม่มีข้อมูล!", ephemeral=True)
        return
    sorted_users = sorted(data.items(), key=lambda x: x[1].get("total_won", 0), reverse=True)[:10]
    embed = discord.Embed(title="🏅 อันดับชนะสูงสุด", color=0x00FF88)
    medals = ["🥇", "🥈", "🥉"]
    lines = []
    for i, (uid, udata) in enumerate(sorted_users):
        medal = medals[i] if i < 3 else f"`{i+1}.`"
        try:
            member = await bot.fetch_user(int(uid))
            name = member.display_name
        except:
            name = f"User#{uid[:4]}"
        lines.append(f"{medal} **{name}** — ชนะ {udata.get('total_won', 0):,} แต้ม")
    embed.description = "\n".join(lines)
    await interaction.response.send_message(embed=embed)

# ==================== PAYTABLE ====================

@bot.tree.command(name="paytable", description="📋 อัตราจ่ายสล็อต")
async def slash_paytable(interaction: discord.Interaction):
    embed = discord.Embed(title="📋 อัตราจ่ายสล็อต", color=0xFFD700)
    embed.description = (
        "💎 💎 💎 → × **50** 🏆 JACKPOT\n"
        "7️⃣ 7️⃣ 7️⃣ → × **20**\n"
        "🍒 🍒 🍒 → × **10**\n"
        "⭐ ⭐ ⭐ → × **8**\n"
        "🍋 🍋 🍋 → × **5**\n"
        "🍊 🍊 🍊 → × **3**\n"
        "🍇/🔔 × 3 → × **2**\n"
        "คู่ใดก็ได้ → × **1.5**"
    )
    embed.set_footer(text="ใช้ /spin <แต้ม> เพื่อปั่น!")
    await interaction.response.send_message(embed=embed)

# ==================== GIFT ====================

@bot.tree.command(name="gift", description="🎁 โอนแต้มให้เพื่อน")
@app_commands.describe(member="คนที่จะโอนให้", amount="จำนวนแต้ม")
async def slash_gift(interaction: discord.Interaction, member: discord.Member, amount: int):
    data = load_data()
    uid = str(interaction.user.id)
    tid = str(member.id)
    if member.id == interaction.user.id:
        await interaction.response.send_message("❌ โอนให้ตัวเองไม่ได้นะ!", ephemeral=True)
        return
    if amount < 10:
        await interaction.response.send_message("❌ โอนขั้นต่ำ 10 แต้ม!", ephemeral=True)
        return
    sender = get_user(data, uid)
    receiver = get_user(data, tid)
    if amount > sender["points"]:
        await interaction.response.send_message(f"❌ แต้มไม่พอ! มี {sender['points']:,} แต้ม", ephemeral=True)
        return
    sender["points"] -= amount
    receiver["points"] += amount
    save_data(data)
    embed = discord.Embed(title="🎁 โอนแต้มสำเร็จ!", description=f"**{interaction.user.display_name}** โอน **{amount:,}** แต้ม ให้ **{member.display_name}** แล้ว!", color=0x00FF88)
    await interaction.response.send_message(embed=embed)

# ==================== ROB ====================

@bot.tree.command(name="rob", description="🔫 ปล้นแต้มเพื่อน! โอกาสสำเร็จ 40%")
@app_commands.describe(member="คนที่จะปล้น")
async def slash_rob(interaction: discord.Interaction, member: discord.Member):
    data = load_data()
    uid = str(interaction.user.id)
    tid = str(member.id)
    if member.id == interaction.user.id:
        await interaction.response.send_message("❌ ปล้นตัวเองไม่ได้นะ!", ephemeral=True)
        return
    robber = get_user(data, uid)
    victim = get_user(data, tid)
    if victim["points"] < 50:
        await interaction.response.send_message(f"❌ {member.display_name} แต้มน้อยเกินไป!", ephemeral=True)
        return
    if robber["points"] < 100:
        await interaction.response.send_message("❌ ต้องมีแต้มอย่างน้อย 100 แต้มถึงจะปล้นได้!", ephemeral=True)
        return
    success = random.random() < 0.4
    if success:
        stolen = random.randint(50, min(300, victim["points"] // 2))
        robber["points"] += stolen
        victim["points"] -= stolen
        save_data(data)
        embed = discord.Embed(title="🔫 ปล้นสำเร็จ!", description=f"**{interaction.user.display_name}** ปล้น **{member.display_name}** ได้ **{stolen:,}** แต้ม! 💰", color=0xFFD700)
    else:
        fine = random.randint(50, 150)
        robber["points"] = max(0, robber["points"] - fine)
        save_data(data)
        embed = discord.Embed(title="🚔 ปล้นไม่สำเร็จ!", description=f"โดนจับ! โดนปรับ **{fine:,}** แต้ม 😅", color=0xFF5555)
    await interaction.response.send_message(embed=embed)

# ==================== WORK ====================

@bot.tree.command(name="joblist", description="💼 ดูรายการงานทั้งหมดและค่าจ้าง")
async def slash_joblist(interaction: discord.Interaction):
    embed = discord.Embed(title="💼 รายการงานทั้งหมด", color=0x00CFFF)
    embed.description = (
        "🇰🇭 **แรงงานแคมโบเดีย** — 30-600 แต้ม\n"
        "👽 **แรงงานต่างด้าว** — 320-550 แต้ม\n"
        "👦🏿 **แรงงานให้คนขาว** — 500-1000 แต้ม\n"
        "🇨🇳 **แรงงานเจ๊ก** — 230-500 แต้ม\n"
        "🤲🏿 **ขอทาน** — 100-350 แต้ม\n"
        "💊 **ขายยา(บ้า)** — 200-500 แต้ม\n"
        "💵 **ขโมยเงินเด็ก 7 ขวบ** — 20-77 แต้ม\n"
    )
    embed.add_field(
        name="📌 หมายเหตุ",
        value="งานจะสุ่มให้อัตโนมัติเมื่อใช้ `/work`\ncooldown **1 ชั่วโมง** ต่อครั้ง",
        inline=False
    )
    embed.set_footer(text="ใช้ /work เพื่อทำงาน! 😂")
    await interaction.response.send_message(embed=embed)

# ==================== ระบบยืนยันผู้เล่น ====================

class ConfirmView(discord.ui.View):
    def __init__(self, players: list, timeout=60):
        super().__init__(timeout=timeout)
        self.players = players  # list of discord.Member (ไม่รวมคนสร้าง)
        self.confirmed = set()
        self.declined = False
        self.message = None

    async def update_message(self, interaction: discord.Interaction):
        confirmed_names = []
        waiting_names = []
        for p in self.players:
            if p.id in self.confirmed:
                confirmed_names.append(f"✅ {p.display_name}")
            else:
                waiting_names.append(f"⏳ {p.display_name}")
        embed = interaction.message.embeds[0]
        embed.clear_fields()
        if confirmed_names:
            embed.add_field(name="ยืนยันแล้ว", value="\n".join(confirmed_names), inline=True)
        if waiting_names:
            embed.add_field(name="รอยืนยัน", value="\n".join(waiting_names), inline=True)
        await interaction.message.edit(embed=embed, view=self)

    @discord.ui.button(label="✅ ยืนยัน", style=discord.ButtonStyle.success)
    async def confirm(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user not in self.players:
            await interaction.response.send_message("❌ คุณไม่ได้ถูกเชิญในเกมนี้!", ephemeral=True)
            return
        if interaction.user.id in self.confirmed:
            await interaction.response.send_message("✅ กดยืนยันไปแล้ว!", ephemeral=True)
            return
        self.confirmed.add(interaction.user.id)
        await interaction.response.defer()
        await self.update_message(interaction)
        if all(p.id in self.confirmed for p in self.players):
            self.stop()

    @discord.ui.button(label="❌ ปฏิเสธ", style=discord.ButtonStyle.danger)
    async def decline(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user not in self.players:
            await interaction.response.send_message("❌ คุณไม่ได้ถูกเชิญในเกมนี้!", ephemeral=True)
            return
        self.declined = True
        self.declined_by = interaction.user.display_name
        await interaction.response.defer()
        self.stop()

    async def on_timeout(self):
        self.declined = True
        self.declined_by = "หมดเวลา"
        self.stop()


# ==================== DUEL (1v1) ====================

@bot.tree.command(name="duel", description="⚔️ ท้าดวล 1v1 เดิมพันแต้ม!")
@app_commands.describe(member="คนที่จะท้าดวล", bet="จำนวนแต้มเดิมพัน")
async def slash_duel(interaction: discord.Interaction, member: discord.Member, bet: int):
    data = load_data()
    uid = str(interaction.user.id)
    tid = str(member.id)

    if member.id == interaction.user.id:
        await interaction.response.send_message("❌ ดวลกับตัวเองไม่ได้นะ!", ephemeral=True)
        return
    if member.bot:
        await interaction.response.send_message("❌ ดวลกับบอทไม่ได้!", ephemeral=True)
        return
    if bet < 10:
        await interaction.response.send_message("❌ เดิมพันขั้นต่ำ 10 แต้ม!", ephemeral=True)
        return

    challenger = get_user(data, uid)
    defender = get_user(data, tid)

    if challenger["points"] < bet:
        await interaction.response.send_message(f"❌ แต้มไม่พอ! มี {challenger['points']:,} แต้ม", ephemeral=True)
        return
    if defender["points"] < bet:
        await interaction.response.send_message(f"❌ {member.display_name} แต้มไม่พอ!", ephemeral=True)
        return

    view = ConfirmView(players=[member])
    embed = discord.Embed(
        title="⚔️ คำท้าดวล!",
        description=f"**{interaction.user.display_name}** ท้าดวล **{member.display_name}**!\nเดิมพัน **{bet:,}** แต้ม\n\n{member.mention} กรุณายืนยันภายใน 60 วินาที!",
        color=0xFFAA00
    )
    embed.add_field(name="รอยืนยัน", value=f"⏳ {member.display_name}", inline=True)
    await interaction.response.send_message(embed=embed, view=view)

    await view.wait()

    if view.declined:
        embed.description = f"❌ **{getattr(view, 'declined_by', 'ไม่ทราบ')}** ปฏิเสธหรือหมดเวลา เกมยกเลิก!"
        embed.color = 0xFF5555
        await interaction.edit_original_response(embed=embed, view=None)
        return

    # เริ่มเกม
    moves = ["🗡️ ฟันดาบ", "🛡️ ป้องกัน", "💨 หลบ", "🔥 ใช้เวทย์", "🪃 ขว้างบูมเมอแรง", "🦵 เตะหน้า"]
    c_move = random.choice(moves)
    d_move = random.choice(moves)
    winner_id = random.choice([uid, tid])
    winner_name = interaction.user.display_name if winner_id == uid else member.display_name
    loser_name = member.display_name if winner_id == uid else interaction.user.display_name

    data = load_data()
    if winner_id == uid:
        get_user(data, uid)["points"] += bet
        get_user(data, tid)["points"] -= bet
        get_user(data, uid)["total_won"] += bet
        get_user(data, tid)["total_lost"] += bet
    else:
        get_user(data, tid)["points"] += bet
        get_user(data, uid)["points"] -= bet
        get_user(data, tid)["total_won"] += bet
        get_user(data, uid)["total_lost"] += bet
    save_data(data)

    result_embed = discord.Embed(title="⚔️ ผลการดวล!", color=0xFFD700)
    result_embed.add_field(name=f"🧑 {interaction.user.display_name}", value=c_move, inline=True)
    result_embed.add_field(name="VS", value="⚔️", inline=True)
    result_embed.add_field(name=f"🧑 {member.display_name}", value=d_move, inline=True)
    result_embed.add_field(name="🏆 ผู้ชนะ", value=f"**{winner_name}** ชนะ **{bet:,}** แต้ม จาก {loser_name}! 🎉", inline=False)
    await interaction.edit_original_response(embed=result_embed, view=None)

# ==================== RACE (สูงสุด 4 คน) ====================

@bot.tree.command(name="race", description="🏇 แข่งม้า! สูงสุด 4 คน winner takes all!")
@app_commands.describe(bet="แต้มเดิมพันต่อคน", player2="ผู้เล่นคนที่ 2", player3="ผู้เล่นคนที่ 3 (ไม่บังคับ)", player4="ผู้เล่นคนที่ 4 (ไม่บังคับ)")
async def slash_race(interaction: discord.Interaction, bet: int, player2: discord.Member, player3: discord.Member = None, player4: discord.Member = None):
    data = load_data()
    players = [interaction.user, player2]
    if player3: players.append(player3)
    if player4: players.append(player4)

    ids = [p.id for p in players]
    if len(ids) != len(set(ids)):
        await interaction.response.send_message("❌ ห้ามใส่คนซ้ำ!", ephemeral=True)
        return
    if bet < 10:
        await interaction.response.send_message("❌ เดิมพันขั้นต่ำ 10 แต้ม!", ephemeral=True)
        return
    for p in players:
        if p.bot:
            await interaction.response.send_message("❌ ห้ามใส่บอทในเกม!", ephemeral=True)
            return
        if get_user(data, str(p.id))["points"] < bet:
            await interaction.response.send_message(f"❌ {p.display_name} แต้มไม่พอ! ต้องการ {bet:,} แต้ม", ephemeral=True)
            return

    others = [p for p in players if p.id != interaction.user.id]
    mentions = " ".join(p.mention for p in others)
    view = ConfirmView(players=others)
    embed = discord.Embed(
        title="🏇 เชิญแข่งม้า!",
        description=f"**{interaction.user.display_name}** เปิดห้องแข่งม้า!\nเดิมพัน **{bet:,}** แต้ม/คน | รางวัล **{bet * len(players):,}** แต้ม\n\n{mentions} กรุณายืนยันภายใน 60 วินาที!",
        color=0xFFAA00
    )
    waiting = "\n".join(f"⏳ {p.display_name}" for p in others)
    embed.add_field(name="รอยืนยัน", value=waiting, inline=True)
    await interaction.response.send_message(embed=embed, view=view)

    await view.wait()

    if view.declined:
        embed.description = f"❌ **{getattr(view, 'declined_by', 'ไม่ทราบ')}** ปฏิเสธหรือหมดเวลา เกมยกเลิก!"
        embed.color = 0xFF5555
        await interaction.edit_original_response(embed=embed, view=None)
        return

    # เริ่มเกม
    animals = ["🐎", "🐇", "🐢", "🦆"]
    random.shuffle(animals)
    player_animals = {players[i].id: animals[i] for i in range(len(players))}

    data = load_data()
    for p in players:
        get_user(data, str(p.id))["points"] -= bet

    winner = random.choice(players)
    prize = bet * len(players)
    get_user(data, str(winner.id))["points"] += prize
    get_user(data, str(winner.id))["total_won"] += prize
    for p in players:
        if p.id != winner.id:
            get_user(data, str(p.id))["total_lost"] += bet
    save_data(data)

    track_lines = []
    for p in players:
        animal = player_animals[p.id]
        if p.id == winner.id:
            track = "▓" * 12 + animal + "🏁"
        else:
            pos = random.randint(3, 10)
            track = "░" * pos + animal + "░" * (12 - pos) + "🏁"
        track_lines.append(f"{animal} **{p.display_name}**\n{track}")

    result_embed = discord.Embed(title="🏇 ผลการแข่งม้า!", color=0xFFD700)
    result_embed.description = "\n\n".join(track_lines)
    result_embed.add_field(name="🏆 ผู้ชนะ", value=f"**{winner.display_name}** คว้า **{prize:,}** แต้ม! 🎉", inline=False)
    await interaction.edit_original_response(embed=result_embed, view=None)


# ==================== BOMB (สูงสุด 4 คน) ====================

@bot.tree.command(name="bomb", description="💣 ส่งระเบิด! ใครโดนแจกแต้มให้คนอื่น!")
@app_commands.describe(bet="แต้มเดิมพันต่อคน", player2="ผู้เล่นคนที่ 2", player3="ผู้เล่นคนที่ 3 (ไม่บังคับ)", player4="ผู้เล่นคนที่ 4 (ไม่บังคับ)")
async def slash_bomb(interaction: discord.Interaction, bet: int, player2: discord.Member, player3: discord.Member = None, player4: discord.Member = None):
    data = load_data()
    players = [interaction.user, player2]
    if player3: players.append(player3)
    if player4: players.append(player4)

    ids = [p.id for p in players]
    if len(ids) != len(set(ids)):
        await interaction.response.send_message("❌ ห้ามใส่คนซ้ำ!", ephemeral=True)
        return
    if bet < 10:
        await interaction.response.send_message("❌ เดิมพันขั้นต่ำ 10 แต้ม!", ephemeral=True)
        return
    for p in players:
        if p.bot:
            await interaction.response.send_message("❌ ห้ามใส่บอทในเกม!", ephemeral=True)
            return
        if get_user(data, str(p.id))["points"] < bet:
            await interaction.response.send_message(f"❌ {p.display_name} แต้มไม่พอ! ต้องการ {bet:,} แต้ม", ephemeral=True)
            return

    others = [p for p in players if p.id != interaction.user.id]
    mentions = " ".join(p.mention for p in others)
    view = ConfirmView(players=others)
    embed = discord.Embed(
        title="💣 เกมส่งระเบิด!",
        description=f"**{interaction.user.display_name}** เปิดเกมระเบิด!\nเดิมพัน **{bet:,}** แต้ม/คน\n\n{mentions} กรุณายืนยันภายใน 60 วินาที!",
        color=0xFF5500
    )
    waiting = "\n".join(f"⏳ {p.display_name}" for p in others)
    embed.add_field(name="รอยืนยัน", value=waiting, inline=True)
    await interaction.response.send_message(embed=embed, view=view)

    await view.wait()

    if view.declined:
        embed.description = f"❌ **{getattr(view, 'declined_by', 'ไม่ทราบ')}** ปฏิเสธหรือหมดเวลา เกมยกเลิก!"
        embed.color = 0xFF5555
        await interaction.edit_original_response(embed=embed, view=None)
        return

    # เริ่มเกม
    data = load_data()
    loser = random.choice(players)
    winners = [p for p in players if p.id != loser.id]

    get_user(data, str(loser.id))["points"] -= bet * len(winners)
    get_user(data, str(loser.id))["total_lost"] += bet * len(winners)
    for p in winners:
        get_user(data, str(p.id))["points"] += bet
        get_user(data, str(p.id))["total_won"] += bet
    save_data(data)

    temp = players.copy()
    random.shuffle(temp)
    pass_sequence = []
    for p in temp:
        if p.id == loser.id:
            pass_sequence.append(f"💣➡️ **{p.display_name}** 💥 **BOOM!!**")
        else:
            pass_sequence.append(f"😅➡️ **{p.display_name}** โยนต่อ...")

    result_embed = discord.Embed(title="💣 ผลเกมระเบิด!", color=0xFF5500)
    result_embed.description = "\n".join(pass_sequence)
    result_embed.add_field(
        name="💥 ผู้โดนระเบิด",
        value=f"**{loser.display_name}** โดนระเบิด! จ่าย **{bet * len(winners):,}** แต้ม ให้คนอื่นคนละ **{bet:,}** แต้ม 😂",
        inline=False
    )
    await interaction.edit_original_response(embed=result_embed, view=None)

# ==================== RPS เป่ายิ้งฉุบ (1v1) ====================

@bot.tree.command(name="rps", description="✂️ เป่ายิ้งฉุบ 1v1!")
@app_commands.describe(member="คู่แข่ง", bet="จำนวนแต้มเดิมพัน", choice="เลือกของคุณ")
@app_commands.choices(choice=[
    app_commands.Choice(name="✊ เป่า", value="เป่า"),
    app_commands.Choice(name="✌️ กรรไกร", value="กรรไกร"),
    app_commands.Choice(name="🖐️ ยิ้งฉุบ", value="ยิ้งฉุบ"),
])
async def slash_rps(interaction: discord.Interaction, member: discord.Member, bet: int, choice: str):
    data = load_data()
    uid = str(interaction.user.id)
    tid = str(member.id)

    if member.id == interaction.user.id:
        await interaction.response.send_message("❌ เป่ากับตัวเองไม่ได้!", ephemeral=True)
        return
    if member.bot:
        await interaction.response.send_message("❌ เป่ากับบอทไม่ได้!", ephemeral=True)
        return
    if bet < 10:
        await interaction.response.send_message("❌ เดิมพันขั้นต่ำ 10 แต้ม!", ephemeral=True)
        return

    challenger = get_user(data, uid)
    defender = get_user(data, tid)

    if challenger["points"] < bet:
        await interaction.response.send_message("❌ แต้มไม่พอ!", ephemeral=True)
        return
    if defender["points"] < bet:
        await interaction.response.send_message(f"❌ {member.display_name} แต้มไม่พอ!", ephemeral=True)
        return

    emojis = {"เป่า": "✊", "กรรไกร": "✌️", "ยิ้งฉุบ": "🖐️"}

    # ส่ง invite พร้อมปุ่มให้ defender เลือก
    class RPSView(discord.ui.View):
        def __init__(self):
            super().__init__(timeout=60)
            self.defender_choice = None

        @discord.ui.button(label="✊ เป่า", style=discord.ButtonStyle.primary)
        async def btn_rock(self, interaction2: discord.Interaction, button: discord.ui.Button):
            if interaction2.user.id != member.id:
                await interaction2.response.send_message("❌ ไม่ใช่คิวของคุณ!", ephemeral=True)
                return
            self.defender_choice = "เป่า"
            await interaction2.response.defer()
            self.stop()

        @discord.ui.button(label="✌️ กรรไกร", style=discord.ButtonStyle.primary)
        async def btn_scissors(self, interaction2: discord.Interaction, button: discord.ui.Button):
            if interaction2.user.id != member.id:
                await interaction2.response.send_message("❌ ไม่ใช่คิวของคุณ!", ephemeral=True)
                return
            self.defender_choice = "กรรไกร"
            await interaction2.response.defer()
            self.stop()

        @discord.ui.button(label="🖐️ ยิ้งฉุบ", style=discord.ButtonStyle.primary)
        async def btn_paper(self, interaction2: discord.Interaction, button: discord.ui.Button):
            if interaction2.user.id != member.id:
                await interaction2.response.send_message("❌ ไม่ใช่คิวของคุณ!", ephemeral=True)
                return
            self.defender_choice = "ยิ้งฉุบ"
            await interaction2.response.defer()
            self.stop()

    rps_view = RPSView()
    embed = discord.Embed(
        title="✂️ เป่ายิ้งฉุบ!",
        description=f"**{interaction.user.display_name}** เลือก {emojis[choice]} แล้ว (ซ่อนอยู่!)\n\n{member.mention} เลือกของคุณได้เลย! เดิมพัน **{bet:,}** แต้ม",
        color=0xFFAA00
    )
    await interaction.response.send_message(embed=embed, view=rps_view)
    await rps_view.wait()

    if rps_view.defender_choice is None:
        embed.description = "❌ หมดเวลา เกมยกเลิก!"
        embed.color = 0xFF5555
        await interaction.edit_original_response(embed=embed, view=None)
        return

    d_choice = rps_view.defender_choice
    wins_against = {"เป่า": "กรรไกร", "กรรไกร": "ยิ้งฉุบ", "ยิ้งฉุบ": "เป่า"}

    if choice == d_choice:
        result = "draw"
    elif wins_against[choice] == d_choice:
        result = "win"
    else:
        result = "lose"

    data = load_data()
    if result == "win":
        get_user(data, uid)["points"] += bet
        get_user(data, tid)["points"] -= bet
        get_user(data, uid)["total_won"] += bet
        get_user(data, tid)["total_lost"] += bet
        desc = f"🏆 **{interaction.user.display_name}** ชนะ! **+{bet:,}** แต้ม 🎉"
        color = 0x00FF88
    elif result == "lose":
        get_user(data, uid)["points"] -= bet
        get_user(data, tid)["points"] += bet
        get_user(data, uid)["total_lost"] += bet
        get_user(data, tid)["total_won"] += bet
        desc = f"โดนแดก🫂 **{member.display_name}** ชนะ! **-{bet:,}** แต้ม"
        color = 0xFF5555
    else:
        desc = "🤝 เสมอ! คืนแต้มทุกคน"
        color = 0xAAAAAA
    save_data(data)

    result_embed = discord.Embed(title="✂️ ผลเป่ายิ้งฉุบ!", description=desc, color=color)
    result_embed.add_field(name=f"🧑 {interaction.user.display_name}", value=f"{emojis[choice]} {choice}", inline=True)
    result_embed.add_field(name="VS", value="⚡", inline=True)
    result_embed.add_field(name=f"🧑 {member.display_name}", value=f"{emojis[d_choice]} {d_choice}", inline=True)
    await interaction.edit_original_response(embed=result_embed, view=None)

# ==================== ระบบรักษาความปลอดภัย ====================

import collections

ANTI_SPAM_LIMIT = 5
ANTI_SPAM_SECONDS = 10
ANTI_RAID_JOIN_LIMIT = 5
ANTI_RAID_JOIN_SECONDS = 10
LOG_CHANNEL_NAME = "security-log"

message_history = collections.defaultdict(list)
duplicate_history = collections.defaultdict(list)
join_history = []

async def get_log_channel(guild: discord.Guild):
    return discord.utils.get(guild.text_channels, name=LOG_CHANNEL_NAME)

@bot.event
async def on_member_join(member: discord.Member):
    now = datetime.datetime.now()
    join_history.append(now)

    cutoff = now - datetime.timedelta(seconds=ANTI_RAID_JOIN_SECONDS)
    recent_joins = [t for t in join_history if t > cutoff]
    join_history.clear()
    join_history.extend(recent_joins)

    log = await get_log_channel(member.guild)

    if log:
        account_age = (datetime.datetime.now(datetime.timezone.utc) - member.created_at).days
        embed = discord.Embed(
            title="👤 สมาชิกใหม่เข้า server",
            description=f"{member.mention} ({member.name})",
            color=0x00FF88
        )
        embed.add_field(name="📅 บัญชีอายุ", value=f"{account_age} วัน", inline=True)
        embed.add_field(name="🆔 ID", value=member.id, inline=True)
        if account_age < 7:
            embed.add_field(name="⚠️ คำเตือน", value="บัญชีใหม่มาก! อาจเป็นบอท", inline=False)
            embed.color = 0xFFAA00
        await log.send(embed=embed)

    if len(recent_joins) >= ANTI_RAID_JOIN_LIMIT:
        if log:
            embed = discord.Embed(
                title="🚨 ตรวจพบการ RAID!",
                description=f"มีคนเข้า server **{len(recent_joins)} คน** ใน **{ANTI_RAID_JOIN_SECONDS} วินาที!**\nกำลังเปิด Lockdown...",
                color=0xFF0000
            )
            await log.send(embed=embed)

        for channel in member.guild.text_channels:
            try:
                await channel.set_permissions(
                    member.guild.default_role,
                    send_messages=False,
                    reason="Anti-Raid Lockdown"
                )
            except:
                pass

        if log:
            await log.send("🔒 **Lockdown เปิดใช้งานแล้ว!** ใช้ `/unlock` เพื่อปลดล็อก")

@bot.event
async def on_message(message: discord.Message):
    if message.author.bot:
        return

    await bot.process_commands(message)

    now = datetime.datetime.now()
    uid = message.author.id
    message_history[uid].append(now)

    cutoff = now - datetime.timedelta(seconds=ANTI_SPAM_SECONDS)
    message_history[uid] = [t for t in message_history[uid] if t > cutoff]

    if len(message_history[uid]) >= ANTI_SPAM_LIMIT:
        try:
            await message.author.timeout(
                datetime.timedelta(minutes=5),
                reason="Spam ข้อความ"
            )
            message_history[uid].clear()

            log = await get_log_channel(message.guild)
            if log:
                embed = discord.Embed(
                    title="🔇 Timeout อัตโนมัติ",
                    description=f"{message.author.mention} ถูก timeout 5 นาที เพราะ spam",
                    color=0xFF5500
                )
                embed.add_field(name="🆔 ID", value=message.author.id, inline=True)
                embed.add_field(name="📢 ห้อง", value=message.channel.mention, inline=True)
                await log.send(embed=embed)

            await message.channel.send(
                f"⚠️ {message.author.mention} หยุด spam! โดน timeout 5 นาที",
                delete_after=5
            )
        except:
            pass

# --- Anti-Duplicate ---
    content = message.content.strip().lower()
    if content:
        duplicate_history[uid].append(content)
        if len(duplicate_history[uid]) > 5:
            duplicate_history[uid].pop(0)
        last_5 = duplicate_history[uid]
        if len(last_5) >= 3 and last_5[-1] == last_5[-2] == last_5[-3]:
            try:
                await message.delete()
                duplicate_history[uid].clear()
                log = await get_log_channel(message.guild)
                if log:
                    embed = discord.Embed(
                        title="🔁 ลบข้อความซ้ำ",
                        description=f"{message.author.mention} ส่งข้อความซ้ำกัน 3 ครั้ง",
                        color=0xFF5500
                    )
                    embed.add_field(name="📝 ข้อความ", value=content[:100], inline=False)
                    embed.add_field(name="📢 ห้อง", value=message.channel.mention, inline=True)
                    await log.send(embed=embed)
                await message.channel.send(
                    f"⚠️ {message.author.mention} หยุดส่งข้อความซ้ำ!",
                    delete_after=5
                )
            except:
                pass

    if "discord.gg/" in message.content and not message.author.guild_permissions.manage_guild:
        try:
            await message.delete()
            log = await get_log_channel(message.guild)
            if log:
                embed = discord.Embed(
                    title="🔗 ลบ Invite Link",
                    description=f"{message.author.mention} พยายามส่ง invite link",
                    color=0xFF5500
                )
                embed.add_field(name="📢 ห้อง", value=message.channel.mention, inline=True)
                await log.send(embed=embed)
            await message.channel.send(
                f"❌ {message.author.mention} ห้ามส่ง invite link!",
                delete_after=5
            )
        except:
            pass

@bot.tree.command(name="lockdown", description="🔒 ล็อกทุกห้องฉุกเฉิน (Admin)")
async def slash_lockdown(interaction: discord.Interaction):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ ต้องเป็น Admin!", ephemeral=True)
        return
    await interaction.response.defer()
    count = 0
    for channel in interaction.guild.text_channels:
        try:
            await channel.set_permissions(
                interaction.guild.default_role,
                send_messages=False,
                reason=f"Lockdown โดย {interaction.user}"
            )
            count += 1
        except:
            pass
    embed = discord.Embed(
        title="🔒 Lockdown เปิดใช้งาน!",
        description=f"ล็อก **{count}** ห้องแล้ว\nใช้ `/unlock` เพื่อปลดล็อก",
        color=0xFF0000
    )
    await interaction.followup.send(embed=embed)
    log = await get_log_channel(interaction.guild)
    if log:
        await log.send(embed=embed)

@bot.tree.command(name="unlock", description="🔓 ปลดล็อกทุกห้อง (Admin)")
async def slash_unlock(interaction: discord.Interaction):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ ต้องเป็น Admin!", ephemeral=True)
        return
    await interaction.response.defer()
    count = 0
    for channel in interaction.guild.text_channels:
        try:
            await channel.set_permissions(
                interaction.guild.default_role,
                send_messages=None,
                reason=f"Unlock โดย {interaction.user}"
            )
            count += 1
        except:
            pass
    embed = discord.Embed(
        title="🔓 ปลดล็อกแล้ว!",
        description=f"ปลดล็อก **{count}** ห้องแล้ว",
        color=0x00FF88
    )
    await interaction.followup.send(embed=embed)
    log = await get_log_channel(interaction.guild)
    if log:
        await log.send(embed=embed)

@bot.tree.command(name="ban", description="🔨 แบนสมาชิก (Admin)")
@app_commands.describe(member="คนที่จะแบน", reason="เหตุผล")
async def slash_ban(interaction: discord.Interaction, member: discord.Member, reason: str = "ไม่ระบุ"):
    if not interaction.user.guild_permissions.ban_members:
        await interaction.response.send_message("❌ ไม่มีสิทธิ์แบน!", ephemeral=True)
        return
    await member.ban(reason=reason)
    embed = discord.Embed(
        title="🔨 แบนสมาชิก",
        description=f"แบน **{member}** เหตุผล: {reason}",
        color=0xFF0000
    )
    await interaction.response.send_message(embed=embed)
    log = await get_log_channel(interaction.guild)
    if log:
        await log.send(embed=embed)

@bot.tree.command(name="kick", description="👢 เตะสมาชิก (Admin)")
@app_commands.describe(member="คนที่จะเตะ", reason="เหตุผล")
async def slash_kick(interaction: discord.Interaction, member: discord.Member, reason: str = "ไม่ระบุ"):
    if not interaction.user.guild_permissions.kick_members:
        await interaction.response.send_message("❌ ไม่มีสิทธิ์เตะ!", ephemeral=True)
        return
    await member.kick(reason=reason)
    embed = discord.Embed(
        title="👢 เตะสมาชิก",
        description=f"เตะ **{member}** เหตุผล: {reason}",
        color=0xFF5500
    )
    await interaction.response.send_message(embed=embed)
    log = await get_log_channel(interaction.guild)
    if log:
        await log.send(embed=embed)

@bot.tree.command(name="timeout", description="🔇 timeout สมาชิก (Admin)")
@app_commands.describe(member="คนที่จะ timeout", minutes="กี่นาที", reason="เหตุผล")
async def slash_timeout(interaction: discord.Interaction, member: discord.Member, minutes: int = 5, reason: str = "ไม่ระบุ"):
    if not interaction.user.guild_permissions.moderate_members:
        await interaction.response.send_message("❌ ไม่มีสิทธิ์!", ephemeral=True)
        return
    await member.timeout(datetime.timedelta(minutes=minutes), reason=reason)
    embed = discord.Embed(
        title="🔇 Timeout",
        description=f"timeout **{member}** {minutes} นาที เหตุผล: {reason}",
        color=0xFF5500
    )
    await interaction.response.send_message(embed=embed)
    log = await get_log_channel(interaction.guild)
    if log:
        await log.send(embed=embed)

# ==================== ปิด/เปิดไมค์ในห้องเสียง ====================

@bot.tree.command(name="mute", description="🔇 ปิดไมค์สมาชิกในห้องเสียง (Admin)")
@app_commands.describe(member="สมาชิกที่จะปิดไมค์", reason="เหตุผล")
async def slash_mute(interaction: discord.Interaction, member: discord.Member, reason: str = "ไม่ระบุ"):
    if not interaction.user.guild_permissions.mute_members:
        await interaction.response.send_message("❌ ไม่มีสิทธิ์ปิดไมค์!", ephemeral=True)
        return
    if not member.voice:
        await interaction.response.send_message(f"❌ {member.display_name} ไม่ได้อยู่ในห้องเสียง!", ephemeral=True)
        return

    await member.edit(mute=True, reason=reason)

    embed = discord.Embed(
        title="🔇 ปิดไมค์แล้ว",
        description=f"ปิดไมค์ **{member.display_name}** เหตุผล: {reason}",
        color=0xFF5500
    )
    embed.add_field(name="🆔 ID", value=member.id, inline=True)
    embed.add_field(name="📢 ห้องเสียง", value=member.voice.channel.name, inline=True)
    await interaction.response.send_message(embed=embed)

    log = await get_log_channel(interaction.guild)
    if log:
        embed.add_field(name="👮 โดย", value=interaction.user.mention, inline=True)
        await log.send(embed=embed)


@bot.tree.command(name="unmute", description="🔊 เปิดไมค์สมาชิกในห้องเสียง (Admin)")
@app_commands.describe(member="สมาชิกที่จะเปิดไมค์")
async def slash_unmute(interaction: discord.Interaction, member: discord.Member):
    if not interaction.user.guild_permissions.mute_members:
        await interaction.response.send_message("❌ ไม่มีสิทธิ์เปิดไมค์!", ephemeral=True)
        return
    if not member.voice:
        await interaction.response.send_message(f"❌ {member.display_name} ไม่ได้อยู่ในห้องเสียง!", ephemeral=True)
        return

    await member.edit(mute=False)

    embed = discord.Embed(
        title="🔊 เปิดไมค์แล้ว",
        description=f"เปิดไมค์ **{member.display_name}** แล้ว",
        color=0x00FF88
    )
    embed.add_field(name="🆔 ID", value=member.id, inline=True)
    embed.add_field(name="📢 ห้องเสียง", value=member.voice.channel.name, inline=True)
    await interaction.response.send_message(embed=embed)

    log = await get_log_channel(interaction.guild)
    if log:
        embed.add_field(name="👮 โดย", value=interaction.user.mention, inline=True)
        await log.send(embed=embed)


@bot.tree.command(name="muteall", description="🔇 ปิดไมค์ทุกคนในห้องเสียง (Admin)")
@app_commands.describe(reason="เหตุผล")
async def slash_muteall(interaction: discord.Interaction, reason: str = "ไม่ระบุ"):
    if not interaction.user.guild_permissions.mute_members:
        await interaction.response.send_message("❌ ไม่มีสิทธิ์!", ephemeral=True)
        return
    if not interaction.user.voice:
        await interaction.response.send_message("❌ เข้าห้องเสียงก่อนนะ!", ephemeral=True)
        return

    channel = interaction.user.voice.channel
    count = 0
    for member in channel.members:
        if not member.bot:
            try:
                await member.edit(mute=True, reason=reason)
                count += 1
            except:
                pass

    embed = discord.Embed(
        title="🔇 ปิดไมค์ทั้งห้อง!",
        description=f"ปิดไมค์ **{count} คน** ในห้อง **{channel.name}**\nเหตุผล: {reason}",
        color=0xFF5500
    )
    await interaction.response.send_message(embed=embed)

    log = await get_log_channel(interaction.guild)
    if log:
        embed.add_field(name="👮 โดย", value=interaction.user.mention, inline=True)
        await log.send(embed=embed)


@bot.tree.command(name="unmuteall", description="🔊 เปิดไมค์ทุกคนในห้องเสียง (Admin)")
async def slash_unmuteall(interaction: discord.Interaction):
    if not interaction.user.guild_permissions.mute_members:
        await interaction.response.send_message("❌ ไม่มีสิทธิ์!", ephemeral=True)
        return
    if not interaction.user.voice:
        await interaction.response.send_message("❌ เข้าห้องเสียงก่อนนะ!", ephemeral=True)
        return

    channel = interaction.user.voice.channel
    count = 0
    for member in channel.members:
        if not member.bot:
            try:
                await member.edit(mute=False)
                count += 1
            except:
                pass

    embed = discord.Embed(
        title="🔊 เปิดไมค์ทั้งห้อง!",
        description=f"เปิดไมค์ **{count} คน** ในห้อง **{channel.name}** แล้ว",
        color=0x00FF88
    )
    await interaction.response.send_message(embed=embed)

    log = await get_log_channel(interaction.guild)
    if log:
        embed.add_field(name="👮 โดย", value=interaction.user.mention, inline=True)
        await log.send(embed=embed)

import os
TOKEN = os.environ.get("TOKEN")