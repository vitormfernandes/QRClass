from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class AdminUser(db.Model):
    """Admin users for each university/college - separate access per institution"""
    __tablename__ = 'admin_users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    faculdade_id = db.Column(db.Integer, db.ForeignKey('faculdades.id'), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)
    is_super_admin = db.Column(db.Boolean, default=False)  # Can create faculdades
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def __repr__(self):
        return f'<AdminUser {self.username}>'

class Faculdade(db.Model):
    __tablename__ = 'faculdades'
    
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(200), nullable=False)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    raio_metros = db.Column(db.Float, default=500)  # Raio de validação em metros
    
    # Relacionamentos
    aulas = db.relationship('Aula', backref='faculdade', lazy=True)
    admin_users = db.relationship('AdminUser', backref='faculdade', lazy=True)
    
    def __repr__(self):
        return f'<Faculdade {self.nome}>'

class Usuario(db.Model):
    __tablename__ = 'usuarios'
    
    ra = db.Column(db.String(20), primary_key=True)
    email = db.Column(db.String(120), nullable=False)
    nome_completo = db.Column(db.String(200), nullable=False)
    data_cadastro = db.Column(db.DateTime, default=datetime.now)
    
    # Relacionamentos
    presencas = db.relationship('Presenca', backref='usuario', lazy=True)
    
    def __repr__(self):
        return f'<Usuario {self.ra} - {self.nome_completo}>'

class Aula(db.Model):
    __tablename__ = 'aulas'
    
    id = db.Column(db.Integer, primary_key=True)
    nome_materia = db.Column(db.String(200), nullable=False)
    faculdade_id = db.Column(db.Integer, db.ForeignKey('faculdades.id'), nullable=False)
    sala = db.Column(db.String(50))
    periodo = db.Column(db.String(50))  # Ex: "Manhã", "Tarde", "Noite"
    dia_semana = db.Column(db.String(20))  # Ex: "Segunda", "Terça", "Quarta"
    codigo_qr = db.Column(db.String(100), unique=True, nullable=False)
    validade = db.Column(db.DateTime, nullable=True)  # Data de expiração do QR Code
    data_criacao = db.Column(db.DateTime, default=datetime.now)
    
    # Relacionamentos
    presencas = db.relationship('Presenca', backref='aula', lazy=True)
    
    @property
    def esta_valida(self):
        if self.validade:
            return datetime.now() < self.validade
        return True
    
    def __repr__(self):
        return f'<Aula {self.nome_materia} - Sala {self.sala}>'

class Presenca(db.Model):
    __tablename__ = 'presencas'
    
    id = db.Column(db.Integer, primary_key=True)
    timestamp = db.Column(db.DateTime, default=datetime.now, nullable=False)
    ra = db.Column(db.String(20), db.ForeignKey('usuarios.ra'), nullable=False)
    aula_id = db.Column(db.Integer, db.ForeignKey('aulas.id'), nullable=False)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    esta_na_faculdade = db.Column(db.Boolean, default=False)
    
    def __repr__(self):
        return f'<Presenca {self.ra} - Aula {self.aula_id} - {self.timestamp}>'
