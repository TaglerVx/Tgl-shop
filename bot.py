import discord
from discord.ext import commands
from discord.ui import View, Button
import json
import os
import asyncio

# ---------------- CONFIG ----------------
import os
TOKEN = os.getenv("DISCORD_TOKEN")
GUILD_ID = 1416794384501964852
ARQUIVO_ESTOQUE = "estoque.json"

# canais (IDs corretos)
CANAL_IDS = {
    "spotify": 1416794385621979238,
    "youtube": 1416794385621979244,
    "canva": 1416794385256808588,
    "disney": 1416794385466654823,
    "netflix": 1416794385466654829,
    "nitradaaa": 1424183383952588880
}

# especificações por "canal chave"
ESPECIFICACOES = {
    "youtube": """**Youtube**
✅ Youtube Music Premium incluso.
✅ Download de vídeos liberado.
✅ Produto entregue após pagamento.
✅ Suporte via ticket.
**Entrega semi-automática**""",
    "spotify": """**Spotify**
✅ Planos Premium Spotify.
✅ Produto entregue após pagamento.
✅ Suporte via ticket.
**Entrega semi-automática**""",
    "netflix": """**Netflix**
✅ Netflix 4K 7D.
✅ Até 5 perfis diferentes.
✅ Produto entregue após pagamento.
✅ Suporte via ticket.
**Entrega semi-automática**""",
    "disney": """**Disney Plus**
✅ Duração de 1 mês.
✅ Conta com total acesso.
✅ Produto entregue após pagamento.
✅ Suporte via ticket.
**Entrega semi-automática**""",
    "canva": """**Canva Pro**
✅ Duração de 1 mês.
✅ Todas as funções desbloqueadas.
✅ Produto entregue após pagamento.
✅ Suporte via ticket.
**Entrega semi-automática**""",
    "nitradaaa": """**Conta Nitrada**
✅ Conta mensal, trimestral e anual.
✅ Conta ativa no dia da compra.
✅ Prazo de entrega: até 4 horas.
✅ Produto entregue após pagamento.
✅ Suporte via ticket.
**Entrega semi-automática**"""
}

# PIX e vendedor
PIX_CHAVE = "c7dbc901-3803-47d1-9284-077a8adf2f04"
VENDEDOR_NOME = "José Cauã da Silva Barbosa"
VENDEDOR_BANCO = "Nubank"

# estoque inicial
estoque_inicial = {
    "Spotify 3 meses (link)": {"quantidade": 5, "valor": 0.50, "canal_id": CANAL_IDS["spotify"]},
    "Youtube Premium": {"quantidade": 2, "valor": 1.90, "canal_id": CANAL_IDS["youtube"]},
    "Canva Pro 1 mês": {"quantidade": 2, "valor": 0.65, "canal_id": CANAL_IDS["canva"]},
    "Netflix ADM": {"quantidade": 0, "valor": 15.00, "canal_id": CANAL_IDS["netflix"]},
    "Disney Plus mensal": {"quantidade": 0, "valor": 2.60, "canal_id": CANAL_IDS["disney"]},
    "Conta nitrada mensal": {"quantidade": 0, "valor": 4.99, "canal_id": CANAL_IDS["nitradaaa"]},
    "Nitro unchecked": {"quantidade": 80, "valor": 0.10, "canal_id": CANAL_IDS["nitradaaa"]}
}

# ---------------- helpers ----------------
def format_valor(valor):
    if isinstance(valor, str):
        return valor
    return f"{valor:.2f}".replace(".", ",")

def carregar_estoque():
    if not os.path.exists(ARQUIVO_ESTOQUE):
        with open(ARQUIVO_ESTOQUE, "w", encoding="utf-8") as f:
            json.dump(estoque_inicial, f, ensure_ascii=False, indent=4)
        return estoque_inicial.copy()
    with open(ARQUIVO_ESTOQUE, "r", encoding="utf-8") as f:
        dados = json.load(f)
    return dados

def salvar_estoque(estoque):
    with open(ARQUIVO_ESTOQUE, "w", encoding="utf-8") as f:
        json.dump(estoque, f, ensure_ascii=False, indent=4)

# ---------------- bot setup ----------------
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

estoque = carregar_estoque()
pedidos_temp = {}  # canal_id -> {produto, valor, cliente_id}

# ---------------- UI ----------------
class CopiarPixButton(Button):
    def __init__(self, pix_key: str):
        super().__init__(label="📋 Copiar chave PIX", style=discord.ButtonStyle.blurple)
        self.pix_key = pix_key

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.send_message(f"🔑 Chave PIX: `{self.pix_key}`", ephemeral=True)

