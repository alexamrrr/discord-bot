# bot.py
# =========================================================
# Bot de liberação de acesso para Discord (Rotas 101)
# =========================================================

import discord
from discord.ext import commands
import pandas as pd
import csv
import os
from dotenv import load_dotenv

# =========================================================
# ⚙️ CARREGAR VARIÁVEIS DE AMBIENTE
# =========================================================
load_dotenv()

BOT_TOKEN = os.getenv("DISCORD_BOT_TOKEN")
GUILD_ID = int(os.getenv("GUILD_ID"))
ROLE_ID = int(os.getenv("ROLE_ID"))
REGISTER_CHANNEL_ID = int(os.getenv("REGISTER_CHANNEL_ID"))
IMAGE_URL = os.getenv("IMAGE_URL")
CSV_FILE = "emails.csv"

# =========================================================
# 🤖 CONFIGURAÇÃO DO BOT
# =========================================================
intents = discord.Intents.default()
intents.members = True

class ModernBot(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix="!", intents=intents)
    
    async def setup_hook(self):
        self.add_view(RegistroView())
        try:
            self.tree.copy_global_to(guild=discord.Object(id=GUILD_ID))
            await self.tree.sync(guild=discord.Object(id=GUILD_ID))
        except Exception as e:
            print(f"❌ Falha na sincronização do slash commands: {e}")
    
    async def on_ready(self):
        print(f"✅ Bot conectado como {self.user}")

bot = ModernBot()

# =========================================================
# 📂 FUNÇÕES DE GERENCIAMENTO DO CSV
# =========================================================
def preparar_arquivo_csv():
    """Garante que o CSV exista e tenha o cabeçalho correto."""
    if not os.path.exists(CSV_FILE):
        print(f"⚠️ Arquivo '{CSV_FILE}' não encontrado. Criando novo.")
        with open(CSV_FILE, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['email', 'status'])

def carregar_emails_disponiveis():
    """Retorna um set com emails disponíveis."""
    preparar_arquivo_csv()
    try:
        df = pd.read_csv(CSV_FILE)
        if 'status' not in df.columns:
            print("❌ CSV sem coluna 'status'.")
            return set()
        disponiveis_df = df[df['status'].str.lower() == 'disponivel']
        return set(disponiveis_df['email'].str.lower())
    except Exception as e:
        print(f"❌ Erro ao carregar emails: {e}")
        return set()

def marcar_email_como_usado(email):
    """Marca o email como 'usado' no CSV."""
    try:
        df = pd.read_csv(CSV_FILE)
        df.loc[df['email'].str.lower() == email.lower(), 'status'] = 'usado'
        df.to_csv(CSV_FILE, index=False)
        print(f"✅ Email '{email}' marcado como usado.")
        return True
    except Exception as e:
        print(f"❌ Erro ao marcar email como usado: {e}")
        return False

# =========================================================
# 🖥️ INTERFACE COM O USUÁRIO
# =========================================================
class VerificacaoModal(discord.ui.Modal, title="Formulário de Acesso"):
    email = discord.ui.TextInput(label="Seu email de registro", placeholder="exemplo@email.com", required=True)

    async def on_submit(self, interaction: discord.Interaction):
        email_digitado = self.email.value.strip().lower()
        emails_disponiveis = carregar_emails_disponiveis()

        if email_digitado in emails_disponiveis:
            try:
                role = interaction.guild.get_role(ROLE_ID)
                if not role:
                    await interaction.response.send_message("❌ Cargo não encontrado.", ephemeral=True)
                    return
                
                await interaction.user.add_roles(role)
                marcar_email_como_usado(email_digitado)

                embed = discord.Embed(
                    title="✅ Acesso Liberado!",
                    description=f"{interaction.user.mention}, você recebeu o cargo **{role.name}**.\nEste email não poderá ser usado novamente.",
                    color=discord.Color.green()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)

            except discord.Forbidden as e:
                await interaction.response.send_message(f"❌ Não foi possível dar o cargo: {e}", ephemeral=True)
                print(f"❌ Erro ao adicionar cargo: {e}")
        else:
            embed = discord.Embed(
                title="❌ Email Inválido ou Já Utilizado",
                description="O email digitado não está na lista ou já foi usado.",
                color=discord.Color.red()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)

class RegistroView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Liberar Acesso", style=discord.ButtonStyle.primary, custom_id="liberar_acesso_button")
    async def registrar_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(VerificacaoModal())

    @discord.ui.button(label="Ajuda", style=discord.ButtonStyle.secondary, custom_id="ajuda_acesso_button")
    async def ajuda_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed = discord.Embed(title="ℹ️ Suporte", description="Contate um administrador em caso de problemas.", color=discord.Color.blurple())
        await interaction.response.send_message(embed=embed, ephemeral=True)

# =========================================================
# 📌 COMANDO PARA CRIAR O PAINEL DE ACESSO
# =========================================================
@bot.tree.command(name="setup-acesso", description="Cria o painel de liberação de acesso no canal.")
@commands.has_permissions(administrator=True)
async def setup_acesso(interaction: discord.Interaction):
    channel = bot.get_channel(REGISTER_CHANNEL_ID)
    if not channel:
        await interaction.response.send_message(f"❌ Canal não encontrado.", ephemeral=True)
        return

    embed = discord.Embed(
        title="Liberação de Acesso - ROTAS 101",
        description="⚠️ Clique no botão abaixo e preencha com seu e-mail.",
        color=0x0099ff
    )
    embed.set_image(url=IMAGE_URL)
    embed.set_footer(text="Rotas 101 - Acesso Automatizado")

    try:
        await channel.send(embed=embed, view=RegistroView())
        await interaction.response.send_message(f"✅ Painel enviado com sucesso em {channel.mention}!", ephemeral=True)
    except discord.Forbidden:
        await interaction.response.send_message(f"❌ Sem permissão para enviar mensagens no canal.", ephemeral=True)

# =========================================================
# 🚀 INICIALIZAÇÃO DO BOT
# =========================================================
if __name__ == "__main__":
    bot.run(BOT_TOKEN)
