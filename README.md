# 🎓 QRClass - Sistema de Presença com QR Code

Sistema completo de controle de presença acadêmica utilizando QR Codes únicos por disciplina e validação de localização GPS.

## ✨ Funcionalidades

- ✅ **Sistema de Login Multi-Faculdade**: Isolamento completo de dados entre instituições
- ✅ **Cadastro Automático**: Geocodificação automática de faculdades via OpenStreetMap
- ✅ **QR Codes Únicos**: Cada disciplina possui seu próprio QR Code
- ✅ **Validação GPS**: Presença só é válida se o aluno estiver fisicamente na faculdade
- ✅ **Dashboard Interativo**: Gráficos e estatísticas em tempo real
- ✅ **Relatórios Detalhados**: Frequência por disciplina e aluno
- ✅ **Dias da Semana**: Controle de quais dias cada matéria é ministrada
- ✅ **Gerenciamento Completo**: Editar e deletar faculdades e administradores

## 🚀 Instalação Rápida

```bash
# Clone o repositório
git clone <seu-repositorio>
cd Facul

# Crie ambiente virtual
python -m venv .venv
source .venv/bin/activate  # No Windows: .venv\Scripts\activate

# Instale dependências
pip install -r requirements.txt

# Execute o sistema
python app.py
```

Acesse: http://localhost:5001/login

**Credenciais padrão:**
- Usuário: `admin`
- Senha: `admin123`

## 📋 Pré-requisitos

- Python 3.8+
- SQLite (incluído)
- Navegador moderno com suporte a GPS

## 🏗️ Estrutura do Projeto

```
Facul/
├── app.py                 # Aplicação principal Flask
├── models.py             # Modelos do banco de dados
├── utils.py              # Funções utilitárias
├── requirements.txt      # Dependências Python
├── templates/            # Templates HTML
│   ├── login.html
│   ├── dashboard.html
│   ├── presenca.html
│   ├── aulas.html
│   └── ...
└── instance/            # Banco de dados SQLite
    └── presencas.db
```

## 🎯 Como Usar

### 1. Cadastrar Faculdade (Super Admin)

1. Login com credenciais de super admin
2. Vá em **Admin → Gerenciar Faculdades**
3. Clique em **+ Nova Faculdade**
4. Preencha:
   - Nome: `UNIP Vergueiro`
   - Endereço: `São Paulo, SP`
5. Sistema busca coordenadas automaticamente!

### 2. Criar Admin da Faculdade

1. Vá em **Admin → Gerenciar Usuários**
2. Clique em **+ Novo Usuário Admin**
3. Preencha dados e selecione a faculdade
4. Admin só verá dados da sua faculdade

### 3. Cadastrar Matéria

1. Vá em **Matérias → + Nova Aula**
2. Preencha:
   - Nome da matéria
   - Sala
   - Período (Manhã/Tarde/Noite)
   - **Dia da semana** (Segunda a Sábado)
3. QR Code gerado automaticamente

### 4. Alunos Registram Presença

1. Professor projeta/exibe QR Code na sala
2. Aluno escaneia com celular
3. Preenche RA, nome e email
4. Clica em **"Registrar Presença"**
5. Sistema captura GPS NAQUELE momento
6. Valida se está dentro do raio da faculdade
7. ✅ Presença registrada!

## 🔒 Segurança

- Senhas com hash seguro (Werkzeug)
- Sessões protegidas
- GPS capturado no momento exato do registro
- Isolamento total de dados entre faculdades
- Super admin pode gerenciar tudo
- Admins normais só veem sua faculdade

## 📊 Banco de Dados

Localização: `instance/presencas.db`

**Tabelas:**
- `admin_users` - Usuários administrativos
- `faculdades` - Instituições de ensino
- `usuarios` - Alunos cadastrados
- `aulas` - Disciplinas/matérias (inclui dia_semana)
- `presencas` - Registros de presença

## 🛠️ Tecnologias

- **Backend**: Flask 3.0
- **Banco**: SQLite + SQLAlchemy
- **Frontend**: Bootstrap 5, Chart.js
- **Geolocalização**: HTML5 Geolocation API
- **Geocodificação**: Nominatim (OpenStreetMap)
- **QR Codes**: qrcode + Pillow
- **Segurança**: Werkzeug password hashing

## 🌍 Geocodificação Automática

O sistema usa a API gratuita do OpenStreetMap (Nominatim) para:
- Buscar coordenadas GPS automaticamente
- Calcular raio apropriado baseado no tipo de campus
- Validar localização encontrada

**Raios automáticos:**
- Universidades grandes: 400m
- Faculdades médias: 200m
- Campus pequenos: 150m

## 📱 Compatibilidade

- ✅ Desktop (Chrome, Firefox, Safari, Edge)
- ✅ Mobile (iOS Safari, Chrome Android)
- ⚠️ GPS requer HTTPS em produção
- ⚠️ Usuário deve permitir acesso à localização

## 🐛 Solução de Problemas

**GPS não funciona:**
- Verifique permissões do navegador
- Use HTTPS (não HTTP)
- Habilite GPS no celular

**Faculdade não encontrada:**
- Use nome completo e oficial
- Adicione cidade e estado
- Se persistir, edite coordenadas manualmente

**Login não funciona:**
- Verifique usuário e senha
- Reset senha do super admin via Python se necessário

## 📧 Suporte

Para problemas ou dúvidas, consulte este README ou o código-fonte bem documentado.

## 📄 Licença

Este projeto é para fins educacionais.

---

**QRClass** - Sistema de Presença Inteligente 🎓
