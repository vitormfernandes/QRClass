#!/bin/bash

# Script de inicialização rápida do sistema

echo "🚀 Iniciando Sistema de Presença Acadêmica..."
echo ""

# Verificar se o ambiente virtual existe
if [ ! -d ".venv" ]; then
    echo "📦 Criando ambiente virtual..."
    python3 -m venv .venv
fi

# Ativar ambiente virtual
echo "🔧 Ativando ambiente virtual..."
source .venv/bin/activate

# Instalar dependências
echo "📚 Instalando dependências..."
pip install -q -r requirements.txt

# Verificar se deseja popular banco com dados de exemplo
echo ""
echo "❓ Deseja popular o banco de dados com dados de exemplo?"
echo "   (Recomendado para primeira execução)"
read -p "   Digite 's' para Sim ou 'n' para Não: " resposta

if [ "$resposta" = "s" ] || [ "$resposta" = "S" ]; then
    echo ""
    echo "🌱 Populando banco de dados..."
    python seed_data.py
fi

echo ""
echo "✅ Sistema pronto para uso!"
echo ""
echo "🌐 Iniciando servidor..."
echo "   Acesse: http://localhost:5000"
echo ""
echo "   Pressione Ctrl+C para parar o servidor"
echo ""

# Iniciar aplicação
python app.py
