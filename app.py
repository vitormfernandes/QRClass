from flask import Flask, render_template, request, jsonify, send_file, redirect, url_for, session, flash
from datetime import datetime, timedelta
import os
from models import db, Faculdade, Usuario, Aula, Presenca, AdminUser
from utils import gerar_qrcode, validar_localizacao, calcular_distancia
from functools import wraps
import io
import base64
import requests
import time

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///presencas.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'seu-secret-key-aqui-mude-em-producao'

db.init_app(app)

# Decorator para proteger rotas que precisam de login
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login to access this page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# Decorator para super admin
def super_admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login to access this page.', 'warning')
            return redirect(url_for('login'))
        user = AdminUser.query.get(session['user_id'])
        if not user or not user.is_super_admin:
            flash('You need super admin privileges to access this page.', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

# ==================== GEOCODIFICAÇÃO ====================

def buscar_localizacao_campus(nome_faculdade, endereco_completo):
    """
    Busca automaticamente a localização (lat/lng) de uma faculdade usando Nominatim (OpenStreetMap).
    
    Args:
        nome_faculdade: Nome da faculdade (ex: "UNIP Vergueiro")
        endereco_completo: Endereço completo com cidade e estado (ex: "Av. Dr. Arnaldo, 2518, São Paulo, SP")
    
    Returns:
        dict: {'latitude': float, 'longitude': float, 'raio_metros': int, 'endereco_encontrado': str}
        ou None se não encontrar
    """
    try:
        url = "https://nominatim.openstreetmap.org/search"
        headers = {
            'User-Agent': 'Academic Attendance System/1.0'  # Nominatim requer User-Agent
        }
        
        # Tentar múltiplas queries em ordem de especificidade
        queries = [
            f"{nome_faculdade}, {endereco_completo}, Brazil",  # Mais específico
            f"{nome_faculdade}, {endereco_completo.split(',')[-2:]}, Brazil",  # Apenas cidade e estado
            f"{nome_faculdade}, Brazil"  # Mais genérico
        ]
        
        resultado = None
        
        for query in queries:
            params = {
                'q': query,
                'format': 'json',
                'limit': 1,
                'addressdetails': 1
            }
            
            response = requests.get(url, params=params, headers=headers, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            if data:
                resultado = data[0]
                break
            
            # Aguardar 1 segundo entre requests (política do Nominatim)
            time.sleep(1)
        
        if resultado:
            latitude = float(resultado['lat'])
            longitude = float(resultado['lon'])
            
            # Calcular raio baseado no tipo de instituição
            # Universidades grandes: 300-500m
            # Faculdades médias: 150-300m
            # Campus pequenos: 100-150m
            raio_metros = 200  # Padrão
            
            # Ajustar baseado em palavras-chave
            nome_lower = nome_faculdade.lower()
            if any(palavra in nome_lower for palavra in ['universidade', 'university', 'usp', 'unicamp', 'unesp']):
                raio_metros = 400  # Universidades grandes
            elif any(palavra in nome_lower for palavra in ['faculdade', 'college', 'instituto', 'unip', 'mackenzie']):
                raio_metros = 200  # Faculdades médias
            elif any(palavra in nome_lower for palavra in ['campus', 'unidade', 'polo']):
                raio_metros = 150  # Campus/unidades menores
            
            endereco_encontrado = resultado.get('display_name', '')
            
            return {
                'latitude': latitude,
                'longitude': longitude,
                'raio_metros': raio_metros,
                'endereco_encontrado': endereco_encontrado,
                'sucesso': True
            }
        
        return None
    
    except requests.exceptions.Timeout:
        print(f"Timeout ao buscar localização para: {nome_faculdade}")
        return None
    except requests.exceptions.RequestException as e:
        print(f"Erro ao buscar localização: {e}")
        return None
    except Exception as e:
        print(f"Erro inesperado na geocodificação: {e}")
        return None

# ==================== INICIALIZAÇÃO ====================
with app.app_context():
    db.create_all()
    
    # Criar super admin se não existir
    if not AdminUser.query.filter_by(is_super_admin=True).first():
        # Criar faculdade exemplo para super admin
        if not Faculdade.query.first():
            faculdade_admin = Faculdade(
                nome='System Administration',
                latitude=0.0,
                longitude=0.0,
                raio_metros=0
            )
            db.session.add(faculdade_admin)
            db.session.commit()
        
        super_admin = AdminUser(
            username='admin',
            email='admin@system.com',
            faculdade_id=1,
            is_super_admin=True
        )
        super_admin.set_password('admin123')  # CHANGE THIS IN PRODUCTION!
        db.session.add(super_admin)
        db.session.commit()
        print("Super admin created: username='admin', password='admin123'")

# ==================== AUTHENTICATION ROUTES ====================

@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = AdminUser.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            session['user_id'] = user.id
            session['faculdade_id'] = user.faculdade_id
            session['is_super_admin'] = user.is_super_admin
            session['username'] = user.username
            
            flash(f'Welcome back, {user.username}!', 'success')
            return redirect(url_for('index'))
        else:
            flash('Invalid username or password.', 'danger')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('login'))

# ==================== ROTAS PRINCIPAIS ====================

@app.route('/')
@login_required
def index():
    """Dashboard principal"""
    faculdade_id = session.get('faculdade_id')
    is_super_admin = session.get('is_super_admin', False)
    
    # Super admin vê tudo, outros veem apenas sua faculdade
    if is_super_admin:
        faculdades = Faculdade.query.all()
        aulas = Aula.query.all()
    else:
        faculdades = Faculdade.query.filter_by(id=faculdade_id).all()
        aulas = Aula.query.filter_by(faculdade_id=faculdade_id).all()
    
    total_alunos = Usuario.query.count()
    
    # Contar apenas presenças das aulas da faculdade
    if is_super_admin:
        total_presencas = Presenca.query.count()
    else:
        aula_ids = [aula.id for aula in aulas]
        total_presencas = Presenca.query.filter(Presenca.aula_id.in_(aula_ids)).count() if aula_ids else 0
    
    return render_template('dashboard.html', 
                         faculdades=faculdades,
                         aulas=aulas,
                         total_alunos=total_alunos,
                         total_presencas=total_presencas,
                         is_super_admin=is_super_admin)

@app.route('/presenca/<codigo_qr>')
def pagina_presenca(codigo_qr):
    """Página de registro de presença após escanear QR Code"""
    aula = Aula.query.filter_by(codigo_qr=codigo_qr).first()
    
    if not aula:
        return render_template('erro.html', 
                             mensagem='QR Code inválido ou aula não encontrada.'), 404
    
    # Verificar validade da aula
    if aula.validade and aula.validade < datetime.now():
        return render_template('erro.html', 
                             mensagem='Esta aula expirou.'), 403
    
    return render_template('presenca.html', aula=aula)

@app.route('/registrar_presenca', methods=['POST'])
def registrar_presenca():
    """Processar registro de presença"""
    data = request.json
    
    # Validar dados recebidos
    ra = data.get('ra')
    email = data.get('email')
    nome = data.get('nome')
    latitude = data.get('latitude')
    longitude = data.get('longitude')
    codigo_qr = data.get('codigo_qr')
    
    if not all([ra, email, nome, latitude, longitude, codigo_qr]):
        return jsonify({'erro': 'Dados incompletos'}), 400
    
    # Buscar aula
    aula = Aula.query.filter_by(codigo_qr=codigo_qr).first()
    if not aula:
        return jsonify({'erro': 'Aula não encontrada'}), 404
    
    # Buscar ou criar usuário
    usuario = Usuario.query.filter_by(ra=ra).first()
    if not usuario:
        usuario = Usuario(ra=ra, email=email, nome_completo=nome)
        db.session.add(usuario)
        db.session.commit()
    
    # Validar localização
    faculdade = aula.faculdade
    esta_na_faculdade = validar_localizacao(
        latitude, longitude,
        faculdade.latitude, faculdade.longitude,
        faculdade.raio_metros
    )
    
    distancia = calcular_distancia(
        latitude, longitude,
        faculdade.latitude, faculdade.longitude
    )
    
    # Registrar presença
    presenca = Presenca(
        ra=ra,
        aula_id=aula.id,
        latitude=latitude,
        longitude=longitude,
        esta_na_faculdade=esta_na_faculdade,
        timestamp=datetime.now()
    )
    db.session.add(presenca)
    db.session.commit()
    
    return jsonify({
        'sucesso': True,
        'esta_na_faculdade': esta_na_faculdade,
        'distancia_metros': round(distancia, 2),
        'mensagem': 'Presença registrada com sucesso!' if esta_na_faculdade 
                   else f'Presença registrada, mas você está a {round(distancia, 2)}m da faculdade.'
    })

# ==================== GESTÃO DE AULAS ====================

@app.route('/aulas')
@login_required
def listar_aulas():
    """Listar todas as aulas da faculdade do usuário"""
    faculdade_id = session.get('faculdade_id')
    is_super_admin = session.get('is_super_admin', False)
    
    if is_super_admin:
        aulas = Aula.query.all()
        faculdades = Faculdade.query.all()
    else:
        aulas = Aula.query.filter_by(faculdade_id=faculdade_id).all()
        faculdades = Faculdade.query.filter_by(id=faculdade_id).all()
    
    return render_template('aulas.html', aulas=aulas, faculdades=faculdades, is_super_admin=is_super_admin)

@app.route('/aula/nova', methods=['POST'])
@login_required
def criar_aula():
    """Criar nova aula e gerar QR Code"""
    nome_materia = request.form.get('nome_materia')
    faculdade_id_form = request.form.get('faculdade_id')
    sala = request.form.get('sala')
    periodo = request.form.get('periodo')
    dia_semana = request.form.get('dia_semana')
    validade_dias = request.form.get('validade_dias', type=int)
    
    is_super_admin = session.get('is_super_admin', False)
    user_faculdade_id = session.get('faculdade_id')
    
    # Super admin pode criar para qualquer faculdade, outros apenas para a sua
    if not is_super_admin:
        faculdade_id_form = user_faculdade_id
    
    if not all([nome_materia, faculdade_id_form, sala]):
        flash('Please fill all required fields.', 'danger')
        return redirect(url_for('listar_aulas'))
    
    # Gerar código único
    codigo_qr = gerar_qrcode()
    
    # Calcular validade
    validade = None
    if validade_dias:
        validade = datetime.now() + timedelta(days=validade_dias)
    
    aula = Aula(
        nome_materia=nome_materia,
        faculdade_id=faculdade_id_form,
        sala=sala,
        periodo=periodo,
        dia_semana=dia_semana,
        codigo_qr=codigo_qr,
        validade=validade
    )
    db.session.add(aula)
    db.session.commit()
    
    flash(f'Class "{nome_materia}" created successfully!', 'success')
    return redirect(url_for('listar_aulas'))

@app.route('/aula/<int:aula_id>/qrcode')
def obter_qrcode(aula_id):
    """Gerar e retornar imagem do QR Code"""
    aula = Aula.query.get_or_404(aula_id)
    
    # URL para a página de presença
    url_presenca = request.url_root + f'presenca/{aula.codigo_qr}'
    
    # Gerar QR Code
    import qrcode
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(url_presenca)
    qr.make(fit=True)
    
    img = qr.make_image(fill_color="black", back_color="white")
    
    # Converter para bytes
    img_io = io.BytesIO()
    img.save(img_io, 'PNG')
    img_io.seek(0)
    
    return send_file(img_io, mimetype='image/png')

# ==================== RELATÓRIOS ====================

@app.route('/relatorios/frequencia')
@login_required
def relatorio_frequencia():
    """Relatório de frequência por aluno"""
    aula_id = request.args.get('aula_id', type=int)
    faculdade_id = session.get('faculdade_id')
    is_super_admin = session.get('is_super_admin', False)
    
    # Filtrar aulas pela faculdade do usuário
    if is_super_admin:
        aulas = Aula.query.all()
    else:
        aulas = Aula.query.filter_by(faculdade_id=faculdade_id).all()
    
    if aula_id:
        # Verificar se a aula pertence à faculdade do usuário
        aula = Aula.query.get(aula_id)
        if aula and (is_super_admin or aula.faculdade_id == faculdade_id):
            presencas = Presenca.query.filter_by(aula_id=aula_id).all()
            
            # Agrupar por RA
            frequencia_dict = {}
            for p in presencas:
                if p.ra not in frequencia_dict:
                    frequencia_dict[p.ra] = {
                        'usuario': p.usuario,
                        'total': 0,
                        'validas': 0
                    }
                frequencia_dict[p.ra]['total'] += 1
                if p.esta_na_faculdade:
                    frequencia_dict[p.ra]['validas'] += 1
            
            frequencia_list = list(frequencia_dict.values())
        else:
            frequencia_list = []
            aula = None
    else:
        # Frequência geral apenas da faculdade do usuário
        usuarios = Usuario.query.all()
        frequencia_list = []
        
        # Obter IDs das aulas da faculdade
        aula_ids = [aula.id for aula in aulas]
        
        for u in usuarios:
            if aula_ids:
                total = Presenca.query.filter(Presenca.ra == u.ra, Presenca.aula_id.in_(aula_ids)).count()
                validas = Presenca.query.filter(Presenca.ra == u.ra, Presenca.aula_id.in_(aula_ids), Presenca.esta_na_faculdade == True).count()
            else:
                total = 0
                validas = 0
            
            if total > 0:  # Só mostrar alunos com presenças
                frequencia_list.append({
                    'usuario': u,
                    'total': total,
                    'validas': validas
                })
    
    return render_template('frequencia.html', 
                         frequencia=frequencia_list, 
                         aulas=aulas,
                         aula_selecionada=aula_id,
                         is_super_admin=is_super_admin)

@app.route('/relatorios/populacao')
@login_required
def relatorio_populacao():
    """População atual nas salas"""
    faculdade_id = session.get('faculdade_id')
    is_super_admin = session.get('is_super_admin', False)
    
    # Considerar presenças das últimas 4 horas
    limite_tempo = datetime.now() - timedelta(hours=4)
    
    # Filtrar aulas pela faculdade
    if is_super_admin:
        aulas = Aula.query.all()
    else:
        aulas = Aula.query.filter_by(faculdade_id=faculdade_id).all()
    
    populacao = []
    
    for aula in aulas:
        count = Presenca.query.filter(
            Presenca.aula_id == aula.id,
            Presenca.timestamp >= limite_tempo,
            Presenca.esta_na_faculdade == True
        ).count()
        
        # Contar alunos únicos
        presencas_recentes = Presenca.query.filter(
            Presenca.aula_id == aula.id,
            Presenca.timestamp >= limite_tempo,
            Presenca.esta_na_faculdade == True
        ).all()
        
        alunos_unicos = len(set([p.ra for p in presencas_recentes]))
        
        populacao.append({
            'aula': aula,
            'alunos_presentes': alunos_unicos,
            'total_registros': count
        })
    
    return render_template('populacao.html', populacao=populacao, is_super_admin=is_super_admin)

@app.route('/api/dashboard/stats')
@login_required
def dashboard_stats():
    """API para estatísticas em tempo real"""
    faculdade_id = session.get('faculdade_id')
    is_super_admin = session.get('is_super_admin', False)
    
    # Filtrar dados pela faculdade
    if is_super_admin:
        aulas = Aula.query.all()
        total_presencas = Presenca.query.count()
        presencas_validas = Presenca.query.filter_by(esta_na_faculdade=True).count()
    else:
        aulas = Aula.query.filter_by(faculdade_id=faculdade_id).all()
        aula_ids = [aula.id for aula in aulas]
        
        if aula_ids:
            total_presencas = Presenca.query.filter(Presenca.aula_id.in_(aula_ids)).count()
            presencas_validas = Presenca.query.filter(Presenca.aula_id.in_(aula_ids), Presenca.esta_na_faculdade == True).count()
        else:
            total_presencas = 0
            presencas_validas = 0
    
    # Estatísticas gerais
    total_alunos = Usuario.query.count()
    total_aulas = len(aulas)
    
    # Presenças hoje
    hoje = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    
    if is_super_admin:
        presencas_hoje = Presenca.query.filter(Presenca.timestamp >= hoje).count()
    else:
        if aula_ids:
            presencas_hoje = Presenca.query.filter(Presenca.timestamp >= hoje, Presenca.aula_id.in_(aula_ids)).count()
        else:
            presencas_hoje = 0
    
    # Presenças por aula (top 5)
    from sqlalchemy import func
    
    if is_super_admin:
        top_aulas = db.session.query(
            Aula.nome_materia,
            func.count(Presenca.id).label('total')
        ).join(Presenca).group_by(Aula.id).order_by(func.count(Presenca.id).desc()).limit(5).all()
    else:
        if aula_ids:
            top_aulas = db.session.query(
                Aula.nome_materia,
                func.count(Presenca.id).label('total')
            ).join(Presenca).filter(Aula.id.in_(aula_ids)).group_by(Aula.id).order_by(func.count(Presenca.id).desc()).limit(5).all()
        else:
            top_aulas = []
    
    return jsonify({
        'total_alunos': total_alunos,
        'total_aulas': total_aulas,
        'total_presencas': total_presencas,
        'presencas_validas': presencas_validas,
        'presencas_hoje': presencas_hoje,
        'taxa_validacao': round(presencas_validas / total_presencas * 100, 1) if total_presencas > 0 else 0,
        'top_aulas': [{'nome': nome, 'total': total} for nome, total in top_aulas]
    })

# ==================== ADMIN ROUTES (SUPER ADMIN ONLY) ====================

@app.route('/admin/faculdades')
@super_admin_required
def admin_faculdades():
    """Manage universities/colleges (super admin only)"""
    faculdades = Faculdade.query.filter(Faculdade.id != 1).all()  # Skip system admin
    return render_template('admin_faculdades.html', faculdades=faculdades)

@app.route('/admin/faculdade/nova', methods=['POST'])
@super_admin_required
def criar_faculdade():
    """Create new university/college with automatic geocoding"""
    nome = request.form.get('nome')
    endereco = request.form.get('endereco')
    
    if not nome:
        flash('Por favor, forneça o nome da instituição.', 'danger')
        return redirect(url_for('admin_faculdades'))
    
    # Se não tem endereço ou não encontrou, permitir cadastro manual
    if endereco:
        localizacao = buscar_localizacao_campus(nome, endereco)
        
        if localizacao:
            faculdade = Faculdade(
                nome=nome,
                latitude=localizacao['latitude'],
                longitude=localizacao['longitude'],
                raio_metros=localizacao['raio_metros']
            )
            db.session.add(faculdade)
            db.session.commit()
            
            flash(
                f'Faculdade "{nome}" criada com sucesso! '
                f'Localização: {localizacao["latitude"]:.6f}, {localizacao["longitude"]:.6f} '
                f'(Raio: {localizacao["raio_metros"]}m)',
                'success'
            )
            return redirect(url_for('admin_faculdades'))
    
    # Se não encontrou ou não tem endereço, usar coordenadas padrão e pedir ajuste manual
    faculdade = Faculdade(
        nome=nome,
        latitude=0.0,
        longitude=0.0,
        raio_metros=200
    )
    db.session.add(faculdade)
    db.session.commit()
    
    flash(
        f'Faculdade "{nome}" criada! ATENÇÃO: Coordenadas GPS não encontradas automaticamente. '
        f'Por favor, edite a faculdade e adicione as coordenadas manualmente.',
        'warning'
    )
    return redirect(url_for('admin_faculdades'))

@app.route('/admin/usuarios')
@super_admin_required
def admin_usuarios():
    """Manage admin users"""
    usuarios = AdminUser.query.filter(AdminUser.is_super_admin == False).all()
    faculdades = Faculdade.query.filter(Faculdade.id != 1).all()
    return render_template('admin_usuarios.html', usuarios=usuarios, faculdades=faculdades)

@app.route('/admin/usuario/novo', methods=['POST'])
@super_admin_required
def criar_usuario_admin():
    """Create new admin user for a university"""
    username = request.form.get('username')
    email = request.form.get('email')
    password = request.form.get('password')
    faculdade_id = request.form.get('faculdade_id', type=int)
    
    if not all([username, email, password, faculdade_id]):
        flash('Please fill all required fields.', 'danger')
        return redirect(url_for('admin_usuarios'))
    
    # Check if username or email already exists
    if AdminUser.query.filter_by(username=username).first():
        flash('Username already exists.', 'danger')
        return redirect(url_for('admin_usuarios'))
    
    if AdminUser.query.filter_by(email=email).first():
        flash('Email already exists.', 'danger')
        return redirect(url_for('admin_usuarios'))
    
    user = AdminUser(
        username=username,
        email=email,
        faculdade_id=faculdade_id,
        is_super_admin=False
    )
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    
    flash(f'Admin user "{username}" created successfully!', 'success')
    return redirect(url_for('admin_usuarios'))

@app.route('/admin/alunos')
@login_required
def admin_alunos():
    """Manage students"""
    alunos = Usuario.query.all()
    return render_template('admin_alunos.html', alunos=alunos)

@app.route('/admin/aluno/novo', methods=['POST'])
@login_required
def criar_aluno():
    """Create new student"""
    ra = request.form.get('ra')
    email = request.form.get('email')
    nome_completo = request.form.get('nome_completo')
    
    if not all([ra, email, nome_completo]):
        flash('Please fill all required fields.', 'danger')
        return redirect(url_for('admin_alunos'))
    
    # Check if RA already exists
    if Usuario.query.filter_by(ra=ra).first():
        flash('Student ID (RA) already exists.', 'danger')
        return redirect(url_for('admin_alunos'))
    
    aluno = Usuario(
        ra=ra,
        email=email,
        nome_completo=nome_completo
    )
    db.session.add(aluno)
    db.session.commit()
    
    flash(f'Student "{nome_completo}" created successfully!', 'success')
    return redirect(url_for('admin_alunos'))

# ==================== EDIT/DELETE ROUTES ====================

@app.route('/admin/faculdade/editar/<int:id>', methods=['POST'])
@super_admin_required
def editar_faculdade(id):
    """Edit university/college"""
    faculdade = Faculdade.query.get_or_404(id)
    
    nome = request.form.get('nome')
    latitude = request.form.get('latitude', type=float)
    longitude = request.form.get('longitude', type=float)
    raio_metros = request.form.get('raio_metros', type=int)
    
    if nome:
        faculdade.nome = nome
    if latitude is not None:
        faculdade.latitude = latitude
    if longitude is not None:
        faculdade.longitude = longitude
    if raio_metros:
        faculdade.raio_metros = raio_metros
    
    db.session.commit()
    flash(f'Faculdade "{faculdade.nome}" atualizada com sucesso!', 'success')
    return redirect(url_for('admin_faculdades'))

@app.route('/admin/faculdade/deletar/<int:id>', methods=['POST'])
@super_admin_required
def deletar_faculdade(id):
    """Delete university/college"""
    if id == 1:
        flash('Cannot delete system administration university.', 'danger')
        return redirect(url_for('admin_faculdades'))
    
    faculdade = Faculdade.query.get_or_404(id)
    nome = faculdade.nome
    
    # Deletar relacionamentos
    AdminUser.query.filter_by(faculdade_id=id).delete()
    Aula.query.filter_by(faculdade_id=id).delete()
    
    db.session.delete(faculdade)
    db.session.commit()
    
    flash(f'Faculdade "{nome}" deletada com sucesso!', 'success')
    return redirect(url_for('admin_faculdades'))

@app.route('/admin/usuario/deletar/<int:id>', methods=['POST'])
@super_admin_required
def deletar_usuario_admin(id):
    """Delete admin user"""
    user = AdminUser.query.get_or_404(id)
    
    if user.is_super_admin:
        flash('Cannot delete super admin user.', 'danger')
        return redirect(url_for('admin_usuarios'))
    
    username = user.username
    db.session.delete(user)
    db.session.commit()
    
    flash(f'Usuário admin "{username}" deletado com sucesso!', 'success')
    return redirect(url_for('admin_usuarios'))

@app.route('/admin/usuario/editar/<int:id>', methods=['POST'])
@super_admin_required
def editar_usuario_admin(id):
    """Edit admin user"""
    user = AdminUser.query.get_or_404(id)
    
    username = request.form.get('username')
    email = request.form.get('email')
    password = request.form.get('password')
    faculdade_id = request.form.get('faculdade_id', type=int)
    
    if username and username != user.username:
        if AdminUser.query.filter_by(username=username).first():
            flash('Username already exists.', 'danger')
            return redirect(url_for('admin_usuarios'))
        user.username = username
    
    if email and email != user.email:
        if AdminUser.query.filter_by(email=email).first():
            flash('Email already exists.', 'danger')
            return redirect(url_for('admin_usuarios'))
        user.email = email
    
    if password:
        user.set_password(password)
    
    if faculdade_id:
        user.faculdade_id = faculdade_id
    
    db.session.commit()
    flash(f'Usuário "{user.username}" atualizado com sucesso!', 'success')
    return redirect(url_for('admin_usuarios'))

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5001)
