"""
Script para popular o banco de dados com dados de exemplo
Execute: python seed_data.py
"""

from app import app, db
from models import Faculdade, Usuario, Aula, Presenca
from utils import gerar_qrcode
from datetime import datetime, timedelta
import random

def limpar_banco():
    """Remove todos os dados existentes"""
    print("🗑️  Limpando banco de dados...")
    with app.app_context():
        Presenca.query.delete()
        Aula.query.delete()
        Usuario.query.delete()
        Faculdade.query.delete()
        db.session.commit()
    print("✅ Banco limpo!")

def criar_faculdades():
    """Cria faculdades de exemplo"""
    print("\n🏛️  Criando faculdades...")
    
    faculdades = [
        {
            'nome': 'FACENS - Faculdade de Engenharia de Sorocaba',
            'latitude': -23.5015,
            'longitude': -47.4526,
            'raio_metros': 500
        },
        {
            'nome': 'UNIP - Universidade Paulista - Campus Sorocaba',
            'latitude': -23.4959,
            'longitude': -47.4473,
            'raio_metros': 400
        },
        {
            'nome': 'USP - Universidade de São Paulo',
            'latitude': -23.5558,
            'longitude': -46.7319,
            'raio_metros': 800
        }
    ]
    
    faculdades_criadas = []
    with app.app_context():
        for fac_data in faculdades:
            faculdade = Faculdade(**fac_data)
            db.session.add(faculdade)
            faculdades_criadas.append(faculdade)
            print(f"   ✓ {fac_data['nome']}")
        
        db.session.commit()
    
    print(f"✅ {len(faculdades_criadas)} faculdades criadas!")
    return faculdades_criadas

def criar_aulas():
    """Cria aulas de exemplo"""
    print("\n📚 Criando aulas...")
    
    materias = [
        ('Cálculo I', 'A101', 'Manhã'),
        ('Programação Web', 'Lab 3', 'Noite'),
        ('Física I', 'B205', 'Tarde'),
        ('Banco de Dados', 'Lab 1', 'Noite'),
        ('Estrutura de Dados', 'A304', 'Manhã'),
        ('Algoritmos', 'Lab 2', 'Tarde'),
        ('Sistemas Operacionais', 'B103', 'Noite'),
        ('Redes de Computadores', 'Lab 4', 'Tarde'),
        ('Engenharia de Software', 'A201', 'Manhã'),
        ('Inteligência Artificial', 'Lab 5', 'Noite')
    ]
    
    aulas_criadas = []
    with app.app_context():
        faculdades = Faculdade.query.all()
        
        for materia, sala, periodo in materias:
            faculdade = random.choice(faculdades)
            
            aula = Aula(
                nome_materia=materia,
                faculdade_id=faculdade.id,
                sala=sala,
                periodo=periodo,
                codigo_qr=gerar_qrcode(),
                validade=datetime.now() + timedelta(days=random.randint(30, 365))
            )
            db.session.add(aula)
            aulas_criadas.append(aula)
            print(f"   ✓ {materia} - Sala {sala} ({periodo})")
        
        db.session.commit()
    
    print(f"✅ {len(aulas_criadas)} aulas criadas!")
    return aulas_criadas

def criar_usuarios():
    """Cria usuários de exemplo"""
    print("\n👥 Criando usuários...")
    
    nomes = [
        ('20231001', 'joao.silva@aluno.br', 'João Silva'),
        ('20231002', 'maria.santos@aluno.br', 'Maria Santos'),
        ('20231003', 'pedro.oliveira@aluno.br', 'Pedro Oliveira'),
        ('20231004', 'ana.costa@aluno.br', 'Ana Costa'),
        ('20231005', 'carlos.ferreira@aluno.br', 'Carlos Ferreira'),
        ('20231006', 'julia.almeida@aluno.br', 'Júlia Almeida'),
        ('20231007', 'rafael.lima@aluno.br', 'Rafael Lima'),
        ('20231008', 'beatriz.rodrigues@aluno.br', 'Beatriz Rodrigues'),
        ('20231009', 'lucas.martins@aluno.br', 'Lucas Martins'),
        ('20231010', 'fernanda.pereira@aluno.br', 'Fernanda Pereira'),
        ('20231011', 'bruno.souza@aluno.br', 'Bruno Souza'),
        ('20231012', 'camila.ribeiro@aluno.br', 'Camila Ribeiro'),
        ('20231013', 'gabriel.carvalho@aluno.br', 'Gabriel Carvalho'),
        ('20231014', 'larissa.gomes@aluno.br', 'Larissa Gomes'),
        ('20231015', 'thiago.dias@aluno.br', 'Thiago Dias')
    ]
    
    usuarios_criados = []
    with app.app_context():
        for ra, email, nome in nomes:
            usuario = Usuario(ra=ra, email=email, nome_completo=nome)
            db.session.add(usuario)
            usuarios_criados.append(usuario)
            print(f"   ✓ {nome} (RA: {ra})")
        
        db.session.commit()
    
    print(f"✅ {len(usuarios_criados)} usuários criados!")
    return usuarios_criados

def criar_presencas():
    """Cria presenças de exemplo"""
    print("\n✅ Criando presenças...")
    
    total_presencas = 0
    presencas_validas = 0
    
    with app.app_context():
        usuarios = Usuario.query.all()
        aulas = Aula.query.all()
        
        # Gerar presenças dos últimos 30 dias
        for dia in range(30):
            data = datetime.now() - timedelta(days=dia)
            
            # Cada dia, alguns alunos aleatórios registram presença em algumas aulas
            for _ in range(random.randint(5, 20)):
                usuario = random.choice(usuarios)
                aula = random.choice(aulas)
                faculdade = aula.faculdade
                
                # 80% de chance de estar na faculdade
                esta_na_faculdade = random.random() < 0.8
                
                if esta_na_faculdade:
                    # Dentro do raio
                    lat_offset = random.uniform(-0.003, 0.003)  # ~300m
                    lon_offset = random.uniform(-0.003, 0.003)
                    presencas_validas += 1
                else:
                    # Fora do raio
                    lat_offset = random.uniform(-0.01, 0.01)  # ~1km
                    lon_offset = random.uniform(-0.01, 0.01)
                
                presenca = Presenca(
                    ra=usuario.ra,
                    aula_id=aula.id,
                    latitude=faculdade.latitude + lat_offset,
                    longitude=faculdade.longitude + lon_offset,
                    esta_na_faculdade=esta_na_faculdade,
                    timestamp=data.replace(
                        hour=random.randint(7, 22),
                        minute=random.randint(0, 59)
                    )
                )
                db.session.add(presenca)
                total_presencas += 1
        
        db.session.commit()
    
    print(f"✅ {total_presencas} presenças criadas!")
    print(f"   ℹ️  {presencas_validas} válidas ({presencas_validas/total_presencas*100:.1f}%)")
    print(f"   ℹ️  {total_presencas - presencas_validas} inválidas")

def main():
    """Executa todo o processo de seed"""
    print("=" * 60)
    print("🌱 INICIANDO POPULAÇÃO DO BANCO DE DADOS")
    print("=" * 60)
    
    limpar_banco()
    criar_faculdades()
    criar_aulas()
    criar_usuarios()
    criar_presencas()
    
    print("\n" + "=" * 60)
    print("🎉 BANCO DE DADOS POPULADO COM SUCESSO!")
    print("=" * 60)
    print("\n💡 Agora você pode executar: python app.py")
    print("   E acessar: http://localhost:5000\n")

if __name__ == '__main__':
    main()