class MarcarPagoButton(Button):
    def __init__(self, owner_id:int):
        super().__init__(label="✅ Marcar como pago (dono)", style=discord.ButtonStyle.green)
        self.owner_id = owner_id

    async def callback(self, interaction: discord.Interaction):
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message("Somente o dono pode marcar como pago.", ephemeral=True)
            return
        if interaction.channel.id not in pedidos_temp:
            await interaction.response.send_message("Nenhum pedido registrado neste canal.", ephemeral=True)
            return
        dados = pedidos_temp.pop(interaction.channel.id)
        produto = dados["produto"]
        if produto in estoque and estoque[produto]["quantidade"] > 0:
            estoque[produto]["quantidade"] -= 1
            salvar_estoque(estoque)
        await interaction.response.send_message(f"Pedido de **{produto}** finalizado. Canal será deletado.")
        await asyncio.sleep(1)
        try:
            await interaction.channel.delete()
        except:
            pass

class ProdutoButton(Button):
    def __init__(self, nome: str):
        super().__init__(label="", style=discord.ButtonStyle.green)
        self.nome = nome
        self.atualizar_label()

    def atualizar_label(self):
        info = estoque.get(self.nome, {})
        qtd = info.get("quantidade", 0)
        valor = info.get("valor", 0)
        if qtd <= 0:
            self.label = f"{self.nome} (Esgotado)"
            self.style = discord.ButtonStyle.red
            self.disabled = True
        else:
            self.label = f"{self.nome} — {qtd} unid. — R${format_valor(valor)}"
            self.style = discord.ButtonStyle.green
            self.disabled = False

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        guild = bot.get_guild(GUILD_ID)
        member = interaction.user
        info = estoque.get(self.nome)
        if not info:
            await interaction.followup.send("❌ Produto não encontrado.", ephemeral=True)
            return
        qtd = info.get("quantidade", 0)
        valor = info.get("valor", 0.0)
        if qtd <= 0 and not self.nome.lower().startswith("conta nitrada"):
            await interaction.followup.send(f"❌ O produto **{self.nome}** está esgotado.", ephemeral=True)
            return
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            member: discord.PermissionOverwrite(read_messages=True, send_messages=True),
            guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True)
        }
        safe_name = self.nome.replace(" ", "-").lower()[:90]
        canal_temp = await guild.create_text_channel(
            name=f"pedido-{member.name}-{safe_name}",
            overwrites=overwrites,
            reason="Canal temporário de venda"
        )
        pedidos_temp[canal_temp.id] = {"produto": self.nome, "valor": valor, "cliente_id": member.id}
        embed = discord.Embed(
            title=f"Pedido: {self.nome}",
            description=(
                f"💰 **Valor:** R${format_valor(valor)}\n"
                f"💳 **PIX:** `{PIX_CHAVE}`\n"
                f"👤 **Cliente:** {member.name}\n"
                f"🏦 **Banco:** {VENDEDOR_BANCO}\n"
                f"📇 **Nome:** {VENDEDOR_NOME}\n\n"
                f"Envie o comprovante de pagamento aqui e aguarde a confirmação."
            ),
            color=0x1abc9c
        )
        view = View(timeout=None)
        view.add_item(CopiarPixButton(PIX_CHAVE))
        await canal_temp.send(content=member.mention, embed=embed, view=view)
        await interaction.followup.send(f"✅ Canal criado: {canal_temp.mention}", ephemeral=True)

class VendasView(View):
    def __init__(self, produtos_do_canal: dict):
        super().__init__(timeout=None)
        for nome in produtos_do_canal.keys():
            self.add_item(ProdutoButton(nome))

    def atualizar_botoes(self):
        for item in self.children:
            if isinstance(item, ProdutoButton):
                item.atualizar_label()

# ---------------- comandos ----------------
@bot.command(name="vender")
async def vender(ctx: commands.Context):
    canal_id = ctx.channel.id
    produtos_do_canal = {nome: info for nome, info in estoque.items() if info.get("canal_id") == canal_id}
    nome_canal = next((k for k, v in CANAL_IDS.items() if v == canal_id), None)
    descricao = ESPECIFICACOES.get(nome_canal, "Sem especificações disponíveis.")
    embed = discord.Embed(title=f"{nome_canal.capitalize() if nome_canal else ctx.channel.name}", description=descricao, color=0x1abc9c)
    if not produtos_do_canal:
        await ctx.send(embed=embed)
        return
    view = VendasView(produtos_do_canal)
    await ctx.send(embed=embed, view=view)

@bot.command(name="vendafeita")
async def vendafeita(ctx: commands.Context):
    chan = ctx.channel
    if chan.id in pedidos_temp:
        dados = pedidos_temp.pop(chan.id)
        produto = dados["produto"]
    elif chan.name.startswith("pedido-"):
        produto = chan.name.split("-", 2)[-1].replace("-", " ")
    else:
        await ctx.send("⚠️ Este comando só pode ser usado dentro de um canal de pedido.")
        return
    if produto in estoque and estoque[produto].get("quantidade", 0) > 0:
        estoque[produto]["quantidade"] -= 1
        salvar_estoque(estoque)
    await ctx.send(f"✅ Pedido de **{produto}** finalizado! Canal será deletado.")
    try:
        await chan.delete()
    except:
        pass

# ---------------- eventos ----------------
@bot.event
async def on_ready():
    print(f"🤖 Bot conectado como {bot.user}")

# ---------------- run ----------------
if __name__ == "__main__":
    bot.run(TOKEN)
